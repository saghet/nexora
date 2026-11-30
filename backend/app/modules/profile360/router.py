"""NEXORA PROFILE 360 API Router."""
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.connectors.base import normalize_document_number
from app.modules.profile360.pdf_report import generate_profile360_pdf
from app.modules.profile360.service import build_profile_360, resolve_profile_query

router = APIRouter(prefix="/profile360", tags=["NEXORA PROFILE 360"])


@router.get("/resolve")
async def resolve_query(
    query: str = Query(..., min_length=3, max_length=150, description="Cédula, NIT, Razón Social o Nombre"),
):
    """Resolve user query: exact document ready for 360 OR unverified nominal candidates list."""
    return await resolve_profile_query(query)


@router.get("/by-document/{document}")
async def get_profile_by_document(document: str):
    """Build full consolidated NEXORA PROFILE 360 strictly by normalized Cédula or NIT."""
    doc_norm = normalize_document_number(document, strip_nit_dv=True)
    if len(doc_norm) < 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ingrese una cédula o NIT válido (mínimo 4 dígitos).",
        )
    return await build_profile_360(document)


@router.get("/by-document/{document}/export-pdf")
async def export_profile_pdf(document: str):
    """Generate and download a real executive PDF report for Profile 360."""
    doc_norm = normalize_document_number(document, strip_nit_dv=True)
    if len(doc_norm) < 4:
        raise HTTPException(status_code=422, detail="Documento inválido para informe PDF.")
    profile = await build_profile_360(document)
    pdf_bytes = generate_profile360_pdf(profile)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="nexora_perfil360_{doc_norm}.pdf"'},
    )
