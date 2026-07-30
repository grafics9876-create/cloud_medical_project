import os
import pyodbc


def get_db_connection():
    conn = pyodbc.connect(
        os.getenv("DB_CONNECTION_STRING")
    )
    return conn