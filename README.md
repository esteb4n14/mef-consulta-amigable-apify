# Actor Apify — MEF Consulta Amigable

Adaptación incremental del scraper `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` a un Actor de Apify para usuarios sin conocimientos técnicos.

> Estado actual: **MEF-02** (formulario de entrada configurado y validado con filtros jerárquicos por ruta y rango de años; extracción real contra el portal MEF pendiente para `MEF-03` y `MEF-05`).

## Estructura del proyecto

- `.actor/actor.json`: configuración del Actor Apify.
- `.actor/input_schema.json`: formulario de entrada para usuarios no técnicos.
- `src/`: código del Actor (`input_config.py`, `main.py`, `__main__.py`).
- `tests/`: pruebas unitarias con `pytest`.
- `Dockerfile`, `requirements.txt`, `requirements-dev.txt`: entorno reproducible en Python 3.13.
- `Web-Scraping-Consulta-Amigable-MEF/`: copia local de referencia (solo lectura, excluida de Git).

## Parámetros de entrada (`INPUT.json`)

- `route` *(obligatorio)*: `"MUNICIPALIDADES"` o `"SECTORES"`.
- `startYear`, `endYear` *(obligatorios)*: rango inclusivo de años fiscales (`startYear <= endYear`).
- `departments`, `provinces` *(opcionales, solo `MUNICIPALIDADES`)*: filtros jerárquicos; `provinces` requiere indicar al menos un departamento en `departments`.
- `sectors`, `pliegos` *(opcionales, solo `SECTORES`)*: filtros jerárquicos; `pliegos` requiere indicar al menos un sector en `sectors`.
- `maxItems` *(opcional)*: límite máximo de registros a extraer (`>= 1`).

### Ejemplos de configuración

Municipalidades (acotado por departamento):
```json
{
  "route": "MUNICIPALIDADES",
  "startYear": 2024,
  "endYear": 2025,
  "departments": ["AMAZONAS"],
  "maxItems": 50
}
```

Sectores (sin filtros):
```json
{
  "route": "SECTORES",
  "startYear": 2025,
  "endYear": 2025
}
```

## Configuración local en Windows (Python 3.13)

En entornos Windows donde los ejecutables de `.venv\Scripts` estén bloqueados para cargar DLLs (`_ssl`/`_ctypes`), instala las dependencias en `.venv_pkgs` e indica `PYTHONPATH`:

```powershell
python -m pip install --target .\.venv_pkgs -r requirements-dev.txt
$env:PYTHONPATH = ".\.venv_pkgs;."
```

## Comandos de prueba y ejecución

### Ejecutar pruebas automatizadas
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
python -m pytest -v
```

### Ejecutar el Actor en local (sin acceder al portal MEF)
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
$env:APIFY_LOCAL_STORAGE_DIR = ".\storage"
python -m src
```

### Construir y probar con Docker
```powershell
docker build -t mef-actor:dev .
docker run --rm -e APIFY_LOCAL_STORAGE_DIR=/tmp/storage mef-actor:dev
```
