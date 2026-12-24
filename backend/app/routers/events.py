"""Live updates with Server-Sent Events.

The message only says "something changed"; each phone then asks for what it shows. It carries no
data, so there is nothing to keep in sync nor to protect here. Works with a single process.
"""

import asyncio
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.security import SessionToken, is_signed_in

router = APIRouter(prefix="/api")

HEARTBEAT_SECONDS = 20

_subscribers: set[asyncio.Event] = set()


def publish() -> None:
    """Must be called from the event loop."""
    for changed in _subscribers:
        changed.set()


async def stream() -> AsyncIterator[str]:
    changed = asyncio.Event()
    _subscribers.add(changed)
    try:
        yield "retry: 2000\n\n"
        while True:
            try:
                await asyncio.wait_for(changed.wait(), HEARTBEAT_SECONDS)
            except TimeoutError:
                # Also how we notice phones that left without saying goodbye.
                yield ": ping\n\n"
            else:
                changed.clear()
                yield "data: change\n\n"
    finally:
        _subscribers.discard(changed)


@router.get("/events")
async def events(token: SessionToken = None) -> StreamingResponse:
    # Not the usual dependency: it would keep a database connection busy for hours.
    if not await run_in_threadpool(is_signed_in, token):
        raise HTTPException(401, "Tu sesión terminó. Vuelve a entrar.")
    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
