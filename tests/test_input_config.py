"""Pruebas unitarias para la validación de entrada del Actor."""

import pytest

from src.input_config import (
    DEFAULT_ROUTE,
    DEFAULT_YEARS,
    ActorConfig,
    validate_input,
)


def test_validate_input_usa_valores_por_defecto_si_entrada_es_none_o_vacia() -> None:
    assert validate_input(None) == ActorConfig(
        route=DEFAULT_ROUTE, years=DEFAULT_YEARS
    )
    assert validate_input({}) == ActorConfig(
        route=DEFAULT_ROUTE, years=DEFAULT_YEARS
    )


def test_validate_input_normaliza_ruta_y_deduplica_anios() -> None:
    config = validate_input({"route": " sectores ", "years": [2024, 2025, 2024]})
    assert config == ActorConfig(route="SECTORES", years=(2024, 2025))


@pytest.mark.parametrize("payload", ["texto", 123, ["MUNICIPALIDADES"]])
def test_validate_input_rechaza_entrada_no_diccionario(payload: object) -> None:
    with pytest.raises(ValueError, match="objeto JSON válido"):
        validate_input(payload)


@pytest.mark.parametrize("route", ["", "   ", None, 123, "GOBIERNOS REGIONALES"])
def test_validate_input_rechaza_rutas_invalidas(route: object) -> None:
    with pytest.raises(ValueError):
        validate_input({"route": route, "years": [2025]})


@pytest.mark.parametrize(
    "years",
    [
        [],
        None,
        2025,
        "2025",
        [True],
        ["2025"],
        [1999],
        [2101],
    ],
)
def test_validate_input_rechaza_anios_invalidos(years: object) -> None:
    with pytest.raises(ValueError):
        validate_input({"route": "MUNICIPALIDADES", "years": years})
