# NEXORA — Auditoría de Seguridad (OWASP Top 10 / API Top 10) y Cumplimiento Ley 1581 de 2012

**Fecha de auditoría:** 26 de noviembre de 2026  
**Alcance:** Backend FastAPI (`backend/app/`), Modelo PostgreSQL/Alembic, Conectores SODA y Frontend React/TypeScript.

---

## 1. Matriz de Controles OWASP Verificados en Código

| Riesgo OWASP | Control Implementado en NEXORA | Evidencia en Código / Pruebas | Estado |
|---|---|---|---|
| **A01 / API1: Broken Object Level Authorization (BOLA)** | Todas las consultas de `Watchlist`, `ApiKey` y `AuditLog` filtran obligatoriamente por `organization_id` extraído del JWT verificado (nunca del body). | `backend/app/modules/monitor/router.py`, `test_phase9_monitor_saas.py` (Org B recibe `404` al intentar borrar recurso de Org A). | **VERIFICADO** |
| **A02: Cryptographic Failures** | Contraseñas hasheadas con **Argon2id** (`argon2-cffi`); API keys almacenadas únicamente como hash **SHA-256** (secreto visible una sola vez); TLS estricto con `certifi` hacia `datos.gov.co`. | `backend/app/core/security.py`, `backend/app/modules/saas/router.py`, `socrata_client.py`. | **VERIFICADO** |
| **A03: Injection (SQL y SoQL)** | Consultas SQL 100% parametrizadas vía SQLAlchemy 2.0 ORM. Todas las entradas a Socrata SODA pasan por `sanitize_soql_literal()` (escapa comillas simples y elimina `;` y caracteres de control) y `normalize_document_number()`. | `backend/app/connectors/base.py`, `test_phase2_foundation.py`. | **VERIFICADO** |
| **API4: Unrestricted Resource Consumption** | Middleware de **Rate Limiting** por ventana deslizante (`120 req/min` por IP -> `HTTP 429` + `Retry-After`), límites estrictos de paginación (`limit <= 200` en endpoints públicos) y cuotas por plan SaaS (`max_watchlists`). | `backend/app/main.py`, `test_phase9_monitor_saas.py` (`403` al superar cuota). | **VERIFICADO** |
| **A05: Security Misconfiguration** | Cabeceras HTTP de seguridad en toda respuesta: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`. CORS restringido por lista blanca `.env`. | `backend/app/main.py`, `test_phase2_foundation.py`. | **VERIFICADO** |
| **A07: Auth & RBAC** | JWT firmado con expiración configurable; verificación de usuario activo en BD por petición; creación de API keys y lectura de auditoría restringida a roles `OWNER`/`ADMIN`. | `backend/app/modules/saas/router.py`. | **VERIFICADO** |
| **A09: Security Logging & Monitoring** | Tabla inmutable `audit_logs` registrando registros de cuenta, inicios de sesión, creación de watchlists y emisión de API keys con IP y User-Agent. | `backend/app/models/corporate_verify.py`, `test_phase9_monitor_saas.py`. | **VERIFICADO** |

---

## 2. Cumplimiento Ley Estatutaria 1581 de 2012 (Protección de Datos Personales — Colombia)

1. **Principio de Minimización:** En `secop_contracts.py` (`SECOP2_CONTRACTS_SELECT`), se utiliza una lista blanca explícita que **excluye cuentas bancarias (`n_mero_de_cuenta`, `nombre_del_banco`, `tipo_de_cuenta`)** y datos de contacto personal innecesarios. Verificado por prueba automatizada `test_ley_1581_minimization_excludes_bank_fields`.
2. **Principio de Veracidad y Calidad (Cero Homonimia):** `NEXORA CONTRACTS` y `NEXORA PROFILE 360` nunca fusionan personas por similitud de nombres. Las búsquedas nominales se entregan como `NOMINAL_MATCH_UNVERIFIED`.
3. **Antecedentes y Sanciones (Jurisprudencia SU-458/12, C-748/11, T-203/25):**
   - Prohibición estricta de evadir CAPTCHA o hacer *scraping* sobre Procuraduría WebCert y Contraloría SIBOR.
   - Las coincidencias en Datos Abiertos (`iaeu-rcn6`, `it5q-hg94`) se etiquetan obligatoriamente como `OPEN_DATA_COINCIDENCE` con aviso legal explícito de validación en sede oficial.
   - No se persisten indefinidamente antecedentes disciplinarios negativos en la base de datos local de NEXORA.

## 3. Recomendaciones Pre-Producción (Hardening Adicional)
- Reemplazar `NEXORA_SECRET_KEY` en `.env` por un secreto aleatorio de ≥64 bytes gestionado en **Google Secret Manager**.
- Activar **Cloudflare WAF** y rate-limiting en capa Edge (Cloudflare Workers) complementando el middleware interno.
- Habilitar **Row-Level Security (RLS)** en PostgreSQL (Neon/Supabase) como defensa en profundidad adicional al filtrado ORM por `organization_id`.
- Registrar las bases de datos de clientes corporativos en el **RNBD (SIC)** si la empresa operadora supera los umbrales legales de activos exigidos por el Decreto 090 de 2018.
