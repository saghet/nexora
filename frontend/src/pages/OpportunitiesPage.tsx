import { FormEvent, useEffect, useState } from "react";
import { CalendarClock, ExternalLink, Filter, Radar, Search } from "lucide-react";
import { CopCurrencyInput } from "../components/CopCurrencyInput";
import { EChartBox } from "../components/EChartBox";
import {
  DepartmentItem,
  PaaOpportunitiesResponse,
  ProcessOpportunitiesResponse,
  nexoraApi,
} from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(num);
}

export function OpportunitiesPage() {
  const [mode, setMode] = useState<"processes" | "paa">("processes");
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);

  const [keyword, setKeyword] = useState("");
  const [department, setDepartment] = useState("");
  const [municipality, setMunicipality] = useState("");
  const [unspscPrefix, setUnspscPrefix] = useState("");
  const [year, setYear] = useState("2026");
  const [entityNit, setEntityNit] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [lte200mOnly, setLte200mOnly] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [procRes, setProcRes] = useState<ProcessOpportunitiesResponse | null>(null);
  const [paaRes, setPaaRes] = useState<PaaOpportunitiesResponse | null>(null);

  useEffect(() => {
    nexoraApi
      .getDepartments()
      .then((d) => setDepartments(d.departments))
      .catch(() => {
        // non-blocking
      });
  }, []);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (mode === "processes") {
        const res = await nexoraApi.searchOpportunitiesProcesses({
          keyword: keyword.trim(),
          department,
          municipality: municipality.trim(),
          unspsc_prefix: unspscPrefix.trim(),
          max_price_cop: maxPrice.trim(),
          lte_200m_only: lte200mOnly ? "true" : "",
          open_only: "true",
        });
        setProcRes(res);
      } else {
        const res = await nexoraApi.searchOpportunitiesPaa({
          keyword: keyword.trim(),
          year: year.trim(),
          entity_nit: entityNit.trim(),
          max_value_cop: maxPrice.trim(),
          lte_200m_only: lte200mOnly ? "true" : "",
        });
        setPaaRes(res);
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const activeByEntity = mode === "processes" ? procRes?.by_entity ?? [] : paaRes?.by_entity ?? [];
  const activeByModality = mode === "processes" ? procRes?.by_modality ?? [] : paaRes?.by_modality ?? [];

  const buyersChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 155, right: 20, top: 16, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8", formatter: (v: number) => `$${Math.round(v / 1_000_000)}M` },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: activeByEntity.slice(0, 6).map((x) => (x.label.length > 25 ? `${x.label.slice(0, 25)}…` : x.label)),
      axisLabel: { color: "#e2e8f0", fontSize: 11 },
    },
    series: [
      {
        name: "Presupuesto (COP)",
        type: "bar" as const,
        data: activeByEntity.slice(0, 6).map((x) => Number(x.total_value_cop)),
        itemStyle: { color: "#38bdf8", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const modalityChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" as const },
    series: [
      {
        name: "Modalidad",
        type: "pie" as const,
        radius: ["42%", "72%"],
        label: { color: "#cbd5e1", fontSize: 11 },
        data: activeByModality.slice(0, 6).map((x) => ({ name: x.label, value: x.count })),
      },
    ],
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>NEXORA OPPORTUNITIES — Motor de Oportunidades Comerciales</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Detecta procesos abiertos en SECOP II (`p6dx-8zbt`) y necesidades proyectadas en Planes Anuales de Adquisiciones (`9sue-ezhx`).
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className={`btn ${mode === "processes" ? "" : "btn-secondary"}`}
            onClick={() => setMode("processes")}
          >
            <Radar size={16} /> Procesos Abiertos
          </button>
          <button
            type="button"
            className={`btn ${mode === "paa" ? "" : "btn-secondary"}`}
            onClick={() => setMode("paa")}
          >
            <CalendarClock size={16} /> Planes de Adquisición (PAA)
          </button>
        </div>
      </div>

      <form className="card" onSubmit={handleSearch} style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <input
            className="input"
            style={{ flex: "1 1 260px" }}
            placeholder="Palabra clave (ej. software, mantenimiento, vigilancia, obra, salud)"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
          />
          <button type="submit" className="btn" disabled={loading}>
            <Search size={16} /> {loading ? "Buscando..." : "Buscar oportunidades"}
          </button>
          <button
            type="button"
            className={`btn ${lte200mOnly ? "" : "btn-secondary"}`}
            onClick={() => setLte200mOnly(!lte200mOnly)}
          >
            <Filter size={15} /> {lte200mOnly ? "Activo: ≤ $200M COP" : "Solo ≤ $200M COP"}
          </button>
        </div>

        <div className="filters-grid" style={{ marginTop: 12 }}>
          {mode === "processes" ? (
            <>
              <select className="input" value={department} onChange={(e) => setDepartment(e.target.value)}>
                <option value="">Departamento (DIVIPOLA): Todos</option>
                {departments.map((d) => (
                  <option key={d.code} value={d.name}>{d.name}</option>
                ))}
              </select>
              <input
                className="input"
                placeholder="Municipio (ej. Medellín)"
                value={municipality}
                onChange={(e) => setMunicipality(e.target.value)}
              />
              <input
                className="input"
                placeholder="Prefijo UNSPSC (ej. V1.43)"
                value={unspscPrefix}
                onChange={(e) => setUnspscPrefix(e.target.value)}
              />
            </>
          ) : (
            <>
              <input
                className="input"
                type="number"
                placeholder="Vigencia (ej. 2026)"
                value={year}
                onChange={(e) => setYear(e.target.value)}
              />
              <input
                className="input"
                placeholder="NIT Entidad Compradora (opcional)"
                value={entityNit}
                onChange={(e) => setEntityNit(e.target.value)}
              />
            </>
          )}
          <CopCurrencyInput
            ariaLabel="Presupuesto máximo COP"
            value={maxPrice}
            onChange={setMaxPrice}
            placeholder="Presupuesto máx. ($ 200.000.000)"
          />
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {mode === "processes" && procRes && (
        <>
          <div className="grid-cards">
            <div className="card">
              <h3>Procesos Abiertos</h3>
              <div className="metric">{procRes.summary.total_opportunities}</div>
            </div>
            <div className="card">
              <h3>Presupuesto Base Acumulado</h3>
              <div className="metric" style={{ fontSize: "1.2rem", color: "var(--success)" }}>
                {formatCOP(procRes.summary.total_budget_cop)}
              </div>
            </div>
            <div className="card">
              <h3>Oportunidades ≤ $200M</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>{procRes.summary.lte_200m_count}</div>
            </div>
            <div className="card">
              <h3>Entidades Compradoras</h3>
              <div className="metric">{procRes.summary.distinct_buyers_count}</div>
            </div>
          </div>

          {procRes.items.length > 0 && (
            <div className="charts-grid" style={{ marginBottom: 20 }}>
              <div className="card">
                <strong style={{ fontSize: "0.9rem" }}>Top Entidades Compradoras (Presupuesto)</strong>
                <EChartBox option={buyersChart} />
              </div>
              <div className="card">
                <strong style={{ fontSize: "0.9rem" }}>Modalidades de Selección</strong>
                <EChartBox option={modalityChart} />
              </div>
            </div>
          )}

          <div className="card">
            <strong>Procesos Abiertos Detectados ({procRes.items.length})</strong>
            <div className="mobile-cards-only">
              {procRes.items.map((p) => (
                <div className="mobile-record-card" key={`m-${p.process_id}`}>
                  <div className="mobile-record-row">
                    <span className="badge badge-info">{p.published_at || "N/D"}</span>
                    {p.is_lte_200m_cop && <span className="badge badge-ok">≤ $200M</span>}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>{p.entity_name}</div>
                  <div style={{ fontSize: "0.84rem" }}>{p.title}</div>
                  <div className="mobile-record-row">
                    <strong style={{ color: "var(--success)" }}>{formatCOP(p.base_price_cop)}</strong>
                    {p.source_url && (
                      <a href={p.source_url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-compact">
                        SECOP <ExternalLink size={12} />
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <div className="table-wrap desktop-table-only">
              <table>
                <thead>
                  <tr>
                    <th>Publicado</th>
                    <th>Entidad Compradora</th>
                    <th>Proceso / Modalidad</th>
                    <th>Precio Base (COP)</th>
                    <th>Enlace</th>
                  </tr>
                </thead>
                <tbody>
                  {procRes.items.map((p) => (
                    <tr key={p.process_id}>
                      <td style={{ whiteSpace: "nowrap" }}>{p.published_at || "N/D"}</td>
                      <td>
                        <div style={{ fontWeight: 600 }}>{p.entity_name}</div>
                        <div style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                          {[p.department, p.municipality].filter(Boolean).join(" · ")}
                        </div>
                      </td>
                      <td style={{ maxWidth: 380 }}>
                        <div>{p.title}</div>
                        <div style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                          {p.modality || "N/D"} · {p.phase || p.status || ""}
                        </div>
                      </td>
                      <td style={{ whiteSpace: "nowrap", fontWeight: 600 }}>
                        {formatCOP(p.base_price_cop)}
                        {p.is_lte_200m_cop && (
                          <div style={{ marginTop: 4 }}><span className="badge badge-ok">≤ $200M</span></div>
                        )}
                      </td>
                      <td>
                        {p.source_url && (
                          <a href={p.source_url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)", display: "inline-flex", alignItems: "center", gap: 4 }}>
                            SECOP <ExternalLink size={12} />
                          </a>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {mode === "paa" && paaRes && (
        <>
          <div className="grid-cards">
            <div className="card">
              <h3>Necesidades PAA</h3>
              <div className="metric">{paaRes.summary.total_opportunities}</div>
            </div>
            <div className="card">
              <h3>Valor Proyectado</h3>
              <div className="metric" style={{ fontSize: "1.2rem", color: "var(--success)" }}>
                {formatCOP(paaRes.summary.total_expected_value_cop)}
              </div>
            </div>
            <div className="card">
              <h3>Ítems ≤ $200M</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>{paaRes.summary.lte_200m_count}</div>
            </div>
            <div className="card">
              <h3>Entidades Compradoras</h3>
              <div className="metric">{paaRes.summary.distinct_buyers_count}</div>
            </div>
          </div>

          <div className="card">
            <strong>Planes Anuales de Adquisiciones (`9sue-ezhx` — {paaRes.items.length} registros)</strong>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Vigencia / Inicio</th>
                    <th>Entidad</th>
                    <th>Necesidad Proyectada</th>
                    <th>Valor Esperado (COP)</th>
                    <th>Modalidad / UNSPSC</th>
                  </tr>
                </thead>
                <tbody>
                  {paaRes.items.map((item, idx) => (
                    <tr key={`${item.paa_id}-${idx}`}>
                      <td style={{ whiteSpace: "nowrap" }}>
                        <span className="badge badge-info">{item.fiscal_year || "N/D"}</span>
                        <div style={{ color: "var(--muted)", fontSize: "0.78rem", marginTop: 4 }}>
                          {item.expected_start_date || "N/D"}
                        </div>
                      </td>
                      <td style={{ fontWeight: 600 }}>{item.entity_name}</td>
                      <td style={{ maxWidth: 360, fontSize: "0.84rem" }}>{item.description}</td>
                      <td style={{ whiteSpace: "nowrap", fontWeight: 600 }}>{formatCOP(item.expected_value_cop)}</td>
                      <td style={{ fontSize: "0.8rem" }}>
                        <div>{item.modality || "N/D"}</div>
                        <div style={{ color: "var(--muted)" }}>{(item.unspsc_codes || "").slice(0, 40)}</div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
