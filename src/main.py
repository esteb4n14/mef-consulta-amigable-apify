"""Punto de entrada principal del Actor Apify MEF Consulta Amigable."""

from typing import Any

from apify import Actor

from .input_config import ActorConfig, validate_input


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


async def run_with_actor(actor: Any) -> ActorConfig | None:
    """Lee y valida la entrada del Actor y registra su configuración."""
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
    await actor.set_status_message(
        f"Configuración MEF validada ({summary}). "
        "Extracción pendiente de implementación en siguientes historias."
    )
    actor.log.info("Ejecución del Actor finalizada correctamente.")
    return config


async def main() -> None:
    """Ejecuta el ciclo de vida del Actor de Apify."""
    async with Actor:
        await run_with_actor(Actor)
