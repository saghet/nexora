import { FormEvent, useState } from "react";
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Download,
  ExternalLink,
  FileSearch,
  Radar,
  Search,
  ShieldAlert,
} from "lucide-react";
import {
  Profile360Response,
  ProfileResolveResponse,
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

function StatusBadge({ status }: { status: string }) {
  if (status === "CONFIRMED_OFFICIAL") {
    return <span className="badge badge-ok">CONFIRMADO OFICIAL</span>;
  }
  if (status === "OPEN_DATA_COINCIDENCE") {
    return (
      <span className="badge" style={{ background: "rgba(230, 154, 50, 0.16)", color: "#B45309" }}>
        COINCIDENCIA DATOS ABIERTOS
      </span>
    );
  }
  if (status === "NO_RECORDS_FOUND") {
    return <span className="badge badge-info">SIN REGISTROS EN FUENTE</span>;
  }
  return <span className="badge badge-muted">{status}</span>;
}

export function Profile360Page() {
  const [queryInput, setQueryInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nominalResult, setNominalResult] = useState<ProfileResolveResponse | null>(null);
  const [profile, setProfile] = useState<Profile360Response | null>(null);

  const loadByDocument = async (doc: string) => {
    setLoading(true);
    setError(null);
    setNominalResult(null);
    try {
      const data = await nexoraApi.getProfile360ByDocument(doc);
      setProfile(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const q = queryInput.trim();
    if (q.length < 3) {
      setError("Ingresa al menos 3 caracteres (Cédula, NIT, Razón Social o Nombre).");
      return;
    }
    setLoading(true);
    setError(null);
    setProfile(null);
    setNominalResult(null);
    try {
      const resolved = await nexoraApi.resolveProfile360(q);
      if (resolved.mode === "DOCUMENT" && resolved.document_normalized) {
        await loadByDocument(resolved.document_normalized);
      } else {
        setNominalResult(resolved);
        setLoading(false);
      }
    } catch (err) {
      setError((err as Error).message);
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="header">
        <div>
          <h2>NEXORA PROFILE 360 — Inteligencia Consolidada</h2>
          <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
            Consolida identificación, RUES abierto, Supersociedades, SECOP I/II, adiciones, multas, SIRI abierto, PEP y oportunidades relacionadas con trazabilidad oficial.
          </p>
        </div>
      </div>

      <form className="card" onSubmit={handleSubmit} style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <input
            className="input"
            style={{ flex: "1 1 320px" }}
            placeholder="Cédula, NIT, Razón Social o Nombre (ej. 899999068 o ECOPETROL)"
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            required
          />
          <button type="submit" className="btn" disabled={loading}>
            <Search size={16} /> {loading ? "Consolidando fuentes..." : "Consultar Perfil 360"}
          </button>
        </div>
      </form>

      {error && <div className="error-box">{error}</div>}

      {nominalResult && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, color: "#B45309", marginBottom: 8 }}>
            <AlertTriangle size={18} />
            <strong>Candidatos Nominales — Coincidencia NO Confirmada</strong>
          </div>
          <p style={{ color: "var(--muted)", fontSize: "0.86rem", marginBottom: 14 }}>
            {nominalResult.warning}
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Identificación</th>
                  <th>Nombre / Razón Social</th>
                  <th>Tipo / Ubicación</th>
                  <th>Fuente</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {nominalResult.candidates.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ color: "var(--muted)", textAlign: "center", padding: 20 }}>
                      No se encontraron coincidencias nominales en RUES ni SECOP II Proveedores.
                    </td>
                  </tr>
                ) : (
                  nominalResult.candidates.map((c) => (
                    <tr key={`${c.source}-${c.document_normalized}`}>
                      <td><code>{c.document_normalized}</code></td>
                      <td style={{ fontWeight: 600 }}>{c.name}</td>
                      <td>{c.doc_type} · {c.location}</td>
                      <td><span className="badge badge-muted">{c.source}</span></td>
                      <td>
                        <button
                          type="button"
                          className="btn"
                          style={{ padding: "5px 10px", fontSize: "0.8rem" }}
                          onClick={() => loadByDocument(c.document_normalized)}
                        >
                          Abrir Perfil 360
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {profile && (
        <div style={{ display: "grid", gap: 18 }}>
          {/* 1. IDENTIFICACIÓN */}
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
              <div>
                <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                  <span className="badge badge-ok">IDENTIFICACIÓN EXACTA NORMALIZADA</span>
                  <span className="badge badge-info">{profile.identification.person_type}</span>
                </div>
                <h2 style={{ marginTop: 8 }}>{profile.identification.primary_name}</h2>
                <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
                  Documento: <code>{profile.identification.document_normalized}</code> · Consultado UTC:{" "}
                  {profile.generated_at_utc.slice(0, 19).replace("T", " ")}
                </p>
              </div>
              <div>
                <a
                  className="btn"
                  href={nexoraApi.getProfile360PdfUrl(profile.identification.document_normalized)}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Download size={16} /> Descargar Informe PDF
                </a>
              </div>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 12 }}>
              {profile.identification.sources_consulted.map((s) => (
                <span key={`${s.dataset_id}-${s.name}`} className="badge badge-muted">
                  {s.name} ({s.dataset_id}): {s.records}
                </span>
              ))}
            </div>
          </section>

          {/* 2. INFORMACIÓN EMPRESARIAL */}
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Building2 size={18} color="var(--accent)" />
                <strong>2. Información Empresarial y Registral</strong>
              </div>
              <StatusBadge status={profile.business_info.evidence_status} />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 14 }}>
              <div style={{ background: "var(--bg)", padding: 14, borderRadius: 8, border: "1px solid var(--border)" }}>
                <h4 style={{ fontSize: "0.85rem", color: "var(--accent)", marginBottom: 8 }}>
                  RUES Abierto (`c82u-588k`)
                </h4>
                {profile.business_info.rues_registry ? (
                  <div style={{ fontSize: "0.84rem", display: "grid", gap: 4 }}>
                    <div><strong>Cámara:</strong> {profile.business_info.rues_registry.camara_comercio}</div>
                    <div><strong>Matrícula:</strong> {profile.business_info.rues_registry.matricula} ({profile.business_info.rues_registry.estado_matricula})</div>
                    <div><strong>Último año renovado:</strong> {profile.business_info.rues_registry.ultimo_ano_renovado}</div>
                    <div><strong>CIIU Principal:</strong> {profile.business_info.rues_registry.ciiu_principal}</div>
                    <div><strong>Tipo Sociedad:</strong> {profile.business_info.rues_registry.tipo_sociedad || "N/D"}</div>
                    <div><strong>Inscripción RUP:</strong> {profile.business_info.rues_registry.inscripcion_rup}</div>
                  </div>
                ) : (
                  <p style={{ color: "var(--muted)", fontSize: "0.84rem" }}>No disponible en extracto abierto RUES.</p>
                )}
              </div>

              <div style={{ background: "var(--bg)", padding: 14, borderRadius: 8, border: "1px solid var(--border)" }}>
                <h4 style={{ fontSize: "0.85rem", color: "var(--accent)", marginBottom: 8 }}>
                  Proveedor SECOP II (`qmzu-gj57`)
                </h4>
                {profile.business_info.secop_supplier ? (
                  <div style={{ fontSize: "0.84rem", display: "grid", gap: 4 }}>
                    <div><strong>Código SECOP:</strong> {profile.business_info.secop_supplier.codigo_secop}</div>
                    <div><strong>Estado:</strong> {profile.business_info.secop_supplier.esta_activa} · PYME: {profile.business_info.secop_supplier.es_pyme}</div>
                    <div><strong>Tipo:</strong> {profile.business_info.secop_supplier.tipo_empresa}</div>
                    <div><strong>Ubicación:</strong> {profile.business_info.secop_supplier.departamento} · {profile.business_info.secop_supplier.municipio}</div>
                    <div><strong>Categoría:</strong> {profile.business_info.secop_supplier.categoria_principal || "N/D"}</div>
                  </div>
                ) : (
                  <p style={{ color: "var(--muted)", fontSize: "0.84rem" }}>No registrado en SECOP II Proveedores.</p>
                )}
              </div>
            </div>

            {profile.business_info.supersociedades_financials.length > 0 && (
              <div className="table-wrap" style={{ marginTop: 14 }}>
                <strong style={{ fontSize: "0.84rem" }}>Información Financiera Supersociedades (`6cat-2gcs`)</strong>
                <table>
                  <thead>
                    <tr>
                      <th>Año Corte</th>
                      <th>Macrosector</th>
                      <th>Ingresos Op.</th>
                      <th>Ganancia/Pérdida</th>
                      <th>Activos</th>
                      <th>Patrimonio</th>
                    </tr>
                  </thead>
                  <tbody>
                    {profile.business_info.supersociedades_financials.map((f, idx) => (
                      <tr key={`${f.ano_corte}-${idx}`}>
                        <td>{f.ano_corte}</td>
                        <td>{f.macrosector || "N/D"}</td>
                        <td>{f.ingresos_operacionales_raw}</td>
                        <td>{f.ganancia_perdida_raw}</td>
                        <td>{f.total_activos_raw}</td>
                        <td>{f.total_patrimonio_raw}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* 3. HISTORIAL CONTRACTUAL */}
          <section className="card">
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
              <FileSearch size={18} color="var(--accent)" />
              <strong>3. Historial Contractual (SECOP II + SECOP I)</strong>
            </div>
            <div className="grid-cards" style={{ marginBottom: 12 }}>
              <div className="card" style={{ background: "var(--bg)" }}>
                <h3>Total Contratos</h3>
                <div className="metric">{profile.contract_history.summary.total_contracts}</div>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <h3>Valor Acumulado</h3>
                <div className="metric" style={{ fontSize: "1.15rem", color: "var(--success)" }}>
                  {formatCOP(profile.contract_history.summary.total_value_cop)}
                </div>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <h3>Contratos ≤ $200M</h3>
                <div className="metric" style={{ color: "var(--accent)" }}>
                  {profile.contract_history.summary.lte_200m_count}
                </div>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <h3>Entidades / Adiciones</h3>
                <div className="metric" style={{ fontSize: "1.2rem" }}>
                  {profile.contract_history.summary.distinct_entities_count} ent. · {profile.contract_history.summary.total_additions_count} adic.
                </div>
              </div>
            </div>
            {profile.contract_history.recent_contracts.length > 0 ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Fecha</th>
                      <th>Entidad</th>
                      <th>Modalidad</th>
                      <th>Valor (COP)</th>
                      <th>Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {profile.contract_history.recent_contracts.slice(0, 8).map((c) => (
                      <tr key={`${c.source_dataset}-${c.contract_id}`}>
                        <td>{c.signed_at || "N/D"}</td>
                        <td>{c.entity_name}</td>
                        <td>{c.modality || "N/D"}</td>
                        <td style={{ fontWeight: 600 }}>{formatCOP(c.contract_value_cop)}</td>
                        <td>{c.status || "N/D"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: "var(--muted)", fontSize: "0.86rem" }}>Sin contratos registrados en SECOP I/II.</p>
            )}
          </section>

          {/* 4. VERIFICACIONES */}
          <section className="card">
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
              <ShieldAlert size={18} color="#B45309" />
              <strong>4. Verificaciones en Fuentes Oficiales (Cumplimiento Ley 1581)</strong>
            </div>

            <div style={{ display: "grid", gap: 12 }}>
              <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <strong>{profile.verifications.pgn_siri_open.source}</strong>
                  <StatusBadge status={profile.verifications.pgn_siri_open.status} />
                </div>
                <p style={{ color: "var(--muted)", fontSize: "0.8rem", marginTop: 4 }}>
                  {profile.verifications.pgn_siri_open.legal_note}
                </p>
                <p style={{ fontSize: "0.85rem", marginTop: 6 }}>
                  Coincidencias encontradas: <strong>{profile.verifications.pgn_siri_open.count}</strong>
                </p>
              </div>

              <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <strong>{profile.verifications.secop2_fines.source}</strong>
                  <StatusBadge status={profile.verifications.secop2_fines.status} />
                </div>
                <p style={{ color: "var(--muted)", fontSize: "0.8rem", marginTop: 4 }}>
                  {profile.verifications.secop2_fines.legal_note}
                </p>
                <p style={{ fontSize: "0.85rem", marginTop: 6 }}>
                  Registros encontrados: <strong>{profile.verifications.secop2_fines.count}</strong>
                </p>
              </div>

              <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <strong>{profile.verifications.dafp_pep.source}</strong>
                  <StatusBadge status={profile.verifications.dafp_pep.status} />
                </div>
                {profile.verifications.dafp_pep.records.length > 0 ? (
                  <ul style={{ marginTop: 8, paddingLeft: 18, fontSize: "0.84rem" }}>
                    {profile.verifications.dafp_pep.records.map((p, idx) => (
                      <li key={idx}>
                        <strong>{p.cargo}</strong> en {p.entidad} (Vinculación: {p.fecha_vinculacion})
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p style={{ fontSize: "0.84rem", marginTop: 6 }}>Sin registros en listado oficial PEP.</p>
                )}
              </div>

              <div>
                <strong style={{ fontSize: "0.85rem" }}>Portales Oficiales con Validación Directa (CAPTCHA / Certificado Legal)</strong>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 10, marginTop: 8 }}>
                  {profile.verifications.official_manual_portals.map((portal) => (
                    <div key={portal.source_name} style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--border)" }}>
                      <div style={{ fontWeight: 600, fontSize: "0.84rem" }}>{portal.source_name}</div>
                      <p style={{ color: "var(--muted)", fontSize: "0.78rem", margin: "6px 0 8px" }}>{portal.reason}</p>
                      <a
                        href={portal.official_url}
                        target="_blank"
                        rel="noreferrer"
                        style={{ color: "var(--accent)", fontSize: "0.8rem", display: "inline-flex", alignItems: "center", gap: 4 }}
                      >
                        Abrir sede oficial <ExternalLink size={13} />
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* 5. OPORTUNIDADES RELACIONADAS */}
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Radar size={18} color="var(--success)" />
                <strong>5. Oportunidades Abiertas en Entidades Relacionadas (`p6dx-8zbt`)</strong>
              </div>
              <StatusBadge status={profile.opportunities.status} />
            </div>
            {profile.opportunities.related_open_processes.length > 0 ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Publicado</th>
                      <th>Entidad</th>
                      <th>Proceso</th>
                      <th>Precio Base</th>
                      <th>Enlace</th>
                    </tr>
                  </thead>
                  <tbody>
                    {profile.opportunities.related_open_processes.map((op) => (
                      <tr key={op.process_id}>
                        <td>{op.published_at || "N/D"}</td>
                        <td>{op.entity_name}</td>
                        <td>{op.title}</td>
                        <td style={{ fontWeight: 600 }}>{formatCOP(op.base_price_cop)}</td>
                        <td>
                          {op.source_url && (
                            <a href={op.source_url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)" }}>
                              SECOP <ExternalLink size={12} />
                            </a>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p style={{ color: "var(--muted)", fontSize: "0.85rem" }}>
                No se detectaron procesos abiertos recientes en las entidades donde este documento registra historial.
              </p>
            )}
          </section>

          {/* 6. ANÁLISIS DETERMINÍSTICO */}
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <CheckCircle2 size={18} color="var(--success)" />
                <strong>6. Análisis Determinístico con Trazabilidad</strong>
              </div>
              <span className="badge badge-muted">{profile.analysis.ai_summary_status}</span>
            </div>
            <ul style={{ paddingLeft: 18, display: "grid", gap: 8, fontSize: "0.88rem" }}>
              {profile.analysis.highlights.map((h, i) => (
                <li key={i}>
                  {h.finding} <span className="badge badge-muted" style={{ marginLeft: 6 }}>{h.source_ref}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
