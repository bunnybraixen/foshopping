import asyncio

from app.routers import events


def test_needs_sign_in(admin, anon):
    assert anon.get("/api/events").status_code == 401


def test_writes_are_announced(admin, monkeypatch):
    announced = []
    monkeypatch.setattr(events, "publish", lambda: announced.append(1))
    admin.get("/api/items")
    admin.post("/api/members", json={"name": "Ana", "color": "teal"})  # Rejected: repeated.
    assert announced == []
    admin.post("/api/members", json={"name": "Dani", "color": "teal"})
    assert announced == [1]


def test_stream_delivers_changes_and_cleans_up(monkeypatch):
    async def scenario():
        phone = events.stream()
        assert (await anext(phone)).startswith("retry:")
        waiting = asyncio.create_task(anext(phone))
        await asyncio.sleep(0)
        events.publish()
        events.publish()
        assert await waiting == "data: change\n\n"

        monkeypatch.setattr(events, "HEARTBEAT_SECONDS", 0.01)
        assert await anext(phone) == ": ping\n\n"
        await phone.aclose()
        assert not events._subscribers

    asyncio.run(scenario())
