"""
ScrapeLab — Data Cleaning Pipeline
Cleans raw scraped DataFrames using configurable rules from config.yaml.
"""

import logging
import os
from datetime import datetime

import numpy as np
import pandas as pd

logger = logging.getLogger("scrapelab.cleaner")


class DataCleaner:
    """Pandas-based cleaning pipeline with audit logging."""

    def __init__(self, config: dict):
        self.cfg = config.get("cleaning", {})
        self.output_cfg = config.get("output", {})

    def clean(self, df: pd.DataFrame, name: str, output_dir: str | None = None) -> pd.DataFrame:
        """
        Run the full cleaning pipeline on a raw DataFrame.
        Returns the cleaned DataFrame and saves it alongside the raw file.
        """
        report = {"name": name, "original_rows": len(df), "original_cols": len(df.columns)}
        logger.info("Cleaning '%s': %d rows x %d cols", name, len(df), len(df.columns))

        # 1. Strip whitespace from string columns
        if self.cfg.get("strip_whitespace", True):
            for col in df.select_dtypes(include=["object"]).columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace({"None": None, "nan": None, "": None})

        # 2. Drop duplicate rows
        if self.cfg.get("drop_duplicates", True):
            before = len(df)
            df = df.drop_duplicates().reset_index(drop=True)
            report["duplicates_dropped"] = before - len(df)
            logger.info("  Dropped %d duplicate rows", report["duplicates_dropped"])

        # 3. Drop null-heavy columns
        threshold = self.cfg.get("null_threshold", 0.7)
        null_pct = df.isnull().mean()
        cols_to_drop = null_pct[null_pct > threshold].index.tolist()
        if cols_to_drop:
            df = df.drop(columns=cols_to_drop)
            report["columns_dropped"] = cols_to_drop
            logger.info("  Dropped null-heavy columns: %s", cols_to_drop)

        # 4. Parse dates
        if self.cfg.get("parse_dates", True):
            for col in df.select_dtypes(include=["object"]).columns:
                if any(kw in col.lower() for kw in ["date", "time", "created", "updated"]):
                    try:
                        df[col] = pd.to_datetime(df[col], errors="coerce")
                        logger.info("  Parsed dates in column '%s'", col)
                    except Exception:
                        pass

        # 5. Cast numerics
        if self.cfg.get("cast_numerics", True):
            for col in df.select_dtypes(include=["object"]).columns:
                if any(kw in col.lower() for kw in ["price", "cost", "amount", "count", "rank", "score", "rating"]):
                    cleaned = df[col].astype(str).str.replace(r"[£$€,]", "", regex=True)
                    numeric = pd.to_numeric(cleaned, errors="coerce")
                    if numeric.notna().sum() > 0:
                        df[col] = numeric
                        logger.info("  Cast '%s' to numeric", col)

        # 6. Fill missing values
        strategy = self.cfg.get("fill_strategy", "sentinel")
        nulls_filled = 0
        if strategy == "forward_fill":
            nulls_before = df.isnull().sum().sum()
            df = df.ffill()
            nulls_filled = nulls_before - df.isnull().sum().sum()
        elif strategy == "mean":
            for col in df.select_dtypes(include=[np.number]).columns:
                n = df[col].isnull().sum()
                if n > 0:
                    df[col] = df[col].fillna(df[col].mean())
                    nulls_filled += n
            sentinel = self.cfg.get("sentinel_value", "N/A")
            for col in df.select_dtypes(include=["object"]).columns:
                n = df[col].isnull().sum()
                if n > 0:
                    df[col] = df[col].fillna(sentinel)
                    nulls_filled += n
        else:  # sentinel
            sentinel = self.cfg.get("sentinel_value", "N/A")
            for col in df.columns:
                n = df[col].isnull().sum()
                if n > 0:
                    df[col] = df[col].fillna(sentinel)
                    nulls_filled += n

        report["nulls_filled"] = int(nulls_filled)
        report["final_rows"] = len(df)
        report["final_cols"] = len(df.columns)
        logger.info("  Filled %d null values (strategy: %s)", nulls_filled, strategy)

        # Save cleaned file
        if output_dir:
            self._save_cleaned(df, output_dir, name)

        self._log_report(report)
        return df

    def _save_cleaned(self, df: pd.DataFrame, output_dir: str, name: str):
        safe_name = name.lower().replace(" ", "_")
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        fmt = self.output_cfg.get("cleaned_format", "both")

        os.makedirs(output_dir, exist_ok=True)

        if fmt in ("csv", "both"):
            path = os.path.join(output_dir, f"{safe_name}_cleaned_{timestamp}.csv")
            df.to_csv(path, index=False)
            logger.info("  Saved cleaned CSV: %s", path)

        if fmt in ("json", "both"):
            path = os.path.join(output_dir, f"{safe_name}_cleaned_{timestamp}.json")
            df.to_json(path, orient="records", indent=2, force_ascii=False, default_handler=str)
            logger.info("  Saved cleaned JSON: %s", path)

    def _log_report(self, report: dict):
        logger.info("-" * 40)
        logger.info("CLEANING REPORT: %s", report["name"])
        logger.info("  Original : %d rows x %d cols", report["original_rows"], report["original_cols"])
        logger.info("  Final    : %d rows x %d cols", report["final_rows"], report["final_cols"])
        logger.info("  Dupes    : %d dropped", report.get("duplicates_dropped", 0))
        logger.info("  Cols drop: %s", report.get("columns_dropped", []))
        logger.info("  Nulls    : %d filled", report.get("nulls_filled", 0))
        logger.info("-" * 40)
