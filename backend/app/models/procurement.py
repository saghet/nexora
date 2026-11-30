from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, Date, DateTime, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class Contract(UUIDTimestampMixin, Base):
    """Normalized public contract record (SECOP I / SECOP II / SECOP Integrado / TVEC)."""

    __tablename__ = "contracts"
    __table_args__ = (
        UniqueConstraint("country_code", "source_dataset", "source_record_id", name="uq_contract_source_record"),
        Index("ix_contracts_contractor_value", "contractor_doc_normalized", "contract_value_cop"),
        Index("ix_contracts_entity_signed", "entity_nit_normalized", "signed_at"),
    )

    country_code: Mapped[str] = mapped_column(String(2), default="CO", index=True, nullable=False)
    source_system: Mapped[str] = mapped_column(String(30), index=True, nullable=False)  # SECOP_I, SECOP_II, TVEC
    source_dataset: Mapped[str] = mapped_column(String(30), nullable=False)  # e.g. jbjy-vk9h, rpmr-utcd
    source_record_id: Mapped[str] = mapped_column(String(120), nullable=False)

    contract_reference: Mapped[Optional[str]] = mapped_column(String(150), index=True)
    process_id: Mapped[Optional[str]] = mapped_column(String(150), index=True)

    # Contracting public entity
    entity_nit_normalized: Mapped[Optional[str]] = mapped_column(String(30), index=True)
    entity_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(140), index=True)
    entity_order: Mapped[Optional[str]] = mapped_column(String(60))
    sector: Mapped[Optional[str]] = mapped_column(String(150))

    # Contractor (Natural or Legal person)
    contractor_doc_type: Mapped[Optional[str]] = mapped_column(String(60))
    contractor_doc_normalized: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    contractor_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    is_pyme: Mapped[Optional[bool]] = mapped_column(Boolean)

    # Contract details
    status: Mapped[Optional[str]] = mapped_column(String(80), index=True)
    modality: Mapped[Optional[str]] = mapped_column(String(160), index=True)
    contract_type: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    unspsc_code: Mapped[Optional[str]] = mapped_column(String(40), index=True)
    object_description: Mapped[Optional[str]] = mapped_column(Text)

    # Financial & Dates (strictly deterministic NUMERIC)
    contract_value_cop: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), index=True, nullable=False)
    additions_value_cop: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), nullable=False)
    paid_value_cop: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2))
    is_lte_200m_cop: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)

    signed_at: Mapped[Optional[date]] = mapped_column(Date, index=True)
    signed_year: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    signed_month: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    days_added: Mapped[Optional[int]] = mapped_column(Integer)

    # Market Intelligence segmentation (preserves original description + allows manual correction)
    unspsc_segment: Mapped[Optional[str]] = mapped_column(String(20), index=True)
    market_category: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    market_category_override: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    recurrent_need_cluster: Mapped[Optional[str]] = mapped_column(String(140), index=True)
    classification_method: Mapped[Optional[str]] = mapped_column(String(40))

    source_url: Mapped[Optional[str]] = mapped_column(String(600))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EtlSyncRun(UUIDTimestampMixin, Base):
    """Audit & monitoring table for historical and incremental market data ingestion."""

    __tablename__ = "etl_sync_runs"

    country_code: Mapped[str] = mapped_column(String(2), default="CO", nullable=False)
    source_dataset: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    sync_mode: Mapped[str] = mapped_column(String(30), default="INCREMENTAL", nullable=False)
    max_value_cop: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("200000000.00"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, nullable=False)  # RUNNING, COMPLETED, FAILED
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    records_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_inserted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_skipped_duplicates: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    filters_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)


class ContractAddition(UUIDTimestampMixin, Base):
    __tablename__ = "contract_additions"
    __table_args__ = (
        UniqueConstraint("source_dataset", "addition_id", name="uq_addition_source_id"),
    )

    source_dataset: Mapped[str] = mapped_column(String(30), default="cb9c-h8sn", nullable=False)
    addition_id: Mapped[str] = mapped_column(String(120), nullable=False)
    contract_source_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    addition_type: Mapped[Optional[str]] = mapped_column(String(120))
    description: Mapped[Optional[str]] = mapped_column(Text)
    registered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class ProcurementProcess(UUIDTimestampMixin, Base):
    """Open & historical procurement opportunities (SECOP II p6dx-8zbt)."""

    __tablename__ = "procurement_processes"
    __table_args__ = (
        UniqueConstraint("country_code", "process_id", name="uq_process_country_id"),
    )

    country_code: Mapped[str] = mapped_column(String(2), default="CO", index=True, nullable=False)
    process_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    reference: Mapped[Optional[str]] = mapped_column(String(160))
    entity_nit_normalized: Mapped[Optional[str]] = mapped_column(String(30), index=True)
    entity_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(140), index=True)
    title: Mapped[Optional[str]] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    phase: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    status: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    modality: Mapped[Optional[str]] = mapped_column(String(160), index=True)
    unspsc_code: Mapped[Optional[str]] = mapped_column(String(40), index=True)
    base_price_cop: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), index=True, nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(600))


class AnnualProcurementPlan(UUIDTimestampMixin, Base):
    """Planes Anuales de Adquisiciones (PAA - 9sue-ezhx)."""

    __tablename__ = "annual_procurement_plans"
    __table_args__ = (
        UniqueConstraint("country_code", "paa_item_id", name="uq_paa_country_item"),
    )

    country_code: Mapped[str] = mapped_column(String(2), default="CO", index=True, nullable=False)
    paa_item_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    fiscal_year: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    entity_nit_normalized: Mapped[Optional[str]] = mapped_column(String(30), index=True)
    entity_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    modality: Mapped[Optional[str]] = mapped_column(String(160))
    unspsc_codes: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    expected_value_cop: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), nullable=False)
    expected_start_date: Mapped[Optional[date]] = mapped_column(Date)
    source_url: Mapped[Optional[str]] = mapped_column(String(600))
