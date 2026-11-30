
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import (
    DB_HOST,
    DB_PORT,
    DB_USER,
    DB_PASSWORD,
    DB_NAME
)

pool = ConnectionPool(
    kwargs={
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "dbname": DB_NAME,
        "row_factory": dict_row
    },
    min_size=1,
    max_size=5,
    open=False
)
