import pytest


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/api/members", {"name": "Dani", "color": "teal"}),
        ("PATCH", "/api/members/2", {"is_admin": True}),
        ("POST", "/api/members/3/reset-password", None),
        ("DELETE", "/api/members/3", None),
    ],
)
def test_only_admins_manage_members(beto, new_device, method, path, body):
    assert beto.request(method, path, json=body).status_code == 403
    assert new_device().request(method, path, json=body).status_code == 401


def test_add_and_rename(admin):
    created = admin.post("/api/members", json={"name": " Dani ", "color": "teal"})
    assert created.status_code == 201 and created.json()["name"] == "Dani"
    assert admin.post("/api/members", json={"name": "BETO", "color": "teal"}).status_code == 409
    assert admin.patch("/api/members/2", json={"name": "Carla"}).status_code == 409
    assert admin.patch("/api/members/2", json={"name": "Alberto"}).json()["name"] == "Alberto"


def test_reset_password_lets_member_create_a_new_one(admin, beto, anon):
    assert admin.post("/api/members/2/reset-password").status_code == 204
    assert beto.get("/api/status").json()["me"] is None
    claim = anon.post("/api/auth/claim", json={"member_id": 2, "password": "otra-clave"})
    assert claim.status_code == 200


def test_removed_member_loses_access_and_frees_the_name(admin, beto, anon):
    assert admin.delete("/api/members/2").status_code == 204
    assert beto.get("/api/status").json()["me"] is None
    login = anon.post("/api/auth/login", json={"member_id": 2, "password": "clave-beto"})
    assert login.status_code == 404
    assert [m["name"] for m in anon.get("/api/members").json()] == ["Ana", "Carla"]
    assert admin.post("/api/members", json={"name": "Beto", "color": "blue"}).status_code == 201


def test_admin_role_rules(admin, beto):
    # Carla has no password yet, so whoever claimed her name would become admin.
    assert admin.patch("/api/members/3", json={"is_admin": True}).status_code == 409
    assert admin.patch("/api/members/1", json={"is_admin": False}).status_code == 409
    assert admin.delete("/api/members/1").status_code == 409

    assert admin.patch("/api/members/2", json={"is_admin": True}).json()["is_admin"]
    assert admin.post("/api/members/2/reset-password").status_code == 409
    assert beto.patch("/api/members/1", json={"is_admin": False}).status_code == 200
    assert admin.post("/api/members", json={"name": "Dani", "color": "teal"}).status_code == 403
