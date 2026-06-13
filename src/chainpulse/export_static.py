"""Export DuckDB marts into a JSON payload consumed by the static dashboard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .warehouse import connect


def rows(con, query: str) -> list[dict[str, Any]]:
    frame = con.execute(query).fetchdf()
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def build_static_payload(db_path: str | Path) -> dict[str, Any]:
    con = connect(db_path)
    summary = con.execute(
        """
        SELECT
            COUNT(*) AS transactions,
            COUNT(DISTINCT block_number) AS blocks,
            COUNT(DISTINCT from_address) AS active_senders,
            COUNT(DISTINCT to_address) AS active_receivers,
            ROUND(SUM(value_eth), 3) AS volume_eth,
            ROUND(AVG(gas_price_gwei), 2) AS avg_gas_price_gwei
        FROM fact_transactions
        """
    ).fetchone()
    watchlist_summary = con.execute(
        """
        SELECT
            COUNT(*) AS watchlist_transactions,
            ROUND(SUM(value_eth), 3) AS watchlist_volume_eth,
            COUNT(DISTINCT counterparty) AS counterparties
        FROM mart_watchlist_flow
        """
    ).fetchone()
    payload = {
        "summary": {
            "transactions": summary[0],
            "blocks": summary[1],
            "active_senders": summary[2],
            "active_receivers": summary[3],
            "volume_eth": summary[4],
            "avg_gas_price_gwei": summary[5],
            "watchlist_transactions": watchlist_summary[0],
            "watchlist_volume_eth": watchlist_summary[1],
            "counterparties": watchlist_summary[2],
        },
        "daily_flow": rows(
            con,
            """
            SELECT block_date, watched_segment, tx_count, volume_eth, whale_tx_count,
                   avg_gas_price_gwei
            FROM mart_daily_flow
            ORDER BY block_date, watched_segment
            """,
        ),
        "counterparties": rows(
            con,
            """
            SELECT watched_label, watchlist_direction, counterparty, tx_count, volume_eth
            FROM mart_top_counterparties
            ORDER BY volume_eth DESC
            LIMIT 20
            """,
        ),
        "alerts": rows(
            con,
            """
            SELECT block_timestamp, alert_type, watched_label, watchlist_direction,
                   counterparty, tx_hash, value_eth, reason
            FROM mart_alerts
            ORDER BY block_timestamp DESC
            LIMIT 25
            """,
        ),
        "recent_flows": rows(
            con,
            """
            SELECT block_timestamp, watched_label, watchlist_direction, counterparty,
                   value_eth, gas_price_gwei, tx_hash
            FROM mart_watchlist_flow
            ORDER BY block_timestamp DESC
            LIMIT 50
            """,
        ),
    }
    con.close()
    return payload


def export_payload(db_path: str | Path, out_path: str | Path) -> None:
    payload = build_static_payload(db_path)
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/processed/chainpulse.duckdb")
    parser.add_argument("--out", default="docs/assets/demo-data.json")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    export_payload(args.db, args.out)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()

