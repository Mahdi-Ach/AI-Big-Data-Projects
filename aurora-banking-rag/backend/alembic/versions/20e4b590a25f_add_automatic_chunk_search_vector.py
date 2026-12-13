"""add automatic chunk search vector

Revision ID: 20e4b590a25f
Revises: febca31516ce
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20e4b590a25f"
down_revision: str | Sequence[str] | None = "febca31516ce"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create automatic full-text search vector maintenance."""

    op.execute(
        """
        CREATE FUNCTION update_chunk_search_vector()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.search_vector :=
                to_tsvector('simple', COALESCE(NEW.content, ''));
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    op.execute(
        """
        CREATE TRIGGER trg_chunks_search_vector
        BEFORE INSERT OR UPDATE OF content
        ON chunks
        FOR EACH ROW
        EXECUTE FUNCTION update_chunk_search_vector();
        """
    )

    op.execute(
        """
        UPDATE chunks
        SET search_vector = to_tsvector('simple', COALESCE(content, ''));
        """
    )


def downgrade() -> None:
    """Remove automatic full-text search vector maintenance."""

    op.execute("DROP TRIGGER IF EXISTS trg_chunks_search_vector ON chunks;")
    op.execute("DROP FUNCTION IF EXISTS update_chunk_search_vector();")
