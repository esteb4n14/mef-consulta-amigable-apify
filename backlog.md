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
**Estado:** PROPUESTA  
**Objetivo:** permitir que un usuario configure una extracción sin editar código.

**Criterios de aceptación propuestos:**
- Los campos tienen etiquetas y descripciones comprensibles.
- Las opciones y dependencias entre campos reflejan las rutas reales del portal.
- Se validan valores obligatorios y combinaciones inválidas.
- Los parámetros definitivos se acuerdan después de la auditoría.

### Fase 2 — Extracción por rutas

#### MEF-03 — Ejecutar extracción de Municipalidades
**Estado:** PROPUESTA  
**Objetivo:** completar una extracción municipal a partir de parámetros del Actor.

**Criterios de aceptación propuestos:**
- Se ejecuta una ruta municipal válida de principio a fin.
- Los registros extraídos conservan su estructura y metadatos.
- Los errores de navegación se informan claramente.
- La prueba compara resultados con el comportamiento de referencia.

#### MEF-04 — Publicar resultados en Dataset
**Estado:** PROPUESTA  
**Objetivo:** guardar cada registro extraído en el Dataset de Apify.

**Criterios de aceptación propuestos:**
- Los registros se publican de forma estructurada.
- Se evita acumular innecesariamente todos los resultados en memoria.
- Se informa el total de registros publicados.
- Se documenta el esquema de salida.

#### MEF-05 — Ejecutar extracción de Sectores
**Estado:** PROPUESTA  
**Objetivo:** incorporar la segunda ruta de navegación del scraper original.

**Criterios de aceptación propuestos:**
- Se ejecuta una ruta sectorial válida.
- Se conserva la relación año, sector, pliego y ejecutora.
- Se manejan errores y resultados vacíos.

### Fase 3 — Datos y robustez

#### MEF-06 — Integrar limpieza y normalización
**Estado:** PROPUESTA  
**Objetivo:** integrar el procesamiento que actualmente realiza el módulo de limpieza.

**Criterios de aceptación propuestos:**
- Las reglas de transformación están documentadas y probadas.
- Los tipos numéricos y campos vacíos se manejan correctamente.
- Se conserva trazabilidad de los datos originales cuando sea necesario.

#### MEF-07 — Mejorar progreso y mensajes de error
**Estado:** PROPUESTA  
**Objetivo:** hacer comprensible la ejecución para usuarios no técnicos.

**Criterios de aceptación propuestos:**
- Se informa la etapa actual y el avance cuando sea posible.
- Los errores incluyen contexto útil sin revelar información sensible.
- Una ejecución fallida deja un estado y mensaje comprensibles.

#### MEF-08 — Configurar años y opciones disponibles
**Estado:** PROPUESTA  
**Objetivo:** evitar que el usuario tenga que modificar el código para cambiar parámetros admitidos.

**Criterios de aceptación propuestos:**
- Los años y opciones se validan contra valores realmente disponibles.
- Se define cómo actualizar opciones cuando el portal cambie.

### Fase 4 — Entrega

#### MEF-09 — Documentar y preparar publicación
**Estado:** PROPUESTA  
**Objetivo:** dejar el Actor listo para pruebas de aceptación y publicación.

**Criterios de aceptación propuestos:**
- README con instrucciones, parámetros y ejemplos.
- Pruebas de ejecución representativas.
- Variables y secretos documentados sin incluir valores sensibles.
- Publicación realizada únicamente con autorización explícita.

## Reglas de gestión

- No implementar varias historias grandes simultáneamente.
- Antes de pasar una historia a `EN CURSO`, acordar su alcance y criterios.
- Si una historia resulta demasiado grande, dividirla en Vertical Slices menores.
- No agregar funcionalidades por iniciativa propia fuera del alcance acordado.
- Al cerrar una historia, actualizar este backlog y `MEMORY.md`.
