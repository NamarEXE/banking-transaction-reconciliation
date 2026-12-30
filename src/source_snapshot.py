import hashlib
from pathlib import Path

def read_source_snapshot(file_path):

    if not (Path(file_path).exists()):
        raise FileNotFoundError('File Could Not Be Found')

    document = Path(file_path)
    content = document.read_bytes()
    return content


def calculate_snapshot_hash(snapshot):
    file_hash = hashlib.sha256()
    file_hash.update(snapshot)
    return file_hash.hexdigest()