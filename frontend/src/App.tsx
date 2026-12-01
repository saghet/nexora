import { FormEvent, Suspense, lazy, useEffect, useState } from "react";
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
  Menu,
  Radar,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UserCheck,
  UserSearch,
  X,
} from "lucide-react";
import {
  HealthResponse,
  LiveCheckResponse,
  SourcesCatalogResponse,
  UserProfile,
  nexoraApi,
} from "./services/api";

// Route-level code splitting: load only the active module
const DashboardPage = lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const MarketDiscoveryPage = lazy(() => import("./pages/MarketDiscoveryPage").then((m) => ({ default: m.MarketDiscoveryPage })));
const MarketExplorerPage = lazy(() => import("./pages/MarketExplorerPage").then((m) => ({ default: m.MarketExplorerPage })));
const OpportunitiesPage = lazy(() => import("./pages/OpportunitiesPage").then((m) => ({ default: m.OpportunitiesPage })));
const EntityPage = lazy(() => import("./pages/EntityPage").then((m) => ({ default: m.EntityPage })));
const Profile360Page = lazy(() => import("./pages/Profile360Page").then((m) => ({ default: m.Profile360Page })));
const ContractsPage = lazy(() => import("./pages/ContractsPage").then((m) => ({ default: m.ContractsPage })));
const CompetitorsPage = lazy(() => import("./pages/CompetitorsPage").then((m) => ({ default: m.CompetitorsPage })));
const AiPage = lazy(() => import("./pages/AiPage").then((m) => ({ default: m.AiPage })));
const MonitorPage = lazy(() => import("./pages/MonitorPage").then((m) => ({ default: m.MonitorPage })));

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

const TAB_TITLES: Record<ActiveTab, string> = {
  dashboard: "Dashboard Mercado",
  market_discovery: "Market Discovery",
  market_explorer: "Market Explorer",
  opportunities: "Oportunidades & PAA",
  entity: "Entidades Compradoras",
  profile360: "Perfil 360 Tercero",
  contracts: "Contratos por NIT/CC",
  competitors: "Competidores",
  ai: "NEXORA AI",
  monitor: "Alertas & SaaS",
  sources: "Fuentes Oficiales CO",
  account: "Perfil y Admin",
};

function ModuleLoader() {
  return (
    <div className="card" role="status" aria-live="polite" style={{ padding: 24, textAlign: "center", color: "var(--muted)" }}>
      Cargando módulo NEXORA...
    </div>
  );
}

