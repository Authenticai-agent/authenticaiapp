"""Shared settings for outbound HTTP calls to third-party APIs."""
import httpx

# Connect failures and connect timeouts are retried with exponential backoff
# (0.5s, 1s) by the transport. Requests that reached the server are never
# retried, so non-idempotent POSTs are not sent twice.
CONNECT_RETRIES = 2
DEFAULT_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def retrying_client(**kwargs) -> httpx.AsyncClient:
    """Return an AsyncClient with connect retries and explicit timeouts."""
    kwargs.setdefault("timeout", DEFAULT_TIMEOUT)
    kwargs.setdefault("transport", httpx.AsyncHTTPTransport(retries=CONNECT_RETRIES))
    return httpx.AsyncClient(**kwargs)
