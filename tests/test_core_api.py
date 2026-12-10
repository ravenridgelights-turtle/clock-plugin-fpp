"""FPP's API discovery includes root api.php in a function WITHOUT $settings.

The clock's old standalone handler exited with 403 at this boundary, making
unrelated core file/settings/plugin endpoints unusable. An exit can return 0,
so require a marker AFTER inclusion rather than checking process exit alone.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('php'), 'PHP interpreter required; exercised in CI')
class FppCoreApiDiscovery(unittest.TestCase):
    def test_discovery_without_local_settings_never_exits_or_changes_response(self):
        code = r'''
        http_response_code(200);
        function collectClockEndpointsLikeFpp() {
            require $GLOBALS['clockApiFixture'];
            return getEndpointsclockpluginfpp();
        }
        $clockApiFixture = $argv[1];
        $_SERVER['REQUEST_METHOD'] = 'GET';
        putenv('TURTLE_CLOCK_SOCKET=/nonexistent/clock-test/control.sock');
        ob_start();
        $endpoints = collectClockEndpointsLikeFpp();
        $output = ob_get_clean();
        if ($output !== '' || http_response_code() !== 200 || $endpoints !== []) {
            fwrite(STDERR, 'Plugin altered an unrelated FPP API response.');
            exit(1);
        }
        echo "FPP core API discovery passed\n";
        '''
        result = subprocess.run(['php', '-r', code, str(ROOT/'api.php')], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'FPP core API discovery passed\n',
                         'FPP must continue AFTER including the plugin, including before its service is installed.')

    def test_root_registration_file_is_not_a_page_handler(self):
        source = (ROOT/'api.php').read_text()
        self.assertNotIn('stream_socket_client', source)
        self.assertNotIn('http_response_code(', source)
        self.assertTrue((ROOT/'clock-api.php').is_file())


if __name__ == '__main__':
    unittest.main()
