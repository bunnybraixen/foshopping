from datetime import timedelta
from io import BytesIO
from uuid import UUID, uuid4

import pytest
from PIL import Image as Pillow

from app.models import Image
from app.security import now
from tests.test_items import add, milk


def photo(size=(40, 20), kind="JPEG", mode="RGB", **options):
    output = BytesIO()
    Pillow.new(mode, size).save(output, kind, **options)
    return output.getvalue()


def upload(client, data=None):
    response = client.post("/api/images", content=data or photo())
    assert response.status_code == 201
    return response.json()["id"]


def test_add_and_see_photo(admin, beto):
    image_id = upload(beto)
    add(beto, image_id=image_id)
    assert admin.get("/api/items").json()[0]["image_id"] == image_id
    response = admin.get(f"/api/images/{image_id}")
    assert response.headers["content-type"] == "image/jpeg"
    assert Pillow.open(BytesIO(response.content)).size == (40, 20)


def test_photos_need_sign_in(admin, anon):
    image_id = upload(admin)
    assert anon.get(f"/api/images/{image_id}").status_code == 401
    assert anon.post("/api/images", content=photo()).status_code == 401


def test_shrinks_and_removes_metadata(admin):
    exif = Pillow.Exif()
    exif[0x010F] = "marca-del-celular"
    exif[0x0112] = 6  # The phone was held upright.
    image_id = upload(admin, photo((3000, 1500), exif=exif))
    saved = Pillow.open(BytesIO(admin.get(f"/api/images/{image_id}").content))
    assert saved.size == (640, 1280)
    assert not saved.getexif()


def test_accepts_transparent_png(admin):
    upload(admin, photo(kind="PNG", mode="RGBA"))


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"<svg onload=alert(1)>", 422),
        (b"", 422),
        (photo()[:100], 422),
        (photo(kind="GIF"), 422),
        (photo((5000, 5000), kind="PNG"), 413),
        (b"x" * (8 * 1024 * 1024 + 1), 413),
    ],
)
def test_rejects_bad_files(admin, data, code):
    assert admin.post("/api/images", content=data).status_code == code


def test_item_needs_an_existing_photo(admin):
    assert admin.post("/api/items", json=milk(image_id=str(uuid4()))).status_code == 422


def test_unused_photos_are_cleaned(admin, db):
    unused, used, recent = upload(admin), upload(admin), upload(admin)
    add(admin, image_id=used)
    for image_id in (unused, used):
        db.get(Image, UUID(image_id)).created_at = now() - timedelta(days=2)
    db.commit()
    upload(admin)
    codes = [admin.get(f"/api/images/{i}").status_code for i in (unused, used, recent)]
    assert codes == [404, 200, 200]
