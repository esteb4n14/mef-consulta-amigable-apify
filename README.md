# Actor Apify — MEF Consulta Amigable

Actor de Apify en Python 3.13 y Selenium headless para extraer, normalizar y publicar en Dataset la ejecución del gasto público del portal **Consulta Amigable** del Ministerio de Economía y Finanzas (MEF) de Perú.

## Arquitectura y estructura

- `.actor/actor.json`: configuración del Actor Apify y enlace al esquema de entrada y salida.
- `.actor/input_schema.json`: definición del formulario de entrada.
- `.actor/dataset_schema.json`: esquema y vista de tabla del Dataset de salida.
- `.actor/output_schema.json`: definición de la salida estructurada del Actor en Apify.
- `src/input_config.py`: validación de parámetros y dependencias jerárquicas entre filtros.
- `src/routes.py`: definición declarativa de URL, selectores y niveles para `MUNICIPALIDADES`, `SECTORES` y `GOBIERNOS_REGIONALES`.
- `src/browser.py`: configuración de Chrome headless para Selenium.
- `src/mef_scraper.py`: navegación por niveles, validación dinámica de años disponibles, reintentos acotados y extracción por lotes.
- `src/cleaner.py`: normalización por lote (separación de códigos/nombres y conversión numérica sin dependencias externas).
- `src/main.py`: orquestación asíncrona, streaming incremental al Dataset (`push_data`), mensajes de estado y manejo de errores.
- `tests/`: suite de pruebas unitarias con `pytest`.
- `Dockerfile`, `requirements.txt`, `requirements-dev.txt`: entorno reproducible basado en `apify/actor-python-selenium:3.13`.

## Parámetros de entrada (`INPUT.json`)

- `route` *(obligatorio)*: `"MUNICIPALIDADES"`, `"SECTORES"` o `"GOBIERNOS_REGIONALES"`.
- `startYear`, `endYear` *(obligatorios)*: rango inclusivo de años fiscales (`startYear <= endYear`). La disponibilidad real se valida dinámicamente contra el selector de años del portal MEF.
- `activityProject` *(opcional, default `"TODOS"`)*: `"TODOS"`, `"ACTIVIDAD"` (gasto corriente) o `"PROYECTO"` (inversión).
- `breakdownBy` *(opcional, default `"NINGUNO"`)*: desglose adicional de 1 dimensión dentro de la entidad final (`"MES"`, `"TRIMESTRE"`, `"FUENTE"`, `"GENERICA"`, `"FUNCION"`, `"CATEGORIA_PRESUPUESTAL"`). Requiere filtro de entidad (`municipalities`/`ejecutoras`) o `maxItems`.
- `departments`, `provinces`, `municipalities` *(opcionales, solo `MUNICIPALIDADES`)*: filtros jerárquicos por código, nombre o texto completo; `provinces` requiere `departments`, y `municipalities` (soporta ubigeo/código o nombre parcial) requiere `provinces`.
- `sectors`, `pliegos`, `ejecutoras` *(opcionales, solo `SECTORES` y `GOBIERNOS_REGIONALES`)*: filtros jerárquicos; `pliegos` requiere `sectors`, y `ejecutoras` (soporta código o nombre parcial) requiere `pliegos`.
- `maxItems` *(opcional)*: límite máximo de registros a extraer (`>= 1`).

### Ejemplos de configuración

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

## Esquema de salida (Dataset)

Cada registro publicado en el Dataset se normaliza por lote:
- Columnas jerárquicas separadas en `*_Codigo` (`string`) y `*_Nombre` (`string`):
  - `MUNICIPALIDADES`: `Departamento_Codigo`, `Departamento_Nombre`, `Provincia_Codigo`, `Provincia_Nombre`, `Municipalidad_Codigo`, `Municipalidad_Nombre`.
  - `SECTORES` y `GOBIERNOS_REGIONALES`: `Sector_Codigo`, `Sector_Nombre`, `Pliego_Codigo`, `Pliego_Nombre`, `Ejecutora_Codigo`, `Ejecutora_Nombre`.
- `Año` (`integer`), `Moneda` (`string`, `"PEN"` — Soles) y `Fecha_Actualizacion_Portal` (`string` o `null`, fecha de corte informada por el portal MEF).
- Columna de desglose opcional (según `breakdownBy`): `Mes`, `Trimestre`, `Fuente de Financiamiento`, `Genérica`, `Función` o `Categoría Presupuestal`.
- Montos y avance (`number` o `null` si está vacío, expresados en Soles / PEN como números puros sin comas ni símbolo de moneda para facilitar su uso en Excel/BI): `PIA`, `PIM`, `Certificación`, `Compromiso Anual`, `Atención de Compromiso Mensual`, `Devengado`, `Girado`, `Avance %`. Todos estos campos se muestran también en la vista `overview` del Dataset en Apify.

### Glosario presupuestal oficial (MEF)

- **PIA (Presupuesto Institucional de Apertura):** presupuesto inicial aprobado para el año fiscal.
- **PIM (Presupuesto Institucional Modificado):** presupuesto actualizado tras incorporaciones o modificaciones durante el año.
- **Certificación:** reserva de crédito presupuestario previa a comprometer un gasto.
- **Compromiso Anual:** acuerdo de realización de gasto aprobado con cargo al presupuesto anual.
- **Atención de Compromiso Mensual:** monto del compromiso programado/atendido para el mes.
- **Devengado:** obligación de pago reconocida una vez acreditada la entrega del bien o prestación del servicio.
- **Girado:** autorización de pago emitida para cancelar el gasto devengado.
- **Avance %:** porcentaje de ejecución presupuestal (`Devengado / PIM * 100`).

## Pruebas y ejecución local

### Instalar dependencias de desarrollo (Windows / Python 3.13)
```powershell
py -3.13 -m pip install --target .\.venv_pkgs -r requirements-dev.txt
$env:PYTHONPATH = ".\.venv_pkgs;."
```

### Ejecutar pruebas unitarias
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
py -3.13 -m pytest -q
```

### Ejecutar el Actor en local
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
$env:APIFY_LOCAL_STORAGE_DIR = ".\storage"
py -3.13 -m src
```

### Construir y ejecutar con Docker
```powershell
docker build -t mef-actor:dev .
docker run --rm -e APIFY_LOCAL_STORAGE_DIR=/tmp/storage mef-actor:dev
```

## Origen y créditos

Este Actor está basado en el proyecto original [AlexEvanan/Web-Scraping-Consulta-Amigable-MEF](https://github.com/AlexEvanan/Web-Scraping-Consulta-Amigable-MEF), desarrollado por **Alex Evanan**, del cual se tomaron como base la estructura de rutas, los selectores del portal MEF y la lógica de extracción y limpieza.

## Licencia

Este proyecto se distribuye bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
