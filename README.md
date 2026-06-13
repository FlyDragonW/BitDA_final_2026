# ChainPulse

ChainPulse is a final-project prototype for Big Data Systems: a monetizable
on-chain data product for Web3 growth, data, and business-development teams.

The product ingests Ethereum transaction data from a self-hosted JSON-RPC node,
normalizes it into an analytics warehouse, builds watchlist-based flow marts, and
delivers the result through a dashboard and static deployed demo.

## Product Thesis

Target customers are small and mid-sized Web3 protocol teams that need to know
which wallets and counterparties are interacting with their contracts, but do not
have a dedicated data engineering team. Dune is the benchmark competitor: it is
powerful for analysts who can write SQL, but ChainPulse is positioned as an
opinionated monitoring product with preset wallet flows, alerts, and embedded
customer-facing metrics.

## Repository Layout

```text
app/                 Streamlit dashboard and optional API
config/              Watchlist configuration
data/sample/         Deterministic sample blockchain data
docs/                Static dashboard for GitHub Pages deployment
evidence/            Demand-evidence CSV and raw collected public pages
reports/             Final report source and generated PDF
scripts/             Data-generation and evidence-collection helpers
src/chainpulse/      Ingestion, transformation, and export package
tests/               Pipeline tests
```

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make demo
streamlit run app/streamlit_app.py
```

The demo pipeline writes:

- `data/sample/raw_blocks.jsonl`
- `data/processed/chainpulse.duckdb`
- `docs/assets/demo-data.json`

Preview the static dashboard locally:

```bash
python -m http.server 8080 -d docs
```

Then open `http://127.0.0.1:8080/`, or deploy `docs/` with GitHub Pages.

## Ingest From a Self-Hosted Node

For production data acquisition, run an Ethereum execution client such as Erigon
or Reth and expose JSON-RPC locally. Example Erigon command:

```bash
erigon --chain=mainnet --http --http.addr=127.0.0.1 \
  --http.port=8545 --http.api=eth,debug,net,trace,web3
```

Then ingest a block range:

```bash
ETH_RPC_URL=http://127.0.0.1:8545 \
python -m chainpulse.ingest --start-block 22400000 --end-block 22400050 \
  --raw-out data/raw/mainnet_blocks.jsonl \
  --db data/processed/chainpulse.duckdb

python -m chainpulse.transform --db data/processed/chainpulse.duckdb
python -m chainpulse.export_static --db data/processed/chainpulse.duckdb
```

The included sample data is synthetic and deterministic so the grader can run the
project without a multi-terabyte Ethereum node.

## Demand Evidence

Collect the public evidence used in the report:

```bash
python scripts/collect_demand_evidence.py
```

This writes `evidence/demand_evidence.csv` and source snapshots under
`evidence/raw/`. The script records the data source URL, collection time, and
extracted observation so the demand claim is reproducible.

## Architecture

![ChainPulse architecture](docs/assets/architecture.svg)

The local prototype uses DuckDB for a reproducible single-machine OLAP store. The
production design in the report scales the same logical pipeline with:

- self-hosted Ethereum execution nodes for trustworthy raw data;
- Kafka for block and transaction event buffering;
- Spark or Flink for batch and streaming transformations;
- ClickHouse for low-latency analytical queries;
- Streamlit/API/static dashboard for delivery.

## Deployment

The repo includes `.github/workflows/pages.yml`, which publishes the static
dashboard in `docs/` to GitHub Pages. For this repository, the expected URL is:

```text
https://flydragonw.github.io/BitDA_final_2026/
```

GitHub Pages may need to be enabled for the repository with source set to
GitHub Actions if it is not enabled automatically on first push.

## Report

Render the report after setting your student ID:

```bash
STUDENT_ID=b12902000 make report
```

The output will be `reports/b12902000.pdf`. Replace the placeholder student ID
with your real ID before submission.
