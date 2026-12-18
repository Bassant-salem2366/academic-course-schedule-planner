import os
import pyodbc


def build_connection_string():
    explicit_conn = os.getenv("COURSECOMPASS_DB_CONNECTION", "").strip()
    if explicit_conn:
        return explicit_conn

    server = os.getenv("DB_SERVER", r"(localdb)\MSSQLLocalDB")
    database = os.getenv("DB_NAME", "CourseCompassDB")
    driver = os.getenv("DB_DRIVER", "{ODBC Driver 17 for SQL Server}")

    return (
        f"DRIVER={driver};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )


def get_connection(timeout=5, autocommit=False):
    return pyodbc.connect(
        build_connection_string(),
        timeout=timeout,
        autocommit=autocommit,
    )