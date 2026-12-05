"""Small shared Postgres connection pool for the routes that use psycopg2 directly.

Before this, every request opened a fresh connection (a TLS handshake to
Supabase each time) and leaked it whenever the handler raised before
reaching conn.close(). `connect()` keeps the old call shape: the returned
object behaves like a psycopg2 connection, and close() hands it back to the
pool. If a handler never calls close() (an exception path), the connection
is returned when the wrapper is garbage collected.
"""
import logging
import threading

import psycopg2
from psycopg2 import pool as pg_pool

logger = logging.getLogger("authenticai.db")

MIN_CONN = 1
MAX_CONN = 5
CONNECT_TIMEOUT_S = 5

_pools: dict = {}
_lock = threading.Lock()


def _get_pool(db_url: str) -> pg_pool.ThreadedConnectionPool:
    with _lock:
        p = _pools.get(db_url)
        if p is None or p.closed:
            p = pg_pool.ThreadedConnectionPool(
                MIN_CONN, MAX_CONN, db_url, connect_timeout=CONNECT_TIMEOUT_S
            )
            _pools[db_url] = p
        return p


class PooledConnection:
    def __init__(self, pool, conn):
        self._pool = pool
        self._conn = conn

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def close(self):
        conn, self._conn = self._conn, None
        if conn is None:
            return
        try:
            broken = conn.closed != 0
            if not broken and conn.status != psycopg2.extensions.STATUS_READY:
                conn.rollback()  # never hand a half-finished transaction to the next request
            self._pool.putconn(conn, close=broken)
        except Exception:
            logger.warning("dropping a database connection that could not be reset")
            try:
                self._pool.putconn(conn, close=True)
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        if getattr(self, "_conn", None) is not None:
            self.close()


def connect(db_url: str) -> PooledConnection:
    p = _get_pool(db_url)
    return PooledConnection(p, p.getconn())
