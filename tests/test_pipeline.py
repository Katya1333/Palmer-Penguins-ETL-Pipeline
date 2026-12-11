"""Tests for the penguins ETL pipeline, using a small fixed sample."""

import os
import pandas as pd
import json
import pytest

from penguins_etl.pipeline import extract, transform, load
from penguins_etl.main import main

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample.csv")


# Extraction test
def test_extract_returns_five_records_with_expected_columns():
    df = extract(FIXTURE)
    assert len(df) == 5
    assert list(df.columns) == [
        "species", "island", "bill_length_mm", "bill_depth_mm",
        "flipper_length_mm", "body_mass_g", "sex", "year",
    ]
    assert df.loc[0, "species"] == "Adelie"


# Missing data test: raises FileNotFoundError
def test_extract_raises_for_missing_file():
    with pytest.raises(FileNotFoundError):
        extract("does/not/exist.csv")

# Missing data test: raises ValueError
# (tmp_path is from pytest and avoids cluttering the output folder)
def test_extract_raises_value_error_when_columns_missing(tmp_path):
    bad_file = tmp_path / "bad.csv"
    bad_file.write_text("species,island\nAdelie,Dream\n")
    with pytest.raises(ValueError, match="missing expected columns"):
        extract(str(bad_file))

# Transformation test
def test_transform_converts_to_kg_and_averages_by_species_and_island():
    summary, _ = transform(extract(FIXTURE))
    torgersen = summary[summary["island"] == "Torgersen"].iloc[0]
    assert torgersen["penguin_count"] == 2
    # pytest.approx compares decimals
    assert torgersen["avg_body_mass_kg"] == pytest.approx(3.775)

# Missing data test: raises ValueError
def test_transform_raises_value_error_when_required_column_missing():
    df = pd.DataFrame({"species": ["Adelie"], "island": ["Dream"]})  # no body_mass_g
    with pytest.raises(ValueError, match="missing required columns"):
        transform(df)

# Invalid data test: rejects rows with missing numeric data
def test_transform_rejects_row_with_missing_body_mass():
    summary, rejected = transform(extract(FIXTURE))
    assert rejected == 1
    assert len(summary) == 3

# Invalid data test: rejects unreasonable masses
def test_transform_rejects_zero_negative_and_non_numeric_mass():
    df = pd.DataFrame({
        "species": ["Adelie"] * 4,
        "island": ["Dream"] * 4,
        "body_mass_g": [3000, 0, -50, "abc"],
    })
    summary, rejected = transform(df)
    assert rejected == 3
    assert summary.loc[0, "penguin_count"] == 1
    assert summary.loc[0, "avg_body_mass_kg"] == pytest.approx(3.0)

# Loading test
def test_load_saves_csv_with_expected_columns_and_values(tmp_path):
    summary = pd.DataFrame({
        "species": ["Adelie"], "island": ["Dream"],
        "penguin_count": [1], "avg_body_mass_kg": [3.25],
    })
    rows_written = load(summary, str(tmp_path))
    saved = pd.read_csv(tmp_path / "summary.csv")
    assert rows_written == 1
    assert list(saved.columns) == ["species", "island", "penguin_count", "avg_body_mass_kg"]
    assert saved.loc[0, "avg_body_mass_kg"] == pytest.approx(3.25)

# Complete pipeline test
def test_full_pipeline_on_sample_produces_expected_summary(tmp_path):
    summary, rejected = transform(extract(FIXTURE))
    load(summary, str(tmp_path))
    saved = pd.read_csv(tmp_path / "summary.csv")
    assert saved["species"].tolist() == ["Adelie", "Adelie", "Gentoo"]
    assert saved["penguin_count"].tolist() == [1, 2, 1]
    assert saved["avg_body_mass_kg"].tolist() == pytest.approx([3.25, 3.775, 4.5])

# Mtrics test (extra credit)
def test_main_writes_expected_metrics_for_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("INPUT_SOURCE", FIXTURE)
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    main()
    saved = json.loads((tmp_path / "metrics.json").read_text())
    assert saved["records_read"] == 5
    assert saved["records_rejected"] == 1
    assert saved["records_written"] == 3
    assert saved["elapsed_seconds"] >= 0