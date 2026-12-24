from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.db import Db
from app.models import Category, Item, Member
from app.schemas import CategoryOut, ItemCreate, ItemData, ItemOut
from app.security import AdminMember, CurrentMember, now

router = APIRouter(prefix="/api")

# How long a purchased product stays visible in the list, so a mistake can be undone.
RECENT = timedelta(hours=24)


def get_item_for_update(db: Session, item_id: UUID, *, deleted: bool = False) -> Item:
    item = db.scalar(select(Item).where(Item.id == item_id).with_for_update())
    if item is None or (item.deleted_at is not None and not deleted):
        raise HTTPException(404, "Ese producto ya no está en la lista.")
    return item


def require_pending(item: Item) -> None:
    if item.purchased_at is not None:
        raise HTTPException(409, "Alguien ya compró este producto.")


def require_owner(item: Item, me: Member) -> None:
    """Requests stay until the admin buys them; only a mistake by its author can be removed."""
    if not me.is_admin and item.added_by_id != me.id:
        raise HTTPException(403, "Solo puede eliminarlo quien lo pidió o el administrador.")


def require_category(db: Session, category_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(422, "Esa categoría no existe.")


@router.get("/categories")
def list_categories(db: Db, me: CurrentMember) -> list[CategoryOut]:
    categories = db.scalars(select(Category).order_by(Category.position))
    return [CategoryOut.model_validate(c) for c in categories]


@router.get("/items")
def list_items(db: Db, me: CurrentMember) -> list[ItemOut]:
    """Everything pending, plus what was purchased recently."""
    items = db.scalars(
        select(Item)
        .where(
            Item.deleted_at.is_(None),
            or_(Item.purchased_at.is_(None), Item.purchased_at > now() - RECENT),
        )
        .options(joinedload(Item.added_by), joinedload(Item.purchased_by))
        .order_by(Item.added_at, Item.id)
    )
    return [ItemOut.model_validate(i) for i in items]


@router.post("/items", status_code=201)
def add_item(data: ItemCreate, db: Db, me: CurrentMember) -> ItemOut:
    require_category(db, data.category_id)
    db.execute(insert(Item).values(**data.model_dump(), added_by_id=me.id).on_conflict_do_nothing())
    db.commit()
    return ItemOut.model_validate(db.get(Item, data.id))


@router.put("/items/{item_id}")
def edit_item(item_id: UUID, data: ItemData, db: Db, me: CurrentMember) -> ItemOut:
    item = get_item_for_update(db, item_id)
    require_pending(item)
    require_category(db, data.category_id)
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    item.updated_by_id = me.id
    item.updated_at = now()
    db.commit()
    return ItemOut.model_validate(item)


@router.put("/items/{item_id}/purchase", status_code=204)
def mark_purchased(item_id: UUID, db: Db, me: AdminMember) -> None:
    item = get_item_for_update(db, item_id)
    # If two admins mark it, the first one stays as the buyer.
    if item.purchased_at is None:
        item.purchased_at = now()
        item.purchased_by_id = me.id
    db.commit()


@router.delete("/items/{item_id}/purchase", status_code=204)
def undo_purchase(item_id: UUID, db: Db, me: AdminMember) -> None:
    item = get_item_for_update(db, item_id)
    if item.purchased_at is not None and item.purchased_at < now() - RECENT:
        raise HTTPException(409, "Esa compra ya pasó al historial.")
    item.purchased_at = None
    item.purchased_by_id = None
    db.commit()


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: UUID, db: Db, me: CurrentMember) -> None:
    item = get_item_for_update(db, item_id, deleted=True)
    require_owner(item, me)
    require_pending(item)
    if item.deleted_at is None:
        item.deleted_at = now()
        item.deleted_by_id = me.id
    db.commit()


@router.post("/items/{item_id}/restore", status_code=204)
def restore_item(item_id: UUID, db: Db, me: CurrentMember) -> None:
    item = get_item_for_update(db, item_id, deleted=True)
    require_owner(item, me)
    item.deleted_at = None
    item.deleted_by_id = None
    db.commit()
