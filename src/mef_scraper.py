"""Navegación y extracción de datos del portal MEF Consulta Amigable."""

from collections.abc import Callable
from dataclasses import dataclass
import re
from typing import Any
import unicodedata

from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from .input_config import ActorConfig
from .routes import (
    ACTIVITY_PROJECT_OPTIONS,
    GLOBAL_SELECTORS,
    MEF_URL,
    RouteLevel,
    build_route_levels,
)

DEFAULT_TIMEOUT_SECONDS: int = 15
DEFAULT_MAX_RETRIES: int = 3
PORTAL_CURRENCY: str = "PEN"

Record = dict[str, str | int | None]
BatchCallback = Callable[[list[Record]], None]


@dataclass
class _ExtractionState:
    records: list[Record]
    headers: list[str]
    total_count: int = 0
    collect_records: bool = True
    portal_last_updated: str | None = None


def _normalize_text(text: str) -> str:
    """Normaliza mayúsculas, espacios y elimina tildes/diacríticos."""
    decomposed = unicodedata.normalize("NFKD", text.strip().upper())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def matches_filter(item_text: str, filters: tuple[str, ...]) -> bool:
    """Evalúa coincidencia case-insensitive y sin tildes por texto, código o nombre."""
    if not filters:
        return True

    full_text = _normalize_text(item_text)
    candidates = {full_text}
    if ":" in full_text:
        code, _, label = full_text.partition(":")
        candidates.add(code.strip())
        candidates.add(label.strip())

    return any(_normalize_text(filt) in candidates for filt in filters)


def matches_entity_filter(entity_text: str, filters: tuple[str, ...]) -> bool:
    """Evalúa coincidencia para entidad final por código/ubigeo o texto parcial sin tildes."""
    if not filters:
        return True

    full_text = _normalize_text(entity_text)
    if ":" in full_text:
        code, _, label = full_text.partition(":")
        code = code.strip()
        label = label.strip()
    else:
        code = ""
        label = full_text

    for filt in filters:
        token = _normalize_text(filt)
        if not token:
            continue
        if token.replace("-", "").isdigit():
            if token == code or code.startswith(f"{token}-"):
                return True
        elif token in label or token in full_text:
            return True
    return False


def switch_to_frame(
    driver: Any,
    frame_name: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> None:
    """Cambia al frame indicado y verifica que su <body> esté disponible."""
    try:
        driver.switch_to.default_content()
        WebDriverWait(driver, timeout).until(
            EC.frame_to_be_available_and_switch_to_it((By.NAME, frame_name))
        )
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
    except Exception as exc:
        raise RuntimeError(
            f"No se pudo cargar el frame '{frame_name}' del portal MEF."
        ) from exc


def navigate_to_portal(
    driver: Any,
    url: str = MEF_URL,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> None:
    """Abre el portal MEF y entra al frame principal."""
    driver.get(url)
    switch_to_frame(driver, GLOBAL_SELECTORS["main_frame"], timeout=timeout)


def click_on_element(
    driver: Any,
    element_id: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> None:
    """Hace clic en un elemento por ID con reintentos acotados ante referencias obsoletas."""
    for attempt in range(1, max_retries + 1):
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, element_id))
            )
            element.click()
            return
        except StaleElementReferenceException as exc:
            if attempt == max_retries:
                raise RuntimeError(
                    f"El elemento '{element_id}' permaneció obsoleto tras {max_retries} intentos."
                ) from exc
        except TimeoutException as exc:
            raise RuntimeError(
                f"Tiempo agotado esperando que '{element_id}' sea clickeable."
            ) from exc


def get_available_years(
    driver: Any,
    element_id: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[int]:
    """Obtiene los años numéricos disponibles en el selector del portal."""
    try:
        select_element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.ID, element_id))
        )
    except TimeoutException as exc:
        raise RuntimeError(
            f"Tiempo agotado esperando el selector de años '{element_id}'."
        ) from exc

    select = Select(select_element)
    years: list[int] = []
    for option in select.options:
        text = (option.get_attribute("value") or option.text or "").strip()
        if text.isdigit():
            years.append(int(text))

    if not years:
        raise RuntimeError(
            f"No se encontraron años disponibles en el selector '{element_id}'."
        )
    return sorted(years)


