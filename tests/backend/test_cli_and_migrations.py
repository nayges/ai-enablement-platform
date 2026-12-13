from sqlalchemy import inspect

from app import cli, db
from app.config import get_settings
from app.models import User


def test_migration_creates_all_tables(client):
    tables = set(inspect(db.get_engine()).get_table_names())
    assert {"organizations", "users", "use_cases", "guardrail_checks", "prompt_versions", "usage_snapshots",
            "audit_events", "alembic_version"} <= tables


def test_cli_seed_is_idempotent(client, capsys):
    assert cli.main(["seed"]) == 0
    assert '"created": false' in capsys.readouterr().out


def test_cli_create_user(client, session, monkeypatch):
    monkeypatch.setenv("ENABLEMENT_NEW_PASSWORD", "short")
    args = ["create-user", "--id", "u-new", "--org", "maple-crest", "--email", "new@maple-crest.example", "--name", "New", "--role", "lead"]
    assert cli.main(args) == 1
    monkeypatch.setenv("ENABLEMENT_NEW_PASSWORD", "a-very-long-password")
    assert cli.main([*args[:4], "nope", *args[5:]]) == 1
    assert cli.main(args) == 0
    session.expire_all()
    assert session.get(User, "u-new").password_hash.startswith("pbkdf2_sha256$")
    r = client.post("/api/auth/login", json={"email": "new@maple-crest.example", "password": "a-very-long-password"})
    assert r.status_code == 200


def test_cli_reset_demo_guard(client, capsys):
    assert cli.main(["reset-demo", "--confirm-database", "wrong"]) == 1
    assert cli.main(["reset-demo", "--confirm-database", db.get_engine().url.database]) == 0
    assert cli.main(["migrate"]) == 0
    get_settings.cache_clear()
