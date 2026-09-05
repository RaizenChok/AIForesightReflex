"""add auditable research runs

Revision ID: e4a1b2c3d4e5
Revises: dfde6094095d
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e4a1b2c3d4e5"
down_revision: Union[str, Sequence[str], None] = "dfde6094095d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "research_run",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="running"),
        sa.Column("error_message", sa.String(), nullable=False, server_default=""),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_research_run_ticker", "research_run", ["ticker"])

    for table_name in ("company_research", "research_evidence"):
        op.add_column(
            table_name,
            sa.Column("research_run_id", sa.Integer(), nullable=True),
        )
        op.create_index(
            f"ix_{table_name}_research_run_id",
            table_name,
            ["research_run_id"],
        )


def downgrade() -> None:
    for table_name in ("company_research", "research_evidence"):
        op.drop_index(
            f"ix_{table_name}_research_run_id",
            table_name=table_name,
        )
        op.drop_column(table_name, "research_run_id")

    op.drop_index("ix_research_run_ticker", table_name="research_run")
    op.drop_table("research_run")