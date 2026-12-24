from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, LargeBinary, Numeric, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Member(Base):
    __tablename__ = "members"
    __table_args__ = (
        # Names are unique ignoring case, but a removed member frees their name.
        Index(
            "uq_members_active_name",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30))
    color: Mapped[str] = mapped_column(String(20))
    is_admin: Mapped[bool] = mapped_column(default=False)
    # Members are never deleted, so the shopping history keeps their name.
    is_active: Mapped[bool] = mapped_column(default=True)
    # NULL until the member signs in for the first time and creates a password.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    failed_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @property
    def has_password(self) -> bool:
        return self.password_hash is not None


class LoginSession(Base):
    __tablename__ = "sessions"

    # Only the hash is stored: a leaked backup cannot be used to sign in.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    member: Mapped[Member] = relationship()


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30), unique=True)
    # Key of the icon and colors the web app uses.
    icon: Mapped[str] = mapped_column(String(20))
    position: Mapped[int]


class Image(Base):
    """Product photo. Kept in the database so one backup contains everything."""

    __tablename__ = "images"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Item(Base):
    """A product. Pending while `purchased_at` is NULL; afterwards it is purchase history."""

    __tablename__ = "items"
    __table_args__ = (
        Index("ix_items_purchased_at", "purchased_at", postgresql_where=text("deleted_at IS NULL")),
    )

    # Chosen by the phone, so retrying after a lost connection never adds it twice.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    quantity: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    unit: Mapped[str] = mapped_column(String(10))
    note: Mapped[str | None] = mapped_column(String(300))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    # Asking again for a product reuses its photo, so several items may share one.
    image_id: Mapped[UUID | None] = mapped_column(ForeignKey("images.id"), index=True)

    added_by_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purchased_by_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"))
    purchased_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    added_by: Mapped[Member] = relationship(foreign_keys=[added_by_id])
    purchased_by: Mapped[Member | None] = relationship(foreign_keys=[purchased_by_id])
