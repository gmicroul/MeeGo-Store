import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import catalog


class ReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)/'verified'
        self.index = (catalog.APP/'index.json').read_bytes()
        self.sig = (catalog.APP/'index.json.sig').read_bytes()
        self.enterContext(patch.object(catalog, 'CACHE', self.cache))
        versions = {'utdeck-meego':'0.3.99-1', 'screenshot-meego':'1.0-1+meego5.1',
                    'ibaotv-meego':'0.10.0-1'}
        self.enterContext(patch.object(catalog, 'installed', return_value=versions))
        self.remote = self.enterContext(patch.object(catalog, 'online', return_value=(self.index,self.sig)))

    def read(self, force=True):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            catalog.run(force)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def test_online_and_cached(self):
        before, after = self.read()
        self.assertEqual((before['source'],after['source']),('bundled','github'))
        self.assertEqual(self.cache.read_bytes(),self.sig+self.index)
        self.assertEqual(self.cache.stat().st_mode & 0o777,0o600)
        self.assertEqual(self.read(False)[0]['source'],'cache')
        self.remote.assert_called_once()

    def test_offline(self):
        self.remote.side_effect = OSError()
        result = self.read()[-1]
        self.assertTrue(result['warning'])
        self.assertEqual(result['source'],'bundled')

    def test_extensions_require_new_desktop(self):
        for enabled in (False,True):
            with patch.object(catalog,'EXTENSIONS_ENABLED',enabled):
                rows = {a['package']:a for a in self.read()[-1]['rows']}
            for name, task in [('linuxdo-meego','LINUX DO'),('notes-clipboard-meego','Notes')]:
                self.assertEqual(rows[name]['available'],enabled)
                self.assertEqual(rows[name]['extensionTask'],task)
                self.assertEqual(rows[name]['missing'],[])
            self.assertTrue(rows['meego-store']['available'])

    def test_silisili_desktop_support(self):
        for versions, enabled, allowed, missing in [
            ({},True,False,[]),
            ({'n9-store-v6':'1.0.0-1+meego6.2'},True,False,[]),
            ({'n9-store-v6':'1.0.0-1+meego6.4'},True,True,[]),
            ({'n9-settings':'1.0.0-1+meego6.1'},False,False,[]),
            ({'n9-settings':'1.0.0-1+meego6.1'},True,True,['linuxdo-meego']),
        ]:
            with patch.object(catalog,'SILISILI_ENABLED',enabled), patch.object(catalog,'installed',return_value=versions):
                row=next(a for a in self.read()[-1]['rows'] if a['package']=='silisili-meego')
            self.assertEqual(row['available'],allowed)
            self.assertEqual(bool(row['reason']),not allowed)
            self.assertEqual([a['package'] for a in row['missing']],missing)
            self.assertEqual(row['extensionTask'],'silisili')

    def test_no_cache_replacement_on_invalid_signature(self):
        self.read()
        self.remote.return_value = (self.index+b' ',self.sig)
        result = self.read()[-1]
        self.assertEqual(result['source'],'cache')
        self.assertIn('校验失败',result['warning'])
        self.assertEqual(self.cache.read_bytes(),self.sig+self.index)

    def test_corrupt_cache(self):
        self.cache.write_bytes(self.sig+b'{}')
        self.assertEqual(self.read(False)[0]['source'],'bundled')
        self.assertEqual(self.cache.read_bytes(),self.sig+self.index)

    def test_version_comparison(self):
        rows = self.read()[-1]['rows']
        self.assertEqual([a['package'] for a in rows if a['newer']],['utdeck-meego'])
        self.assertTrue(all('url' not in a for a in rows))
        self.assertEqual([a['package'] for a in rows if a['requiresWine']],['screenshot-meego'])

    def test_rollback_and_conflict(self):
        old = catalog.verify(self.index,self.sig)
        for rev in (old['revision'],old['revision']+1):
            with patch.object(catalog,'verify',side_effect=[dict(old,revision=rev),old]):
                self.remote.return_value = (b'other',self.sig)
                self.assertIn('校验失败',self.read()[-1]['warning'])
                self.assertFalse(self.cache.exists())


if __name__=='__main__':
    unittest.main()
