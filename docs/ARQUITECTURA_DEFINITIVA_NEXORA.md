# NEXORA — BUSINESS INTELLIGENCE PLATFORM
## Arquitectura Definitiva del Sistema (Multi-País, Multi-Tenant SaaS)

**Eslogan:** *Inteligencia que conecta oportunidades.*  
**Estado:** Diseño Arquitectónico Definitivo (Cierre de Fase 1 / Base para Fase 2)

---

## 1. Principios Arquitectónicos

1. **Desacoplamiento por Conectores (`Connector Plugin Pattern`)**: Cada país (`CO`, futuro `CL`, `MX`, `PE`) y cada fuente oficial (`secop2_contracts`, `secop_integrated`, `rues_open`, `supersociedades_fin`, `dafp_pep`, `pgn_siri_open`) implementa una interfaz estándar `SourceConnector`. Agregar un nuevo país o entidad no altera el núcleo del sistema.
2. **Determinismo antes que IA**: Toda búsqueda por cédula/NIT, cálculo de valores, filtro `<= $200.000.000 COP`, conteo de adiciones y cruce de fuentes es **100% determinístico en SQL/Python**. La IA (`NEXORA AI`) opera únicamente sobre registros ya recuperados y normalizados, citando obligatoriamente el `record_id` y `source_url` de cada afirmación.
3. **Integridad de Identidad (Cero Falsos Positivos por Homonimia)**: Las uniones en `NEXORA PROFILE 360` se realizan estrictamente por **identificación normalizada** (`id_type` + `normalized_doc_number`). Las coincidencias únicamente por nombre/razón social se muestran en una sección separada marcada como `"Posible coincidencia nominal — No confirmada"`.
4. **Multi-Tenancy Estricto y Privacidad por Diseño (Ley 1581 de 2012)**: Aislamiento lógico por `organization_id` (con soporte para Row-Level Security en PostgreSQL), auditoría inmutable de consultas, exclusión de campos innecesarios (ej. cuentas bancarias de contratistas en SECOP II) y TTL controlado para consultas de verificación.
5. **Dualidad Local-Cloud**: 100% ejecutable en local mediante `Docker Compose` (`frontend`, `api`, `worker`, `postgres`, `redis`, `ollama` opcional) y desplegable sin cambios de código a **Cloudflare Pages + Google Cloud Run + Neon/Supabase**.

---

## 2. Diagrama de Arquitectura General

```mermaid
flowchart TB
    subgraph Client["Capa Cliente (Web Responsive)"]
        UI["React + TypeScript + Vite<br/>Apache ECharts + Tailwind"]
    end

    subgraph Edge["Capa Edge (Cloudflare)"]
        CFP["Cloudflare Pages<br/>Frontend Estático"]
        CFW["Cloudflare Workers<br/>Rate Limiting / Edge Cache / Proxy Ligero"]
    end

    subgraph Core["Capa Backend (Google Cloud Run / Docker)"]
        API["FastAPI (Python 3.12)<br/>Auth JWT + RBAC + Multi-Tenant"]
        MODS["Módulos de Dominio<br/>Contracts | Profile 360 | Opportunities | Business<br/>Verify | Public Profile | Entity | Competitors | Monitor"]
        AI["NEXORA AI Engine<br/>Router Multi-Proveedor (Ollama / DeepSeek / OpenAI / Gemini)<br/>Grounding & Citation Validator"]
        CONN["Connector Registry (País: CO)<br/>SODA Client (X-App-Token + Retry + Circuit Breaker)"]
    end

    subgraph Async["Procesamiento Asíncrono"]
        WRK["Workers Python (ARQ / Celery / Cloud Run Jobs)<br/>ETL Incremental + Alertas + Exportación PDF/Excel"]
        Q["Redis / Valkey<br/>Colas + Caché de Consultas"]
    end

    subgraph Data["Persistencia (PostgreSQL 16 — Neon / Supabase)"]
        PG["PostgreSQL<br/>Schemas: core_saas | catalog | procurement | corporate | verify | audit"]
    end

    subgraph Sources["Fuentes Oficiales Colombia (Verificadas)"]
        SODA["datos.gov.co (Socrata SODA API)<br/>SECOP I/II/Integrado, PAA, TVEC, RUES,<br/>Supersociedades, DAFP, PGN SIRI, DANE"]
        LINKS["Portales Oficiales (Enlace Asistido)<br/>WebCert PGN | SIBOR CGR | RUES | SIIS"]
    end

    UI --> CFP --> CFW --> API
    API --> MODS
    MODS --> AI
    MODS --> CONN
    MODS --> PG
    API --> Q --> WRK
    WRK --> CONN
    WRK --> PG
    CONN --> SODA
    MODS -. "Deep links auditados" .-> LINKS
```

---

