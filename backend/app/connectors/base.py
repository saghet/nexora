"""Base connector abstractions and deterministic Colombian document normalizers."""
from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Dict, List, Optional


_NON_ALNUM_RE = re.compile(r"[^0-9A-Za-z]")
_DIGITS_ONLY_RE = re.compile(r"[^0-9]")


def normalize_document_number(raw: Optional[str], strip_nit_dv: bool = False) -> str:
    """Deterministically normalize a Colombian Cédula or NIT.

    Handles real-world dirty formats observed in Phase 1:
    - Trailing spaces in PGN SIRI (`"7534386        "`)
    - Decimal suffixes in Supersociedades (`"899999068.00"`)
    - Dots, hyphens, and spaces (`"900.123.456-7"`)
    """
    if not raw:
        return ""
    cleaned = raw.strip()
    # Handle Supersociedades decimal format like "899999068.00"
    if re.fullmatch(r"\d+\.0+", cleaned):
        cleaned = cleaned.split(".")[0]
    # If hyphenated NIT like 900123456-7 and strip_nit_dv requested
    if strip_nit_dv and "-" in cleaned:
        cleaned = cleaned.split("-")[0]
    digits = _DIGITS_ONLY_RE.sub("", cleaned)
    return digits


def parse_cop_amount(raw: Any) -> Decimal:
    """Safely parse monetary strings from Socrata/Supersociedades into Decimal."""
    if raw is None or raw == "":
        return Decimal("0.00")
    if isinstance(raw, Decimal):
        return raw.quantize(Decimal("0.01"))
    if isinstance(raw, (int, float)):
        return Decimal(str(raw)).quantize(Decimal("0.01"))
    text = str(raw).strip().replace("$", "").replace(" ", "")
    # Remove thousands commas when followed by 3 digits
    text = text.replace(",", "")
    try:
        return Decimal(text).quantize(Decimal("0.01"))
    except InvalidOperation:
        return Decimal("0.00")


def sanitize_soql_literal(value: str) -> str:
    """Prevent SoQL injection by escaping single quotes and stripping control chars."""
    cleaned = re.sub(r"[\x00-\x1f\x7f;]", "", value).strip()
    return cleaned.replace("'", "''")


def extract_socrata_url(raw: Any) -> Optional[str]:
    """Socrata URL fields can be either a plain string or {'url': '...'}."""
    if isinstance(raw, dict):
        return raw.get("url")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return None


class SourceConnector(ABC):
    """Multi-country extensible connector interface."""

    country_code: str
    source_name: str

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Verify live reachability of the upstream official source."""
        raise NotImplementedError

    @abstractmethod
    async def query(self, **kwargs: Any) -> List[Dict[str, Any]]:
        """Execute a deterministic query against the official source."""
        raise NotImplementedError
