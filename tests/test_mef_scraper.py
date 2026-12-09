"""Pruebas unitarias offline para el scraper municipal del MEF."""

from typing import Any

import pytest
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException

import src.mef_scraper as mef_scraper
from src.input_config import ActorConfig
from src.mef_scraper import (
    click_on_element,
    extract_municipalities,
    extract_table_data,
    get_final_headers,
    matches_filter,
    select_dropdown_option,
    switch_to_frame,
)


class _FakeElement:
    def __init__(
        self,
        text: str = "",
        attrs: dict[str, str] | None = None,
        children: dict[str, list["_FakeElement"]] | None = None,
        on_click: Any = None,
        tag_name: str = "div",
    ) -> None:
        self.text = text
        self._attrs = attrs or {}
        self._children = children or {}
        self._on_click = on_click
        self.tag_name = tag_name

    def get_attribute(self, name: str) -> str | None:
        return self._attrs.get(name)

    def find_element(self, by: str, value: str) -> "_FakeElement":
        matches = self.find_elements(by, value)
        if not matches:
            raise LookupError(f"No child {by}={value}")
        return matches[0]

    def find_elements(self, by: str, value: str) -> list["_FakeElement"]:
        return list(self._children.get((by, value), []))

    def click(self) -> None:
        if self._on_click:
            self._on_click()


class _FakeSwitchTo:
    def __init__(self, fail_frame: bool = False) -> None:
        self.fail_frame = fail_frame
        self.default_calls = 0
        self.frames: list[Any] = []

    def default_content(self) -> None:
        self.default_calls += 1

    def frame(self, frame_ref: Any) -> None:
        if self.fail_frame:
            raise TimeoutException("frame unavailable")
        self.frames.append(frame_ref)