## 3. Arquitectura Modular de Backend (FastAPI)

Estructura de repositorio monorepo limpia y mantenible:

```text
nexora/
├── docs/                          # Documentación técnica, matrices, seguridad y guías
├── infra/
│   ├── docker-compose.yml         # Entorno local completo (Postgres, Redis, API, Worker, Frontend)
│   └── cloud/                     # Manifiestos Cloud Run, Cloudflare Pages/Workers
├── backend/
│   ├── app/
│   │   ├── main.py                # Entrypoint FastAPI + Middlewares (CORS, Security Headers, RateLimit)
│   │   ├── core/                  # Config, DB async (SQLAlchemy 2.0), Security (JWT/Argon2), Logging
│   │   ├── connectors/            # Capa de integración multi-país desacoplada
│   │   │   ├── base.py            # Interfaz SourceConnector + Normalización de documentos
│   │   │   └── colombia/
│   │   │       ├── socrata_client.py
│   │   │       ├── secop_contracts.py     # jbjy-vk9h, rpmr-utcd, cb9c-h8sn, f789-7hwg
│   │   │       ├── secop_opportunities.py # p6dx-8zbt, 9sue-ezhx, rgxm-mmea
│   │   │       ├── rues_open.py           # c82u-588k, nb3d-v3n7
│   │   │       ├── supersociedades.py     # 6cat-2gcs, 6hqw-m3dm, pfdp-zks5, prwj-nzxa
│   │   │       ├── dafp_public.py         # h7zv-k39x, 3qxn-uc22
│   │   │       └── pgn_siri_open.py       # iaeu-rcn6 (con disclaimer legal)
│   │   ├── modules/
│   │   │   ├── saas/              # Tenants (organizations), users, roles, plans, quotas, API keys
│   │   │   ├── contracts/         # NEXORA CONTRACTS (cédula/NIT, filtro <= $200M, adiciones, export)
│   │   │   ├── profile360/        # NEXORA PROFILE 360 (consolidación confirmada vs coincidencia)
│   │   │   ├── opportunities/     # NEXORA OPPORTUNITIES (procesos abiertos + PAA + alertas)
│   │   │   ├── business/          # NEXORA BUSINESS (RUES abierto + Supersociedades + Proveedores)
│   │   │   ├── verify/            # NEXORA VERIFY (multas SECOP, SIRI abierto, PEP, enlaces oficiales)
│   │   │   ├── public_profile/    # NEXORA PUBLIC PROFILE (PEP y contratistas bajo Ley 1581)
│   │   │   ├── entity/            # NEXORA ENTITY (análisis de entidades estatales)
│   │   │   ├── competitors/       # NEXORA COMPETITORS (comparación multi-proveedor)
│   │   │   ├── ai/                # NEXORA AI (abstracción Ollama / DeepSeek / OpenAI / Gemini)
│   │   │   ├── monitor/           # NEXORA MONITOR (watchlists, detección de cambios, email/canales)
│   │   │   └── dashboard/         # KPIs globales y agregaciones para Apache ECharts
│   │   └── workers/               # Jobs asíncronos (sync catálogos, alertas, reportes PDF/Excel)
│   └── tests/                     # Pytest (unitarias, integración API, seguridad)
└── frontend/
    ├── src/
    │   ├── components/            # Design System empresarial, tablas, badges de evidencia
    │   ├── charts/                # Wrappers de Apache ECharts responsivos
    │   ├── pages/                 # Dashboard, Contracts, Profile360, Opportunities, Entity, etc.
    │   └── services/              # Cliente HTTP tipado (TypeScript)
    └── package.json
```

---

## 4. Diseño de Modelo de Datos (PostgreSQL 16)

El esquema se organiza en 6 dominios lógicos preparados para multi-país (`country_code CHAR(2) DEFAULT 'CO'`) y multi-tenancy (`organization_id UUID`):

1. **`core_saas`**: `organizations`, `users`, `roles`, `permissions`, `subscriptions`, `plan_limits`, `usage_counters`, `api_keys`.
2. **`catalog`**: `countries`, `departments` (DIVIPOLA), `municipalities` (DIVIPOLA), `unspsc_codes`, `ciiu_codes`, `public_entities` (Universo DAFP + NIT SECOP).
3. **`procurement`**: `contracts` (normalizados de SECOP I/II/Integrado, indexados por `contractor_doc_normalized`, `entity_nit_normalized`, `contract_value_cop`, `signed_at`), `contract_additions`, `procurement_processes` (procesos abiertos/históricos), `annual_procurement_plans` (PAA).
4. **`corporate`**: `companies` (RUES abierto + Proveedores SECOP II), `company_establishments`, `financial_statements` (Supersociedades 10k y NIIF normalizados).
5. **`verify`**: `sanctions_open_records` (SECOP II Multas + referencias temporales PGN SIRI), `pep_records` (DAFP PEP), `verification_logs` (registro por consulta: fuente, fecha/hora UTC, tipo de resultado: `CONFIRMED` / `COINCIDENCE` / `NOT_AVAILABLE` / `MANUAL_OFFICIAL_LINK`, enlace oficial).
6. **`monitoring_audit`**: `watchlists`, `watchlist_events`, `alerts` (canal `EMAIL`, extensible a `TELEGRAM`/`WHATSAPP`), `search_history`, `audit_logs` (inmutable para cumplimiento OWASP y Ley 1581).

