"""Initial manual setup must never replace existing server credentials."""
import importlib.util
from pathlib import Path
import tempfile
import unittest


class InitialEnvironmentTests(unittest.TestCase):
    def setUp(self):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'install_initial_environment.py'
        self.assertTrue(script.is_file(), 'Safe initial environment installer is missing')
        spec = importlib.util.spec_from_file_location('install_initial_environment', script)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def test_existing_server_configuration_is_preserved(self):
        environment = self.directory / '.env'
        environment.write_bytes(b'SERVER_SECRET=preserve\n')
        self.assertFalse(self.module.install_initial_environment(self.directory, b'LOCAL_SECRET=ignore\n'))
        self.assertEqual(environment.read_bytes(), b'SERVER_SECRET=preserve\n')

    def test_initial_install_is_private_and_does_not_leave_partial_files(self):
        self.assertTrue(self.module.install_initial_environment(self.directory, b'FIRST_SETUP=test\n'))
        environment = self.directory / '.env'
        self.assertEqual(environment.read_bytes(), b'FIRST_SETUP=test\n')
        self.assertEqual(environment.stat().st_mode & 0o777, 0o600)
        self.assertEqual([p.name for p in self.directory.iterdir()], ['.env'])
