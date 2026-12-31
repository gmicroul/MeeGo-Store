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

    def test_origin(self):
        p=dict(package='meego-guide',status='available',release='guide-v1.0.0')
        self.assertTrue(tx.catalog.asset_url(p).endswith('/guide-v1.0.0/meego-guide_arm64.deb'))
        for fields in (dict(package='utdeck-meego'),dict(release='../v1'),dict(status='pending')):
            with self.assertRaises(ValueError):tx.catalog.asset_url(p|fields)
        for url in ('http://github.com/','https://github.com.example/','https://example.org/'):
            with self.assertRaises(ValueError):tx.catalog.GithubOnly().redirect_request(None,None,302,'',{},url)

    def test_plan(self):
        tx.plan('upgrade','meego-guide','1.9','1.10')
        tx.plan('install','meego-guide','','1.0')
        tx.plan('remove','meego-guide','1.0','1.1')
        for args in [('upgrade','meego-guide','2','1'),('remove','meego-store','1','2'),
                     ('remove','screenshot-meego','1','2'),('install','meego-guide','1','1')]:
            with self.assertRaises(tx.Refused):tx.plan(*args)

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
