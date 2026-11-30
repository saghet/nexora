from typing import Optional

from sqlalchemy import Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class Country(Base):
    __tablename__ = "countries"

    code: Mapped[str] = mapped_column(String(2), primary_key=True)  # e.g. 'CO'
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), nullable=False)  # e.g. 'COP'


class Department(UUIDTimestampMixin, Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("country_code", "divipola_code", name="uq_department_country_code"),)

    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("countries.code"), default="CO", nullable=False)
    divipola_code: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)


class Municipality(UUIDTimestampMixin, Base):
    __tablename__ = "municipalities"
    __table_args__ = (UniqueConstraint("country_code", "divipola_code", name="uq_municipality_country_code"),)

    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("countries.code"), default="CO", nullable=False)
    department_code: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    divipola_code: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), index=True, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)


class PublicEntity(UUIDTimestampMixin, Base):
    __tablename__ = "public_entities"
    __table_args__ = (UniqueConstraint("country_code", "nit_normalized", name="uq_public_entity_country_nit"),)

    country_code: Mapped[str] = mapped_column(String(2), default="CO", index=True, nullable=False)
    nit_normalized: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    secop_code: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    order_level: Mapped[Optional[str]] = mapped_column(String(60))  # Nacional / Territorial
    sector: Mapped[Optional[str]] = mapped_column(String(150))
    legal_nature: Mapped[Optional[str]] = mapped_column(String(150))
    department: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(140), index=True)
    representative_name: Mapped[Optional[str]] = mapped_column(String(200))
    representative_role: Mapped[Optional[str]] = mapped_column(String(120))
    website: Mapped[Optional[str]] = mapped_column(String(300))
    source_dataset: Mapped[str] = mapped_column(String(60), default="h7zv-k39x", nullable=False)
