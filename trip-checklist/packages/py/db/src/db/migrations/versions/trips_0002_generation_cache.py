"""generation_cache: the per-location cache of generated, geocoded item lists."""

from alembic import op
import sqlalchemy as sa

revision = "trips_0002"
down_revision = "trips_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "generation_cache",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("location_key", sa.Text(), nullable=False),
        sa.Column("items_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_key"),
    )
    op.create_index("ix_generation_cache_location_key", "generation_cache", ["location_key"])


def downgrade() -> None:
    op.drop_index("ix_generation_cache_location_key", table_name="generation_cache")
    op.drop_table("generation_cache")
