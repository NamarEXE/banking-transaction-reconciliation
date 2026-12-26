import os
import psycopg


def get_connection():
    host=os.getenv('DB_HOST','localhost')
    port=int(os.getenv('DB_PORT','5432'))
    dbname=os.environ["DB_NAME"]
    user=os.getenv('DB_USER','reconciliation_app')
    password=os.environ["PGPASSWORD"]


    if(dbname.strip() == ''):
        raise ValueError('dbname is EMPTY')


    return psycopg.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password
    )


def test_database_connection():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            result = cursor.fetchone()
            print('Connected to database:', result[0])


if __name__ == "__main__":
    test_database_connection()