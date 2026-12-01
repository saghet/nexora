import { FormEvent, useEffect, useState } from "react";
import { CheckCircle2, Compass, Cpu, ShieldCheck, Sparkles, UserSearch } from "lucide-react";
import { CopCurrencyInput } from "../components/CopCurrencyInput";
import { AiAnalyzeResponse, AiProviderInfo, DepartmentItem, MarketQuestionResponse, nexoraApi } from "../services/api";

function formatCOP(val: string | number): string {
  const num = typeof val === "string" ? Number(val) : val;
  if (!Number.isFinite(num)) return "$0";
  return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(num);
}

const SAMPLE_MARKET_QUESTIONS = [
  "¿Qué servicios tienen mayor demanda por debajo de $200 millones?",
  "¿Qué categorías tienen muchos contratos y pocos proveedores identificados?",
  "¿Cuáles son los nichos con mayor índice de oportunidad en Colombia?",
  "¿Qué entidades contratan con mayor frecuencia este año?",
];

export function AiPage() {
  const [mode, setMode] = useState<"market" | "third_party">("market");
  const [providers, setProviders] = useState<AiProviderInfo[]>([]);
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);
  const [provider, setProvider] = useState<"deterministic" | "ollama" | "deepseek" | "openai" | "gemini">("deterministic");

  // Market Analyst state
  const [marketQuestion, setMarketQuestion] = useState(SAMPLE_MARKET_QUESTIONS[0]);
  const [year, setYear] = useState("2026");
  const [maxValue, setMaxValue] = useState("200000000");
  const [department, setDepartment] = useState("");
  const [marketResult, setMarketResult] = useState<MarketQuestionResponse | null>(null);

  // Third-party Analyst state
  const [documentInput, setDocumentInput] = useState("");
  const [taskType, setTaskType] = useState<"executive_summary" | "object_classification" | "trends_and_risks" | "qa">("executive_summary");
  const [thirdPartyQuestion, setThirdPartyQuestion] = useState("");
  const [thirdPartyResult, setThirdPartyResult] = useState<AiAnalyzeResponse | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    nexoraApi.getAiProviders().then((res) => setProviders(res.providers)).catch(() => {});
    nexoraApi.getDepartments().then((res) => setDepartments(res.departments)).catch(() => {});
  }, []);

  const handleMarketSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (marketQuestion.trim().length < 5) return;
    setLoading(true);
    setError(null);
    try {
      const res = await nexoraApi.askMarketAi({
        question: marketQuestion.trim(),
        year: Number(year) || 2026,
        max_value_cop: Number(maxValue) || 200000000,
        department: department || undefined,
        provider,
      });
      setMarketResult(res);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleThirdPartySubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!documentInput.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await nexoraApi.runAiAnalysis({
        document: documentInput.trim(),
        task_type: taskType,
        provider,
        question: taskType === "qa" ? thirdPartyQuestion.trim() : undefined,
      });
      setThirdPartyResult(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <div className="header" style={{ marginBottom: 0 }}>
        <div>
          <h2>NEXORA AI — Analista de Mercado y Terceros con Trazabilidad</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Opera sobre consultas determinísticas reales (nunca inventa estadísticas). Audita cada cita `[M1..Mn]` / `[E1..En]`.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className={`btn ${mode === "market" ? "" : "btn-secondary"}`}
            onClick={() => setMode("market")}
          >
            <Compass size={15} /> Analista de Mercado (≤ $200M)
          </button>
          <button
            type="button"
            className={`btn ${mode === "third_party" ? "" : "btn-secondary"}`}
            onClick={() => setMode("third_party")}
          >
            <UserSearch size={15} /> Análisis de Tercero (Cédula/NIT)
          </button>
        </div>
      </div>

      {mode === "market" ? (
        <>
          <form className="card" onSubmit={handleMarketSubmit}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 10, marginBottom: 10 }}>
              <select className="input" value={provider} onChange={(e) => setProvider(e.target.value as typeof provider)}>
                {providers.length > 0 ? (
                  providers.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label} {p.configured ? "✓" : "(Sin API Key)"}
                    </option>
                  ))
                ) : (
                  <option value="deterministic">Motor Determinístico Verificado</option>
                )}
              </select>
              <select className="input" value={year} onChange={(e) => setYear(e.target.value)}>
                {[2026, 2025, 2024, 2023].map((y) => (
                  <option key={y} value={String(y)}>Año {y}</option>
                ))}
              </select>
              <CopCurrencyInput
                ariaLabel="Límite COP"
                value={maxValue}
                onChange={setMaxValue}
                placeholder="Límite ($ 200.000.000)"
              />
              <select className="input" value={department} onChange={(e) => setDepartment(e.target.value)}>
                <option value="">Todo Colombia</option>
                {departments.map((d) => (
                  <option key={d.code} value={d.name}>{d.name}</option>
                ))}
              </select>
            </div>

            <input
              className="input"
              placeholder="Haz una pregunta sobre el mercado de contratación pública..."
              value={marketQuestion}
              onChange={(e) => setMarketQuestion(e.target.value)}
              required
            />

            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
              {SAMPLE_MARKET_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  className="btn btn-secondary"
                  style={{ fontSize: "0.74rem", padding: "4px 8px" }}
                  onClick={() => setMarketQuestion(q)}
                >
                  {q}
                </button>
              ))}
            </div>

            <div style={{ marginTop: 12 }}>
              <button type="submit" className="btn" disabled={loading}>
                <Sparkles size={16} /> {loading ? "Analizando mercado..." : "Consultar Analista de Mercado"}
              </button>
            </div>
          </form>

          {error && <div className="error-box">{error}</div>}

          {marketResult && (
            <div style={{ display: "grid", gap: 16 }}>
              <div className="card">
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
                  <span className="badge badge-info">
                    <Cpu size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                    {marketResult.provider_used} · {marketResult.data_meta.data_origin}
                  </span>
                  <span className="badge badge-ok">
                    <CheckCircle2 size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                    {marketResult.citation_audit.verified_citations.length} citas verificadas
                  </span>
                </div>
                <pre
                  style={{
                    whiteSpace: "pre-wrap",
                    fontFamily: "inherit",
                    fontSize: "0.9rem",
                    background: "var(--bg)",
                    padding: 16,
                    borderRadius: 8,
                    border: "1px solid var(--border)",
                    lineHeight: 1.6,
                  }}
                >
                  {marketResult.answer_markdown}
                </pre>
              </div>

              <div className="card">
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <ShieldCheck size={18} color="var(--success)" />
                  <strong>Evidencia de Mercado Verificada (`[M1..M{marketResult.evidence_catalog.length}]`)</strong>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Cita</th>
                        <th>Fuente</th>
                        <th>Hecho Verificado</th>
                      </tr>
                    </thead>
                    <tbody>
                      {marketResult.evidence_catalog.map((e) => (
                        <tr key={e.id}>
                          <td><span className="badge badge-info">[{e.id}]</span></td>
                          <td style={{ fontWeight: 600 }}>{e.source}</td>
                          <td style={{ fontSize: "0.84rem" }}>{e.fact}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </>
      ) : (
        <>
          <form className="card" onSubmit={handleThirdPartySubmit}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
              <input
                className="input"
                placeholder="Cédula o NIT a analizar (ej. 899999068)"
                value={documentInput}
                onChange={(e) => setDocumentInput(e.target.value)}
                required
              />
              <select className="input" value={provider} onChange={(e) => setProvider(e.target.value as typeof provider)}>
                {providers.length > 0 ? (
                  providers.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label} {p.configured ? "✓" : "(Sin API Key)"}
                    </option>
                  ))
                ) : (
                  <option value="deterministic">Motor Determinístico Verificado</option>
                )}
              </select>
              <select className="input" value={taskType} onChange={(e) => setTaskType(e.target.value as typeof taskType)}>
                <option value="executive_summary">Resumen Ejecutivo</option>
                <option value="object_classification">Clasificación de Objetos</option>
                <option value="trends_and_risks">Tendencias y Control</option>
                <option value="qa">Pregunta Libre</option>
              </select>
            </div>
            {taskType === "qa" && (
              <input
                className="input"
                style={{ marginTop: 10 }}
                placeholder="Pregunta sobre este tercero..."
                value={thirdPartyQuestion}
                onChange={(e) => setThirdPartyQuestion(e.target.value)}
                required
              />
            )}
            <div style={{ marginTop: 12 }}>
              <button type="submit" className="btn" disabled={loading}>
                <Sparkles size={16} /> {loading ? "Analizando..." : "Analizar tercero"}
              </button>
            </div>
          </form>

          {error && <div className="error-box">{error}</div>}

          {thirdPartyResult && (
            <div className="card">
              <h3 style={{ color: "var(--text)", marginBottom: 8 }}>
                {thirdPartyResult.subject_name} (<code>{thirdPartyResult.document_normalized}</code>)
              </h3>
              <pre
                style={{
                  whiteSpace: "pre-wrap",
                  fontFamily: "inherit",
                  fontSize: "0.9rem",
                  background: "var(--bg)",
                  padding: 16,
                  borderRadius: 8,
                  border: "1px solid var(--border)",
                }}
              >
                {thirdPartyResult.analysis_markdown}
              </pre>
              {thirdPartyResult.sector_classification.length > 0 && (
                <div className="table-wrap" style={{ marginTop: 12 }}>
                  <table>
                    <thead>
                      <tr><th>Sector</th><th>Contratos</th><th>Valor</th></tr>
                    </thead>
                    <tbody>
                      {thirdPartyResult.sector_classification.map((s) => (
                        <tr key={s.sector}>
                          <td>{s.sector}</td>
                          <td>{s.count}</td>
                          <td>{formatCOP(s.total_value_cop)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
