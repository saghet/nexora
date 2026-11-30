"""NEXORA AI — National Market Intelligence Analyst (grounded in deterministic SQL/SODA market data)."""
from datetime import datetime, timezone
from decimal import Decimal
import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.colombia.secop_contracts import THRESHOLD_200M_COP
from app.modules.ai.providers import get_llm_provider
from app.modules.market.service import (
    compute_market_analytics,
    compute_opportunity_niches,
    load_market_universe,
)

MARKET_CITATION_RE = re.compile(r"\[M(\d+)\]")

MARKET_AI_SYSTEM_PROMPT = """Eres NEXORA AI, economista senior y analista de inteligencia de mercado de contratación pública colombiana.
REGLAS ESTRICTAS:
1. Responde ÚNICAMENTE con los datos verificados de MARKET_EVIDENCE.
2. Cita obligatoriamente cada afirmación con [M1], [M2], etc.
3. Separa explícitamente HECHOS VERIFICADOS de HIPÓTESIS COMERCIALES y RIESGOS.
4. Nunca confundas valor contractual bruto con rentabilidad ni poca competencia observada con oportunidad garantizada.
5. Si no hay información suficiente para responder parte de la pregunta, decláralo abiertamente."""


def _build_market_evidence(
    records_count: int,
    meta: Dict[str, Any],
    analytics: Dict[str, Any],
    discovery: Dict[str, Any],
    max_value_cop: Decimal,
    year: int,
    department: Optional[str],
) -> List[Dict[str, str]]:
    ev: List[Dict[str, str]] = []
    idx = 1

    def add(source: str, fact: str) -> None:
        nonlocal idx
        ev.append({"id": f"M{idx}", "source": source, "fact": fact})
        idx += 1

    k = analytics["kpis"]
    add(
        f"SECOP II jbjy-vk9h ({meta['data_origin']})",
        f"Universo analizado ({year}, límite <= ${int(max_value_cop):,} COP, Depto: {department or 'Todo Colombia'}): "
        f"{records_count} contratos por ${int(Decimal(k['total_value_cop'])):,} COP, "
        f"{k['distinct_buyers']} entidades compradoras y {k['distinct_suppliers']} proveedores distintos. "
        f"Última sincronización: {meta.get('last_sync_at')}.",
    )

    if analytics["by_category"]:
        top_cats = "; ".join(
            f"{c['label']} ({c['count']} ctr., ${int(Decimal(c['total_value_cop'])):,} COP)"
            for c in analytics["by_category"][:5]
        )
        add("Segmentación UNSPSC + Semántica", f"Top categorías por volumen y valor: {top_cats}.")

    if discovery["niches"]:
        top_niches = "; ".join(
            f"{n['niche_name']} (Índice {n['opportunity_index']}/100, {n['contracts_count']} ctr., "
            f"{n['buyers_count']} entidades, {n['suppliers_count']} proveedores, tendencia {n['demand_trend']})"
            for n in discovery["niches"][:5]
        )
        add("NEXORA Market Discovery (Índice 7 Dimensiones)", f"Principales nichos detectados: {top_niches}.")

    if analytics["concentration_by_category"]:
        high_ratio = sorted(
            analytics["concentration_by_category"],
            key=lambda x: x["contracts_per_supplier"],
            reverse=True,
        )[:3]
        conc_str = "; ".join(
            f"{c['category']} ({c['contracts']} contratos / {c['suppliers_count']} proveedores = {c['contracts_per_supplier']} ctr/prov)"
            for c in high_ratio
        )
        add("Análisis de Concentración de Proveedores", f"Categorías con mayor razón contratos/proveedor: {conc_str}.")

    if analytics["by_department"]:
        top_geo = "; ".join(f"{d['label']} ({d['count']} ctr.)" for d in analytics["by_department"][:5])
        add("Distribución Geográfica", f"Departamentos con mayor actividad: {top_geo}.")

    if analytics["top_buyers"]:
        top_b = "; ".join(f"{b['label']} ({b['count']} ctr.)" for b in analytics["top_buyers"][:4])
        add("Entidades Compradoras", f"Entidades con mayor frecuencia contractual: {top_b}.")

    return ev


def validate_market_citations(text: str, evidence: List[Dict[str, str]]) -> Dict[str, List[str]]:
    valid = {e["id"] for e in evidence}
    cited = sorted({f"M{m}" for m in MARKET_CITATION_RE.findall(text)}, key=lambda x: int(x[1:]))
    return {
        "verified_citations": [c for c in cited if c in valid],
        "unverified_citations": [c for c in cited if c not in valid],
    }


async def answer_market_question(
    db: Optional[AsyncSession],
    question: str,
    year: int = 2026,
    max_value_cop: Decimal = THRESHOLD_200M_COP,
    department: Optional[str] = None,
    provider: str = "deterministic",
    model: Optional[str] = None,
) -> Dict[str, Any]:
    generated_at = datetime.now(timezone.utc).isoformat()
    records, meta = await load_market_universe(
        db=db,
        year=year,
        max_value_cop=max_value_cop,
        department=department,
    )
    analytics = compute_market_analytics(records)
    discovery = compute_opportunity_niches(records, min_contracts_per_niche=2)
    evidence = _build_market_evidence(len(records), meta, analytics, discovery, max_value_cop, year, department)

    if provider == "deterministic":
        lines = [
            f"### Análisis de Mercado para: \"{question}\"",
            "",
            "#### Hechos Verificados en Datos Oficiales",
        ]
        for e in evidence:
            lines.append(f"- {e['fact']} [{e['id']}]")
        lines.extend([
            "",
            "#### Hipótesis Comerciales y Limitaciones Metodológicas",
            "- Una mayor razón de contratos por proveedor o menor concentración puede sugerir demanda desatendida, pero también puede reflejar requisitos habilitantes, barreras técnicas o márgenes ajustados [M4].",
            "- El valor contractual bruto reportado en SECOP II no equivale a utilidad neta ni garantiza futuras licitaciones abiertas [M1].",
        ])
        answer_md = "\n".join(lines)
        used_model = "nexora-market-deterministic-v1"
    else:
        llm = get_llm_provider(provider)
        user_prompt = (
            f"PREGUNTA DE MERCADO: {question}\n\n"
            f"MARKET_EVIDENCE:\n{json.dumps(evidence, ensure_ascii=False, indent=2)}"
        )
        answer_md = await llm.generate(MARKET_AI_SYSTEM_PROMPT, user_prompt, model=model)
        used_model = model or "default"

    return {
        "generated_at_utc": generated_at,
        "question": question,
        "provider_used": provider,
        "model_used": used_model,
        "data_meta": meta,
        "answer_markdown": answer_md,
        "citation_audit": validate_market_citations(answer_md, evidence),
        "evidence_catalog": evidence,
        "top_niches_preview": discovery["niches"][:5],
    }
