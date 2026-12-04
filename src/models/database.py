import os
import pyodbc


def get_connection():

    connection_string = os.getenv(
        "COURSECOMPASS_DB_CONNECTION",
        r"DRIVER={ODBC Driver 17 for SQL Server};"
        r"SERVER=(localdb)\MSSQLLocalDB;"
        r"DATABASE=CourseCompassDB;"
        r"Trusted_Connection=yes;"
        r"Encrypt=no;"
    )

    return pyodbc.connect(connection_string, timeout=5)