# Memoria del proyecto MEF

> Archivo de estado. Mantenerlo breve, verificable y actualizado. No duplicar aquí todas las instrucciones de `AGENTS.md`.

## Objetivo

Adaptar el repositorio `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` para convertirlo en un Actor de Apify sencillo de configurar y utilizar por personas sin conocimientos técnicos.

## Contexto confirmado

- El proyecto de origen es un scraper Python basado en Selenium para el portal MEF Consulta Amigable (`https://apps5.mineco.gob.pe/transparencia/mensual/`).
- Se clonó una copia de referencia en `Web-Scraping-Consulta-Amigable-MEF/` (rama `main`, commit `821fa4d`, remoto `upstream` con `push` deshabilitado).
- El código de origen (`02_src/`) separa configuración, scraping y limpieza en `a_config.py`, `b_scraper.py` y `c_cleaner.py`, más un notebook exploratorio `d_analysis.ipynb`.
- Las dos rutas implementadas en `ROUTES` son:
  - **MUNICIPALIDADES:** `level_1..4` (Gobierno Local → Municipalidades) → `level_5` (Departamento, iterable) → `level_6` (Provincia, iterable) → `level_7` (Municipalidad, tabla `ctl00_CPH1_Mt0`).
  - **SECTORES:** `level_1..2` (Gobierno Nacional) → `level_3` (Sector, iterable) → `level_4` (Pliego, iterable) → `level_5` (Ejecutora, tabla `ctl00_CPH1_Mt0`).
- El flujo original es secuencial en disco (`b_scraper.py` genera XLSX crudos en `01_data/01_raw/` y `c_cleaner.py` genera `PROCESADO_*.xlsx` en `01_data/02_processed/`).
- En la máquina local se verificó Python 3.13.17, Git 2.56.1 y Docker 28.3.2 en `PATH`; `apify.cmd` y `npm.cmd` existen en `%APPDATA%\npm` pero `node`/`apify` no están en el `PATH` actual de la shell.
- El usuario desea aprender y trabajar con agentes de IA durante la transformación.

## Metodología acordada

- Ingeniería inversa antes de modificar.
- Vertical Slice Development.
- AI Pair Programming.
- TDD selectivo.
- Backlog ligero; refinar solamente la historia activa.
- Cambios pequeños, revisión de `git diff` y commits frecuentes.

## Decisiones confirmadas

- El resultado esperado es un Actor de Apify, no una aplicación web independiente.
- No se requiere una base de datos ni un backend propio para el alcance inicial.
- Se recomienda conservar Selenium inicialmente dentro de Docker Apify para reutilizar selectores y lógica validada antes de evaluar migraciones (sin decisión definitiva cerrada hasta probar compatibilidad).
- La auditoría técnica inicial (`MEF-00`) quedó completada y aprobada sin modificar el código original.

## Hipótesis y aspectos por verificar (Fase 5 y 6)

- Comportamiento real del portal al cambiar de año en consultas multi-año y selector exacto del botón `Reiniciar` (para `MEF-11`).
- Selectores exactos de la fila `R: GOBIERNOS REGIONALES` y su navegación `Sector → Pliego → Ejecutora` en vivo (para `MEF-14`).
- Selector exacto del dropdown global `Actividad / Proyecto`, ubicación DOM de la nota `Última actualización` y equivalencia entre `/transparencia/mensual/` y `/transparencia/Navegador/default.aspx` (para `MEF-15`).
- Selectores exactos de los botones de dimensiones adicionales (`Mes`, `Trimestre`, `Fuente`, `Genérica`, `Función`, `Categoría Presupuestal`) y posible paginación en tablas grandes (para `MEF-16`).

## Hallazgos técnicos confirmados (auditoría MEF-00)

- `02_src/a_config.py`: URL, `YEARS = list(range(2024, 2026))`, `GLOBAL_SELECTORS` (`ctl00_CPH1_DrpYear`, `frame0`), `ROUTES`, `FILE_CONFIGS` y `CLEANING_CONFIGS`. Acoplado a `os.getcwd()` y a `03_config/chromedriver/chromedriver.exe` (binario Windows).
- `02_src/b_scraper.py`: Selenium sin `--headless`, selección interactiva por `input()` (`select_route`), navegación recursiva (`navigate_levels`) con `driver.back()`, acumulación completa en RAM y doble guardado en `except` + `finally` (sobrescribe el archivo final con datos parciales si ocurre error); recursión ilimitada ante `StaleElementReferenceException`; `switch_to_frame` silencia excepciones.
- `02_src/c_cleaner.py`: lee XLSX/CSV, divide columnas compuestas (`split_column` convierte a `str`), asume `Año` en columna 0 y conversión numérica fija sobre `df.columns[-8:]`.
- `requirements.txt` fija `pandas==2.2.3`, `numpy==2.2.2`, `openpyxl==3.1.5`, `selenium==4.28.1`, `requests==2.32.3` (desarrollado originalmente para Python 3.11).

