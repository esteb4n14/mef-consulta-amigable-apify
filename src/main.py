"""Punto de entrada principal del Actor Apify MEF Consulta Amigable."""

import asyncio
from collections.abc import Callable
import time
from typing import Any

from apify import Actor

from .browser import create_chrome_driver
from .cleaner import clean_batch
from .input_config import ActorConfig, validate_input
from .mef_scraper import Record, extract_route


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
        ("Municipalidades", config.municipalities),
        ("Sectores", config.sectors),
        ("Pliegos", config.pliegos),
        ("Ejecutoras", config.ejecutoras),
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
    type_text = (
        f" | Tipo: {config.activity_project}"
        if config.activity_project != "TODOS"
        else ""
    )
    breakdown_text = (
        f" | Desglose: {config.breakdown_by}"
        if config.breakdown_by != "NINGUNO"
        else ""
    )
    return (
        f"Ruta: {config.route} | Años: {years_text}{type_text}{breakdown_text} | "
        f"Filtros: {filters_text}{limit_text}"
    )


STATUS_UPDATE_INTERVAL_SECONDS: float = 5.0


async def run_with_actor(
    actor: Any,
    driver_factory: Callable[[], Any] | None = None,
    route_extractor: Callable[..., list[Record]] | None = None,
    municipal_extractor: Callable[..., list[Record]] | None = None,
    status_interval_seconds: float = STATUS_UPDATE_INTERVAL_SECONDS,
) -> int | None:
    """Valida entrada, extrae por lotes, publica en Dataset y cierra recursos."""
    resolved_driver_factory = driver_factory or create_chrome_driver
    resolved_extractor = route_extractor or municipal_extractor or extract_route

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
    await actor.set_status_message(f"Iniciando extracción ({summary})...")

    loop = asyncio.get_running_loop()
    published_count = 0
    last_status_at: float | None = None

    def push_batch(batch: list[Record]) -> None:
        nonlocal published_count, last_status_at
        if not batch:
            return
        cleaned_batch = clean_batch(batch, config.route)
        asyncio.run_coroutine_threadsafe(actor.push_data(cleaned_batch), loop).result()
        published_count += len(cleaned_batch)

        now = time.monotonic()
        if last_status_at is None or (now - last_status_at) >= status_interval_seconds:
            last_status_at = now
            asyncio.run_coroutine_threadsafe(
                actor.set_status_message(
                    f"Extrayendo {config.route}... {published_count} registros publicados."
                ),
                loop,
            ).result()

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
        message = (
            f"No se pudo completar la extracción de {config.route}{partial_note}: "
            f"{type(exc).__name__}: {exc}"
        )
        actor.log.error(message)
        await actor.fail(status_message=message)
        return None
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception as quit_exc:
                actor.log.warning(
                    f"No se pudo cerrar el navegador limpiamente: {type(quit_exc).__name__}: {quit_exc}"
                )

    if published_count == 0:
        empty_message = (
            f"Extracción de {config.route} finalizada sin resultados ({summary}). "
            "Verifica los años o filtros ingresados."
        )
        actor.log.warning(empty_message)
        await actor.set_status_message(empty_message)
        return 0

    await actor.set_status_message(
        f"Extracción de {config.route} completada ({summary}). "
        f"Registros publicados en Dataset: {published_count}."
    )
    actor.log.info(
        f"Extracción de {config.route} finalizada correctamente. "
        f"Total registros publicados: {published_count}."
    )
    return published_count


async def main() -> None:
    """Ejecuta el ciclo de vida del Actor de Apify."""
    async with Actor:
        await run_with_actor(Actor)
