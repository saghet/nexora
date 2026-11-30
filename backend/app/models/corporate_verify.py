import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class VerificationStatus(str, enum.Enum):
    CONFIRMED_OFFICIAL = "CONFIRMED_OFFICIAL"
    OPEN_DATA_COINCIDENCE = "OPEN_DATA_COINCIDENCE"
    NOMINAL_MATCH_UNVERIFIED = "NOMINAL_MATCH_UNVERIFIED"
    NO_RECORDS_FOUND = "NO_RECORDS_FOUND"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    MANUAL_OFFICIAL_LINK = "MANUAL_OFFICIAL_LINK"


class CompanyProfile(UUIDTimestampMixin, Base):
    """Consolidated public corporate profile (RUES abierto c82u-588k + SECOP II qmzu-gj57 + Supersociedades)."""

    __tablename__ = "company_profiles"
    __table_args__ = (
        UniqueConstraint("country_code", "doc_normalized", name="uq_company_country_doc"),
    )

    country_code: Mapped[str] = mapped_column(String(2), default="CO", index=True, nullable=False)
    doc_type: Mapped[Optional[str]] = mapped_column(String(60))
    doc_normalized: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    legal_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    chamber_of_commerce: Mapped[Optional[str]] = mapped_column(String(150))
    mercantile_registration: Mapped[Optional[str]] = mapped_column(String(80))
    registration_status: Mapped[Optional[str]] = mapped_column(String(60))
    last_renewed_year: Mapped[Optional[int]] = mapped_column(Integer)
    has_rup_registration: Mapped[Optional[bool]] = mapped_column(Boolean)
    ciiu_primary: Mapped[Optional[str]] = mapped_column(String(20), index=True)
    company_type: Mapped[Optional[str]] = mapped_column(String(120))
    department: Mapped[Optional[str]] = mapped_column(String(120))
    municipality: Mapped[Optional[str]] = mapped_column(String(140))
    latest_revenue_cop: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2))
    latest_assets_cop: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2))
    latest_financial_year: Mapped[Optional[int]] = mapped_column(Integer)
    sources_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)


class VerificationLog(UUIDTimestampMixin, Base):
    """Ley 1581 compliant verification trace log (never presents unverified coincidences as confirmed sanctions)."""

    __tablename__ = "verification_logs"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    subject_doc_normalized: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_dataset_or_url: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, name="verification_status_enum"), nullable=False
    )
    records_found_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    legal_disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    queried_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Watchlist(UUIDTimestampMixin, Base):
    """NEXORA MONITOR watchlists per organization (tenant-isolated)."""

    __tablename__ = "watchlists"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    target_type: Mapped[str] = mapped_column(String(40), nullable=False)  # CONTRACTOR, ENTITY, KEYWORD
    target_identifier: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    notify_email: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_channels_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # Future Telegram/WhatsApp
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class SearchHistory(UUIDTimestampMixin, Base):
    __tablename__ = "search_history"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    module: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    query_text: Mapped[str] = mapped_column(String(300), nullable=False)
    filters_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    results_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class AuditLog(UUIDTimestampMixin, Base):
    """Immutable OWASP & Ley 1581 security audit log."""

    __tablename__ = "audit_logs"

    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), index=True)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), index=True)
    action: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    resource: Mapped[str] = mapped_column(String(120), nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64))
    user_agent: Mapped[Optional[str]] = mapped_column(String(300))
    details_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
