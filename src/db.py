import os
import pyodbc


def get_connection():
    server = os.getenv("DB_SERVER", r"(localdb)\MSSQLLocalDB")
    database = os.getenv("DB_NAME", "CourseCompassDB")
    driver = os.getenv("DB_DRIVER", "{ODBC Driver 17 for SQL Server}")

    conn_str = (
        f"DRIVER={driver};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=False)