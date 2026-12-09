"""Pruebas del punto de entrada del Actor MEF."""

import json
from pathlib import Path
from typing import Any

import pytest

import src.main as main_module
from src.input_config import ActorConfig
from src.main import main, run_with_actor


class _FakeLog:
    def __init__(self) -> None:
        self.infos: list[str] = []
        self.errors: list[str] = []

    def info(self, msg: str) -> None:
        self.infos.append(msg)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warning(self, msg: str) -> None:
        self.infos.append(msg)


class _FakeActor:
    def __init__(self, payload: Any) -> None:
        self._payload = payload
        self.log = _FakeLog()
        self.status_messages: list[str] = []
        self.failed_messages: list[str] = []
        self.pushed_batches: list[list[dict[str, Any]]] = []

    async def get_input(self) -> Any:
        return self._payload

    async def push_data(self, data: list[dict[str, Any]]) -> None:
        self.pushed_batches.append(list(data))

    async def set_status_message(self, message: str) -> None:
        self.status_messages.append(message)

    async def fail(self, status_message: str = "") -> None:
        self.failed_messages.append(status_message)


class _FakeDriver:
    def __init__(self) -> None:
        self.quit_called = False

    def quit(self) -> None:
        self.quit_called = True


@pytest.mark.asyncio
async def test_run_with_actor_municipalidades_publica_por_lote_y_cierra_driver() -> None:
    actor = _FakeActor(
        {
            "route": "MUNICIPALIDADES",
            "startYear": 2025,
            "endYear": 2025,
            "departments": ["AMAZONAS"],
            "maxItems": 5,
        }
    )
    fake_driver = _FakeDriver()

    def _extractor(
        driver: Any,
        config: ActorConfig,
        logger: Any = None,
        on_batch: Any = None,
        collect_records: bool = True,
    ) -> list[dict[str, Any]]:
        assert driver is fake_driver
        assert config.route == "MUNICIPALIDADES"
        assert collect_records is False
        assert on_batch is not None
        on_batch([{"Año": 2025, "Municipalidad": "MUNI 1"}])
        on_batch(
            [
                {"Año": 2025, "Municipalidad": "MUNI 2"},
                {"Año": 2025, "Municipalidad": "MUNI 3"},
            ]
        )
        return []

    total = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=_extractor,
    )

    assert total == 3
    assert len(actor.pushed_batches) == 2
    assert fake_driver.quit_called is True
    assert not actor.failed_messages
    assert len(actor.status_messages) == 3
    assert "Registros publicados en Dataset: 3" in actor.status_messages[-1]


@pytest.mark.asyncio
async def test_run_with_actor_fallo_parcial_informa_publicados_y_cierra_driver() -> None:
    actor = _FakeActor({"route": "MUNICIPALIDADES", "startYear": 2025, "endYear": 2025})
    fake_driver = _FakeDriver()

    def _failing_extractor(
        driver: Any,
        config: ActorConfig,
        logger: Any = None,
        on_batch: Any = None,
        collect_records: bool = True,
    ) -> list[dict[str, Any]]:
        on_batch([{"Año": 2025, "Municipalidad": "MUNI 1"}])
        raise RuntimeError("Error simulado en portal")

    total = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=_failing_extractor,
    )

    assert total is None
    assert len(actor.pushed_batches) == 1
    assert fake_driver.quit_called is True
    assert len(actor.failed_messages) == 1
    assert "registros ya publicados en Dataset: 1" in actor.failed_messages[0]
    assert "Error simulado en portal" in actor.failed_messages[0]


@pytest.mark.asyncio
async def test_run_with_actor_sectores_publica_lotes() -> None:
    actor = _FakeActor(
        {
            "route": "SECTORES",
            "startYear": 2025,
            "endYear": 2025,
            "sectors": ["01"],
        }
    )
    fake_driver = _FakeDriver()

    def _extractor(
        driver: Any,
        config: ActorConfig,
        logger: Any = None,
        on_batch: Any = None,
        collect_records: bool = True,
    ) -> list[dict[str, Any]]:
        assert config.route == "SECTORES"
        assert collect_records is False
        on_batch(
            [
                {
                    "Año": 2025,
                    "Sector": "01: PRESIDENCIA DEL CONSEJO DE MINISTROS",
                    "Pliego": "001: PRESIDENCIA DEL CONSEJO DE MINISTROS",
                    "Unidad Ejecutora": "003-3: SECRETARIA GENERAL - PCM",
                }
            ]
        )
        return []

    total = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=_extractor,
    )

    assert total == 1
    assert len(actor.pushed_batches) == 1
    assert actor.pushed_batches[0][0]["Sector_Codigo"] == "01"
    assert actor.pushed_batches[0][0]["Ejecutora_Codigo"] == "003-3"
    assert actor.pushed_batches[0][0]["Ejecutora_Nombre"] == "SECRETARIA GENERAL - PCM"
    assert fake_driver.quit_called is True
    assert actor.failed_messages == []
    assert any("SECTORES" in msg for msg in actor.status_messages)


