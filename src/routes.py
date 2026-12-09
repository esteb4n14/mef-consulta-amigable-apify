"""Definición declarativa de URL, selectores y rutas del portal MEF."""

from dataclasses import dataclass

MEF_URL: str = "https://apps5.mineco.gob.pe/transparencia/mensual/"

GLOBAL_SELECTORS: dict[str, str] = {
    "year_dropdown": "ctl00_CPH1_DrpYear",
    "activity_project_dropdown": "ctl00_CPH1_DrpActProy",
    "main_frame": "frame0",
}

ACTIVITY_PROJECT_OPTIONS: dict[str, str] = {
    "TODOS": "ActProy",
    "ACTIVIDAD": "Actividad",
    "PROYECTO": "Proyecto",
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

def _build_sector_levels(
    row_match: tuple[str, ...],
    fallback_button_id: str,
) -> dict[str, RouteLevel]:
    """Construye la jerarquía Sector -> Pliego -> Ejecutora para un nivel de gobierno."""
    return {
        "level_1": RouteLevel(
            name="level_1",
            button_id="ctl00_CPH1_BtnTipoGobierno",
            next_level="level_2",
        ),
        "level_2": RouteLevel(
            name="level_2",
            button_id=fallback_button_id,
            row_match=row_match,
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


SECTORES_LEVELS: dict[str, RouteLevel] = _build_sector_levels(
    row_match=("E:", "GOBIERNO NACIONAL"),
    fallback_button_id="ctl00_CPH1_RptData_ctl01_TD0",
)

GOBIERNOS_REGIONALES_LEVELS: dict[str, RouteLevel] = _build_sector_levels(
    row_match=("R:", "GOBIERNOS REGIONALES"),
    fallback_button_id="ctl00_CPH1_RptData_ctl03_TD0",
)

ROUTES: dict[str, dict[str, RouteLevel]] = {
    "MUNICIPALIDADES": MUNICIPALIDADES_LEVELS,
    "SECTORES": SECTORES_LEVELS,
    "GOBIERNOS_REGIONALES": GOBIERNOS_REGIONALES_LEVELS,
}

BREAKDOWN_BUTTON_IDS: dict[str, str] = {
    "MES": "ctl00_CPH1_BtnMes",
    "TRIMESTRE": "ctl00_CPH1_BtnTrimestre",
    "FUENTE": "ctl00_CPH1_BtnFuenteAgregada",
    "GENERICA": "ctl00_CPH1_BtnGenerica",
    "FUNCION": "ctl00_CPH1_BtnFuncion",
    "CATEGORIA_PRESUPUESTAL": "ctl00_CPH1_BtnProgramaPpto",
}

_ENTITY_LEAF_FIELD_BY_ROUTE: dict[str, tuple[str, str]] = {
    "MUNICIPALIDADES": ("level_7", "Municipalidad"),
    "SECTORES": ("level_5", "Unidad Ejecutora"),
    "GOBIERNOS_REGIONALES": ("level_5", "Unidad Ejecutora"),
}


def build_route_levels(
    route: str,
    breakdown_by: str = "NINGUNO",
) -> dict[str, RouteLevel] | None:
    """Devuelve la definición de niveles para una ruta, con desglose opcional."""
    base = ROUTES.get(route)
    if base is None:
        return None
    if breakdown_by == "NINGUNO":
        return dict(base)
    if breakdown_by not in BREAKDOWN_BUTTON_IDS:
        raise ValueError(f"Dimensión de desglose no soportada: {breakdown_by}")

    levels = dict(base)
    leaf_key, entity_field_name = _ENTITY_LEAF_FIELD_BY_ROUTE[route]
    leaf = levels[leaf_key]
    levels[leaf_key] = RouteLevel(
        name=leaf.name,
        button_id=leaf.button_id,
        list_xpath="//tr[starts-with(@id, 'tr')]",
        name_xpath="./td[2]",
        field_name=entity_field_name,
        filter_key=leaf.filter_key,
        next_level="breakdown",
    )
    levels["breakdown"] = RouteLevel(
        name="breakdown",
        button_id=BREAKDOWN_BUTTON_IDS[breakdown_by],
        table_id="ctl00_CPH1_Mt0",
        next_level=None,
    )
    return levels
