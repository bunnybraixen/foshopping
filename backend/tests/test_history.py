from datetime import timedelta
from uuid import UUID

from app.models import Item
from app.routers import items
from app.security import now
from tests.test_items import add


def buy(admin, db, name, days_ago=0):
    item = add(admin, name=name)
    admin.put(f"/api/items/{item['id']}/purchase")
    db.get(Item, UUID(item["id"])).purchased_at = now() - timedelta(days=days_ago)
    db.commit()


def history(client, **params):
    response = client.get("/api/history", params=params)
    assert response.status_code == 200
    return response.json()


def test_history_is_for_members_only(admin, anon):
    assert anon.get("/api/history").status_code == 401


def test_newest_first_without_pending(admin, beto, db):
    buy(admin, db, "Pan", days_ago=40)
    buy(admin, db, "Leche", days_ago=2)
    add(admin, name="Pendiente")
    found = history(beto)
    assert [i["name"] for i in found] == ["Leche", "Pan"]
    assert found[0]["purchased_by"]["name"] == "Ana"


def test_pages(admin, db, monkeypatch):
    monkeypatch.setattr(items, "HISTORY_PAGE", 2)
    for days, name in enumerate(["A", "B", "C"]):
        buy(admin, db, name, days)
    first = history(admin)
    assert [i["name"] for i in first] == ["A", "B"]
    second = history(admin, before=first[-1]["purchased_at"])
    assert [i["name"] for i in second] == ["C"]


def test_search_ignores_case_and_accents(admin, db):
    for name in ["Jabón líquido", "Pan 100% integral"]:
        buy(admin, db, name)
    assert [i["name"] for i in history(admin, search=" JABON ")] == ["Jabón líquido"]
    assert [i["name"] for i in history(admin, search="100%")] == ["Pan 100% integral"]
    assert history(admin, search="_") == []
