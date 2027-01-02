import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app import transaction as tx


class TransactionTests(unittest.TestCase):
    def setUp(self):
        directory=self.enterContext(tempfile.TemporaryDirectory())
        self.root=Path(directory)
        self.enterContext(patch.object(tx,'STATE',self.root))
        self.enterContext(patch.object(tx,'report'))

    def test_proxy(self):
        for bad in ('host','host:0','user:password@host:80','host:65536','https://host:443',
                    'host/path:80','host:80\n','host:80?'):
            with self.assertRaises(ValueError):tx.catalog.proxy_address(bad)
        self.assertEqual(tx.catalog.proxy_address('proxy.example:8000'),'http://proxy.example:8000')
        self.assertEqual(tx.catalog.proxy_address(''),'')

    def test_read_only_before_setup(self):
        with patch.object(tx.os,'statvfs') as stat:
            stat.return_value.f_flag=tx.os.ST_RDONLY
            with self.assertRaisesRegex(tx.Refused,'只读'):tx.writable()
            stat.return_value.f_flag=0
            tx.writable()

    def test_shared_storage(self):
        from types import SimpleNamespace
        for values in ((10000,1),(1,10000),(10000,10000)):
            with patch.object(tx.shutil,'disk_usage',side_effect=[SimpleNamespace(free=n*1024**2) for n in values]):
                if min(values)<128:
                    with self.assertRaisesRegex(tx.Refused,'空间不足'):tx.check_space(1024)
                else:tx.check_space(1024)

    def test_origin(self):
        p=dict(package='meego-guide',status='available',release='guide-v1.0.0')
        self.assertTrue(tx.catalog.asset_url(p).endswith('/guide-v1.0.0/meego-guide_arm64.deb'))
        for fields in (dict(package='unlisted-meego'),dict(release='../v1'),dict(status='pending')):
            with self.assertRaises(ValueError):tx.catalog.asset_url(p|fields)
        for url in ('http://github.com/','https://github.com.example/','https://example.org/'):
            with self.assertRaises(ValueError):tx.catalog.GithubOnly().redirect_request(None,None,302,'',{},url)

    def test_plan(self):
        tx.plan('upgrade','meego-guide','1.9','1.10')
        tx.plan('install','meego-guide','','1.0')
        tx.plan('remove','meego-guide','1.0','1.1')
        for args in [('upgrade','meego-guide','2','1'),('remove','meego-store','1','2'),
                     ('remove','systemd','1','2'),('install','meego-guide','1','1')]:
            with self.assertRaises(tx.Refused):tx.plan(*args)

    def test_desktop_dependencies(self):
        data=tx.catalog.verify((tx.APP/'index.json').read_bytes(),(tx.APP/'index.json.sig').read_bytes())
        apps={p['package']:p for p in data['packages']}
        installed={}
        order=tx.catalog.requirements(apps,installed,'screenshot-meego')+['screenshot-meego']
        self.assertEqual(set(order),tx.catalog.DESKTOP|{'utdeck-wine-5t'})
        self.assertEqual(len(order),5)
        for name in order:
            p=apps[name]
            self.assertTrue(tx.catalog.asset_url(p).startswith(tx.catalog.RELEASES))
            self.assertLessEqual(p['bytes'],tx.LIMIT)
            tx.plan('install',name,'',p['version'])
            tx.check_dependencies('install',name,apps,installed)
            installed[name]=p['version']
        for name in order[:-1]:
            with self.assertRaises(tx.Refused):tx.check_dependencies('remove',name,apps,installed)
        for name in reversed(order):
            tx.check_dependencies('remove',name,apps,installed)
            del installed[name]

    def test_exact_versions(self):
        apps={'sail-recorder-meego':dict(version='2',depends='',name='录屏'),
              'utdeck-meego':dict(version='1',depends='sail-recorder-meego (= 2)',name='UTDeck')}
        with self.assertRaises(tx.Refused):
            tx.check_dependencies('install','utdeck-meego',apps,{'sail-recorder-meego':'1'})

    def test_extension_packages(self):
        data=tx.catalog.verify((tx.APP/'index.json').read_bytes(),(tx.APP/'index.json.sig').read_bytes())
        apps={p['package']:p for p in data['packages']}
        plugin=(tx.APP.parent/'src/plugin.cpp').read_text()
        for name in ('linuxdo-meego','notes-clipboard-meego','silisili-meego'):
            app=apps[name]
            self.assertIn('"'+name+'"',plugin)
            self.assertTrue(tx.catalog.asset_url(app).endswith('/'+name+'_arm64.deb'))
            tx.plan('install',name,'',app['version'])
            tx.plan('remove',name,app['version'],app['version'])
            tx.check_dependencies('remove',name,apps,{'n9-store-v6':'1.0.0-1+meego6.4',**{n:p['version'] for n,p in apps.items()}})

    def test_silisili_requires_supported_desktop(self):
        data=tx.catalog.verify((tx.APP/'index.json').read_bytes(),(tx.APP/'index.json.sig').read_bytes())
        apps={p['package']:p for p in data['packages']}
        name='silisili-meego'
        with self.assertRaisesRegex(tx.Refused,'桌面'):
            tx.check_dependencies('install',name,apps,{})
        versions={'n9-settings':'1.0.0-1+meego6.1'}
        with self.assertRaisesRegex(tx.Refused,'LINUX DO'):
            tx.check_dependencies('install',name,apps,versions)
        versions['linuxdo-meego']=apps['linuxdo-meego']['version']
        tx.check_dependencies('install',name,apps,versions)
        with self.assertRaisesRegex(tx.Refused,'silisili'):
            tx.check_dependencies('remove','linuxdo-meego',apps,dict(versions,**{name:apps[name]['version']}))

    def test_digest_before_dpkg(self):
        deb=self.root/'guide.deb';deb.write_bytes(b'bad')
        with patch.object(tx,'output') as run,self.assertRaises(tx.Refused):
            tx.validate(deb,dict(bytes=3,sha256=hashlib.sha256(b'abc').hexdigest()))
        run.assert_not_called()

    def test_dependency_changes(self):
        with patch.object(tx,'output',return_value='Remv meego-guide [1]\nRemv other [1]'),self.assertRaises(tx.Refused):
            tx.simulate('remove','meego-guide',None)

    def test_recover_failed_upgrade(self):
        old=self.root/'backup.deb'
        with patch.object(subprocess,'run',side_effect=[subprocess.CalledProcessError(1,'dpkg'),None]) as run,\
             patch.object(tx.catalog,'installed',return_value={'meego-guide':'1'}),\
             patch.object(tx,'output',return_value=''), self.assertRaisesRegex(tx.Refused,'已恢复'):
            tx.apply('upgrade',dict(package='meego-guide',version='2'),'1',self.root/'new.deb',old)
        self.assertEqual(run.call_args.args[0],['/usr/bin/dpkg','-i',str(old)])
        self.assertFalse((self.root/'unfinished').exists())

    def test_failed_recovery_blocks_writes(self):
        with patch.object(subprocess,'run',side_effect=subprocess.CalledProcessError(1,'dpkg')),self.assertRaises(tx.Refused):
            tx.apply('install',dict(package='meego-guide',version='1'),'',self.root/'new.deb',None)
        self.assertTrue((self.root/'unfinished').exists())
        with self.assertRaisesRegex(tx.Refused,'未完成'):
            tx.run('install','meego-guide','2','0'*64,'','')
