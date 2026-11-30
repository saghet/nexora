# NEXORA — Guía de Despliegue Cloud y Análisis de Costos

## 1. Arquitectura de Despliegue Cloud Recomendada

| Capa | Servicio Recomendado | Alternativa | Estrategia de Despliegue |
|---|---|---|---|
| **Frontend Web** | **Cloudflare Pages** | Vercel / Nginx Docker | Conectar repositorio GitHub → root `frontend`, build command `npm run build`, output `dist`, variable `VITE_API_BASE_URL=https://api.tudominio.com/api/v1`. |
| **Edge / Seguridad** | **Cloudflare Workers + WAF** | Cloud Armor | Proxy ligero, TLS 1.3 automático y protección DDoS frente a Cloud Run. |
| **Backend API** | **Google Cloud Run** | Fly.io / AWS ECS | Desplegar directamente `backend/Dockerfile` (`gcloud run deploy nexora-api --source ./backend --region us-central1`). |
| **Base de Datos** | **Neon PostgreSQL 16** | Supabase / Cloud SQL | Crear proyecto en Neon (`us-east-2` o `us-east-1`), copiar `DATABASE_URL` (`postgresql+asyncpg://...`) y `DATABASE_SYNC_URL` (`postgresql+psycopg://...`), ejecutar `alembic upgrade head`. |
| **Caché / Colas** | **Upstash Redis** | Memorystore / Redis Docker | Variable `REDIS_URL=rediss://...`. |
| **IA (NEXORA AI)** | **DeepSeek API / Gemini API** (Cloud) u **Ollama** (VPS/Local) | OpenAI API | Configurar `DEEPSEEK_API_KEY` o `GEMINI_API_KEY` en Secret Manager. |

---

## 2. Pasos Exactos de Despliegue a Producción

### A. Base de Datos (Neon PostgreSQL)
1. Crear proyecto `nexora-prod` en [neon.tech](https://neon.tech).
2. Ejecutar migraciones desde entorno seguro:
   ```bash
   cd backend
   export DATABASE_SYNC_URL="postgresql+psycopg://<user>:<pass>@<host>/nexora?sslmode=require"
   alembic upgrade head
   ```

### B. Backend (Google Cloud Run)
```bash
gcloud run deploy nexora-api \
  --source ./backend \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "NEXORA_ENV=production,NEXORA_DEBUG=false,NEXORA_CORS_ORIGINS=https://app.nexora.co" \
  --set-secrets "NEXORA_SECRET_KEY=nexora-secret:latest,DATABASE_URL=nexora-db-url:latest,SOCRATA_APP_TOKEN=socrata-token:latest"
```

### C. Frontend (Cloudflare Pages)
1. En Cloudflare Dashboard → **Workers & Pages** → **Create application** → **Pages**.
2. Configurar:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - **Env var:** `VITE_API_BASE_URL=https://<tu-cloud-run-url>/api/v1`

---

## 3. Análisis de Costos Mensuales Estimados (USD)

| Escenario | Cloudflare Pages/Workers | Google Cloud Run | Neon PostgreSQL | Upstash Redis | IA (DeepSeek/Gemini) | Datos Oficiales CO | **Total Mensual** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Etapa 0 — Validación / Piloto (0–50 empresas)** | \$0 | \$0 (capa gratuita 2M req) | \$0 (1 GB gratis) | \$0 | \$0–\$5 | \$0 (SODA API) | **\$0 – \$5 USD/mes** |
| **Etapa 1 — Crecimiento SaaS (50–300 empresas)** | \$5 | \$25 | \$19 (Neon Launch) | \$10 | \$20 | \$0 | **~\$79 USD/mes** |
| **Etapa 2 — Escala Enterprise (300–1,500 empresas)** | \$20 | \$90 | \$69 (Neon Scale) | \$25 | \$60 | \$0 + KYB pass-through | **~\$264 USD/mes** |

*Nota:* Todos los componentes usan estándares abiertos (Docker OCI, PostgreSQL 16 + Alembic, Vite estático), permitiendo migrar a AWS, Azure o infraestructura On-Premise en menos de 1 día sin reescribir código.
