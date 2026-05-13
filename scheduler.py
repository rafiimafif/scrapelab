"""
ScrapeLab — Scheduler
Automated scraping on a configurable interval using APScheduler.
Logs results and optionally sends email notifications.
"""

import os
import sys
import logging
import smtplib
from datetime import datetime
from email.mime.text import MIMEText

import yaml
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from scraper.scraper_router import ScraperRouter
from pipeline.cleaner import DataCleaner
from pipeline.validator import SchemaValidator
from pipeline.watchdog import DataWatchdog

# ---- Logging ---- #
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("scrapelab.scheduler")


def load_config() -> dict:
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def run_scrape_job():
    """Execute a full scrape → clean → validate cycle."""
    config = load_config()
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    output_dir = os.path.join(config.get("output", {}).get("base_dir", "data"), timestamp)
    os.makedirs(output_dir, exist_ok=True)

    logger.info("=" * 60)
    logger.info("SCHEDULED RUN: %s", timestamp)
    logger.info("=" * 60)

    # File logger for this run
    sched_cfg = config.get("scheduler", {})
    log_file = sched_cfg.get("log_file", "data/scheduler.log")
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    file_handler = logging.FileHandler(log_file, mode="a")
    file_handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s — %(message)s"))
    logging.getLogger().addHandler(file_handler)

    summary_lines = [f"ScrapeLab Scheduled Run — {timestamp}", "=" * 50]

    try:
        # 1. Scrape
        router = ScraperRouter(config)
        raw_dfs = router.run_all(output_dir=output_dir)
        summary_lines.append(f"Targets scraped: {len(raw_dfs)}")

        # 2. Clean
        cleaner = DataCleaner(config)
        cleaned_dfs = {}
        for name, raw_df in raw_dfs.items():
            cleaned = cleaner.clean(raw_df, name, output_dir=output_dir)
            cleaned_dfs[name] = cleaned
            summary_lines.append(f"  {name}: {len(raw_df)} raw → {len(cleaned)} cleaned rows")

        # 3. Validate
        validator = SchemaValidator()
        for name, cleaned_df in cleaned_dfs.items():
            report = validator.validate(cleaned_df, name)
            status = "✅ PASS" if report["valid"] else "❌ FAIL"
            summary_lines.append(f"  Validation [{name}]: {status}")
            if report["issues"]:
                for issue in report["issues"]:
                    summary_lines.append(f"    - {issue}")

        # 4. Watchdog Anomaly Detection
        watchdog = DataWatchdog(config)
        for name, cleaned_df in cleaned_dfs.items():
            watchdog_report = watchdog.analyze(cleaned_df, name, current_timestamp=timestamp)
            if watchdog_report["anomalies_detected"]:
                summary_lines.append(f"  🚨 WATCHDOG ALERT [{name}]:")
                for alert in watchdog_report["alerts"]:
                    summary_lines.append(f"    - {alert}")
            else:
                summary_lines.append(f"  🐕 Watchdog [{name}]: No anomalies detected.")

        summary_lines.append(f"\nOutput directory: {output_dir}")
        summary_lines.append("Run completed successfully.")

    except Exception as exc:
        summary_lines.append(f"ERROR: {exc}")
        logger.error("Scheduled run failed: %s", exc, exc_info=True)

    summary = "\n".join(summary_lines)
    logger.info("\n%s", summary)

    # Send email if configured
    email_cfg = sched_cfg.get("email_notifications", {})
    if email_cfg.get("enabled", False):
        _send_email(email_cfg, summary)

    # Remove file handler
    logging.getLogger().removeHandler(file_handler)
    file_handler.close()


def _send_email(email_cfg: dict, body: str):
    """Send a summary email after a scheduled run."""
    try:
        msg = MIMEText(body)
        msg["Subject"] = f"ScrapeLab Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        msg["From"] = email_cfg["sender"]
        msg["To"] = email_cfg["recipient"]

        # Ensure credentials are provided if SMTP login is expected
        if not email_cfg.get("password"):
            logger.warning("SMTP password is empty; skipping email notification.")
            return

        # Use SMTP_SSL for a more secure initial connection if supported
        # Note: If server only supports STARTTLS on port 587, use SMTP + starttls()
        use_ssl = email_cfg.get("smtp_port") == 465
        
        if use_ssl:
            with smtplib.SMTP_SSL(email_cfg["smtp_server"], email_cfg["smtp_port"]) as server:
                server.login(email_cfg["sender"], email_cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(email_cfg["smtp_server"], email_cfg["smtp_port"]) as server:
                server.starttls()
                server.login(email_cfg["sender"], email_cfg["password"])
                server.send_message(msg)

        logger.info("Summary email sent to %s", email_cfg["recipient"])
    except Exception as exc:
        logger.error("Failed to send email: %s", exc)


def main():
    config = load_config()
    sched_cfg = config.get("scheduler", {})

    if not sched_cfg.get("enabled", True):
        logger.info("Scheduler is disabled in config.yaml")
        return

    hours = sched_cfg.get("interval_hours", 6)

    # Run once immediately
    logger.info("Running initial scrape…")
    run_scrape_job()

    # Schedule recurring
    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_scrape_job,
        trigger=IntervalTrigger(hours=hours),
        id="scrapelab_job",
        name=f"ScrapeLab scrape every {hours}h",
        replace_existing=True,
    )

    logger.info("Scheduler started — running every %d hour(s). Press Ctrl+C to stop.", hours)

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
