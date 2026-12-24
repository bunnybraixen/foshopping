import pytest

from app.config import settings


@pytest.fixture
def static(tmp_path, monkeypatch):
    root = tmp_path / "static"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text("la app")
    (root / "assets" / "a.js").write_text("js")
    (tmp_path / "secreto").write_text("no")
    monkeypatch.setattr(settings, "static_dir", root)


def test_serves_app_and_falls_back_to_index(static, anon):
    assert anon.get("/").text == "la app"
    assert anon.get("/perfil").text == "la app"
    assert "immutable" in anon.get("/assets/a.js").headers["cache-control"]
    assert anon.get("/assets/viejo.js").status_code == 404
    assert anon.get("/%2e%2e/secreto").text == "la app"


def test_unknown_api_is_json_404(static, anon):
    assert anon.get("/api/nada").status_code == 404


def test_health(anon):
    assert anon.get("/api/health").json() == {"status": "ok"}