class _FakePortalDriver:
    """Simula la navegación jerárquica de Consulta Amigable para Municipalidades."""

    def __init__(self) -> None:
        self.switch_to = _FakeSwitchTo()
        self.visited_urls: list[str] = []
        self.history: list[str] = []
        self.current_view: str = "root"
        self.selected_year: int = 2025
        self.selected_dept: str | None = None
        self.selected_prov: str | None = None

        self._departments = [
            ("tr0", "01: AMAZONAS"),
            ("tr1", "15: LIMA"),
        ]
        self._provinces = {
            "01: AMAZONAS": [("tr0", "0101: CHACHAPOYAS"), ("tr1", "0102: BAGUA")],
            "15: LIMA": [("tr0", "1501: LIMA")],
        }
        self._rows = {
            (2025, "01: AMAZONAS", "0101: CHACHAPOYAS"): [
                [
                    "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS",
                    "62,334,134",
                    "132,120,049",
                    "128,568,720",
                    "127,133,235",
                    "124,314,821",
                    "78,701,528",
                    "78,691,570",
                    "59.6",
                ],
                [
                    "010102-300002: MUNICIPALIDAD DISTRITAL DE ASUNCION",
                    "668,471",
                    "895,516",
                    "722,229",
                    "712,456",
                    "712,456",
                    "712,204",
                    "712,204",
                    "79.5",
                ],
            ],
            (2025, "01: AMAZONAS", "0102: BAGUA"): [
                [
                    "010201-300010: MUNICIPALIDAD PROVINCIAL DE BAGUA",
                    "100",
                    "200",
                    "150",
                    "140",
                    "130",
                    "120",
                    "110",
                    "60.0",
                ]
            ],
        }

    def get(self, url: str) -> None:
        self.visited_urls.append(url)
        self.current_view = "root"

    def back(self) -> None:
        if self.history:
            self.current_view = self.history.pop()

    def _push_view(self, new_view: str) -> None:
        self.history.append(self.current_view)
        self.current_view = new_view

    def find_element(self, by: str, value: str) -> _FakeElement:
        if (by, value) == ("id", "ctl00_CPH1_Mt0") and self.current_view == "municipalities":
            top = [
                _FakeElement(""),
                _FakeElement("Municipalidad"),
                _FakeElement("PIA"),
                _FakeElement("PIM"),
                _FakeElement("Certificación"),
                _FakeElement("Compromiso Anual"),
                _FakeElement("Ejecución", attrs={"colspan": "4"}),
            ]
            bottom = [
                _FakeElement("Atención de Compromiso Mensual"),
                _FakeElement("Devengado"),
                _FakeElement("Girado"),
                _FakeElement("Avance %"),
            ]
            return _FakeElement(
                children={
                    ("xpath", ".//tr[1]/td | .//tr[1]/th"): top,
                    ("xpath", ".//tr[2]/td | .//tr[2]/th"): bottom,
                }
            )
        raise LookupError(f"Element not found: {by}={value} in {self.current_view}")

    def find_elements(self, by: str, value: str) -> list[_FakeElement]:
        if (by, value) == ("xpath", "//tr[starts-with(@id, 'tr')]"):
            if self.current_view == "departments":
                return [
                    _FakeElement(
                        attrs={"id": row_id},
                        children={("xpath", "./td[2]"): [_FakeElement(name)]},
                    )
                    for row_id, name in self._departments
                ]
            if self.current_view == "provinces":
                provs = self._provinces.get(self.selected_dept or "", [])
                return [
                    _FakeElement(
                        attrs={"id": row_id},
                        children={("xpath", "./td[2]"): [_FakeElement(name)]},
                    )
                    for row_id, name in provs
                ]
        if (by, value) == ("css selector", "table.Data tr[id^='tr']") and self.current_view == "municipalities":
            rows = self._rows.get(
                (self.selected_year, self.selected_dept or "", self.selected_prov or ""),
                [],
            )
            return [
                _FakeElement(
                    children={
                        ("tag name", "td"): [_FakeElement("")]
                        + [_FakeElement(cell) for cell in row]
                    }
                )
                for row in rows
            ]
        return []

    def select_year(self, year: int) -> None:
        self.selected_year = int(year)

    def click_id(self, element_id: str) -> None:
        transitions = {
            "ctl00_CPH1_BtnTipoGobierno": lambda: setattr(self, "current_view", "tipo_gob"),
            "ctl00_CPH1_RptData_ctl02_TD0": lambda: setattr(self, "current_view", "gob_local"),
            "ctl00_CPH1_BtnSubTipoGobierno": lambda: setattr(self, "current_view", "subtipo"),
            "ctl00_CPH1_RptData_ctl01_TD0": lambda: setattr(self, "current_view", "munis_menu"),
            "ctl00_CPH1_BtnDepartamento": lambda: setattr(self, "current_view", "departments"),
            "ctl00_CPH1_BtnProvincia": lambda: setattr(self, "current_view", "provinces"),
            "ctl00_CPH1_BtnMunicipalidad": lambda: setattr(self, "current_view", "municipalities"),
        }
        if element_id in transitions:
            transitions[element_id]()
            return
        if element_id.startswith("tr") and self.current_view == "departments":
            idx = int(element_id[2:])
            self.selected_dept = self._departments[idx][1]
            self._push_view("dept_selected")
            return
        if element_id.startswith("tr") and self.current_view == "provinces":
            idx = int(element_id[2:])
            self.selected_prov = self._provinces[self.selected_dept or ""][idx][1]
            self._push_view("prov_selected")
            return
        raise AssertionError(f"Unexpected click {element_id} in view {self.current_view}")


def test_matches_filter_flexible_por_codigo_nombre_y_sin_falsos_positivos() -> None:
    assert matches_filter("01: AMAZONAS", ()) is True
    assert matches_filter("01: AMAZONAS", ("AMAZONAS",)) is True
    assert matches_filter("01: AMAZONAS", ("01",)) is True
    assert matches_filter("01: AMAZONAS", ("01: AMAZONAS",)) is True
    assert matches_filter("1601: HUANCAVELICA", ("ICA",)) is False


def test_get_final_headers_resuelve_colspan() -> None:
    driver = _FakePortalDriver()
    driver.current_view = "municipalities"
    headers = get_final_headers(driver, "ctl00_CPH1_Mt0")
    assert headers == [
        "Municipalidad",
        "PIA",
        "PIM",
        "Certificación",
        "Compromiso Anual",
        "Atención de Compromiso Mensual",
        "Devengado",
        "Girado",
        "Avance %",
    ]


