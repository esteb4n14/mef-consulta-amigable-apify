"""Limpieza y normalización de registros extraídos del portal MEF."""

from typing import Any

NUMERIC_COLUMNS: tuple[str, ...] = (
    "PIA",
    "PIM",
    "Certificación",
    "Compromiso Anual",
    "Atención de Compromiso Mensual",
    "Devengado",
    "Girado",
    "Avance %",
)

_SECTOR_SPLIT_FIELDS: tuple[tuple[str, str], ...] = (
    ("Sector", "Sector"),
    ("Pliego", "Pliego"),
    ("Unidad Ejecutora", "Ejecutora"),
    ("Ejecutora", "Ejecutora"),
)

SPLIT_FIELDS_BY_ROUTE: dict[str, tuple[tuple[str, str], ...]] = {
    "MUNICIPALIDADES": (
        ("Departamento", "Departamento"),
        ("Provincia", "Provincia"),
        ("Municipalidad", "Municipalidad"),
    ),
    "SECTORES": _SECTOR_SPLIT_FIELDS,
    "GOBIERNOS_REGIONALES": _SECTOR_SPLIT_FIELDS,
}


def parse_numeric(value: Any) -> float | None:
    """Convierte un valor textual con comas a float, o None si está vacío/inválido."""
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def split_code_and_name(value: Any, delimiter: str = ":") -> tuple[str, str]:
    """Separa un campo 'CODIGO: NOMBRE' en (codigo, nombre) sin fallar si falta delimitador."""
    text = "" if value is None else str(value).strip()
    if not text:
        return "", ""
    if delimiter not in text:
        return "", text
    code, name = text.split(delimiter, 1)
    return code.strip(), name.strip()


def clean_record(record: dict[str, Any], route: str) -> dict[str, Any]:
    """Normaliza un registro reemplazando columnas compuestas y convirtiendo montos."""
    cleaned = dict(record)

    for source_field, target_prefix in SPLIT_FIELDS_BY_ROUTE.get(route, ()):
        if source_field in cleaned:
            raw_value = cleaned.pop(source_field)
            code, name = split_code_and_name(raw_value)
            cleaned[f"{target_prefix}_Codigo"] = code
            cleaned[f"{target_prefix}_Nombre"] = name

    for col in NUMERIC_COLUMNS:
        if col in cleaned:
            cleaned[col] = parse_numeric(cleaned[col])

    return cleaned


def clean_batch(batch: list[dict[str, Any]], route: str) -> list[dict[str, Any]]:
    """Normaliza un lote de registros para la ruta indicada."""
    return [clean_record(record, route) for record in batch]
