"""Extract, transform and load stages for the penguins ETL pipeline."""

import pandas as pd
import logging
import os

logger = logging.getLogger(__name__)

EXPECTED_COLUMNS = [
    "species", "island", "bill_length_mm", "bill_depth_mm",
    "flipper_length_mm", "body_mass_g", "sex", "year",
]

REQUIRED_COLUMNS = ["species", "island", "body_mass_g"]

def extract(source):
    """Read the raw penguins CSV and return it unchanged as a DataFrame.

    Args:
        source: Local file path or http(s) URL of the CSV.
    Errors:
        FileNotFoundError: if a local path does not exist.
        ValueError: if required columns are missing.
    Returns:
        DataFrame: The raw penguins data.
    """

    # Check if the source is a URL or a local file
    is_url = str(source).startswith(("http://", "https://"))

    # Check if the source is a local file and exists
    if not is_url and not os.path.exists(source):
        raise FileNotFoundError(f"Input file not found: {source}")

    df = pd.read_csv(source)

    # Check if the input has the expected columns (is this the real penguins data?)
    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing != set():
        raise ValueError(f"Input is missing expected columns: {sorted(missing)}")

    logger.info("Extracted %d records from %s", len(df), source)
    return df

def transform(df):
    """Clean the raw data and summarize it by species and island.

    Args:
        df: DataFrame: The raw penguins data.
    Errors:
        ValueError: if required columns are missing.
    Steps: 
        - convert body mass to numeric
        - reject rows with missing or non-positive values
        - convert grams to kilograms
        - compute the penguin count and average body mass per species and island
    Returns:
        (summary DataFrame, number of rejected rows)
    """
    # Make a copy of the dataframe to avoid modifying the original
    df = df.copy()
    
    # Convert body mass to numeric; 
    # errors="coerce" means that any non-numeric values will be converted to NaN
    df["body_mass_g"] = pd.to_numeric(df["body_mass_g"], errors="coerce")

    # Drop rows with missing or non-positive values (body mass is the only numeric column in REQUIRED_COLUMNS)
    valid = df.dropna(subset=REQUIRED_COLUMNS)
    valid = valid[valid["body_mass_g"] > 0].copy()
    rejected = len(df) - len(valid)

    # Convert grams to kilograms
    valid["body_mass_kg"] = valid["body_mass_g"] / 1000

    # Group by species and island and compute the penguin count and average body mass
    summary = valid.groupby(["species", "island"], as_index=False).agg(
        penguin_count=("body_mass_kg", "size"),
        avg_body_mass_kg=("body_mass_kg", "mean"),
    )

    # Round the average body mass to 3 decimal places
    summary["avg_body_mass_kg"] = summary["avg_body_mass_kg"].round(3)

    logger.info("Transformed data: %d rows rejected", rejected)
    return summary, rejected

def load(summary, output_dir):
    """Save the summary to <output_dir>/summary.csv and return the row count.
    Args:
        summary: DataFrame: The summary data.
        output_dir: str: The output directory.
    Returns:
        int: The number of rows written.
    """
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "summary.csv")
    summary.to_csv(output_path, index=False)

    logger.info("Wrote %d rows to %s", len(summary), output_path)
    return len(summary)