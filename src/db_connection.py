import os
import psycopg


def get_connection() -> psycopg.Connection:
    """Establish a PostgreSQL connection using environment configuration.

    The caller is responsible for managing the connection lifecycle.

    Returns:
        An active PostgreSQL connection.

    Raises:
        KeyError: If a required environment variable is missing.
        ValueError: If the configured database name is blank.
        psycopg.OperationalError: If the database connection cannot
            be established.
    """
    host=os.getenv('DB_HOST', 'localhost')
    port=int(os.getenv('DB_PORT', '5432'))
    dbname=os.environ["DB_NAME"]
    user=os.getenv('DB_USER', 'reconciliation_app')
    password=os.environ["PGPASSWORD"]

    if dbname.strip() == '':
        raise ValueError('dbname is EMPTY')

    return psycopg.connect(
        host = host,
        port = port,
        dbname = dbname,
        user = user,
        password = password
    )
