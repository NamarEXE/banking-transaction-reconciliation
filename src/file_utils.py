import hashlib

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





