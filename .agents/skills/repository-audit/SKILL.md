---
name: repository-audit
description: Audita el repositorio original del scraper MEF, reconstruye sus flujos y documenta riesgos sin modificar archivos.
---

# Skill: auditoría del repositorio

## Objetivo

Obtener una comprensión verificable del scraper existente antes de diseñar su adaptación a Apify.

## Procedimiento

1. Identifica la raíz del repositorio, rama y estado de Git.
2. Inspecciona README, estructura, dependencias y puntos de entrada.
3. Lee completos los módulos de configuración, scraping y limpieza.
4. Reconstruye por separado las rutas de Municipalidades y Sectores.
5. Sigue el ciclo de navegación, selección, extracción, transformación y guardado.
6. Identifica selectores, frames, esperas, reintentos, retrocesos y manejo de excepciones.
7. Identifica acoplamientos al entorno local, como rutas absolutas y ChromeDriver instalado manualmente.
8. Evalúa compatibilidad con el entorno de Actors de Apify.
9. Presenta alternativas tecnológicas con ventajas, desventajas y riesgos.
10. Propón siguientes pasos pequeños para el backlog.

## Entregable

Presenta:
- Mapa de archivos y responsabilidades.
- Diagrama o descripción de los flujos.
- Dependencias y restricciones.
- Hallazgos confirmados y dudas pendientes.
- Riesgos priorizados.
- Recomendación de adaptación a Apify.

## Restricciones

- No edites archivos.
- No ejecutes el scraper contra el portal real sin autorización.
- No migres Selenium a Playwright por preferencia o moda.
- Cita rutas y funciones concretas como evidencia.
