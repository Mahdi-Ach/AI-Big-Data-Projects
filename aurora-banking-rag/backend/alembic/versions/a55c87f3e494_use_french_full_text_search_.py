
"""use french full text search configuration

Revision ID: a55c87f3e494
Revises: 40db213e68f7
"""

from collections.abc import Sequence

from alembic import op

revision: str = "a55c87f3e494"
down_revision: str | Sequence[str] | None = "40db213e68f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Use French configuration for automatic chunk search vectors."""

    op.execute(
        """
        CREATE OR REPLACE FUNCTION update_chunk_search_vector()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.search_vector :=
                to_tsvector('french', COALESCE(NEW.content, ''));
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    op.execute(
        """
        UPDATE chunks
        SET search_vector = to_tsvector('french', COALESCE(content, ''));
        """
    )


def downgrade() -> None:
    """Restore simple configuration for chunk search vectors."""

    op.execute(
        """
        CREATE OR REPLACE FUNCTION update_chunk_search_vector()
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
        UPDATE chunks
        SET search_vector = to_tsvector('simple', COALESCE(content, ''));
        """
    )
