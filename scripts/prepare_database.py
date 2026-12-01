"""Prepare persistent MySQL secrets and only the application's DB settings."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile


VOLUME_NAME = 'signlab_mysql_data'
PASSWORD_FILES = ('mysql-app-password', 'mysql-root-password')


def _password(path: Path) -> str:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RuntimeError('Database secret must be a regular file')
    if not path.exists():
        value = 'Aa9_' + secrets.token_urlsafe(32)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    value = path.read_text().removesuffix('\n')
    if len(value) < 32 or not re.fullmatch(r'[A-Za-z0-9_-]+', value):
        raise RuntimeError('Database secret file is empty or invalid; restore the saved secret')
    path.chmod(0o444)
    return value


def prepare_database(directory: Path, existing_database: bool = False) -> dict:
    directory = Path(directory)
    environment = directory / '.env'
    if environment.is_symlink() or not environment.is_file():
        raise FileNotFoundError('Existing application .env configuration is required')
    secret_directory = directory / 'secrets'
    paths = [secret_directory / name for name in PASSWORD_FILES]
    if secret_directory.is_symlink():
        raise RuntimeError('Database secret directory must not be a symlink')
    if existing_database and not all(p.is_file() and p.stat().st_size for p in paths):
        raise RuntimeError('Existing database storage has missing secrets; restore the saved secret files')
    secret_directory.mkdir(mode=0o700, exist_ok=True)
    secret_directory.chmod(0o700)
    application_password = _password(paths[0])
    _password(paths[1])
    health = secret_directory / 'mysql-health.cnf'
    if health.is_symlink():
        raise RuntimeError('Database health configuration must not be a symlink')
    health_content = '[client]\nprotocol=TCP\nhost=127.0.0.1\nport=3306\nuser=signlab_app\ndatabase=signlab\npassword=' + application_password + '\n'
    if not health.is_file() or health.read_text() != health_content:
        descriptor, health_temporary = tempfile.mkstemp(prefix='.health-', dir=secret_directory)
        try:
            with os.fdopen(descriptor, 'w') as stream:
                stream.write(health_content)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(health_temporary, 0o444)
            os.replace(health_temporary, health)
        finally:
            if os.path.exists(health_temporary):
                os.unlink(health_temporary)
    settings = {'DB_HOST': 'mysql', 'DB_PORT': '3306', 'DB_USER': 'signlab_app', 'DB_NAME': 'signlab', 'DB_PASSWORD': application_password}
    original = environment.read_text()
    pending = dict(settings)
    updated = []
    pattern = re.compile(r'^\s*(?:export\s+)?(DB_HOST|DB_PORT|DB_USER|DB_NAME|DB_PASSWORD)\s*=')
    for line in original.splitlines(keepends=True):
        match = pattern.match(line)
        if not match:
            updated.append(line)
        elif match.group(1) in pending:
            key = match.group(1)
            updated.append(f'{key}={pending.pop(key)}\n')
    if updated and not updated[-1].endswith('\n'):
        updated[-1] += '\n'
    updated.extend(f'{key}={value}\n' for key, value in pending.items())
    replacement = ''.join(updated)
    backup = None
    if replacement != original:
        metadata = environment.stat()
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup_path = directory / ('.env.before-database-recovery-' + stamp)
        shutil.copy2(environment, backup_path)
        backup_path.chmod(0o600)
        backup = backup_path.name
        descriptor, temporary = tempfile.mkstemp(prefix='.env.new-', dir=directory)
        try:
            with os.fdopen(descriptor, 'w') as stream:
                stream.write(replacement)
                stream.flush()
                os.fsync(stream.fileno())
            current = os.stat(temporary)
            if (current.st_uid, current.st_gid) != (metadata.st_uid, metadata.st_gid):
                os.chown(temporary, metadata.st_uid, metadata.st_gid)
            os.chmod(temporary, 0o600)
            os.replace(temporary, environment)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    environment.chmod(0o600)
    return {'database': 'signlab', 'user': 'signlab_app', 'backup': backup, 'existing_database': existing_database, 'configured': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path('.'))
    args = parser.parse_args()
    volumes = subprocess.run(['docker', 'volume', 'ls', '--format', '{{.Name}}'], capture_output=True, text=True, check=True)
    exists = VOLUME_NAME in volumes.stdout.splitlines()
    print(json.dumps(prepare_database(args.directory, existing_database=exists)))


if __name__ == '__main__':
    main()
