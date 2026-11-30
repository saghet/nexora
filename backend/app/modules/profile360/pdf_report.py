"""NEXORA PROFILE 360 — Executive PDF Report Generator (ReportLab)."""
from decimal import Decimal
import io
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _fmt_cop(val: Any) -> str:
    try:
        num = int(Decimal(str(val or "0")))
        return f"${num:,} COP".replace(",", ".")
    except Exception:
        return "$0 COP"


def generate_profile360_pdf(profile: Dict[str, Any]) -> bytes:
    """Render a clean executive PDF report from a verified Profile 360 payload."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"NEXORA Perfil 360 - {profile['identification']['document_normalized']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NexoraTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "NexoraSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "NexoraSection",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0284C7"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle("NexoraBody", parent=styles["Normal"], fontSize=8.5, leading=12)

    ident = profile["identification"]
    biz = profile["business_info"]
    cs = profile["contract_history"]["summary"]
    ver = profile["verifications"]

    story = [
        Paragraph("NEXORA — BUSINESS INTELLIGENCE PLATFORM", title_style),
        Paragraph(
            f"Informe Ejecutivo Perfil 360 · Inteligencia que conecta oportunidades · Generado UTC: {profile['generated_at_utc'][:19].replace('T', ' ')}",
            subtitle_style,
        ),
        Paragraph("1. IDENTIFICACIÓN (COINCIDENCIA EXACTA POR DOCUMENTO)", section_style),
        Paragraph(
            f"<b>Nombre / Razón Social:</b> {ident['primary_name']}<br/>"
            f"<b>Documento Normalizado:</b> {ident['document_normalized']}<br/>"
            f"<b>Tipo de Persona:</b> {ident['person_type']}<br/>"
            f"<b>Política de Coincidencia:</b> {profile['match_policy']}",
            body_style,
        ),
        Spacer(1, 6),
        Paragraph("2. RESUMEN CONTRACTUAL (SECOP II + SECOP I)", section_style),
    ]

    kpi_table = Table(
        [
            ["Indicador", "Valor Verificado"],
            ["Total Contratos", str(cs["total_contracts"])],
            ["Valor Acumulado", _fmt_cop(cs["total_value_cop"])],
            ["Contratos <= $200.000.000 COP", f"{cs['lte_200m_count']} ({_fmt_cop(cs['lte_200m_value_cop'])})"],
            ["Entidades Contratantes Distintas", str(cs["distinct_entities_count"])],
            ["Adiciones / Modificaciones Registradas", str(cs["total_additions_count"])],
        ],
        colWidths=[3.2 * inch, 3.8 * inch],
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(kpi_table)

    story.append(Paragraph("3. INFORMACIÓN EMPRESARIAL Y REGISTRAL", section_style))
    rues = biz.get("rues_registry")
    if rues:
        story.append(
            Paragraph(
                f"<b>RUES Abierto (c82u-588k):</b> Cámara de {rues.get('camara_comercio')} · Matrícula {rues.get('matricula')} "
                f"({rues.get('estado_matricula')}) · Último año renovado: {rues.get('ultimo_ano_renovado')} · "
                f"CIIU: {rues.get('ciiu_principal')} · RUP: {rues.get('inscripcion_rup')}",
                body_style,
            )
        )
    else:
        story.append(Paragraph("RUES Abierto: No disponible para esta identificación.", body_style))

    fins = biz.get("supersociedades_financials") or []
    if fins:
        f0 = fins[0]
        story.append(
            Paragraph(
                f"<b>Supersociedades (6cat-2gcs — Año {f0.get('ano_corte')}):</b> Macrosector {f0.get('macrosector')} · "
                f"Ingresos: {f0.get('ingresos_operacionales_raw')} · Activos: {f0.get('total_activos_raw')} · "
                f"Patrimonio: {f0.get('total_patrimonio_raw')}",
                body_style,
            )
        )

    story.append(Paragraph("4. VERIFICACIONES EN FUENTES OFICIALES (LEY 1581 DE 2012)", section_style))
    ver_table = Table(
        [
            ["Fuente Oficial", "Estado", "Registros"],
            ["PGN Antecedentes SIRI (Abierto iaeu-rcn6)", ver["pgn_siri_open"]["status"], str(ver["pgn_siri_open"]["count"])],
            ["SECOP II Multas y Sanciones (it5q-hg94)", ver["secop2_fines"]["status"], str(ver["secop2_fines"]["count"])],
            ["Función Pública — PEP (3qxn-uc22)", ver["dafp_pep"]["status"], str(ver["dafp_pep"]["count"])],
            ["WebCert PGN / SIBOR CGR / RUES / SIIS", "MANUAL_OFFICIAL_LINK", "Validar en sede oficial"],
        ],
        colWidths=[3.3 * inch, 2.2 * inch, 1.5 * inch],
    )
    ver_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ver_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<i>Aviso Legal (Ley 1581 de 2012): Las coincidencias en Datos Abiertos tienen carácter informativo y NO sustituyen "
            "los certificados oficiales con firma digital expedidos por la Procuraduría, la Contraloría o las Cámaras de Comercio.</i>",
            body_style,
        )
    )

    story.append(Paragraph("5. HALLAZGOS DETERMINÍSTICOS CON TRAZABILIDAD", section_style))
    for h in profile["analysis"]["highlights"]:
        story.append(Paragraph(f"• {h['finding']} <i>[{h['source_ref']}]</i>", body_style))

    doc.build(story)
    return buf.getvalue()
