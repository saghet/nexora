import { FormEvent, useEffect, useState } from "react";
import { AlertTriangle, Compass, Database, Download, ExternalLink, FileSpreadsheet, RefreshCw, X } from "lucide-react";
import { CopCurrencyInput } from "../components/CopCurrencyInput";
import { EChartBox } from "../components/EChartBox";
import { DepartmentItem, MarketDiscoveryResponse, MarketNiche, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(num);
}

export function MarketDiscoveryPage() {
  const [year, setYear] = useState("2026");
  const [maxValue, setMaxValue] = useState("200000000");
  const [department, setDepartment] = useState("");
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);

  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<MarketDiscoveryResponse | null>(null);
  const [selectedNiche, setSelectedNiche] = useState<MarketNiche | null>(null);
  const [inspectModalOpen, setInspectModalOpen] = useState(false);

  const openNicheInspection = (niche: MarketNiche) => {
    setSelectedNiche(niche);
    setInspectModalOpen(true);
  };

  useEffect(() => {
    if (!inspectModalOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setInspectModalOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [inspectModalOpen]);

  const loadDiscovery = async (y = year, mv = maxValue, dept = department) => {
    setLoading(true);
    setError(null);
    try {
      const res = await nexoraApi.getMarketDiscovery({
        year: y,
        max_value_cop: mv,
        department: dept,
      });
      setData(res);
      setSelectedNiche(res.discovery.niches[0] ?? null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    nexoraApi.getDepartments().then((r) => setDepartments(r.departments)).catch(() => {});
    loadDiscovery();
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    loadDiscovery();
  };

  const handleSyncEtl = async () => {
    setSyncing(true);
    setSyncMsg(null);
    setError(null);
    try {
      const res = await nexoraApi.triggerMarketSync({
        year: Number(year) || 2026,
        max_value_cop: Number(maxValue) || 200000000,
        department: department || undefined,
        max_records: 500,
      });
      setSyncMsg(
        `ETL ${res.status}: ${res.records_fetched} consultados, ${res.records_inserted} nuevos, ${res.records_skipped_duplicates} duplicados omitidos.`
      );
      await loadDiscovery();
    } catch (err) {
      setError(`Sincronización ETL: ${(err as Error).message}`);
    } finally {
      setSyncing(false);
    }
  };

  const nicheRankChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 190, right: 24, top: 14, bottom: 24 },
    xAxis: {
      type: "value" as const,
      max: 100,
      axisLabel: { color: "#667085" },
      splitLine: { lineStyle: { color: "#E2E8F0" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (data?.discovery.niches ?? []).slice(0, 8).map((n) =>
        n.niche_name.length > 30 ? `${n.niche_name.slice(0, 30)}…` : n.niche_name
      ),
      axisLabel: { color: "#344054", fontSize: 11 },
    },
    series: [
      {
        name: "Índice de Oportunidad",
        type: "bar" as const,
        data: (data?.discovery.niches ?? []).slice(0, 8).map((n) => n.opportunity_index),
        itemStyle: { color: "#21966B", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const valueRangesChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 52, right: 20, top: 18, bottom: 44 },
    xAxis: {
      type: "category" as const,
      data: (data?.analytics.value_ranges ?? []).map((x) => x.label),
      axisLabel: { color: "#667085", fontSize: 10, rotate: 12 },
    },
    yAxis: {
      type: "value" as const,
      axisLabel: { color: "#667085" },
      splitLine: { lineStyle: { color: "#E2E8F0" } },
    },
    series: [
      {
        name: "Contratos",
        type: "bar" as const,
        data: (data?.analytics.value_ranges ?? []).map((x) => x.count),
        itemStyle: { color: "#245A9C", borderRadius: [4, 4, 0, 0] },
      },
    ],
  };

  const concentrationChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 170, right: 20, top: 14, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#667085" },
      splitLine: { lineStyle: { color: "#E2E8F0" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (data?.analytics.concentration_by_category ?? []).slice(0, 7).map((c) =>
        c.category.length > 26 ? `${c.category.slice(0, 26)}…` : c.category
      ),
      axisLabel: { color: "#344054", fontSize: 11 },
    },
    series: [
      {
        name: "Contratos / Proveedor",
        type: "bar" as const,
        data: (data?.analytics.concentration_by_category ?? []).slice(0, 7).map((c) => c.contracts_per_supplier),
        itemStyle: { color: "#20A6A6", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const exportParams = { year, max_value_cop: maxValue, department };

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <div className="header" style={{ marginBottom: 0 }}>
        <div>
          <h2>NEXORA MARKET DISCOVERY — Descubrimiento de Nichos (≤ $200M COP)</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Detecta necesidades recurrentes y oportunidades comerciales usando UNSPSC + clasificación semántica + Índice de Oportunidad de 7 dimensiones.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-secondary" onClick={handleSyncEtl} disabled={syncing}>
            <Database size={15} /> {syncing ? "Sincronizando ETL..." : "Sincronizar ETL SECOP II"}
          </button>
          <a className="btn" href={nexoraApi.getMarketExportUrl(exportParams, "xlsx")} target="_blank" rel="noreferrer">
            <FileSpreadsheet size={15} /> Excel Nichos
          </a>
          <a className="btn btn-secondary" href={nexoraApi.getMarketExportUrl(exportParams, "csv")} target="_blank" rel="noreferrer">
            <Download size={15} /> CSV
          </a>
        </div>
      </div>

      <form className="card" onSubmit={handleSubmit}>
        <div className="filters-grid">
          <select aria-label="Año" className="input" value={year} onChange={(e) => setYear(e.target.value)}>
            {[2026, 2025, 2024, 2023].map((y) => (
              <option key={y} value={String(y)}>Año {y}</option>
            ))}
          </select>
          <CopCurrencyInput
            ariaLabel="Límite en pesos COP"
            value={maxValue}
            onChange={setMaxValue}
            placeholder="Límite COP (ej. $ 200.000.000)"
          />
          <select aria-label="Departamento" className="input" value={department} onChange={(e) => setDepartment(e.target.value)}>
            <option value="">Todo Colombia (DIVIPOLA)</option>
            {departments.map((d) => (
              <option key={d.code} value={d.name}>{d.name}</option>
            ))}
          </select>
          <button type="submit" className="btn" disabled={loading}>
            <RefreshCw size={15} /> {loading ? "Analizando..." : "Analizar nichos"}
          </button>
        </div>
      </form>

      {syncMsg && <div className="card" style={{ borderColor: "var(--success)", color: "var(--success)", fontSize: "0.86rem" }}>{syncMsg}</div>}
      {error && <div className="error-box">{error}</div>}

      {data && (
        <>
          <div className="card" style={{ padding: "12px 16px", fontSize: "0.83rem", color: "var(--muted)" }}>
            <span className="badge badge-info" style={{ marginRight: 8 }}>{data.meta.data_origin}</span>
            {data.meta.note}
          </div>

          <div className="grid-cards" style={{ marginBottom: 0 }}>
            <div className="card">
              <h3>Contratos Analizados</h3>
              <div className="metric">{data.analytics.kpis.total_contracts_analyzed.toLocaleString("es-CO")}</div>
            </div>
            <div className="card">
              <h3>Valor Mercado Analizado</h3>
              <div className="metric" style={{ fontSize: "1.18rem", color: "var(--success)" }}>
                {formatCOP(data.analytics.kpis.total_value_cop)}
              </div>
            </div>
            <div className="card">
              <h3>Entidades Compradoras</h3>
              <div className="metric">{data.analytics.kpis.distinct_buyers}</div>
            </div>
            <div className="card">
              <h3>Proveedores Identificados</h3>
              <div className="metric">{data.analytics.kpis.distinct_suppliers}</div>
            </div>
            <div className="card">
              <h3>Nichos Detectados</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>{data.discovery.niches_count}</div>
            </div>
          </div>

          <div className="charts-grid">
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Ranking de Nichos (Índice de Oportunidad 0–100)</strong>
              <EChartBox option={nicheRankChart} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Distribución por Rangos de Valor (COP)</strong>
              <EChartBox option={valueRangesChart} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Razón Contratos / Proveedor por Categoría</strong>
              <EChartBox option={concentrationChart} />
            </div>
          </div>

          <div className="card">
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <Compass size={18} color="var(--accent)" />
              <strong>Ranking de Nichos y Necesidades Recurrentes ({data.discovery.niches_count})</strong>
            </div>
            <p style={{ color: "#B45309", fontSize: "0.8rem", marginBottom: 12 }}>
              <AlertTriangle size={13} style={{ verticalAlign: "middle", marginRight: 4 }} />
              {data.discovery.methodology.disclaimer}
            </p>
            {/* Mobile Cards View */}
            <div className="mobile-cards-only">
              {data.discovery.niches.map((n) => (
                <div className="mobile-record-card" key={`m-${n.niche_name}`}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                    <span className="badge badge-ok">Índice {n.opportunity_index}/100</span>
                    <span className="badge badge-info">{n.demand_trend}</span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "0.94rem" }}>{n.niche_name}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>{n.category}</div>
                  <div className="mobile-record-row">
                    <span>Contratos: <strong>{n.contracts_count}</strong></span>
                    <span>Valor: <strong>{formatCOP(n.total_value_cop)}</strong></span>
                  </div>
                  <div className="mobile-record-row">
                    <span>{n.buyers_count} entidades</span>
                    <span>{n.suppliers_count} prov. (Top3: {n.top3_supplier_share_pct}%)</span>
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary btn-compact"
                    onClick={() => openNicheInspection(n)}
                  >
                    Inspeccionar nicho
                  </button>
                </div>
              ))}
            </div>

            {/* Desktop/Tablet Table View */}
            <div className="table-wrap desktop-table-only">
              <table>
                <thead>
                  <tr>
                    <th>Nicho / Necesidad Recurrente</th>
                    <th>Índice</th>
                    <th>Tendencia</th>
                    <th>Contratos</th>
                    <th>Valor Total (Mediana)</th>
                    <th>Entidades / Proveedores</th>
                    <th>Detalle</th>
                  </tr>
                </thead>
                <tbody>
                  {data.discovery.niches.map((n) => (
                    <tr
                      key={n.niche_name}
                      className={selectedNiche?.niche_name === n.niche_name ? "row-selected" : undefined}
                    >
                      <td>
                        <div style={{ fontWeight: 600 }}>{n.niche_name}</div>
                        <div style={{ color: "var(--muted)", fontSize: "0.76rem" }}>{n.category}</div>
                      </td>
                      <td><span className="badge badge-ok">{n.opportunity_index} / 100</span></td>
                      <td><span className="badge badge-info">{n.demand_trend}</span></td>
                      <td>{n.contracts_count}</td>
                      <td style={{ whiteSpace: "nowrap" }}>
                        <div style={{ fontWeight: 600 }}>{formatCOP(n.total_value_cop)}</div>
                        <div style={{ color: "var(--muted)", fontSize: "0.76rem" }}>Med: {formatCOP(n.median_value_cop)}</div>
                      </td>
                      <td style={{ fontSize: "0.82rem" }}>
                        {n.buyers_count} ent. · {n.suppliers_count} prov. (Top3: {n.top3_supplier_share_pct}%)
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          style={{ padding: "4px 9px", fontSize: "0.78rem" }}
                          onClick={() => openNicheInspection(n)}
                        >
                          Inspeccionar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {inspectModalOpen && selectedNiche && (
            <div
              className="modal-backdrop"
              role="dialog"
              aria-modal="true"
              aria-labelledby="niche-modal-title"
              onClick={(e) => {
                if (e.target === e.currentTarget) setInspectModalOpen(false);
              }}
            >
              <div className="modal-dialog">
                <div className="modal-header">
                  <div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 6 }}>
                      <span className="badge badge-ok">ÍNDICE {selectedNiche.opportunity_index}/100</span>
                      <span className="badge badge-info">{selectedNiche.observable_competition_level}</span>
                      <span className="badge badge-muted">{selectedNiche.demand_trend}</span>
                    </div>
                    <h3 id="niche-modal-title" style={{ color: "var(--text)", fontSize: "1.12rem", margin: 0 }}>
                      {selectedNiche.niche_name}
                    </h3>
                    <p style={{ color: "var(--muted)", fontSize: "0.82rem", marginTop: 4 }}>
                      Categoría: {selectedNiche.category} · Cobertura: {selectedNiche.departments_count} depto(s),{" "}
                      {selectedNiche.municipalities_count} municipio(s) · {selectedNiche.contracts_count} contratos (
                      {formatCOP(selectedNiche.total_value_cop)})
                    </p>
                  </div>
                  <button
                    type="button"
                    className="modal-close-btn"
                    aria-label="Cerrar inspección de nicho"
                    onClick={() => setInspectModalOpen(false)}
                  >
                    <X size={18} />
                  </button>
                </div>

                <div className="modal-body">
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: 14 }}>
                    <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                      <strong style={{ fontSize: "0.84rem", color: "var(--success)" }}>Justificación del Puntaje</strong>
                      <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                        {(selectedNiche.justification_reasons ?? []).map((r, i) => <li key={i}>{r}</li>)}
                      </ul>
                    </div>
                    <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                      <strong style={{ fontSize: "0.84rem", color: "#B45309" }}>Riesgos y Limitaciones</strong>
                      <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                        {(selectedNiche.risks_and_limitations ?? []).map((r, i) => <li key={i}>{r}</li>)}
                      </ul>
                    </div>
                    <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                      <strong style={{ fontSize: "0.84rem", color: "var(--accent)" }}>Principales Entidades Compradoras</strong>
                      <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                        {(selectedNiche.top_buyers ?? []).map((b, i) => (
                          <li key={i}>{b.entity_name} ({b.count} ctr. · {formatCOP(b.total_value_cop)})</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <div>
                    <strong style={{ fontSize: "0.84rem" }}>Registros Originales SECOP II de Respaldo</strong>
                    <div style={{ display: "grid", gap: 6, marginTop: 6 }}>
                      {(selectedNiche.sample_official_links ?? []).map((l) => (
                        <div key={l.contract_id} style={{ fontSize: "0.8rem", background: "var(--bg)", padding: 10, borderRadius: 6, border: "1px solid var(--border)" }}>
                          <strong>{l.entity_name}</strong> ({formatCOP(l.value_cop)}) — {l.object_preview}…{" "}
                          {l.url && (
                            <a href={l.url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)", marginLeft: 6 }}>
                              SECOP <ExternalLink size={11} />
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {selectedNiche && (
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <span className="badge badge-ok">ÍNDICE {selectedNiche.opportunity_index}/100</span>{" "}
                  <span className="badge badge-info">{selectedNiche.observable_competition_level}</span>
                  <h3 style={{ color: "var(--text)", fontSize: "1.1rem", marginTop: 6 }}>{selectedNiche.niche_name}</h3>
                  <p style={{ color: "var(--muted)", fontSize: "0.82rem" }}>
                    Categoría: {selectedNiche.category} · Cobertura: {selectedNiche.departments_count} depto(s), {selectedNiche.municipalities_count} municipio(s)
                  </p>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 14, marginTop: 14 }}>
                <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                  <strong style={{ fontSize: "0.84rem", color: "var(--success)" }}>Justificación del Puntaje</strong>
                  <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                    {selectedNiche.justification_reasons.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
                <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                  <strong style={{ fontSize: "0.84rem", color: "#B45309" }}>Riesgos y Limitaciones</strong>
                  <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                    {selectedNiche.risks_and_limitations.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
                <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                  <strong style={{ fontSize: "0.84rem", color: "var(--accent)" }}>Principales Entidades Compradoras</strong>
                  <ul style={{ paddingLeft: 16, marginTop: 6, fontSize: "0.82rem", display: "grid", gap: 4 }}>
                    {selectedNiche.top_buyers.map((b, i) => (
                      <li key={i}>{b.entity_name} ({b.count} ctr. · {formatCOP(b.total_value_cop)})</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div style={{ marginTop: 14 }}>
                <strong style={{ fontSize: "0.84rem" }}>Registros Originales SECOP II de Respaldo</strong>
                <div style={{ display: "grid", gap: 6, marginTop: 6 }}>
                  {selectedNiche.sample_official_links.map((l) => (
                    <div key={l.contract_id} style={{ fontSize: "0.8rem", background: "var(--bg)", padding: 8, borderRadius: 6 }}>
                      <strong>{l.entity_name}</strong> ({formatCOP(l.value_cop)}) — {l.object_preview}…{" "}
                      {l.url && (
                        <a href={l.url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)", marginLeft: 6 }}>
                          SECOP <ExternalLink size={11} />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
