import { useEffect, useState } from "react";
import { Filter, RefreshCw } from "lucide-react";
import { EChartBox } from "../components/EChartBox";
import { DashboardOverviewResponse, DepartmentItem, nexoraApi } from "../services/api";

function formatShortCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  if (num >= 1_000_000_000_000) return `$${(num / 1_000_000_000_000).toFixed(2)} B`;
  if (num >= 1_000_000_000) return `$${(num / 1_000_000_000).toFixed(1)} MM`;
  if (num >= 1_000_000) return `$${(num / 1_000_000).toFixed(1)} M`;
  return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(num);
}

export function DashboardPage() {
  const [year, setYear] = useState(2026);
  const [department, setDepartment] = useState("");
  const [lte200mOnly, setLte200mOnly] = useState(false);
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);
  const [data, setData] = useState<DashboardOverviewResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = async (y: number, dept: string, lte: boolean) => {
    setLoading(true);
    setError(null);
    try {
      const res = await nexoraApi.getDashboardOverview({
        year: y,
        department: dept || undefined,
        lte_200m_only: lte,
      });
      setData(res);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    nexoraApi
      .getDepartments()
      .then((d) => setDepartments(d.departments))
      .catch(() => {});
    loadOverview(year, department, lte200mOnly);
  }, []);

  const applyFilters = () => loadOverview(year, department, lte200mOnly);

  const monthlyContractsOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 58, right: 20, top: 20, bottom: 32 },
    xAxis: {
      type: "category" as const,
      data: (data?.charts.contracts_by_month ?? []).map((x) => x.label),
      axisLabel: { color: "#94a3b8", fontSize: 10 },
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
        data: (data?.charts.contracts_by_month ?? []).map((x) => x.count),
        itemStyle: { color: "#38bdf8", borderRadius: [4, 4, 0, 0] },
      },
    ],
  };

  const monthlyOppsOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 54, right: 20, top: 20, bottom: 32 },
    xAxis: {
      type: "category" as const,
      data: (data?.charts.opportunities_by_month ?? []).map((x) => x.label),
      axisLabel: { color: "#94a3b8", fontSize: 10 },
    },
    yAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8" },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    series: [
      {
        name: "Procesos Abiertos",
        type: "line" as const,
        smooth: true,
        data: (data?.charts.opportunities_by_month ?? []).map((x) => x.count),
        itemStyle: { color: "#10b981" },
        areaStyle: { color: "rgba(16, 185, 129, 0.16)" },
      },
    ],
  };

  const topEntitiesOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 160, right: 24, top: 16, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8", formatter: (v: number) => formatShortCOP(v) },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (data?.charts.top_entities ?? []).slice(0, 6).map((x) =>
        x.label.length > 26 ? `${x.label.slice(0, 26)}…` : x.label
      ),
      axisLabel: { color: "#e2e8f0", fontSize: 11 },
    },
    series: [
      {
        name: "Valor (COP)",
        type: "bar" as const,
        data: (data?.charts.top_entities ?? []).slice(0, 6).map((x) => Number(x.total_value_cop)),
        itemStyle: { color: "#10b981", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const geoDeptOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 130, right: 20, top: 16, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: "#94a3b8" },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    yAxis: {
      type: "category" as const,
      inverse: true,
      data: (data?.charts.by_department ?? []).slice(0, 8).map((x) =>
        x.label.length > 20 ? `${x.label.slice(0, 20)}…` : x.label
      ),
      axisLabel: { color: "#e2e8f0", fontSize: 11 },
    },
    series: [
      {
        name: "Contratos",
        type: "bar" as const,
        data: (data?.charts.by_department ?? []).slice(0, 8).map((x) => x.count),
        itemStyle: { color: "#6366f1", borderRadius: [0, 4, 4, 0] },
      },
    ],
  };

  const modalityOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" as const },
    series: [
      {
        name: "Modalidad",
        type: "pie" as const,
        radius: ["42%", "72%"],
        label: { color: "#cbd5e1", fontSize: 11 },
        data: (data?.charts.by_modality ?? []).slice(0, 6).map((x) => ({ name: x.label, value: x.count })),
      },
    ],
  };

  const sectorOpt = {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" as const },
    series: [
      {
        name: "Sector",
        type: "pie" as const,
        radius: ["42%", "72%"],
        label: { color: "#cbd5e1", fontSize: 11 },
        data: (data?.charts.by_sector ?? []).slice(0, 6).map((x) => ({ name: x.label, value: Number(x.total_value_cop) })),
      },
    ],
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>Dashboard Ejecutivo — Contratación Pública de Colombia</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Agregaciones en tiempo real directamente desde SECOP II (`jbjy-vk9h` y `p6dx-8zbt`). Cero datos ficticios.
          </p>
        </div>
        <button type="button" className="btn" onClick={applyFilters} disabled={loading}>
          <RefreshCw size={15} /> {loading ? "Actualizando..." : "Aplicar filtros"}
        </button>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <select className="input" style={{ width: 140 }} value={year} onChange={(e) => setYear(Number(e.target.value))}>
            {[2026, 2025, 2024, 2023, 2022].map((y) => (
              <option key={y} value={y}>Año: {y}</option>
            ))}
          </select>

          <select className="input" style={{ flex: "1 1 220px" }} value={department} onChange={(e) => setDepartment(e.target.value)}>
            <option value="">Departamento (DIVIPOLA): Todo Colombia</option>
            {departments.map((d) => (
              <option key={d.code} value={d.name}>{d.name}</option>
            ))}
          </select>

          <button
            type="button"
            className={`btn ${lte200mOnly ? "" : "btn-secondary"}`}
            onClick={() => setLte200mOnly(!lte200mOnly)}
          >
            <Filter size={15} /> {lte200mOnly ? "Activo: ≤ $200M COP" : "Filtrar ≤ $200M COP"}
          </button>
        </div>
      </div>

      {error && <div className="error-box">{error}</div>}

      {data && (
        <>
          <div className="grid-cards">
            <div className="card">
              <h3>Total Contratos ({data.filters.year})</h3>
              <div className="metric">{data.kpis.total_contracts.toLocaleString("es-CO")}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>SECOP II (`jbjy-vk9h`)</p>
            </div>
            <div className="card">
              <h3>Valor Acumulado</h3>
              <div className="metric" style={{ color: "var(--success)" }}>
                {formatShortCOP(data.kpis.total_value_cop)}
              </div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>Pesos Colombianos (COP)</p>
            </div>
            <div className="card">
              <h3>Contratos ≤ $200M COP</h3>
              <div className="metric" style={{ color: "var(--accent)" }}>
                {data.kpis.lte_200m_contracts.toLocaleString("es-CO")}
              </div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                {formatShortCOP(data.kpis.lte_200m_value_cop)}
              </p>
            </div>
            <div className="card">
              <h3>Procesos Abiertos</h3>
              <div className="metric">{data.kpis.open_processes_count.toLocaleString("es-CO")}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>
                Presupuesto: {formatShortCOP(data.kpis.open_processes_budget_cop)}
              </p>
            </div>
            <div className="card">
              <h3>Fuentes Oficiales Activas</h3>
              <div className="metric">{data.kpis.verified_official_sources}</div>
              <p style={{ color: "var(--muted)", fontSize: "0.78rem" }}>Verificadas en datos.gov.co</p>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: 16 }}>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Evolución Mensual de Contratos</strong>
              <EChartBox option={monthlyContractsOpt} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Evolución de Oportunidades Abiertas</strong>
              <EChartBox option={monthlyOppsOpt} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Top Entidades Contratantes por Valor</strong>
              <EChartBox option={topEntitiesOpt} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Distribución Geográfica por Departamento</strong>
              <EChartBox option={geoDeptOpt} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Distribución por Modalidad</strong>
              <EChartBox option={modalityOpt} />
            </div>
            <div className="card">
              <strong style={{ fontSize: "0.9rem" }}>Sectores Económicos (Valor COP)</strong>
              <EChartBox option={sectorOpt} />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
