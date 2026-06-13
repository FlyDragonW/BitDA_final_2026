#!/usr/bin/env python3
"""Collect public demand evidence for the ChainPulse final report."""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RAW_DIR = Path("evidence/raw")
OUT_CSV = Path("evidence/demand_evidence.csv")


@dataclass
class Source:
    name: str
    url: str


SOURCES = [
    Source("Dune home", "https://dune.com/home"),
    Source("Dune API docs", "https://docs.dune.com/api-reference/overview/introduction"),
    Source("Dune pricing FAQ", "https://docs.dune.com/learning/how-tos/pricing-faqs"),
    Source("Web3 data jobs", "https://unchaindata.xyz/jobs"),
    Source("Nansen ClickHouse case study", "https://clickhouse.com/blog/unlocking-the-power-of-onchain-analytics-how-nansen-transformed-their-data-infrastructure-with-clickhouse-cloud"),
    Source("Ethereum nodes and clients", "https://ethereum.org/developers/docs/nodes-and-clients/"),
    Source("Erigon README", "https://github.com/erigontech/erigon"),
]


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def fetch(source: Source) -> str:
    request = Request(
        source.url,
        headers={
            "User-Agent": "Mozilla/5.0 ChainPulse research bot for NTU course project"
        },
    )
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="ignore")


def text_from_html(html: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.I | re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def search(pattern: str, text: str, default: str = "") -> str:
    match = re.search(pattern, text, flags=re.I)
    return match.group(0) if match else default


def observations_for(source: Source, text: str) -> list[dict[str, str]]:
    lower = text.lower()
    rows: list[dict[str, str]] = []

    def add(metric: str, value: str, note: str) -> None:
        rows.append(
            {
                "source": source.name,
                "source_url": source.url,
                "metric": metric,
                "value": value,
                "note": note,
            }
        )

    if source.name == "Dune home":
        add("competitor_adoption", search(r"trusted by 20k\+ top companies", text), "Dune markets itself as an enterprise on-chain data platform.")
        add("chain_coverage", search(r"100\+\s+Chains", text), "Shows multi-chain breadth expected by customers.")
        add("user_base", search(r"1M\+\s+Users", text), "Large user base is indirect evidence that on-chain analytics demand exists.")
        add("dataset_supply", search(r"1\.5M\+\s+Datasets", text), "Large dataset count indicates a mature marketplace of blockchain data.")
        add("query_supply", search(r"(6\.5M\+\s+Queries|Queries\s+6\.5M\+)", text), "SQL query volume signals repeated analytical usage.")

    elif source.name == "Dune API docs":
        add("api_positioning", search(r"Build blockchain analytics workflows.*?programmatically", text), "Dune explicitly serves programmatic analytics workflows.")
        add("delivery_modes", search(r"Connect Dune to your favorite BI tools.*?DBeaver", text), "Customers want analytics delivered into existing BI tools.")
        add("api_pricing_model", search(r"Execution endpoints:\s*Credit-based", text), "Programmatic execution is monetized through credits.")

    elif source.name == "Dune pricing FAQ":
        add("credit_definition", search(r"Credits are the measurement unit.*?more", text), "Dune monetizes usage through credits.")
        add("free_export_ratio", search(r"Free and Analyst:\s*1 credit = 1,000 data points", text), "Export pricing can be benchmarked by data points.")
        add("plus_export_ratio", search(r"Plus:\s*1 credit = 5,000 data points", text), "Higher tiers buy better data export economics.")
        add("free_payg_rate", search(r"Free:\s*\$5\.00 per 100 credits", text), "Public pay-as-you-go rate provides a willingness-to-pay anchor.")
        add("free_engine_limits", search(r"maximum limit of three.*?120 seconds", text), "Free tier constraints create room for paid operational monitoring.")

    elif source.name == "Web3 data jobs":
        add("job_board_size", search(r"Search\s+411\+\s+data roles", text), "Hiring for Web3 data roles is direct labor-market evidence.")
        add("dune_mentions", str(lower.count("dune")), "Count of Dune mentions on the page snapshot.")
        add("salary_anchor_1", search(r"\$95k\s*-\s*\$112k", text), "Visible compensation range anchors analyst labor cost.")
        add("salary_anchor_2", search(r"\$167k\s*-\s*\$197k", text), "Visible compensation range anchors senior compliance/data labor cost.")

    elif source.name == "Nansen ClickHouse case study":
        add("enterprise_use_case", search(r"Serving both individual clients and large enterprises", text), "On-chain analytics has individual and enterprise buyers.")
        add("latency_pain", search(r"minutes, hours, or even days", text), "Slow dashboards are a documented pain in on-chain analytics.")
        add("scale_anchor", search(r"more than 100 terabytes of compressed data storage", text), "Blockchain analytics can reach warehouse scale.")
        add("realtime_shift", search(r"real-time streaming using materialized views", text), "Real-time monitoring is a valuable technical direction.")

    elif source.name == "Ethereum nodes and clients":
        add("node_requirement", search(r"A node has to run two clients.*?execution client", text), "Self-hosted Ethereum access requires node software.")
        add("archive_node_definition", search(r"Archive nodes are full nodes.*?downloaded data", text), "Historical state access needs archive behavior.")
        add("chain_analytics_fit", search(r"handy for services like block explorers.*?chain analytics", text), "Ethereum docs explicitly name chain analytics as an archive-node use case.")

    elif source.name == "Erigon README":
        add("archive_storage", search(r"ArchiveNode Ethereum Mainnet:\s*1\.6TB.*?FullNode:\s*1\.1TB", text), "Self-hosting raw data has real infrastructure cost.")
        add("rpc_daemon", search(r"JSON-RPC daemon", text), "Erigon exposes a suitable RPC layer for ingestion.")

    return rows


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    collected_at = datetime.now(timezone.utc).isoformat()
    all_rows: list[dict[str, str]] = []

    for source in SOURCES:
        try:
            html = fetch(source)
        except (HTTPError, URLError, TimeoutError) as exc:
            print(f"warning: failed to fetch {source.url}: {exc}", file=sys.stderr)
            continue

        raw_path = RAW_DIR / f"{slugify(source.name)}.html"
        raw_path.write_text(html, encoding="utf-8")
        text = text_from_html(html)
        for row in observations_for(source, text):
            row["collected_at"] = collected_at
            all_rows.append(row)

    with OUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["collected_at", "source", "source_url", "metric", "value", "note"],
        )
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Wrote {len(all_rows)} observations to {OUT_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
