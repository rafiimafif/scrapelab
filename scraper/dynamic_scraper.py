"""
ScrapeLab — Dynamic Scraper
Uses Selenium for JavaScript-rendered pages and infinite-scroll pagination.
"""

import time
import random
import logging

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
)
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

logger = logging.getLogger("scrapelab.dynamic")


class DynamicScraper:
    """Scrapes JavaScript-rendered pages using Selenium + Chrome."""

    def __init__(self, config: dict):
        self.config = config
        self.selenium_cfg = config.get("selenium", {})
        self.request_cfg = config.get("request", {})
        self.driver = None

    # ------------------------------------------------------------------ #
    #  Lifecycle                                                          #
    # ------------------------------------------------------------------ #

    def _init_driver(self):
        """Initialize a headless Chrome driver via webdriver-manager."""
        opts = Options()
        if self.selenium_cfg.get("headless", True):
            opts.add_argument("--headless=new")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")

        window = self.selenium_cfg.get("window_size", "1920x1080")
        w, h = window.split("x")
        opts.add_argument(f"--window-size={w},{h}")

        # Rotate User-Agent
        if self.request_cfg.get("rotate_user_agent", True):
            try:
                from fake_useragent import UserAgent
                ua = UserAgent()
                opts.add_argument(f"--user-agent={ua.random}")
            except Exception:
                pass

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=opts)
        self.driver.set_page_load_timeout(
            self.selenium_cfg.get("page_load_timeout", 30)
        )

    def _quit_driver(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    # ------------------------------------------------------------------ #
    #  Public API                                                         #
    # ------------------------------------------------------------------ #

    def scrape(self, target: dict) -> list[dict]:
        """
        Scrape a target using Selenium. Returns a list of row dicts.
        """
        try:
            self._init_driver()
            return self._do_scrape(target)
        except Exception as e:
            logger.error("Failed to scrape '%s': %s", target.get("name"), e)
            return []
        finally:
            self._quit_driver()

    # ------------------------------------------------------------------ #
    #  Core Logic                                                         #
    # ------------------------------------------------------------------ #

    def _do_scrape(self, target: dict) -> list[dict]:
        url = target["url"]
        pagination = target.get("pagination", {})
        selectors = target.get("selectors", {})
        max_pages = pagination.get("max_pages", 1) if pagination.get("enabled") else 1

        all_rows: list[dict] = []

        for page_num in range(1, max_pages + 1):
            logger.info("Dynamic scraping page %d: %s", page_num, url)

            if page_num == 1:
                self.driver.get(url)
                self._wait_for_content(selectors.get("container"))
            elif pagination.get("strategy") == "infinite_scroll":
                self._infinite_scroll()
            elif pagination.get("strategy") == "next_link":
                if not self._click_next(pagination.get("selector", "a.next")):
                    break
                self._wait_for_content(selectors.get("container"))

            html = self.driver.page_source
            soup = BeautifulSoup(html, "lxml")
            rows = self._extract(soup, selectors)

            if pagination.get("strategy") == "infinite_scroll":
                # For infinite scroll, we get ALL rows each time; deduplicate
                all_rows = rows
            else:
                all_rows.extend(rows)

            logger.info("  → extracted %d rows (total: %d)", len(rows), len(all_rows))
            self._delay()

        return all_rows

    def _extract(self, soup: BeautifulSoup, selectors: dict) -> list[dict]:
        """Extract structured data using CSS selectors."""
        container_sel = selectors.get("container")
        fields = selectors.get("fields", {})

        if not container_sel or not fields:
            return self._extract_tables(soup)

        containers = soup.select(container_sel)
        rows: list[dict] = []

        for container in containers:
            row: dict = {}
            for field_name, selector in fields.items():
                attr = None
                if "::attr(" in selector:
                    selector, attr_part = selector.rsplit("::attr(", 1)
                    attr = attr_part.rstrip(")")

                el = container.select_one(selector)
                if el is None:
                    row[field_name] = None
                elif attr:
                    row[field_name] = el.get(attr)
                else:
                    row[field_name] = el.get_text(strip=True)
            rows.append(row)

        return rows

    def _extract_tables(self, soup: BeautifulSoup) -> list[dict]:
        """Fallback: extract from HTML tables."""
        rows: list[dict] = []
        for table in soup.find_all("table"):
            headers = [th.get_text(strip=True) for th in table.find_all("th")]
            if not headers:
                first_row = table.find("tr")
                if first_row:
                    headers = [td.get_text(strip=True) for td in first_row.find_all("td")]
            for tr in table.find_all("tr")[1:] if headers else []:
                cells = [td.get_text(strip=True) for td in tr.find_all("td")]
                if len(cells) == len(headers):
                    rows.append(dict(zip(headers, cells)))
        return rows

    # ------------------------------------------------------------------ #
    #  Navigation Helpers                                                 #
    # ------------------------------------------------------------------ #

    def _wait_for_content(self, selector: str | None, timeout: int = 10):
        """Wait until at least one container element is present."""
        if not selector:
            time.sleep(3)
            return
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
        except TimeoutException:
            logger.warning("Timeout waiting for selector: %s", selector)

    def _click_next(self, selector: str) -> bool:
        """Click a next-page link. Returns False if not found."""
        try:
            btn = self.driver.find_element(By.CSS_SELECTOR, selector)
            self.driver.execute_script("arguments[0].click();", btn)
            time.sleep(1)
            return True
        except (NoSuchElementException, WebDriverException):
            logger.info("No next-page element found (%s) — stopping.", selector)
            return False

    def _infinite_scroll(self):
        """Scroll to the bottom of the page repeatedly."""
        pause = self.selenium_cfg.get("scroll_pause", 2.0)
        max_scrolls = self.selenium_cfg.get("max_scrolls", 10)

        last_height = self.driver.execute_script("return document.body.scrollHeight")

        for i in range(max_scrolls):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause)
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                logger.info("Reached end of infinite scroll after %d scrolls.", i + 1)
                break
            last_height = new_height

    def _delay(self):
        lo = self.request_cfg.get("delay_min", 1.0)
        hi = self.request_cfg.get("delay_max", 3.0)
        time.sleep(random.uniform(lo, hi))
