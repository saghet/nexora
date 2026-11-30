# NEXORA — Informe de Auditoría Técnica y Plan de Transformación Estratégica
## Reenfoque hacia Inteligencia de Mercado de Contratación Pública (Contratos ≤ $200.000.000 COP)

**Fecha de auditoría:** 30 de noviembre de 2026  
**Alcance:** Inspección integral del repositorio existente (`backend/`, `frontend/`, `docs/`, `docker-compose.yml`) y evaluación de capacidad para análisis masivo de mercado y despliegue público en Internet.

---

## 1. Inventario Tecnológico del Proyecto Existente

- **Backend:** Python 3.14 / FastAPI + SQLAlchemy 2.0 Async + Alembic (PostgreSQL 16) + `httpx` + `openpyxl` + `reportlab` + Argon2id/JWT.
- **Frontend:** React 19 + TypeScript estricto + Vite 6 + Apache ECharts 5.6 + `lucide-react`.
- **Contenedores:** `docker-compose.yml` con `postgres:16-alpine`, `redis:7-alpine`, `backend` y `frontend` (Nginx).
- **Fuentes Oficiales Verificadas:** 17 datasets oficiales en `datos.gov.co` vía Socrata SODA API v2.1 (todos verificados con `HTTP 200`, incluyendo `jbjy-vk9h` SECOP II Contratos con 5.73M filas, `p6dx-8zbt` Procesos con 9.08M filas, `rpmr-utcd` SECOP Integrado con 23.1M filas y `9sue-ezhx` PAA con 10.1M filas).

---

## 2. Clasificación de Auditoría (4 Categorías Obligatorias)

### A. FUNCIONAL (Implementado y probado con 21/21 pruebas `pytest` + build frontend)
- **Conector SODA Oficial (`socrata_client.py`):** Cliente asíncrono con `certifi`, reintentos, sanitización contra *SoQL Injection*, `$q` indexado y `$group`.
- **Investigación Individual de Terceros (`NEXORA CONTRACTS`, `PROFILE 360`, `COMPETITORS`):** Búsqueda estricta por documento normalizado (sin falsos positivos por homonimia), exclusión de cuentas bancarias (Ley 1581), cruce con RUES abierto, Supersociedades, DAFP PEP, PGN SIRI abierto y enlaces a portales con CAPTCHA.
- **Análisis de Entidades y Oportunidades (`NEXORA ENTITY`, `NEXORA OPPORTUNITIES`):** Búsqueda de entidades en DAFP (`h7zv-k39x`), procesos abiertos (`p6dx-8zbt`), PAA (`9sue-ezhx`) y catálogo DIVIPOLA (`vcjz-niiq`).
- **Exportación Real:** Excel multi-hoja (`.xlsx`), CSV (UTF-8 BOM) y PDF ejecutivo (ReportLab).
- **SaaS Multi-Empresa y Seguridad:** Registro/login JWT + Argon2id, aislamiento multi-tenant por `organization_id`, cuotas por plan (`FREE`/`PRO`/`BUSINESS`/`ENTERPRISE`), API keys hasheadas SHA-256, `audit_logs`, cabeceras OWASP y Rate Limiting.

### B. PARCIAL (Existe, pero requiere rediseño para Inteligencia de Mercado)
- **Modelo de Datos (`contracts` en `procurement.py`):** Ya soporta grandes volúmenes con índices en `contract_value_cop` e `is_lte_200m_cop`, pero **carece de**:
  - Campos de clasificación de mercado (`market_category`, `market_category_override`, `unspsc_segment`, `signed_year`, `signed_month`).
  - Tabla de monitoreo y trazabilidad ETL (`etl_sync_runs`) para registrar fecha de última sincronización, filas procesadas, duplicados omitidos y errores.
- **Dashboard Ejecutivo (`DashboardPage.tsx` / `dashboard/service.py`):** Consume agregaciones reales de SODA en vivo cada vez que se abre, pero **no** incluye distribución por rangos de valor, concentración de proveedores por categoría, análisis de recurrencia ni ranking de nichos detectados.
- **NEXORA AI (`ai/service.py`):** Funciona con trazabilidad de citas `[E1..En]` para perfiles individuales, pero **no** soporta preguntas analíticas sobre el mercado nacional completo.
- **Despliegue en Internet:** Existen `Dockerfile`, `docker-compose.yml` y guía cloud, y `gh` está autenticado (`saghet`), pero **no** están instalados/autenticados `gcloud`, `wrangler`, `vercel` ni `flyctl`, por lo que la aplicación aún no tiene una URL pública activa.

