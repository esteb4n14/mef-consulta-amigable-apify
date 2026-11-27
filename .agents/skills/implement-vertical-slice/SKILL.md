---
name: implement-vertical-slice
description: Implementa una historia MEF refinada y aprobada mediante un cambio pequeño, probado y revisable.
---

# Skill: implementar Vertical Slice

## Precondiciones

- La historia existe en `backlog.md`.
- Sus criterios de aceptación están definidos.
- El alcance de implementación está aprobado.
- Se conoce el estado actual del repositorio.

## Procedimiento

1. Revisa instrucciones, memoria, backlog y código afectado.
2. Comprueba `git status` para detectar cambios previos del usuario.
3. Define la prueba mínima que verifica el comportamiento.
4. Implementa el cambio más pequeño que satisfaga los criterios.
5. Ejecuta pruebas específicas y verificaciones pertinentes.
6. Corrige fallos atribuibles al cambio sin ampliar el alcance.
7. Revisa `git diff` y busca efectos colaterales.
8. Actualiza documentación, memoria y backlog cuando corresponda.

## Límites

- No reescribas módulos completos si basta con un cambio localizado.
- No cambies tecnología, arquitectura o contratos de datos sin justificarlo.
- No modifiques pruebas para ocultar un defecto de implementación.
- No hagas commits, push ni publicaciones salvo que el usuario lo solicite.
- Si aparece un bloqueo o una decisión nueva, detente y explica las alternativas.

## Informe final

Resume implementación, archivos afectados, pruebas ejecutadas y resultados, riesgos restantes y estado de la historia.
