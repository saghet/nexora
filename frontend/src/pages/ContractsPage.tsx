import { FormEvent, useState } from "react";
import { Download, ExternalLink, FileSpreadsheet, Filter, Search, ChevronDown, ChevronUp } from "lucide-react";
import { CopCurrencyInput } from "../components/CopCurrencyInput";
import { EChartBox } from "../components/EChartBox";
import { ContractSearchParams, ContractSearchResponse, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(num);
}

export function ContractsPage() {
  const [documentInput, setDocumentInput] = useState("");
  const [lte200mOnly, setLte200mOnly] = useState(false);
  const [maxValueCop, setMaxValueCop] = useState("");
  const [sourceSystem, setSourceSystem] = useState<"ALL" | "SECOP_II" | "SECOP_I">("ALL");
  const [year, setYear] = useState("");
  const [modality, setModality] = useState("");
  const [department, setDepartment] = useState("");
  const [status, setStatus] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ContractSearchResponse | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const currentParams = (): ContractSearchParams => ({
    document: documentInput.trim(),
    lte_200m_only: lte200mOnly,
    max_value_cop: maxValueCop.trim() || undefined,
    source_system: sourceSystem,
    year: year || undefined,
    modality: modality || undefined,
    department: department || undefined,
    status: status || undefined,
  });

  const runSearch = async (overrideParams?: Partial<ContractSearchParams>) => {
    const params = { ...currentParams(), ...overrideParams };
    if (!params.document || params.document.replace(/\D/g, "").length < 4) {
      setError("Ingresa un número de cédula o NIT válido (mínimo 4 dígitos).");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await nexoraApi.searchContracts(params);
      setResult(data);
      setExpandedId(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    runSearch();
  };

  const handleToggle200m = () => {
    const next = !lte200mOnly;
    setLte200mOnly(next);
    if (result) {
      runSearch({ lte_200m_only: next });
    }
  };

  const yearChartOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 56, right: 20, top: 24, bottom: 32 },
    xAxis: {
      type: "category" as const,
      data: (result?.by_year ?? []).map((x) => x.label),
      axisLabel: { color: "#94a3b8" },
    },
    yAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8" },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    series: [
      {
        name: "Contratos",
        type: "bar" as const,
        data: (result?.by_year ?? []).map((x) => x.count),
        itemStyle: { color: "#38bdf8", borderRadius: [4, 4, 0, 0] },
      },
    ],
  };

  const entityChartOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 150, right: 24, top: 16, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8", formatter: (v: number) => `$${Math.round(v / 1_000_000)}M` },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (result?.by_entity ?? []).slice(0, 6).map((x) =>
        x.label.length > 26 ? `${x.label.slice(0, 26)}…` : x.label
      ),
      axisLabel: { color: "#e2e8f0", fontSize: 11 },
    },
    series: [
      {
        name: "Valor (COP)",
        type: "bar" as const,
        data: (result?.by_entity ?? []).slice(0, 6).map((x) => Number(x.total_value_cop)),
        itemStyle: { color: "#10b981", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const modalityChartOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" as const },
    series: [
      {
        name: "Modalidad",
        type: "pie" as const,
        radius: ["42%", "72%"],
        label: { color: "#cbd5e1", fontSize: 11 },
        data: (result?.by_modality ?? []).slice(0, 6).map((x) => ({
          name: x.label,
          value: x.count,
        })),
      },
    ],
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>NEXORA CONTRACTS — Investigación Contractual Oficial</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Consulta determinística por Cédula o NIT en SECOP II (`jbjy-vk9h`), SECOP Integrado (`rpmr-utcd`) y Adiciones (`cb9c-h8sn`). Sin asociación por similitud de nombres.
          </p>
        </div>
        {result && (
          <div style={{ display: "flex", gap: 8 }}>
            <a
              className="btn"
              href={nexoraApi.getContractExportUrl(currentParams(), "xlsx")}
              target="_blank"
              rel="noreferrer"
            >
              <FileSpreadsheet size={16} /> Exportar Excel (.xlsx)
            </a>
            <a
              className="btn btn-secondary"
              href={nexoraApi.getContractExportUrl(currentParams(), "csv")}
              target="_blank"
              rel="noreferrer"
            >
              <Download size={16} /> Exportar CSV
            </a>
          </div>
        )}
      </div>

      <form className="card" onSubmit={handleSubmit} style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <input
            className="input"
            style={{ flex: "1 1 260px" }}
            placeholder="Ingresa Cédula o NIT (ej. 899999068 o 900.123.456-7)"
            value={documentInput}
            onChange={(e) => setDocumentInput(e.target.value)}
            required
          />
          <button type="submit" className="btn" disabled={loading}>
            <Search size={16} /> {loading ? "Consultando SECOP..." : "Investigar contratos"}
          </button>
          <button
            type="button"
            className={`btn ${lte200mOnly ? "" : "btn-secondary"}`}
            onClick={handleToggle200m}
          >
            <Filter size={15} /> {lte200mOnly ? "Activo: ≤ $200M COP" : "Filtrar ≤ $200M COP"}
          </button>
        </div>

        <div className="filters-grid" style={{ marginTop: 12 }}>
          <select
            className="input"
            value={sourceSystem}
            onChange={(e) => setSourceSystem(e.target.value as "ALL" | "SECOP_II" | "SECOP_I")}
          >
            <option value="ALL">Sistema: SECOP II + I</option>
            <option value="SECOP_II">Solo SECOP II</option>
            <option value="SECOP_I">Solo SECOP I</option>
          </select>

          <CopCurrencyInput
            ariaLabel="Valor máximo COP"
            value={maxValueCop}
            onChange={setMaxValueCop}
            placeholder="Valor máx. (ej. $ 200.000.000)"
          />

          <select className="input" value={year} onChange={(e) => setYear(e.target.value)}>
            <option value="">Año: Todos</option>
            {(result?.available_filters.years ?? []).map((y) => (
              <option key={y} value={String(y)}>{y}</option>
            ))}
          </select>

          <select className="input" value={modality} onChange={(e) => setModality(e.target.value)}>
            <option value="">Modalidad: Todas</option>
            {(result?.available_filters.modalities ?? []).map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>

          <select className="input" value={department} onChange={(e) => setDepartment(e.target.value)}>
            <option value="">Departamento: Todos</option>
            {(result?.available_filters.departments ?? []).map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>

          <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">Estado: Todos</option>
            {(result?.available_filters.statuses ?? []).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <>
          <div className="card" style={{ marginBottom: 18 }}>
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
              <div>
                <span className="badge badge-ok">COINCIDENCIA EXACTA POR DOCUMENTO</span>
                <h3 style={{ color: "var(--text)", fontSize: "1.05rem", marginTop: 6 }}>
                  Documento normalizado: <code>{result.query_document_normalized}</code>
                </h3>
                {result.contractor_names_observed.length > 0 && (
                  <p style={{ color: "var(--muted)", fontSize: "0.84rem", marginTop: 2 }}>
                    Razón social / nombre reportado en SECOP: {result.contractor_names_observed.slice(0, 3).join(" · ")}
                  </p>
                )}
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                {result.sources.map((src) => (
                  <span key={src.dataset_id} className={`badge ${src.status === "OK" ? "badge-info" : "badge-muted"}`}>
                    {src.dataset_id}: {src.records_fetched} reg.
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="grid-cards">
            <div className="card">
              <h3>Total Contratos</h3>
              <div className="metric">{result.summary.total_contracts}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                SECOP II: {result.summary.secop2_count} · SECOP I: {result.summary.secop1_count}
              </p>
            </div>
            <div className="card">
              <h3>Valor Acumulado</h3>
              <div className="metric" style={{ fontSize: "1.25rem", color: "var(--success)" }}>
                {formatCOP(result.summary.total_value_cop)}
              </div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                Promedio: {formatCOP(result.summary.average_value_cop)}
              </p>
            </div>
            <div className="card">
              <h3>Contratos ≤ $200M COP</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>
                {result.summary.lte_200m_count}
              </div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                {formatCOP(result.summary.lte_200m_value_cop)}
              </p>
            </div>
            <div className="card">
              <h3>Entidades Contratantes</h3>
              <div className="metric">{result.summary.distinct_entities_count}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>Entidades estatales distintas</p>
            </div>
            <div className="card">
              <h3>Adiciones / Modificaciones</h3>
              <div className="metric">{result.summary.total_additions_count}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                En {result.summary.contracts_with_additions_count} contratos
              </p>
            </div>
          </div>

          {result.contracts.length > 0 && (
            <div className="charts-grid" style={{ marginBottom: 20 }}>
              <div className="card">
                <strong style={{ fontSize: "0.9rem" }}>Contratos por Año</strong>
                <EChartBox option={yearChartOption} />
              </div>
              <div className="card">
                <strong style={{ fontSize: "0.9rem" }}>Top Entidades por Valor (COP)</strong>
                <EChartBox option={entityChartOption} />
              </div>
              <div className="card">
                <strong style={{ fontSize: "0.9rem" }}>Distribución por Modalidad</strong>
                <EChartBox option={modalityChartOption} />
              </div>
            </div>
          )}

          <div className="card">
            <strong>Historial Contractual ({result.contracts.length} registros)</strong>

            {/* Mobile Cards View */}
            <div className="mobile-cards-only">
              {result.contracts.length === 0 ? (
                <p style={{ color: "var(--muted)", textAlign: "center", padding: 16 }}>
                  No se encontraron contratos para este documento con los filtros aplicados.
                </p>
              ) : (
                result.contracts.map((c) => {
                  const isExpanded = expandedId === c.contract_id;
                  return (
                    <div className="mobile-record-card" key={`m-${c.source_dataset}-${c.contract_id}`}>
                      <div className="mobile-record-row">
                        <span className="badge badge-info">{c.source_system}</span>
                        <span className="badge badge-muted">{c.signed_at || "N/D"}</span>
                        {c.is_lte_200m_cop && <span className="badge badge-ok">≤ $200M</span>}
                      </div>
                      <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>{c.entity_name}</div>
                      <div style={{ fontSize: "0.82rem", color: "var(--muted)" }}>
                        <strong>Proveedor:</strong> {c.contractor_name}
                      </div>
                      <div style={{ fontSize: "0.84rem" }}>
                        {(c.object_description || "Sin descripción").slice(0, isExpanded ? 400 : 110)}
                        {!isExpanded && (c.object_description || "").length > 110 ? "…" : ""}
                      </div>
                      <div className="mobile-record-row">
                        <strong style={{ color: "var(--success)" }}>{formatCOP(c.contract_value_cop)}</strong>
                        <button
                          type="button"
                          className="btn btn-secondary btn-compact"
                          onClick={() => setExpandedId(isExpanded ? null : c.contract_id)}
                        >
                          {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                          {isExpanded ? "Menos" : `Detalles (${c.additions_count} adic.)`}
                        </button>
                      </div>
                      {isExpanded && (
                        <div style={{ borderTop: "1px solid var(--border)", paddingTop: 8, fontSize: "0.78rem", color: "var(--muted)", display: "grid", gap: 4 }}>
                          <div><strong>Modalidad:</strong> {c.modality || "N/D"}</div>
                          <div><strong>Estado:</strong> {c.status || "N/D"}</div>
                          <div><strong>Ubicación:</strong> {[c.department, c.municipality].filter(Boolean).join(" · ") || "N/D"}</div>
                          {c.source_url && (
                            <a href={c.source_url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)" }}>
                              Ver en SECOP <ExternalLink size={12} />
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>

            <div className="table-wrap desktop-table-only">
              <table>
                <thead>
                  <tr>
                    <th>Sistema</th>
                    <th>Fecha Firma</th>
                    <th>Entidad Contratante</th>
                    <th>Modalidad / Estado</th>
                    <th>Valor (COP)</th>
                    <th>Adiciones</th>
                    <th>Objeto y Enlace</th>
                  </tr>
                </thead>
                <tbody>
                  {result.contracts.length === 0 ? (
                    <tr>
                      <td colSpan={7} style={{ color: "var(--muted)", textAlign: "center", padding: 24 }}>
                        No se encontraron contratos para este documento con los filtros aplicados.
                      </td>
                    </tr>
                  ) : (
                    result.contracts.map((c) => {
                      const isExpanded = expandedId === c.contract_id;
                      return (
                        <tr key={`${c.source_dataset}-${c.contract_id}`}>
                          <td>
                            <span className="badge badge-info">{c.source_system}</span>
                            {c.is_lte_200m_cop && (
                              <div style={{ marginTop: 4 }}>
                                <span className="badge badge-ok">≤ $200M</span>
                              </div>
                            )}
                          </td>
                          <td style={{ whiteSpace: "nowrap" }}>{c.signed_at || "N/D"}</td>
                          <td>
                            <div style={{ fontWeight: 600 }}>{c.entity_name}</div>
                            <div style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                              {[c.department, c.municipality].filter(Boolean).join(" · ")}
                            </div>
                          </td>
                          <td>
                            <div>{c.modality || "N/D"}</div>
                            <div style={{ color: "var(--muted)", fontSize: "0.78rem" }}>{c.status || "N/D"}</div>
                          </td>
                          <td style={{ whiteSpace: "nowrap", fontWeight: 600 }}>
                            {formatCOP(c.contract_value_cop)}
                          </td>
                          <td>
                            {c.additions_count > 0 ? (
                              <button
                                type="button"
                                className="btn btn-secondary"
                                style={{ padding: "4px 8px", fontSize: "0.78rem" }}
                                onClick={() => setExpandedId(isExpanded ? null : c.contract_id)}
                              >
                                {c.additions_count} {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                              </button>
                            ) : (
                              <span style={{ color: "var(--muted)" }}>0</span>
                            )}
                          </td>
                          <td style={{ maxWidth: 340 }}>
                            <div style={{ fontSize: "0.82rem" }}>
                              {(c.object_description || "Sin descripción").slice(0, 140)}
                              {(c.object_description || "").length > 140 ? "…" : ""}
                            </div>
                            {c.source_url && (
                              <a
                                href={c.source_url}
                                target="_blank"
                                rel="noreferrer"
                                style={{ color: "var(--accent)", fontSize: "0.78rem", display: "inline-flex", alignItems: "center", gap: 4, marginTop: 4 }}
                              >
                                Ver en SECOP <ExternalLink size={12} />
                              </a>
                            )}
                            {isExpanded && c.additions.length > 0 && (
                              <div style={{ marginTop: 8, padding: 8, borderRadius: 6, background: "var(--bg)", fontSize: "0.78rem" }}>
                                <strong>Adiciones / Modificaciones (`cb9c-h8sn`):</strong>
                                {c.additions.map((a) => (
                                  <div key={a.addition_id} style={{ marginTop: 4, borderTop: "1px solid var(--border)", paddingTop: 4 }}>
                                    <span className="badge badge-info">{a.addition_type}</span>{" "}
                                    <span>{a.registered_at || ""}</span> — {a.description}
                                  </div>
                                ))}
                              </div>
                            )}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
