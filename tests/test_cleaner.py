"""Pruebas unitarias para limpieza y normalización de registros (MEF-06)."""

from src.cleaner import clean_batch, clean_record, parse_numeric, split_code_and_name


def test_parse_numeric_convierte_comas_y_maneja_vacios() -> None:
    assert parse_numeric("62,334,134") == 62334134.0
    assert parse_numeric("59.6") == 59.6
    assert parse_numeric("") is None
    assert parse_numeric("   ") is None
    assert parse_numeric(None) is None
    assert parse_numeric("N/A") is None


def test_split_code_and_name_con_y_sin_delimitador() -> None:
    assert split_code_and_name("01: AMAZONAS") == ("01", "AMAZONAS")
    assert split_code_and_name("SIN CODIGO") == ("", "SIN CODIGO")
    assert split_code_and_name(None) == ("", "")


def test_clean_record_municipalidades_reemplaza_y_convierte() -> None:
    raw = {
        "Año": 2025,
        "Departamento": "01: AMAZONAS",
        "Provincia": "0101: CHACHAPOYAS",
        "Municipalidad": "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS",
        "PIA": "62,334,134",
        "PIM": "132,120,049",
        "Certificación": "",
        "Compromiso Anual": "127,133,235",
        "Atención de Compromiso Mensual": "124,314,821",
        "Devengado": "78,701,528",
        "Girado": "78,691,570",
        "Avance %": "59.6",
    }

    cleaned = clean_record(raw, "MUNICIPALIDADES")

    assert "Departamento" not in cleaned
    assert "Provincia" not in cleaned
    assert "Municipalidad" not in cleaned
    assert cleaned["Departamento_Codigo"] == "01"
    assert cleaned["Departamento_Nombre"] == "AMAZONAS"
    assert cleaned["Provincia_Codigo"] == "0101"
    assert cleaned["Provincia_Nombre"] == "CHACHAPOYAS"
    assert cleaned["Municipalidad_Codigo"] == "010101-300001"
    assert cleaned["Municipalidad_Nombre"] == "MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS"
    assert cleaned["PIA"] == 62334134.0
    assert cleaned["Certificación"] is None
    assert cleaned["Avance %"] == 59.6


def test_clean_batch_sectores() -> None:
    batch = [
        {
            "Año": 2025,
            "Sector": "01: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            "Pliego": "001: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            "Unidad Ejecutora": "003-3: SECRETARIA GENERAL - PCM",
            "PIA": "100,000",
            "Avance %": "75.0",
        },
        {
            "Año": 2025,
            "Sector": "01: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            "Pliego": "001: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            "Ejecutora": "001-0001: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            "PIA": "50,000",
            "Avance %": "50.0",
        },
    ]

    cleaned = clean_batch(batch, "SECTORES")

    assert len(cleaned) == 2
    assert "Sector" not in cleaned[0]
    assert "Unidad Ejecutora" not in cleaned[0]
    assert cleaned[0]["Sector_Codigo"] == "01"
    assert cleaned[0]["Pliego_Codigo"] == "001"
    assert cleaned[0]["Ejecutora_Codigo"] == "003-3"
    assert cleaned[0]["Ejecutora_Nombre"] == "SECRETARIA GENERAL - PCM"
    assert cleaned[0]["PIA"] == 100000.0
    assert cleaned[0]["Avance %"] == 75.0
    assert "Ejecutora" not in cleaned[1]
    assert cleaned[1]["Ejecutora_Codigo"] == "001-0001"


def test_clean_batch_gobiernos_regionales() -> None:
    cleaned = clean_batch(
        [
            {
                "Año": 2026,
                "Sector": "99: GOBIERNOS REGIONALES",
                "Pliego": "440: GOBIERNO REGIONAL AMAZONAS",
                "Unidad Ejecutora": "001-721: SEDE CENTRAL",
                "PIA": "1,234.50",
            }
        ],
        "GOBIERNOS_REGIONALES",
    )
    assert cleaned[0]["Sector_Codigo"] == "99"
    assert cleaned[0]["Pliego_Codigo"] == "440"
    assert cleaned[0]["Ejecutora_Codigo"] == "001-721"
    assert cleaned[0]["Ejecutora_Nombre"] == "SEDE CENTRAL"
    assert cleaned[0]["PIA"] == 1234.5
