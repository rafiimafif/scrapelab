"""
ScrapeLab — Automated Data Watchdog & Drift Detector
Automatically monitors data over time to detect scraping anomalies,
schema drift, or sudden statistical changes compared to previous runs.
"""

import logging
import os
import glob
from typing import Any, Dict, List

import pandas as pd
import numpy as np

logger = logging.getLogger("scrapelab.watchdog")


class DataWatchdog:
    """Automated monitor for data anomalies and statistical drift."""

    def __init__(self, config: dict):
        self.output_dir = config.get("output", {}).get("base_dir", "data")
        self.volume_tolerance = 0.20  # 20% max allowed drop/spike in row count
        self.drift_tolerance = 0.15   # 15% max allowed shift in numeric means

    def _find_previous_file(self, target_name: str, current_timestamp: str = None) -> str | None:
        """Find the most recent cleaned JSON/CSV for this target, excluding the current run."""
        safe_name = target_name.lower().replace(" ", "_")
        
        # Look for past runs
        pattern = os.path.join(self.output_dir, "**", f"{safe_name}_cleaned_*.json")
        files = glob.glob(pattern, recursive=True)
        
        # If no JSON, try CSV
        if not files:
            pattern = os.path.join(self.output_dir, "**", f"{safe_name}_cleaned_*.csv")
            files = glob.glob(pattern, recursive=True)
            
        if not files:
            return None
            
        # Sort files by name/timestamp
        files.sort(reverse=True)
        
        # Return the most recent file that is NOT the current run
        for file in files:
            if current_timestamp and current_timestamp in file:
                continue
            return file
            
        return None

    def analyze(self, current_df: pd.DataFrame, name: str, current_timestamp: str = None) -> Dict[str, Any]:
        """
        Compare the current dataframe to the previous run's dataframe.
        Returns a report of detected anomalies.
        """
        report: Dict[str, Any] = {
            "name": name,
            "anomalies_detected": False,
            "alerts": []
        }
        
        if current_df.empty:
            self._add_alert(report, "CRITICAL", "Current dataset is completely empty!")
            return report

        prev_file = self._find_previous_file(name, current_timestamp)
        if not prev_file:
            logger.info("Watchdog: No previous data found for '%s' to compare against.", name)
            return report

        try:
            prev_df = pd.read_json(prev_file) if prev_file.endswith(".json") else pd.read_csv(prev_file)
        except (ValueError, FileNotFoundError, PermissionError) as e:
            logger.warning("Watchdog: Could not read previous file %s: %s", prev_file, e)
            return report

        logger.info("Watchdog comparing current '%s' run against previous run: %s", name, os.path.basename(prev_file))

        # Perform individual checks
        self._check_volume(current_df, prev_df, report)
        self._check_schema(current_df, prev_df, report)
        self._check_quality(current_df, prev_df, report)
        self._check_drift(current_df, prev_df, report)

        if report["anomalies_detected"]:
            logger.warning("Watchdog detected anomalies for '%s': %s", name, report["alerts"])
        else:
            logger.info("Watchdog: No anomalies detected for '%s'. Data looks consistent.", name)

        return report

    def _check_volume(self, current_df: pd.DataFrame, prev_df: pd.DataFrame, report: dict):
        curr_len = len(current_df)
        prev_len = len(prev_df)
        if prev_len > 0:
            volume_change = (curr_len - prev_len) / prev_len
            if abs(volume_change) > self.volume_tolerance:
                direction = "increase" if volume_change > 0 else "drop"
                self._add_alert(
                    report, 
                    "VOLUME_ANOMALY", 
                    f"Significant {direction} in row count: {curr_len} rows vs {prev_len} previously ({volume_change:.1%} change)."
                )

    def _check_schema(self, current_df: pd.DataFrame, prev_df: pd.DataFrame, report: dict):
        missing_cols = set(prev_df.columns) - set(current_df.columns)
        if missing_cols:
            self._add_alert(
                report,
                "SCHEMA_DRIFT",
                f"Columns present in previous run are now missing: {', '.join(missing_cols)}"
            )

    def _check_quality(self, current_df: pd.DataFrame, prev_df: pd.DataFrame, report: dict):
        for col in current_df.columns:
            if col in prev_df.columns:
                curr_nulls = current_df[col].isnull().mean()
                prev_nulls = prev_df[col].isnull().mean()
                if curr_nulls > prev_nulls + 0.15:
                    self._add_alert(
                        report,
                        "DATA_QUALITY",
                        f"Sudden spike in missing values for '{col}': {curr_nulls:.1%} vs {prev_nulls:.1%} previously."
                    )

    def _check_drift(self, current_df: pd.DataFrame, prev_df: pd.DataFrame, report: dict):
        numeric_cols = current_df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col in prev_df.columns and pd.api.types.is_numeric_dtype(prev_df[col]):
                curr_mean = current_df[col].mean()
                prev_mean = prev_df[col].mean()
                if pd.notna(curr_mean) and pd.notna(prev_mean) and prev_mean != 0:
                    drift = (curr_mean - prev_mean) / prev_mean
                    if abs(drift) > self.drift_tolerance:
                        direction = "rose" if drift > 0 else "fell"
                        self._add_alert(
                            report,
                            "STAT_DRIFT",
                            f"Average '{col}' {direction} significantly: {curr_mean:.2f} vs {prev_mean:.2f} ({drift:.1%} change)."
                        )

    def _add_alert(self, report: Dict[str, Any], a_type: str, message: str):
        report["anomalies_detected"] = True
        report["alerts"].append(f"[{a_type}] {message}")
