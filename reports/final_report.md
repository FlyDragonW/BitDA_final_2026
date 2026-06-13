---
title: "ChainPulse: Monetizing On-Chain Data for Web3 Growth Teams"
author: "Student ID: student_id"
date: "Spring 2026 - Big Data Systems"
---

GitHub repository: <https://github.com/FlyDragonW/BitDA_final_2026>

Live demo: <https://raw.githack.com/FlyDragonW/BitDA_final_2026/main/docs/index.html>

\newpage

# 1. Target Customer

ChainPulse sells to small and mid-sized Web3 protocol teams that need on-chain
growth intelligence but do not have a full data platform team. The first wedge is
the growth, business-development, and data analyst function inside teams with 5
to 80 employees that operate a token, smart contract, NFT marketplace, wallet, or
DeFi integration.

The user persona is a Web3 growth lead who asks questions such as:

- Which wallets interacted with our contracts after a campaign?
- Are large holders moving funds into or out of our ecosystem?
- Which exchanges, bridges, and DeFi routers are the strongest counterparties?
- What should we show partners or investors each week without writing custom SQL?

Today this user usually combines Dune dashboards, block explorers, ad hoc CSV
exports, Telegram alerts, and manual spreadsheet work. Dune is the strongest
benchmark because it has broad chain coverage and a large analyst community.
However, Dune is optimized for flexible SQL analysis. ChainPulse is positioned as
a narrower operational product: preset watchlists, recurring flow metrics,
counterparty ranking, and alert delivery for non-specialist teams.

The wedge is intentionally narrow. ChainPulse does not try to replace every Dune
workflow. It monetizes the repeated monitoring layer that teams need after the
first analysis has already been defined.

# 2. Evidence of Demand and Willingness to Pay

## 2.1 Data Acquisition Process

I collected demand evidence from public sources and stored the process in the
repository. The script `scripts/collect_demand_evidence.py` fetches public pages,
stores raw HTML snapshots under `evidence/raw/`, and writes extracted
observations to `evidence/demand_evidence.csv`.

The evidence sources are:

