# NEXORA — Auditoría Inicial Mobile First, UX/UI, Accesibilidad y Rendimiento

**URL auditada:** `https://nexora-7sn.pages.dev/`  
**Fecha:** 30 de noviembre de 2026  
**Stack detectado:** React 19 + TypeScript 5.7 + Vite 6 + Apache ECharts 5.6 + `lucide-react` + CSS puro (`src/styles.css`).

---

## 1. Inventario de Problemas Encontrados (Clasificados por Severidad)

### CRÍTICO
1. **Navegación móvil inexistente (sidebar apilada encima del contenido):** En `styles.css` (`@media (max-width: 860px)`), `.sidebar` se apila verticalmente arriba de `.main` con 12 botones de navegación, empujando el contenido real ~600 px hacia abajo en teléfonos. Falta menú desplegable (drawer), botón hamburguesa, backdrop, cierre con `Escape`, bloqueo de scroll y barra inferior de acceso rápido.
2. **Desbordamiento horizontal en móviles pequeños (320 px – 375 px):** Varias vistas (`DashboardPage.tsx`, `MarketDiscoveryPage.tsx`, `ContractsPage.tsx`, `EntityPage.tsx`) usan `gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))"` o `minmax(320px, 1fr)`, lo cual excede el ancho útil de pantallas de 320 px y 375 px.
3. **Bundle monolítico sin Code Splitting ni Tree-Shaking (`1,376.78 KB` / `438.64 KB` gzip):**
   - `App.tsx` importa estáticamente las 10 páginas al inicio.
   - `EChartBox.tsx` ejecuta `import * as echarts from "echarts"`, empaquetando todos los tipos de gráficos y componentes de ECharts aunque solo se usen `BarChart`, `LineChart` y `PieChart`.
4. **Tablas anchas sin vista móvil dedicada:** Las tablas de `MarketExplorerPage`, `ContractsPage`, `MarketDiscoveryPage` y `OpportunitiesPage` muestran 6–7 columnas simultáneas en 320–390 px, dificultando la lectura táctil.

### ALTO
5. **Gráficos ECharts con márgenes fijos en píxeles (`grid: { left: 190 }`, `left: 160`):** En pantallas de 320–390 px consumen más del 50% del ancho del gráfico, comprimiendo las barras hasta volverlas ilegibles.
6. **Áreas táctiles insuficientes (< 44 px):** Botones secundarios de tablas (`padding: 4px 8px`), inputs y botones de navegación no garantizan altura mínima táctil de `44px` (WCAG 2.5.5 / Mobile UX).
7. **Ausencia de PWA:** No existe `manifest.webmanifest`, iconos SVG/PNG instalables, `theme-color` ni Service Worker con estrategia segura (network-only para APIs, shell estático para activos).

### MEDIO
8. **Accesibilidad WCAG incompleta:** Faltan `:focus-visible` claros para teclado, `aria-label` / `aria-expanded` / `aria-controls` en controles de menú, landmarks semánticos (`<header>`, `<nav>`, `<main>`) y soporte para `@media (prefers-reduced-motion: reduce)`.
9. **Filtros siempre expandidos ocupando toda la pantalla móvil:** En teléfonos, los formularios multi-campo deberían ofrecer panel colapsable o distribución limpia de 1 columna (`100%` ancho) con chips de filtros activos.

### BAJO
10. **Falta de `meta description` y preconnect/optimizaciones en `index.html`:** Mejora SEO y tiempo de resolución inicial hacia la API.

---

## 2. Plan de Transformación Directa en Código
1. **CSS Mobile-First (`styles.css`):** Base 320 px+, `overflow-x: hidden`, tipografía fluida, `:focus-visible`, `@media (prefers-reduced-motion: reduce)`, tarjetas KPI 1–2 columnas, drawer móvil + bottom nav bar fija (`safe-area-inset-bottom`), y clases `.desktop-table` / `.mobile-cards`.
2. **Navegación Móvil (`App.tsx`):** Top bar móvil con botón hamburguesa accesible, drawer lateral con overlay + `Escape` + lock de scroll en `body`, y barra inferior con 5 accesos prioritarios (`Dashboard`, `Discovery`, `Contratos`, `Oportunidades`, `Perfil / Admin`).
3. **Code Splitting + Tree-Shaking ECharts (`App.tsx`, `EChartBox.tsx`, `vite.config.ts`):** `React.lazy` + `Suspense` para las 10 páginas y `echarts/core` modular (`BarChart`, `LineChart`, `PieChart`, `CanvasRenderer`).
4. **Gráficos y Tablas Adaptables:** `EChartBox` con detección de ancho móvil (`< 520px`) y `resize` suave; tarjetas móviles expandibles para contratos, nichos y procesos en `ContractsPage`, `MarketDiscoveryPage`, `MarketExplorerPage` y `OpportunitiesPage`.
5. **PWA Segura (`manifest.webmanifest`, `sw.js`, `index.html`):** Instalable en Android/iOS/Desktop sin cachear respuestas de API ni datos sensibles.
