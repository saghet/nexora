const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ||
  "http://localhost:8000/api/v1";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  timestamp_utc: string;
  country_default: string;
  verified_sources_count: number;
}

export interface DatasetInfo {
  key: string;
  dataset_id: string;
  entity: string;
  name: string;
  update_frequency: string;
  module: string;
  endpoint: string;
}

export interface SourcesCatalogResponse {
  country: string;
  provider: string;
  total_datasets: number;
  datasets: DatasetInfo[];
}

export interface LiveCheckResponse {
  source: string;
  country: string;
  status: string;
  verified_datasets_count: number;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: string;
  organization: {
    id: string;
    name: string;
    slug: string;
    tax_id?: string | null;
    country_code: string;
  };
  subscription?: {
    plan_tier: string;
    status: string;
    monthly_query_limit: number;
    queries_used_this_month: number;
  } | null;
}

export interface ContractAddition {
  addition_id: string;
  contract_id: string;
  addition_type: string;
  description: string;
  registered_at?: string | null;
}

export interface ContractRecord {
  contract_id: string;
  reference?: string | null;
  process_id?: string | null;
  source_system: string;
  source_dataset: string;
  entity_name: string;
  entity_nit?: string | null;
  department?: string | null;
  municipality?: string | null;
  contractor_doc: string;
  contractor_name: string;
  status?: string | null;
  modality?: string | null;
  contract_type?: string | null;
  object_description?: string | null;
  contract_value_cop: string;
  paid_value_cop?: string | null;
  is_lte_200m_cop: boolean;
  signed_at?: string | null;
  signed_year?: number | null;
  days_added?: number | null;
  additions_count: number;
  additions: ContractAddition[];
  source_url?: string | null;
  fetched_at: string;
}

export interface BreakdownItem {
  label: string;
  count: number;
  total_value_cop: string;
}

export interface ContractSearchResponse {
  query_document_normalized: string;
  contractor_names_observed: string[];
  match_policy: string;
  summary: {
    total_contracts: number;
    total_value_cop: string;
    average_value_cop: string;
    lte_200m_count: number;
    lte_200m_value_cop: string;
    threshold_cop: string;
    distinct_entities_count: number;
    contracts_with_additions_count: number;
    total_additions_count: number;
    secop2_count: number;
    secop1_count: number;
  };
  by_entity: BreakdownItem[];
  by_modality: BreakdownItem[];
  by_year: BreakdownItem[];
  by_status: BreakdownItem[];
  available_filters: {
    years: number[];
    modalities: string[];
    statuses: string[];
    departments: string[];
  };
  sources: {
    dataset_id: string;
    name: string;
    status: string;
    error?: string | null;
    records_fetched: number;
    fetched_at: string;
  }[];
  contracts: ContractRecord[];
}

export interface ContractSearchParams {
  document: string;
  lte_200m_only?: boolean;
  max_value_cop?: string;
  source_system?: "ALL" | "SECOP_II" | "SECOP_I";
  year?: string;
  modality?: string;
  status?: string;
  department?: string;
}

