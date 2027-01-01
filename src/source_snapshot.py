import hashlib
from pathlib import Path

def read_source_snapshot(file_path: str | Path) -> bytes:
    """Read a source file into an immutable byte snapshot.

    Args:
        file_path: Original source file path.

    Returns:
        A snapshot of bytes that represent the original file.

    Raises:
        FileNotFoundError: If the source file does not exist.
    """
    if not Path(file_path).exists():
        raise FileNotFoundError('File Could Not Be Found')

    document = Path(file_path)
    content = document.read_bytes()
    return content


def calculate_snapshot_hash(snapshot: bytes) -> str:
    """Calculate the SHA-256 digest of a source snapshot.

    Args:
        snapshot: Original source file contents in bytes.

    Returns:
        A 64-character lowercase hexadecimal SHA-256 digest.
    """
    file_hash = hashlib.sha256()
    file_hash.update(snapshot)
    return file_hash.hexdigest()
