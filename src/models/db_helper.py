try:
    from src.db import build_connection_string, get_connection
except ImportError:
    from db import build_connection_string, get_connection

CONN_STR = build_connection_string()

__all__ = ["CONN_STR", "get_connection"]