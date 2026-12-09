# Backlog del Actor MEF

> Backlog inicial y provisional. Las historias no están aprobadas para implementación hasta ser refinadas. Mantener una historia activa a la vez.

## Estados

- `PROPUESTA`: idea inicial, todavía sin refinamiento.
- `LISTA`: alcance y criterios de aceptación acordados.
- `EN CURSO`: implementación activa.
- `BLOQUEADA`: depende de información o trabajo previo.
- `HECHA`: criterios verificados y cambios revisados.

## Orden de trabajo

### Fase 0 — Comprensión del repositorio

#### MEF-00 — Auditar el repositorio original
**Estado:** HECHA  
**Objetivo:** comprender el comportamiento actual antes de modificarlo.

**Alcance:**
- Inspeccionar estructura, README, configuración y dependencias.
- Reconstruir los flujos de Municipalidades y Sectores.
- Documentar navegación, extracción, limpieza y persistencia.
- Identificar fragilidades, supuestos y riesgos de ejecución.
- Evaluar opciones de adaptación a Apify sin decidir prematuramente la tecnología.

**Criterios de aceptación:**
- Existe un mapa de módulos y responsabilidades.
- Los dos flujos de navegación están descritos.
- Se identifican dependencias y puntos frágiles con evidencia.
- Se presenta una recomendación técnica con alternativas y trade-offs.
- No se modificó el repositorio original ni se implementó código.

### Fase 1 — Esqueleto del Actor

#### MEF-01 — Crear la estructura mínima del Actor
**Estado:** HECHA  
**Objetivo:** disponer de un Actor Apify ejecutable localmente.

**Criterios de aceptación propuestos:**
- El proyecto contiene la configuración mínima requerida por Apify.
- El Actor inicia correctamente en local.
- Existe un esquema de entrada inicial validado.
- Se documentan los comandos para ejecutar y probar.

#### MEF-02 — Definir el formulario de entrada
**Estado:** HECHA  
**Objetivo:** permitir que un usuario configure una extracción sin editar código.

**Criterios de aceptación propuestos:**
- Los campos tienen etiquetas y descripciones comprensibles.
- Las opciones y dependencias entre campos reflejan las rutas reales del portal.
- Se validan valores obligatorios y combinaciones inválidas.
- Los parámetros definitivos se acuerdan después de la auditoría.

### Fase 2 — Extracción por rutas

#### MEF-03 — Ejecutar extracción de Municipalidades
**Estado:** HECHA  
**Objetivo:** completar una extracción municipal a partir de parámetros del Actor.

**Criterios de aceptación propuestos:**
- Se ejecuta una ruta municipal válida de principio a fin.
- Los registros extraídos conservan su estructura y metadatos.
- Los errores de navegación se informan claramente.
- La prueba compara resultados con el comportamiento de referencia.

#### MEF-04 — Publicar resultados en Dataset
**Estado:** HECHA  
**Objetivo:** guardar cada registro extraído en el Dataset de Apify.

**Criterios de aceptación propuestos:**
- Los registros se publican de forma estructurada.
- Se evita acumular innecesariamente todos los resultados en memoria.
- Se informa el total de registros publicados.
- Se documenta el esquema de salida.

#### MEF-05 — Ejecutar extracción de Sectores
**Estado:** HECHA  
**Objetivo:** incorporar la segunda ruta de navegación del scraper original.

**Criterios de aceptación propuestos:**
- Se ejecuta una ruta sectorial válida.
- Se conserva la relación año, sector, pliego y ejecutora.
- Se manejan errores y resultados vacíos.

### Fase 3 — Datos y robustez

#### MEF-06 — Integrar limpieza y normalización
**Estado:** HECHA  
**Objetivo:** integrar el procesamiento que actualmente realiza el módulo de limpieza.

**Criterios de aceptación propuestos:**
- Las reglas de transformación están documentadas y probadas.
- Los tipos numéricos y campos vacíos se manejan correctamente.
- Se conserva trazabilidad de los datos originales cuando sea necesario.

#### MEF-07 — Mejorar progreso y mensajes de error
**Estado:** HECHA  
**Objetivo:** hacer comprensible la ejecución para usuarios no técnicos.

**Criterios de aceptación propuestos:**
- Se informa la etapa actual y el avance cuando sea posible.
- Los errores incluyen contexto útil sin revelar información sensible.
- Una ejecución fallida deja un estado y mensaje comprensibles.

#### MEF-08 — Configurar años y opciones disponibles
**Estado:** HECHA  
**Objetivo:** evitar que el usuario tenga que modificar el código para cambiar parámetros admitidos.

**Criterios de aceptación propuestos:**
- Los años y opciones se validan contra valores realmente disponibles.
- Se define cómo actualizar opciones cuando el portal cambie.

### Fase 4 — Entrega

#### MEF-09 — Documentar y preparar publicación
**Estado:** HECHA  
**Objetivo:** dejar el Actor listo para pruebas de aceptación y publicación.

**Criterios de aceptación propuestos:**
- README con instrucciones, parámetros y ejemplos.
- Pruebas de ejecución representativas.
- Variables y secretos documentados sin incluir valores sensibles.
- Publicación realizada únicamente con autorización explícita.

### Fase 5 — Estabilización y corrección de la base

#### MEF-10 — Corregir normalización de Unidad Ejecutora y cobertura E2E de Sectores
**Estado:** HECHA  
**Objetivo:** corregir el desajuste real entre el encabezado `Unidad Ejecutora` del portal MEF y `cleaner.py`, y cubrir el flujo completo de `SECTORES` en pruebas unitarias.

