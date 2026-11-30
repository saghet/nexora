from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class ContractAdditionOut(BaseModel):
    addition_id: str
    contract_id: str
    addition_type: str
    description: str
    registered_at: Optional[str] = None


class ContractOut(BaseModel):
    contract_id: str
    reference: Optional[str] = None
    process_id: Optional[str] = None
    source_system: str
    source_dataset: str
    entity_name: str
    entity_nit: Optional[str] = None
    department: Optional[str] = None
    municipality: Optional[str] = None
    entity_order: Optional[str] = None
    sector: Optional[str] = None
    contractor_doc_type: Optional[str] = None
    contractor_doc: str
    contractor_name: str
    is_pyme: Optional[bool] = None
    status: Optional[str] = None
    modality: Optional[str] = None
    contract_type: Optional[str] = None
    unspsc_code: Optional[str] = None
    object_description: Optional[str] = None
    contract_value_cop: Decimal
    paid_value_cop: Optional[Decimal] = None
    is_lte_200m_cop: bool
    signed_at: Optional[str] = None
    signed_year: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    days_added: Optional[int] = None
    additions_count: int = 0
    additions: List[ContractAdditionOut] = []
    source_url: Optional[str] = None
    fetched_at: str


class BreakdownItem(BaseModel):
    label: str
    count: int
    total_value_cop: Decimal


class ContractsSummary(BaseModel):
    total_contracts: int
    total_value_cop: Decimal
    average_value_cop: Decimal
    lte_200m_count: int
    lte_200m_value_cop: Decimal
    threshold_cop: Decimal
    distinct_entities_count: int
    contracts_with_additions_count: int
    total_additions_count: int
    secop2_count: int
    secop1_count: int


class SourceQueryMeta(BaseModel):
    dataset_id: str
    name: str
    status: str
    error: Optional[str] = None
    records_fetched: int
    fetched_at: str


class ContractSearchResponse(BaseModel):
    query_document_normalized: str
    contractor_names_observed: List[str]
    match_policy: str
    summary: ContractsSummary
    by_entity: List[BreakdownItem]
    by_modality: List[BreakdownItem]
    by_year: List[BreakdownItem]
    by_status: List[BreakdownItem]
    available_filters: dict
    sources: List[SourceQueryMeta]
    contracts: List[ContractOut]
