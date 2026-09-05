"""add score provenance and forecast calculation inputs

Revision ID: h3c4d5e6f7g8
Revises: g2b3c4d5e6f7
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "h3c4d5e6f7g8"
down_revision: Union[str, Sequence[str], None] = "g2b3c4d5e6f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("forecast_revision", schema=None) as batch_op:
        batch_op.add_column(sa.Column("assumptions_json", sa.String(), nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("formula_version", sa.String(), nullable=False, server_default=""))
    with op.batch_alter_table("company_research", schema=None) as batch_op:
        batch_op.add_column(sa.Column("score_inputs", sa.String(), nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("score_formula_version", sa.String(), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("exposure_reconciliation", sa.String(), nullable=False, server_default="{}"))


def downgrade() -> None:
    with op.batch_alter_table("company_research", schema=None) as batch_op:
        batch_op.drop_column("exposure_reconciliation")
        batch_op.drop_column("score_formula_version")
        batch_op.drop_column("score_inputs")
    with op.batch_alter_table("forecast_revision", schema=None) as batch_op:
        batch_op.drop_column("formula_version")
        batch_op.drop_column("assumptions_json")