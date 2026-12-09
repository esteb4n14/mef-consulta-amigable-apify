"""Validación de los parámetros de entrada del Actor MEF."""

from dataclasses import dataclass
from typing import Any

VALID_ROUTES: tuple[str, ...] = ("MUNICIPALIDADES", "SECTORES", "GOBIERNOS_REGIONALES")
DEFAULT_ROUTE: str = "MUNICIPALIDADES"
VALID_ACTIVITY_PROJECT: tuple[str, ...] = ("TODOS", "ACTIVIDAD", "PROYECTO")
DEFAULT_ACTIVITY_PROJECT: str = "TODOS"
VALID_BREAKDOWN_BY: tuple[str, ...] = (
    "NINGUNO",
    "MES",
    "TRIMESTRE",
    "FUENTE",
    "GENERICA",
    "FUNCION",
    "CATEGORIA_PRESUPUESTAL",
)
DEFAULT_BREAKDOWN_BY: str = "NINGUNO"
DEFAULT_YEAR: int = 2026
MIN_YEAR: int = 2000
MIN_LOCAL_GOV_YEAR: int = 2007
MAX_YEAR: int = 2100

_SECTOR_ROUTE_RULE: tuple[tuple[str, ...], tuple[str, ...]] = (
    ("departments", "provinces", "municipalities"),
    ("sectors", "pliegos", "ejecutoras"),
)

# Mapeo por ruta: (campos no permitidos en la ruta, cadena jerárquica padre -> hijo).
_ROUTE_RULES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "MUNICIPALIDADES": (
        ("sectors", "pliegos", "ejecutoras"),
        ("departments", "provinces", "municipalities"),
    ),
    "SECTORES": _SECTOR_ROUTE_RULE,
    "GOBIERNOS_REGIONALES": _SECTOR_ROUTE_RULE,
}


@dataclass(frozen=True)
class ActorConfig:
    """Configuración validada para ejecutar el Actor."""

    route: str
    start_year: int
    end_year: int
    activity_project: str = DEFAULT_ACTIVITY_PROJECT
    breakdown_by: str = DEFAULT_BREAKDOWN_BY
    departments: tuple[str, ...] = ()
    provinces: tuple[str, ...] = ()
    municipalities: tuple[str, ...] = ()
    sectors: tuple[str, ...] = ()
    pliegos: tuple[str, ...] = ()
    ejecutoras: tuple[str, ...] = ()
    max_items: int | None = None

    @property
    def years(self) -> tuple[int, ...]:
        """Devuelve la secuencia inclusiva de años a consultar."""
        return tuple(range(self.start_year, self.end_year + 1))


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


def _validate_year(raw_year: Any, field_name: str) -> int:
    # En Python bool hereda de int; se excluye explícitamente.
    if isinstance(raw_year, bool) or not isinstance(raw_year, int):
        raise ValueError(
            f"El parámetro '{field_name}' debe ser un número entero válido."
        )
    if raw_year < MIN_YEAR or raw_year > MAX_YEAR:
        raise ValueError(
            f"El parámetro '{field_name}' ({raw_year}) está fuera del rango "
            f"permitido ({MIN_YEAR}-{MAX_YEAR})."
        )
    return raw_year


def _validate_year_range(payload: dict[str, Any]) -> tuple[int, int]:
    raw_start = payload["startYear"] if "startYear" in payload else DEFAULT_YEAR
    start_year = _validate_year(raw_start, "startYear")

    raw_end = payload["endYear"] if "endYear" in payload else start_year
    end_year = _validate_year(raw_end, "endYear")

    if start_year > end_year:
        raise ValueError(
            f"El año inicial ({start_year}) no puede ser mayor que el año final ({end_year})."
        )
    return start_year, end_year


def _validate_filter_list(raw_value: Any, field_name: str) -> tuple[str, ...]:
    if raw_value is None:
        return ()
    if not isinstance(raw_value, list):
        raise ValueError(
            f"El filtro '{field_name}' debe ser una lista de textos."
        )

    cleaned: list[str] = []
    for item in raw_value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                f"Todos los elementos de '{field_name}' deben ser textos no vacíos."
            )
        normalized = item.strip().upper()
        if normalized not in cleaned:
            cleaned.append(normalized)

    return tuple(cleaned)


