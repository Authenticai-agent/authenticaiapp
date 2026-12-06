"""Regression tests for the December 2026 security and reliability fixes."""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from main import app
from models.schemas import User
from utils import auth_utils

ORIGIN = "https://authenticai.app"


def _user(user_id="user-a"):
    now = datetime.utcnow()
    return User(id=user_id, email="a@example.com", subscription_tier="free",
                created_at=now, updated_at=now)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def as_user_a():
    app.dependency_overrides[auth_utils.get_current_user] = lambda: _user("user-a")
    yield
    app.dependency_overrides.pop(auth_utils.get_current_user, None)


# --- Rate limiting ---------------------------------------------------------

def test_login_rate_limit_applies_to_versioned_path(client):
    statuses = [
        client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "x"},
                    headers={"Origin": ORIGIN}).status_code
        for _ in range(6)
    ]
    assert 429 not in statuses[:5]
    assert statuses[5] == 429


def test_rate_limited_response_is_429_with_cors_headers(client):
    for _ in range(5):
        client.post("/api/v1/auth/login", json={}, headers={"Origin": ORIGIN})
    resp = client.post("/api/v1/auth/login", json={}, headers={"Origin": ORIGIN})
    assert resp.status_code == 429
    assert resp.headers.get("retry-after") == "60"
    assert resp.headers.get("access-control-allow-origin") == ORIGIN


def test_spoofed_forwarded_for_does_not_bypass_limit(client):
    statuses = []
    for i in range(6):
        statuses.append(client.post(
            "/api/v1/auth/login", json={},
            headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.7"},
        ).status_code)
    assert statuses[5] == 429


# --- Removed public routes -------------------------------------------------

@pytest.mark.parametrize("method,path", [
    ("get", "/api/v1/test-database-connection"),
    ("get", "/api/v1/wellness/test-db-connection"),
    ("put", "/api/v1/users/profile-update"),
])
def test_debug_and_unauthenticated_routes_removed(client, method, path):
    resp = getattr(client, method)(path)
    assert resp.status_code in (401, 403, 404, 405)
    assert "DATABASE_URL" not in resp.text


# --- Auth and per-user scoping --------------------------------------------

@pytest.mark.parametrize("path", [
    "/api/v1/wellness/check-in/history/user-b",
    "/api/v1/wellness/mood/insights/user-b",
    "/api/v1/wellness-reports/report-history/user-b",
    "/api/v1/pollution-defense/history/user-b",
    "/api/v1/calendar/upcoming-appointments/user-b",
    "/api/v1/history/predictions/user-b",
    "/api/v1/location/travel-summary/user-b",
])
def test_user_routes_require_login(client, path):
    assert client.get(path).status_code in (401, 403)


@pytest.mark.parametrize("path", [
    "/api/v1/wellness/check-in/history/user-b",
    "/api/v1/wellness/mood/insights/user-b",
    "/api/v1/calendar/upcoming-appointments/user-b",
    "/api/v1/history/predictions/user-b",
])
def test_cannot_read_another_users_data(client, as_user_a, path):
    assert client.get(path).status_code == 403


def test_cannot_write_another_users_data_via_body(client, as_user_a):
    resp = client.post("/api/v1/wellness/check-in", json={"user_id": "user-b", "mood": "ok"})
    assert resp.status_code == 403


def test_own_data_passes_scope_check(client, as_user_a):
    # Scope check passes; the handler itself may fail without a database.
    assert client.get("/api/v1/history/predictions/user-a").status_code != 403


def test_token_signed_with_old_default_secret_is_rejected(client):
    forged = jwt.encode({"sub": "admin@example.com"}, "your-secret-key", algorithm="HS256")
    resp = client.get("/api/v1/users/profile", headers={"Authorization": f"Bearer {forged}"})
    assert resp.status_code == 401


# --- Stripe donation webhook ----------------------------------------------

def _checkout_event():
    return {
        "id": "evt_1",
        "type": "checkout.session.completed",
        "data": {"object": {
            "id": "cs_1", "customer": "cus_1", "subscription": "sub_1",
            "amount_total": 500, "currency": "usd", "metadata": {"user_id": "user-a"},
        }},
    }


