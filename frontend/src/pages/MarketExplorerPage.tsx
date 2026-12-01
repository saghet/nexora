import { FormEvent, useEffect, useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, Search } from "lucide-react";
import { CopCurrencyInput } from "../components/CopCurrencyInput";
import { DepartmentItem, MarketExplorerResponse, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(num);
}

export function MarketExplorerPage() {
  const [year, setYear] = useState("2026");
  const [maxValue, setMaxValue] = useState("200000000");
  const [minValue, setMinValue] = useState("");
  const [department, setDepartment] = useState("");
  const [municipality, setMunicipality] = useState("");
  const [keyword, setKeyword] = useState("");
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<MarketExplorerResponse | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const loadExplorer = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await nexoraApi.getMarketExplorer({
        year,
        max_value_cop: maxValue,
        min_value_cop: minValue,
        department,
        municipality,
        keyword,
      });
      setData(res);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    nexoraApi.getDepartments().then((r) => setDepartments(r.departments)).catch(() => {});
    loadExplorer();
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    loadExplorer();
  };

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <div className="header" style={{ marginBottom: 0 }}>
        <div>
          <h2>NEXORA MARKET EXPLORER — Explorador del Universo Contractual</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Explora contratos públicos reales segmentados por categoría UNSPSC, necesidad recurrente, geografía y rango de valor.
          </p>
        </div>
      </div>

      <form className="card" onSubmit={handleSubmit}>
        <div className="filters-grid">
          <input
            className="input"
            placeholder="Palabra clave (ej. computadores, aseo, papelería)"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
          />
          <select className="input" value={year} onChange={(e) => setYear(e.target.value)}>
            {[2026, 2025, 2024, 2023].map((y) => (
              <option key={y} value={String(y)}>Año {y}</option>
            ))}
          </select>
          <select className="input" value={department} onChange={(e) => setDepartment(e.target.value)}>
            <option value="">Departamento: Todos</option>
            {departments.map((d) => (
              <option key={d.code} value={d.name}>{d.name}</option>
            ))}
          </select>
          <input
            className="input"
            placeholder="Municipio"
            value={municipality}
            onChange={(e) => setMunicipality(e.target.value)}
          />
          <CopCurrencyInput
            ariaLabel="Valor mínimo COP"
            value={minValue}
            onChange={setMinValue}
            placeholder="Valor mínimo (ej. $ 10.000.000)"
          />
          <CopCurrencyInput
            ariaLabel="Valor máximo COP"
            value={maxValue}
            onChange={setMaxValue}
            placeholder="Valor máximo (ej. $ 200.000.000)"
          />
        </div>
        <div style={{ marginTop: 12 }}>
          <button type="submit" className="btn" disabled={loading}>
            <Search size={15} /> {loading ? "Explorando..." : "Explorar mercado"}
          </button>
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {data && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
            <strong>Contratos Encontrados ({data.total_matched})</strong>
            <span className="badge badge-info">{data.meta.data_origin}</span>
          </div>
          {/* Mobile Cards View */}
          <div className="mobile-cards-only">
            {data.contracts.map((c) => {
              const isOpen = expandedId === c.id;
              return (
                <div className="mobile-record-card" key={`m-${c.id}`}>
                  <div className="mobile-record-row">
                    <span className="badge badge-info">{c.signed_at || "N/D"}</span>
                    <span className="badge badge-ok">{c.status}</span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>{c.entity_name}</div>
                  <div style={{ fontSize: "0.82rem", color: "var(--muted)" }}>
                    <strong>Proveedor:</strong> {c.contractor_name}
                  </div>
                  <div style={{ fontSize: "0.84rem" }}>
                    {(c.object_description || "Sin descripción").slice(0, isOpen ? 400 : 100)}
                    {!isOpen && (c.object_description || "").length > 100 ? "…" : ""}
                  </div>
                  <div className="mobile-record-row">
                    <strong style={{ color: "var(--success)", fontSize: "0.95rem" }}>
                      {formatCOP(c.contract_value_cop)}
                    </strong>
                    <button
                      type="button"
                      className="btn btn-secondary btn-compact"
                      onClick={() => setExpandedId(isOpen ? null : c.id)}
                    >
                      {isOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                      {isOpen ? "Menos" : "Detalles"}
                    </button>
                  </div>
                  {isOpen && (
                    <div style={{ borderTop: "1px solid var(--border)", paddingTop: 8, fontSize: "0.78rem", color: "var(--muted)", display: "grid", gap: 4 }}>
                      <div><strong>Categoría:</strong> {c.market_category} ({c.classification_method})</div>
                      <div><strong>Nicho:</strong> {c.recurrent_need_cluster}</div>
                      <div><strong>Ubicación:</strong> {c.department} · {c.municipality}</div>
                      <div><strong>Modalidad:</strong> {c.modality}</div>
                      {c.source_url && (
                        <a href={c.source_url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)", marginTop: 4 }}>
                          Abrir en SECOP <ExternalLink size={12} />
                        </a>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Desktop/Tablet Table View */}
          <div className="table-wrap desktop-table-only">
            <table>
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Categoría / Nicho</th>
                  <th>Entidad Compradora</th>
                  <th>Proveedor</th>
                  <th>Valor (COP)</th>
                  <th>Objeto Original</th>
                </tr>
              </thead>
              <tbody>
                {data.contracts.map((c) => (
                  <tr key={c.id}>
                    <td style={{ whiteSpace: "nowrap" }}>{c.signed_at || "N/D"}</td>
                    <td>
                      <div style={{ fontWeight: 600, fontSize: "0.82rem" }}>{c.recurrent_need_cluster}</div>
                      <div style={{ color: "var(--muted)", fontSize: "0.75rem" }}>
                        {c.market_category} ({c.classification_method})
                      </div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{c.entity_name}</div>
                      <div style={{ color: "var(--muted)", fontSize: "0.76rem" }}>{c.department} · {c.municipality}</div>
                    </td>
                    <td style={{ fontSize: "0.82rem" }}>
                      <div>{c.contractor_name}</div>
                      <code style={{ fontSize: "0.74rem", color: "var(--muted)" }}>{c.contractor_doc}</code>
                    </td>
                    <td style={{ whiteSpace: "nowrap", fontWeight: 600 }}>{formatCOP(c.contract_value_cop)}</td>
                    <td style={{ maxWidth: 300, fontSize: "0.8rem" }}>
                      {(c.object_description || "Sin descripción").slice(0, 130)}…
                      {c.source_url && (
                        <div>
                          <a href={c.source_url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)", fontSize: "0.76rem" }}>
                            SECOP <ExternalLink size={11} />
                          </a>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
