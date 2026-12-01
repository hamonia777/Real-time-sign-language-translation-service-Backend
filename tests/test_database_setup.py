"""Fresh DB configuration must survive subsequent deployments unchanged."""
import importlib.util
import json
from pathlib import Path
import stat
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'prepare_database.py'


class DatabaseSetupTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), 'Database preparation script has not been implemented')
        spec = importlib.util.spec_from_file_location('prepare_database', SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.original = 'DB_HOST=old.example\nDB_PORT=32065\nDB_USER=old_user\nDB_PASSWORD=old-test\nDB_NAME=old_db\nJWT_SECRET_KEY=keep-this-value\nTOKEN_ENCRYPTION_KEY=keep-this-too\nKAKAO_REST_API_KEY=unchanged\n'
        (self.directory / '.env').write_text(self.original)

    def test_prepares_fresh_database_and_preserves_other_configuration(self):
        result = self.module.prepare_database(self.directory)
        values = dict(line.split('=', 1) for line in (self.directory / '.env').read_text().splitlines() if '=' in line)
        self.assertEqual(values['DB_HOST'], 'mysql')
        self.assertEqual(values['DB_PORT'], '3306')
        self.assertEqual(values['DB_USER'], 'signlab_app')
        self.assertEqual(values['DB_NAME'], 'signlab')
        self.assertEqual(values['JWT_SECRET_KEY'], 'keep-this-value')
        self.assertEqual(values['TOKEN_ENCRYPTION_KEY'], 'keep-this-too')
        self.assertEqual(values['KAKAO_REST_API_KEY'], 'unchanged')
        password = (self.directory / 'secrets' / 'mysql-app-password').read_text()
        root_password = (self.directory / 'secrets' / 'mysql-root-password').read_text()
        self.assertGreaterEqual(len(password), 32)
        self.assertNotEqual(password, root_password)
        self.assertEqual(values['DB_PASSWORD'], password)
        health = (self.directory / 'secrets' / 'mysql-health.cnf').read_text()
        self.assertIn('password=' + password + '\n', health)
        self.assertIn('database=signlab\n', health)
        self.assertNotIn(password, json.dumps(result))
        self.assertNotIn(root_password, json.dumps(result))
        self.assertEqual((self.directory / result['backup']).read_text(), self.original)

    def test_redeploy_reuses_passwords_and_database_settings(self):
        self.module.prepare_database(self.directory)
        files = [self.directory / '.env', *sorted((self.directory / 'secrets').iterdir())]
        before = {p: p.read_bytes() for p in files}
        result = self.module.prepare_database(self.directory, existing_database=True)
        self.assertIsNone(result['backup'])
        self.assertTrue(all(p.read_bytes() == value for p, value in before.items()))
        self.assertEqual(len(list(self.directory.glob('.env.before-database-recovery-*'))), 1)

    def test_missing_secrets_on_existing_database_do_not_generate_new_passwords(self):
        with self.assertRaisesRegex(RuntimeError, 'secret'):
            self.module.prepare_database(self.directory, existing_database=True)
        self.assertEqual((self.directory / '.env').read_text(), self.original)
        self.assertFalse((self.directory / 'secrets').exists())

    def test_secret_directory_and_backup_are_private(self):
        result = self.module.prepare_database(self.directory)
        self.assertEqual(stat.S_IMODE((self.directory / 'secrets').stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.directory / result['backup']).stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((self.directory / '.env').stat().st_mode), 0o600)

    def test_missing_application_configuration_fails_before_creating_secrets(self):
        (self.directory / '.env').unlink()
        with self.assertRaises(FileNotFoundError):
            self.module.prepare_database(self.directory)
        self.assertFalse((self.directory / 'secrets').exists())
