import hashlib
from pathlib import Path


def calcular_sha256(path, chunk_size=1024 * 1024):
    path = Path(path)
    sha256 = hashlib.sha256()

    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            sha256.update(chunk)

    return sha256.hexdigest()
