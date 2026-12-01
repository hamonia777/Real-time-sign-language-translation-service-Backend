"""Publish initial configuration atomically without replacing an existing .env."""
import os
from pathlib import Path
import sys
import tempfile


def install_initial_environment(directory: Path, content: bytes) -> bool:
    directory = Path(directory)
    environment = directory / '.env'
    if environment.exists() or environment.is_symlink():
        return False
    descriptor, temporary = tempfile.mkstemp(prefix='.env.initial-', dir=directory)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, environment)
            return True
        except FileExistsError:
            return False
    finally:
        os.unlink(temporary)


if __name__ == '__main__':
    install_initial_environment(Path(sys.argv[1]), sys.stdin.buffer.read())