## Registro de actividad

### 2026-11-27
- Se definió la metodología de trabajo incremental y se validó parcialmente el entorno local.
- Se clonó la copia de referencia en `Web-Scraping-Consulta-Amigable-MEF/` con `upstream` y `push` deshabilitado.
- Se completó y aprobó la auditoría técnica `MEF-00` en solo lectura.
- Se completó `MEF-01` (esqueleto mínimo del Actor Apify):
  - Se inicializó Git independiente en `C:\Users\PJUDICIAL\Desktop\MEF` con `.gitignore` excluyendo `Web-Scraping-Consulta-Amigable-MEF/`, `.venv_pkgs/` y `storage/`.
  - Se verificó que `.\.venv\Scripts\python.exe` falla en este equipo Windows al cargar `_ssl`/`_ctypes` (`ERROR_DLL_INIT_FAILED`); como alternativa local reproducible se instalaron `apify==4.3.0`, `pytest==9.2.0` y `pytest-asyncio==1.5.0` en `.venv_pkgs/` usando `PYTHONPATH=.\.venv_pkgs;.`.
  - Se validó construcción y ejecución en contenedor `apify/actor-python:3.13` (`Dockerfile`), `21` pruebas en `pytest` y smoke test local sin acceso al portal MEF.
- Se completó `MEF-02` (formulario de entrada completo para usuarios no técnicos):
  - `.actor/input_schema.json` y `src/input_config.py` ahora soportan `route`, `startYear`, `endYear`, filtros opcionales (`departments`, `provinces` para `MUNICIPALIDADES`; `sectors`, `pliegos` para `SECTORES`) y `maxItems`.
  - Se validan rangos de años, dependencias jerárquicas (`provinces` requiere `departments`, `pliegos` requiere `sectors`) y combinaciones cruzadas entre rutas rechazándolas con error claro.
  - Se verificaron `38` pruebas unitarias en `pytest`, smoke test local de `python -m src` y validación JSON sin cambios fuera del alcance.
- Se completó `MEF-03` (extracción de `MUNICIPALIDADES` con Selenium headless):
  - Se creó `src/routes.py`, `src/browser.py` y `src/mef_scraper.py`, manteniendo equivalencia con `a_config.py`/`b_scraper.py` pero con reintentos acotados (`max_retries=3`), errores explícitos en `switch_to_frame`, filtros flexibles por código/nombre/texto completo, límite `maxItems` y callback `on_batch`.
  - Se fijó `selenium==4.28.1` y se actualizó `Dockerfile` a la imagen oficial `apify/actor-python-selenium:3.13` (verificado arranque headless de Chrome `158.0.8127.88` dentro del contenedor).
  - En prueba controlada en vivo contra el portal MEF (año 2025, `AMAZONAS` / `0101` con `maxItems=5`, y recorrido completo de las 7 provincias de `AMAZONAS` con 84 registros), se confirmó la vigencia de `frame0`, `ctl00_CPH1_*`, `tr{i}` y `driver.back()`.
  - `47` pruebas unitarias offline aprobadas en `pytest`.
- Se completó `MEF-04` (publicación incremental en Dataset de Apify):
  - Se creó `.actor/dataset_schema.json` enlazado desde `.actor/actor.json` (`storages.dataset`) y se documentó el esquema de salida en `README.md`.
  - Se habilitó `collect_records=False` en `extract_municipalities()` y streaming seguro vía `asyncio.to_thread` + `asyncio.run_coroutine_threadsafe(actor.push_data(batch), loop).result()` en `src/main.py`, evitando acumular registros en RAM e informando total publicado (incluidos parciales ante fallo).
  - Se verificaron `47` pruebas en `pytest`, validación JSON y ejecución controlada real del Actor escribiendo 5 registros en `storage/mef04_live/datasets/default/`.
