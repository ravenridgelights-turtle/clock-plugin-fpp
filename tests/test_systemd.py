"""Use systemd's actual parser: generating plausible-looking text is not enough."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('systemd-analyze'), 'systemd parser required')
class ServiceDefinition(unittest.TestCase):
    def verify(self, plugin, data, logs):
        result = subprocess.run([sys.executable, str(ROOT/'scripts/unit.py'), plugin, data, logs],
                                text=True, capture_output=True, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            unit = Path(tmp)/'clock-plugin-fpp.service'
            unit.write_text(result.stdout)
            parsed = subprocess.run(['systemd-analyze', 'verify', '--man=no', str(unit)],
                                    capture_output=True, text=True, timeout=15)
        self.assertEqual(parsed.returncode, 0, parsed.stderr)
        return result.stdout

    def test_standard_fpp_media_path(self):
        text = self.verify('/home/fpp/media/plugins/clock-plugin-fpp',
                           '/home/fpp/media/plugindata/clock-plugin-fpp', '/home/fpp/media/logs')
        self.assertIn('WorkingDirectory=/home/fpp/media/plugins/clock-plugin-fpp\n', text)
        self.assertIn('CPUQuota=60%\n',text)
        self.assertIn('Nice=10\n',text)
        self.assertIn('MemoryMax=160M\n',text)

    def test_relocated_path_with_spaces_and_literal_percent(self):
        text = self.verify('/media/Show Storage 100%/plugins/clock-plugin-fpp',
                           '/media/Show Storage 100%/plugindata/clock-plugin-fpp', '/media/Show Storage 100%/logs')
        self.assertIn('WorkingDirectory=/media/Show Storage 100%%/plugins/clock-plugin-fpp\n', text)
