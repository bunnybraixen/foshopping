from datetime import timedelta
from uuid import UUID, uuid4

import pytest

from app.models import Item
from app.security import now


def milk(**changes):
    data = {"id": str(uuid4()), "name": "Leche", "quantity": 2, "unit": "L", "category_id": 2}
    return data | changes


def add(client, **changes):
    response = client.post("/api/items", json=milk(**changes))
    assert response.status_code == 201
    return response.json()


def names(client):
    return [i["name"] for i in client.get("/api/items").json()]


def test_needs_sign_in(admin, anon):
    item = add(admin)
    for method, path in [
        ("GET", "/api/items"),
        ("GET", "/api/categories"),
        ("POST", "/api/items"),
        ("PUT", f"/api/items/{item['id']}"),
        ("DELETE", f"/api/items/{item['id']}"),
        ("PUT", f"/api/items/{item['id']}/purchase"),
        ("DELETE", f"/api/items/{item['id']}/purchase"),
        ("POST", f"/api/items/{item['id']}/restore"),
    ]:
        assert anon.request(method, path, json=milk()).status_code == 401, path


def test_categories(admin):
    categories = admin.get("/api/categories").json()
    assert len(categories) == 8
    assert categories[0] == {"id": 1, "name": "Alimentos", "icon": "food"}


def test_everyone_sees_who_added_it(admin, beto):
    add(beto, name="  Pan ", quantity=1.5, unit="kg", note="  integral ")
    [item] = admin.get("/api/items").json()
    assert (item["name"], item["quantity"], item["note"]) == ("Pan", 1.5, "integral")
    assert item["added_by"] == {"id": 2, "name": "Beto", "color": "blue"}
    assert item["purchased_at"] is None


def test_retrying_does_not_duplicate(admin):
    data = milk()
    assert admin.post("/api/items", json=data).status_code == 201
    assert admin.post("/api/items", json=data).status_code == 201
    assert names(admin) == ["Leche"]


@pytest.mark.parametrize(
    "change",
    [
        {"name": "  "},
        {"quantity": 0},
        {"quantity": 1.234},
        {"quantity": 10000},
        {"unit": "litros"},
        {"category_id": 99},
        {"note": "x" * 301},
        {"id": "1"},
    ],
)
def test_rejects_invalid_data(admin, change):
    assert admin.post("/api/items", json=milk(**change)).status_code == 422
    assert names(admin) == []


def test_anyone_can_edit(admin, beto):
    item = add(admin, note="descremada")
    edited = beto.put(f"/api/items/{item['id']}", json=milk(name="Leche entera", note=" "))
    assert edited.status_code == 200
    [seen] = admin.get("/api/items").json()
    assert (seen["name"], seen["note"], seen["added_by"]["name"]) == ("Leche entera", None, "Ana")


def test_only_admins_mark_purchases(admin, beto):
    url = f"/api/items/{add(beto)['id']}"
    assert beto.put(f"{url}/purchase").status_code == 403
    assert beto.get("/api/items").json()[0]["purchased_at"] is None
    assert admin.put(f"{url}/purchase").status_code == 204
    assert beto.delete(f"{url}/purchase").status_code == 403
    assert beto.get("/api/items").json()[0]["purchased_by"]["name"] == "Ana"


def test_pending_items_never_expire(admin, db):
    item = add(admin)
    db.get(Item, UUID(item["id"])).added_at = now() - timedelta(days=400)
    db.commit()
    assert names(admin) == ["Leche"]


def test_purchase_keeps_first_buyer_and_can_be_undone(admin, beto):
    admin.patch("/api/members/2", json={"is_admin": True})
    url = f"/api/items/{add(admin)['id']}"
    assert beto.put(f"{url}/purchase").status_code == 204
    assert admin.put(f"{url}/purchase").status_code == 204
    [item] = admin.get("/api/items").json()
    assert item["purchased_by"]["name"] == "Beto" and item["purchased_at"]

    # Purchased products are history: not editable nor removable.
    assert admin.put(url, json=milk()).status_code == 409
    assert admin.delete(url).status_code == 409

    assert admin.delete(f"{url}/purchase").status_code == 204
    assert admin.get("/api/items").json()[0]["purchased_by"] is None


def test_old_purchases_leave_the_list(admin, db):
    item = add(admin)
    admin.put(f"/api/items/{item['id']}/purchase")
    db.get(Item, UUID(item["id"])).purchased_at = now() - timedelta(hours=25)
    db.commit()
    assert names(admin) == []
    assert admin.delete(f"/api/items/{item['id']}/purchase").status_code == 409


def test_only_author_or_admin_deletes(admin, beto):
    from_ana, from_beto = (f"/api/items/{add(who)['id']}" for who in (admin, beto))
    assert beto.delete(from_ana).status_code == 403
    assert admin.delete(from_ana).status_code == 204
    assert beto.post(f"{from_ana}/restore").status_code == 403
    assert admin.delete(from_beto).status_code == 204


def test_delete_and_restore(admin, beto):
    url = f"/api/items/{add(beto)['id']}"
    assert beto.delete(url).status_code == 204
    assert beto.delete(url).status_code == 204
    assert names(admin) == []
    assert admin.put(url, json=milk()).status_code == 404
    assert admin.put(f"{url}/purchase").status_code == 404
    assert admin.post(f"{url}/restore").status_code == 204
    assert names(admin) == ["Leche"]


def test_removed_member_keeps_their_name(admin, beto):
    add(beto)
    admin.delete("/api/members/2")
    assert admin.get("/api/items").json()[0]["added_by"]["name"] == "Beto"