@pytest.mark.asyncio
async def test_run_with_actor_sin_resultados_informa_advertencia() -> None:
    actor = _FakeActor(
        {
            "route": "SECTORES",
            "startYear": 2025,
            "endYear": 2025,
        }
    )
    fake_driver = _FakeDriver()

    total = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=lambda *args, **kwargs: [],
    )

    assert total == 0
    assert actor.failed_messages == []
    assert any("sin resultados" in msg for msg in actor.status_messages)


@pytest.mark.asyncio
async def test_run_with_actor_combinacion_invalida_marca_fallo() -> None:
    actor = _FakeActor(
        {
            "route": "MUNICIPALIDADES",
            "startYear": 2025,
            "endYear": 2025,
            "sectors": ["SALUD"],
        }
    )

    total = await run_with_actor(actor)

    assert total is None
    assert not actor.status_messages
    assert len(actor.failed_messages) == 1
    assert "Configuración de entrada inválida" in actor.failed_messages[0]


@pytest.mark.asyncio
async def test_main_con_almacenamiento_local_apify_guarda_dataset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage_dir = tmp_path / "apify_storage"
    kvs_dir = storage_dir / "key_value_stores" / "default"
    kvs_dir.mkdir(parents=True)
    (kvs_dir / "INPUT.json").write_text(
        json.dumps(
            {
                "route": "MUNICIPALIDADES",
                "startYear": 2025,
                "endYear": 2025,
                "departments": ["AMAZONAS"],
            }
        ),
        encoding="utf-8",
    )

    fake_driver = _FakeDriver()

    def _stub_extractor(
        driver: Any,
        config: ActorConfig,
        logger: Any = None,
        on_batch: Any = None,
        collect_records: bool = True,
    ) -> list[dict[str, Any]]:
        assert collect_records is False
        on_batch(
            [
                {
                    "Año": 2025,
                    "Departamento": "01: AMAZONAS",
                    "Provincia": "0101: CHACHAPOYAS",
                    "Municipalidad": "010101-300001: MUNICIPALIDAD PROVINCIAL DE CHACHAPOYAS",
                }
            ]
        )
        return []

    monkeypatch.setattr(main_module, "create_chrome_driver", lambda: fake_driver)
    monkeypatch.setattr(main_module, "extract_route", _stub_extractor)
    monkeypatch.setenv("APIFY_LOCAL_STORAGE_DIR", str(storage_dir))

    with pytest.raises(SystemExit) as exc_info:
        await main()

    assert exc_info.value.code == 0
    assert fake_driver.quit_called is True

    dataset_files = sorted(
        p
        for p in (storage_dir / "datasets" / "default").glob("*.json")
        if p.name != "__metadata__.json"
    )
    assert len(dataset_files) == 1
    saved_item = json.loads(dataset_files[0].read_text(encoding="utf-8"))
    assert saved_item["Año"] == 2025
    assert saved_item["Departamento_Codigo"] == "01"
    assert saved_item["Departamento_Nombre"] == "AMAZONAS"


@pytest.mark.asyncio
async def test_run_with_actor_route_extractor_y_quit_seguro_en_finally() -> None:
    actor = _FakeActor({"route": "SECTORES", "startYear": 2026, "endYear": 2026})

    class _BrokenQuitDriver:
        def quit(self) -> None:
            raise RuntimeError("quit failed")

    def _extractor(
        driver: Any,
        config: ActorConfig,
        logger: Any = None,
        on_batch: Any = None,
        collect_records: bool = True,
    ) -> list[dict[str, Any]]:
        on_batch([{"Año": 2026, "Sector": "01: PCM"}])
        on_batch([{"Año": 2026, "Sector": "02: JUSTICIA"}])
        raise RuntimeError("scrape error")

    total = await run_with_actor(
        actor,
        driver_factory=_BrokenQuitDriver,
        route_extractor=_extractor,
        status_interval_seconds=60.0,
    )

    assert total is None
    assert len(actor.failed_messages) == 1
    assert "scrape error" in actor.failed_messages[0]
    assert any("No se pudo cerrar el navegador limpiamente" in msg for msg in actor.log.infos)
    assert len(actor.status_messages) == 2


def test_format_config_summary_incluye_municipalidades_y_ejecutoras() -> None:
    from src.main import format_config_summary

    muni_summary = format_config_summary(
        ActorConfig(
            route="MUNICIPALIDADES",
            start_year=2026,
            end_year=2026,
            departments=("JUNIN",),
            provinces=("1201",),
            municipalities=("ONDORES",),
        )
    )
    assert "Municipalidades: ONDORES" in muni_summary

    sec_summary = format_config_summary(
        ActorConfig(
            route="SECTORES",
            start_year=2026,
            end_year=2026,
            sectors=("01",),
            pliegos=("001",),
            ejecutoras=("003-3",),
        )
    )
    assert "Ejecutoras: 003-3" in sec_summary

    proj_summary = format_config_summary(
        ActorConfig(
            route="MUNICIPALIDADES",
            start_year=2026,
            end_year=2026,
            activity_project="PROYECTO",
        )
    )
    assert "Tipo: PROYECTO" in proj_summary

    breakdown_summary = format_config_summary(
        ActorConfig(
            route="MUNICIPALIDADES",
            start_year=2026,
            end_year=2026,
            breakdown_by="FUENTE",
            max_items=3,
        )
    )
    assert "Desglose: FUENTE" in breakdown_summary
