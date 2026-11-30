"""NEXORA COMPETITORS API Router."""
from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.connectors.base import normalize_document_number
from app.modules.competitors.service import compare_competitors

router = APIRouter(prefix="/competitors", tags=["NEXORA COMPETITORS"])


class CompareRequest(BaseModel):
    documents: List[str] = Field(..., min_length=2, max_length=5, description="Lista de 2 a 5 cédulas o NITs")


@router.post("/compare")
async def compare(payload: CompareRequest):
    valid = [normalize_document_number(d, strip_nit_dv=True) for d in payload.documents]
    unique_valid = list(dict.fromkeys(d for d in valid if len(d) >= 4))
    if len(unique_valid) < 2:
        raise HTTPException(
            status_code=422,
            detail="Debe ingresar al menos 2 cédulas o NITs distintos y válidos para comparar.",
        )
    return await compare_competitors(unique_valid)
