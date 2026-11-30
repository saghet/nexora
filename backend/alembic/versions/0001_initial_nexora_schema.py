"""Initial NEXORA multi-tenant, multi-country schema.

Revision ID: 0001_initial_nexora
Revises:
Create Date: 2026-11-26 10:05:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_nexora"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Core SaaS Multi-Tenant tables
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False, unique=True),
        sa.Column("tax_id", sa.String(40), nullable=True),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)
    op.create_index("ix_organizations_tax_id", "organizations", ["tax_id"])

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("OWNER", "ADMIN", "ANALYST", "VIEWER", name="user_role_enum"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("plan_tier", sa.Enum("FREE", "PROFESSIONAL", "BUSINESS", "ENTERPRISE", name="plan_tier_enum"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="ACTIVE"),
        sa.Column("monthly_query_limit", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("queries_used_this_month", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_users", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_watchlists", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("api_access_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("billing_provider", sa.String(50), nullable=True),
        sa.Column("external_customer_id", sa.String(120), nullable=True),
    )

    op.create_table(
        "api_keys",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("key_prefix", sa.String(20), nullable=False, unique=True),
        sa.Column("key_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_api_keys_organization_id", "api_keys", ["organization_id"])

    # 2. Catalog tables
    op.create_table(
        "countries",
        sa.Column("code", sa.String(2), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("currency_code", sa.String(3), nullable=False),
    )
    op.execute("INSERT INTO countries (code, name, currency_code) VALUES ('CO', 'Colombia', 'COP')")

    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), sa.ForeignKey("countries.code"), nullable=False, server_default="CO"),
        sa.Column("divipola_code", sa.String(10), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.UniqueConstraint("country_code", "divipola_code", name="uq_department_country_code"),
    )

    op.create_table(
        "municipalities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), sa.ForeignKey("countries.code"), nullable=False, server_default="CO"),
        sa.Column("department_code", sa.String(10), nullable=False),
        sa.Column("divipola_code", sa.String(10), nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.UniqueConstraint("country_code", "divipola_code", name="uq_municipality_country_code"),
    )

    op.create_table(
        "public_entities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("nit_normalized", sa.String(30), nullable=False),
        sa.Column("secop_code", sa.String(50), nullable=True),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("order_level", sa.String(60), nullable=True),
        sa.Column("sector", sa.String(150), nullable=True),
        sa.Column("legal_nature", sa.String(150), nullable=True),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("municipality", sa.String(140), nullable=True),
        sa.Column("representative_name", sa.String(200), nullable=True),
        sa.Column("representative_role", sa.String(120), nullable=True),
        sa.Column("website", sa.String(300), nullable=True),
        sa.Column("source_dataset", sa.String(60), nullable=False, server_default="h7zv-k39x"),
        sa.UniqueConstraint("country_code", "nit_normalized", name="uq_public_entity_country_nit"),
    )

    # 3. Procurement tables
    op.create_table(
        "contracts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("source_system", sa.String(30), nullable=False),
        sa.Column("source_dataset", sa.String(30), nullable=False),
        sa.Column("source_record_id", sa.String(120), nullable=False),
        sa.Column("contract_reference", sa.String(150), nullable=True),
        sa.Column("process_id", sa.String(150), nullable=True),
        sa.Column("entity_nit_normalized", sa.String(30), nullable=True),
        sa.Column("entity_name", sa.String(350), nullable=False),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("municipality", sa.String(140), nullable=True),
        sa.Column("entity_order", sa.String(60), nullable=True),
        sa.Column("sector", sa.String(150), nullable=True),
        sa.Column("contractor_doc_type", sa.String(60), nullable=True),
        sa.Column("contractor_doc_normalized", sa.String(40), nullable=False),
        sa.Column("contractor_name", sa.String(350), nullable=False),
        sa.Column("is_pyme", sa.Boolean(), nullable=True),
        sa.Column("status", sa.String(80), nullable=True),
        sa.Column("modality", sa.String(160), nullable=True),
        sa.Column("contract_type", sa.String(120), nullable=True),
        sa.Column("unspsc_code", sa.String(40), nullable=True),
        sa.Column("object_description", sa.Text(), nullable=True),
        sa.Column("contract_value_cop", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("additions_value_cop", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("paid_value_cop", sa.Numeric(18, 2), nullable=True),
        sa.Column("is_lte_200m_cop", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("signed_at", sa.Date(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("days_added", sa.Integer(), nullable=True),
        sa.Column("source_url", sa.String(600), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("country_code", "source_dataset", "source_record_id", name="uq_contract_source_record"),
    )
    op.create_index("ix_contracts_contractor_value", "contracts", ["contractor_doc_normalized", "contract_value_cop"])
    op.create_index("ix_contracts_entity_signed", "contracts", ["entity_nit_normalized", "signed_at"])

    op.create_table(
        "contract_additions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_dataset", sa.String(30), nullable=False, server_default="cb9c-h8sn"),
        sa.Column("addition_id", sa.String(120), nullable=False),
        sa.Column("contract_source_id", sa.String(120), nullable=False),
        sa.Column("addition_type", sa.String(120), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("source_dataset", "addition_id", name="uq_addition_source_id"),
    )
    op.create_index("ix_contract_additions_contract_source_id", "contract_additions", ["contract_source_id"])

    op.create_table(
        "procurement_processes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("process_id", sa.String(120), nullable=False),
        sa.Column("reference", sa.String(160), nullable=True),
        sa.Column("entity_nit_normalized", sa.String(30), nullable=True),
        sa.Column("entity_name", sa.String(350), nullable=False),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("municipality", sa.String(140), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("phase", sa.String(100), nullable=True),
        sa.Column("status", sa.String(100), nullable=True),
        sa.Column("modality", sa.String(160), nullable=True),
        sa.Column("unspsc_code", sa.String(40), nullable=True),
        sa.Column("base_price_cop", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_url", sa.String(600), nullable=True),
        sa.UniqueConstraint("country_code", "process_id", name="uq_process_country_id"),
    )

    op.create_table(
        "annual_procurement_plans",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("paa_item_id", sa.String(120), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=True),
        sa.Column("entity_nit_normalized", sa.String(30), nullable=True),
        sa.Column("entity_name", sa.String(350), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("modality", sa.String(160), nullable=True),
        sa.Column("unspsc_codes", sa.String(255), nullable=True),
        sa.Column("expected_value_cop", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("expected_start_date", sa.Date(), nullable=True),
        sa.Column("source_url", sa.String(600), nullable=True),
        sa.UniqueConstraint("country_code", "paa_item_id", name="uq_paa_country_item"),
    )

    # 4. Corporate, Verification, Monitoring & Audit tables
    op.create_table(
        "company_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="CO"),
        sa.Column("doc_type", sa.String(60), nullable=True),
        sa.Column("doc_normalized", sa.String(40), nullable=False),
        sa.Column("legal_name", sa.String(350), nullable=False),
        sa.Column("chamber_of_commerce", sa.String(150), nullable=True),
        sa.Column("mercantile_registration", sa.String(80), nullable=True),
        sa.Column("registration_status", sa.String(60), nullable=True),
        sa.Column("last_renewed_year", sa.Integer(), nullable=True),
        sa.Column("has_rup_registration", sa.Boolean(), nullable=True),
        sa.Column("ciiu_primary", sa.String(20), nullable=True),
        sa.Column("company_type", sa.String(120), nullable=True),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("municipality", sa.String(140), nullable=True),
        sa.Column("latest_revenue_cop", sa.Numeric(18, 2), nullable=True),
        sa.Column("latest_assets_cop", sa.Numeric(18, 2), nullable=True),
        sa.Column("latest_financial_year", sa.Integer(), nullable=True),
        sa.Column("sources_metadata", sa.JSON(), nullable=True),
        sa.UniqueConstraint("country_code", "doc_normalized", name="uq_company_country_doc"),
    )

    op.create_table(
        "verification_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("subject_doc_normalized", sa.String(40), nullable=False),
        sa.Column("source_name", sa.String(120), nullable=False),
        sa.Column("source_dataset_or_url", sa.String(500), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "CONFIRMED_OFFICIAL",
                "OPEN_DATA_COINCIDENCE",
                "NOMINAL_MATCH_UNVERIFIED",
                "NO_RECORDS_FOUND",
                "NOT_AVAILABLE",
                "MANUAL_OFFICIAL_LINK",
                name="verification_status_enum",
            ),
            nullable=False,
        ),
        sa.Column("records_found_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("legal_disclaimer", sa.Text(), nullable=False),
        sa.Column("queried_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "watchlists",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("target_type", sa.String(40), nullable=False),
        sa.Column("target_identifier", sa.String(200), nullable=False),
        sa.Column("label", sa.String(200), nullable=False),
        sa.Column("notify_email", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notify_channels_config", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "search_history",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("module", sa.String(60), nullable=False),
        sa.Column("query_text", sa.String(300), nullable=False),
        sa.Column("filters_json", sa.JSON(), nullable=True),
        sa.Column("results_count", sa.Integer(), nullable=False, server_default="0"),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource", sa.String(120), nullable=False),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("user_agent", sa.String(300), nullable=True),
        sa.Column("details_json", sa.JSON(), nullable=True),
    )
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])


def downgrade() -> None:
    for table in [
        "audit_logs",
        "search_history",
        "watchlists",
        "verification_logs",
        "company_profiles",
        "annual_procurement_plans",
        "procurement_processes",
        "contract_additions",
        "contracts",
        "public_entities",
        "municipalities",
        "departments",
        "countries",
        "api_keys",
        "subscriptions",
        "users",
        "organizations",
    ]:
        op.drop_table(table)
