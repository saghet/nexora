"""NEXORA ENTITY API Router."""
from fastapi import APIRouter, HTTPException, Query

from app.connectors.base import normalize_document_number
from app.modules.entity.service import analyze_public_entity, search_public_entities

router = APIRouter(prefix="/entities", tags=["NEXORA ENTITY"])


@router.get("/search")
async def search_entities(
    query: str = Query(..., min_length=3, max_length=120, description="Nombre o NIT de entidad estatal"),
    limit: int = Query(default=15, ge=1, le=50),
):
    results = await search_public_entities(query=query, limit=limit)
    return {"query": query, "source_dataset": "h7zv-k39x", "count": len(results), "entities": results}


@router.get("/{entity_nit}/analysis")
async def get_entity_analysis(entity_nit: str):
    nit = normalize_document_number(entity_nit, strip_nit_dv=True)
    if len(nit) < 4:
        raise HTTPException(status_code=422, detail="NIT de entidad inválido.")
    return await analyze_public_entity(nit)
