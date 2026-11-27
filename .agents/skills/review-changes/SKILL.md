---
name: review-changes
description: Revisa cambios de código del proyecto MEF buscando defectos, regresiones, riesgos y criterios de aceptación incumplidos.
---

# Skill: revisión de cambios

## Procedimiento

1. Lee la historia y sus criterios de aceptación.
2. Inspecciona `git diff` y el contexto de los archivos modificados.
3. Comprueba errores funcionales, casos límite y regresiones.
4. Revisa manejo de excepciones, reintentos, esperas y recursos del navegador.
5. Verifica validación de entradas y consistencia del esquema de salida.
6. Comprueba pruebas relevantes y distingue pruebas ejecutadas de no ejecutadas.
7. Comprueba que no se hayan incluido cambios ajenos al alcance.

## Prioridad de hallazgos

- Crítico: pérdida de datos, exposición de secretos, publicación no autorizada o corrupción grave.
- Alto: extracción incorrecta, omisión silenciosa de registros o bloqueo frecuente.
- Medio: errores de casos límite, observabilidad insuficiente o mantenibilidad.
- Bajo: estilo, nombres o mejoras no bloqueantes.

## Formato del informe

Por cada hallazgo indica severidad, archivo y ubicación, evidencia, impacto y corrección sugerida. Si no encuentras defectos, indica el alcance revisado y las limitaciones de la revisión. No modifiques archivos durante una revisión.