### Estrategia de Consulta Híbrida (Tiempo Real + Caché Inteligente)
Dado que SECOP Integrado (`23.1M` filas) y RUES (`9.4M` filas) superan fácilmente los 500 MB–1 GB de bases de datos gratuitas en cloud:
- **No replicar ciegamente 50 millones de filas** en el plan inicial.
- **Consultas bajo demanda (Live SODA API)** indexadas por `documento_proveedor` / `nit_entidad` / `numero_identificacion` (latencia real verificada: **230–620 ms**), con **caché estructurado en PostgreSQL/Redis** (TTL 6h–24h para contratos/procesos, 30 días para catálogos/RUES, sin caché persistente prolongado para antecedentes).
- **ETL incremental selectivo** únicamente para: (a) Catálogos (DIVIPOLA, Universo de Entidades, 10.000 Empresas), (b) Procesos abiertos recientes (`NEXORA OPPORTUNITIES`) y (c) Entidades/NITs en `watchlists` activas (`NEXORA MONITOR`).

---

## 5. Arquitectura de Inteligencia Artificial (`NEXORA AI`)

- **Abstracción Multi-Proveedor (`LLMProvider` Interface):**
  - `OllamaProvider` (modelos locales en Docker/servidor propio, costo \$0 en API, máxima privacidad de datos).
  - `DeepSeekProvider` (API compatible OpenAI, costo muy bajo para análisis extenso).
  - `ExternalAPIProvider` (OpenAI / Gemini / Anthropic configurable por variable de entorno y por plan SaaS).
- **Trazabilidad y Anti-Alucinación:**
  - El motor recibe exclusivamente un `GroundedContextBundle` JSON generado por consultas determinísticas (cada hecho lleva `source_id`, `dataset_id`, `record_id`, `fetched_at`).
  - El prompt del sistema prohíbe inferir datos ausentes y exige devolver salida estructurada (JSON Schema) donde cada hallazgo referencia `[source_id:record_id]`.
  - Un validador post-generación verifica que todos los IDs citados existan en el bundle antes de mostrar el resumen al usuario.

---

## 6. Evaluación de Infraestructura Cloud, Costos y Migración

| Componente | Tecnología Inicial | Capa Gratuita (Verificada) | Escalamiento Inicial (Producción) | Estrategia de Migración |
|---|---|---|---|---|
| **Frontend** | Cloudflare Pages | \$0 (ancho de banda ilimitado, 500 builds/mes) | \$0–\$20/mes (Pro si se requiere más concurrencia) | Estático estándar (Vite); portable a Vercel, S3+CloudFront o Nginx en Docker. |
| **Edge / Proxy** | Cloudflare Workers | \$0 (100,000 req/día, 10 ms CPU) | \$5/mes (10M req/mes) | Opcional; lógica core vive en FastAPI para cero *vendor lock-in*. |
| **Backend + Workers** | Google Cloud Run | \$0 (2M req/mes, 180k vCPU-s, 360k GiB-s) | \$15–\$45/mes (tráfico SaaS inicial) | Contenedor OCI estándar (`Dockerfile`); portable a AWS ECS, Railway, Fly.io o VPS propio. |
| **Base de Datos** | **Neon** (Recomendado) vs. **Supabase** | **Neon:** 1 GB almacenamiento, 100 CU-h/mes, *scale-to-zero* sin pausa de 7 días.<br>**Supabase:** 500 MB, pausa automática tras 7 días inactivo. | **Neon Launch:** ~\$19/mes.<br>**Supabase Pro:** \$25/mes (8 GB). | PostgreSQL 16 estándar con migraciones **Alembic**; migración con `pg_dump`/`pg_restore` a Cloud SQL o RDS en <1 hora. |
| **Caché / Colas** | Upstash Redis (Cloud) / Redis (Docker) | \$0 (hasta 500k comandos/mes) | \$10/mes | Protocolo Redis estándar. |
| **IA (LLM)** | Ollama (Local) / DeepSeek API (Cloud) | \$0 local / Pago por uso (~USD \$0.14–\$0.28 por 1M tokens) | \$5–\$30/mes según consumo | Interfaz `LLMProvider` intercambiable por configuración. |