**Criterios de aceptación propuestos:**
- `src/cleaner.py` separa tanto `Unidad Ejecutora` como `Ejecutora` en `Ejecutora_Codigo` y `Ejecutora_Nombre` sin dejar columnas vacías en `dataset_schema.json`.
- `tests/test_mef_scraper.py` incluye una prueba E2E de `extract_route()` para `SECTORES` con el encabezado real `Unidad Ejecutora`.
- `tests/test_cleaner.py` y `tests/test_main.py` validan el caso real `Unidad Ejecutora`.

#### MEF-11 — Robustecer navegación Selenium, multi-año y selección de Nivel de Gobierno
**Estado:** PROPUESTA  
**Objetivo:** eliminar fragilidades de navegación detectadas en el código y en el manual MEF (orden variable de niveles de gobierno, extracciones multi-año, esperas de tabla y timeouts).

**Criterios de aceptación propuestos:**
- La selección de Nivel de Gobierno identifica filas por código/texto (`E:`, `M:`, `R:`) en lugar de índice posicional `ctl01`/`ctl02`.
- Las extracciones multi-año (`startYear < endYear`) reinician limpiamente el árbol entre años y están cubiertas por pruebas.
- Existen esperas explícitas (`WebDriverWait`) antes de leer `ctl00_CPH1_Mt0` / `table.Data` y reintentos acotados tras `driver.back()` para evitar omisiones silenciosas o `StaleElementReferenceException`.
- `get_final_headers()` y `get_available_years()` manejan errores y bordes defensivamente, y `src/browser.py` configura `page_load_timeout`.

#### MEF-12 — Mejorar filtros sin tildes, resiliencia del Actor y consistencia de entrada
**Estado:** PROPUESTA  
**Objetivo:** evitar búsquedas vacías por acentos, reducir overhead de llamadas de estado en Apify y alinear validaciones con las reglas del portal.

**Criterios de aceptación propuestos:**
- `matches_filter()` normaliza tildes/diacríticos (`JUNÍN` = `JUNIN`, `EDUCACIÓN` = `EDUCACION`).
- `src/main.py` aplica throttling a `actor.set_status_message()`, protege `driver.quit()` en `finally` para no ocultar excepciones y generaliza el parámetro `route_extractor` manteniendo compatibilidad.
- Se valida `year >= 2007` para Gobiernos Locales (según Manual MEF pág. 4), se actualiza `DEFAULT_YEAR` a `2026` y se documenta `.actor/output_schema.json` en `README.md`.

### Fase 6 — Ampliación según Manual Consulta Amigable MEF

#### MEF-13 — Filtro de entidad final (`municipalities` y `ejecutoras`)
**Estado:** PROPUESTA  
**Objetivo:** permitir filtrar directamente por municipalidad o unidad ejecutora sin descargar toda la provincia o el pliego.

**Criterios de aceptación propuestos:**
- `.actor/input_schema.json` y `src/input_config.py` admiten filtros opcionales `municipalities` (para `MUNICIPALIDADES`) y `ejecutoras` (para `SECTORES`) respetando jerarquía.
- El filtrado ocurre en memoria sobre la tabla final `ctl00_CPH1_Mt0` sin clics adicionales en Selenium, soportando código/ubigeo y coincidencia parcial normalizada (ej. `ONDORES`).

#### MEF-14 — Incorporar ruta `GOBIERNOS_REGIONALES`
**Estado:** PROPUESTA  
**Objetivo:** habilitar el tercer nivel de gobierno del portal (`R: GOBIERNOS REGIONALES` → Sector → Pliego → Unidad Ejecutora).

**Criterios de aceptación propuestos:**
- Selectores de `R: GOBIERNOS REGIONALES` verificados en vivo antes de implementar.
- La ruta `GOBIERNOS_REGIONALES` extrae, limpia y publica registros con la misma calidad que `MUNICIPALIDADES` y `SECTORES`, con pruebas offline y verificación controlada en vivo.

#### MEF-15 — Filtro global `Actividad / Proyecto`, fecha de corte y glosario oficial
**Estado:** PROPUESTA  
**Objetivo:** permitir separar gasto corriente (`Actividad`) de inversión (`Proyecto`), registrar la fecha de actualización del portal y documentar los términos presupuestales para usuarios no técnicos.

**Criterios de aceptación propuestos:**
- Selector de `Actividad / Proyecto` y URL `/transparencia/Navegador/default.aspx` vs `/transparencia/mensual/` verificados en vivo.
- Parámetro opcional `activityProject` (`TODOS`, `ACTIVIDAD`, `PROYECTO`) soportado en entrada y scraping.
- Se captura y expone la fecha de última actualización del portal MEF y se incorporan moneda (PEN) y glosario oficial (`PIA`, `PIM`, `Certificación`, `Compromiso`, `Devengado`, `Girado`) en esquemas y `README.md`.

#### MEF-16 — Desglose adicional opcional de 1 dimensión (`breakdownBy`)
**Estado:** PROPUESTA  
**Objetivo:** habilitar consultas sobre las demás dimensiones del manual MEF (`Mes`, `Trimestre`, `Fuente`, `Genérica`, `Función`, `Categoría Presupuestal`) sin explosión combinatoria.

**Criterios de aceptación propuestos:**
- Se define un parámetro opcional `breakdownBy` (por defecto `NINGUNO`) con guardas de alcance (requiere filtro de entidad o `maxItems`).
- Los selectores de cada dimensión soportada se verifican en vivo y se cubren con pruebas unitarias offline antes de publicar.

## Reglas de gestión

- No implementar varias historias grandes simultáneamente.
- Antes de pasar una historia a `EN CURSO`, acordar su alcance y criterios.
- Si una historia resulta demasiado grande, dividirla en Vertical Slices menores.
- No agregar funcionalidades por iniciativa propia fuera del alcance acordado.
- Al cerrar una historia, actualizar este backlog y `MEMORY.md`.