def test_extract_table_data_omite_primera_celda() -> None:
    driver = _FakePortalDriver()
    driver.current_view = "municipalities"
    driver.selected_year = 2025
    driver.selected_dept = "01: AMAZONAS"
    driver.selected_prov = "0101: CHACHAPOYAS"

    rows = extract_table_data(driver)
    assert len(rows) == 2
    assert rows[0][0] == "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS"
    assert rows[0][-1] == "59.6"


def test_click_on_element_reintenta_stale_y_falla_al_agotar_intentos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = {"count": 0}

    class _FlakyWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> _FakeElement:
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise StaleElementReferenceException("stale")
            return _FakeElement()

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _FlakyWait)
    click_on_element(object(), "btn", max_retries=3)
    assert attempts["count"] == 3

    attempts["count"] = 0

    class _AlwaysStaleWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> _FakeElement:
            raise StaleElementReferenceException("always stale")

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _AlwaysStaleWait)
    with pytest.raises(RuntimeError, match="3 intentos"):
        click_on_element(object(), "btn", max_retries=3)


def test_select_dropdown_option_falla_si_agota_reintentos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _AlwaysStaleWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> _FakeElement:
            raise StaleElementReferenceException("stale select")

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _AlwaysStaleWait)
    with pytest.raises(RuntimeError, match="3 intentos"):
        select_dropdown_option(object(), "ctl00_CPH1_DrpYear", 2025, max_retries=3)


def test_switch_to_frame_relanza_error_claro(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> None:
            raise TimeoutException("frame timeout")

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _FailingWait)
    driver = _FakePortalDriver()
    with pytest.raises(RuntimeError, match="frame 'frame0'"):
        switch_to_frame(driver, "frame0")


def test_extract_municipalities_filtra_respeta_max_items_y_estructura(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    driver = _FakePortalDriver()
    batches: list[list[dict[str, str | int]]] = []

    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2024, 2025],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    config = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2025,
        end_year=2025,
        departments=("AMAZONAS",),
        provinces=("0101",),
        max_items=1,
    )
    records = extract_municipalities(driver, config, on_batch=batches.append)

    assert len(records) == 1
    assert len(batches) == 1
    assert records[0] == {
        "Año": 2025,
        "Moneda": "PEN",
        "Fecha_Actualizacion_Portal": None,
        "Departamento": "01: AMAZONAS",
        "Provincia": "0101: CHACHAPOYAS",
        "Municipalidad": "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS",
        "PIA": "62,334,134",
        "PIM": "132,120,049",
        "Certificación": "128,568,720",
        "Compromiso Anual": "127,133,235",
        "Atención de Compromiso Mensual": "124,314,821",
        "Devengado": "78,701,528",
        "Girado": "78,691,570",
        "Avance %": "59.6",
    }

    streamed_batches: list[list[dict[str, str | int]]] = []
    streamed = extract_municipalities(
        driver,
        config,
        on_batch=streamed_batches.append,
        collect_records=False,
    )
    assert streamed == []
    assert len(streamed_batches) == 1
    assert streamed_batches[0] == records


def test_routes_sectores_definicion_completa() -> None:
    from src.routes import ROUTES

    sectores = ROUTES["SECTORES"]
    assert list(sectores.keys()) == ["level_1", "level_2", "level_3", "level_4", "level_5"]
    assert sectores["level_2"].button_id == "ctl00_CPH1_RptData_ctl01_TD0"
    assert sectores["level_3"].field_name == "Sector"
    assert sectores["level_3"].filter_key == "sectors"
    assert sectores["level_4"].field_name == "Pliego"
    assert sectores["level_4"].filter_key == "pliegos"
    assert sectores["level_5"].table_id == "ctl00_CPH1_Mt0"
    assert sectores["level_5"].next_level is None