**Recomendación de Base de Datos Inicial:** **Neon** es superior a Supabase para el arranque de NEXORA porque ofrece el doble de almacenamiento gratuito (1 GB vs 500 MB), *branching* para entornos de prueba y no congela el proyecto tras 7 días de inactividad (solo *scale-to-zero* con reactivación automática en milisegundos).

---

## 7. Ciberseguridad y Cumplimiento Normativo (OWASP + Ley 1581)

- **OWASP Top 10:** Consultas parametrizadas (SQLAlchemy ORM, cero SQL concatenado), sanitización estricta de parámetros SoQL (prevención de *SoQL Injection*), autenticación JWT de corta duración + Refresh Tokens `HttpOnly/Secure/SameSite`, hashing de contraseñas con **Argon2id**, Rate Limiting por IP y por Tenant, cabeceras de seguridad (`CSP`, `HSTS`, `X-Content-Type-Options`, `X-Frame-Options`).
- **Aislamiento Multi-Tenant:** Toda consulta en repositorios exige `organization_id` derivado del token autenticado (nunca del cuerpo del request).
- **Cumplimiento Ley 1581 de 2012 (Colombia):**
  - Minimización: Exclusión en la capa de conectores de campos bancarios y teléfonos/correos personales no necesarios.
  - Finalidad y Trazabilidad: Bitácora de auditoría (`who`, `when`, `what_doc`, `purpose`, `sources_queried`).
  - Etiquetado Obligatorio: Distinción visual y en API entre `CONFIRMED_OFFICIAL`, `OPEN_DATA_COINCIDENCE`, `NOMINAL_MATCH_UNVERIFIED` y `NOT_AVAILABLE`.
  - Política de Retención: Purga automática de historiales y caché de verificaciones según política configurable por empresa.

---

## 8. Plan de Ejecución y Criterios de Aceptación por Fase

| Fase | Objetivo Principal | Criterios de Aceptación Verificables |
|---|---|---|
| **FASE 1 (Completada)** | Investigación de fuentes, verificación real de APIs, matriz de viabilidad y arquitectura definitiva. | Endpoints oficiales probados con HTTP 200 real; limitaciones y alternativas documentadas; arquitectura definida. |
| **FASE 2** | Estructura del proyecto, Docker Compose, PostgreSQL + Alembic, autenticación base y conector SODA verificado. | `docker compose up` levanta Postgres, API (`/health`) y Frontend; migraciones aplicadas; test automatizado contra SODA API pasa. |
| **FASE 3** | **NEXORA CONTRACTS** completo (búsqueda por cédula/NIT, SECOP I/II/Integrado, adiciones, filtro `<= $200M COP`, exportación CSV/Excel). | Búsqueda real por NIT/cédula devuelve contratos reales, totales exactos, adiciones y filtro `<= $200.000.000 COP` validado con tests. |
| **FASE 4** | **NEXORA PROFILE 360** (consolidación por documento normalizado, distinción confirmado/coincidencia/no disponible). | Perfil 360 consolidado sin falsos positivos nominales, con trazabilidad de fuentes y fechas. |
| **FASE 5** | **NEXORA OPPORTUNITIES** (procesos abiertos `p6dx-8zbt` + PAA `9sue-ezhx` + TVEC + filtros geográficos/UNSPSC). | Motor de oportunidades con filtros reales por departamento, municipio, palabra clave y presupuesto. |
| **FASE 6** | **NEXORA BUSINESS, VERIFY, PUBLIC PROFILE, ENTITY y COMPETITORS** (RUES abierto, Supersociedades, DAFP PEP/Entidades, SIRI abierto + enlaces oficiales). | Integración verificada de todas las fuentes Tier 2 con disclaimers legales y comparador de proveedores funcional. |
| **FASE 7** | **NEXORA AI** (abstracción Ollama/DeepSeek/Externo con grounding estricto y citas verificables). | Resúmenes ejecutivos y Q&A con 100% de citas válidas contra registros reales; selector de proveedor operativo. |
| **FASE 8** | **Dashboard Ejecutivo (Apache ECharts)**, filtros globales, reportes ejecutivos PDF y Excel. | 7+ gráficas interactivas con datos reales, filtros sincronizados y exportación PDF/Excel verificada. |
| **FASE 9** | **SaaS Multi-Empresa** (organizaciones, RBAC, planes Free/Pro/Business/Enterprise, cuotas, NEXORA MONITOR y alertas email, API terceros). | Aislamiento entre tenants probado, límites de plan aplicados y alertas automáticas funcionales. |
| **FASE 10** | **QA Automatizado, Auditoría de Seguridad OWASP/Ley 1581, Guía Cloud y Roadmap Comercial.** | Suite pytest + frontend tests en verde, checklist OWASP auditado, despliegue Docker/Cloud documentado. |
