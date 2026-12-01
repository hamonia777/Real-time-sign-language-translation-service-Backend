import json
from pathlib import Path
import shutil
import subprocess

memory = {}
for line in Path('/proc/meminfo').read_text().splitlines():
    key, value = line.split(':', 1)
    if key in ('MemTotal', 'MemAvailable', 'SwapTotal', 'SwapFree'):
        memory[key] = int(value.strip().split()[0]) // 1024
disk = shutil.disk_usage('/opt/sign-backend')
print('CAPACITY ' + json.dumps({'memory_mib': memory, 'disk_gib': {'total': round(disk.total / 2**30, 2), 'free': round(disk.free / 2**30, 2)}}))
videos = Path('/opt/sign-backend/videos')
files = [p for p in videos.rglob('*') if p.is_file()] if videos.exists() else []
print('VIDEOS ' + json.dumps({'count': len(files), 'sample': [p.name for p in files[:6]]}, ensure_ascii=False))
for command in (['docker', 'ps', '-a', '--format', '{{.Names}} {{.Status}}'], ['docker', 'system', 'df']):
    result = subprocess.run(command, capture_output=True, text=True)
    print('DOCKER_STATUS ' + result.stdout.strip()[:2200])
result = subprocess.run(['docker', 'volume', 'inspect', 'signlab_mysql_data'], capture_output=True)
print('EXISTING_SIGNLAB_DB_VOLUME ' + str(result.returncode == 0))
