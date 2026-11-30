"""Market Intelligence fields on contracts + etl_sync_runs table.

Revision ID: 0002_market_intelligence
Revises: 0001_initial_nexora
Create Date: 2026-11-30 14:50:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_market_intelligence"
down_revision: Union[str, None] = "0001_initial_nexora"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("contracts", sa.Column("signed_year", sa.Integer(), nullable=True))
    op.add_column("contracts", sa.Column("signed_month", sa.Integer(), nullable=True))
    op.add_column("contracts", sa.Column("unspsc_segment", sa.String(20), nullable=True))
    op.add_column("contracts", sa.Column("market_category", sa.String(120), nullable=True))
    op.add_column("contracts", sa.Column("market_category_override", sa.String(120), nullable=True))
    op.add_column("contracts", sa.Column("recurrent_need_cluster", sa.String(140), nullable=True))
    op.add_column("contracts", sa.Column("classification_method", sa.String(40), nullable=True))

    op.create_index("ix_contracts_signed_year", "contracts", ["signed_year"])
    op.create_index("ix_contracts_market_category", "contracts", ["market_category"])
    op.create_index("ix_contracts_recurrent_need_cluster", "contracts", ["recurrent_need_cluster"])

    op.create_table(
        "etl_sync_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("source_dataset", sa.String(40), nullable=False),
        sa.Column("sync_mode", sa.String(30), nullable=False, server_default="INCREMENTAL"),
        sa.Column("max_value_cop", sa.Numeric(18, 2), nullable=False, server_default="200000000.00"),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("records_fetched", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_inserted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_skipped_duplicates", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("filters_json", sa.JSON(), nullable=True),
    )
    op.create_index("ix_etl_sync_runs_source_dataset", "etl_sync_runs", ["source_dataset"])
    op.create_index("ix_etl_sync_runs_status", "etl_sync_runs", ["status"])


def downgrade() -> None:
    op.drop_table("etl_sync_runs")
    op.drop_index("ix_contracts_recurrent_need_cluster", table_name="contracts")
    op.drop_index("ix_contracts_market_category", table_name="contracts")
    op.drop_index("ix_contracts_signed_year", table_name="contracts")
    for col in (
        "classification_method",
        "recurrent_need_cluster",
        "market_category_override",
        "market_category",
        "unspsc_segment",
        "signed_month",
        "signed_year",
    ):
        op.drop_column("contracts", col)