def select_dropdown_option(
    driver: Any,
    element_id: str,
    option_value: str | int,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> None:
    """Selecciona una opción en un <select> por value con reintentos acotados."""
    for attempt in range(1, max_retries + 1):
        try:
            select_element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, element_id))
            )
            Select(select_element).select_by_value(str(option_value))
            return
        except StaleElementReferenceException as exc:
            if attempt == max_retries:
                raise RuntimeError(
                    f"El selector '{element_id}' permaneció obsoleto tras {max_retries} intentos."
                ) from exc
        except (TimeoutException, NoSuchElementException) as exc:
            raise RuntimeError(
                f"No se pudo seleccionar la opción '{option_value}' en '{element_id}'."
            ) from exc


def wait_for_table(
    driver: Any,
    table_id: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> Any:
    """Espera explícitamente a que la tabla de datos esté presente en el DOM."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.ID, table_id))
        )
    except TimeoutException as exc:
        raise RuntimeError(
            f"Tiempo agotado esperando la tabla '{table_id}' del portal MEF."
        ) from exc


def get_final_headers(
    driver: Any,
    table_id: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[str]:
    """Extrae encabezados manteniendo el orden y resolviendo agrupaciones colspan."""
    tabla = wait_for_table(driver, table_id, timeout=timeout)
    fila_superior = tabla.find_elements(By.XPATH, ".//tr[1]/td | .//tr[1]/th")
    fila_inferior = tabla.find_elements(By.XPATH, ".//tr[2]/td | .//tr[2]/th")

    if not fila_superior:
        raise RuntimeError(
            f"La tabla '{table_id}' no contiene fila de encabezados."
        )

    encabezados: list[str] = []
    idx_inferior = 0

    for i, celda in enumerate(fila_superior):
        if i == 0 and not celda.text.strip():
            continue

        colspan = celda.get_attribute("colspan")
        if colspan:
            span = int(colspan)
            if idx_inferior + span > len(fila_inferior):
                raise RuntimeError(
                    f"Encabezados inconsistentes en '{table_id}': colspan={span} "
                    f"excede las {len(fila_inferior)} subcolumnas disponibles."
                )
            for _ in range(span):
                encabezados.append(fila_inferior[idx_inferior].text.strip())
                idx_inferior += 1
        else:
            encabezados.append(celda.text.strip())

    return encabezados


def extract_table_data(driver: Any) -> list[list[str]]:
    """Extrae las filas de datos de la tabla `table.Data` omitiendo la columna de botón."""
    datos_tabla: list[list[str]] = []
    filas = driver.find_elements(By.CSS_SELECTOR, "table.Data tr[id^='tr']")

    for fila in filas:
        celdas = fila.find_elements(By.TAG_NAME, "td")
        datos = [td.text.strip() for td in celdas[1:]]
        if datos:
            datos_tabla.append(datos)

    return datos_tabla


def extract_portal_last_updated(driver: Any) -> str | None:
    """Extrae la fecha de última actualización visible en el frame del portal MEF."""
    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text or ""
    except Exception:
        return None
    match = re.search(
        r"Última actualización:\s*([^\.\r\n]+)",
        body_text,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    return match.group(1).strip()


def _build_records(
    year: int,
    context: dict[str, str],
    headers: list[str],
    rows: list[list[str]],
    portal_last_updated: str | None = None,
) -> list[Record]:
    records: list[Record] = []
    for row in rows:
        if len(row) != len(headers):
            raise RuntimeError(
                f"Desajuste de columnas: se esperaban {len(headers)} encabezados "
                f"pero la fila tiene {len(row)} valores."
            )
        record: Record = {
            "Año": year,
            "Moneda": PORTAL_CURRENCY,
            "Fecha_Actualizacion_Portal": portal_last_updated,
            **context,
        }
        for header, value in zip(headers, row):
            record[header] = value
        records.append(record)
    return records


def _get_filters_for_level(
    config: ActorConfig,
    level: RouteLevel,
) -> tuple[str, ...]:
    if not level.filter_key:
        return ()
    return getattr(config, level.filter_key, ())


def _limit_reached(config: ActorConfig, state: _ExtractionState) -> bool:
    return config.max_items is not None and state.total_count >= config.max_items


def _read_row_text(row: Any) -> str:
    text = (row.text or "").strip()
    if text:
        return text.upper()
    cells = row.find_elements(By.XPATH, "./td")
    return " ".join((cell.text or "").strip() for cell in cells).strip().upper()


def _select_matching_row(
    driver: Any,
    row_match: tuple[str, ...],
    fallback_button_id: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> None:
    """Selecciona una fila de nivel por coincidencia de texto, evitando índices posicionales."""
    rows = driver.find_elements(By.XPATH, "//tr[starts-with(@id, 'tr')]")
    if not rows:
        if fallback_button_id:
            click_on_element(driver, fallback_button_id, timeout=timeout)
            return
        raise RuntimeError(
            f"No se encontraron filas para seleccionar {row_match} en el portal MEF."
        )

    expected_tokens = tuple(token.strip().upper() for token in row_match if token.strip())
    for row in rows:
        row_text = _read_row_text(row)
        if any(token in row_text for token in expected_tokens):
            td_matches = row.find_elements(By.XPATH, ".//td[contains(@id, '_TD0')]")
            target_id = (
                (td_matches[0].get_attribute("id") if td_matches else None)
                or row.get_attribute("id")
            )
            if target_id:
                click_on_element(driver, target_id, timeout=timeout)
                return

    raise RuntimeError(
        f"No se encontró la opción esperada {row_match} en el nivel actual del portal MEF."
    )


def _read_list_item(
    driver: Any,
    list_xpath: str,
    name_xpath: str,
    index: int,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> tuple[str, str]:
    """Lee nombre e ID de una fila de lista con reintentos acotados tras driver.back()."""
    for attempt in range(1, max_retries + 1):
        try:
            elements = driver.find_elements(By.XPATH, list_xpath)
            element = elements[index]
            element_name = element.find_element(By.XPATH, name_xpath).text.strip()
            row_id = element.get_attribute("id") or f"tr{index}"
            return row_id, element_name
        except (StaleElementReferenceException, IndexError) as exc:
            if attempt == max_retries:
                raise RuntimeError(
                    f"No se pudo leer la fila {index} ({list_xpath}) tras {max_retries} intentos."
                ) from exc
    raise RuntimeError(f"No se pudo leer la fila {index} ({list_xpath}).")


def _navigate_levels(
    driver: Any,
    levels: dict[str, RouteLevel],
    current_level_name: str,
    year: int,
    config: ActorConfig,
    state: _ExtractionState,
    context: dict[str, str],
    logger: Any | None = None,
    on_batch: BatchCallback | None = None,
) -> None:
    if _limit_reached(config, state):
        return

    level = levels[current_level_name]
    main_frame = GLOBAL_SELECTORS["main_frame"]

    if level.row_match:
        _select_matching_row(
            driver,
            level.row_match,
            fallback_button_id=level.button_id,
        )
        switch_to_frame(driver, main_frame)
    elif level.button_id:
        click_on_element(driver, level.button_id)
        switch_to_frame(driver, main_frame)

    if level.list_xpath:
        assert level.name_xpath is not None
        assert level.field_name is not None

        initial_elements = driver.find_elements(By.XPATH, level.list_xpath)
        active_filters = _get_filters_for_level(config, level)

        for i in range(len(initial_elements)):
            if _limit_reached(config, state):
                break

            row_id, element_name = _read_list_item(
                driver,
                level.list_xpath,
                level.name_xpath,
                i,
            )

            matcher = (
                matches_entity_filter
                if level.filter_key in ("municipalities", "ejecutoras")
                else matches_filter
            )
            if not matcher(element_name, active_filters):
                continue

            if logger:
                logger.info(f"[{year}] {level.field_name}: {element_name}")

            click_on_element(driver, row_id)
            switch_to_frame(driver, main_frame)

            if level.next_level:
                next_context = {**context, level.field_name: element_name}
                _navigate_levels(
                    driver=driver,
                    levels=levels,
                    current_level_name=level.next_level,
                    year=year,
                    config=config,
                    state=state,
                    context=next_context,
                    logger=logger,
                    on_batch=on_batch,
                )

            driver.back()
            switch_to_frame(driver, main_frame)
        return

    if level.next_level:
        _navigate_levels(
            driver=driver,
            levels=levels,
            current_level_name=level.next_level,
            year=year,
            config=config,
            state=state,
            context=context,
            logger=logger,
            on_batch=on_batch,
        )
        return

    if level.table_id:
        wait_for_table(driver, level.table_id)
        rows = extract_table_data(driver)
        active_filters = _get_filters_for_level(config, level)
        if active_filters:
            rows = [
                row
                for row in rows
                if row and matches_entity_filter(row[0], active_filters)
            ]
        if not rows:
            return

        if not state.headers:
            extracted_headers = get_final_headers(driver, level.table_id)
            if not extracted_headers:
                raise RuntimeError(
                    f"No se encontraron encabezados válidos en la tabla '{level.table_id}'."
                )
            state.headers.extend(extracted_headers)

        batch = _build_records(
            year,
            context,
            state.headers,
            rows,
            portal_last_updated=state.portal_last_updated,
        )
        if config.max_items is not None:
            remaining = config.max_items - state.total_count
            if remaining <= 0:
                return
            batch = batch[:remaining]

        state.total_count += len(batch)
        if state.collect_records:
            state.records.extend(batch)
        if on_batch and batch:
            on_batch(batch)


def extract_route(
    driver: Any,
    config: ActorConfig,
    logger: Any | None = None,
    on_batch: BatchCallback | None = None,
    collect_records: bool = True,
) -> list[Record]:
    """Ejecuta la extracción de la ruta configurada."""
    levels = build_route_levels(config.route, config.breakdown_by)
    if levels is None:
        raise ValueError(f"Ruta no soportada para extracción: {config.route}")

    state = _ExtractionState(
        records=[],
        headers=[],
        collect_records=collect_records,
    )
    navigate_to_portal(driver, MEF_URL)
    state.portal_last_updated = extract_portal_last_updated(driver)
    if state.portal_last_updated and logger:
        logger.info(
            f"Última actualización del portal MEF: {state.portal_last_updated}"
        )

    available_years = get_available_years(driver, GLOBAL_SELECTORS["year_dropdown"])
    if available_years:
        missing_years = [y for y in config.years if y not in available_years]
        if missing_years:
            available_str = ", ".join(str(y) for y in available_years)
            missing_str = ", ".join(str(y) for y in missing_years)
            raise ValueError(
                f"Año(s) no disponibles en el portal MEF: {missing_str}. "
                f"Años disponibles: {available_str}."
            )

    for idx, year in enumerate(config.years):
        if _limit_reached(config, state):
            break

        if idx > 0:
            navigate_to_portal(driver, MEF_URL)

        if logger:
            logger.info(f"Extrayendo ruta {config.route} para el año {year}...")

        select_dropdown_option(driver, GLOBAL_SELECTORS["year_dropdown"], year)
        switch_to_frame(driver, GLOBAL_SELECTORS["main_frame"])

        if config.activity_project != "TODOS":
            select_dropdown_option(
                driver,
                GLOBAL_SELECTORS["activity_project_dropdown"],
                ACTIVITY_PROJECT_OPTIONS[config.activity_project],
            )
            switch_to_frame(driver, GLOBAL_SELECTORS["main_frame"])

        _navigate_levels(
            driver=driver,
            levels=levels,
            current_level_name="level_1",
            year=year,
            config=config,
            state=state,
            context={},
            logger=logger,
            on_batch=on_batch,
        )

    return state.records


def extract_municipalities(
    driver: Any,
    config: ActorConfig,
    logger: Any | None = None,
    on_batch: BatchCallback | None = None,
    collect_records: bool = True,
) -> list[Record]:
    """Alias compatible para ejecutar la extracción de la ruta configurada."""
    return extract_route(
        driver=driver,
        config=config,
        logger=logger,
        on_batch=on_batch,
        collect_records=collect_records,
    )
