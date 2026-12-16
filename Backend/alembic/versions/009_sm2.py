"""Switch reviews to Anki SM-2 and reset current word scores once."""

from datetime import datetime, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "009_sm2"
down_revision: Union[str, None] = "008_wordlist"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    cols = {column["name"] for column in inspect(bind).get_columns("words")}
    first_sm2 = "ease" not in cols
    if "ease" not in cols:
        op.add_column("words", sa.Column("ease", sa.Float(), nullable=False, server_default="2.5"))
    if "learning_step" not in cols:
        op.add_column("words", sa.Column("learning_step", sa.Integer(), nullable=False, server_default="0"))
    if "relearning" not in cols:
        op.add_column("words", sa.Column("relearning", sa.Boolean(), nullable=False, server_default=sa.false()))
    if not first_sm2:
        return
    bind.execute(
        sa.text(
            """
            UPDATE words SET
                ease = 2.5,
                learning_step = 0,
                relearning = :relearning,
                interval_days = 0,
                status = 'new',
                difficulty = 3,
                last_grade = NULL,
                review_count = 0,
                success_count = 0,
                last_reviewed_at = NULL,
                next_review_at = :now
            """
        ),
        {"relearning": False, "now": datetime.now(timezone.utc)},
    )


def downgrade() -> None:
    op.drop_column("words", "relearning")
    op.drop_column("words", "learning_step")
    op.drop_column("words", "ease")
