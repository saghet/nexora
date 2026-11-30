# NEXORA — Manual de Usuario

## 1. Navegación General
Al ingresar a la plataforma web NEXORA encontrará el menú lateral izquierdo con todos los módulos operativos:

1. **Dashboard Ejecutivo**: Panorama nacional o departamental de contratación pública en tiempo real (SECOP II). Use los filtros superiores (**Año**, **Departamento DIVIPOLA** y **Filtrar ≤ \$200M COP**) y pulse **Aplicar filtros**.
2. **NEXORA PROFILE 360**:
   - Ingrese una **Cédula**, **NIT**, **Razón Social** o **Nombre**.
   - Si ingresa un nombre o razón social, el sistema mostrará **Candidatos Nominales (No Confirmados)** para evitar errores por homonimia. Haga clic en **Abrir Perfil 360** sobre el documento exacto.
   - Revise las 6 secciones (Identificación, Información Empresarial, Historial Contractual, Verificaciones, Oportunidades y Análisis Determinístico) y descargue el informe oficial pulsando **Descargar Informe PDF**.
3. **NEXORA CONTRACTS**:
   - Ingrese la Cédula o NIT exacto del contratista o proveedor.
   - Use el botón rápido **Filtrar ≤ \$200M COP** o defina un umbral personalizado en pesos colombianos.
   - Expanda el botón de **Adiciones** en cada fila para ver modificaciones reales (`cb9c-h8sn`) o abra el expediente oficial en SECOP.
   - Exporte la consulta completa en **Excel (`.xlsx` multi-hoja: Resumen, Contratos, Adiciones)** o **CSV**.
4. **NEXORA OPPORTUNITIES**:
   - Alterne entre **Procesos Abiertos** (`p6dx-8zbt`) y **Planes de Adquisición (PAA)** (`9sue-ezhx`).
   - Filtre por palabra clave, departamento, municipio, prefijo UNSPSC o presupuesto máximo.
5. **NEXORA ENTITY**: Busque cualquier entidad estatal colombiana por nombre o NIT para analizar su presupuesto contratado, proveedores recurrentes y necesidades proyectadas en su PAA.
6. **NEXORA COMPETITORS**: Ingrese de 2 a 5 Cédulas/NITs para comparar montos, contratos y descubrir **Entidades Estatales Compartidas**.
7. **NEXORA AI**: Seleccione el proveedor de IA (**Motor Determinístico Verificado**, **Ollama local**, **DeepSeek**, **OpenAI** o **Gemini**), elija el tipo de análisis o formule una pregunta en lenguaje natural y audite cada cita `[E1..En]` en la tabla inferior de trazabilidad.
8. **NEXORA MONITOR y Acceso Multi-Empresa**:
   - Registre su organización en **Acceso Multi-Empresa** (inicia automáticamente en plan **FREE**).
   - Cree monitoreos por Contratista, Entidad o Palabra Clave y ejecute **Verificar ahora** para detectar actividad reciente en SECOP II.

## 2. Interpretación de Etiquetas de Evidencia (Ley 1581 de 2012)
- **`CONFIRMADO OFICIAL`**: Registro recuperado por identificación exacta normalizada desde un dataset oficial del Estado.
- **`COINCIDENCIA DATOS ABIERTOS`**: Registro informativo (ej. PGN SIRI `iaeu-rcn6` o Multas SECOP II `it5q-hg94`). **No sustituye el certificado oficial con firma digital**; utilice siempre el enlace directo a la sede oficial (WebCert PGN, SIBOR CGR, RUES o SIIS) para plena prueba jurídica.
- **`NOMINAL_MATCH_UNVERIFIED`**: Coincidencia por nombre pendiente de confirmación de número de documento por el usuario.