def _validate_activity_project(raw_value: Any) -> str:
    if raw_value is None:
        return DEFAULT_ACTIVITY_PROJECT
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError(
            "El parámetro 'activityProject' debe ser uno de: "
            f"{', '.join(VALID_ACTIVITY_PROJECT)}."
        )
    normalized = raw_value.strip().upper()
    if normalized not in VALID_ACTIVITY_PROJECT:
        raise ValueError(
            f"Valor no soportado para 'activityProject': '{raw_value}'. "
            f"Valores permitidos: {', '.join(VALID_ACTIVITY_PROJECT)}."
        )
    return normalized


def _validate_breakdown_by(raw_value: Any) -> str:
    if raw_value is None:
        return DEFAULT_BREAKDOWN_BY
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError(
            "El parámetro 'breakdownBy' debe ser uno de: "
            f"{', '.join(VALID_BREAKDOWN_BY)}."
        )
    normalized = raw_value.strip().upper()
    if normalized not in VALID_BREAKDOWN_BY:
        raise ValueError(
            f"Valor no soportado para 'breakdownBy': '{raw_value}'. "
            f"Valores permitidos: {', '.join(VALID_BREAKDOWN_BY)}."
        )
    return normalized


def _validate_max_items(raw_max_items: Any) -> int | None:
    if raw_max_items is None:
        return None
    if isinstance(raw_max_items, bool) or not isinstance(raw_max_items, int):
        raise ValueError(
            "El parámetro 'maxItems' debe ser un número entero positivo."
        )
    if raw_max_items < 1:
        raise ValueError(
            "El parámetro 'maxItems' debe ser mayor o igual a 1."
        )
    return raw_max_items


def _validate_route_dependencies(
    route: str,
    filters_by_name: dict[str, tuple[str, ...]],
) -> None:
    disallowed_fields, hierarchy = _ROUTE_RULES[route]

    active_disallowed = [
        name for name in disallowed_fields if filters_by_name[name]
    ]
    if active_disallowed:
        joined = ", ".join(f"'{name}'" for name in active_disallowed)
        raise ValueError(
            f"Los filtros {joined} no aplican para la ruta '{route}'."
        )

    for parent_field, child_field in zip(hierarchy, hierarchy[1:]):
        if filters_by_name[child_field] and not filters_by_name[parent_field]:
            raise ValueError(
                f"Para filtrar por '{child_field}' debes indicar al menos un valor en '{parent_field}'."
            )


def validate_input(raw_input: Any) -> ActorConfig:
    """Valida el diccionario de entrada del Actor y devuelve una configuración normalizada."""
    if raw_input is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw_input, dict):
        payload = raw_input
    else:
        raise ValueError("La entrada del Actor debe ser un objeto JSON válido.")

    raw_route = payload["route"] if "route" in payload else DEFAULT_ROUTE
    route = _validate_route(raw_route)
    start_year, end_year = _validate_year_range(payload)

    if route == "MUNICIPALIDADES" and start_year < MIN_LOCAL_GOV_YEAR:
        raise ValueError(
            f"La ruta 'MUNICIPALIDADES' está disponible en el portal MEF desde {MIN_LOCAL_GOV_YEAR} "
            f"(se recibió startYear={start_year})."
        )

    filters_by_name = {
        field: _validate_filter_list(payload.get(field), field)
        for field in (
            "departments",
            "provinces",
            "municipalities",
            "sectors",
            "pliegos",
            "ejecutoras",
        )
    }
    _validate_route_dependencies(route, filters_by_name)

    max_items = _validate_max_items(payload.get("maxItems"))
    activity_project = _validate_activity_project(payload.get("activityProject"))
    breakdown_by = _validate_breakdown_by(payload.get("breakdownBy"))

    if breakdown_by != DEFAULT_BREAKDOWN_BY:
        has_entity_filter = bool(
            filters_by_name["municipalities"] or filters_by_name["ejecutoras"]
        )
        if not has_entity_filter and max_items is None:
            raise ValueError(
                "Para usar 'breakdownBy' debes indicar al menos un filtro de entidad "
                "('municipalities'/'ejecutoras') o un límite 'maxItems'."
            )

    return ActorConfig(
        route=route,
        start_year=start_year,
        end_year=end_year,
        activity_project=activity_project,
        breakdown_by=breakdown_by,
        departments=filters_by_name["departments"],
        provinces=filters_by_name["provinces"],
        municipalities=filters_by_name["municipalities"],
        sectors=filters_by_name["sectors"],
        pliegos=filters_by_name["pliegos"],
        ejecutoras=filters_by_name["ejecutoras"],
        max_items=max_items,
    )
