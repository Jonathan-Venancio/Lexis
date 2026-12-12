"""Store an imported frequency list and how many words were added from it today."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008_wordlist"
down_revision: Union[str, None] = "007_challenges"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("wordlist_deck_id", sa.String(40), nullable=True))
    op.add_column("users", sa.Column("wordlist_added_on", sa.Date(), nullable=True))
    op.add_column(
        "users",
        sa.Column("wordlist_added_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "wordlist_entries",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("lemma", sa.String(200), nullable=False),
        sa.Column("lemma_key", sa.String(200), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default=sa.text("'pending'")),
        sa.UniqueConstraint("user_id", "position", name="uq_wordlist_user_position"),
        sa.UniqueConstraint("user_id", "lemma_key", name="uq_wordlist_user_lemma"),
    )
    op.create_index("ix_wordlist_entries_user_id", "wordlist_entries", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_wordlist_entries_user_id", table_name="wordlist_entries")
    op.drop_table("wordlist_entries")
    op.drop_column("users", "wordlist_added_count")
    op.drop_column("users", "wordlist_added_on")
    op.drop_column("users", "wordlist_deck_id")
