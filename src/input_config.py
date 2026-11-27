"""Validación inicial de los parámetros de entrada del Actor MEF."""

from dataclasses import dataclass
from typing import Any

VALID_ROUTES: tuple[str, ...] = ("MUNICIPALIDADES", "SECTORES")
DEFAULT_ROUTE: str = "MUNICIPALIDADES"
DEFAULT_YEARS: tuple[int, ...] = (2025,)
MIN_YEAR: int = 2000
MAX_YEAR: int = 2100


@dataclass(frozen=True)
class ActorConfig:
    """Configuración validada para ejecutar el Actor."""

    route: str
    years: tuple[int, ...]


def _validate_route(raw_route: Any) -> str:
    if not isinstance(raw_route, str) or not raw_route.strip():
        raise ValueError(
            "El parámetro 'route' debe ser una cadena no vacía "
            f"({', '.join(VALID_ROUTES)})."
        )

    normalized = raw_route.strip().upper()
    if normalized not in VALID_ROUTES:
        raise ValueError(
            f"Ruta no soportada: '{raw_route}'. "
            f"Valores permitidos: {', '.join(VALID_ROUTES)}."
        )
    return normalized


def _validate_years(raw_years: Any) -> tuple[int, ...]:
    if not isinstance(raw_years, list) or not raw_years:
        raise ValueError(
            "El parámetro 'years' debe ser una lista no vacía de años enteros."
        )

    validated: list[int] = []
    for item in raw_years:
        # En Python bool hereda de int; se excluye explícitamente.
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValueError(
                f"Año inválido: {item!r}. Cada elemento de 'years' debe ser un entero."
            )
        if item < MIN_YEAR or item > MAX_YEAR:
            raise ValueError(
                f"Año fuera de rango permitido ({MIN_YEAR}-{MAX_YEAR}): {item}."
            )
        if item not in validated:
            validated.append(item)

    return tuple(validated)


def validate_input(raw_input: Any) -> ActorConfig:
    """Valida el diccionario de entrada del Actor y devuelve una configuración normalizada."""
    if raw_input is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw_input, dict):
        payload = raw_input
    else:
        raise ValueError("La entrada del Actor debe ser un objeto JSON válido.")

    raw_route = payload["route"] if "route" in payload else DEFAULT_ROUTE
    raw_years = payload["years"] if "years" in payload else list(DEFAULT_YEARS)

    route = _validate_route(raw_route)
    years = _validate_years(raw_years)
    return ActorConfig(route=route, years=years)