class _FakeSectoresDriver(_FakePortalDriver):
    """Simula la navegación jerárquica de Consulta Amigable para Sectores."""

    def __init__(self) -> None:
        super().__init__()
        self.selected_sector: str | None = None
        self.selected_pliego: str | None = None
        self._sectors = [
            ("tr0", "01: PRESIDENCIA CONSEJO MINISTROS"),
            ("tr1", "10: EDUCACION"),
        ]
        self._pliegos = {
            "01: PRESIDENCIA CONSEJO MINISTROS": [
                ("tr0", "001: PRESIDENCIA DEL CONSEJO DE MINISTROS"),
            ],
            "10: EDUCACION": [
                ("tr0", "010: M. DE EDUCACION"),
            ],
        }
        self._sector_rows = {
            (
                2025,
                "01: PRESIDENCIA CONSEJO MINISTROS",
                "001: PRESIDENCIA DEL CONSEJO DE MINISTROS",
            ): [
                [
                    "003-3: SECRETARIA GENERAL - PCM",
                    "232,081,365",
                    "168,511,235",
                    "160,910,296",
                    "160,650,840",
                    "160,467,484",
                    "160,465,701",
                    "160,313,049",
                    "95.2",
                ],
                [
                    "001-0001: PCM EXTRA",
                    "100",
                    "200",
                    "150",
                    "140",
                    "130",
                    "120",
                    "110",
                    "60.0",
                ],
            ],
        }

    def find_element(self, by: str, value: str) -> _FakeElement:
        if (by, value) == ("id", "ctl00_CPH1_Mt0") and self.current_view == "ejecutoras":
            top = [
                _FakeElement(""),
                _FakeElement("Unidad Ejecutora"),
                _FakeElement("PIA"),
                _FakeElement("PIM"),
                _FakeElement("Certificación"),
                _FakeElement("Compromiso Anual"),
                _FakeElement("Ejecución", attrs={"colspan": "4"}),
            ]
            bottom = [
                _FakeElement("Atención de Compromiso Mensual"),
                _FakeElement("Devengado"),
                _FakeElement("Girado"),
                _FakeElement("Avance %"),
            ]
            return _FakeElement(
                children={
                    ("xpath", ".//tr[1]/td | .//tr[1]/th"): top,
                    ("xpath", ".//tr[2]/td | .//tr[2]/th"): bottom,
                }
            )
        return super().find_element(by, value)

    def find_elements(self, by: str, value: str) -> list[_FakeElement]:
        if (by, value) == ("xpath", "//tr[starts-with(@id, 'tr')]"):
            if self.current_view == "sectors":
                return [
                    _FakeElement(
                        attrs={"id": row_id},
                        children={("xpath", "./td[2]"): [_FakeElement(name)]},
                    )
                    for row_id, name in self._sectors
                ]
            if self.current_view == "pliegos":
                pliegos = self._pliegos.get(self.selected_sector or "", [])
                return [
                    _FakeElement(
                        attrs={"id": row_id},
                        children={("xpath", "./td[2]"): [_FakeElement(name)]},
                    )
                    for row_id, name in pliegos
                ]
        if (by, value) == ("css selector", "table.Data tr[id^='tr']") and self.current_view == "ejecutoras":
            rows = self._sector_rows.get(
                (self.selected_year, self.selected_sector or "", self.selected_pliego or ""),
                [],
            )
            return [
                _FakeElement(
                    children={
                        ("tag name", "td"): [_FakeElement("")]
                        + [_FakeElement(cell) for cell in row]
                    }
                )
                for row in rows
            ]
        return []

    def click_id(self, element_id: str) -> None:
        transitions = {
            "ctl00_CPH1_BtnTipoGobierno": lambda: setattr(self, "current_view", "tipo_gob"),
            "ctl00_CPH1_RptData_ctl01_TD0": lambda: setattr(self, "current_view", "gob_nacional"),
            "ctl00_CPH1_BtnSector": lambda: setattr(self, "current_view", "sectors"),
            "ctl00_CPH1_BtnPliego": lambda: setattr(self, "current_view", "pliegos"),
            "ctl00_CPH1_BtnEjecutora": lambda: setattr(self, "current_view", "ejecutoras"),
        }
        if element_id in transitions:
            transitions[element_id]()
            return
        if element_id.startswith("tr") and self.current_view == "sectors":
            idx = int(element_id[2:])
            self.selected_sector = self._sectors[idx][1]
            self._push_view("sector_selected")
            return
        if element_id.startswith("tr") and self.current_view == "pliegos":
            idx = int(element_id[2:])
            self.selected_pliego = self._pliegos[self.selected_sector or ""][idx][1]
            self._push_view("pliego_selected")
            return
        raise AssertionError(f"Unexpected click {element_id} in view {self.current_view}")


