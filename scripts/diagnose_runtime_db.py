import json
import os

import pymysql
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
