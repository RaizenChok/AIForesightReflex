"""align company research schema with the current model

Revision ID: 8f2c4a1b7e90
Revises: d1a9ce5f1076
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8f2c4a1b7e90"
down_revision: Union[str, Sequence[str], None] = "d1a9ce5f1076"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("companyresearch", "company_research")
    op.alter_column(
        "company_research",
        "infrastructure_sector",
        new_column_name="primary_infrastructure_role",
    )
    op.alter_column(
        "company_research",
        "growth_score",
        existing_type=sa.Integer(),
        type_=sa.Float(),
    )

    columns = [
        sa.Column("ai_factory_exposure", sa.Float(), nullable=False, server_default="0"),
        sa.Column("exposure_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("moat_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("margin_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("growth_forecast", sa.Float(), nullable=False, server_default="0"),
        sa.Column("risk_adjustment", sa.Float(), nullable=False, server_default="1"),
        sa.Column("operating_margin", sa.Float(), nullable=False, server_default="0"),
        sa.Column("tafgs_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("research_status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    ]
    for column in columns:
        op.add_column("company_research", column)

    op.create_index(
        "ix_company_research_ticker",
        "company_research",
        ["ticker"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_company_research_ticker", table_name="company_research")
    for column_name in (
        "updated_at",
        "created_at",
        "research_status",
        "confidence",
        "tafgs_score",
        "operating_margin",
        "risk_adjustment",
        "growth_forecast",
        "margin_score",
        "moat_score",
        "exposure_score",
        "ai_factory_exposure",
    ):
        op.drop_column("company_research", column_name)
    op.alter_column(
        "company_research",
        "growth_score",
        existing_type=sa.Float(),
        type_=sa.Integer(),
    )
    op.alter_column(
        "company_research",
        "primary_infrastructure_role",
        new_column_name="infrastructure_sector",
    )
    op.rename_table("company_research", "companyresearch")
