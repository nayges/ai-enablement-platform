from datetime import datetime, timedelta, timezone

import jwt

from app.config import DEMO_JWT_SECRET, get_settings
from app.models import User
from app.security import hash_password, verify_password

from .conftest import login


def test_health_and_meta_lists_three_fictional_orgs(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    m = client.get("/api/meta").json()
    assert m["mode"] == "demo" and m["ai_provider"] == "mock"
    assert [o["name"] for o in m["organizations"]] == ["Corvid Freight Logistics", "Lumora Financial Cooperative",
                                                       "Maple Crest Health Network"]
    assert all(len(o["personas"]) == 4 for o in m["organizations"])


def test_requests_need_a_token(client):
    r = client.get("/api/dashboard")
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
    assert client.get("/api/dashboard", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_demo_login_and_me(client):
    h = login(client, "corvid-lead")
    me = client.get("/api/auth/me", headers=h).json()
    assert me["role"] == "lead" and me["org_name"] == "Corvid Freight Logistics"
    assert client.post("/api/auth/demo-login", json={"user_id": "ghost"}).status_code == 401


def test_expired_and_forged_tokens_rejected(client):
    now = datetime.now(timezone.utc)
    base = {"sub": "maple-admin", "iss": "ai-enablement-platform", "iat": int(now.timestamp())}
    expired = jwt.encode({**base, "exp": int((now - timedelta(minutes=1)).timestamp())}, DEMO_JWT_SECRET, algorithm="HS256")
    forged = jwt.encode({**base, "exp": int((now + timedelta(hours=1)).timestamp())}, "x" * 40, algorithm="HS256")
    for t in (expired, forged):
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {t}"}).status_code == 401


def test_password_hashing():
    h = hash_password("correct horse battery", 1000)
    assert h.startswith("pbkdf2_sha256$1000$")
    assert verify_password("correct horse battery", h)
    assert not verify_password("wrong", h)
    assert not verify_password("x", None) and not verify_password("x", "garbage") and not verify_password("x", "md5$1$a$b")


def test_password_login(client, session):
    session.add(User(id="maple-ops", org_id="maple-crest", email="ops@maple-crest.example", name="Ops", role="contributor",
                     password_hash=hash_password("a-long-test-password", 1000)))
    session.commit()
    ok = client.post("/api/auth/login", json={"email": "OPS@maple-crest.example", "password": "a-long-test-password"})
    assert ok.status_code == 200 and ok.json()["user"]["role"] == "contributor"
    bad = client.post("/api/auth/login", json={"email": "ops@maple-crest.example", "password": "nope"})
    assert bad.status_code == 401
    # personas without a password can never use password login
    assert client.post("/api/auth/login", json={"email": "dana@maple-crest.example", "password": "x"}).status_code == 401


def test_deactivated_user_loses_access_immediately(client, session):
    h = login(client, "maple-lead")
    u = session.get(User, "maple-lead")
    u.active = False
    session.commit()
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_production_mode_disables_demo_login_and_requires_secret(client, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app
    monkeypatch.setenv("APP_MODE", "production")
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        assert c.post("/api/auth/demo-login", json={"user_id": "maple-admin"}).status_code == 404
        assert c.get("/api/meta").json()["organizations"] == []
        assert c.get("/api/auth/me", headers={"Authorization": "Bearer x"}).status_code == 503
    monkeypatch.setenv("JWT_SECRET", "s" * 40)
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        assert c.get("/api/auth/me", headers={"Authorization": "Bearer x"}).status_code == 401
    get_settings.cache_clear()


def test_security_headers_rate_limit_and_body_limit(client, monkeypatch):
    r = client.get("/api/health")
    assert r.headers["x-frame-options"] == "DENY" and "default-src 'none'" in r.headers["content-security-policy"]
    from fastapi.testclient import TestClient

    from app.main import create_app
    monkeypatch.setenv("LOGIN_RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setenv("MAX_REQUEST_BYTES", "2048")
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        codes = [c.post("/api/auth/demo-login", json={"user_id": "ghost"}).status_code for _ in range(3)]
        assert codes == [401, 401, 429]
        big = c.post("/api/assistant/chat", content=b"x" * 5000, headers={"content-type": "application/json"})
        assert big.status_code == 413
    get_settings.cache_clear()
