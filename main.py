"""
ScrapeLab — CLI Entry Point
Run scrapes, cleaning, and launch dashboard from the command line.
"""

import argparse
import logging
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(__file__))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("scrapelab")


def load_config(path: str = None) -> dict:
    path = path or os.path.join(os.path.dirname(__file__), "config.yaml")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        logger.error("Failed to load config from %s: %s", path, e)
        raise


def cmd_scrape(args):
    """Run the scraping pipeline."""
    config = load_config(args.config)
    from scraper.scraper_router import ScraperRouter
    from pipeline.cleaner import DataCleaner
    from pipeline.watchdog import DataWatchdog

    router = ScraperRouter(config)

    if args.target:
        raw_df = router.run_single(args.target)
        if raw_df is not None:
            cleaner = DataCleaner(config)
            cleaned = cleaner.clean(raw_df, args.target, output_dir=args.output or "data/latest")
            
            watchdog = DataWatchdog(config)
            report = watchdog.analyze(cleaned, args.target)
            if report["anomalies_detected"]:
                logger.warning("🚨 Watchdog Alerts for '%s':\n%s", args.target, "\n".join(report["alerts"]))
            
    else:
        raw_dfs = router.run_all()
        cleaner = DataCleaner(config)
        out_dir = args.output or "data/latest"
        watchdog = DataWatchdog(config)
        for name, raw_df in raw_dfs.items():
            cleaned = cleaner.clean(raw_df, name, output_dir=out_dir)
            report = watchdog.analyze(cleaned, name)
            if report["anomalies_detected"]:
                logger.warning("🚨 Watchdog Alerts for '%s':\n%s", name, "\n".join(report["alerts"]))

    logger.info("Done!")


def cmd_dashboard(args):
    """Launch the Dash dashboard."""
    from dashboard.app import app
    app.run(debug=args.debug, host=args.host, port=args.port)


def cmd_schedule(args):
    """Start the scheduler."""
    from scheduler import main as scheduler_main
    scheduler_main()


def main():
    parser = argparse.ArgumentParser(
        prog="scrapelab",
        description="🧪 ScrapeLab — Experiment with Web Data",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # scrape
    p_scrape = sub.add_parser("scrape", help="Run scraper + cleaning pipeline")
    p_scrape.add_argument("--target", "-t", help="Scrape a single target by name")
    p_scrape.add_argument("--config", "-c", help="Path to config.yaml")
    p_scrape.add_argument("--output", "-o", help="Output directory")
    p_scrape.set_defaults(func=cmd_scrape)

    # dashboard
    p_dash = sub.add_parser("dashboard", help="Launch the interactive dashboard")
    p_dash.add_argument("--host", default="0.0.0.0", help="Host (default: 0.0.0.0)")
    p_dash.add_argument("--port", default=8050, type=int, help="Port (default: 8050)")
    p_dash.add_argument("--debug", action="store_true", help="Enable debug mode")
    p_dash.set_defaults(func=cmd_dashboard)

    # schedule
    p_sched = sub.add_parser("schedule", help="Start the automated scheduler")
    p_sched.set_defaults(func=cmd_schedule)

    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    main()
