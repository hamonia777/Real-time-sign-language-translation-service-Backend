"""Read-only root probe using a temporary instance-only recipient key."""
import base64
import json
import os
from pathlib import Path
import ssl
import sys
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from dotenv import dotenv_values
import pymysql

assert PROBE_PAYLOAD['version'] == 2
key_path = Path('/recovery/root-probe-key.pem')
if PROBE_PAYLOAD['phase'] == 'prepare':
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    print('ROOT_PROBE_PUBLIC_KEY ' + base64.b64encode(public).decode(), flush=True)
    sys.exit(0)

assert PROBE_PAYLOAD['phase'] == 'inspect'
assert key_path.is_file() and time.time() - key_path.stat().st_mtime < 14400
key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
body = key.decrypt(base64.b64decode(PROBE_PAYLOAD['ciphertext']), padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=b'signlab-root-probe-v2'))
payload = json.loads(body)
assert payload['purpose'] == 'diagnose_root' and time.time() < payload['expires']
assert len(payload['passwords']) == 2
values = dotenv_values('/deployment/.env')
assert values['DB_HOST'] == payload['host'] == '155.230.235.248'
assert int(values['DB_PORT']) == payload['port'] == 32065

any_success = False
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
                any_success = True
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
if not any_success:
    key_path.unlink()
