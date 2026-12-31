import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import catalog, launch
from src import desktop


class AdapterTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(set(desktop.FILES),catalog.DESKTOP)
        paths=[v for files in desktop.FILES.values() for v in files.values()]
        self.assertEqual(len(paths),len(set(paths)))
        for path in paths:
            self.assertIn(Path(path).parts[0],('qml','desktop'))
            self.assertNotIn('..',Path(path).parts)
        self.assertNotIn('desktop/Deck.qml',paths)
        self.assertNotIn('desktop/Shot.qml',paths)

    def test_invalid_deb_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(desktop.subprocess,'Popen') as run:
            src=Path(tmp)
            (src/'ibaotv-meego_arm64.deb').write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError,'unexpected package'):
                desktop.collect(src,src/'out')
            run.assert_not_called()

    def test_capture_overlay_survives_removal(self):
        source='source:"file:///opt/screenshot-meego/ui/Overlay.qml"'
        result=launch.change('N9Compositor.qml',source)
        self.assertIn('/opt/meego-store/desktop/Overlay.qml',result)
        self.assertNotIn('/opt/screenshot-meego/',result)
        with self.assertRaises(RuntimeError):launch.change('N9Compositor.qml',source+source)

    def test_unknown_layout_refused(self):
        with patch.object(launch,'digest',return_value='invalid'):
            for unit in ('shell','compositor'):
                with self.assertRaises(RuntimeError):launch.compose(unit)
