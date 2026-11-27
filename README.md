# Actor Apify — MEF Consulta Amigable

Adaptación incremental del scraper `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` a un Actor de Apify para usuarios sin conocimientos técnicos.

> Estado actual: **MEF-01** (estructura mínima ejecutable en local y validación inicial de entrada; sin scraping real contra el portal MEF todavía).

## Estructura del proyecto

- `.actor/actor.json`: configuración del Actor Apify.
- `.actor/input_schema.json`: esquema de entrada inicial (`route`, `years`).
- `src/`: código del Actor (`input_config.py`, `main.py`, `__main__.py`).
- `tests/`: pruebas unitarias con `pytest`.
- `Dockerfile`, `requirements.txt`, `requirements-dev.txt`: entorno reproducible en Python 3.13.
- `Web-Scraping-Consulta-Amigable-MEF/`: copia local de referencia (solo lectura, excluida de Git).

## Configuración local en Windows (Python 3.13)

En entornos Windows donde los ejecutables de `.venv\Scripts` estén bloqueados para cargar DLLs (`_ssl`/`_ctypes`), instala las dependencias en un directorio local aislado `.venv_pkgs` e indica `PYTHONPATH`:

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
Opcionalmente crea `storage\key_value_stores\default\INPUT.json` con:
```json
{
  "route": "MUNICIPALIDADES",
  "years": [2025]
}
```
Y ejecuta:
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