def test_extract_route_sectores_e2e_con_unidad_ejecutora(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.cleaner import clean_batch
    from src.mef_scraper import extract_route

    driver = _FakeSectoresDriver()
    batches: list[list[dict[str, str | int]]] = []

    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2024, 2025],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    config = ActorConfig(
        route="SECTORES",
        start_year=2025,
        end_year=2025,
        sectors=("01",),
        pliegos=("001",),
        max_items=1,
    )
    records = extract_route(driver, config, on_batch=batches.append)

    assert len(records) == 1
    assert len(batches) == 1
    assert records[0]["Sector"] == "01: PRESIDENCIA CONSEJO MINISTROS"
    assert records[0]["Pliego"] == "001: PRESIDENCIA DEL CONSEJO DE MINISTROS"
    assert records[0]["Unidad Ejecutora"] == "003-3: SECRETARIA GENERAL - PCM"

    cleaned = clean_batch(records, "SECTORES")
    assert cleaned[0]["Ejecutora_Codigo"] == "003-3"
    assert cleaned[0]["Ejecutora_Nombre"] == "SECRETARIA GENERAL - PCM"
    assert cleaned[0]["PIA"] == 232081365.0


def test_extract_route_rechaza_anio_no_disponible_en_portal(monkeypatch: Any) -> None:
    from src.mef_scraper import extract_route

    monkeypatch.setattr("src.mef_scraper.navigate_to_portal", lambda d, url: None)
    monkeypatch.setattr(
        "src.mef_scraper.get_available_years",
        lambda d, eid, timeout=15: [2024, 2025],
    )
    config = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2026,
        end_year=2026,
    )

    with pytest.raises(ValueError, match="Años disponibles: 2024, 2025"):
        extract_route(object(), config)


def test_select_matching_row_ignora_orden_posicional(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clicked: list[str] = []
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: clicked.append(elem_id),
    )

    class _ReorderedDriver:
        def find_elements(self, by: str, value: str) -> list[_FakeElement]:
            return [
                _FakeElement(
                    text="R: GOBIERNOS REGIONALES",
                    attrs={"id": "tr0"},
                    children={
                        ("xpath", ".//td[contains(@id, '_TD0')]"): [
                            _FakeElement(attrs={"id": "ctl00_CPH1_RptData_ctl01_TD0"})
                        ]
                    },
                ),
                _FakeElement(
                    text="M: GOBIERNOS LOCALES",
                    attrs={"id": "tr1"},
                    children={
                        ("xpath", ".//td[contains(@id, '_TD0')]"): [
                            _FakeElement(attrs={"id": "ctl00_CPH1_RptData_ctl03_TD0"})
                        ]
                    },
                ),
            ]

    mef_scraper._select_matching_row(
        _ReorderedDriver(),
        ("M:", "GOBIERNOS LOCALES"),
        fallback_button_id="ctl00_CPH1_RptData_ctl02_TD0",
    )
    assert clicked == ["ctl00_CPH1_RptData_ctl03_TD0"]


def test_select_matching_row_falla_si_no_existe_opcion() -> None:
    class _WrongRowsDriver:
        def find_elements(self, by: str, value: str) -> list[_FakeElement]:
            return [_FakeElement(text="E: GOBIERNO NACIONAL", attrs={"id": "tr0"})]

    with pytest.raises(RuntimeError, match="No se encontró la opción esperada"):
        mef_scraper._select_matching_row(
            _WrongRowsDriver(),
            ("M:", "GOBIERNOS LOCALES"),
            fallback_button_id="ctl00_CPH1_RptData_ctl02_TD0",
        )


def test_extract_route_multi_anio_reinicia_portal_entre_anios(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.mef_scraper import extract_route

    driver = _FakePortalDriver()
    driver._rows[(2024, "01: AMAZONAS", "0101: CHACHAPOYAS")] = [
        [
            "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS",
            "10",
            "20",
            "15",
            "14",
            "13",
            "12",
            "11",
            "55.0",
        ]
    ]

    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2024, 2025],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    config = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2024,
        end_year=2025,
        departments=("01",),
        provinces=("0101",),
    )
    records = extract_route(driver, config)

    assert len(driver.visited_urls) == 2
    assert [r["Año"] for r in records] == [2024, 2025, 2025]


