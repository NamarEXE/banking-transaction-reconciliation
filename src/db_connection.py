import os
import psycopg


def get_connection():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="banking_reconciliation",
        user="reconciliation_app",
        password=os.environ["PGPASSWORD"]
    )


def test_database_connection():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            result = cursor.fetchone()
            print('Connected to database:', result[0])


if __name__ == "__main__":
    test_database_connection()