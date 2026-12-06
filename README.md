# Actor Apify — MEF Consulta Amigable

Adaptación incremental del scraper `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` a un Actor de Apify para usuarios sin conocimientos técnicos.

> Estado actual: **MEF-09** (listo para pruebas de aceptación y publicación: rutas `MUNICIPALIDADES` y `SECTORES` habilitadas, limpieza/normalización por lote, mensajes de progreso y validación dinámica de años contra el portal MEF).

## Estructura del proyecto

- `.actor/actor.json`: configuración del Actor Apify y referencia a `dataset_schema.json`.
- `.actor/input_schema.json`: formulario de entrada para usuarios no técnicos.
- `.actor/dataset_schema.json`: esquema y vista de tabla del Dataset de salida normalizado.
- `src/`: código del Actor (`input_config.py`, `routes.py`, `browser.py`, `mef_scraper.py`, `cleaner.py`, `main.py`, `__main__.py`).
- `tests/`: pruebas unitarias con `pytest`.
- `Dockerfile`, `requirements.txt`, `requirements-dev.txt`: entorno reproducible en Python 3.13 con `apify/actor-python-selenium:3.13`.
- `Web-Scraping-Consulta-Amigable-MEF/`: copia local de referencia (solo lectura, excluida de Git).

## Parámetros de entrada (`INPUT.json`)

- `route` *(obligatorio)*: `"MUNICIPALIDADES"` o `"SECTORES"`.
- `startYear`, `endYear` *(obligatorios)*: rango inclusivo de años fiscales (`startYear <= endYear`). La disponibilidad real de los años se valida dinámicamente contra el selector del portal MEF al iniciar la ejecución.
- `departments`, `provinces` *(opcionales, solo `MUNICIPALIDADES`)*: filtros jerárquicos (coincidencia por código, nombre o texto completo); `provinces` requiere indicar al menos un departamento en `departments`.
- `sectors`, `pliegos` *(opcionales, solo `SECTORES`)*: filtros jerárquicos; `pliegos` requiere indicar al menos un sector en `sectors`.
- `maxItems` *(opcional)*: límite máximo de registros a extraer (`>= 1`).

### Ejemplos de configuración acotada

**Municipalidades:**
```json
{
  "route": "MUNICIPALIDADES",
  "startYear": 2025,
  "endYear": 2025,
  "departments": ["AMAZONAS"],
  "maxItems": 5
}
```

**Sectores:**
```json
{
  "route": "SECTORES",
  "startYear": 2025,
  "endYear": 2025,
  "sectors": ["01"],
  "maxItems": 5
}
```

## Esquema de salida (Dataset de Apify)

Cada registro publicado en el Dataset se normaliza por lote:
- Las columnas jerárquicas se separan en `*_Codigo` (`string`) y `*_Nombre` (`string`):
  - En `MUNICIPALIDADES`: `Departamento_Codigo`, `Departamento_Nombre`, `Provincia_Codigo`, `Provincia_Nombre`, `Municipalidad_Codigo`, `Municipalidad_Nombre`.
  - En `SECTORES`: `Sector_Codigo`, `Sector_Nombre`, `Pliego_Codigo`, `Pliego_Nombre`, `Ejecutora_Codigo`, `Ejecutora_Nombre`.
- `Año` (`integer`).
- Montos y avance (`number` o `null` si está vacío): `PIA`, `PIM`, `Certificación`, `Compromiso Anual`, `Atención de Compromiso Mensual`, `Devengado`, `Girado`, `Avance %`.

## Configuración local en Windows (Python 3.13)

```powershell
py -3.13 -m pip install --target .\.venv_pkgs -r requirements-dev.txt
$env:PYTHONPATH = ".\.venv_pkgs;."
```

## Comandos de prueba y ejecución

### Ejecutar pruebas automatizadas (offline)
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
py -3.13 -m pytest -q
```

### Ejecutar el Actor en local (guarda resultados en `storage/datasets/default/`)
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
$env:APIFY_LOCAL_STORAGE_DIR = ".\storage"
py -3.13 -m src
```

### Construir y probar con Docker (`apify/actor-python-selenium:3.13`)
```powershell
docker build -t mef-actor:dev .
docker run --rm -e APIFY_LOCAL_STORAGE_DIR=/tmp/storage mef-actor:dev
```

## Licencia

Este proyecto se distribuye bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