def test_read_list_item_reintenta_stale_tras_back() -> None:
    calls = {"count": 0}

    class _FlakyListDriver:
        def find_elements(self, by: str, value: str) -> list[_FakeElement]:
            calls["count"] += 1
            if calls["count"] < 2:
                raise StaleElementReferenceException("stale after back")
            return [
                _FakeElement(
                    attrs={"id": "tr0"},
                    children={("xpath", "./td[2]"): [_FakeElement("01: AMAZONAS")]},
                )
            ]

    row_id, name = mef_scraper._read_list_item(
        _FlakyListDriver(),
        "//tr[starts-with(@id, 'tr')]",
        "./td[2]",
        0,
        max_retries=3,
    )
    assert calls["count"] == 2
    assert row_id == "tr0"
    assert name == "01: AMAZONAS"


def test_wait_for_table_y_get_final_headers_validan_bordes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _TimeoutWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> Any:
            raise TimeoutException("table timeout")

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _TimeoutWait)
    with pytest.raises(RuntimeError, match="Tiempo agotado esperando la tabla"):
        mef_scraper.wait_for_table(object(), "ctl00_CPH1_Mt0")


def test_get_final_headers_rechaza_colspan_inconsistente() -> None:
    class _BadHeaderDriver:
        def find_element(self, by: str, value: str) -> _FakeElement:
            return _FakeElement(
                children={
                    ("xpath", ".//tr[1]/td | .//tr[1]/th"): [
                        _FakeElement("Ejecución", attrs={"colspan": "4"})
                    ],
                    ("xpath", ".//tr[2]/td | .//tr[2]/th"): [_FakeElement("Devengado")],
                }
            )

    with pytest.raises(RuntimeError, match="Encabezados inconsistentes"):
        get_final_headers(_BadHeaderDriver(), "ctl00_CPH1_Mt0")


def test_get_available_years_maneja_timeout_y_lista_vacia(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _TimeoutWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> Any:
            raise TimeoutException("dropdown timeout")

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _TimeoutWait)
    with pytest.raises(RuntimeError, match="selector de años"):
        mef_scraper.get_available_years(object(), "ctl00_CPH1_DrpYear")

    class _OkWait:
        def __init__(self, driver: Any, timeout: int) -> None:
            pass

        def until(self, condition: Any) -> Any:
            return object()

    class _EmptySelect:
        def __init__(self, element: Any) -> None:
            self.options = [_FakeElement(text="Todos", attrs={"value": "ALL"})]

    monkeypatch.setattr(mef_scraper, "WebDriverWait", _OkWait)
    monkeypatch.setattr(mef_scraper, "Select", _EmptySelect)
    with pytest.raises(RuntimeError, match="No se encontraron años disponibles"):
        mef_scraper.get_available_years(object(), "ctl00_CPH1_DrpYear")


def test_create_chrome_driver_configura_page_load_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.browser as browser

    captured: dict[str, Any] = {}

    class _FakeChrome:
        def __init__(self, service: Any = None, options: Any = None) -> None:
            captured["options"] = options

        def set_page_load_timeout(self, timeout: int) -> None:
            captured["timeout"] = timeout

    monkeypatch.setattr(browser.webdriver, "Chrome", _FakeChrome)
    browser.create_chrome_driver(headless=True, page_load_timeout=45)
    assert captured["timeout"] == 45


def test_matches_filter_ignora_tildes_y_diacriticos() -> None:
    assert matches_filter("12: JUNÍN", ("JUNIN",)) is True
    assert matches_filter("12: JUNIN", ("JUNÍN",)) is True
    assert matches_filter("10: EDUCACIÓN", ("educacion",)) is True
    assert matches_filter("03: APURÍMAC", ("APURIMAC",)) is True
    assert matches_filter("12: JUNÍN", ("LIMA",)) is False


def test_matches_entity_filter_por_ubigeo_codigo_y_parcial_sin_tildes() -> None:
    from src.mef_scraper import matches_entity_filter

    muni = "190105-301501: MUNICIPALIDAD DISTRITAL DE ONDORES"
    muni_tilde = "010102-300002: MUNICIPALIDAD DISTRITAL DE ASUNCIÓN"

    assert matches_entity_filter(muni, ("ONDORES",)) is True
    assert matches_entity_filter(muni, ("190105",)) is True
    assert matches_entity_filter(muni, ("190105-301501",)) is True
    assert matches_entity_filter(muni_tilde, ("ASUNCION",)) is True
    assert matches_entity_filter(muni, ("19010",)) is False
    assert matches_entity_filter(muni, ("CHACHAPOYAS",)) is False


