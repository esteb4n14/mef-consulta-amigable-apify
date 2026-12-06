"""Punto de entrada principal del Actor Apify MEF Consulta Amigable."""

import asyncio
from collections.abc import Callable
from typing import Any

from apify import Actor

from .browser import create_chrome_driver
from .input_config import ActorConfig, validate_input
from .mef_scraper import Record, extract_municipalities


def format_config_summary(config: ActorConfig) -> str:
    """Construye un resumen legible para usuarios no técnicos."""
    years_text = (
        str(config.start_year)
        if config.start_year == config.end_year
        else f"{config.start_year}-{config.end_year}"
    )

    active_filters: list[str] = []
    for label, values in (
        ("Departamentos", config.departments),
        ("Provincias", config.provinces),
        ("Sectores", config.sectors),
        ("Pliegos", config.pliegos),
    ):
        if values:
            active_filters.append(f"{label}: {', '.join(values)}")

    filters_text = (
        "; ".join(active_filters)
        if active_filters
        else "Sin filtros (extracción completa)"
    )
    limit_text = (
        f" | Límite: {config.max_items}"
        if config.max_items is not None
        else ""
    )
    return (
        f"Ruta: {config.route} | Años: {years_text} | "
        f"Filtros: {filters_text}{limit_text}"
    )


async def run_with_actor(
    actor: Any,
    driver_factory: Callable[[], Any] | None = None,
    municipal_extractor: Callable[..., list[Record]] | None = None,
) -> int | None:
    """Valida entrada, extrae por lotes, publica en Dataset y cierra recursos."""
    resolved_driver_factory = driver_factory or create_chrome_driver
    resolved_extractor = municipal_extractor or extract_municipalities

    actor.log.info("Iniciando Actor MEF Consulta Amigable...")
    raw_input = await actor.get_input()

    try:
        config = validate_input(raw_input)
    except ValueError as exc:
        message = f"Configuración de entrada inválida: {exc}"
        actor.log.error(message)
        await actor.fail(status_message=message)
        return None

    summary = format_config_summary(config)
    actor.log.info(f"Configuración validada. {summary}")

    if config.route != "MUNICIPALIDADES":
        message = (
            f"La ruta '{config.route}' aún no está implementada "
            "(se habilitará en MEF-05)."
        )
        actor.log.error(message)
        await actor.fail(status_message=message)
        return None

    loop = asyncio.get_running_loop()
    published_count = 0

    def push_batch(batch: list[Record]) -> None:
        nonlocal published_count
        if not batch:
            return
        future = asyncio.run_coroutine_threadsafe(actor.push_data(batch), loop)
        future.result()
        published_count += len(batch)

    driver = None
    try:
        driver = resolved_driver_factory()
        await asyncio.to_thread(
            resolved_extractor,
            driver,
            config,
            logger=actor.log,
            on_batch=push_batch,
            collect_records=False,
        )
    except Exception as exc:
        partial_note = (
            f" (registros ya publicados en Dataset: {published_count})"
            if published_count > 0
            else ""
        )
        message = f"Error durante la extracción de Municipalidades{partial_note}: {exc}"
        actor.log.error(message)
        await actor.fail(status_message=message)
        return None
    finally:
        if driver is not None:
            driver.quit()

    await actor.set_status_message(
        f"Extracción municipal completada ({summary}). "
        f"Registros publicados en Dataset: {published_count}."
    )
    actor.log.info(
        "Extracción municipal finalizada correctamente. "
        f"Total registros publicados: {published_count}."
    )
    return published_count


async def main() -> None:
    """Ejecuta el ciclo de vida del Actor de Apify."""
    async with Actor:
        await run_with_actor(Actor)
