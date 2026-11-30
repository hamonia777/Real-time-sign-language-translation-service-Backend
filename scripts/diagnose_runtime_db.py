import json
import os
from pathlib import Path

import pymysql
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

values = {key: os.environ.get(key, '') for key in ('DB_HOST', 'DB_PORT', 'DB_USER', 'DB_NAME')}
print('Runtime DB target:', json.dumps(values))
password = os.environ.get('DB_PASSWORD', '')
print('Runtime DB password configured:', bool(password))
url = make_url('mysql+pymysql://{DB_USER}:{password}@{DB_HOST}:{DB_PORT}/{DB_NAME}'.format(**values, password=password))
print('URL parsing preserves host/user/password:', url.host == values['DB_HOST'], url.username == values['DB_USER'], url.password == password)
try:
    with pymysql.connect(host=values['DB_HOST'], port=int(values['DB_PORT'] or '3306'), user=values['DB_USER'], password=password, database=values['DB_NAME'], connect_timeout=5, read_timeout=5) as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE(), CURRENT_USER()')
            print('Runtime DB authentication OK:', cursor.fetchone())
            cursor.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()')
            print('Existing table count:', cursor.fetchone()[0])
except pymysql.MySQLError as error:
    print('Runtime DB authentication failed:', error.args[0], error.args[1])

# Check only deployment environment backups for this same DB. Never print passwords.
deployment = Path('/deployment')
files = set(deployment.glob('.env*'))
for folder in deployment.glob('*backup*'):
    if folder.is_dir():
        files.update(folder.glob('.env*'))
        files.update(folder.glob('*.env'))
print('Deployment environment files:', [str(p.relative_to(deployment)) for p in sorted(files) if p.is_file()])
seen_passwords = {password}
for path in sorted(files):
    if not path.is_file():
        continue
    candidate = dotenv_values(path)
    if any(str(candidate.get(k, '')) != str(v) for k, v in values.items()):
        print('Backup has a different DB target:', str(path.relative_to(deployment)))
        continue
    saved_password = candidate.get('DB_PASSWORD')
    if not saved_password or saved_password in seen_passwords:
        continue
    seen_passwords.add(saved_password)
    try:
        with pymysql.connect(host=values['DB_HOST'], port=int(values['DB_PORT'] or '3306'), user=values['DB_USER'], password=saved_password, database=values['DB_NAME'], connect_timeout=5, read_timeout=5) as connection:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                print('Valid credential backup found:', str(path.relative_to(deployment)))
    except pymysql.MySQLError as error:
        print('Backup authentication failed:', str(path.relative_to(deployment)), error.args[0])
