"""UNSPSC + Semantic Market Segmentation & Recurrent Need Clustering.

Rules:
- Official UNSPSC code takes precedence when available.
- Semantic classification complements official metadata and NEVER overwrites original descriptions.
- Every classification exposes its method (`UNSPSC_OFFICIAL` vs `SEMANTIC_RULES`) and allows user override.
"""
import re
from typing import Dict, Optional, Tuple

# Official UNSPSC 2-digit segment mapping (Colombia Compra Eficiente standard V1.XX...)
UNSPSC_SEGMENT_CATEGORIES: Dict[str, str] = {
    "43": "Tecnología, Software y Equipos TIC",
    "81": "Tecnología, Ingeniería y Consultoría Técnica",
    "72": "Obra Civil, Mantenimiento e Infraestructura",
    "42": "Salud, Equipos y Dotación Médica",
    "51": "Salud, Medicamentos e Insumos Clínicos",
    "85": "Servicios de Salud y Atención Médica",
    "44": "Papelería, Equipos y Suministros de Oficina",
    "56": "Mobiliario y Dotación de Oficinas",
    "76": "Aseo, Limpieza y Desinfección",
    "92": "Seguridad, Vigilancia y Defensa",
    "78": "Transporte, Logística y Almacenamiento",
    "25": "Vehículos, Repuestos y Mantenimiento Automotor",
    "50": "Alimentos, Bebidas y Suministros Alimentarios",
    "80": "Servicios Profesionales, Gestión y Asesoría",
    "86": "Educación, Formación y Capacitación",
    "40": "Climatización, Aires Acondicionados y Sistemas HVAC",
    "39": "Iluminación, Equipos Eléctricos y Energía",
    "53": "Dotación, Vestuario y Calzado",
    "82": "Comunicaciones, Publicidad y Eventos",
    "84": "Servicios Financieros y Seguros",
}

# Validated multi-term recurrent need clusters (UNSPSC + semantic consistency)
RECURRENT_NEED_RULES: Tuple[Tuple[str, str, Tuple[str, ...]], ...] = (
    (
        "Mantenimiento de Aires Acondicionados y Climatización",
        "Climatización, Aires Acondicionados y Sistemas HVAC",
        ("aire acondicionado", "aires acondicionados", "climatizaci", "hvac", "refrigeraci"),
    ),
    (
        "Mantenimiento de Computadores y Equipos TIC",
        "Tecnología, Software y Equipos TIC",
        ("mantenimiento de computador", "mantenimiento preventivo y correctivo de equipos de c", "equipos de cómputo", "equipos de computo", "soporte técnico", "soporte tecnico", "impresoras"),
    ),
    (
        "Licencias de Software, Nube y Plataformas Digitales",
        "Tecnología, Software y Equipos TIC",
        ("licencia", "licenciamiento", "software", "plataforma tecnol", "nube", "hosting", "ciberseguridad", "antivirus", "erp"),
    ),
    (
        "Adquisición de Equipos Tecnológicos y Redes",
        "Tecnología, Software y Equipos TIC",
        ("computador", "portátil", "portatil", "servidor", "cableado estructurado", "red de datos", "redes", "hardware", "tecnológic"),
    ),
    (
        "Suministro de Papelería y Útiles de Oficina",
        "Papelería, Equipos y Suministros de Oficina",
        ("papelería", "papeleria", "útiles de oficina", "utiles de oficina", "toner", "tóner", "insumos de oficina"),
    ),
    (
        "Dotación de Oficinas y Mobiliario",
        "Mobiliario y Dotación de Oficinas",
        ("mobiliario", "dotación de oficina", "dotacion de oficina", "sillas", "escritorios", "archivadores", "enseres"),
    ),
    (
        "Servicios de Vigilancia y Seguridad Privada",
        "Seguridad, Vigilancia y Defensa",
        ("vigilancia", "seguridad privada", "celadur", "monitoreo de alarmas", "circuito cerrado"),
    ),
    (
        "Servicios de Aseo, Cafetería y Desinfección",
        "Aseo, Limpieza y Desinfección",
        ("servicio de aseo", "servicios de aseo", "aseo y cafeter", "limpieza y desinfecci", "insumos de aseo", "fumigaci"),
    ),
    (
        "Mantenimiento Locativo y Obra Civil Menor",
        "Obra Civil, Mantenimiento e Infraestructura",
        ("mantenimiento locativo", "adecuación locativa", "adecuacion locativa", "obra civil", "infraestructura", "mantenimiento vial", "reparación locativa", "pintura"),
    ),
    (
        "Insumos Médicos, Medicamentos y Equipos Biomédicos",
        "Salud, Equipos y Dotación Médica",
        ("medicament", "insumos médicos", "insumos medicos", "biomédic", "biomedic", "hospitalari", "dispositivos médicos", "reactivos de laboratorio"),
    ),
    (
        "Mantenimiento de Vehículos y Suministro de Combustible",
        "Vehículos, Repuestos y Mantenimiento Automotor",
        ("combustible", "parque automotor", "mantenimiento de vehícul", "mantenimiento de vehicul", "llantas", "repuestos automotor"),
    ),
    (
        "Alimentación, Refrigerios y Logística de Eventos",
        "Alimentos, Bebidas y Suministros Alimentarios",
        ("refrigerios", "alimentación", "alimentacion", "catering", "logística de eventos", "logistica de eventos", "pae"),
    ),
    (
        "Dotación y Vestuario Laboral",
        "Dotación, Vestuario y Calzado",
        ("dotación de vestuario", "dotacion de vestuario", "calzado y vestido", "uniformes", "elementos de protección personal", "epp"),
    ),
    (
        "Consultoría, Auditoría e Interventoría",
        "Servicios Profesionales, Gestión y Asesoría",
        ("interventor", "consultor", "auditor", "estudios y diseños", "asesoría jurídica", "asesoria juridica", "asesoría financiera"),
    ),
    (
        "Servicios Profesionales y Apoyo a la Gestión",
        "Servicios Profesionales, Gestión y Asesoría",
        ("apoyo a la gestión", "apoyo a la gestion", "prestación de servicios profesionales", "prestacion de servicios profesionales", "servicios técnicos", "servicios tecnicos"),
    ),
)

