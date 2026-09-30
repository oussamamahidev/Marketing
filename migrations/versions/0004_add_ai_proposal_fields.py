"""Persist safe structured AI proposal evidence and bounded usage metadata."""

import sqlalchemy as sa
from alembic import op

revision = "0004_add_ai_proposal_fields"
down_revision = "0003_create_campaign_drafts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("campaign_drafts", sa.Column("ai_proposal", sa.JSON()))
    op.add_column("campaign_drafts", sa.Column("ai_prompt_version", sa.String(64)))
    op.add_column("campaign_drafts", sa.Column("ai_model_version", sa.String()))
    op.add_column("campaign_drafts", sa.Column("ai_input_tokens", sa.Integer()))
    op.add_column("campaign_drafts", sa.Column("ai_output_tokens", sa.Integer()))
    op.add_column("campaign_drafts", sa.Column("ai_estimated_cost_centimes", sa.Integer()))
    op.add_column("campaign_drafts", sa.Column("ai_generated_at", sa.DateTime(timezone=True)))
    op.create_index("ix_campaign_drafts_ai_generated_at", "campaign_drafts", ["ai_generated_at"])


def downgrade() -> None:
    op.drop_index("ix_campaign_drafts_ai_generated_at", table_name="campaign_drafts")
    for column in (
        "ai_generated_at",
        "ai_estimated_cost_centimes",
        "ai_output_tokens",
        "ai_input_tokens",
        "ai_model_version",
        "ai_prompt_version",
        "ai_proposal",
    ):
        op.drop_column("campaign_drafts", column)
