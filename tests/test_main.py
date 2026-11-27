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


class _FakeActor:
    def __init__(self, payload: Any) -> None:
        self._payload = payload
        self.log = _FakeLog()
        self.status_messages: list[str] = []
        self.failed_messages: list[str] = []

    async def get_input(self) -> Any:
        return self._payload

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
async def test_run_with_actor_municipalidades_ejecuta_y_cierra_driver() -> None:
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

    def _extractor(driver: Any, config: ActorConfig, logger: Any = None) -> list[dict[str, Any]]:
        assert driver is fake_driver
        assert config.route == "MUNICIPALIDADES"
        return [{"Año": 2025, "Municipalidad": "DEMO"}]

    records = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=_extractor,
    )

    assert records == [{"Año": 2025, "Municipalidad": "DEMO"}]
    assert fake_driver.quit_called is True
    assert not actor.failed_messages
    assert len(actor.status_messages) == 1
    assert "Registros extraídos: 1" in actor.status_messages[0]


@pytest.mark.asyncio
async def test_run_with_actor_cierra_driver_si_falla_extraccion() -> None:
    actor = _FakeActor({"route": "MUNICIPALIDADES", "startYear": 2025, "endYear": 2025})
    fake_driver = _FakeDriver()

    def _failing_extractor(driver: Any, config: ActorConfig, logger: Any = None) -> list[dict[str, Any]]:
        raise RuntimeError("Error simulado en portal")

    records = await run_with_actor(
        actor,
        driver_factory=lambda: fake_driver,
        municipal_extractor=_failing_extractor,
    )

    assert records is None
    assert fake_driver.quit_called is True
    assert len(actor.failed_messages) == 1
    assert "Error simulado en portal" in actor.failed_messages[0]


@pytest.mark.asyncio
async def test_run_with_actor_rechaza_sectores_hasta_mef05() -> None:
    actor = _FakeActor({"route": "SECTORES", "startYear": 2025, "endYear": 2025})

    records = await run_with_actor(actor)

    assert records is None
    assert len(actor.failed_messages) == 1
    assert "MEF-05" in actor.failed_messages[0]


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

    records = await run_with_actor(actor)

    assert records is None
    assert not actor.status_messages
    assert len(actor.failed_messages) == 1
    assert "Configuración de entrada inválida" in actor.failed_messages[0]


@pytest.mark.asyncio
async def test_main_con_almacenamiento_local_apify(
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
    monkeypatch.setattr(main_module, "create_chrome_driver", lambda: fake_driver)
    monkeypatch.setattr(
        main_module,
        "extract_municipalities",
        lambda driver, config, logger=None: [{"Año": 2025}],
    )
    monkeypatch.setenv("APIFY_LOCAL_STORAGE_DIR", str(storage_dir))

    with pytest.raises(SystemExit) as exc_info:
        await main()

    assert exc_info.value.code == 0
    assert fake_driver.quit_called is True
