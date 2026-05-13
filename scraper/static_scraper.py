"""
ScrapeLab — Static Scraper
Uses BeautifulSoup + requests for static HTML pages.
"""

import time
import random
import logging
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

logger = logging.getLogger("scrapelab.static")


class StaticScraper:
    """Scrapes static HTML pages using BeautifulSoup."""

    def __init__(self, config: dict):
        self.config = config
        self.request_cfg = config.get("request", {})
        self.ua = UserAgent() if self.request_cfg.get("rotate_user_agent", True) else None
        self.session = requests.Session()
        self._robots_cache: dict[str, RobotFileParser] = {}

    # ------------------------------------------------------------------ #
    #  Public API                                                         #
    # ------------------------------------------------------------------ #

    def scrape(self, target: dict) -> list[dict]:
        """
        Scrape a single target definition and return a list of row dicts.
        Handles pagination when configured.
        """
        url = target["url"]
        pagination = target.get("pagination", {})
        selectors = target.get("selectors", {})
        max_pages = pagination.get("max_pages", 1) if pagination.get("enabled") else 1

        all_rows: list[dict] = []
        current_url = url

        for page_num in range(1, max_pages + 1):
            if not current_url:
                break

            # Respect robots.txt
            if self.request_cfg.get("respect_robots_txt", True):
                if not self._is_allowed(current_url):
                    logger.warning("Blocked by robots.txt: %s", current_url)
                    break

            logger.info("Scraping page %d: %s", page_num, current_url)
            html = self._fetch(current_url)
            if html is None:
                break

            soup = BeautifulSoup(html, "lxml")
            rows = self._extract(soup, selectors)
            all_rows.extend(rows)
            logger.info("  → extracted %d rows (total: %d)", len(rows), len(all_rows))

            # Pagination
            if pagination.get("enabled") and page_num < max_pages:
                current_url = self._get_next_page(
                    soup, current_url, pagination
                )
                self._delay()
            else:
                current_url = None

        return all_rows

    # ------------------------------------------------------------------ #
    #  Internals                                                          #
    # ------------------------------------------------------------------ #

    def _fetch(self, url: str) -> str | None:
        """Fetch a URL with retries and configurable headers."""
        headers = {"User-Agent": self.ua.random if self.ua else "ScrapeLab/1.0"}
        timeout = self.request_cfg.get("timeout", 30)
        retries = self.request_cfg.get("max_retries", 3)

        for attempt in range(1, retries + 1):
            try:
                resp = self.session.get(url, headers=headers, timeout=timeout)
                resp.raise_for_status()
                return resp.text
            except requests.RequestException as exc:
                logger.warning("Attempt %d/%d failed for %s: %s", attempt, retries, url, exc)
                if attempt < retries:
                    time.sleep(2 ** attempt)
        return None

    def _extract(self, soup: BeautifulSoup, selectors: dict) -> list[dict]:
        """Extract structured rows from the page using CSS selectors."""
        container_sel = selectors.get("container")
        fields = selectors.get("fields", {})

        if not container_sel or not fields:
            # Fallback: try to extract tables
            return self._extract_tables(soup)

        containers = soup.select(container_sel)
        rows: list[dict] = []

        for container in containers:
            row: dict = {}
            for field_name, selector in fields.items():
                # Handle attribute selectors like "a::attr(href)"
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
        """Fallback: extract data from HTML <table> elements."""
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

    def _get_next_page(self, soup: BeautifulSoup, current_url: str, pagination: dict) -> str | None:
        """Resolve the next page URL based on pagination strategy."""
        strategy = pagination.get("strategy", "next_link")

        if strategy == "next_link":
            selector = pagination.get("selector", "a.next")
            link_el = soup.select_one(selector)
            if link_el and link_el.get("href"):
                return urljoin(current_url, link_el["href"])
            return None

        if strategy == "url_param":
            # Not implemented in static fallback — handled by dynamic scraper
            return None

        return None

    def _is_allowed(self, url: str) -> bool:
        """Check robots.txt for the target domain."""
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        if base not in self._robots_cache:
            rp = RobotFileParser()
            rp.set_url(f"{base}/robots.txt")
            try:
                rp.read()
            except Exception:
                return True  # allow if we can't read robots.txt
            self._robots_cache[base] = rp
        return self._robots_cache[base].can_fetch("*", url)

    def _delay(self):
        """Sleep for a random duration between configured bounds."""
        lo = self.request_cfg.get("delay_min", 1.0)
        hi = self.request_cfg.get("delay_max", 3.0)
        time.sleep(random.uniform(lo, hi))
