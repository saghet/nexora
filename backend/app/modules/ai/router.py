"""NEXORA AI API Router (Market Analyst + Third-Party Profile Analyst)."""
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.base import normalize_document_number
from app.connectors.colombia.secop_contracts import THRESHOLD_200M_COP
from app.core.database import get_db
from app.modules.ai.market_analyst import answer_market_question
from app.modules.ai.providers import ProviderConfigError, list_providers_status
from app.modules.ai.service import run_nexora_ai_analysis

router = APIRouter(prefix="/ai", tags=["NEXORA AI"])


class AiAnalyzeRequest(BaseModel):
    document: str = Field(..., min_length=4, max_length=30, description="Cédula o NIT a analizar")
    task_type: Literal["executive_summary", "object_classification", "trends_and_risks", "qa"] = "executive_summary"
    provider: Literal["deterministic", "ollama", "deepseek", "openai", "gemini"] = "deterministic"
    model: Optional[str] = Field(default=None, max_length=80)
    question: Optional[str] = Field(default=None, max_length=500)


class MarketQuestionRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=500)
    year: int = Field(default=2026, ge=2018, le=2030)
    max_value_cop: Decimal = Field(default=THRESHOLD_200M_COP, ge=1000000)
    department: Optional[str] = Field(default=None, max_length=80)
    provider: Literal["deterministic", "ollama", "deepseek", "openai", "gemini"] = "deterministic"
    model: Optional[str] = Field(default=None, max_length=80)


@router.get("/providers")
async def get_providers():
    """Return all supported AI providers and their real configuration status."""
    return {"providers": list_providers_status()}


@router.post("/market-question")
async def ask_market_analyst(payload: MarketQuestionRequest, db: AsyncSession = Depends(get_db)):
    """Ask NEXORA AI natural-language questions over the Colombian public procurement market."""
    try:
        return await answer_market_question(
            db=db,
            question=payload.question,
            year=payload.year,
            max_value_cop=payload.max_value_cop,
            department=payload.department,
            provider=payload.provider,
            model=payload.model,
        )
    except ProviderConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/analyze")
async def analyze(payload: AiAnalyzeRequest):
    doc = normalize_document_number(payload.document, strip_nit_dv=True)
    if len(doc) < 4:
        raise HTTPException(status_code=422, detail="Ingrese una cédula o NIT válido (mínimo 4 dígitos).")
    try:
        return await run_nexora_ai_analysis(
            document=payload.document,
            task_type=payload.task_type,
            provider=payload.provider,
            model=payload.model,
            question=payload.question,
        )
    except ProviderConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