function buildContractQueryString(params: ContractSearchParams, extra?: Record<string, string>): string {
  const qs = new URLSearchParams();
  qs.set("document", params.document);
  if (params.lte_200m_only) qs.set("lte_200m_only", "true");
  if (params.max_value_cop) qs.set("max_value_cop", params.max_value_cop);
  if (params.source_system && params.source_system !== "ALL") qs.set("source_system", params.source_system);
  if (params.year) qs.set("year", params.year);
  if (params.modality) qs.set("modality", params.modality);
  if (params.status) qs.set("status", params.status);
  if (params.department) qs.set("department", params.department);
  if (extra) {
    Object.entries(extra).forEach(([k, v]) => qs.set(k, v));
  }
  return qs.toString();
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // keep default status text
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export interface ProfileResolveResponse {
  mode: "DOCUMENT" | "NOMINAL_CANDIDATES";
  document_normalized?: string;
  query?: string;
  match_policy: string;
  warning?: string;
  candidates: {
    document_normalized: string;
    name: string;
    doc_type: string;
    location: string;
    status: string;
    source: string;
    match_classification: string;
  }[];
}

export interface Profile360Response {
  generated_at_utc: string;
  match_policy: string;
  identification: {
    document_normalized: string;
    primary_name: string;
    person_type: string;
    observed_names: string[];
    sources_consulted: {
      name: string;
      dataset_id: string;
      status: string;
      records: number;
      fetched_at: string;
    }[];
  };
  business_info: {
    evidence_status: string;
    rues_registry?: {
      razon_social?: string;
      camara_comercio?: string;
      matricula?: string;
      estado_matricula?: string;
      ultimo_ano_renovado?: string;
      ciiu_principal?: string;
      tipo_sociedad?: string;
      organizacion_juridica?: string;
      inscripcion_rup?: string;
      fecha_actualizacion?: string;
      source_dataset: string;
    } | null;
    secop_supplier?: {
      codigo_secop?: string;
      nombre?: string;
      esta_activa?: string;
      tipo_empresa?: string;
      es_pyme?: string;
      categoria_principal?: string;
      departamento?: string;
      municipio?: string;
      sitio_web?: string;
      source_dataset: string;
    } | null;
    supersociedades_financials: {
      ano_corte: string;
      supervisor?: string;
      macrosector?: string;
      ciiu?: string;
      ingresos_operacionales_raw?: string;
      ganancia_perdida_raw?: string;
      total_activos_raw?: string;
      total_pasivos_raw?: string;
      total_patrimonio_raw?: string;
      source_dataset: string;
    }[];
  };
  contract_history: {
    summary: ContractSearchResponse["summary"];
    by_entity: BreakdownItem[];
    by_year: BreakdownItem[];
    by_modality: BreakdownItem[];
    recent_contracts: ContractRecord[];
  };
  verifications: {
    checked_at_utc: string;
    secop2_fines: {
      source: string;
      status: string;
      count: number;
      records: Record<string, string | null>[];
      legal_note: string;
    };
    pgn_siri_open: {
      source: string;
      status: string;
      count: number;
      records: Record<string, string | null>[];
      legal_note: string;
    };
    dafp_pep: {
      source: string;
      status: string;
      count: number;
      records: {
        nombre?: string;
        cargo?: string;
        entidad?: string;
        fecha_vinculacion?: string;
        fecha_desvinculacion?: string;
        enlace_sigep?: string | null;
      }[];
      legal_note: string;
    };
    official_manual_portals: {
      source_name: string;
      status: string;
      reason: string;
      official_url: string;
    }[];
  };
  opportunities: {
    status: string;
    related_open_processes: {
      process_id: string;
      entity_name: string;
      department?: string;
      municipality?: string;
      title: string;
      phase?: string;
      status?: string;
      modality?: string;
      base_price_cop: string;
      published_at?: string | null;
      source_url?: string | null;
    }[];
    source_dataset: string;
  };
  analysis: {
    engine_mode: string;
    top_entity_concentration_pct: number;
    highlights: { finding: string; source_ref: string }[];
    ai_summary_status: string;
  };
}

export interface DepartmentItem {
  code: string;
  name: string;
}

export interface ProcessOpportunity {
  process_id: string;
  reference?: string | null;
  entity_name: string;
  entity_nit?: string | null;
  department?: string | null;
  municipality?: string | null;
  title: string;
  description: string;
  phase?: string | null;
  status?: string | null;
  open_status?: string | null;
  modality?: string | null;
  unspsc_code?: string | null;
  base_price_cop: string;
  is_lte_200m_cop: boolean;
  published_at?: string | null;
  source_url?: string | null;
}

export interface ProcessOpportunitiesResponse {
  source: { dataset_id: string; name: string; fetched_at: string; records_fetched: number };
  summary: {
    total_opportunities: number;
    total_budget_cop: string;
    lte_200m_count: number;
    distinct_buyers_count: number;
  };
  by_entity: BreakdownItem[];
  by_department: BreakdownItem[];
  by_modality: BreakdownItem[];
  items: ProcessOpportunity[];
}

export interface PaaOpportunity {
  paa_id: string;
  fiscal_year?: string | null;
  entity_name: string;
  entity_nit?: string | null;
  description: string;
  modality?: string | null;
  unspsc_codes?: string | null;
  expected_value_cop: string;
  is_lte_200m_cop: boolean;
  expected_start_date?: string | null;
  duration?: string | null;
  source_url?: string | null;
}

export interface PaaOpportunitiesResponse {
  source: { dataset_id: string; name: string; fetched_at: string; records_fetched: number };
  summary: {
    total_opportunities: number;
    total_expected_value_cop: string;
    lte_200m_count: number;
    distinct_buyers_count: number;
  };
  by_entity: BreakdownItem[];
  by_modality: BreakdownItem[];
  items: PaaOpportunity[];
}

export interface PublicEntitySummary {
  entity_nit: string;
  name: string;
  order?: string | null;
  sector?: string | null;
  department?: string | null;
  municipality?: string | null;
  representative_name?: string | null;
  representative_role?: string | null;
  status?: string | null;
}

export interface EntityAnalysisResponse {
  generated_at_utc: string;
  entity: {
    nit_normalized: string;
    name: string;
    order?: string | null;
    sector?: string | null;
    legal_nature?: string | null;
    department?: string | null;
    municipality?: string | null;
    representative_name?: string | null;
    representative_role?: string | null;
    website?: string | null;
  };
  summary: {
    total_contracts_sampled: number;
    total_value_cop: string;
    lte_200m_count: number;
    distinct_suppliers_count: number;
    projected_paa_items_count: number;
  };
  top_suppliers: BreakdownItem[];
  by_modality: BreakdownItem[];
  by_year: BreakdownItem[];
  projected_paa: PaaOpportunity[];
  recent_contracts: ContractRecord[];
  sources: string[];
}

export interface CompetitorItem {
  document_normalized: string;
  name: string;
  summary: ContractSearchResponse["summary"];
  top_entities: BreakdownItem[];
  top_modalities: BreakdownItem[];
  by_year: BreakdownItem[];
  top_sectors: string[];
}

export interface CompetitorsCompareResponse {
  generated_at_utc: string;
  match_policy: string;
  compared_count: number;
  competitors: CompetitorItem[];
  shared_entities_count: number;
  shared_entities: {
    entity_name: string;
    competitors_present: number;
    total_combined_value_cop: string;
    breakdown: Record<string, { count: number; total_value_cop: string }>;
  }[];
}

export interface AiProviderInfo {
  id: "deterministic" | "ollama" | "deepseek" | "openai" | "gemini";
  label: string;
  type: string;
  configured: boolean;
  default_model: string;
  description: string;
}

export interface AiAnalyzeResponse {
  generated_at_utc: string;
  document_normalized: string;
  subject_name: string;
  provider_used: string;
  model_used: string;
  task_type: string;
  analysis_markdown: string;
  sector_classification: {
    sector: string;
    count: number;
    total_value_cop: string;
    sample_contract_ids: string[];
  }[];
  citation_audit: {
    verified_citations: string[];
    unverified_citations: string[];
  };
  evidence_catalog: {
    id: string;
    source: string;
    dataset_id: string;
    status: string;
    fact: string;
  }[];
}

export interface DashboardOverviewResponse {
  generated_at_utc: string;
  filters: {
    year: number;
    department: string;
    lte_200m_only: boolean;
  };
  kpis: {
    total_contracts: number;
    total_value_cop: string;
    lte_200m_contracts: number;
    lte_200m_value_cop: string;
    open_processes_count: number;
    open_processes_budget_cop: string;
    verified_official_sources: number;
  };
  charts: {
    contracts_by_month: BreakdownItem[];
    top_entities: BreakdownItem[];
    by_department: BreakdownItem[];
    by_modality: BreakdownItem[];
    by_sector: BreakdownItem[];
    opportunities_by_month: BreakdownItem[];
  };
  sources: string[];
}

export interface WatchlistItem {
  id: string;
  target_type: "CONTRACTOR" | "ENTITY" | "KEYWORD";
  target_identifier: string;
  label: string;
  notify_email: boolean;
  last_checked_at?: string | null;
  created_at: string;
}

export interface WatchlistCheckResult {
  watchlist_id: string;
  label: string;
  target_type: string;
  target_identifier: string;
  checked_at_utc: string;
  matches_found: number;
  latest_records: {
    id: string;
    date?: string | null;
    entity?: string | null;
    value_cop: string;
    status?: string | null;
  }[];
}

export interface SaasPlanInfo {
  tier: string;
  monthly_queries: number;
  max_users: number;
  max_watchlists: number;
  api_enabled: boolean;
}

export interface MarketNiche {
  niche_name: string;
  category: string;
  contracts_count: number;
  total_value_cop: string;
  average_value_cop: string;
  median_value_cop: string;
  buyers_count: number;
  repeat_buyers_count: number;
  suppliers_count: number;
  hhi: number;
  top3_supplier_share_pct: number;
  departments_count: number;
  municipalities_count: number;
  departments_sample: string[];
  observable_competition_level: string;
  demand_trend: string;
  opportunity_index: number;
  score_breakdown: Record<string, number>;
  justification_reasons: string[];
  risks_and_limitations: string[];
  top_buyers: { entity_name: string; count: number; total_value_cop: string }[];
  identified_suppliers: { document: string; name: string; count: number; total_value_cop: string }[];
  sample_official_links: {
    contract_id: string;
    entity_name: string;
    value_cop: string;
    object_preview: string;
    url?: string | null;
  }[];
}

export interface MarketAnalytics {
  kpis: {
    total_contracts_analyzed: number;
    total_value_cop: string;
    distinct_buyers: number;
    distinct_suppliers: number;
  };
  value_ranges: BreakdownItem[];
  by_category: BreakdownItem[];
  by_department: BreakdownItem[];
  by_municipality: BreakdownItem[];
  top_buyers: BreakdownItem[];
  top_suppliers: BreakdownItem[];
  by_modality: BreakdownItem[];
  concentration_by_category: {
    category: string;
    contracts: number;
    suppliers_count: number;
    buyers_count: number;
    contracts_per_supplier: number;
    total_value_cop: string;
  }[];
}

export interface MarketDiscoveryResponse {
  meta: { data_origin: string; last_sync_at?: string | null; note: string };
  filters: Record<string, string | number>;
  analytics: MarketAnalytics;
  discovery: {
    methodology: { weights: Record<string, number>; formula: string; disclaimer: string };
    niches_count: number;
    niches: MarketNiche[];
  };
}

export interface MarketExplorerResponse {
  meta: { data_origin: string; last_sync_at?: string | null; note: string };
  total_matched: number;
  analytics: MarketAnalytics;
  contracts: {
    id: string;
    contract_id: string;
    entity_name: string;
    department: string;
    municipality: string;
    contractor_doc: string;
    contractor_name: string;
    modality: string;
    status: string;
    unspsc_code?: string | null;
    object_description: string;
    market_category: string;
    recurrent_need_cluster: string;
    classification_method: string;
    contract_value_cop: string;
    signed_at?: string | null;
    source_url?: string | null;
  }[];
}

export interface MarketQuestionResponse {
  generated_at_utc: string;
  question: string;
  provider_used: string;
  model_used: string;
  data_meta: { data_origin: string; last_sync_at?: string | null; note: string };
  answer_markdown: string;
  citation_audit: { verified_citations: string[]; unverified_citations: string[] };
  evidence_catalog: { id: string; source: string; fact: string }[];
}

export const nexoraApi = {
  getHealth: () => request<HealthResponse>("/health"),
  getSourcesCatalog: () => request<SourcesCatalogResponse>("/sources/catalog"),
  runLiveCheck: () => request<LiveCheckResponse>("/sources/live-check"),
  getMarketDiscovery: (params: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ""));
    return request<MarketDiscoveryResponse>(`/market/discovery?${qs.toString()}`);
  },
  getMarketExplorer: (params: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ""));
    return request<MarketExplorerResponse>(`/market/explorer?${qs.toString()}`);
  },
  getMarketExportUrl: (params: Record<string, string>, format: "xlsx" | "csv") => {
    const qs = new URLSearchParams({ ...Object.fromEntries(Object.entries(params).filter(([, v]) => v !== "")), format });
    return `${API_BASE}/market/export?${qs.toString()}`;
  },
  triggerMarketSync: (body: { year: number; max_value_cop: number; department?: string; max_records: number }) =>
    request<{ status: string; records_fetched: number; records_inserted: number; records_skipped_duplicates: number }>(
      "/market/sync",
      { method: "POST", body: JSON.stringify(body) }
    ),
  askMarketAi: (body: {
    question: string;
    year: number;
    max_value_cop: number;
    department?: string;
    provider: "deterministic" | "ollama" | "deepseek" | "openai" | "gemini";
  }) =>
    request<MarketQuestionResponse>("/ai/market-question", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  searchContracts: (params: ContractSearchParams) =>
    request<ContractSearchResponse>(`/contracts/search?${buildContractQueryString(params)}`),
  getContractExportUrl: (params: ContractSearchParams, format: "csv" | "xlsx") =>
    `${API_BASE}/contracts/export?${buildContractQueryString(params, { format })}`,
  resolveProfile360: (query: string) =>
    request<ProfileResolveResponse>(`/profile360/resolve?query=${encodeURIComponent(query)}`),
  getProfile360ByDocument: (document: string) =>
    request<Profile360Response>(`/profile360/by-document/${encodeURIComponent(document)}`),
  getProfile360PdfUrl: (document: string) =>
    `${API_BASE}/profile360/by-document/${encodeURIComponent(document)}/export-pdf`,
  getDashboardOverview: (params: { year: number; department?: string; lte_200m_only?: boolean }) => {
    const qs = new URLSearchParams({ year: String(params.year) });
    if (params.department) qs.set("department", params.department);
    if (params.lte_200m_only) qs.set("lte_200m_only", "true");
    return request<DashboardOverviewResponse>(`/dashboard/overview?${qs.toString()}`);
  },
  getSaasPlans: () => request<{ billing_status: string; plans: SaasPlanInfo[] }>("/auth/plans"),
  getWatchlists: (token: string) =>
    request<{ count: number; max_watchlists: number; watchlists: WatchlistItem[] }>("/monitor/watchlists", {
      headers: { Authorization: `Bearer ${token}` },
    }),
  createWatchlist: (
    token: string,
    body: { target_type: "CONTRACTOR" | "ENTITY" | "KEYWORD"; target_identifier: string; label: string; notify_email: boolean }
  ) =>
    request<WatchlistItem>("/monitor/watchlists", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(body),
    }),
  deleteWatchlist: (token: string, id: string) =>
    fetch(`${API_BASE}/monitor/watchlists/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    }),
  checkWatchlistNow: (token: string, id: string) =>
    request<WatchlistCheckResult>(`/monitor/watchlists/${id}/check`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    }),
  getDepartments: () => request<{ departments: DepartmentItem[] }>("/opportunities/departments"),
  searchOpportunitiesProcesses: (params: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ""));
    return request<ProcessOpportunitiesResponse>(`/opportunities/processes?${qs.toString()}`);
  },
  searchOpportunitiesPaa: (params: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ""));
    return request<PaaOpportunitiesResponse>(`/opportunities/paa?${qs.toString()}`);
  },
  searchPublicEntities: (query: string) =>
    request<{ count: number; entities: PublicEntitySummary[] }>(
      `/entities/search?query=${encodeURIComponent(query)}`
    ),
  getEntityAnalysis: (nit: string) =>
    request<EntityAnalysisResponse>(`/entities/${encodeURIComponent(nit)}/analysis`),
  compareCompetitors: (documents: string[]) =>
    request<CompetitorsCompareResponse>("/competitors/compare", {
      method: "POST",
      body: JSON.stringify({ documents }),
    }),
  getAiProviders: () => request<{ providers: AiProviderInfo[] }>("/ai/providers"),
  runAiAnalysis: (body: {
    document: string;
    task_type: "executive_summary" | "object_classification" | "trends_and_risks" | "qa";
    provider: "deterministic" | "ollama" | "deepseek" | "openai" | "gemini";
    question?: string;
  }) =>
    request<AiAnalyzeResponse>("/ai/analyze", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  register: (body: {
    organization_name: string;
    tax_id?: string;
    full_name: string;
    email: string;
    password: string;
  }) =>
    request<{ access_token: string; expires_in_minutes: number }>(
      "/auth/register",
      { method: "POST", body: JSON.stringify(body) }
    ),
  login: (body: { email: string; password: string }) =>
    request<{ access_token: string; expires_in_minutes: number }>(
      "/auth/login",
      { method: "POST", body: JSON.stringify(body) }
    ),
  getMe: (token: string) =>
    request<UserProfile>("/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    }),
};
