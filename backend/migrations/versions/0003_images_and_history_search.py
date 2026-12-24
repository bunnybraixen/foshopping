"""product photos and history search"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Lets the history search find "jabón" when typing "jabon".
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.create_table(
        "images",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.add_column("items", sa.Column("image_id", sa.Uuid(), sa.ForeignKey("images.id")))
    op.create_index("ix_items_image_id", "items", ["image_id"])


def downgrade() -> None:
    op.drop_column("items", "image_id")
    op.drop_table("images")
    op.execute("DROP EXTENSION IF EXISTS unaccent")
