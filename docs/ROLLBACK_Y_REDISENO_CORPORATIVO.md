# NEXORA — Rediseño de Identidad Corporativa, UI/UX y Plan de Rollback

## 1. Control de Versiones y Seguridad de Despliegue

- **Rama de producción (`main`):** Intacta en el commit `52a80bff4e5dd1a6d2c70bec9bed774c90c89bec`. **No se ha sobrescrito producción.**
- **Tag de respaldo inmutable:** `backup/pre-nexora-redesign` (apunta a `52a80bff4e5dd1a6d2c70bec9bed774c90c89bec` y fue subido a `origin`).
- **Rama de trabajo:** `feature/nexora-corporate-redesign` (commit de implementación: `286d57d`).
- **Entorno Preview en Cloudflare Pages:**
  - Branch Preview URL: `https://feature-nexora-corporate-red.nexora-7sn.pages.dev`
  - Commit Preview URL: `https://ff37da8d.nexora-7sn.pages.dev`

> La lógica de negocio, rutas, integraciones con SECOP I/II, RUES, Supersociedades, base de datos Neon y backend en Render (`https://nexora-api-gz9v.onrender.com`) no fueron modificados.

---

## 2. Resumen de Cambios Visuales y Corporativos

1. **Identidad Corporativa Propia (`NEXORA — Inteligencia que conecta oportunidades`):**
   - Logotipo SVG independiente (`frontend/src/components/NexoraLogo.tsx`) e ícono PWA institucional (`frontend/public/icon.svg`, `frontend/public/manifest.webmanifest`).
   - Paleta corporativa implementada mediante variables CSS en `frontend/src/styles.css`:
     - Azul Institucional `#173568`
     - Azul Corporativo `#245A9C`
     - Azul Claro `#EAF2FA`
     - Blanco `#FFFFFF`
     - Gris Claro `#F3F5F8`
     - Gris Intermedio `#667085`
     - Gris Oscuro `#344054`
     - Turquesa `#20A6A6`
     - Verde Positivo `#21966B`
     - Naranja Alerta `#E69A32` (texto accesible `#B45309`)
     - Rojo Error `#C84040`
2. **Encabezado, Navegación y Pie Institucional (`frontend/src/App.tsx`):**
   - Cabecera horizontal institucional (`#173568` con acento `#20A6A6`) con logotipo, eslogan y accesos rápidos (`NEXORA AI`, `Alertas`, `Acceso SaaS`).
   - Navegación lateral compacta (`248px`) agrupada en 4 dominios: *Inteligencia de Mercado*, *Inteligencia de Terceros*, *Análisis* y *Administración*.
   - Navegación móvil con drawer deslizable, cierre por tecla `Escape`, bloqueo de scroll del fondo y barra inferior de 5 accesos prioritarios.
   - Pie institucional (`footer.corp-footer`) con atribución de fuentes abiertas y cumplimiento Ley 1581 de 2012.
3. **Gráficos y Contraste WCAG AA:**
   - Actualización de ejes, grillas (`#E2E8F0`), etiquetas (`#344054` / `#667085`) y series en `DashboardPage.tsx`, `MarketDiscoveryPage.tsx`, `ContractsPage.tsx`, `OpportunitiesPage.tsx`, `EntityPage.tsx`, `CompetitorsPage.tsx` y `Profile360Page.tsx`.

---

## 3. Resultados de Verificación (Entorno Preview)

- **Compilación (`npm run build`):** `tsc -b && vite build` exitoso (0 errores).
- **Playwright Responsive (`tests/responsive.mjs`):** `9/9` viewports aprobados sin desbordamiento horizontal (`320x568`, `375x667`, `390x844`, `430x932`, `768x1024`, `1024x768`, `1366x768`, `1440x900`, `1920x1080`).
- **Lighthouse (Preview URL):**
  - **Mobile:** Performance `95`, Accessibility `100`, Best Practices `96`, FCP `0.8 s`, LCP `2.2 s`, TBT `220 ms`, CLS `0.002`.
  - **Desktop:** Performance `100`, Accessibility `100`, Best Practices `96`, FCP `0.2 s`, LCP `0.5 s`, TBT `0 ms`, CLS `0`.
  *(Nota: el puntaje SEO en la URL de Preview es `54` únicamente porque Cloudflare Pages inyecta `X-Robots-Tag: noindex` en despliegues de ramas Preview; en producción `main` es `91`.)*

---

## 4. Procedimiento de Promoción a Producción (Solo tras aprobación)

```bash
git checkout main
git merge --no-ff feature/nexora-corporate-redesign
git push origin main
```

---

## 5. Procedimiento de Rollback Paso a Paso

Si en cualquier momento se requiere revertir el sitio al estado exacto previo al rediseño:

### Opción A — Rollback por Git (Recomendado)
1. Verificar el tag de respaldo:
   ```bash
   git show --stat backup/pre-nexora-redesign
   ```
2. Restaurar `main` al estado exacto del tag de respaldo y publicar:
   ```bash
   git checkout main
   git reset --hard backup/pre-nexora-redesign
   git push origin main --force-with-lease
   ```
3. Cloudflare Pages detectará el push en `main` y redesplegará la versión original en ~60 segundos.

### Opción B — Rollback instantáneo desde Cloudflare Pages
1. Ingresar a **Cloudflare Dashboard → Workers & Pages → nexora → Deployments**.
2. Ubicar el despliegue de producción asociado al commit `52a80bf`.
3. Abrir el menú de acciones (`...`) y seleccionar **Rollback to this deployment** (efecto inmediato sin esperar nueva compilación).
