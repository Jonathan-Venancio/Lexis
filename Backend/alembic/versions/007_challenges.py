"""Configurable study challenges with daily check-ins."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007_challenges"
down_revision: Union[str, None] = "006_push_subscriptions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("challenge_reminder_sent_on", sa.Date(), nullable=True))
    op.add_column("users", sa.Column("challenge_reminder_late_sent_on", sa.Date(), nullable=True))
    op.create_table(
        "challenges",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("start_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_challenges_user_id", "challenges", ["user_id"])
    op.create_table(
        "challenge_stages",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("challenge_id", sa.String(40), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
    )
    op.create_index("ix_challenge_stages_challenge_id", "challenge_stages", ["challenge_id"])
    op.create_table(
        "challenge_checkins",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("challenge_id", sa.String(40), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("challenge_id", "day_on", name="uq_challenge_day"),
    )
    op.create_index("ix_challenge_checkins_challenge_id", "challenge_checkins", ["challenge_id"])


def downgrade() -> None:
    op.drop_table("challenge_checkins")
    op.drop_table("challenge_stages")
    op.drop_table("challenges")
    op.drop_column("users", "challenge_reminder_late_sent_on")
    op.drop_column("users", "challenge_reminder_sent_on")
