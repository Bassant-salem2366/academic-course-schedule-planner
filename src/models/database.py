try:
    from src.db import build_connection_string, get_connection
except ImportError:
    from db import build_connection_string, get_connection

__all__ = ["build_connection_string", "get_connection"]