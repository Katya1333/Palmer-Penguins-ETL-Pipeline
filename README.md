# Palmer-Penguins-ETL-Pipeline

A containerized ETL (extract, transform, load) pipeline that reads the Palmer Penguins dataset, cleans it, and saves a summary of penguin counts and average body mass (in kg) for each species and island. The pipeline is packaged with Docker so anyone can run it on the included sample data without installing Python or any dependencies.

## Data source and credits

- **Dataset:** Palmer Penguins (344 penguins observed at Palmer Station, Antarctica; species, island, bill/flipper measurements, body mass, sex, year).
- **Source file:** <https://raw.githubusercontent.com/allisonhorst/palmerpenguins/main/inst/extdata/penguins.csv> (from the [palmerpenguins](https://github.com/allisonhorst/palmerpenguins) package by Allison Horst, Alison Hill and Kristen Gorman).
- **Original data:** collected by Dr. Kristen Gorman and the Palmer Station Long Term Ecological Research (LTER) program.
- **License of the data:** [CCO 1.0 Universal](https://allisonhorst.github.io/palmerpenguins/LICENSE.html)
- A copy of the CSV is committed as `data/penguins.csv` so the pipeline runs without internet access or accounts.

The code in this repository is released under the license in [LICENSE](LICENSE).

## Architecture

![Architecture diagram](assets/architecture_diagram.jpg)

| Stage | Responsibility |
|---|---|
| **Extract** (`extract()`) | Reads the CSV from a local path or URL, checks that the file exists and has all 8 expected columns, and returns the raw data unchanged (in the form of a Pandas DataFrame). |
| **Transform** (`transform()`) | Converts body mass to a number, rejects rows with a missing species, island or body mass or a non-positive mass, converts grams to kilograms, then counts penguins and averages body mass per species and island. Returns the summary DataFrame and the number of rejected rows. |
| **Load** (`load()`) | Creates the output folder if needed and saves the summary as `summary.csv`. |
| **Main** (`main()`) | Reads configuration from environment variables, runs the three stages, logs run metrics and writes `metrics.json`. |

All three stages run in a single container. The input data is baked into the image, and the output folder is mounted from the host so the results remain after the container exits.

## Project structure

```
.
├── src/penguins_etl/
│   ├── pipeline.py        # extract(), transform(), load()
│   └── main.py            # main(): runs the pipeline and reports metrics
├── tests/
│   ├── fixtures/sample.csv
│   └── test_pipeline.py
├── data/penguins.csv      # sample input
├── output/                # results (mounted into the container)
├── assets/                # architecture diagram and evidence screenshots
├── Dockerfile
├── bootstrap.sh           # EC2 user-data script that installs Docker
├── pyproject.toml
├── uv.lock
├── .env.example
└── LICENSE
```

## Requirements

Docker (for example Docker Desktop or Rancher Desktop with the `dockerd` engine). Nothing else needs to be installed.

## Build, run and test

All commands are run from the repository root. The examples use bash (Linux, macOS or WSL); in PowerShell, replace `$(pwd)` with `${PWD}`.

**1. Build the image (once):**

```bash
docker build -t penguins-etl .
```

**2. Run the complete pipeline on the sample data:**

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl
```

**3. Run all automated tests inside the container:**

```bash
docker run --rm penguins-etl pytest
```

The test command prints pass or fail for each test and exits with a non-zero status if any test fails.

### Run without building (published image)

The image is published to the GitHub Container Registry:

```bash
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/katya1333/palmer-penguins-etl-pipeline:v1.0.0
```

## Configuration

Both settings are optional environment variables (see [.env.example](.env.example)):

| Variable | Default | Meaning |
|---|---|---|
| `INPUT_SOURCE` | `data/penguins.csv` | Path or URL of the input CSV. |
| `OUTPUT_DIR` | `output` | Folder where results are written (inside the container, `/app/output`). |

The pipeline does not read a `.env` file by itself. To use one with Docker, pass it with `--env-file`:

```bash
docker run --rm --env-file .env -v "$(pwd)/output:/app/output" penguins-etl
```

To run on a different CSV from your machine (it must have the same 8 columns):

```bash
docker run --rm \
  -v "$(pwd)/output:/app/output" \
  -v "$(pwd)/mydata:/app/mydata:ro" \
  -e INPUT_SOURCE=mydata/other_penguins.csv \
  penguins-etl
```

## Output

Results are saved in the **`output/`** folder on your machine (mounted to `/app/output` in the container), so they remain after the container finishes:

- `output/summary.csv`: one row per species and island with `penguin_count` and `avg_body_mass_kg`.
- `output/metrics.json`: run metrics (records read, rejected and written, and elapsed seconds).

**Expected `summary.csv` for the sample data** (the committed `output/summary.csv` is the reference copy):

```
species,island,penguin_count,avg_body_mass_kg
Adelie,Biscoe,44,3.71
Adelie,Dream,56,3.688
Adelie,Torgersen,51,3.706
Chinstrap,Dream,68,3.733
Gentoo,Biscoe,123,5.076
```

**Expected run metrics** (`elapsed_seconds` varies from run to run):

```json
{
  "records_read": 344,
  "records_rejected": 2,
  "records_written": 5,
  "elapsed_seconds": 0.02
}
```

The same metrics are also printed to the console as a log line, for example:

```
INFO __main__: Run metrics: read=344 rejected=2 written=5 elapsed=0.02s
```

"Written" counts rows in `summary.csv`, not individual penguins.

## Tests

The tests in `tests/test_pipeline.py` use a small fixed input (`tests/fixtures/sample.csv`, 5 rows with one missing body mass) and compare actual results with expected values:

| Area | What it verifies |
|---|---|
| Extraction | A known file gives the expected rows and columns; a missing file or missing columns raises an error. |
| Transformation | Grams are converted to kilograms and averages and counts per species and island are correct. |
| Invalid or missing data | Rows with a missing, zero, negative or non-numeric body mass, or a missing species or island, are rejected and counted. |
| Loading | The saved CSV has the expected columns and values, and the output folder is created if missing. |
| Complete pipeline | Extraction through loading on the fixed sample produces the expected final output and metrics. |

## Running without Docker (optional)

With [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync
PYTHONPATH=src uv run python -m penguins_etl.main
uv run pytest
```

## Cloud run (AWS EC2)

The published image was run on an AWS EC2 instance (`t3.micro`, Ubuntu, launched from the AWS Learner Lab) on 12/11/2026. Docker was installed with a bootstrap user-data script, then the image above was run with a mounted output folder.

- Terminal output showing the run: `assets/ec2-penguins-etl-1.jpg`
- Terminal output showing the saved files: `assets/ec2-penguins-etl-2.jpg`
- EC2 console showing the instance: `assets/ec2-penguins-aws-console.jpeg`

## Credits

- Dataset: see [Data source and credits](https://allisonhorst.github.io/palmerpenguins/).
- Code: Katya Pribram, for DS 2022 Data Project 1.
