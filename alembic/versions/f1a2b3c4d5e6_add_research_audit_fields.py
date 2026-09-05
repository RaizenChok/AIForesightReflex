"""add research audit and scenario fields

Revision ID: f1a2b3c4d5e6
Revises: e4a1b2c3d4e5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "e4a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_COLUMNS = (
    ("is_publicly_listed", sa.Boolean(), sa.text("false")),
    ("eligibility_status", sa.String(), sa.text("'pending'")),
    ("eligibility_reason", sa.String(), sa.text("''")),
    ("secondary_infrastructure_roles", sa.String(), sa.text("''")),
    ("historical_revenue", sa.String(), sa.text("'[]'")),
    ("historical_operating_margin", sa.String(), sa.text("'[]'")),
    ("historical_growth", sa.String(), sa.text("'[]'")),
    ("base_growth_cagr", sa.Float(), sa.text("0.0")),
    ("upside_growth_cagr", sa.Float(), sa.text("0.0")),
    ("downside_growth_cagr", sa.Float(), sa.text("0.0")),
    ("risk_discounts", sa.String(), sa.text("''")),
    ("report_markdown", sa.String(), sa.text("''")),
    ("report_json", sa.String(), sa.text("'{}'")),
)


def upgrade() -> None:
    with op.batch_alter_table("company_research", schema=None) as batch_op:
        for name, column_type, default in _COLUMNS:
            batch_op.add_column(
                sa.Column(name, column_type, nullable=False, server_default=default)
            )


def downgrade() -> None:
    with op.batch_alter_table("company_research", schema=None) as batch_op:
        for name, _, _ in reversed(_COLUMNS):
            batch_op.drop_column(name)
