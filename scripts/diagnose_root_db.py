"""Read-only administrator authentication check, run inside the existing EC2 image."""
import base64
import json
import os
import ssl
import sys

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import pymysql

assert PROBE_PAYLOAD['version'] == 1
master = base64.urlsafe_b64decode(os.environ['TOKEN_ENCRYPTION_KEY'])
salt = base64.urlsafe_b64decode(PROBE_PAYLOAD['salt'])
key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b'signlab-production-root-probe-v1').derive(master)
try:
    payload = json.loads(Fernet(base64.urlsafe_b64encode(key)).decrypt(PROBE_PAYLOAD['token'].encode(), ttl=1800))
except InvalidToken:
    sys.exit('Diagnostic payload authentication failed; no DB login attempted.')
assert payload['purpose'] == 'diagnose_root'
assert payload['host'] == os.environ['DB_HOST'] == '155.230.235.248'
assert payload['port'] == int(os.environ['DB_PORT']) == 32065
assert len(payload['passwords']) == 2

for index, password in enumerate(payload['passwords'], 1):
    result = {'candidate': index, 'account': 'root', 'auth': False, 'source': 'production_ec2'}
    for mode in ('existing_app', 'workbench_tls'):
        options = {}
        if mode == 'workbench_tls':
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            options['ssl'] = context
        try:
            with pymysql.connect(host=payload['host'], port=payload['port'], user='root', password=password, connect_timeout=5, read_timeout=5, **options) as connection:
                result.update(auth=True, mode=mode)
                with connection.cursor() as cursor:
                    cursor.execute('SELECT CURRENT_USER(), VERSION()')
                    result['server_identity'] = cursor.fetchone()
                    try:
                        cursor.execute('SELECT User,Host,plugin,account_locked,password_expired FROM mysql.user WHERE User IN (%s,%s)', ('kgygemini', 'root'))
                        result['account_metadata'] = [dict(zip(('user', 'host', 'plugin', 'locked', 'expired'), row)) for row in cursor.fetchall()]
                        cursor.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s', ('min0105',))
                        result['application_table_count'] = cursor.fetchone()[0]
                    except pymysql.MySQLError as error:
                        result['metadata_error_code'] = error.args[0]
            break
        except pymysql.MySQLError as error:
            result[mode + '_error_code'] = error.args[0]
    print('ROOT_DIAGNOSTIC ' + json.dumps(result), flush=True)