| Source | Why it matters |
|---|---|
| [Dune home](https://dune.com/home) | Competitor adoption, chain coverage, users, datasets, dashboards, and query volume. |
| [Dune API docs](https://docs.dune.com/api-reference/overview/introduction) | Shows that programmatic on-chain analytics is a supported customer workflow. |
| [Dune pricing FAQ](https://docs.dune.com/learning/how-tos/pricing-faqs) | Documents credit billing, API exports, free-tier constraints, and pay-as-you-go rates. |
| [Web3 Data Jobs](https://unchaindata.xyz/jobs) | Labor-market demand for Web3 data roles and compensation anchors. |
| [Nansen and ClickHouse case study](https://clickhouse.com/blog/unlocking-the-power-of-onchain-analytics-how-nansen-transformed-their-data-infrastructure-with-clickhouse-cloud) | Shows enterprise on-chain analytics scale, latency pain, and real-time data needs. |
| [Ethereum nodes and clients](https://ethereum.org/developers/docs/nodes-and-clients/) | Establishes why reliable self-hosted chain data requires node infrastructure. |
| [Erigon README](https://github.com/erigontech/erigon) | Provides a concrete self-hosting cost anchor for Ethereum node storage. |

## 2.2 Demand Signals

Dune's public homepage says its on-chain data platform is trusted by 20k+ top
companies, covers 100+ chains, serves 1M+ users, and exposes 1.5M+ datasets. It
also lists 200K+ dashboards and 6.5M+ queries. This is not proof that ChainPulse
will win, but it is strong evidence that on-chain data analysis is already a
large and repeated workflow.

Dune's API documentation describes programmatic blockchain analytics workflows:
executing SQL queries, retrieving results, connecting BI tools, building custom
dashboards, and using dbt. This matters because ChainPulse's delivery model is
not just a visual dashboard. It can become a paid API and embedded analytics feed
for teams that want operational metrics in their own product.

The Web3 Data Jobs page showed 411+ Web3 data roles in the collected snapshot.
Visible salary examples included ranges such as USD 95k to 112k and USD 167k to
197k. Those numbers imply that analyst time is expensive. If ChainPulse saves a
growth or data lead only three hours per week, even a conservative internal labor
cost of USD 50 per hour implies USD 600 per month in saved time. That makes a
USD 299 per month starter plan plausible, with higher pricing for API volume and
custom labels.

The Nansen case study is further evidence that on-chain analytics is a
performance-sensitive product category. The case study describes individual and
enterprise customers, dashboards that could take "minutes, hours, or even days",
more than 100 TB of compressed blockchain data, and a move toward real-time
streaming with materialized views. This supports ChainPulse's technical focus on
precomputed marts and low-latency delivery rather than analyst-run ad hoc SQL for
every user request.

## 2.3 Willingness to Pay Estimate

ChainPulse uses a simple subscription-plus-usage model:

| Plan | Customer | Price | Included value |
|---|---:|---:|---|
| Starter | Small protocol or NFT project | USD 299/month | 5 watchlists, daily dashboard, 20 alerts/day |
| Team | Protocol growth or BD team | USD 799/month | 25 watchlists, hourly refresh, API access, Slack/webhook alerts |
| Enterprise | Exchange, chain, fund, or agency | Custom | SLA, custom labels, private deployment, warehouse export |

The WTP estimate is defensible because it is lower than one day of a senior data
analyst's monthly cost and because Dune's own FAQ documents paid credit usage for
query execution and API exports. Dune's FAQ also states that free execution has
limits such as no performance guarantees, three concurrent executions, and a
120-second timeout. ChainPulse sells predictability, automation, and repeated
operational answers rather than unlimited exploration.

# 3. Product and Business Model

ChainPulse converts raw blockchain data into revenue by packaging recurring
on-chain monitoring as a managed analytics product.

The value proposition is:

- Less manual SQL for standard growth questions.
- Faster recurring dashboards because the system precomputes marts.
- Trustworthy data lineage from self-hosted nodes to raw JSONL archives.
- Alert delivery for large transfers and contract interactions involving
  customer watchlists.
- Embeddable API responses for partner portals or investor reporting.

The buyer pays because the alternative is either hiring data talent, maintaining
node and warehouse infrastructure, or relying on slower manual workflows.
ChainPulse's recurring revenue comes from subscriptions. Usage expansion comes
from additional watchlists, chains, API calls, and custom address labels.

# 4. System Design

![ChainPulse architecture](docs/assets/architecture.pdf)

## 4.1 Data Sources

The production source is a self-hosted Ethereum execution node accessed through
JSON-RPC. This matches the product's trust claim: customers can audit that data
comes from a controlled node rather than an opaque third-party API. Ethereum's
documentation states that nodes verify blocks and transaction data, and that
archive nodes are useful for chain analytics because they retain historical
state. Erigon provides a practical implementation path; its README lists
Ethereum mainnet archive-node storage in terabytes and exposes a JSON-RPC daemon.

The local demo uses deterministic synthetic blocks in
`data/sample/raw_blocks.jsonl`. The schema mirrors JSON-RPC block responses, so
the same ingestion code can process either local sample data or blocks fetched
from a real node through `ETH_RPC_URL`.

## 4.2 Ingestion

The ingestion module is `src/chainpulse/ingest.py`. It supports two modes:

- sample mode: read JSONL blocks from `data/sample/raw_blocks.jsonl`;
- RPC mode: fetch a block range from a self-hosted Ethereum JSON-RPC endpoint.

Raw blocks can be written to JSONL for reproducibility. Transactions are
normalized into a `fact_transactions` table with block number, timestamp, sender,
receiver, value, gas, gas price, nonce, and input size.

In production, this ingestion worker would publish events to Kafka topics such
as `raw_blocks` and `tx_events`. Kafka decouples node reads from downstream
processing so temporary warehouse outages do not require refetching blocks.

## 4.3 Storage and Processing

The local prototype uses DuckDB because it gives a reproducible embedded OLAP
warehouse for grading. It is enough for a demo and lets the grader run the
entire system locally without Docker.

The production design uses:

- object storage for immutable raw JSONL block archives;
- Kafka for durable ingestion buffers;
- Spark for batch backfills and Flink for streaming updates;
- ClickHouse for serving dashboard and API queries.

ClickHouse is appropriate because on-chain analytics is append-heavy,
time-series-like, and aggregation-heavy. The Nansen case study supports this
choice: it describes moving from costly, slow warehouse queries toward
ClickHouse-backed real-time streaming and materialized views.

The transformation module is `src/chainpulse/transform.py`. It creates:

- `dim_watchlist`: configured contracts and wallets;
- `mart_daily_flow`: daily transaction count, active addresses, ETH volume,
  whale-transfer count, and average gas;
- `mart_watchlist_flow`: transactions involving watched addresses;
- `mart_top_counterparties`: ranked counterparties per watched address;
- `mart_alerts`: large transfers and contract-interaction signals.

## 4.4 Delivery

ChainPulse delivers the product in three forms:

- Streamlit dashboard: `app/streamlit_app.py`;
- static dashboard for GitHub Pages: `docs/index.html`;
- API endpoints: `app/api.py` exposes `/summary` and `/alerts`.

This mix supports different customer workflows. Growth leads can use the
dashboard. Analysts can call the API. Agencies can export recurring screenshots
or CSV/PDF reports for clients.

## 4.5 Scalability and Cost

At 1x demo scale, DuckDB is sufficient. At 10x initial production scale, the
system should run one execution node, one Kafka cluster, one stream processor,
and a small ClickHouse deployment. At 100x, the design should shard by chain and
time range, run multiple ingestion workers, store raw archives in object storage,
and keep ClickHouse materialized views for common dashboard queries.

The largest cost risks are node storage, historical backfills, and analytical
query concurrency. The mitigation is to keep raw data immutable, separate raw and
serving stores, precompute common marts, and charge usage-based fees for high
API volume or custom backfills.

# 5. Implementation and Reproducibility

The repository contains all source code, configuration, sample data generation,
and local run instructions.

To reproduce the demo:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make demo
streamlit run app/streamlit_app.py
```

To ingest from a self-hosted node:

```bash
ETH_RPC_URL=http://127.0.0.1:8545 \
python -m chainpulse.ingest --start-block 22400000 --end-block 22400050 \
  --raw-out data/raw/mainnet_blocks.jsonl \
  --db data/processed/chainpulse.duckdb
```

The project also includes `tests/test_pipeline.py`, which verifies that sample
blocks can be ingested, transformed, and exported into the dashboard JSON
payload.

# 6. Go-to-Market Difficulties

Trust is the first obstacle. Blockchain data is public, but customers still need
to trust ChainPulse's decoding, labels, freshness, and alert thresholds. The
mitigation is to expose raw transaction hashes, keep raw JSONL archives, document
the transformation SQL, and allow customers to compare selected metrics against
Dune or Etherscan.

Data acquisition cost is the second obstacle. A reliable self-hosted node
requires storage, bandwidth, monitoring, and upgrades. Archive data is measured
in terabytes. ChainPulse should begin with recent block monitoring and only sell
historical state backfills to higher-tier customers.

Competition is severe. Dune, Nansen, Flipside-like products, block explorers,
and internal data teams can all answer parts of the same problem. ChainPulse's
moat must come from workflow specialization: watchlist templates, alert quality,
customer-specific labels, and embedded reporting rather than general SQL access.

Cold start is also real. Before ChainPulse has proprietary labels, it has less
context than incumbents. The first customers should bring their own watchlists,
and ChainPulse should learn reusable segments from repeated deployments.

Legal and privacy concerns are manageable but nonzero. On-chain data is public,
but labels, customer watchlists, and enrichment data can become sensitive. The
product should not scrape private user data, should respect source terms, and
should offer private deployment for customers with confidential watchlists.

Unit economics depend on query volume. If every customer triggers arbitrary raw
queries, margins collapse. The business model should price API calls and
backfills separately while keeping dashboard pages served from precomputed
ClickHouse marts.

# 7. Deployment

The static dashboard in `docs/` is deployed through RawGitHack, which serves the
public GitHub repository without requiring a running server. The live URL is:

<https://raw.githack.com/FlyDragonW/BitDA_final_2026/main/docs/index.html>

The deployed version is intentionally a static dashboard backed by a generated
JSON payload. That makes it reliable for grading and demonstrates the delivery
surface without requiring a hosted Ethereum node or a running Streamlit server.

The same `docs/` directory can also be published through GitHub Pages if Pages is
enabled in the repository settings.

# 8. References

- Dune home: <https://dune.com/home>
- Dune API documentation: <https://docs.dune.com/api-reference/overview/introduction>
- Dune pricing FAQ: <https://docs.dune.com/learning/how-tos/pricing-faqs>
- Web3 Data Jobs: <https://unchaindata.xyz/jobs>
- ClickHouse and Nansen case study: <https://clickhouse.com/blog/unlocking-the-power-of-onchain-analytics-how-nansen-transformed-their-data-infrastructure-with-clickhouse-cloud>
- Ethereum nodes and clients: <https://ethereum.org/developers/docs/nodes-and-clients/>
- Erigon README: <https://github.com/erigontech/erigon>
