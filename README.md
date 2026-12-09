# Actor Apify — MEF Consulta Amigable

Extrae de forma automática la ejecución del gasto público del portal **Consulta Amigable** del Ministerio de Economía y Finanzas (MEF) de Perú y guarda los resultados listos para analizar en Excel, CSV o JSON.

---

## Parte 1: Guía rápida para usuarios

No necesitas saber programar para usar este Actor. Solo completa el formulario de entrada en Apify (o `INPUT.json`) siguiendo estos pasos:

### 1. Elige qué nivel de gobierno quieres consultar (`route`)
- **`MUNICIPALIDADES`** *(Gobiernos Locales)*: municipalidades provinciales y distritales (disponible desde **2007**).
- **`SECTORES`** *(Gobierno Nacional)*: ministerios, pliegos y unidades ejecutoras (disponible desde **2000**).
- **`GOBIERNOS_REGIONALES`**: gobiernos regionales y sus unidades ejecutoras.

### 2. Elige el rango de años (`startYear` y `endYear`)
- Por defecto consulta el año **`2026`**.
- Puedes consultar un solo año (`startYear: 2025`, `endYear: 2025`) o varios años seguidos (`startYear: 2024`, `endYear: 2025`).

### 3. (Opcional) Separa gasto corriente de inversión (`activityProject`)
- **`TODOS`** *(por defecto)*: incluye actividades y proyectos.
- **`ACTIVIDAD`**: solo gasto corriente.
- **`PROYECTO`**: solo proyectos de inversión.

### 4. (Opcional) Filtra exactamente lo que necesitas
Si dejas los filtros vacíos, se descargará todo el nivel elegido (puede tardar varios minutos). Puedes filtrar por código o por nombre (no importa si escribes con o sin tildes):

- **Si elegiste `MUNICIPALIDADES`:**
  - `departments`: ej. `["AMAZONAS"]` o `["JUNIN"]`
  - `provinces` *(requiere `departments`)*: ej. `["0101"]` o `["CHACHAPOYAS"]`
  - `municipalities` *(requiere `provinces`)*: acepta ubigeo/código o nombre parcial, ej. `["ASUNCION"]` o `["010102"]`

> **Nota sobre la jerarquía territorial del Perú (`MUNICIPALIDADES` vs `GOBIERNOS_REGIONALES`):**
> - En el portal MEF, el nivel **Municipalidades** agrupa tanto a la **Municipalidad Provincial** (196 provincias) como a las **Municipalidades Distritales** (más de 1,890 distritos; en la práctica, las municipalidades son equivalentes a los **distritos** más la provincial de cada provincia).
> - **Jerarquía:** País (Gobierno Nacional) → Departamento / Gobierno Regional (24 departamentos + Callao) → Provincia (Municipalidad Provincial) → Distrito (Municipalidad Distrital).
> - **Departamentos vs. Regiones:** el *Departamento* es la circunscripción geográfica; el *Gobierno Regional (GORE)* es la entidad gestora (tras el referéndum de 2005 se creó un GORE por departamento, por lo que coloquialmente se les llama "regiones").
> - **Excepciones:** el **Callao** es Provincia Constitucional con su propio Gobierno Regional; **Lima** se divide en *Lima Metropolitana* (la Municipalidad Metropolitana de Lima cumple funciones de GORE) y *Lima Provincias* (las otras 9 provincias, administradas por el Gobierno Regional de Lima).
> - **Diferencia de competencias:** el **Gobierno Regional** gestiona obras e infraestructura interprovincial (hospitales regionales, carreteras, UGEL/DRE, agricultura); las **Municipalidades** gestionan servicios locales cotidianos (limpieza, parques, serenazgo, licencias, arbitrios/predial y obras vecinales).
- **Si elegiste `SECTORES` o `GOBIERNOS_REGIONALES`:**
  - `sectors`: ej. `["01"]` o `["99"]`
  - `pliegos` *(requiere `sectors`)*: ej. `["001"]` o `["440"]`
  - `ejecutoras` *(requiere `pliegos`)*: acepta código o nombre parcial, ej. `["001-721"]` o `["SEDE CENTRAL"]`

### 5. (Opcional) Desglose adicional (`breakdownBy`) y límite (`maxItems`)
- `breakdownBy`: por defecto `NINGUNO` (resumen por entidad). Si quieres ver el detalle por **`MES`**, **`TRIMESTRE`**, **`FUENTE`**, **`GENERICA`**, **`FUNCION`** o **`CATEGORIA_PRESUPUESTAL`**, debes indicar también un filtro de entidad (`municipalities` / `ejecutoras`) o un límite `maxItems`.
- `maxItems`: número máximo de registros a extraer (muy útil para hacer pruebas rápidas, por ejemplo `5`).

### Ejemplos listos para usar

**Municipalidades (solo proyectos de una municipalidad):**
```json
{
  "route": "MUNICIPALIDADES",
  "startYear": 2025,
  "endYear": 2025,
  "activityProject": "PROYECTO",
  "departments": ["AMAZONAS"],
  "provinces": ["0101"],
  "municipalities": ["ASUNCION"]
}
```

