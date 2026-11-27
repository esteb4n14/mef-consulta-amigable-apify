---
trigger: glob
globs:
  - "src/**/*.py"
  - "tests/**/*.py"
---

# Convenciones Python

- Utiliza Python 3.13 como versión objetivo inicial.
- Sigue PEP 8 y utiliza nombres descriptivos.
- Prefiere funciones pequeñas con responsabilidades definidas.
- Añade anotaciones de tipos cuando mejoren la claridad.
- Maneja excepciones de forma explícita; evita capturar excepciones genéricas sin registrar contexto.
- No ocultes errores de navegación o extracción para aparentar una ejecución exitosa.
- Mantén separadas la navegación, extracción, transformación y publicación de resultados.
- No añadas dependencias sin justificar su necesidad.
- No cambies selectores ni lógica del portal sin evidencia y pruebas.
