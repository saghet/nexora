import { FormEvent, useEffect, useState } from "react";
import { Bell, Play, Plus, Trash2 } from "lucide-react";
import { SaasPlanInfo, WatchlistCheckResult, WatchlistItem, nexoraApi } from "../services/api";

interface MonitorPageProps {
  token: string | null;
  onGoToAccount: () => void;
}

export function MonitorPage({ token, onGoToAccount }: MonitorPageProps) {
  const [plans, setPlans] = useState<SaasPlanInfo[]>([]);
  const [watchlists, setWatchlists] = useState<WatchlistItem[]>([]);
  const [maxWatchlists, setMaxWatchlists] = useState(3);
  const [targetType, setTargetType] = useState<"CONTRACTOR" | "ENTITY" | "KEYWORD">("CONTRACTOR");
  const [targetId, setTargetId] = useState("");
  const [label, setLabel] = useState("");
  const [notifyEmail, setNotifyEmail] = useState(true);

  const [loading, setLoading] = useState(false);
  const [checkingId, setCheckingId] = useState<string | null>(null);
  const [checkResult, setCheckResult] = useState<WatchlistCheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadWatchlists = async (t: string) => {
    try {
      const res = await nexoraApi.getWatchlists(t);
      setWatchlists(res.watchlists);
      setMaxWatchlists(res.max_watchlists);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  useEffect(() => {
    nexoraApi
      .getSaasPlans()
      .then((res) => setPlans(res.plans))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (token) {
      loadWatchlists(token);
    }
  }, [token]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      await nexoraApi.createWatchlist(token, {
        target_type: targetType,
        target_identifier: targetId.trim(),
        label: label.trim(),
        notify_email: notifyEmail,
      });
      setTargetId("");
      setLabel("");
      await loadWatchlists(token);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleCheck = async (id: string) => {
    if (!token) return;
    setCheckingId(id);
    setError(null);
    try {
      const res = await nexoraApi.checkWatchlistNow(token, id);
      setCheckResult(res);
      await loadWatchlists(token);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setCheckingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!token) return;
    await nexoraApi.deleteWatchlist(token, id);
    await loadWatchlists(token);
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="header" style={{ marginBottom: 0 }}>
        <div>
          <h2>NEXORA MONITOR & Planes SaaS Multi-Empresa</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Monitoreo aislado por organización de contratistas, entidades estatales y oportunidades, con arquitectura de alertas Email + Telegram/WhatsApp.
          </p>
        </div>
      </div>

      {!token ? (
        <div className="card">
          <p style={{ marginBottom: 12 }}>
            Inicia sesión o registra tu organización para crear monitoreos aislados por empresa y gestionar cuotas de tu plan SaaS.
          </p>
          <button type="button" className="btn" onClick={onGoToAccount}>
            Ir a Acceso Multi-Empresa
          </button>
        </div>
      ) : (
        <>
          <form className="card" onSubmit={handleCreate}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <strong>Nuevo Monitoreo</strong>
              <span className="badge badge-info">
                Uso: {watchlists.length} / {maxWatchlists} monitoreos
              </span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10 }}>
              <select
                className="input"
                value={targetType}
                onChange={(e) => setTargetType(e.target.value as typeof targetType)}
              >
                <option value="CONTRACTOR">Contratista (Cédula / NIT)</option>
                <option value="ENTITY">Entidad Estatal (NIT)</option>
                <option value="KEYWORD">Oportunidad (Palabra clave)</option>
              </select>
              <input
                className="input"
                placeholder={targetType === "KEYWORD" ? "Ej. ciberseguridad" : "Ej. 899999068"}
                value={targetId}
                onChange={(e) => setTargetId(e.target.value)}
                required
              />
              <input
                className="input"
                placeholder="Etiqueta descriptiva"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                required
              />
            </div>
            <div style={{ display: "flex", gap: 12, alignItems: "center", marginTop: 12, flexWrap: "wrap" }}>
              <label style={{ fontSize: "0.85rem", display: "flex", alignItems: "center", gap: 6 }}>
                <input type="checkbox" checked={notifyEmail} onChange={(e) => setNotifyEmail(e.target.checked)} />
                Alertas por correo electrónico (SMTP)
              </label>
              <button type="submit" className="btn" disabled={loading}>
                <Plus size={15} /> {loading ? "Guardando..." : "Crear monitoreo"}
              </button>
            </div>
          </form>

          {error && <div className="error-box">{error}</div>}

          <div className="card">
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Bell size={18} color="var(--accent)" />
              <strong>Monitoreos Activos de tu Organización ({watchlists.length})</strong>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Tipo</th>
                    <th>Objetivo</th>
                    <th>Etiqueta</th>
                    <th>Última Verificación</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {watchlists.length === 0 ? (
                    <tr>
                      <td colSpan={5} style={{ color: "var(--muted)", textAlign: "center", padding: 20 }}>
                        Aún no tienes monitoreos configurados.
                      </td>
                    </tr>
                  ) : (
                    watchlists.map((w) => (
                      <tr key={w.id}>
                        <td><span className="badge badge-info">{w.target_type}</span></td>
                        <td><code>{w.target_identifier}</code></td>
                        <td style={{ fontWeight: 600 }}>{w.label}</td>
                        <td>{w.last_checked_at ? w.last_checked_at.slice(0, 19).replace("T", " ") : "Nunca"}</td>
                        <td style={{ display: "flex", gap: 6 }}>
                          <button
                            type="button"
                            className="btn"
                            style={{ padding: "5px 10px", fontSize: "0.78rem" }}
                            disabled={checkingId === w.id}
                            onClick={() => handleCheck(w.id)}
                          >
                            <Play size={13} /> {checkingId === w.id ? "Verificando..." : "Verificar ahora"}
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ padding: "5px 8px" }}
                            onClick={() => handleDelete(w.id)}
                            aria-label="Eliminar"
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {checkResult && (
            <div className="card">
              <strong>
                Resultado en Vivo: {checkResult.label} ({checkResult.matches_found} registros recientes)
              </strong>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Fecha</th>
                      <th>Entidad / Contraparte</th>
                      <th>Valor (COP)</th>
                      <th>Estado / Título</th>
                    </tr>
                  </thead>
                  <tbody>
                    {checkResult.latest_records.map((r) => (
                      <tr key={r.id}>
                        <td>{r.date || "N/D"}</td>
                        <td>{r.entity || "N/D"}</td>
                        <td>{r.value_cop}</td>
                        <td>{r.status || "N/D"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      <div className="card">
        <strong>Planes Comerciales SaaS NEXORA (Arquitectura de Facturación Lista — Sin Cobros Reales)</strong>
        <div className="grid-cards" style={{ marginTop: 14, marginBottom: 0 }}>
          {plans.map((p) => (
            <div key={p.tier} className="card" style={{ background: "var(--bg)" }}>
              <span className="badge badge-ok">{p.tier}</span>
              <div style={{ marginTop: 10, fontSize: "0.85rem", display: "grid", gap: 4 }}>
                <div><strong>Consultas/mes:</strong> {p.monthly_queries.toLocaleString("es-CO")}</div>
                <div><strong>Usuarios máx.:</strong> {p.max_users}</div>
                <div><strong>Monitoreos máx.:</strong> {p.max_watchlists}</div>
                <div><strong>API Terceros:</strong> {p.api_enabled ? "Incluida" : "No incluida"}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
