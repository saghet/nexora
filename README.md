# NEXORA — BUSINESS INTELLIGENCE PLATFORM
**Eslogan:** *Inteligencia que conecta oportunidades.*

Plataforma SaaS modular, multiempresa y multi-país (iniciando con Colombia `CO`) de inteligencia empresarial, contratación pública, verificación oficial y detección de oportunidades comerciales basada en fuentes oficiales verificadas.

---

## Inicio Rápido con Docker Compose (Local)

```bash
cp .env.example .env
docker compose up --build
```

- **Frontend Web (React + TypeScript + ECharts):** `http://localhost:5173`
- **Backend API (FastAPI + Swagger OpenAPI):** `http://localhost:8000/api/v1/docs`
- **Healthcheck:** `http://localhost:8000/api/v1/health`

## Desarrollo Local (Sin Docker)

### Backend (Python 3.12+ / FastAPI)
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend (Node 22+ / React + Vite)
```bash
cd frontend
npm install
npm run dev
```

### Ejecutar Suite Completa de Pruebas Automatizadas
```bash
cd backend
$env:PYTHONPATH="."
.\.venv\Scripts\pytest.exe -v tests/
```

---

## Módulos Implementados y Verificados
1. **Dashboard Ejecutivo** (`/api/v1/dashboard/overview`): KPIs y 6 gráficas Apache ECharts con filtros globales en vivo sobre SECOP II.
2. **NEXORA PROFILE 360** (`/api/v1/profile360/*`): Consolidación por cédula/NIT (y resolución nominal sin falsos positivos), RUES abierto, Supersociedades, SECOP I/II, DAFP PEP, SIRI abierto, Multas SECOP II, oportunidades relacionadas y **exportación a PDF**.
3. **NEXORA CONTRACTS** (`/api/v1/contracts/*`): Investigación contractual en SECOP II + Integrado + Adiciones (`cb9c-h8sn`), filtro configurable ≤ \$200.000.000 COP y **exportación Excel `.xlsx` y CSV**.
4. **NEXORA OPPORTUNITIES** (`/api/v1/opportunities/*`): Procesos abiertos SECOP II (`p6dx-8zbt`), Planes Anuales de Adquisiciones (`9sue-ezhx`) y catálogo DIVIPOLA (`vcjz-niiq`).
5. **NEXORA ENTITY** (`/api/v1/entities/*`): Análisis de entidades estatales (DAFP `h7zv-k39x` + SECOP II + PAA + proveedores recurrentes).
6. **NEXORA COMPETITORS** (`/api/v1/competitors/compare`): Comparación de 2 a 5 empresas y matriz de entidades estatales compartidas.
7. **NEXORA AI** (`/api/v1/ai/*`): Motor multi-proveedor (Ollama local, DeepSeek, OpenAI, Gemini y modo determinístico) con clasificación sectorial y auditoría de citas `[E1..En]`.
8. **NEXORA MONITOR & SaaS** (`/api/v1/monitor/*`, `/api/v1/auth/*`): Watchlists aisladas por organización, verificación en vivo, planes (`FREE`, `PROFESSIONAL`, `BUSINESS`, `ENTERPRISE`), cuotas, API keys y auditoría inmutable.

---

## Documentación Técnica y Comercial
- [Fase 1 — Investigación de Fuentes Oficiales y Viabilidad](docs/FASE_1_INVESTIGACION_FUENTES_Y_VIABILIDAD.md)
- [Arquitectura Definitiva de NEXORA](docs/ARQUITECTURA_DEFINITIVA_NEXORA.md)
- [Manual de Usuario](docs/MANUAL_DE_USUARIO.md)
- [Auditoría de Seguridad OWASP y Cumplimiento Ley 1581 de 2012](docs/AUDITORIA_SEGURIDAD_OWASP_LEY1581.md)
- [Guía de Despliegue Cloud y Análisis de Costos](docs/GUIA_DESPLIEGUE_CLOUD_Y_COSTOS.md)
- [Roadmap Comercial SaaS](docs/ROADMAP_COMERCIAL_SAAS.md)