def test_webhook_upserts_on_subscription_id(client):
    db = MagicMock()
    with patch("stripe.Webhook.construct_event", return_value=_checkout_event()), \
         patch("services.supabase_client.get_supabase_client", return_value=db):
        resp = client.post("/api/v1/stripe/webhook", content=b"{}",
                           headers={"stripe-signature": "t=1,v1=x"})
    assert resp.status_code == 200
    db.table.return_value.upsert.assert_called_once()
    assert db.table.return_value.upsert.call_args.kwargs["on_conflict"] == "stripe_subscription_id"


def test_webhook_returns_500_when_save_fails_so_stripe_retries(client):
    db = MagicMock()
    db.table.return_value.upsert.return_value.execute.side_effect = RuntimeError("db down")
    with patch("stripe.Webhook.construct_event", return_value=_checkout_event()), \
         patch("services.supabase_client.get_supabase_client", return_value=db):
        resp = client.post("/api/v1/stripe/webhook", content=b"{}",
                           headers={"stripe-signature": "t=1,v1=x"})
    assert resp.status_code == 500


# --- Error messages -------------------------------------------------------

def test_redact_masks_credentials():
    from utils.errors import redact
    msg = ("Client error for url 'http://api.openweathermap.org/data/2.5/weather"
           "?lat=1&appid=abc123SECRET&units=metric' Bearer eyJabc.def postgresql://u:pw@h/db")
    out = redact(msg)
    assert "abc123SECRET" not in out and "eyJabc" not in out and ":pw@" not in out
    assert "appid=REDACTED" in out


def test_api_errors_do_not_leak_upstream_details(client):
    leak = RuntimeError("401 for url http://x/weather?appid=LEAKEDKEY123")
    with patch("routers.air_quality.AirQualityService.get_comprehensive_environmental_data",
               side_effect=leak):
        resp = client.get("/api/v1/predictions/flareup-risk?lat=40.7&lon=-74.0")
    assert "LEAKEDKEY123" not in resp.text
    assert "appid" not in resp.text


# --- Caching ----------------------------------------------------------------

def test_cache_skips_errors_and_shares_nearby_coordinates():
    import asyncio
    from services.cache_service import cached, cache_service

    calls = []

    @cached(category="test", ttl=60)
    async def fetch(lat, lon, fail=False):
        calls.append((lat, lon))
        return {"error": "upstream down"} if fail else {"pm25": 5}

    cache_service.clear()
    asyncio.run(fetch(40.71231, -74.00602, fail=True))
    asyncio.run(fetch(40.71231, -74.00602, fail=True))
    assert len(calls) == 2  # errors are not cached
    asyncio.run(fetch(40.71231, -74.00602))
    asyncio.run(fetch(40.71449, -74.00598))  # same ~1 km cell
    assert len(calls) == 3


# --- Health checks ----------------------------------------------------------

def test_readiness_ok_when_database_answers(client):
    with patch("database.get_admin_db", return_value=MagicMock()):
        resp = client.get("/health/ready")
    assert resp.status_code == 200 and resp.json()["database"] == "ok"


def test_readiness_503_when_database_down(client):
    db = MagicMock()
    db.table.return_value.select.return_value.limit.return_value.execute.side_effect = RuntimeError("down")
    with patch("database.get_admin_db", return_value=db):
        resp = client.get("/health/ready")
    assert resp.status_code == 503
    assert "down" not in resp.text


# --- Postgres connection pool ------------------------------------------------

def test_pooled_connection_returns_to_pool_and_rolls_back():
    import psycopg2
    from db.pg_pool import PooledConnection

    pool, conn = MagicMock(), MagicMock()
    conn.closed = 0
    conn.status = psycopg2.extensions.STATUS_IN_TRANSACTION
    PooledConnection(pool, conn).close()
    conn.rollback.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=False)


def test_pooled_connection_returned_even_if_close_never_called():
    import gc
    from db.pg_pool import PooledConnection

    pool, conn = MagicMock(), MagicMock()
    conn.closed = 0
    wrapper = PooledConnection(pool, conn)
    del wrapper
    gc.collect()
    pool.putconn.assert_called_once()


# --- Fire risk card --------------------------------------------------------

def test_comprehensive_test_returns_fire_data(client):
    from unittest.mock import AsyncMock
    fires = {"fires_within_100km": 2, "fire_risk_level": "moderate", "data_source": "nasa_firms"}
    service = MagicMock()
    service.get_openweather_data = AsyncMock(return_value={"list": [{"main": {"aqi": 2}, "components": {"pm2_5": 5}}]})
    service.get_comprehensive_environmental_data = AsyncMock(return_value={"fires": fires})
    with patch("routers.air_quality.get_air_quality_service", return_value=service):
        resp = client.get("/api/v1/air-quality/comprehensive-test?lat=34.05&lon=-118.25")
    assert resp.status_code == 200, resp.text[:300]
    assert resp.json()["forest_fires"]["fires_within_100km"] == 2


