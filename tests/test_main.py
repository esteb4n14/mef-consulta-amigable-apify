"""Pruebas del punto de entrada del Actor MEF."""

import json
from pathlib import Path
from typing import Any

import pytest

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


@pytest.mark.asyncio
async def test_run_with_actor_valido_registra_filtros_y_limite() -> None:
    actor = _FakeActor(
        {
            "route": "SECTORES",
            "startYear": 2024,
            "endYear": 2025,
            "sectors": ["EDUCACION"],
            "maxItems": 25,
        }
    )

    config = await run_with_actor(actor)

    assert config == ActorConfig(
        route="SECTORES",
        start_year=2024,
        end_year=2025,
        sectors=("EDUCACION",),
        max_items=25,
    )
    assert not actor.failed_messages
    assert len(actor.status_messages) == 1
    assert "Ruta: SECTORES" in actor.status_messages[0]
    assert "Años: 2024-2025" in actor.status_messages[0]
    assert "Sectores: EDUCACION" in actor.status_messages[0]
    assert "Límite: 25" in actor.status_messages[0]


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

    config = await run_with_actor(actor)

    assert config is None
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
                "startYear": 2024,
                "endYear": 2025,
                "departments": ["AMAZONAS"],
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("APIFY_LOCAL_STORAGE_DIR", str(storage_dir))
    with pytest.raises(SystemExit) as exc_info:
        await main()

    assert exc_info.value.code == 0
