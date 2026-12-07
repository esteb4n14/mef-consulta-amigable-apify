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

## Hipótesis y aspectos por verificar

- Compatibilidad real de Selenium + Chrome/ChromeDriver con la imagen Docker de Apify y Python 3.13.
- Vigencia actual de selectores (`frame0`, `ctl00_CPH1_*`, filas `tr{i}`) y comportamiento de `driver.back()` en el portal MEF en vivo.
- Formato final de los registros y estrategia de publicación incremental en Dataset de Apify.
- Parámetros definitivos que deben exponerse en el formulario de entrada del Actor.
- Dependencias definitivas fijadas y verificadas en Python 3.13.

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