export function App() {
  const [tab, setTab] = useState<ActiveTab>("market_discovery");
  const [drawerOpen, setDrawerOpen] = useState(false);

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

  // Lock background scroll & bind Escape key when mobile drawer is open
  useEffect(() => {
    if (drawerOpen) {
      document.body.classList.add("drawer-open");
    } else {
      document.body.classList.remove("drawer-open");
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && drawerOpen) {
        setDrawerOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.classList.remove("drawer-open");
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [drawerOpen]);

  // Load sources catalog only when visiting the Sources tab
  useEffect(() => {
    if (tab !== "sources" || (health && catalog)) return;
    Promise.all([nexoraApi.getHealth(), nexoraApi.getSourcesCatalog()])
      .then(([h, c]) => {
        setHealth(h);
        setCatalog(c);
        setApiError(null);
      })
      .catch((err: Error) => {
        setApiError(`No se pudo conectar al backend FastAPI: ${err.message}`);
      });
  }, [tab, health, catalog]);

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

  const selectTab = (next: ActiveTab) => {
    setTab(next);
    setDrawerOpen(false);
  };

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
      {/* Mobile Sticky Top Header */}
      <header className="mobile-topbar">
        <button
          type="button"
          className="icon-btn"
          aria-label="Abrir menú de navegación"
          aria-expanded={drawerOpen}
          aria-controls="nexora-nav-drawer"
          onClick={() => setDrawerOpen(true)}
        >
          <Menu size={20} />
        </button>
        <div className="mobile-topbar-brand">
          <span className="mobile-topbar-title">NEXORA</span>
          <span className="mobile-topbar-sub">{TAB_TITLES[tab]}</span>
        </div>
        <button
          type="button"
          className="icon-btn"
          aria-label="Ir a NEXORA AI"
          onClick={() => selectTab("ai")}
        >
          <Sparkles size={19} color="var(--accent)" />
        </button>
      </header>

      {/* Mobile Drawer Backdrop */}
      {drawerOpen && (
        <div
          className="drawer-backdrop"
          aria-hidden="true"
          onClick={() => setDrawerOpen(false)}
        />
      )}

      {/* Navigation Drawer (Mobile) / Persistent Sidebar (Desktop) */}
      <aside
        id="nexora-nav-drawer"
        className={`sidebar ${drawerOpen ? "open" : ""}`}
        aria-label="Navegación principal"
      >
        <div className="sidebar-header">
          <div className="brand">
            <h1>NEXORA</h1>
            <p>Inteligencia que conecta oportunidades</p>
          </div>
          <button
            type="button"
            className="icon-btn drawer-close-btn"
            aria-label="Cerrar menú"
            onClick={() => setDrawerOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <nav className="nav-section" aria-label="Inteligencia de Mercado">
          <div className="nav-label">Inteligencia de Mercado</div>
          <button type="button" className={`nav-btn ${tab === "dashboard" ? "active" : ""}`} onClick={() => selectTab("dashboard")}>
            <LayoutDashboard size={17} /> Dashboard Mercado
          </button>
          <button type="button" className={`nav-btn ${tab === "market_discovery" ? "active" : ""}`} onClick={() => selectTab("market_discovery")}>
            <Compass size={17} /> Market Discovery
          </button>
          <button type="button" className={`nav-btn ${tab === "market_explorer" ? "active" : ""}`} onClick={() => selectTab("market_explorer")}>
            <Globe2 size={17} /> Market Explorer
          </button>
          <button type="button" className={`nav-btn ${tab === "opportunities" ? "active" : ""}`} onClick={() => selectTab("opportunities")}>
            <Radar size={17} /> Oportunidades & PAA
          </button>
          <button type="button" className={`nav-btn ${tab === "entity" ? "active" : ""}`} onClick={() => selectTab("entity")}>
            <Landmark size={17} /> Entidades Compradoras
          </button>
          <button type="button" className={`nav-btn ${tab === "ai" ? "active" : ""}`} onClick={() => selectTab("ai")}>
            <Sparkles size={17} /> NEXORA AI
          </button>
        </nav>

        <nav className="nav-section" aria-label="Third Party Intelligence">
          <div className="nav-label">Third Party Intelligence</div>
          <button type="button" className={`nav-btn ${tab === "profile360" ? "active" : ""}`} onClick={() => selectTab("profile360")}>
            <UserSearch size={17} /> Perfil 360 Tercero
          </button>
          <button type="button" className={`nav-btn ${tab === "contracts" ? "active" : ""}`} onClick={() => selectTab("contracts")}>
            <FileText size={17} /> Contratos por NIT/CC
          </button>
          <button type="button" className={`nav-btn ${tab === "competitors" ? "active" : ""}`} onClick={() => selectTab("competitors")}>
            <GitCompareArrows size={17} /> Competidores
          </button>
        </nav>

        <nav className="nav-section" aria-label="Operación y SaaS">
          <div className="nav-label">Operación & SaaS</div>
          <button type="button" className={`nav-btn ${tab === "monitor" ? "active" : ""}`} onClick={() => selectTab("monitor")}>
            <Bell size={17} /> Alertas & Planes SaaS
          </button>
          <button type="button" className={`nav-btn ${tab === "sources" ? "active" : ""}`} onClick={() => selectTab("sources")}>
            <Database size={17} /> Fuentes Oficiales CO
          </button>
          <button type="button" className={`nav-btn ${tab === "account" ? "active" : ""}`} onClick={() => selectTab("account")}>
            <UserCheck size={17} /> Administración
          </button>
        </nav>
      </aside>

      <main className="main" id="main-content">
        <Suspense fallback={<ModuleLoader />}>
          {tab === "dashboard" && <DashboardPage />}
          {tab === "market_discovery" && <MarketDiscoveryPage />}
          {tab === "market_explorer" && <MarketExplorerPage />}
          {tab === "opportunities" && <OpportunitiesPage />}
          {tab === "entity" && <EntityPage />}
          {tab === "profile360" && <Profile360Page />}
          {tab === "contracts" && <ContractsPage />}
          {tab === "competitors" && <CompetitorsPage />}
          {tab === "ai" && <AiPage />}
          {tab === "monitor" && <MonitorPage token={token} onGoToAccount={() => selectTab("account")} />}
        </Suspense>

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
                <div style={{ display: "flex", gap: 8, marginBottom: 16, flexWrap: "wrap" }}>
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
                      <label className="sr-only" htmlFor="reg-org">Nombre de la empresa</label>
                      <input id="reg-org" className="input" placeholder="Nombre de la empresa / organización" value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
                      <label className="sr-only" htmlFor="reg-nit">NIT</label>
                      <input id="reg-nit" className="input" placeholder="NIT (opcional)" value={taxId} onChange={(e) => setTaxId(e.target.value)} />
                      <label className="sr-only" htmlFor="reg-name">Nombre completo</label>
                      <input id="reg-name" className="input" placeholder="Nombre completo" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                    </>
                  )}
                  <label className="sr-only" htmlFor="auth-email">Correo corporativo</label>
                  <input id="auth-email" className="input" type="email" placeholder="Correo corporativo" value={email} onChange={(e) => setEmail(e.target.value)} required />
                  <label className="sr-only" htmlFor="auth-pass">Contraseña</label>
                  <input id="auth-pass" className="input" type="password" placeholder="Contraseña (mín. 8 caracteres)" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
                  <button type="submit" className="btn" disabled={submitting}>
                    {submitting ? "Procesando..." : authMode === "register" ? "Crear organización (Plan FREE)" : "Ingresar"}
                  </button>
                </form>
              </>
            )}
          </div>
        )}
      </main>

      {/* Mobile Bottom Navigation Bar (5 priority modules) */}
      <nav className="bottom-nav" aria-label="Navegación rápida móvil">
        <button type="button" className={`bottom-nav-btn ${tab === "dashboard" ? "active" : ""}`} onClick={() => selectTab("dashboard")}>
          <LayoutDashboard size={18} />
          <span>Dashboard</span>
        </button>
        <button type="button" className={`bottom-nav-btn ${tab === "market_discovery" ? "active" : ""}`} onClick={() => selectTab("market_discovery")}>
          <Compass size={18} />
          <span>Discovery</span>
        </button>
        <button type="button" className={`bottom-nav-btn ${tab === "contracts" ? "active" : ""}`} onClick={() => selectTab("contracts")}>
          <FileText size={18} />
          <span>Contratos</span>
        </button>
        <button type="button" className={`bottom-nav-btn ${tab === "opportunities" ? "active" : ""}`} onClick={() => selectTab("opportunities")}>
          <Radar size={18} />
          <span>Oportun.</span>
        </button>
        <button type="button" className={`bottom-nav-btn ${tab === "account" ? "active" : ""}`} onClick={() => selectTab("account")}>
          <UserCheck size={18} />
          <span>Cuenta</span>
        </button>
      </nav>
    </div>
  );
}
export default App;
