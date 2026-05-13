"""
ScrapeLab — Schema Validator
Validates cleaned DataFrames against expected column schemas.
"""

import logging
from typing import Any

import pandas as pd

logger = logging.getLogger("scrapelab.validator")


class SchemaValidator:
    """Light-weight schema validation for cleaned DataFrames."""

    # Expected schemas per target name (extensible)
    SCHEMAS: dict[str, dict[str, type]] = {
        "hacker_news": {"title": str, "link": str, "rank": str},
        "quotes_to_scrape": {"text": str, "author": str, "tags": str},
        "books_to_scrape": {"title": str, "price": (float, str), "availability": str},
    }

    def validate(self, df: pd.DataFrame, name: str) -> dict[str, Any]:
        """
        Validate the DataFrame against the known schema.
        Returns a report dict with status and issues.
        """
        safe_name = name.lower().replace(" ", "_")
        schema = self.SCHEMAS.get(safe_name)
        report: dict[str, Any] = {"name": name, "valid": True, "issues": []}

        if schema is None:
            report["issues"].append(f"No schema defined for '{safe_name}' — skipping validation.")
            logger.info("No schema for '%s', skipping validation.", name)
            return report

        # Check required columns
        for col, expected_type in schema.items():
            if col not in df.columns:
                report["valid"] = False
                report["issues"].append(f"Missing column: {col}")
                logger.warning("  Missing column '%s' in '%s'", col, name)

        # Check for empty DataFrame
        if df.empty:
            report["valid"] = False
            report["issues"].append("DataFrame is empty")

        if report["valid"]:
            logger.info("Schema validation passed for '%s'", name)
        else:
            logger.warning("Schema validation FAILED for '%s': %s", name, report["issues"])

        return report
