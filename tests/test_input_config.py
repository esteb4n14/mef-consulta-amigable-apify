"""Pruebas unitarias para la validación de entrada del Actor."""

import pytest

from src.input_config import (
    DEFAULT_ROUTE,
    DEFAULT_YEAR,
    ActorConfig,
    validate_input,
)


def test_validate_input_usa_valores_por_defecto_si_entrada_es_none_o_vacia() -> None:
    expected = ActorConfig(
        route=DEFAULT_ROUTE, start_year=DEFAULT_YEAR, end_year=DEFAULT_YEAR
    )
    assert validate_input(None) == expected
    assert validate_input({}) == expected
    assert expected.years == (DEFAULT_YEAR,)


def test_validate_input_rango_anios_y_filtros_municipalidades() -> None:
    config = validate_input(
        {
            "route": " municipalidades ",
            "startYear": 2024,
            "endYear": 2025,
            "departments": [" amazonas ", "Lima", "AMAZONAS"],
            "provinces": [" chachapoyas "],
            "maxItems": 50,
        }
    )
    assert config == ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2024,
        end_year=2025,
        departments=("AMAZONAS", "LIMA"),
        provinces=("CHACHAPOYAS",),
        max_items=50,
    )
    assert config.years == (2024, 2025)


def test_validate_input_sectores_y_anio_final_implicito() -> None:
    config = validate_input(
        {
            "route": "SECTORES",
            "startYear": 2024,
            "sectors": ["01: PRESIDENCIA"],
            "pliegos": ["001: PCM"],
        }
    )
    assert config == ActorConfig(
        route="SECTORES",
        start_year=2024,
        end_year=2024,
        sectors=("01: PRESIDENCIA",),
        pliegos=("001: PCM",),
    )
    assert config.years == (2024,)


@pytest.mark.parametrize("payload", ["texto", 123, ["MUNICIPALIDADES"]])
def test_validate_input_rechaza_entrada_no_diccionario(payload: object) -> None:
    with pytest.raises(ValueError, match="objeto JSON válido"):
        validate_input(payload)


@pytest.mark.parametrize("route", ["", "   ", None, 123, "GOBIERNOS REGIONALES"])
def test_validate_input_rechaza_rutas_invalidas(route: object) -> None:
    with pytest.raises(ValueError):
        validate_input({"route": route, "startYear": 2025, "endYear": 2025})


@pytest.mark.parametrize(
    ("start_year", "end_year"),
    [
        (2025, 2024),
        (1999, 2025),
        (2025, 2101),
        (True, 2025),
        (2025, False),
        ("2025", 2025),
        (2025, None),
        (None, 2025),
    ],
)
def test_validate_input_rechaza_rango_anios_invalido(
    start_year: object, end_year: object
) -> None:
    with pytest.raises(ValueError):
        validate_input(
            {
                "route": "MUNICIPALIDADES",
                "startYear": start_year,
                "endYear": end_year,
            }
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"route": "MUNICIPALIDADES", "sectors": ["01: PRESIDENCIA"]},
        {"route": "MUNICIPALIDADES", "pliegos": ["001: PCM"]},
        {"route": "SECTORES", "departments": ["LIMA"]},
        {"route": "SECTORES", "provinces": ["LIMA"]},
    ],
)
def test_validate_input_rechaza_filtros_cruzados_entre_rutas(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValueError, match="no aplican para la ruta"):
        validate_input(payload)


@pytest.mark.parametrize(
    ("payload", "expected_msg"),
    [
        (
            {"route": "MUNICIPALIDADES", "provinces": ["CHACHAPOYAS"]},
            "departments",
        ),
        (
            {"route": "SECTORES", "pliegos": ["001: PCM"]},
            "sectors",
        ),
    ],
)
def test_validate_input_rechaza_dependencia_jerarquica_incompleta(
    payload: dict[str, object], expected_msg: str
) -> None:
    with pytest.raises(ValueError, match=expected_msg):
        validate_input(payload)


@pytest.mark.parametrize(
    "bad_filter",
    ["LIMA", 123, [""], ["   "], [123]],
)
def test_validate_input_rechaza_filtros_con_formato_invalido(
    bad_filter: object,
) -> None:
    with pytest.raises(ValueError):
        validate_input({"route": "MUNICIPALIDADES", "departments": bad_filter})


@pytest.mark.parametrize("max_items", [0, -5, True, "10", 1.5])
def test_validate_input_rechaza_max_items_invalido(max_items: object) -> None:
    with pytest.raises(ValueError, match="maxItems"):
        validate_input({"route": "MUNICIPALIDADES", "maxItems": max_items})


def test_validate_input_default_2026_y_minimo_2007_municipalidades() -> None:
    default_cfg = validate_input({})
    assert default_cfg.start_year == 2026
    assert default_cfg.end_year == 2026

    sectores_2006 = validate_input({"route": "SECTORES", "startYear": 2006})
    assert sectores_2006.start_year == 2006

    with pytest.raises(ValueError, match="2007"):
        validate_input({"route": "MUNICIPALIDADES", "startYear": 2006})


def test_validate_input_municipalities_y_ejecutoras_respetan_jerarquia() -> None:
    muni_cfg = validate_input(
        {
            "route": "MUNICIPALIDADES",
            "departments": ["AMAZONAS"],
            "provinces": ["0101"],
            "municipalities": ["asuncion"],
        }
    )
    assert muni_cfg.municipalities == ("ASUNCION",)

    ej_cfg = validate_input(
        {
            "route": "SECTORES",
            "sectors": ["01"],
            "pliegos": ["001"],
            "ejecutoras": ["003-3"],
        }
    )
    assert ej_cfg.ejecutoras == ("003-3",)

    with pytest.raises(ValueError, match="provinces"):
        validate_input(
            {
                "route": "MUNICIPALIDADES",
                "departments": ["AMAZONAS"],
                "municipalities": ["ASUNCION"],
            }
        )

    with pytest.raises(ValueError, match="pliegos"):
        validate_input(
            {
                "route": "SECTORES",
                "sectors": ["01"],
                "ejecutoras": ["003-3"],
            }
        )

    with pytest.raises(ValueError, match="MUNICIPALIDADES"):
        validate_input({"route": "MUNICIPALIDADES", "ejecutoras": ["003-3"]})

    with pytest.raises(ValueError, match="SECTORES"):
        validate_input({"route": "SECTORES", "municipalities": ["ONDORES"]})
