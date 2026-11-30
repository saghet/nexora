"""NEXORA AI grounded analysis service with strict citation traceability."""
from datetime import datetime, timezone
from decimal import Decimal
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from app.modules.ai.providers import get_llm_provider
from app.modules.profile360.service import build_profile_360

CITATION_PATTERN = re.compile(r"\[E(\d+)\]")

SECTOR_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("Tecnología, Software y TIC", ("software", "tecnolog", "sistema", "datos", "nube", "licencia", "ciberseguridad", "internet", "ti ", "informátic", "informatic")),
    ("Infraestructura y Obra Civil", ("obra", "vía", "via ", "construcci", "mantenimiento vial", "infraestructura", "paviment", "acueducto", "puente", "edific")),
    ("Salud y Dotación Médica", ("salud", "medicament", "hospital", "clínic", "clinic", "biomédic", "biomedic", "insumos médicos", "ips")),
    ("Consultoría e Interventoría", ("consultor", "interventor", "asesor", "auditor", "estudios y diseños", "diagnóstico")),
    ("Logística, Transporte y Suministros", ("suministro", "transporte", "vehícul", "vehicul", "combustible", "dotación", "papeleria", "papelería", "aliment")),
    ("Seguridad y Vigilancia", ("vigilancia", "seguridad privada", "monitoreo", "guarda")),
    ("Servicios Profesionales y Apoyo a la Gestión", ("prestación de servicios", "prestacion de servicios", "apoyo a la gestión", "apoyo a la gestion", "profesional")),
]

STRICT_SYSTEM_PROMPT = """Eres NEXORA AI, analista senior de inteligencia empresarial y contratación pública de Colombia.
REGLAS INNEGOCIABLES:
1. Responde ÚNICAMENTE con hechos presentes en el bloque EVIDENCE_CATALOG entregado.
2. PROHIBIDO inventar cifras, fechas, sanciones, nombres o conclusiones no respaldadas por evidencia.
3. Cada afirmación importante DEBE incluir su cita exacta entre corchetes, por ejemplo [E1], [E2].
4. Distingue siempre entre información confirmada y coincidencias en datos abiertos que requieren certificado oficial.
5. Si un dato no está disponible en EVIDENCE_CATALOG, indícalo explícitamente como "No disponible en las fuentes consultadas".
Responde en español ejecutivo, claro y conciso."""


