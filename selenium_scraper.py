import time
import logging
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from scraper.config import SELENIUM_HEADLESS, PAGE_LOAD_TIMEOUT, SCRAPE_DELAY

logger = logging.getLogger(__name__)


def _build_driver() -> webdriver.Chrome:
    opts = Options()
    if SELENIUM_HEADLESS:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)
    except Exception:
        driver = webdriver.Chrome(options=opts)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver


def fetch_pages(site_config: dict) -> list[str]:
    """
    Navigates to site URL, waits for key selector, handles pagination.
    Returns list of page HTML strings.
    """
    url = site_config["url"]
    wait_selector = site_config.get("wait_for_selector")
    pagination = site_config.get("pagination", {})
    max_pages = pagination.get("max_pages", 1) if pagination.get("enabled") else 1
    next_selector = pagination.get("next_selector")

    driver = _build_driver()
    pages = []

    try:
        for page_num in range(max_pages):
            logger.info(f"Fetching page {page_num + 1} from {url}")
            try:
                driver.get(url)
            except TimeoutException:
                logger.warning(f"Page load timeout on {url}, using partial content")

            if wait_selector:
                try:
                    WebDriverWait(driver, PAGE_LOAD_TIMEOUT).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector))
                    )
                except TimeoutException:
                    logger.warning(f"Selector '{wait_selector}' not found on {url}")

            time.sleep(SCRAPE_DELAY)
            pages.append(driver.page_source)

            if not pagination.get("enabled") or not next_selector:
                break

            try:
                next_btn = driver.find_element(By.CSS_SELECTOR, next_selector)
                next_url = next_btn.get_attribute("href")
                if not next_url:
                    break
                url = next_url
            except Exception:
                break

    except WebDriverException as e:
        logger.error(f"WebDriver error scraping {url}: {e}")
    finally:
        driver.quit()

    return pages
