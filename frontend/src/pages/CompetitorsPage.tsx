import { FormEvent, useState } from "react";
import { GitCompareArrows, Plus, Trash2 } from "lucide-react";
import { EChartBox } from "../components/EChartBox";
import { CompetitorsCompareResponse, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(num);
}

export function CompetitorsPage() {
  const [docs, setDocs] = useState<string[]>(["", ""]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CompetitorsCompareResponse | null>(null);

  const updateDoc = (index: number, value: string) => {
    setDocs((prev) => prev.map((d, i) => (i === index ? value : d)));
  };

  const addField = () => {
    if (docs.length < 5) setDocs((prev) => [...prev, ""]);
  };

  const removeField = (index: number) => {
    if (docs.length > 2) setDocs((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const cleaned = docs.map((d) => d.trim()).filter(Boolean);
    if (cleaned.length < 2) {
      setError("Ingresa al menos 2 cédulas o NITs para comparar.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await nexoraApi.compareCompetitors(cleaned);
      setResult(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const compareChart = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" as const },
    grid: { left: 70, right: 20, top: 24, bottom: 44 },
    xAxis: {
      type: "category" as const,
      data: (result?.competitors ?? []).map((c) =>
        c.name.length > 20 ? `${c.name.slice(0, 20)}…` : c.name
      ),
      axisLabel: { color: "#344054", fontSize: 11 },
    },
    yAxis: {
      type: "value" as const,
      axisLabel: { color: "#667085", formatter: (v: number) => `$${Math.round(v / 1_000_000)}M` },
      splitLine: { lineStyle: { color: "#E2E8F0" } },
    },
    series: [
      {
        name: "Valor Acumulado (COP)",
        type: "bar" as const,
        data: (result?.competitors ?? []).map((c) => Number(c.summary.total_value_cop)),
        itemStyle: { color: "#245A9C", borderRadius: [4, 4, 0, 0] },
      },
    ],
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>NEXORA COMPETITORS — Comparación de Proveedores y Contratistas</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Compara de 2 a 5 empresas por NIT/cédula, identifica entidades estatales compartidas, valores y modalidades.
          </p>
        </div>
      </div>

      <form className="card" onSubmit={handleSubmit} style={{ marginBottom: 20 }}>
        <div style={{ display: "grid", gap: 10 }}>
          {docs.map((doc, idx) => (
            <div key={idx} style={{ display: "flex", gap: 8 }}>
              <input
                className="input"
                placeholder={`Competidor #${idx + 1} — Cédula o NIT`}
                value={doc}
                onChange={(e) => updateDoc(idx, e.target.value)}
                required
              />
              {docs.length > 2 && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => removeField(idx)}
                  aria-label="Eliminar"
                >
                  <Trash2 size={15} />
                </button>
              )}
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 10, marginTop: 12, flexWrap: "wrap" }}>
          <button type="submit" className="btn" disabled={loading}>
            <GitCompareArrows size={16} /> {loading ? "Comparando..." : "Comparar competidores"}
          </button>
          {docs.length < 5 && (
            <button type="button" className="btn btn-secondary" onClick={addField}>
              <Plus size={15} /> Agregar competidor
            </button>
          )}
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <div style={{ display: "grid", gap: 18 }}>
          <div className="grid-cards">
            {result.competitors.map((comp) => (
              <div className="card" key={comp.document_normalized}>
                <span className="badge badge-info">{comp.document_normalized}</span>
                <h3 style={{ color: "var(--text)", fontSize: "0.95rem", marginTop: 6 }}>{comp.name}</h3>
                <div className="metric" style={{ fontSize: "1.2rem", color: "var(--success)" }}>
                  {formatCOP(comp.summary.total_value_cop)}
                </div>
                <p style={{ color: "var(--muted)", fontSize: "0.8rem", marginTop: 4 }}>
                  {comp.summary.total_contracts} contratos · {comp.summary.distinct_entities_count} entidades ·{" "}
                  {comp.summary.lte_200m_count} ≤ $200M
                </p>
              </div>
            ))}
          </div>

          <div className="card">
            <strong style={{ fontSize: "0.9rem" }}>Comparativo de Valor Acumulado (COP)</strong>
            <EChartBox option={compareChart} />
          </div>

          <div className="card">
            <strong>Entidades Estatales Compartidas ({result.shared_entities_count})</strong>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Entidad Compartida</th>
                    <th>Competidores Presentes</th>
                    <th>Valor Combinado (COP)</th>
                    <th>Detalle por Documento</th>
                  </tr>
                </thead>
                <tbody>
                  {result.shared_entities.length === 0 ? (
                    <tr>
                      <td colSpan={4} style={{ color: "var(--muted)", textAlign: "center", padding: 20 }}>
                        No se detectaron entidades contratantes compartidas entre los documentos comparados.
                      </td>
                    </tr>
                  ) : (
                    result.shared_entities.map((se) => (
                      <tr key={se.entity_name}>
                        <td style={{ fontWeight: 600 }}>{se.entity_name}</td>
                        <td><span className="badge badge-ok">{se.competitors_present}</span></td>
                        <td style={{ fontWeight: 600 }}>{formatCOP(se.total_combined_value_cop)}</td>
                        <td style={{ fontSize: "0.8rem" }}>
                          {Object.entries(se.breakdown).map(([doc, info]) => (
                            <div key={doc}>
                              <code>{doc}</code>: {info.count} ctr. ({formatCOP(info.total_value_cop)})
                            </div>
                          ))}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
