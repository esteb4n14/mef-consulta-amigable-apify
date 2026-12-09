"""Creación y configuración del navegador Selenium para entorno local y Apify."""

import os
import shutil

from selenium import webdriver
from selenium.webdriver.chrome.service import Service


DEFAULT_PAGE_LOAD_TIMEOUT_SECONDS: int = 30


def create_chrome_driver(
    headless: bool = True,
    page_load_timeout: int = DEFAULT_PAGE_LOAD_TIMEOUT_SECONDS,
) -> webdriver.Chrome:
    """Inicializa una instancia de Chrome/Chromium compatible con Windows y Linux."""
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    chrome_bin = os.environ.get("CHROME_BIN")
    if chrome_bin:
        options.binary_location = chrome_bin

    driver_path = os.environ.get("CHROMEDRIVER_PATH") or shutil.which("chromedriver")
    service = Service(executable_path=driver_path) if driver_path else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(page_load_timeout)
    return driver