def test_extract_route_filtra_municipalities_y_ejecutoras_en_memoria(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.mef_scraper import extract_route

    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2025, 2026],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    muni_driver = _FakePortalDriver()
    muni_cfg = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2025,
        end_year=2025,
        departments=("01",),
        provinces=("0101",),
        municipalities=("ASUNCION",),
    )
    muni_records = extract_route(muni_driver, muni_cfg)
    assert len(muni_records) == 1
    assert "ASUNCION" in str(muni_records[0]["Municipalidad"])

    sec_driver = _FakeSectoresDriver()
    sec_cfg = ActorConfig(
        route="SECTORES",
        start_year=2025,
        end_year=2025,
        sectors=("01",),
        pliegos=("001",),
        ejecutoras=("003-3",),
    )
    sec_records = extract_route(sec_driver, sec_cfg)
    assert len(sec_records) == 1
    assert sec_records[0]["Unidad Ejecutora"] == "003-3: SECRETARIA GENERAL - PCM"

    sec_empty_cfg = ActorConfig(
        route="SECTORES",
        start_year=2025,
        end_year=2025,
        sectors=("01",),
        pliegos=("001",),
        ejecutoras=("INEXISTENTE",),
    )
    assert extract_route(_FakeSectoresDriver(), sec_empty_cfg) == []


def test_extract_route_gobiernos_regionales_e2e_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.cleaner import clean_batch
    from src.mef_scraper import extract_route
    from src.routes import ROUTES

    assert "GOBIERNOS_REGIONALES" in ROUTES
    assert ROUTES["GOBIERNOS_REGIONALES"]["level_2"].row_match == (
        "R:",
        "GOBIERNOS REGIONALES",
    )

    class _FakeRegionalDriver(_FakeSectoresDriver):
        def click_id(self, element_id: str) -> None:
            if element_id == "ctl00_CPH1_RptData_ctl03_TD0":
                self.current_view = "gob_regional"
                return
            super().click_id(element_id)

    driver = _FakeRegionalDriver()
    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2025, 2026],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    config = ActorConfig(
        route="GOBIERNOS_REGIONALES",
        start_year=2025,
        end_year=2025,
        sectors=("01",),
        pliegos=("001",),
        max_items=1,
    )
    records = extract_route(driver, config)
    assert len(records) == 1
    cleaned = clean_batch(records, "GOBIERNOS_REGIONALES")
    assert cleaned[0]["Ejecutora_Codigo"] == "003-3"


def test_extract_route_selecciona_activity_project_y_fecha_actualizacion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.mef_scraper import extract_route

    selected_dropdowns: list[tuple[str, str | int]] = []

    class _PortalWithUpdateDriver(_FakePortalDriver):
        def find_element(self, by: str, value: str) -> _FakeElement:
            if (by, value) == ("tag name", "body"):
                return _FakeElement(
                    "Los montos están en Soles.\n"
                    "La información se actualiza mensualmente. "
                    "Última actualización: 30 de noviembre de 2026."
                )
            return super().find_element(by, value)

    driver = _PortalWithUpdateDriver()
    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2025, 2026],
    )

    def _fake_select(d: Any, elem_id: str, opt: str | int, timeout: int = 15, max_retries: int = 3) -> None:
        selected_dropdowns.append((elem_id, opt))
        if elem_id == "ctl00_CPH1_DrpYear":
            d.select_year(opt)

    monkeypatch.setattr(mef_scraper, "select_dropdown_option", _fake_select)

    config = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2025,
        end_year=2025,
        activity_project="PROYECTO",
        departments=("01",),
        provinces=("0101",),
        max_items=1,
    )
    records = extract_route(driver, config)

    assert ("ctl00_CPH1_DrpActProy", "Proyecto") in selected_dropdowns
    assert len(records) == 1
    assert records[0]["Moneda"] == "PEN"
    assert records[0]["Fecha_Actualizacion_Portal"] == "30 de noviembre de 2026"


