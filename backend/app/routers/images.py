from datetime import timedelta
from io import BytesIO
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from PIL import Image as Pillow
from PIL import ImageOps
from sqlalchemy import delete, exists

from app.db import Db
from app.models import Image, Item
from app.schemas import ImageOut
from app.security import CurrentMember, now

router = APIRouter(prefix="/api/images")

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_SIDE = 1280


async def read_body(request: Request, me: CurrentMember) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BYTES:
            raise HTTPException(413, "La foto es demasiado grande.")
    return bytes(body)


def to_small_jpeg(data: bytes) -> bytes:
    """Re-encode the photo: guarantees it is an image and drops metadata such as the location."""
    try:
        with Pillow.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as original:
            if original.width * original.height > MAX_PIXELS:
                raise HTTPException(413, "La foto es demasiado grande.")
            photo = ImageOps.exif_transpose(original)
            photo.thumbnail((MAX_SIDE, MAX_SIDE))
            photo = photo.convert("RGBA")
            canvas = Pillow.new("RGB", photo.size, "white")
            canvas.paste(photo, mask=photo.getchannel("A"))
    except HTTPException:
        raise
    except Exception as error:  # Pillow raises many different types with damaged files.
        raise HTTPException(422, "No se pudo leer esa foto.") from error
    output = BytesIO()
    canvas.save(output, "JPEG", quality=80, optimize=True)
    return output.getvalue()


@router.post("", status_code=201)
def upload(db: Db, body: Annotated[bytes, Depends(read_body)]) -> ImageOut:
    # Photos uploaded for a product that was never saved.
    db.execute(
        delete(Image).where(
            Image.created_at < now() - timedelta(days=1),
            ~exists().where(Item.image_id == Image.id),
        )
    )
    image = Image(id=uuid4(), data=to_small_jpeg(body))
    db.add(image)
    db.commit()
    return ImageOut(id=image.id)


@router.get("/{image_id}")
def download(image_id: UUID, db: Db, me: CurrentMember) -> Response:
    image = db.get(Image, image_id)
    if image is None:
        raise HTTPException(404, "Esa foto ya no existe.")
    # A photo never changes: replacing it creates another id.
    headers = {
        "Cache-Control": "private, max-age=31536000, immutable",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(image.data, media_type="image/jpeg", headers=headers)
