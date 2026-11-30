import { FormEvent, useEffect, useState } from "react";
import {
  Activity,
  Bell,
  Compass,
  Database,
  FileText,
  GitCompareArrows,
  Globe2,
  Landmark,
  LayoutDashboard,
  LogOut,
  Radar,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UserCheck,
  UserSearch,
} from "lucide-react";
import { AiPage } from "./pages/AiPage";
import { CompetitorsPage } from "./pages/CompetitorsPage";
import { ContractsPage } from "./pages/ContractsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EntityPage } from "./pages/EntityPage";
import { MarketDiscoveryPage } from "./pages/MarketDiscoveryPage";
import { MarketExplorerPage } from "./pages/MarketExplorerPage";
import { MonitorPage } from "./pages/MonitorPage";
import { OpportunitiesPage } from "./pages/OpportunitiesPage";
import { Profile360Page } from "./pages/Profile360Page";
import {
  HealthResponse,
  LiveCheckResponse,
  SourcesCatalogResponse,
  UserProfile,
  nexoraApi,
} from "./services/api";

type ActiveTab =
  | "dashboard"
  | "market_discovery"
  | "market_explorer"
  | "opportunities"
  | "entity"
  | "profile360"
  | "contracts"
  | "competitors"
  | "ai"
  | "monitor"
  | "sources"
  | "account";

