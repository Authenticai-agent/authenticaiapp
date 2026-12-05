"""Keep internal error details out of API responses and logs."""
import logging
import re
import uuid

logger = logging.getLogger("authenticai.errors")

# Query-string credentials (e.g. OpenWeather's appid=...) appear in httpx
# error messages, which include the full request URL.
_SECRET_PARAM = re.compile(
    r"(?i)\b(appid|api_?key|apikey|key|token|access_token|secret|password|map_key)=[^&\s'\"<>]+"
)
_BEARER = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")
_DB_URL_PASSWORD = re.compile(r"(postgres(?:ql)?://[^:/\s]+:)[^@\s]+@")


def redact(text: str) -> str:
    """Mask credentials that may be embedded in an error string."""
    text = _SECRET_PARAM.sub(lambda m: f"{m.group(1)}=REDACTED", str(text))
    text = _BEARER.sub(r"\1REDACTED", text)
    return _DB_URL_PASSWORD.sub(r"\1REDACTED@", text)


def public_error(exc: BaseException) -> str:
    """Log the full (redacted) error and return a safe reference for clients."""
    ref = uuid.uuid4().hex[:8]
    logger.error("error ref=%s %s: %s", ref, type(exc).__name__, redact(str(exc)))
    return f"internal error (ref {ref})"


class RedactingFilter(logging.Filter):
    """Logging filter that masks credentials in every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        cleaned = redact(message)
        if cleaned != message:
            record.msg, record.args = cleaned, ()
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """One log format for the app, with credential redaction on every handler."""
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s level=%(levelname)s logger=%(name)s %(message)s",
        )
    redactor = RedactingFilter()
    names = [None, "authenticai", "uvicorn", "uvicorn.error", "uvicorn.access"]
    for name in names:
        for handler in logging.getLogger(name).handlers:
            if not any(isinstance(f, RedactingFilter) for f in handler.filters):
                handler.addFilter(redactor)
