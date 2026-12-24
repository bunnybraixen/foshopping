from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.cli import set_password
from app.models import LoginSession, Member
from app.security import now
from tests.conftest import FAMILY


def login(client, member_id, password):
    return client.post("/api/auth/login", json={"member_id": member_id, "password": password})


def test_setup_creates_family_and_signs_admin_in(anon):
    assert anon.get("/api/status").json() == {"setup_required": True, "me": None}

    assert anon.post("/api/setup", json=FAMILY).status_code == 201

    status = anon.get("/api/status").json()
    assert status["setup_required"] is False
    assert status["me"]["name"] == "Ana" and status["me"]["is_admin"]
    members = anon.get("/api/members").json()
    assert [(m["name"], m["is_admin"], m["has_password"]) for m in members] == [
        ("Ana", True, True),
        ("Beto", False, False),
        ("Carla", False, False),
    ]


def test_setup_works_only_once(admin, anon):
    assert anon.post("/api/setup", json=FAMILY).status_code == 409


def test_simultaneous_setups_create_one_family(new_device, anon):
    with ThreadPoolExecutor(4) as pool:
        codes = list(
            pool.map(lambda _: new_device().post("/api/setup", json=FAMILY).status_code, range(4))
        )
    assert sorted(codes) == [201, 409, 409, 409]
    assert len(anon.get("/api/members").json()) == 3


@pytest.mark.parametrize(
    "change",
    [
        {"members": []},
        {"admin_index": 3},
        {"admin_password": "corta"},
        {"members": [{"name": "Ana", "color": "rose"}, {"name": " ana ", "color": "blue"}]},
        {"members": [{"name": "   ", "color": "rose"}]},
    ],
)
def test_setup_rejects_invalid_data(anon, change):
    assert anon.post("/api/setup", json=FAMILY | change).status_code == 422
    assert anon.get("/api/status").json()["setup_required"] is True


def test_first_sign_in_creates_password(beto, new_device):
    assert beto.get("/api/status").json()["me"]["name"] == "Beto"
    assert login(new_device(), 2, "clave-beto").status_code == 200


def test_cannot_claim_someone_with_password(admin, anon):
    response = anon.post("/api/auth/claim", json={"member_id": 1, "password": "intrusa"})
    assert response.status_code == 409
    assert anon.get("/api/status").json()["me"] is None


def test_login_without_password_yet(admin, anon):
    assert login(anon, 2, "loquesea").status_code == 409


def test_account_locks_after_failed_attempts(admin, anon, db):
    for _ in range(5):
        assert login(anon, 1, "incorrecta").status_code == 400
    assert login(anon, 1, "clave-ana").status_code == 429

    db.get(Member, 1).locked_until = now() - timedelta(seconds=1)
    db.commit()
    assert login(anon, 1, "clave-ana").status_code == 200


def test_logout_invalidates_the_token(beto, new_device):
    token = beto.cookies["foshopping_session"]
    assert beto.post("/api/auth/logout").status_code == 204
    thief = new_device()
    thief.cookies.set("foshopping_session", token)
    assert thief.get("/api/status").json()["me"] is None


def test_changing_password_signs_out_other_devices(beto, new_device):
    other = new_device()
    login(other, 2, "clave-beto")
    wrong = {"current_password": "no", "new_password": "nueva-clave"}
    assert beto.post("/api/auth/password", json=wrong).status_code == 400

    right = {"current_password": "clave-beto", "new_password": "nueva-clave"}
    assert beto.post("/api/auth/password", json=right).status_code == 204

    assert beto.get("/api/status").json()["me"]["name"] == "Beto"
    assert other.get("/api/status").json()["me"] is None
    assert login(new_device(), 2, "nueva-clave").status_code == 200


def test_sessions_expire_and_renew(beto, db):
    session = db.scalar(select(LoginSession).where(LoginSession.member_id == 2))
    session.expires_at = now() + timedelta(days=10)
    db.commit()
    assert beto.get("/api/status").json()["me"]
    db.refresh(session)
    assert session.expires_at > now() + timedelta(days=179)

    session.expires_at = now() - timedelta(seconds=1)
    db.commit()
    assert beto.get("/api/status").json()["me"] is None


def test_cookie_is_not_readable_by_scripts(anon):
    cookie = anon.post("/api/setup", json=FAMILY).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_other_websites_cannot_write(admin):
    evil = admin.post("/api/auth/logout", headers={"Origin": "http://evil.example"})
    assert evil.status_code == 403
    same = admin.post("/api/auth/logout", headers={"Origin": "http://testserver"})
    assert same.status_code == 204


def test_emergency_password_reset(admin, anon, db):
    assert set_password(db, "ANA", "recuperada")
    assert not set_password(db, "Nadie", "recuperada")
    assert admin.get("/api/status").json()["me"] is None
    assert login(anon, 1, "recuperada").status_code == 200