_UNSPSC_DIGITS_RE = re.compile(r"(\d{2})\d{4,6}")


def extract_unspsc_segment(unspsc_code: Optional[str]) -> Optional[str]:
    if not unspsc_code:
        return None
    m = _UNSPSC_DIGITS_RE.search(str(unspsc_code))
    return m.group(1) if m else None


def classify_contract_market(
    unspsc_code: Optional[str],
    object_description: Optional[str],
    contract_type: Optional[str] = None,
) -> Dict[str, Optional[str]]:
    """Classify a contract into (unspsc_segment, market_category, recurrent_need_cluster, method)."""
    segment = extract_unspsc_segment(unspsc_code)
    text = f"{object_description or ''} {contract_type or ''}".lower()

    # 1. Detect specific recurrent need cluster via validated domain rules
    matched_cluster: Optional[str] = None
    semantic_category: Optional[str] = None
    for cluster_name, cat_name, keywords in RECURRENT_NEED_RULES:
        if any(kw in text for kw in keywords):
            matched_cluster = cluster_name
            semantic_category = cat_name
            break

    # 2. Official UNSPSC segment takes precedence for macro market category when available
    if segment and segment in UNSPSC_SEGMENT_CATEGORIES:
        official_cat = UNSPSC_SEGMENT_CATEGORIES[segment]
        return {
            "unspsc_segment": segment,
            "market_category": official_cat,
            "recurrent_need_cluster": matched_cluster or f"Demanda {official_cat}",
            "classification_method": "UNSPSC_OFFICIAL",
        }

    # 3. Fallback to validated semantic rules
    if semantic_category:
        return {
            "unspsc_segment": segment,
            "market_category": semantic_category,
            "recurrent_need_cluster": matched_cluster,
            "classification_method": "SEMANTIC_RULES",
        }

    return {
        "unspsc_segment": segment,
        "market_category": "Otros Bienes y Servicios",
        "recurrent_need_cluster": "Otros / Por Clasificar",
        "classification_method": "SEMANTIC_RULES",
    }
