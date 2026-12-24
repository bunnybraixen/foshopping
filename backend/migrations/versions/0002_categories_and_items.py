"""categories and items"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

CATEGORIES = [
    ("Alimentos", "food"),
    ("Bebidas", "drinks"),
    ("Limpieza", "cleaning"),
    ("Higiene personal", "hygiene"),
    ("Mascotas", "pets"),
    ("Farmacia", "pharmacy"),
    ("Hogar", "home"),
    ("Otros", "other"),
]


def moment(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True))


def person(name: str, nullable: bool = True) -> sa.Column:
    return sa.Column(name, sa.Integer(), sa.ForeignKey("members.id"), nullable=nullable)


def upgrade() -> None:
    categories = op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(30), nullable=False, unique=True),
        sa.Column("icon", sa.String(20), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
    )
    op.bulk_insert(
        categories,
        [{"name": n, "icon": icon, "position": p} for p, (n, icon) in enumerate(CATEGORIES, 1)],
    )
    op.create_table(
        "items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("quantity", sa.Numeric(8, 2), nullable=False),
        sa.Column("unit", sa.String(10), nullable=False),
        sa.Column("note", sa.String(300)),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False),
        person("added_by_id", nullable=False),
        sa.Column(
            "added_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        person("updated_by_id"),
        moment("updated_at"),
        person("purchased_by_id"),
        moment("purchased_at"),
        person("deleted_by_id"),
        moment("deleted_at"),
    )
    op.create_index(
        "ix_items_purchased_at",
        "items",
        ["purchased_at"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_table("items")
    op.drop_table("categories")