def test_extract_route_breakdown_by_fuente_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.cleaner import clean_batch
    from src.mef_scraper import extract_route

    class _FakeBreakdownDriver(_FakePortalDriver):
        def find_elements(self, by: str, value: str) -> list[_FakeElement]:
            if (by, value) == ("xpath", "//tr[starts-with(@id, 'tr')]") and self.current_view == "municipalities":
                return [
                    _FakeElement(
                        attrs={"id": "tr0"},
                        children={
                            ("xpath", "./td[2]"): [
                                _FakeElement("010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS")
                            ]
                        },
                    ),
                    _FakeElement(
                        attrs={"id": "tr1"},
                        children={
                            ("xpath", "./td[2]"): [
                                _FakeElement("010102-300002: MUNICIPALIDAD DISTRITAL DE ASUNCION")
                            ]
                        },
                    ),
                ]
            if (by, value) == ("css selector", "table.Data tr[id^='tr']") and self.current_view == "breakdown":
                return [
                    _FakeElement(
                        children={
                            ("tag name", "td"): [
                                _FakeElement(""),
                                _FakeElement("1: RECURSOS ORDINARIOS"),
                                _FakeElement("100"),
                                _FakeElement("200"),
                                _FakeElement("150"),
                                _FakeElement("140"),
                                _FakeElement("130"),
                                _FakeElement("120"),
                                _FakeElement("110"),
                                _FakeElement("60.0"),
                            ]
                        }
                    )
                ]
            return super().find_elements(by, value)

        def find_element(self, by: str, value: str) -> _FakeElement:
            if (by, value) == ("id", "ctl00_CPH1_Mt0") and self.current_view == "breakdown":
                top = [
                    _FakeElement(""),
                    _FakeElement("Fuente de Financiamiento"),
                    _FakeElement("PIA"),
                    _FakeElement("PIM"),
                    _FakeElement("Certificación"),
                    _FakeElement("Compromiso Anual"),
                    _FakeElement("Ejecución", attrs={"colspan": "4"}),
                ]
                bottom = [
                    _FakeElement("Atención de Compromiso Mensual"),
                    _FakeElement("Devengado"),
                    _FakeElement("Girado"),
                    _FakeElement("Avance %"),
                ]
                return _FakeElement(
                    children={
                        ("xpath", ".//tr[1]/td | .//tr[1]/th"): top,
                        ("xpath", ".//tr[2]/td | .//tr[2]/th"): bottom,
                    }
                )
            return super().find_element(by, value)

        def click_id(self, element_id: str) -> None:
            if element_id == "tr1" and self.current_view == "municipalities":
                self._push_view("muni_selected")
                return
            if element_id == "ctl00_CPH1_BtnFuenteAgregada":
                self.current_view = "breakdown"
                return
            super().click_id(element_id)

    driver = _FakeBreakdownDriver()
    monkeypatch.setattr(mef_scraper, "switch_to_frame", lambda d, f, timeout=15: None)
    monkeypatch.setattr(
        mef_scraper,
        "click_on_element",
        lambda d, elem_id, timeout=15, max_retries=3: d.click_id(elem_id),
    )
    monkeypatch.setattr(
        mef_scraper,
        "get_available_years",
        lambda d, elem_id, timeout=15: [2025, 2026],
    )
    monkeypatch.setattr(
        mef_scraper,
        "select_dropdown_option",
        lambda d, elem_id, opt, timeout=15, max_retries=3: d.select_year(opt),
    )

    config = ActorConfig(
        route="MUNICIPALIDADES",
        start_year=2025,
        end_year=2025,
        departments=("01",),
        provinces=("0101",),
        municipalities=("ASUNCION",),
        breakdown_by="FUENTE",
    )
    records = extract_route(driver, config)
    assert len(records) == 1
    assert records[0]["Fuente de Financiamiento"] == "1: RECURSOS ORDINARIOS"

    cleaned = clean_batch(records, "MUNICIPALIDADES")
    assert cleaned[0]["Municipalidad_Nombre"] == "MUNICIPALIDAD DISTRITAL DE ASUNCION"
    assert cleaned[0]["Fuente de Financiamiento"] == "1: RECURSOS ORDINARIOS"
    assert cleaned[0]["PIA"] == 100.0