export function App() {
  const [tab, setTab] = useState<ActiveTab>("market_discovery");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [catalog, setCatalog] = useState<SourcesCatalogResponse | null>(null);
  const [liveCheck, setLiveCheck] = useState<LiveCheckResponse | null>(null);
  const [checkingLive, setCheckingLive] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const [token, setToken] = useState<string | null>(() => localStorage.getItem("nexora_token"));
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authError, setAuthError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [orgName, setOrgName] = useState("");
  const [taxId, setTaxId] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  useEffect(() => {
    Promise.all([nexoraApi.getHealth(), nexoraApi.getSourcesCatalog()])
      .then(([h, c]) => {
        setHealth(h);
        setCatalog(c);
        setApiError(null);
      })
      .catch((err: Error) => {
        setApiError(`No se pudo conectar al backend FastAPI: ${err.message}`);
      });
  }, []);

  useEffect(() => {
    if (!token) {
      setProfile(null);
      return;
    }
    nexoraApi
      .getMe(token)
      .then(setProfile)
      .catch(() => {
        localStorage.removeItem("nexora_token");
        setToken(null);
      });
  }, [token]);

  const handleLiveCheck = async () => {
    setCheckingLive(true);
    setApiError(null);
    try {
      const res = await nexoraApi.runLiveCheck();
      setLiveCheck(res);
    } catch (err) {
      setApiError((err as Error).message);
    } finally {
      setCheckingLive(false);
    }
  };

  const handleAuthSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    setSubmitting(true);
    try {
      const res =
        authMode === "register"
          ? await nexoraApi.register({
              organization_name: orgName,
              tax_id: taxId || undefined,
              full_name: fullName,
              email,
              password,
            })
          : await nexoraApi.login({ email, password });

      localStorage.setItem("nexora_token", res.access_token);
      setToken(res.access_token);
      setPassword("");
    } catch (err) {
      setAuthError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("nexora_token");
    setToken(null);
    setProfile(null);
  };

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <h1>NEXORA</h1>
          <p>Inteligencia que conecta oportunidades</p>
        </div>

        <nav className="nav-section">
          <div className="nav-label">Inteligencia de Mercado</div>
          <button type="button" className={`nav-btn ${tab === "dashboard" ? "active" : ""}`} onClick={() => setTab("dashboard")}>
            <LayoutDashboard size={17} /> Dashboard Mercado
          </button>
          <button type="button" className={`nav-btn ${tab === "market_discovery" ? "active" : ""}`} onClick={() => setTab("market_discovery")}>
            <Compass size={17} /> Market Discovery
          </button>
          <button type="button" className={`nav-btn ${tab === "market_explorer" ? "active" : ""}`} onClick={() => setTab("market_explorer")}>
            <Globe2 size={17} /> Market Explorer
          </button>
          <button type="button" className={`nav-btn ${tab === "opportunities" ? "active" : ""}`} onClick={() => setTab("opportunities")}>
            <Radar size={17} /> Oportunidades & PAA
          </button>
          <button type="button" className={`nav-btn ${tab === "entity" ? "active" : ""}`} onClick={() => setTab("entity")}>
            <Landmark size={17} /> Entidades Compradoras
          </button>
          <button type="button" className={`nav-btn ${tab === "ai" ? "active" : ""}`} onClick={() => setTab("ai")}>
            <Sparkles size={17} /> NEXORA AI
          </button>
        </nav>

        <nav className="nav-section">
          <div className="nav-label">Third Party Intelligence</div>
          <button type="button" className={`nav-btn ${tab === "profile360" ? "active" : ""}`} onClick={() => setTab("profile360")}>
            <UserSearch size={17} /> Perfil 360 Tercero
          </button>
          <button type="button" className={`nav-btn ${tab === "contracts" ? "active" : ""}`} onClick={() => setTab("contracts")}>
            <FileText size={17} /> Contratos por NIT/CC
          </button>
          <button type="button" className={`nav-btn ${tab === "competitors" ? "active" : ""}`} onClick={() => setTab("competitors")}>
            <GitCompareArrows size={17} /> Competidores
          </button>
        </nav>

        <nav className="nav-section">
          <div className="nav-label">Operación & SaaS</div>
          <button type="button" className={`nav-btn ${tab === "monitor" ? "active" : ""}`} onClick={() => setTab("monitor")}>
            <Bell size={17} /> Alertas & Planes SaaS
          </button>
          <button type="button" className={`nav-btn ${tab === "sources" ? "active" : ""}`} onClick={() => setTab("sources")}>
            <Database size={17} /> Fuentes Oficiales CO
          </button>
          <button type="button" className={`nav-btn ${tab === "account" ? "active" : ""}`} onClick={() => setTab("account")}>
            <UserCheck size={17} /> Administración
          </button>
        </nav>
      </aside>

      <main className="main">
        {tab === "dashboard" && <DashboardPage />}
        {tab === "market_discovery" && <MarketDiscoveryPage />}
        {tab === "market_explorer" && <MarketExplorerPage />}
        {tab === "opportunities" && <OpportunitiesPage />}
        {tab === "entity" && <EntityPage />}
        {tab === "profile360" && <Profile360Page />}
        {tab === "contracts" && <ContractsPage />}
        {tab === "competitors" && <CompetitorsPage />}
        {tab === "ai" && <AiPage />}
        {tab === "monitor" && <MonitorPage token={token} onGoToAccount={() => setTab("account")} />}

        {tab === "sources" && (
          <>
            <div className="header">
              <div>
                <h2>Infraestructura y Fuentes Oficiales Verificadas</h2>
                <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
                  Conectado en tiempo real a Datos Abiertos Colombia (SODA API)
                </p>
              </div>
              <button type="button" className="btn" onClick={handleLiveCheck} disabled={checkingLive}>
                <RefreshCw size={16} />
                {checkingLive ? "Verificando..." : "Verificar conexión en vivo"}
              </button>
            </div>
            {apiError && <div className="error-box">{apiError}</div>}
            <div className="grid-cards">
              <div className="card">
                <h3>Estado API Backend</h3>
                <div className="metric" style={{ color: health ? "var(--success)" : "var(--warning)" }}>
                  {health ? "OPERATIVO" : "SIN CONEXIÓN"}
                </div>
              </div>
              <div className="card">
                <h3>Datasets Oficiales CO</h3>
                <div className="metric">{catalog?.total_datasets ?? 0}</div>
              </div>
              <div className="card">
                <h3>Ping en Vivo (SODA API)</h3>
                <div className="metric" style={{ color: liveCheck?.status === "UP" ? "var(--success)" : "var(--accent)" }}>
                  {liveCheck ? liveCheck.status : "PENDIENTE"}
                </div>
              </div>
            </div>
            <div className="card">
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Activity size={18} color="var(--accent)" />
                <strong>Catálogo de Conectores Oficiales (País: CO)</strong>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Entidad</th>
                      <th>Dataset</th>
                      <th>ID Socrata</th>
                      <th>Frecuencia</th>
                      <th>Módulo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(catalog?.datasets ?? []).map((ds) => (
                      <tr key={ds.key}>
                        <td>{ds.entity}</td>
                        <td>{ds.name}</td>
                        <td><code>{ds.dataset_id}</code></td>
                        <td><span className="badge badge-ok">{ds.update_frequency}</span></td>
                        <td><span className="badge badge-info">{ds.module}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {tab === "account" && (
          <div className="card" style={{ maxWidth: 560 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
              <ShieldCheck size={20} color="var(--accent)" />
              <h2>Acceso Multi-Empresa SaaS (JWT + Argon2id)</h2>
            </div>

            {profile ? (
              <div style={{ display: "grid", gap: 12 }}>
                <p><strong>Usuario:</strong> {profile.full_name} ({profile.email})</p>
                <p><strong>Rol:</strong> <span className="badge badge-info">{profile.role}</span></p>
                <p><strong>Organización:</strong> {profile.organization.name}</p>
                <p>
                  <strong>Plan SaaS:</strong>{" "}
                  <span className="badge badge-ok">
                    {profile.subscription?.plan_tier ?? "FREE"} — {profile.subscription?.queries_used_this_month ?? 0}/
                    {profile.subscription?.monthly_query_limit ?? 50} consultas
                  </span>
                </p>
                <div>
                  <button type="button" className="btn btn-secondary" onClick={handleLogout}>
                    <LogOut size={16} /> Cerrar sesión
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
                  <button type="button" className={`btn ${authMode === "login" ? "" : "btn-secondary"}`} onClick={() => setAuthMode("login")}>
                    Iniciar sesión
                  </button>
                  <button type="button" className={`btn ${authMode === "register" ? "" : "btn-secondary"}`} onClick={() => setAuthMode("register")}>
                    Registrar empresa
                  </button>
                </div>
                {authError && <div className="error-box">{authError}</div>}
                <form className="form-grid" onSubmit={handleAuthSubmit}>
                  {authMode === "register" && (
                    <>
                      <input className="input" placeholder="Nombre de la empresa / organización" value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
                      <input className="input" placeholder="NIT (opcional)" value={taxId} onChange={(e) => setTaxId(e.target.value)} />
                      <input className="input" placeholder="Nombre completo" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                    </>
                  )}
                  <input className="input" type="email" placeholder="Correo corporativo" value={email} onChange={(e) => setEmail(e.target.value)} required />
                  <input className="input" type="password" placeholder="Contraseña (mín. 8 caracteres)" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
                  <button type="submit" className="btn" disabled={submitting}>
                    {submitting ? "Procesando..." : authMode === "register" ? "Crear organización (Plan FREE)" : "Ingresar"}
                  </button>
                </form>
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
export default App;
