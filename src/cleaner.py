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

SPLIT_FIELDS_BY_ROUTE: dict[str, tuple[str, ...]] = {
    "MUNICIPALIDADES": ("Departamento", "Provincia", "Municipalidad"),
    "SECTORES": ("Sector", "Pliego", "Ejecutora"),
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

    for field in SPLIT_FIELDS_BY_ROUTE.get(route, ()):
        if field in cleaned:
            raw_value = cleaned.pop(field)
            code, name = split_code_and_name(raw_value)
            cleaned[f"{field}_Codigo"] = code
            cleaned[f"{field}_Nombre"] = name

    for col in NUMERIC_COLUMNS:
        if col in cleaned:
            cleaned[col] = parse_numeric(cleaned[col])

    return cleaned


def clean_batch(batch: list[dict[str, Any]], route: str) -> list[dict[str, Any]]:
    """Normaliza un lote de registros para la ruta indicada."""
    return [clean_record(record, route) for record in batch]