def classify_contract_objects(contracts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deterministically classify contract objects into Colombian procurement sectors."""
    buckets: Dict[str, Dict[str, Any]] = {}
    for c in contracts:
        text = f"{c.get('object_description') or ''} {c.get('contract_type') or ''}".lower()
        assigned = "Otros / General"
        for sector_name, keywords in SECTOR_RULES:
            if any(kw in text for kw in keywords):
                assigned = sector_name
                break
        entry = buckets.setdefault(
            assigned,
            {"sector": assigned, "count": 0, "total_value_cop": Decimal("0.00"), "sample_contract_ids": []},
        )
        entry["count"] += 1
        entry["total_value_cop"] += Decimal(str(c.get("contract_value_cop") or "0"))
        if len(entry["sample_contract_ids"]) < 3 and c.get("contract_id"):
            entry["sample_contract_ids"].append(c["contract_id"])

    out = list(buckets.values())
    out.sort(key=lambda x: (x["total_value_cop"], x["count"]), reverse=True)
    return [
        {
            "sector": x["sector"],
            "count": x["count"],
            "total_value_cop": str(x["total_value_cop"]),
            "sample_contract_ids": x["sample_contract_ids"],
        }
        for x in out
    ]


def build_evidence_catalog(profile: Dict[str, Any]) -> List[Dict[str, str]]:
    """Build an indexed evidence catalog [E1..En] from verified Profile 360 records."""
    ev: List[Dict[str, str]] = []
    idx = 1

    def add(source: str, dataset_id: str, fact: str, status: str = "CONFIRMED_OFFICIAL") -> None:
        nonlocal idx
        ev.append(
            {
                "id": f"E{idx}",
                "source": source,
                "dataset_id": dataset_id,
                "status": status,
                "fact": fact,
            }
        )
        idx += 1

    ident = profile["identification"]
    add(
        "NEXORA Profile 360 (Identificación)",
        "multi-source",
        f"Sujeto: {ident['primary_name']} | Documento normalizado: {ident['document_normalized']} | Tipo: {ident['person_type']}.",
    )

    rues = profile["business_info"].get("rues_registry")
    if rues:
        add(
            "Confecámaras RUES Abierto",
            "c82u-588k",
            f"Matrícula {rues.get('matricula')} en Cámara de {rues.get('camara_comercio')}, estado {rues.get('estado_matricula')}, último año renovado {rues.get('ultimo_ano_renovado')}, CIIU {rues.get('ciiu_principal')}, RUP: {rues.get('inscripcion_rup')}.",
        )

    fins = profile["business_info"].get("supersociedades_financials") or []
    if fins:
        f0 = fins[0]
        add(
            "Superintendencia de Sociedades (Top 10.000)",
            "6cat-2gcs",
            f"Año corte {f0.get('ano_corte')}: Macrosector {f0.get('macrosector')}, Ingresos {f0.get('ingresos_operacionales_raw')}, Ganancia/Pérdida {f0.get('ganancia_perdida_raw')}, Activos {f0.get('total_activos_raw')}, Patrimonio {f0.get('total_patrimonio_raw')}.",
        )

    cs = profile["contract_history"]["summary"]
    add(
        "Colombia Compra Eficiente (SECOP II + Integrado)",
        "jbjy-vk9h / rpmr-utcd",
        f"Total contratos: {cs['total_contracts']} (SECOP II: {cs['secop2_count']}, SECOP I: {cs['secop1_count']}); Valor acumulado: ${int(Decimal(str(cs['total_value_cop']))):,} COP; Contratos <= $200M COP: {cs['lte_200m_count']}; Entidades distintas: {cs['distinct_entities_count']}; Adiciones registradas: {cs['total_additions_count']}.",
    )

    top_ents = profile["contract_history"].get("by_entity") or []
    if top_ents:
        top_str = "; ".join(
            f"{e['label']} ({e['count']} ctr., ${int(Decimal(str(e['total_value_cop']))):,} COP)"
            for e in top_ents[:3]
        )
        add("Colombia Compra Eficiente (Principales Entidades)", "jbjy-vk9h / rpmr-utcd", f"Top entidades contratantes: {top_str}.")

    ver = profile["verifications"]
    add(
        "PGN Antecedentes SIRI (Datos Abiertos)",
        "iaeu-rcn6",
        f"Coincidencias informativas en SIRI abierto: {ver['pgn_siri_open']['count']} (NO sustituye certificado oficial WebCert).",
        status=ver["pgn_siri_open"]["status"],
    )
    add(
        "SECOP II Multas y Sanciones",
        "it5q-hg94",
        f"Registros en Multas y Sanciones SECOP II: {ver['secop2_fines']['count']}.",
        status=ver["secop2_fines"]["status"],
    )
    add(
        "Función Pública (DAFP PEP)",
        "3qxn-uc22",
        f"Registros en listado oficial PEP: {ver['dafp_pep']['count']}.",
        status=ver["dafp_pep"]["status"],
    )

    opps = profile["opportunities"].get("related_open_processes") or []
    add(
        "SECOP II Procesos Abiertos Relacionados",
        "p6dx-8zbt",
        f"Procesos abiertos detectados en entidades donde ya contrató: {len(opps)}.",
    )

    return ev


def validate_citations(text: str, evidence_catalog: List[Dict[str, str]]) -> Dict[str, List[str]]:
    """Verify every [E#] citation emitted by an LLM actually exists in the grounded bundle."""
    valid_ids = {item["id"] for item in evidence_catalog}
    cited = sorted({f"E{m}" for m in CITATION_PATTERN.findall(text)}, key=lambda x: int(x[1:]))
    verified = [c for c in cited if c in valid_ids]
    unverified = [c for c in cited if c not in valid_ids]
    return {"verified_citations": verified, "unverified_citations": unverified}


def _build_deterministic_report(
    task_type: str,
    question: Optional[str],
    evidence: List[Dict[str, str]],
    sectors: List[Dict[str, Any]],
) -> str:
    lines: List[str] = []
    if task_type == "executive_summary":
        lines.append("### Resumen Ejecutivo Verificado")
        for e in evidence:
            lines.append(f"- {e['fact']} [{e['id']}]")
    elif task_type == "object_classification":
        lines.append("### Clasificación Determinística de Objetos Contractuales")
        if sectors:
            for s in sectors:
                lines.append(
                    f"- **{s['sector']}**: {s['count']} contrato(s) por ${int(Decimal(s['total_value_cop'])):,} COP [E4]"
                )
        else:
            lines.append("- No se registran contratos para clasificar objetos contractuales [E4].")
    elif task_type == "trends_and_risks":
        lines.append("### Análisis de Tendencias, Concentración y Señales de Control")
        for e in evidence:
            if e["dataset_id"] in ("jbjy-vk9h / rpmr-utcd", "iaeu-rcn6", "it5q-hg94", "3qxn-uc22", "p6dx-8zbt"):
                lines.append(f"- {e['fact']} [{e['id']}]")
    else:
        lines.append(f"### Respuesta Trazable a Consulta: \"{question or 'Análisis general'}\"")
        for e in evidence:
            lines.append(f"- {e['fact']} [{e['id']}]")
        lines.append("\n*Nota: Generado por el Motor Determinístico Verificado (sin modelo LLM externo).*")
    return "\n".join(lines)


async def run_nexora_ai_analysis(
    document: str,
    task_type: str = "executive_summary",
    provider: str = "deterministic",
    model: Optional[str] = None,
    question: Optional[str] = None,
) -> Dict[str, Any]:
    generated_at = datetime.now(timezone.utc).isoformat()
    profile = await build_profile_360(document)
    evidence = build_evidence_catalog(profile)
    sectors = classify_contract_objects(profile["contract_history"].get("recent_contracts") or [])

    if provider == "deterministic":
        answer_md = _build_deterministic_report(task_type, question, evidence, sectors)
        used_model = "nexora-deterministic-v1"
    else:
        llm = get_llm_provider(provider)
        user_prompt = (
            f"TAREA: {task_type}\n"
            f"PREGUNTA DEL USUARIO: {question or 'Generar análisis ejecutivo estructurado.'}\n\n"
            f"CLASIFICACIÓN SECTORIAL DETERMINÍSTICA:\n{json.dumps(sectors, ensure_ascii=False)}\n\n"
            f"EVIDENCE_CATALOG:\n{json.dumps(evidence, ensure_ascii=False, indent=2)}"
        )
        answer_md = await llm.generate(STRICT_SYSTEM_PROMPT, user_prompt, model=model)
        used_model = model or "default"

    citation_check = validate_citations(answer_md, evidence)
    return {
        "generated_at_utc": generated_at,
        "document_normalized": profile["identification"]["document_normalized"],
        "subject_name": profile["identification"]["primary_name"],
        "provider_used": provider,
        "model_used": used_model,
        "task_type": task_type,
        "analysis_markdown": answer_md,
        "sector_classification": sectors,
        "citation_audit": citation_check,
        "evidence_catalog": evidence,
    }