**Gobiernos Regionales (desglosado por Fuente de Financiamiento):**
```json
{
  "route": "GOBIERNOS_REGIONALES",
  "startYear": 2025,
  "endYear": 2025,
  "sectors": ["99"],
  "pliegos": ["440"],
  "ejecutoras": ["001-721"],
  "breakdownBy": "FUENTE",
  "maxItems": 5
}
```

### ¿Qué datos obtendrás?

Cada fila del Dataset incluye:
- **Contexto:** `Año`, `Moneda` (`"PEN"` — Soles), `Fecha_Actualizacion_Portal` (fecha de corte publicada por el MEF) y códigos/nombres separados (`*_Codigo`, `*_Nombre`).
- **Desglose opcional (si usaste `breakdownBy`):** `Mes`, `Trimestre`, `Fuente de Financiamiento`, `Genérica`, `Función` o `Categoría Presupuestal`.
- **Montos y avance** *(expresados en Soles / PEN como números puros sin comas ni símbolo `S/` para que puedas sumarlos o graficarlos directamente en Excel o Power BI)*:
  - **PIA (Presupuesto Institucional de Apertura):** presupuesto inicial aprobado para el año fiscal.
  - **PIM (Presupuesto Institucional Modificado):** presupuesto actualizado tras incorporaciones o modificaciones durante el año.
  - **Certificación:** reserva de crédito presupuestario previa a comprometer un gasto.
  - **Compromiso Anual:** acuerdo de realización de gasto aprobado con cargo al presupuesto anual.
  - **Atención de Compromiso Mensual:** monto del compromiso programado/atendido para el mes.
  - **Devengado:** obligación de pago reconocida una vez acreditada la entrega del bien o prestación del servicio.
  - **Girado:** autorización de pago emitida para cancelar el gasto devengado.
  - **Avance %:** porcentaje de ejecución presupuestal (`Devengado / PIM * 100`).

Todos estos campos se muestran también en la vista `overview` del Dataset en Apify.

---

## Parte 2: Documentación técnica (desarrolladores)

Actor de Apify en **Python 3.13** y **Selenium headless** (`apify/actor-python-selenium:3.13`).

### Arquitectura y estructura

- `.actor/actor.json`: configuración del Actor Apify y enlace a los esquemas.
- `.actor/input_schema.json`: definición del formulario de entrada.
- `.actor/dataset_schema.json`: esquema y vista `overview` del Dataset de salida.
- `.actor/output_schema.json`: definición de la salida estructurada del Actor en Apify.
- `src/input_config.py`: validación de parámetros, rangos de años y dependencias jerárquicas.
- `src/routes.py`: definición declarativa de URL, selectores, rutas (`MUNICIPALIDADES`, `SECTORES`, `GOBIERNOS_REGIONALES`) y dimensiones de desglose (`breakdownBy`).
- `src/browser.py`: configuración de Chrome headless y `page_load_timeout` para Selenium.
- `src/mef_scraper.py`: navegación por niveles, selección por texto (`E:`, `M:`, `R:`), validación dinámica de años, reinicio entre años, reintentos acotados y extracción por lotes.
- `src/cleaner.py`: normalización por lote (separación de códigos/nombres y conversión numérica sin dependencias externas).
- `src/main.py`: orquestación asíncrona, streaming incremental al Dataset (`push_data`), throttling de `set_status_message()` y cierre seguro del navegador.
- `tests/`: suite de pruebas unitarias offline con `pytest`.
- `Dockerfile`, `requirements.txt`, `requirements-dev.txt`: entorno reproducible.

### Pruebas y ejecución local (Windows / PowerShell)

**Instalar dependencias de desarrollo:**
```powershell
py -3.13 -m pip install --target .\.venv_pkgs -r requirements-dev.txt
$env:PYTHONPATH = ".\.venv_pkgs;."
```

**Ejecutar pruebas unitarias:**
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
py -3.13 -m pytest -q
```

**Ejecutar el Actor en local:**
```powershell
$env:PYTHONPATH = ".\.venv_pkgs;."
$env:APIFY_LOCAL_STORAGE_DIR = ".\storage"
py -3.13 -m src
```

**Construir y ejecutar con Docker (100% local, sin costo en Apify):**
```powershell
docker build -t mef-actor:dev .
docker run --rm -v "${PWD}\storage:/tmp/storage" -e APIFY_LOCAL_STORAGE_DIR=/tmp/storage mef-actor:dev
```

---

## Origen y créditos

Este Actor está basado en el proyecto original [AlexEvanan/Web-Scraping-Consulta-Amigable-MEF](https://github.com/AlexEvanan/Web-Scraping-Consulta-Amigable-MEF), desarrollado por **Alex Evanan**, del cual se tomaron como base la estructura de rutas, los selectores del portal MEF y la lógica de extracción y limpieza.

La adaptación a Actor de Apify, refactorización incremental, pruebas y documentación se desarrollaron usando **Google Antigravity CLI** y **Gemini**, apoyados en una arquitectura de **agentes, rules y skills** configurada en `.agents/`.

## Licencia

Este proyecto se distribuye bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
