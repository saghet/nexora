import { FormEvent, useState } from "react";
import { Landmark, Search } from "lucide-react";
import { EChartBox } from "../components/EChartBox";
import { EntityAnalysisResponse, PublicEntitySummary, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(num);
}

export function EntityPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [entities, setEntities] = useState<PublicEntitySummary[]>([]);
  const [analysis, setAnalysis] = useState<EntityAnalysisResponse | null>(null);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    if (query.trim().length < 3) return;
    setLoading(true);
    setError(null);
    setAnalysis(null);
    try {
      const res = await nexoraApi.searchPublicEntities(query.trim());
      setEntities(res.entities);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const loadAnalysis = async (nit: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await nexoraApi.getEntityAnalysis(nit);
      setAnalysis(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const suppliersChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 160, right: 20, top: 16, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8", formatter: (v: number) => `$${Math.round(v / 1_000_000)}M` },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (analysis?.top_suppliers ?? []).slice(0, 7).map((s) =>
        s.label.length > 26 ? `${s.label.slice(0, 26)}…` : s.label
      ),
      axisLabel: { color: "#e2e8f0", fontSize: 11 },
    },
    series: [
      {
        name: "Valor Contratado (COP)",
        type: "bar" as const,
        data: (analysis?.top_suppliers ?? []).slice(0, 7).map((s) => Number(s.total_value_cop)),
        itemStyle: { color: "#10b981", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const yearChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 52, right: 20, top: 20, bottom: 30 },
    xAxis: {
      type: "category" as const,
      data: (analysis?.by_year ?? []).map((y) => y.label),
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
        data: (analysis?.by_year ?? []).map((y) => y.count),
        itemStyle: { color: "#38bdf8", borderRadius: [4, 4, 0, 0] },
      },
    ],
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>NEXORA ENTITY — Análisis de Entidades Estatales</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Cruza Universo de Entidades DAFP (`h7zv-k39x`), Contratos SECOP II (`jbjy-vk9h`) y Planes de Adquisición PAA (`9sue-ezhx`).
          </p>
        </div>
      </div>

      <form className="card" onSubmit={handleSearch} style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <input
            className="input"
            style={{ flex: "1 1 300px" }}
            placeholder="Nombre o NIT de entidad estatal (ej. ALCALDIA DE MEDELLIN, SENA, 899999034)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            required
          />
          <button type="submit" className="btn" disabled={loading}>
            <Search size={16} /> {loading ? "Consultando..." : "Buscar entidad"}
          </button>
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {entities.length > 0 && !analysis && (
        <div className="card" style={{ marginBottom: 20 }}>
          <strong>Entidades Encontradas ({entities.length})</strong>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>NIT</th>
                  <th>Entidad Estatal</th>
                  <th>Orden / Ubicación</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {entities.map((ent) => (
                  <tr key={`${ent.entity_nit}-${ent.name}`}>
                    <td><code>{ent.entity_nit}</code></td>
                    <td style={{ fontWeight: 600 }}>{ent.name}</td>
                    <td>{[ent.order, ent.department, ent.municipality].filter(Boolean).join(" · ")}</td>
                    <td>
                      <button
                        type="button"
                        className="btn"
                        style={{ padding: "5px 10px", fontSize: "0.8rem" }}
                        onClick={() => loadAnalysis(ent.entity_nit)}
                      >
                        Analizar entidad
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {analysis && (
        <div style={{ display: "grid", gap: 18 }}>
          <div className="card">
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <Landmark size={20} color="var(--accent)" />
              <div>
                <h3>{analysis.entity.name}</h3>
                <p style={{ color: "var(--muted)", fontSize: "0.84rem" }}>
                  NIT: <code>{analysis.entity.nit_normalized}</code> ·{" "}
                  {[analysis.entity.order, analysis.entity.sector, analysis.entity.department, analysis.entity.municipality]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              </div>
            </div>
          </div>

          <div className="grid-cards">
            <div className="card">
              <h3>Contratos Analizados</h3>
              <div className="metric">{analysis.summary.total_contracts_sampled}</div>
            </div>
            <div className="card">
              <h3>Valor Contratado</h3>
              <div className="metric" style={{ fontSize: "1.2rem", color: "var(--success)" }}>
                {formatCOP(analysis.summary.total_value_cop)}
              </div>
            </div>
            <div className="card">
              <h3>Proveedores Distintos</h3>
              <div className="metric">{analysis.summary.distinct_suppliers_count}</div>
            </div>
            <div className="card">
              <h3>Contratos ≤ $200M</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>{analysis.summary.lte_200m_count}</div>
            </div>
            <div className="card">
              <h3>Ítems PAA Proyectados</h3>
              <div className="metric">{analysis.summary.projected_paa_items_count}</div>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: 16 }}>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Proveedores Recurrentes (Top por Valor)</strong>
              <EChartBox option={suppliersChart} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Evolución Histórica por Año</strong>
              <EChartBox option={yearChart} />
            </div>
          </div>

          {analysis.projected_paa.length > 0 && (
            <div className="card">
              <strong>Necesidades Proyectadas en PAA (`9sue-ezhx`)</strong>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Año</th>
                      <th>Descripción</th>
                      <th>Valor Esperado</th>
                      <th>Modalidad</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.projected_paa.slice(0, 10).map((p, idx) => (
                      <tr key={`${p.paa_id}-${idx}`}>
                        <td>{p.fiscal_year || "N/D"}</td>
                        <td style={{ fontSize: "0.84rem" }}>{p.description}</td>
                        <td style={{ whiteSpace: "nowrap", fontWeight: 600 }}>{formatCOP(p.expected_value_cop)}</td>
                        <td>{p.modality || "N/D"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
