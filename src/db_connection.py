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