# --- US AQI ------------------------------------------------------------------

def test_us_aqi_matches_epa_breakpoints():
    from utils.us_aqi import us_aqi, aqi_category
    # Los Angeles reading that OpenWeather's index turned into "150"
    la = us_aqi({"pm2_5": 4.1, "pm10": 7.0, "o3": 107.4, "no2": 2.2})
    assert la <= 50 and aqi_category(la) == "good"
    assert us_aqi({"pm2_5": 35.4}) == 100
    assert us_aqi({"pm2_5": 55.5}) == 151
    assert us_aqi({}) is None


# --- NASA FIRMS -------------------------------------------------------------

def test_firms_uses_noaa_satellites_and_dedupes(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from routers.air_quality import AirQualityService

    monkeypatch.setenv("NASA_FIRMS_MAP_KEY", "testkey")
    from datetime import datetime, timedelta, timezone
    recent = datetime.now(timezone.utc) - timedelta(hours=2)
    day, hhmm = recent.strftime("%Y-%m-%d"), recent.strftime("%H%M")
    csv_text = ("latitude,longitude,bright_ti4,confidence,acq_date,acq_time,satellite\n"
                f"12.01,8.52,330,h,{day},{hhmm},N20\n"
                f"12.30,8.70,320,n,{day},{hhmm},N20\n"
                "12.05,8.55,320,n,2020-01-01,1200,N20\n")  # old detection, ignored
    urls = []

    async def fake_get(url, **kw):
        urls.append(url)
        resp = MagicMock()
        resp.text = csv_text
        resp.raise_for_status = MagicMock()
        return resp

    client = MagicMock()
    client.get = AsyncMock(side_effect=fake_get)
    service = AirQualityService.__new__(AirQualityService)
    data = asyncio.run(service._get_fire_data(client, 12.0, 8.52))
    assert any("VIIRS_NOAA20_NRT" in u for u in urls) and any("VIIRS_NOAA21_NRT" in u for u in urls)
    assert not any("SNPP" in u for u in urls)
    assert data["fires_within_100km"] == 2  # same 2 spots from both satellites, counted once
    assert data["data_source"] == "nasa_firms"


def test_firms_non_csv_answer_reports_not_available(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from routers.air_quality import AirQualityService

    monkeypatch.setenv("NASA_FIRMS_MAP_KEY", "testkey")
    resp = MagicMock(text="Invalid MAP_KEY.")
    resp.raise_for_status = MagicMock()
    client = MagicMock()
    client.get = AsyncMock(return_value=resp)
    service = AirQualityService.__new__(AirQualityService)
    data = asyncio.run(service._get_fire_data(client, 12.0, 8.52))
    # No guessed "fire season" level any more: the data is simply not available.
    assert data["data_source"] is None
    assert data["fires_within_100km"] is None
    assert data["fire_risk_level"] == "unknown"


def test_firms_spelled_out_confidence_gives_high_risk(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from routers.air_quality import AirQualityService

    monkeypatch.setenv("NASA_FIRMS_MAP_KEY", "testkey")
    lines = ["latitude,longitude,confidence"] + [f"12.{i:02d},8.5{i},high" for i in range(6)]
    resp = MagicMock(text="\n".join(lines))
    resp.raise_for_status = MagicMock()
    client = MagicMock()
    client.get = AsyncMock(return_value=resp)
    service = AirQualityService.__new__(AirQualityService)
    data = asyncio.run(service._get_fire_data(client, 12.0, 8.52))
    assert data["max_confidence"] == 90.0
    assert data["fire_risk_level"] == "high"



def test_firms_window_is_last_24_hours():
    from datetime import datetime, timezone
    from routers.air_quality import _within_last_24h
    now = datetime(2026, 12, 6, 0, 10, tzinfo=timezone.utc)  # just after UTC midnight
    assert _within_last_24h("2026-12-05", "1330", now)      # yesterday afternoon counts
    assert not _within_last_24h("2026-12-04", "2300", now)  # older than 24 h
    assert _within_last_24h("bad", None, now)               # undated rows kept
