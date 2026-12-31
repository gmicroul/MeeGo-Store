import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import store


class CatalogTests(unittest.TestCase):
    def test_preview(self):
        data = store.verify()
        self.assertTrue(data['packages'])
        for row in data['packages']:
            if row['package'] in ('meego-guide','meego-store'):
                self.assertEqual(row['status'],'available')
                self.assertIn('release',row)
            else:
                self.assertEqual(row['status'], 'pending')
            self.assertNotIn('url', row)

    def test_changed_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / 'index.json'
            index.write_bytes(store.INDEX.read_bytes() + b' ')
            with self.assertRaises(subprocess.CalledProcessError):
                store.verify(index, store.SIG)

    def test_missing_runtime_is_rejected(self):
        data = json.loads(store.INDEX.read_bytes())
        app = data['packages'][0]
        app['depends'] = 'missing-meego (= 1.2)'
        with patch.object(store, 'verify_signature', return_value=data):
            with self.assertRaisesRegex(ValueError, 'unresolved dependency'):
                store.verify()

    def test_refuse_published_release(self):
        batch = store.manifest()['batch']
        release = {'tag_name':batch,'draft':False,'id':1234,'target_commitish':'abc'}
        replies = [{'sha':'abc'}, {'permissions':{'push':True}}, [release], release]
        def mock_stage(src, target):
            target.mkdir()
            (target/'example.deb').touch()
            return {'batch':batch}
        with patch.object(store, 'output', side_effect=['','abc']), \
             patch.object(store, 'stage', side_effect=mock_stage), \
             patch.object(store, 'api', side_effect=replies), \
             patch.object(subprocess, 'run') as upload:
            with self.assertRaisesRegex(ValueError, 'expected a draft'):
                store.draft(None)
            upload.assert_not_called()

    def test_draft_and_retry(self):
        batch = store.manifest()['batch']
        release = {'tag_name':batch,'draft':True,'id':1234,'target_commitish':'abc','assets':[]}
        releases = []
        def mock_stage(src, target):
            target.mkdir()
            (target/'test.deb').write_bytes(b'example')
            return {'batch':batch}
        def mock_api(path):
            return {'/commits/main':{'sha':'abc'},'':{'permissions':{'push':True}},
                    '/releases?per_page=100':releases,'/releases/1234':release}[path]
        def mock_output(*args):
            if args[0]=='git':
                return '' if args[1]=='status' else 'abc'
            self.assertIn('draft=true',args)
            self.assertIn('tag_name='+batch,args)
            self.assertFalse(releases)
            releases.append(release)
            return json.dumps(release)
        def mock_upload(args,check):
            self.assertEqual(args[:4], ['gh','release','upload',batch])
            self.assertEqual(args[-2:], ['-R',store.REPO])
            path=args[4]
            digest='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()
            release['assets'].append({'name':path.name,'size':path.stat().st_size,'state':'uploaded','digest':digest})
        with patch.object(store,'stage',side_effect=mock_stage), \
             patch.object(store,'api',side_effect=mock_api), \
             patch.object(store,'output',side_effect=mock_output), \
             patch.object(subprocess,'run',side_effect=mock_upload) as upload:
            store.draft(None)
            store.draft(None)
            release['assets'][0]['digest']='sha256:invalid'
            with self.assertRaisesRegex(ValueError, 'remote checksum'):
                store.draft(None)
            upload.assert_called_once()