- Se completó `MEF-06` (limpieza y normalización por lote):
  - Se creó `src/cleaner.py` sin dependencias externas (`parse_numeric`, `split_code_and_name`, `clean_record`, `clean_batch`) reemplazando las columnas compuestas por `*_Codigo` y `*_Nombre`, y convirtiendo las 8 columnas numéricas a `float` (o `None` si vacías/inválidas).
  - Se integró `clean_batch()` en `src/main.py` dentro de `push_batch` antes de `actor.push_data()`.
  - `52` pruebas unitarias aprobadas en `pytest` (Python 3.13).
- Se completó `MEF-07` (progreso y mensajes de error):
  - `src/main.py` ahora actualiza `status_message` al iniciar, tras cada lote publicado, al finalizar sin resultados (con advertencia) y en fallos con contexto claro.
  - `53` pruebas unitarias aprobadas en `pytest` (Python 3.13).
- Se completó `MEF-08` (validación dinámica de años disponibles):
  - `src/mef_scraper.py` añade `get_available_years()` y valida en `extract_route()` que los años solicitados existan en `ctl00_CPH1_DrpYear`, lanzando `ValueError` con la lista de años disponibles si alguno falta.
  - `54` pruebas unitarias aprobadas en `pytest` (Python 3.13).
- Se completó `MEF-09` (documentación y preparación para publicación):
  - `.actor/dataset_schema.json` y `README.md` actualizados con el esquema normalizado, ejemplos para `MUNICIPALIDADES` y `SECTORES` y comandos en Python 3.13 / Docker.
  - `54` pruebas unitarias aprobadas en `pytest`; JSONs de `.actor/` validados. Publicación en Apify pendiente de autorización explícita.

### 2026-12-05
- Se completó `MEF-05` (extracción de `SECTORES`):
  - Se añadió `SECTORES_LEVELS` y el mapa `ROUTES` en `src/routes.py` con los selectores de Gobierno Nacional → Sector → Pliego → Ejecutora.
  - Se generalizó `extract_route()` en `src/mef_scraper.py` (manteniendo `extract_municipalities()` como alias compatible) y se habilitó `route="SECTORES"` en `src/main.py`.
  - Se verificaron `48` pruebas unitarias offline en `pytest` (Python 3.13). Pendiente prueba controlada en vivo contra el portal MEF para `SECTORES`.

### 2026-12-07 — Correcciones y ajustes de publicación
- Se agregó la sección **Origen y créditos** en `README.md` referenciando el repositorio original `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` (commit `7310a1b`).
- Se creó `.actor/output_schema.json` y se enlazó en `.actor/actor.json` (`"output": "./output_schema.json"`, commit `b06ad95`).
- Se corrigió `.actor/output_schema.json` reemplazando `actorSpecification` por `"actorOutputSchemaVersion": 1` con estructura raíz `"type": "object"` y `"properties"` para cumplir con la validación de Apify al importar desde GitHub (commit `819bedc`).

### 2026-12-08 — Auditoría de código actual y análisis del Manual Oficial MEF
- Se clonó el repositorio publicado en `C:\Users\esteb\Desktop\git\mef-consulta-amigable-apify`.
- Se analizó el manual oficial `MU_CA_seguimiento_ejecucion_ppto.pdf` (20 págs.) contrastándolo con todo el código en `src/`, `tests/` y `.actor/`.
- **Errores/debilidades confirmados en la base actual (prioridad previa a nuevas features):**
  1. `src/cleaner.py` busca `"Ejecutora"` pero el portal MEF real (y Manual pág. 8 Fig. 06) devuelve `"Unidad Ejecutora"`, dejando vacías `Ejecutora_Codigo`/`Ejecutora_Nombre` en `SECTORES`.
  2. `tests/test_mef_scraper.py` no ejecuta `extract_route()` E2E para `SECTORES`.
  3. `src/routes.py` selecciona Nivel de Gobierno por índice fijo (`ctl01`/`ctl02`), pero el manual (Fig. 01 vs Fig. 03) evidencia que el orden de `E`, `M`, `R` cambia.
  4. `src/mef_scraper.py` no reinicia limpiamente el árbol entre años en extracciones multi-año (`startYear < endYear`), no usa `WebDriverWait` antes de `extract_table_data()` (riesgo de omisión silenciosa), no reintenta lecturas tras `driver.back()`, y `get_final_headers()`/`get_available_years()` carecen de validaciones defensivas.
  5. `matches_filter()` distingue tildes (`JUNÍN` ≠ `JUNIN`); `src/main.py` llama `set_status_message()` en cada lote sin throttling y no protege `driver.quit()` en `finally`; `src/browser.py` no fija `page_load_timeout`; `input_config.py` tiene `DEFAULT_YEAR=2025` y permite `< 2007` en Gobiernos Locales (Manual pág. 4).
