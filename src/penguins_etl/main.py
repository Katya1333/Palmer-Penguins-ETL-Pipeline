"""Run the penguins ETL pipeline: extract, transform, load, report metrics."""

import logging
import os
import time
import json

from penguins_etl.pipeline import extract, transform, load


logger = logging.getLogger(__name__)


def main():
    """Run the full pipeline using paths from the environment."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    # Get the input source and output directory from the environment
    # If not set, use the default values "data/penguins.csv" and "output" respectively
    source = os.environ.get("INPUT_SOURCE", "data/penguins.csv")
    output_dir = os.environ.get("OUTPUT_DIR", "output")

    start = time.perf_counter()

    raw = extract(source)
    summary, rejected = transform(raw)
    written = load(summary, output_dir)

    elapsed = time.perf_counter() - start

    metrics = {
        "records_read": len(raw),
        "records_rejected": rejected,
        "records_written": written,
        "elapsed_seconds": round(elapsed, 2),
    }

    # Log the run metrics (extra credit)
    logger.info(
        "Run metrics: read=%d rejected=%d written=%d elapsed=%.2fs",
        len(raw), rejected, written, elapsed,
    )

    # Write the metrics to a JSON file that goes into the output directory (extra credit)
    with open(os.path.join(output_dir, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

if __name__ == "__main__":
    main()