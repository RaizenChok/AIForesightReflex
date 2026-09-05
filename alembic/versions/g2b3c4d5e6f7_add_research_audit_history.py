"""add research audit history tables

Revision ID: g2b3c4d5e6f7
Revises: f1a2b3c4d5e6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "g2b3c4d5e6f7"
down_revision: Union[str, Sequence[str], None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _common_columns():
    return [
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("research_run_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    ]


def upgrade() -> None:
    op.create_table(
        "research_snapshot",
        *_common_columns()[:3],
        sa.Column("node_name", sa.String(), nullable=False, server_default=""),
        sa.Column("state_json", sa.String(), nullable=False, server_default="{}"),
        _common_columns()[3],
        _common_columns()[4],
    )
    op.create_index("ix_research_snapshot_run", "research_snapshot", ["research_run_id"])

    op.create_table(
        "research_agent_output",
        *_common_columns()[:3],
        sa.Column("agent_name", sa.String(), nullable=False, server_default=""),
        sa.Column("output_json", sa.String(), nullable=False, server_default="{}"),
        sa.Column("status", sa.String(), nullable=False, server_default="completed"),
        _common_columns()[3],
        _common_columns()[4],
    )
    op.create_index("ix_research_agent_output_run", "research_agent_output", ["research_run_id"])

    op.create_table(
        "forecast_revision",
        *_common_columns()[:3],
        sa.Column("base_cagr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("upside_cagr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("downside_cagr", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("prior_base_cagr", sa.Float(), nullable=True),
        _common_columns()[3],
        _common_columns()[4],
    )
    op.create_index("ix_forecast_revision_run", "forecast_revision", ["research_run_id"])

    with op.batch_alter_table("company_research", schema=None) as batch_op:
        batch_op.add_column(sa.Column("score_provenance", sa.String(), nullable=False, server_default="{}"))


def downgrade() -> None:
    with op.batch_alter_table("company_research", schema=None) as batch_op:
        batch_op.drop_column("score_provenance")
    for table_name in ("forecast_revision", "research_agent_output", "research_snapshot"):
        op.drop_index(f"ix_{table_name}_run", table_name=table_name)
        op.drop_table(table_name)
