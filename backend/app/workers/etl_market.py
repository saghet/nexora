"""NEXORA Market ETL Worker — Real incremental/historical ingestion of SECOP II contracts <= threshold."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.base import sanitize_soql_literal
from app.connectors.colombia.secop_contracts import (
    SECOP2_CONTRACTS_SELECT,
    THRESHOLD_200M_COP,
    normalize_secop2_row,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.models.procurement import Contract, EtlSyncRun
from app.modules.market.classifier import classify_contract_market


def _to_date(iso: Optional[str]) -> Optional[date]:
    if not iso:
        return None
    try:
        return date.fromisoformat(iso[:10])
    except ValueError:
        return None


async def sync_secop2_market_contracts(
    db: AsyncSession,
    year: int = 2026,
    max_value_cop: Decimal = THRESHOLD_200M_COP,
    department: Optional[str] = None,
    max_records: int = 1000,
    batch_size: int = 500,
    sync_mode: str = "INCREMENTAL",
    socrata: Optional[SocrataClient] = None,
) -> Dict[str, Any]:
    """Ingest real SECOP II contracts <= max_value_cop with deduplication, UNSPSC/semantic classification & ETL log."""
    client = socrata or SocrataClient()
    ds_id = COLOMBIA_DATASETS["secop2_contracts"].dataset_id
    started_at = datetime.now(timezone.utc)

    run = EtlSyncRun(
        country_code="CO",
        source_dataset=ds_id,
        sync_mode=sync_mode,
        max_value_cop=max_value_cop,
        status="RUNNING",
        started_at=started_at,
        filters_json={
            "year": year,
            "max_value_cop": str(max_value_cop),
            "department": department,
            "max_records": max_records,
        },
    )
    db.add(run)
    await db.flush()

    clauses = [
        f"fecha_de_firma >= '{int(year)}-01-01T00:00:00'",
        f"fecha_de_firma <= '{int(year)}-12-31T23:59:59'",
        f"valor_del_contrato <= {max_value_cop}",
        "valor_del_contrato > 0",
    ]
    if department:
        safe_d = sanitize_soql_literal(department)
        clauses.append(f"upper(departamento) like '%{safe_d.upper()}%'")
    where = " AND ".join(clauses)

    fetched_total = 0
    inserted_total = 0
    skipped_total = 0

    try:
        offset = 0
        while fetched_total < max_records:
            page_limit = min(batch_size, max_records - fetched_total)
            rows = await client.query(
                dataset_id=ds_id,
                select=SECOP2_CONTRACTS_SELECT,
                where=where,
                order="fecha_de_firma DESC",
                limit=page_limit,
                offset=offset,
            )
            if not rows:
                break

            fetched_at_iso = datetime.now(timezone.utc).isoformat()
            fetched_at_dt = datetime.now(timezone.utc)
            normalized_batch = [normalize_secop2_row(r, fetched_at_iso) for r in rows]
            record_ids = [c["contract_id"] for c in normalized_batch if c.get("contract_id")]

            # Deduplicate against existing records in DB
            existing_stmt = select(Contract.source_record_id).where(
                Contract.country_code == "CO",
                Contract.source_dataset == ds_id,
                Contract.source_record_id.in_(record_ids),
            )
            existing_ids = set((await db.execute(existing_stmt)).scalars().all())
            seen_in_batch = set()

            for c in normalized_batch:
                rid = c.get("contract_id") or ""
                if not rid or rid in existing_ids or rid in seen_in_batch:
                    skipped_total += 1
                    continue
                seen_in_batch.add(rid)

                cls = classify_contract_market(
                    unspsc_code=c.get("unspsc_code"),
                    object_description=c.get("object_description"),
                    contract_type=c.get("contract_type"),
                )
                signed_d = _to_date(c.get("signed_at"))

                db.add(
                    Contract(
                        country_code="CO",
                        source_system="SECOP_II",
                        source_dataset=ds_id,
                        source_record_id=rid,
                        contract_reference=c.get("reference"),
                        process_id=c.get("process_id"),
                        entity_nit_normalized=c.get("entity_nit"),
                        entity_name=c["entity_name"],
                        department=c.get("department"),
                        municipality=c.get("municipality"),
                        entity_order=c.get("entity_order"),
                        sector=c.get("sector"),
                        contractor_doc_type=c.get("contractor_doc_type"),
                        contractor_doc_normalized=c.get("contractor_doc") or "NO_DEFINIDO",
                        contractor_name=c["contractor_name"],
                        is_pyme=c.get("is_pyme"),
                        status=c.get("status"),
                        modality=c.get("modality"),
                        contract_type=c.get("contract_type"),
                        unspsc_code=c.get("unspsc_code"),
                        object_description=c.get("object_description"),
                        contract_value_cop=c["contract_value_cop"],
                        paid_value_cop=c.get("paid_value_cop"),
                        is_lte_200m_cop=c["contract_value_cop"] <= THRESHOLD_200M_COP,
                        signed_at=signed_d,
                        signed_year=signed_d.year if signed_d else None,
                        signed_month=signed_d.month if signed_d else None,
                        start_date=_to_date(c.get("start_date")),
                        end_date=_to_date(c.get("end_date")),
                        days_added=c.get("days_added"),
                        unspsc_segment=cls["unspsc_segment"],
                        market_category=cls["market_category"],
                        recurrent_need_cluster=cls["recurrent_need_cluster"],
                        classification_method=cls["classification_method"],
                        source_url=c.get("source_url"),
                        fetched_at=fetched_at_dt,
                    )
                )
                inserted_total += 1

            fetched_total += len(rows)
            offset += len(rows)
            await db.flush()
            if len(rows) < page_limit:
                break

        run.status = "COMPLETED"
        run.finished_at = datetime.now(timezone.utc)
        run.records_fetched = fetched_total
        run.records_inserted = inserted_total
        run.records_skipped_duplicates = skipped_total
        await db.commit()
    except Exception as exc:
        run.status = "FAILED"
        run.finished_at = datetime.now(timezone.utc)
        run.records_fetched = fetched_total
        run.records_inserted = inserted_total
        run.records_skipped_duplicates = skipped_total
        run.error_message = str(exc)[:2000]
        await db.commit()
        raise

    return {
        "sync_run_id": str(run.id),
        "status": run.status,
        "source_dataset": ds_id,
        "sync_mode": sync_mode,
        "records_fetched": fetched_total,
        "records_inserted": inserted_total,
        "records_skipped_duplicates": skipped_total,
        "started_at": run.started_at.isoformat(),
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }
