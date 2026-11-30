# NEXORA — BUSINESS INTELLIGENCE PLATFORM
## FASE 1: Investigación de Fuentes Oficiales y Matriz de Viabilidad Técnica, Jurídica y Comercial

**Eslogan:** *Inteligencia que conecta oportunidades.*  
**Fecha de verificación en vivo:** 26 de noviembre de 2026  
**Alcance:** Investigación empírica, verificación real de endpoints HTTP/API, análisis jurídico (Ley 1581 de 2012, SIC, Corte Constitucional) y matriz de viabilidad para fuentes oficiales de Colombia.

---

## 1. Resumen Ejecutivo de Hallazgos

La verificación técnica directa realizada contra los portales y APIs oficiales del Estado colombiano demuestra que **NEXORA es altamente viable desde el Día 1 utilizando exclusivamente fuentes oficiales abiertas y legales (Socrata SODA API en `datos.gov.co`)**, sin recurrir a prácticas prohibidas (sin *web scraping* masivo no autorizado, sin evasión de CAPTCHA y sin vulnerar términos de uso).

### Clasificación Rápida de Fuentes

| Categoría | Fuentes Verificadas | Estrategia NEXORA |
|---|---|---|
| **Integración Directa Inmediata (API REST Oficial Abierta, HTTP 200)** | Colombia Compra Eficiente (SECOP II Contratos, Procesos, Adiciones, PAA, Proveedores, Multas, Convenios; SECOP Integrado; SECOP I Procesos y Proponentes; TVEC), Confecámaras RUES (Extracto Abierto PN/PJ/ESAL y Establecimientos), Supersociedades (Estados Financieros NIIF y 10.000 Empresas), DAFP (Universo de Entidades, PEP, Empleo Público), PGN (Datos Abiertos SIRI), DANE (DIVIPOLA), Superfinanciera (TRM). | **Consumo programático directo vía SODA API (`datos.gov.co`)** con `X-App-Token`, normalización de identificaciones y almacenamiento en caché/PostgreSQL. |
| **Integración Parcial / Complementaria con Enlace Oficial** | Procuraduría SIRI (dataset abierto `iaeu-rcn6` vs. certificado en tiempo real), RUES (extracto mensual `c82u-588k` vs. certificado con representantes legales y RUP completo), Supersociedades Insolvencia (SIIS interactivo). | Mostrar datos abiertos oficiales claramente etiquetados como **"Coincidencia / Dato Abierto Informativo"** + botón de enlace directo al portal oficial para verificación con validez jurídica. |
| **NO Automatizable Directamente (CAPTCHA / T&C / Sin API Pública)** | Contraloría General de la República — SIBOR (Boletín de Responsables Fiscales en tiempo real), Certificado SIRI en tiempo real, Certificados RUES/RUP con validez probatoria, Hojas de vida individuales completas SIGEP II (salvo enlaces PEP). | **Prohibido el scraping / evasión de CAPTCHA.** Alternativas legales: (1) Enlace oficial asistido con registro manual de evidencia y fecha; (2) Conectores opcionales hacia proveedores autorizados de KYB/cumplimiento bajo consentimiento expreso del titular (Ley 1581). |
| **Endpoints Obsoletos o No Operativos (Verificados)** | `usxf-wtdc` (SECOP I Multas y Sanciones: **HTTP 404**), `api.colombiacompra.gov.co/releases/` (**Timeout >15s**), `apiocds.colombiacompra.gov.co/api/v1/releases` (**HTTP 404**), Contraloría `jr8e-e8tu` (solo 60 registros, desactualizado desde 2022-03-23). | **Descartados como fuente primaria.** Se reemplazan por los endpoints activos y verificados en `datos.gov.co`. |

---

## 2. Verificación Empírica de APIs en Vivo (2026-11-26)

Todas las pruebas se ejecutaron mediante peticiones `HTTP GET` reales contra `www.datos.gov.co/resource/{id}.json` y endpoints institucionales.

| Dataset / Servicio | ID Socrata / URL | HTTP | Latencia | Registros Verificados | Última Actualización | Columnas | Estado |
|---|---|---:|---:|---:|---|---:|---|
| **SECOP II - Contratos Electrónicos** | `jbjy-vk9h` | 200 | 622 ms | 5,735,732 | 2026-11-26 | 87–95 | **OPERATIVO (DIARIO)** |
| **SECOP II - Procesos de Contratación** | `p6dx-8zbt` | 200 | 322 ms | 9,087,755 | 2026-11-26 | 52–60 | **OPERATIVO (DIARIO)** |
| **SECOP Integrado (I y II)** | `rpmr-utcd` | 200 | 283 ms | 23,105,549 | 2026-11-25 | 22 | **OPERATIVO (DIARIO)** |
| **SECOP II - PAA Detalle** | `9sue-ezhx` | 200 | 955 ms | 10,108,286 | 2026-11-25 | 32 | **OPERATIVO (DIARIO)** |
| **SECOP II - Adiciones** | `cb9c-h8sn` | 200 | 276 ms | 8,571,301 | 2026-11-26 | 5 | **OPERATIVO (DIARIO)** |
| **SECOP II - Proveedores Registrados** | `qmzu-gj57` | 200 | 230 ms | 1,638,559 | 2026-11-26 | 26 | **OPERATIVO (DIARIO)** |
| **SECOP II - Multas y Sanciones** | `it5q-hg94` | 200 | 288 ms | 589 | 2026-11-26 | 18 | **OPERATIVO (DIARIO)** |
| **SECOP I - Procesos de Compra Pública** | `f789-7hwg` | 200 | 351 ms | >10M (masivo) | 2026-11-25 | 78–79 | **OPERATIVO (DIARIO)** |
| **SECOP I - Proponentes** | `tauh-5jvn` | 200 | ~300 ms | 124,293 | 2026-11-26 | 10 | **OPERATIVO (DIARIO)** |
| **SECOP - Convenios Interadministrativos** | `s484-c9k3` | 200 | ~300 ms | 90,885 | 2026-11-26 | 27 | **OPERATIVO (DIARIO)** |
| **TVEC - Tienda Virtual Consolidado** | `rgxm-mmea` | 200 | 224 ms | 169,444 | 2026-10-28 | 27–28 | **OPERATIVO (MENSUAL)** |
| **TVEC - Items / Compras por Item** | `usqp-5nsn` / `3hdv-smhz` | 200 | ~250 ms | Activo | 2026-11-26 | 9 / 12 | **OPERATIVO (DIARIO)** |
| **RUES - PN, PJ y ESAL (Confecámaras)** | `c82u-588k` | 200 | 281 ms | 9,466,228 | 2026-11-06 | 22–36 | **OPERATIVO (MENSUAL)** |
| **RUES - Establecimientos y Sucursales** | `nb3d-v3n7` | 200 | ~300 ms | Millones | 2026-11-06 | 19–25 | **OPERATIVO (MENSUAL)** |
| **Supersociedades - NIIF Carátula** | `6hqw-m3dm` | 200 | ~300 ms | 9,622,096 | 2026-07-06 | 11 | **OPERATIVO (ANUAL)** |
| **Supersociedades - Situación Financiera / Resultados / Flujo** | `pfdp-zks5`, `prwj-nzxa`, `ctcp-462n` | 200 | ~300 ms | Millones | 2026-07-07 | 11 | **OPERATIVO (ANUAL)** |
| **Supersociedades - 10.000 Empresas** | `6cat-2gcs` | 200 | ~250 ms | 50,000 | 2026-09-16 | 14 | **OPERATIVO (ANUAL)** |
| **PGN - Antecedentes de SIRI (Abierto)** | `iaeu-rcn6` | 200 | ~300 ms | 41,980 | 2026-11-26 | 24 | **OPERATIVO (DIARIO)** |
| **DAFP - Personas Expuestas Políticamente (PEP)** | `3qxn-uc22` | 200 | ~250 ms | 42,678 | 2026-11-24 | 7 | **OPERATIVO (FRECUENTE)** |
| **DAFP - Universo de Entidades** | `h7zv-k39x` | 200 | ~250 ms | 6,404 | 2026-10-09 | 24 | **OPERATIVO (MENSUAL)** |
| **DAFP - Conjunto Servidores Públicos** | `2jzx-383z` | 200 | ~250 ms | 272,228 | 2026-10-20 | 20–21 | **ANONIMIZADO (SOLO ESTADÍSTICO)** |
| **DANE - DIVIPOLA Deptos / Municipios** | `vcjz-niiq` / `gdxc-w37w` | 200 | ~300 ms | 33 / 1,122 | 2025-01-24 | 4 / 7 | **OPERATIVO (CATÁLOGO)** |
| **Superfinanciera - TRM** | `32sa-8pi3` | 200 | ~250 ms | Histórico | 2026-11-25 | 4 | **OPERATIVO (DIARIO)** |
| **CGR - Responsabilidad Fiscal (Abierto)** | `jr8e-e8tu` | 200 | ~250 ms | 60 | 2022-03-23 | 13–14 | **OBSOLETO / INCOMPLETO** |
| **SECOP I - Multas y Sanciones** | `usxf-wtdc` | 404 | 232 ms | N/A | N/A | 0 | **NO DISPONIBLE (404)** |
| **CCE API OCDS Directa** | `api.colombiacompra.gov.co/releases/` | Timeout | >15,000 ms | N/A | N/A | N/A | **INESTABLE / TIMEOUT** |
| **CCE API OCDS v1** | `apiocds.colombiacompra.gov.co/api/v1/releases` | 404 | 762 ms | N/A | N/A | N/A | **NO DISPONIBLE (404)** |

---

## 3. Documentación Detallada por Fuente Oficial (12 Criterios Obligatorios)

### A. COLOMBIA COMPRA EFICIENTE (ANCP-CCE)
1. **Entidad responsable:** Agencia Nacional de Contratación Pública — Colombia Compra Eficiente (ANCP-CCE).
2. **URL oficial:** `https://www.colombiacompra.gov.co/` y `https://www.datos.gov.co/`.
3. **Información disponible:** SECOP I (procesos, contratos, proponentes), SECOP II (contratos electrónicos, procesos abiertos/cerrados, adiciones/modificaciones, PAA detalle, proveedores registrados, multas y sanciones), SECOP Integrado, Convenios Interadministrativos y Tienda Virtual del Estado Colombiano (TVEC).
4. **Campos clave verificados:**
   - *SECOP II Contratos (`jbjy-vk9h`)*: `id_contrato`, `proceso_de_compra`, `nombre_entidad`, `nit_entidad`, `departamento`, `ciudad`, `estado_contrato`, `modalidad_de_contratacion`, `tipo_de_contrato`, `objeto_del_contrato`, `fecha_de_firma`, `fecha_de_inicio_del_contrato`, `fecha_de_fin_del_contrato`, `tipodocproveedor`, `documento_proveedor`, `proveedor_adjudicado`, `valor_del_contrato`, `valor_pagado`, `valor_facturado`, `dias_adicionados`, `nombre_representante_legal`, `identificaci_n_representante_legal`, `urlproceso`, `es_pyme`.
   - *SECOP II Procesos (`p6dx-8zbt`)*: `id_del_proceso`, `referencia_del_proceso`, `entidad`, `nit_entidad`, `departamento_entidad`, `ciudad_entidad`, `fase`, `estado_del_procedimiento`, `estado_resumen`, `estado_de_apertura_del_proceso`, `precio_base`, `modalidad_de_contratacion`, `codigo_principal_de_categoria`, `fecha_de_publicacion_del`, `adjudicado`, `nit_del_proveedor_adjudicado`, `urlproceso`.
   - *SECOP Integrado (`rpmr-utcd`)*: `origen` (`SECOP I`/`SECOP II`), `documento_proveedor`, `tipo_documento_proveedor`, `nom_raz_social_contratista`, `nit_de_la_entidad`, `nombre_de_la_entidad`, `valor_contrato`, `fecha_de_firma_del_contrato`, `modalidad_de_contrataci_n`, `objeto_del_proceso`, `estado_del_proceso`, `url_contrato`.
   - *PAA Detalle (`9sue-ezhx`)*: `id`, `descripcion`, `fecha_esperada_de_inicio`, `valor_total_esperado`, `modalidad`, `categorias_unspsc`, `nombre_entidad`, `nit_entidad`, `annio`, `url_proceso`.
   - *Adiciones (`cb9c-h8sn`)*: `identificador`, `id_contrato`, `tipo`, `descripcion`, `fecharegistro`.
   - *Multas y Sanciones (`it5q-hg94`)*: `id_contrato`, `nombre_entidad_creadora`, `as_codigo_proveedor_objeto`, `nombre_proveedor_objeto_de`, `valor`, `valor_pagado`, `fecha_evento`, `tipo_de_sancion`, `numero_de_acto`, `estado`.
   - *Proveedores (`qmzu-gj57`)*: `codigo`, `nombre`, `nit`, `esta_activa`, `codigo_categoria_principal`, `departamento`, `municipio`, `tipo_empresa`, `nombre_representante_legal`, `n_mero_doc_representante_legal`, `espyme`.
5. **API o método de consulta:** Socrata Open Data API (SODA v2.1 REST JSON + SoQL `$where`, `$select`, `$order`, `$limit`, `$offset`).
6. **Autenticación requerida:** Opcional para desarrollo; **`X-App-Token` gratuito obligatorio para producción** (se solicita en `datos.gov.co` para evitar *throttling* por IP compartida).
7. **Restricciones:** Límite de 50,000 registros por petición; consultas `SoQL` sobre datasets de >20M filas (`rpmr-utcd`, `f789-7hwg`) requieren filtros indexados (ej. `documento_proveedor` exacto o rangos de fecha) para evitar timeouts. Los endpoints directos OCDS (`api.colombiacompra.gov.co`) presentaron timeout/404.
8. **Frecuencia de actualización:** Diaria (verificada 2026-11-25 / 2026-11-26) para SECOP y TVEC Items; mensual para TVEC Consolidado.
9. **Calidad de los datos:** **Alta en volumen, media-alta en limpieza.** Hallazgos reales críticos:
   - El NIT puede venir con o sin dígito de verificación, con puntos/guiones o como texto `"No Definido"`.
   - `valor_del_contrato` y `valor_contrato` llegan como *strings* numéricos y requieren conversión segura a `NUMERIC(18,2)`.
   - `urlproceso` llega como objeto JSON `{"url": "..."}` en Socrata.
   - En `SECOP II Contratos` existen campos sensibles/semiprivados (ej. `n_mero_de_cuenta`, `nombre_del_banco` del contratista) que **NEXORA NO debe almacenar ni exponer** (principio de minimización, Ley 1581).
10. **Viabilidad de automatización:** **ALTA (100% viable, legal y escalable).**
11. **Limitaciones jurídicas:** Datos públicos de contratación estatal (Ley 1712 de 2014 de Transparencia). Su tratamiento masivo debe respetar principios de finalidad, veracidad y minimización de Ley 1581 de 2012 (excluir cuentas bancarias, teléfonos y correos personales innecesarios).
12. **Costos potenciales:** **$0 COP** (API pública gratuita). Solo costos propios de cómputo y almacenamiento.

---

### B. RUES — REGISTRO ÚNICO EMPRESARIAL Y SOCIAL (CONFECÁMARAS)
1. **Entidad responsable:** Confederación Colombiana de Cámaras de Comercio (Confecámaras) y 57 Cámaras de Comercio.
2. **URL oficial:** `https://www.rues.org.co/` y `datos.gov.co` (`c82u-588k`, `nb3d-v3n7`).
3. **Información disponible:**
   - *Vía Datos Abiertos (`c82u-588k` y `nb3d-v3n7`)*: 9.46M registros de Personas Naturales, Personas Jurídicas y ESAL; matrícula mercantil, cámara de comercio, razón social, número de identificación, código CIIU principal, fecha de matrícula, último año renovado, estado de matrícula (`ACTIVA`/`CANCELADA`), tipo de sociedad, organización jurídica, **indicador de inscripción RUP (`inscripcion_proponente`)**, y establecimientos/sucursales asociados.
   - *Vía Portal Web / Certificados*: Representantes legales, facultades, capital social, experiencia e indicadores financieros del RUP.
4. **Campos verificados (`c82u-588k`):** `codigo_camara`, `camara_comercio`, `matricula`, `inscripcion_proponente`, `razon_social`, `clase_identificacion`, `numero_identificacion`, `cod_ciiu_act_econ_pri`, `fecha_matricula`, `ultimo_ano_renovado`, `fecha_vigencia`, `fecha_cancelacion`, `tipo_sociedad`, `organizacion_juridica`, `categoria_matricula`, `estado_matricula`, `fecha_actualizacion`.
5. **API o método de consulta:** SODA API (`https://www.datos.gov.co/resource/c82u-588k.json`) para el extracto oficial abierto. **Confecámaras NO ofrece API REST pública gratuita en tiempo real para privados** (sus webservices/X-Road son exclusivamente para entidades públicas o convenios).
6. **Autenticación requerida:** `X-App-Token` gratuito para Datos Abiertos; convenio institucional o proveedor KYB autorizado para consultas en tiempo real.
7. **Restricciones:** El portal `rues.org.co` es para consulta manual ciudadana con carácter informativo y prohíbe extracción masiva automatizada. El dataset abierto no trae representantes legales ni detalle financiero del RUP.
8. **Frecuencia de actualización:** Mensual en `datos.gov.co` (verificada `2026-11-06`).
9. **Calidad de los datos:** Alta para identificación registral y estado de matrícula; fechas en formato `YYYYMMDD` como texto.
10. **Viabilidad de automatización:** **ALTA vía Datos Abiertos (`c82u-588k`, `nb3d-v3n7`)** para perfil registral base; **NO viable directamente vía scraping** para RUP completo o representantes legales en tiempo real.
11. **Limitaciones jurídicas:** Carácter informativo (no reemplaza Certificado de Existencia y Representación Legal con firma digital). Cumplimiento estricto de Ley 1581 para comerciantes personas naturales.
12. **Costos potenciales:** **$0 COP** vía Datos Abiertos. Certificados oficiales de Cámara de Comercio o APIs comerciales KYB (ej. Verifik/Truora/Prometiam): costo variable por consulta (~USD \$0.05–\$0.30/consulta o tarifa oficial de certificado).

---

### C. PROCURADURÍA GENERAL DE LA NACIÓN (PGN — SIRI)
1. **Entidad responsable:** Procuraduría General de la Nación (PGN).
2. **URL oficial:** `https://www.procuraduria.gov.co/`, `https://apps.procuraduria.gov.co/webcert/inicio.aspx` y `datos.gov.co` (`iaeu-rcn6`).
3. **Información disponible:**
   - *Dataset Abierto (`iaeu-rcn6` — Antecedentes de SIRI)*: 41,980 registros con `numero_siri`, `tipo_inhabilidad`, `calidad_persona`, `nombre_tipo_identificacion`, `numero_identificacion`, apellidos/nombres, `cargo`, `sanciones`, `duracion_anos/mes/dias`, `autoridad`, `fecha_efectos_juridicos`, `numero_proceso`, `entidad_sancionado`.
   - *Portal WebCert*: Certificado ordinario y especial de antecedentes disciplinarios e inhabilidades en tiempo real.
4. **API o método de consulta:** SODA API (`https://www.datos.gov.co/resource/iaeu-rcn6.json`) para cruce informativo de coincidencias. El portal WebCert **NO tiene API pública** y utiliza **CAPTCHA / pregunta de seguridad**.
5. **Autenticación requerida:** `X-App-Token` para Datos Abiertos; validación humana (CAPTCHA) en WebCert.
6. **Restricciones:** **Prohibido evadir CAPTCHA o hacer scraping sobre `apps.procuraduria.gov.co`.** El campo `numero_identificacion` en `iaeu-rcn6` contiene espacios a la derecha (`"7534386        "`), exigiendo `TRIM()` o `starts_with` en consultas SoQL.
7. **Frecuencia de actualización:** Diaria en `iaeu-rcn6` (verificada `2026-11-26`); tiempo real en WebCert.
8. **Calidad de los datos:** Buena en `iaeu-rcn6`, pero **no sustituye el certificado oficial vigente** (puede haber sanciones levantadas, prescripciones o inhabilidades especiales no reflejadas igual que en el certificado).
9. **Viabilidad de automatización:** **MEDIA-ALTA para alertas/coincidencias vía `iaeu-rcn6`** (con etiqueta obligatoria *"Coincidencia en Datos Abiertos PGN — Verificar en Certificado Oficial"*); **NO viable directamente** para certificados oficiales sin proveedor autorizado o flujo manual asistido.
10. **Limitaciones jurídicas:** **ALTO RIESGO bajo Ley 1581 de 2012 y jurisprudencia (SU-458/12, C-748/11, T-203/25).** Los antecedentes disciplinarios no pueden circularse indiscriminadamente ni presentarse como inhabilidad definitiva sin validación oficial. NEXORA debe exigir declaración de interés legítimo/autorización del titular al usuario corporativo, registrar auditoría de consulta y nunca cachear indefinidamente antecedentes negativos.
11. **Costos potenciales:** **$0 COP** vía Datos Abiertos + enlace oficial; proveedores autorizados de verificación tienen costo por consulta.

---

### D. CONTRALORÍA GENERAL DE LA REPÚBLICA (CGR — SIBOR)
1. **Entidad responsable:** Contraloría General de la República (CGR).
2. **URL oficial:** `https://www.contraloria.gov.co/` y `https://cfiscal.contraloria.gov.co/Certificados/`.
3. **Información disponible:** Boletín de Responsables Fiscales (SIBOR), certificados de antecedentes fiscales (PN y PJ) y boletines trimestrales en PDF.
4. **Campos:** Tipo y número de documento, nombre/razón social, estado en Boletín de Responsables Fiscales, código de verificación y fecha del certificado.
5. **API o método de consulta:** **No existe API pública oficial.** El dataset en Datos Abiertos (`jr8e-e8tu`) solo contiene 60 registros y está **abandonado desde marzo de 2022** (no apto para producción). El portal SIBOR exige validación humana (CAPTCHA).
6. **Autenticación requerida:** Validación CAPTCHA en portal web; sin API abierta.
7. **Restricciones:** Prohibida la evasión de CAPTCHA y scraping masivo.
8. **Frecuencia de actualización:** Tiempo real en SIBOR; trimestral en boletines PDF.
9. **Calidad de los datos:** Alta en SIBOR oficial; obsoleta en `datos.gov.co` (`jr8e-e8tu`).
10. **Viabilidad de automatización:** **BAJA / NO VIABLE directamente.** Alternativas legales: (a) Enlace directo a SIBOR desde `NEXORA VERIFY` con carga/registro auditado de constancia oficial y fecha; (b) Conector opcional a proveedor comercial autorizado en planes Business/Enterprise; (c) Ingesta opcional de boletines públicos trimestrales publicados oficialmente por la CGR (solo como referencia histórica con fecha de corte explícita).
11. **Limitaciones jurídicas:** Mismas restricciones de Hábeas Data, finalidad legítima y prohibición de presentar coincidencias no verificadas como inhabilidades fiscales.
12. **Costos potenciales:** **$0 COP** (flujo asistido oficial); costo variable si se conecta un proveedor autorizado de terceros.

---

### E. FUNCIÓN PÚBLICA (DAFP — SIGEP II)
1. **Entidad responsable:** Departamento Administrativo de la Función Pública (DAFP).
2. **URL oficial:** `https://www.funcionpublica.gov.co/` y `datos.gov.co` (`3qxn-uc22`, `h7zv-k39x`, `2jzx-383z`, `h8rs-jxum`).
3. **Información disponible:**
   - **Personas Expuestas Políticamente — PEP (`3qxn-uc22`)**: 42,678 registros con `numero_documento`, `nombre_pep`, `denominacion_cargo`, `nombre_entidad`, `fecha_vinculacion`, `fecha_desvinculacion`, `enlace_hoja_vida_sigep`.
   - **Universo de Entidades (`h7zv-k39x`)**: 6,404 entidades estatales con NIT, orden, suborden, sector, naturaleza jurídica, ubicación (lat/lon), correo institucional, representante legal y cargo.
   - **Conjunto Servidores Públicos (`2jzx-383z`)**: 272,228 registros **anonimizados** (sin cédula ni nombre; útil para analítica agregada por entidad).
4. **API o método de consulta:** SODA API en `datos.gov.co`. El directorio web de hojas de vida SIGEP II no ofrece API REST abierta documentada para consultas masivas individuales.
5. **Autenticación requerida:** `X-App-Token` gratuito para Datos Abiertos.
6. **Restricciones:** El dataset de servidores públicos (`2jzx-383z`) no permite cruce por cédula (protección de privacidad); solo `3qxn-uc22` (PEP) permite cruce determinístico por `numero_documento`.
7. **Frecuencia de actualización:** Frecuente/semanal para PEP (`2026-11-24`); mensual para Universo de Entidades (`2026-10-09`); trimestral para Servidores Públicos (`2026-10-20`).
8. **Calidad de los datos:** Alta; en PEP algunos `fecha_desvinculacion` vienen como `"NODISPONIBLE EN LA FUENTE"`.
9. **Viabilidad de automatización:** **ALTA** para PEP (`3qxn-uc22`) y Universo de Entidades (`h7zv-k39x`).
10. **Limitaciones jurídicas:** Cumplimiento Decreto 830 de 2021 (régimen PEP) y Ley 1581 de 2012. Solo publicar información pública oficial pertinente para transparencia, contratación y debida diligencia.
11. **Costos potenciales:** **$0 COP**.

---

### F. SUPERINTENDENCIA DE SOCIEDADES
1. **Entidad responsable:** Superintendencia de Sociedades.
2. **URL oficial:** `https://www.supersociedades.gov.co/`, `https://siis.ia.supersociedades.gov.co/` y `datos.gov.co` (`6hqw-m3dm`, `pfdp-zks5`, `prwj-nzxa`, `ctcp-462n`, `6cat-2gcs`).
3. **Información disponible:**
   - **Estados Financieros NIIF (Carátula, Situación Financiera, Resultados, Flujo de Efectivo)**: Millones de filas por NIT, taxonomía, periodo y concepto contable.
   - **10.000 Empresas más Grandes del País (`6cat-2gcs`)**: 50,000 filas (histórico multianual hasta corte 2025) con NIT, razón social, macrosector, CIIU, ingresos operacionales, ganancia/pérdida, activos, pasivos y patrimonio.
   - **Procesos de Insolvencia / Reorganización / Liquidación Judicial**: Disponibles en SIIS y Atlas de Insolvencia, **sin API Socrata abierta actualizada** en `datos.gov.co`.
4. **API o método de consulta:** SODA API para NIIF y 10.000 Empresas. Consulta web interactiva en SIIS para insolvencia.
5. **Autenticación requerida:** `X-App-Token` gratuito para Datos Abiertos.
6. **Restricciones:** En `6cat-2gcs`, el NIT viene con decimales (`"899999068.00"`) y los montos con símbolo `$` en miles de millones (requiere normalización cuidadosa). Los datasets NIIF están en formato *long* (concepto-valor por fila), requiriendo pivoteo en backend.
7. **Frecuencia de actualización:** Anual (reporte de cierre fiscal, publicado entre julio y septiembre).
8. **Calidad de los datos:** Alta (información financiera auditada/reportada oficialmente), con cobertura limitada a sociedades vigiladas/inspeccionadas que reportan a Supersociedades.
9. **Viabilidad de automatización:** **ALTA** para Estados Financieros NIIF y Top 10.000 Empresas; **BAJA** para procesos de insolvencia en tiempo real (requiere enlace oficial al SIIS).
10. **Limitaciones jurídicas:** Información empresarial pública de personas jurídicas (no involucra datos sensibles personales).
11. **Costos potenciales:** **$0 COP**.

---

### G. OTRAS FUENTES OFICIALES DE ALTO VALOR
| Fuente | Entidad | Dataset ID | Contenido y Valor en NEXORA | Viabilidad | Costo |
|---|---|---|---|---|---|
| **DIVIPOLA Departamentos y Municipios** | DANE | `vcjz-niiq` / `gdxc-w37w` | Catálogo geográfico oficial (33 deptos, 1,122 municipios + coordenadas lat/lon) para mapas ECharts y normalización geográfica. | **ALTA (API)** | \$0 |
| **TRM Oficial** | Superfinanciera | `32sa-8pi3` | Tasa de cambio diaria para conversión de montos contractuales a USD en reportes ejecutivos. | **ALTA (API)** | \$0 |
| **Catálogo UNSPSC** | Colombia Compra Eficiente | `datos.gov.co` / Excel CCE | Clasificador oficial de bienes y servicios para motor de oportunidades (`NEXORA OPPORTUNITIES`). | **ALTA** | \$0 |
| **Cámaras de Comercio Locales** | CCB / CCM / CCC | Portales locales | Certificados con validez jurídica; integrables solo vía convenios o proveedores autorizados. | **BAJA (Sin API abierta)** | Pago |

---

## 4. Matriz Consolidada de Viabilidad Técnica, Jurídica y Comercial

| Fuente | Módulo NEXORA | Viabilidad Técnica | Viabilidad Jurídica | Valor Comercial | Costo Directo | Decisión Fase 1 |
|---|---|---:|---:|---:|---:|---|
| **SECOP II Contratos (`jbjy-vk9h`)** | Contracts, Profile 360, Entity, Competitors | 10/10 | 10/10 | **Crítico** | \$0 | **INTEGRAR (Core)** |
| **SECOP Integrado (`rpmr-utcd`)** | Contracts, Profile 360 | 10/10 | 10/10 | **Crítico** | \$0 | **INTEGRAR (Core)** |
| **SECOP II Procesos (`p6dx-8zbt`)** | Opportunities, Monitor | 10/10 | 10/10 | **Crítico** | \$0 | **INTEGRAR (Core)** |
| **SECOP II PAA (`9sue-ezhx`)** | Opportunities, Entity | 9/10 | 10/10 | **Muy Alto** | \$0 | **INTEGRAR (Core)** |
| **SECOP II Adiciones (`cb9c-h8sn`)** | Contracts, Profile 360 | 10/10 | 10/10 | **Alto** | \$0 | **INTEGRAR (Core)** |
| **SECOP II Proveedores (`qmzu-gj57`)** | Business, Profile 360 | 10/10 | 9/10 | **Muy Alto** | \$0 | **INTEGRAR (Core)** |
| **SECOP II Multas (`it5q-hg94`)** | Verify, Profile 360 | 10/10 | 9/10 | **Alto** | \$0 | **INTEGRAR (Core)** |
| **TVEC Consolidado (`rgxm-mmea`)** | Contracts, Opportunities | 9/10 | 10/10 | **Alto** | \$0 | **INTEGRAR (Fase 5)** |
| **RUES Abierto (`c82u-588k`, `nb3d-v3n7`)** | Business, Profile 360 | 9/10 | 9/10 | **Muy Alto** | \$0 | **INTEGRAR (Fase 6)** |
| **Supersociedades NIIF + 10k (`6cat-2gcs`, `6hqw-m3dm`)** | Business, Competitors | 9/10 | 10/10 | **Muy Alto** | \$0 | **INTEGRAR (Fase 6)** |
| **DAFP Universo Entidades (`h7zv-k39x`)** | Entity, Dashboard | 10/10 | 10/10 | **Alto** | \$0 | **INTEGRAR (Fase 3/6)** |
| **DAFP PEP (`3qxn-uc22`)** | Public Profile, Verify | 10/10 | 9/10 | **Muy Alto** | \$0 | **INTEGRAR (Fase 6)** |
| **PGN SIRI Abierto (`iaeu-rcn6`)** | Verify, Profile 360 | 9/10 | 7/10* | **Alto** | \$0 | **INTEGRAR CON DISCLAIMER Y AUDITORÍA** |
| **DANE DIVIPOLA (`vcjz-niiq`, `gdxc-w37w`)** | Dashboard, Opportunities | 10/10 | 10/10 | **Alto** | \$0 | **INTEGRAR (Catálogo)** |
| **PGN WebCert (Tiempo Real)** | Verify | 2/10 (CAPTCHA) | 6/10* | Alto | \$0 manual / Pago API | **ENLACE OFICIAL + CONECTOR OPCIONAL** |
| **Contraloría SIBOR (Tiempo Real)** | Verify | 2/10 (CAPTCHA) | 6/10* | Alto | \$0 manual / Pago API | **ENLACE OFICIAL + CONECTOR OPCIONAL** |
| **RUES / RUP Certificado Completo** | Business | 3/10 (Sin API) | 9/10 | Alto | Pago | **ENLACE OFICIAL + CONECTOR OPCIONAL** |
| **Supersociedades Insolvencia (SIIS)** | Business, Verify | 3/10 (Sin API) | 10/10 | Medio-Alto | \$0 manual | **ENLACE OFICIAL AL SIIS** |

*\*Requiere controles estrictos de Ley 1581 de 2012: finalidad legítima, consentimiento cuando aplique, auditoría de acceso, no-cacheo permanente de antecedentes negativos y distinción explícita entre "Coincidencia Informativa" y "Certificado Oficial".*

---

## 5. Ranking de Fuentes de Mayor Valor para el Negocio SaaS

1. **Tier 1 (Núcleo de Valor Inmediato — Fases 3 a 5):** SECOP II Contratos (`jbjy-vk9h`), SECOP Integrado (`rpmr-utcd`), SECOP II Procesos (`p6dx-8zbt`), SECOP II Adiciones (`cb9c-h8sn`), SECOP II PAA (`9sue-ezhx`) y SECOP II Proveedores (`qmzu-gj57`). Cubren >90% de la inteligencia contractual y comercial en Colombia con actualización diaria y costo \$0.
2. **Tier 2 (Diferenciación Empresarial y Riesgo — Fase 6):** RUES Abierto (`c82u-588k`), Supersociedades Financiero (`6cat-2gcs`, `pfdp-zks5`, `prwj-nzxa`), DAFP PEP (`3qxn-uc22`), DAFP Universo de Entidades (`h7zv-k39x`), SECOP II Multas (`it5q-hg94`) y PGN SIRI Abierto (`iaeu-rcn6`). Permiten construir un verdadero **Perfil 360** que supera ampliamente a un buscador de SECOP.
3. **Tier 3 (Expansión Enterprise — Post-MVP):** Conectores opcionales (bring-your-own-key o consumo facturado) para validación en tiempo real con proveedores KYB autorizados (RUES completo, SIBOR, SIRI certificado) y expansión multi-país (ej. ChileCompra, COMPR.AR Argentina, ComprasNet Brasil).