- **Nuevos requerimientos identificados del Manual MEF (Fase 6):**
  - Filtro de entidad final (`municipalities`/`ejecutoras`), 3er nivel de gobierno (`GOBIERNOS_REGIONALES`), filtro global `Actividad / Proyecto`, fecha de actualización del portal + verificación `/Navegador/` vs `/mensual/` + glosario oficial (pág. 20), y desglose opcional de 1 dimensión (`MES`, `TRIMESTRE`, `FUENTE`, `GENERICA`, `FUNCION`, `CATEGORIA_PRESUPUESTAL`).
- **Plan registrado en `backlog.md`:** Fase 5 (`MEF-10` a `MEF-12`, estabilización de base primero) y Fase 6 (`MEF-13` a `MEF-16`, nuevos requerimientos).
- Se implementó `MEF-10` (normalización de `Unidad Ejecutora` y cobertura E2E de `SECTORES`):
  - `src/cleaner.py` mapea `(source_field, target_prefix)` para dividir tanto `"Unidad Ejecutora"` como `"Ejecutora"` en `Ejecutora_Codigo` / `Ejecutora_Nombre`.
  - Se añadieron pruebas en `tests/test_cleaner.py`, `tests/test_main.py` y prueba E2E de `extract_route()` para `SECTORES` en `tests/test_mef_scraper.py`.
  - Verificado con `py -3.13 -m pytest -v` (`55 passed in 2.05s`, Python 3.13.17).
- Se completó `MEF-11` (robustecimiento de navegación Selenium, multi-año y Nivel de Gobierno):
  - `src/routes.py` añade `row_match` (`M:`/`GOBIERNOS LOCALES`, `M:`/`MUNICIPALIDADES`, `E:`/`GOBIERNO NACIONAL`) manteniendo `button_id` como fallback.
  - `src/mef_scraper.py` implementa `_select_matching_row()`, reinicio con `navigate_to_portal(driver, MEF_URL)` entre años (`idx > 0`), `wait_for_table()` con `WebDriverWait`, `_read_list_item()` con reintentos ante `StaleElementReferenceException` tras `driver.back()`, y validaciones defensivas en `get_final_headers()` y `get_available_years()`.
  - `src/browser.py` configura `set_page_load_timeout(30)` en `create_chrome_driver()`.
  - Verificado con `py -3.13 -m pytest -v` (`63 passed in 1.42s`, Python 3.13.17).
- Se completó `MEF-12` (filtros sin tildes, resiliencia del Actor y consistencia de entrada):
  - `src/mef_scraper.py` normaliza tildes/diacríticos en `matches_filter()`.
  - `src/main.py` aplica throttling de `5.0s` a `set_status_message()`, protege `driver.quit()` en `finally` y generaliza `route_extractor` manteniendo `municipal_extractor` como alias compatible.
  - `src/input_config.py` y `.actor/input_schema.json` actualizan `DEFAULT_YEAR = 2026` y validan `startYear >= 2007` para `MUNICIPALIDADES`; `README.md` documenta `.actor/output_schema.json`.
  - Verificado con `py -3.13 -m pytest -v` (`66 passed`) y validación JSON de `.actor/*.json`.
- Se completó `MEF-13` (filtro de entidad final `municipalities` y `ejecutoras`):
  - `.actor/input_schema.json`, `src/input_config.py` y `src/main.py` añaden `municipalities` (requiere `provinces`) y `ejecutoras` (requiere `pliegos`).
  - `src/routes.py` y `src/mef_scraper.py` (`matches_entity_filter`) filtran en memoria sobre `ctl00_CPH1_Mt0` por ubigeo/código o coincidencia parcial sin tildes, sin clics adicionales en Selenium.
  - Verificado con `py -3.13 -m pytest -v` (`70 passed`) y validación JSON de `.actor/*.json`.
- Siguiente paso: commit si el usuario lo solicita y refinar `MEF-14` (`GOBIERNOS_REGIONALES`, requiere verificación de selectores en vivo).
