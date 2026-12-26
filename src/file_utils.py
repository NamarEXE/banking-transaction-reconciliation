import hashlib
from pathlib import Path

def calculate_file_hash(path):

    file_hash = hashlib.sha256()

    with open(path, "rb") as file:

        while chunk := file.read(8192):
            file_hash.update(chunk)

        return file_hash.hexdigest()


if __name__ == "__main__":

    bank_hash = calculate_file_hash("data/raw/bank_transactions.csv")

    payment_hash = calculate_file_hash("data/raw/payment_transactions.json")

    print("BANK SHA-256:", bank_hash)
    print("PAYMENT SHA-256:", payment_hash)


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


