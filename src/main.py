"""Punto de entrada principal del Actor Apify MEF Consulta Amigable."""

from typing import Any

from apify import Actor

from .input_config import ActorConfig, validate_input


async def run_with_actor(actor: Any) -> ActorConfig | None:
    """Lee y valida la entrada del Actor y registra su estado inicial."""
    actor.log.info("Iniciando Actor MEF Consulta Amigable...")
    raw_input = await actor.get_input()

    try:
        config = validate_input(raw_input)
    except ValueError as exc:
        message = f"Configuración de entrada inválida: {exc}"
        actor.log.error(message)
        await actor.fail(status_message=message)
        return None

    years_text = ", ".join(str(year) for year in config.years)
    actor.log.info(
        f"Configuración validada. Ruta: {config.route} | Años: [{years_text}]"
    )
    await actor.set_status_message(
        f"Esqueleto MEF inicializado ({config.route}: {years_text}). "
        "Extracción pendiente de implementación en siguientes historias."
    )
    actor.log.info("Ejecución inicial del esqueleto del Actor finalizada correctamente.")
    return config


async def main() -> None:
    """Ejecuta el ciclo de vida del Actor de Apify."""
    async with Actor:
        await run_with_actor(Actor)
