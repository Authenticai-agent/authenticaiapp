import os
import sys

import pytest

# Tests must never talk to real services. Set dummy config before the app
# is imported anywhere.
os.environ.setdefault("JWT_SECRET", "test-secret-not-used-in-production")
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "test-key")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-key")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_test")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """The rate limiter is process-global; start every test with a clean slate."""
    from middleware.rate_limit import rate_limiter

    rate_limiter.requests.clear()
    yield
    rate_limiter.requests.clear()