### C. PENDIENTE (Núcleo Estratégico del Reenfoque)
1. **Motor ETL de Ingesta Real e Incremental (`backend/app/workers/etl_market.py`):** Ingesta paginada de contratos SECOP II (`jbjy-vk9h`) con límite configurable (default ≤ \$200.000.000 COP), deduplicación por `(country_code, source_dataset, source_record_id)`, normalización UNSPSC + semántica, reintentos y tabla `etl_sync_runs`.
2. **NEXORA MARKET DISCOVERY (`backend/app/modules/market/`):**
   - Motor de **Índice de Oportunidad Transparente (0–100)** con 7 dimensiones ponderables (Demanda, Crecimiento, Recurrencia, Diversidad de Entidades, Concentración de Proveedores, Cobertura Geográfica y Valor Económico Potencial), justificación automática y advertencias explícitas de riesgo.
   - **Algoritmo de Detección de Necesidades Recurrentes** combinando códigos UNSPSC y clasificación semántica validada, conservando la descripción original y permitiendo corrección manual de categoría (`PATCH /api/v1/market/contracts/{id}/category`).
3. **NEXORA MARKET EXPLORER:** Exploración filtrable del universo de contratos ≤ umbral configurable con drill-down a registros originales SECOP y exportación Excel/CSV.
4. **NEXORA AI — Analista de Mercado Nacional:** Motor conversacional determinístico + LLM opcional sobre el mercado completo de contratos ≤ \$200M COP.
5. **Reorientación UX/UI:** Menú orientado a Inteligencia de Mercado (`Dashboard`, `Market Discovery`, `Market Explorer`, `Entidades`, `Oportunidades`, `Third Party Intelligence`, `NEXORA AI`, `Alertas / SaaS`).
6. **Despliegue Público Real en Internet** (Cloudflare Pages + backend cloud + PostgreSQL Neon/Supabase, verificando URL pública HTTP 200).

### D. SIMULADO (Solamente aparenta funcionar)
- **Ninguno (0 módulos simulados).** Toda la información del proyecto existente proviene de llamadas reales a `datos.gov.co` y los proveedores LLM no configurados responden honestamente con `HTTP 503`.

---

## 3. Plan de Transformación (Ejecución Inmediata sin Reconstruir desde Cero)

Se **reutiliza el 100%** del núcleo FastAPI, SQLAlchemy 2.0, SODA Client, Auth Multi-Tenant, Exportadores y ECharts existentes, ejecutando la transformación en 4 bloques verificables:

1. **Bloque A (Arquitectura de Datos + ETL Real):** Migración Alembic `0002_market_intelligence_etl.py` (`etl_sync_runs` + columnas de segmentación y override manual en `contracts`) + worker ETL incremental `etl_market.py` con ejecución real verificada contra `jbjy-vk9h`.
2. **Bloque B (Motor NEXORA MARKET DISCOVERY & EXPLORER):** Índice de Oportunidad de 7 dimensiones con ponderaciones configurables, Detección de Necesidades Recurrentes (UNSPSC + semántica), corrección de categoría, Market Explorer con filtros combinables y exportación Excel/CSV de nichos y contratos.
3. **Bloque C (Dashboard de Mercado + NEXORA AI Analista de Mercado + Reorientación UX):** Rediseño del Dashboard con 8+ gráficas reales (incluyendo rangos de valor, concentración de proveedores, recurrencia y top nichos), NEXORA AI en modo **Analista de Mercado Nacional** y menú reorientado conservando **Third Party Intelligence** (Perfil 360 + Contratos + Competidores).
4. **Bloque D (Pruebas Integrales + Preparación/Ejecución de Despliegue Público):** Suite `pytest` completa verificando ETL real, Market Discovery, Opportunity Index, Market AI y build frontend; preparación de repositorio Git y despliegue público en Internet (solicitando al usuario únicamente el token/cuenta indispensable si falta autenticación cloud).
