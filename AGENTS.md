# Instrucciones del proyecto MEF

## 1. Propósito

Convertir el repositorio `AlexEvanan/Web-Scraping-Consulta-Amigable-MEF` en un Actor de Apify que permita a personas sin conocimientos técnicos configurar y ejecutar extracciones de información del portal MEF Consulta Amigable.

El objetivo inicial es comprender y adaptar el scraper existente, no crear un scraper desde cero ni construir una aplicación independiente.

## 2. Estado y fuente de verdad

- `MEMORY.md` contiene el estado confirmado del proyecto, decisiones tomadas, hallazgos y cuestiones pendientes.
- `backlog.md` contiene las historias de usuario y su estado.
- El código existente y la documentación del repositorio original son la fuente para describir el comportamiento actual.
- No conviertas hipótesis en hechos. Marca claramente lo que está confirmado, lo que se infiere y lo que falta verificar.
- Actualiza `MEMORY.md` y `backlog.md` cuando una tarea produzca una decisión o cambio relevante.

## 3. Metodología de trabajo

Utiliza este ciclo:

1. Seleccionar una historia pequeña del backlog.
2. Revisar el código y el contexto relacionado.
3. Refinar la historia: objetivo, alcance, criterios de aceptación, riesgos y pruebas.
4. Presentar un plan breve antes de implementar cuando la tarea tenga impacto en varios archivos o componentes.
5. Implementar una Vertical Slice funcional, evitando cambios no relacionados.
6. Ejecutar las pruebas y verificaciones pertinentes.
7. Revisar `git diff`, actualizar la documentación y cerrar la historia.

Principios:
- Ingeniería inversa antes de migrar.
- Desarrollo incremental mediante Vertical Slices.
- AI Pair Programming: el agente propone y ejecuta; el usuario conserva las decisiones de producto y arquitectura.
- TDD selectivo para navegación, extracción, transformación y publicación de datos.
- Evita SDD completo, especificaciones extensas y planificación anticipada de todo el producto.

## 4. Límites obligatorios

- No modificar el repositorio original remoto ni sobrescribirlo.
- Trabajar en una copia o repositorio independiente.
- Durante la auditoría inicial, no modificar código.
- No migrar Selenium a Playwright sin comparar compatibilidad, estabilidad, complejidad y resultados.
- No cambiar la lógica de extracción existente sin explicar el motivo y verificar equivalencia.
- No introducir bases de datos, backend propio, API propia, frontend separado, autenticación o microservicios salvo decisión expresa del usuario.
- Utilizar las capacidades de Apify (Actor input, Dataset, Key-Value Store, logs y ejecución) antes de proponer infraestructura adicional.
- No inventar selectores, rutas, campos, resultados ni comportamiento del portal MEF.
- No exponer credenciales, cookies, tokens ni datos sensibles en logs, código o documentación.
- No ejecutar comandos destructivos, borrar datos, cambiar permisos globales ni publicar el Actor sin autorización explícita.

## 5. Criterios técnicos

- Mantén el código modular y con responsabilidades claras.
- Prefiere soluciones simples y mantenibles.
- Conserva la compatibilidad con Python 3.13 mientras no exista una razón comprobada para cambiarla.
- Fija y documenta versiones de dependencias cuando se establezca el entorno reproducible.
- Valida los parámetros de entrada antes de iniciar la navegación.
- Registra progreso y errores con mensajes comprensibles para usuarios no técnicos.
- Separa extracción, transformación y publicación de resultados.
- No asumas que un Dataset de Apify reemplaza una base de datos relacional; es almacenamiento de resultados estructurados de una ejecución.

## 6. Calidad y verificación

Antes de considerar terminada una historia:
- Verifica sus criterios de aceptación.
- Ejecuta las pruebas relevantes.
- Comprueba manejo de errores y casos límite razonables.
- Revisa que no haya cambios ajenos al alcance.
- Resume archivos modificados, comandos ejecutados, resultados y limitaciones.
- Indica explícitamente cualquier prueba que no se haya podido ejecutar.

No afirmes que una prueba pasó si no se ejecutó.

## 7. Comunicación

Responde en español, de forma directa y técnica.
Explica decisiones que afecten arquitectura, dependencias, alcance o comportamiento.
Si falta información que pueda cambiar significativamente la implementación, pregunta antes de asumir.
No solicites confirmación para cada operación rutinaria de lectura, análisis o edición dentro del alcance aprobado; sí respeta los límites de seguridad y publicación establecidos arriba.
