"""
ScrapeLab — Scraper Router
Decides whether to use the static (BS4) or dynamic (Selenium) scraper
for each target, then saves the raw output.
"""

import json
import logging
import os
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scraper.static_scraper import StaticScraper
from scraper.dynamic_scraper import DynamicScraper

logger = logging.getLogger("scrapelab.router")


class ScraperRouter:
    def __init__(self, config: dict):
        self.config = config
        self.static = StaticScraper(config)
        self.dynamic = DynamicScraper(config)
        self.output_cfg = config.get("output", {})

    def run_all(self, output_dir: str | None = None) -> dict[str, pd.DataFrame]:
        targets = self.config.get("targets", [])
        if not targets:
            logger.warning("No targets defined in config.yaml")
            return {}

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        base_dir = output_dir or os.path.join(
            self.output_cfg.get("base_dir", "data"), timestamp
        )
        os.makedirs(base_dir, exist_ok=True)

        results: dict[str, pd.DataFrame] = {}
        for target in targets:
            name = target.get("name", "unnamed")
            logger.info("=" * 60)
            logger.info("TARGET: %s", name)
            try:
                scraper_type = self._detect_type(target)
                logger.info("Using %s scraper for '%s'", scraper_type, name)
                rows = self.dynamic.scrape(target) if scraper_type == "dynamic" else self.static.scrape(target)
                if not rows:
                    logger.warning("No data extracted for '%s'", name)
                    continue
                df = pd.DataFrame(rows)
                results[name] = df
                safe_name = name.lower().replace(" ", "_")
                self._save_raw(df, base_dir, safe_name, timestamp)
                logger.info("Saved %d rows for '%s'", len(df), name)
            except Exception as exc:
                logger.error("Failed to scrape '%s': %s", name, exc, exc_info=True)
        return results

    def run_single(self, target_name: str, output_dir: str | None = None) -> pd.DataFrame | None:
        targets = self.config.get("targets", [])
        target = next((t for t in targets if t.get("name") == target_name), None)
        if target is None:
            logger.error("Target '%s' not found in config.", target_name)
            return None

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        base_dir = output_dir or os.path.join(
            self.output_cfg.get("base_dir", "data"), timestamp
        )
        os.makedirs(base_dir, exist_ok=True)

        scraper_type = self._detect_type(target)
        rows = self.dynamic.scrape(target) if scraper_type == "dynamic" else self.static.scrape(target)
        if not rows:
            return None

        df = pd.DataFrame(rows)
        safe_name = target_name.lower().replace(" ", "_")
        self._save_raw(df, base_dir, safe_name, timestamp)
        return df

    def _detect_type(self, target: dict) -> str:
        explicit = target.get("type", "auto")
        if explicit in ("static", "dynamic"):
            return explicit
        url = target["url"]
        try:
            resp = requests.get(url, timeout=10, headers={"User-Agent": "ScrapeLab/1.0"})
            soup = BeautifulSoup(resp.text, "lxml")
            scripts = soup.find_all("script", src=True)
            js_fw = ["react", "angular", "vue", "next", "nuxt", "ember"]
            for s in scripts:
                src = (s.get("src") or "").lower()
                if any(fw in src for fw in js_fw):
                    return "dynamic"
            noscript = soup.find("noscript")
            if noscript and "javascript" in noscript.get_text(strip=True).lower():
                return "dynamic"
            body = soup.find("body")
            if body and len(body.get_text(strip=True)) < 100:
                return "dynamic"
            pagination = target.get("pagination", {})
            if pagination.get("strategy") == "infinite_scroll":
                return "dynamic"
        except Exception:
            pass
        return "static"

    def _save_raw(self, df: pd.DataFrame, base_dir: str, name: str, timestamp: str):
        fmt = self.output_cfg.get("raw_format", "both")
        if fmt in ("csv", "both"):
            path = os.path.join(base_dir, f"{name}_raw_{timestamp}.csv")
            df.to_csv(path, index=False)
            logger.info("  -> %s", path)
        if fmt in ("json", "both"):
            path = os.path.join(base_dir, f"{name}_raw_{timestamp}.json")
            df.to_json(path, orient="records", indent=2, force_ascii=False)
            logger.info("  -> %s", path)
