"""Run the penguins ETL pipeline: extract, transform, load, report metrics."""

from penguins_etl.pipeline import extract, transform, load
import logging
import os
import time


logger = logging.getLogger(__name__)


def main():
    """Run the full pipeline using paths from the environment."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    source = os.environ.get("INPUT_SOURCE", "data/penguins.csv")
    output_dir = os.environ.get("OUTPUT_DIR", "output")

    start = time.perf_counter()
    raw = extract(source)
    summary, rejected = transform(raw)
    written = load(summary, output_dir)
    elapsed = time.perf_counter() - start

    logger.info(
        "Run metrics: read=%d rejected=%d written=%d elapsed=%.2fs",
        len(raw), rejected, written, elapsed,
    )


if __name__ == "__main__":
    main()