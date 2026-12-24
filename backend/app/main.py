from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from app.config import settings
from app.db import Db
from app.routers import auth, events, images, items, members

app = FastAPI(title="FOShopping", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.middleware("http")
async def handle_writes(request: Request, call_next):
    """Protect every write, and tell the other phones when one succeeds."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return await call_next(request)
    # Another website open in the same browser must not be able to change our data.
    origin = request.headers.get("origin")
    if origin is not None:
        if urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Origen no permitido."}, status_code=403)
    response = await call_next(request)
    if response.status_code < 400:
        events.publish()
    return response


@app.get("/api/health")
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(members.router)
app.include_router(items.router)
app.include_router(images.router)
app.include_router(events.router)


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def unknown_api_route(path: str) -> None:
    raise HTTPException(404, "No encontrado.")


@app.get("/{path:path}", include_in_schema=False)
def web_app(path: str) -> FileResponse:
    """Serve the compiled web app; unknown paths get index.html so Vue Router handles them."""
    root = settings.static_dir.resolve()
    file = (root / path).resolve()
    if file.is_file() and file.is_relative_to(root):
        hashed = path.startswith("assets/")
        cache = "public, max-age=31536000, immutable" if hashed else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cache})
    index = root / "index.html"
    if path.startswith("assets/") or not index.is_file():
        raise HTTPException(404, "No encontrado.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
