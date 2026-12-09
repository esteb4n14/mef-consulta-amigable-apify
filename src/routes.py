"""Definición declarativa de URL, selectores y rutas del portal MEF."""

from dataclasses import dataclass

MEF_URL: str = "https://apps5.mineco.gob.pe/transparencia/mensual/"

GLOBAL_SELECTORS: dict[str, str] = {
    "year_dropdown": "ctl00_CPH1_DrpYear",
    "main_frame": "frame0",
}


@dataclass(frozen=True)
class RouteLevel:
    """Describe un nivel jerárquico dentro de una ruta del portal MEF."""

    name: str
    button_id: str
    next_level: str | None = None
    row_match: tuple[str, ...] | None = None
    list_xpath: str | None = None
    name_xpath: str | None = None
    field_name: str | None = None
    filter_key: str | None = None
    table_id: str | None = None


MUNICIPALIDADES_LEVELS: dict[str, RouteLevel] = {
    "level_1": RouteLevel(
        name="level_1",
        button_id="ctl00_CPH1_BtnTipoGobierno",
        next_level="level_2",
    ),
    "level_2": RouteLevel(
        name="level_2",
        button_id="ctl00_CPH1_RptData_ctl02_TD0",
        row_match=("M:", "GOBIERNOS LOCALES"),
        next_level="level_3",
    ),
    "level_3": RouteLevel(
        name="level_3",
        button_id="ctl00_CPH1_BtnSubTipoGobierno",
        next_level="level_4",
    ),
    "level_4": RouteLevel(
        name="level_4",
        button_id="ctl00_CPH1_RptData_ctl01_TD0",
        row_match=("M:", "MUNICIPALIDADES"),
        next_level="level_5",
    ),
    "level_5": RouteLevel(
        name="level_5",
        button_id="ctl00_CPH1_BtnDepartamento",
        list_xpath="//tr[starts-with(@id, 'tr')]",
        name_xpath="./td[2]",
        field_name="Departamento",
        filter_key="departments",
        next_level="level_6",
    ),
    "level_6": RouteLevel(
        name="level_6",
        button_id="ctl00_CPH1_BtnProvincia",
        list_xpath="//tr[starts-with(@id, 'tr')]",
        name_xpath="./td[2]",
        field_name="Provincia",
        filter_key="provinces",
        next_level="level_7",
    ),
    "level_7": RouteLevel(
        name="level_7",
        button_id="ctl00_CPH1_BtnMunicipalidad",
        filter_key="municipalities",
        table_id="ctl00_CPH1_Mt0",
        next_level=None,
    ),
}

SECTORES_LEVELS: dict[str, RouteLevel] = {
    "level_1": RouteLevel(
        name="level_1",
        button_id="ctl00_CPH1_BtnTipoGobierno",
        next_level="level_2",
    ),
    "level_2": RouteLevel(
        name="level_2",
        button_id="ctl00_CPH1_RptData_ctl01_TD0",
        row_match=("E:", "GOBIERNO NACIONAL"),
        next_level="level_3",
    ),
    "level_3": RouteLevel(
        name="level_3",
        button_id="ctl00_CPH1_BtnSector",
        list_xpath="//tr[starts-with(@id, 'tr')]",
        name_xpath="./td[2]",
        field_name="Sector",
        filter_key="sectors",
        next_level="level_4",
    ),
    "level_4": RouteLevel(
        name="level_4",
        button_id="ctl00_CPH1_BtnPliego",
        list_xpath="//tr[starts-with(@id, 'tr')]",
        name_xpath="./td[2]",
        field_name="Pliego",
        filter_key="pliegos",
        next_level="level_5",
    ),
    "level_5": RouteLevel(
        name="level_5",
        button_id="ctl00_CPH1_BtnEjecutora",
        filter_key="ejecutoras",
        table_id="ctl00_CPH1_Mt0",
        next_level=None,
    ),
}

ROUTES: dict[str, dict[str, RouteLevel]] = {
    "MUNICIPALIDADES": MUNICIPALIDADES_LEVELS,
    "SECTORES": SECTORES_LEVELS,
}
