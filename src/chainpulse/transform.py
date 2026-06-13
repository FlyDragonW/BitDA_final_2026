"""Build analytics marts for the ChainPulse dashboard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .warehouse import connect


DEFAULT_WATCHLIST = "config/watchlist.json"


def load_watchlist(path: str | Path = DEFAULT_WATCHLIST) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return [
        {
            "address": item["address"].lower(),
            "label": item["label"],
            "segment": item["segment"],
        }
        for item in payload["addresses"]
    ]


def run_transforms(
    db_path: str | Path,
    watchlist_path: str | Path = DEFAULT_WATCHLIST,
    whale_threshold_eth: float = 100.0,
) -> None:
    watchlist = load_watchlist(watchlist_path)
    con = connect(db_path)
    con.execute("DROP TABLE IF EXISTS dim_watchlist")
    con.execute(
        """
        CREATE TABLE dim_watchlist (
            address VARCHAR PRIMARY KEY,
            label VARCHAR,
            segment VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO dim_watchlist VALUES (?, ?, ?)",
        [(row["address"], row["label"], row["segment"]) for row in watchlist],
    )

    con.execute("DROP VIEW IF EXISTS enriched_transactions")
    con.execute(
        f"""
        CREATE VIEW enriched_transactions AS
        SELECT
            t.*,
            wf.label AS from_label,
            wf.segment AS from_segment,
            wt.label AS to_label,
            wt.segment AS to_segment,
            CASE
                WHEN wf.address IS NOT NULL THEN 'out'
                WHEN wt.address IS NOT NULL THEN 'in'
                ELSE 'external'
            END AS watchlist_direction,
            COALESCE(wf.label, wt.label, 'External') AS watched_label,
            COALESCE(wf.segment, wt.segment, 'external') AS watched_segment,
            CASE
                WHEN wf.address IS NOT NULL THEN t.to_address
                WHEN wt.address IS NOT NULL THEN t.from_address
                ELSE NULL
            END AS counterparty,
            t.value_eth >= {whale_threshold_eth} AS is_whale_transfer
        FROM fact_transactions t
        LEFT JOIN dim_watchlist wf ON t.from_address = wf.address
        LEFT JOIN dim_watchlist wt ON t.to_address = wt.address
        """
    )

    con.execute("DROP TABLE IF EXISTS mart_daily_flow")
    con.execute(
        """
        CREATE TABLE mart_daily_flow AS
        SELECT
            block_date,
            watched_segment,
            COUNT(*) AS tx_count,
            COUNT(DISTINCT from_address) AS active_senders,
            COUNT(DISTINCT to_address) AS active_receivers,
            ROUND(SUM(value_eth), 4) AS volume_eth,
            SUM(CASE WHEN is_whale_transfer THEN 1 ELSE 0 END) AS whale_tx_count,
            ROUND(AVG(gas_price_gwei), 3) AS avg_gas_price_gwei
        FROM enriched_transactions
        GROUP BY block_date, watched_segment
        ORDER BY block_date, watched_segment
        """
    )

    con.execute("DROP TABLE IF EXISTS mart_watchlist_flow")
    con.execute(
        """
        CREATE TABLE mart_watchlist_flow AS
        SELECT
            block_timestamp,
            block_date,
            tx_hash,
            watched_label,
            watched_segment,
            watchlist_direction,
            counterparty,
            from_address,
            to_address,
            value_eth,
            gas_price_gwei,
            input_size
        FROM enriched_transactions
        WHERE watchlist_direction IN ('in', 'out')
        ORDER BY block_timestamp DESC, value_eth DESC
        """
    )

    con.execute("DROP TABLE IF EXISTS mart_top_counterparties")
    con.execute(
        """
        CREATE TABLE mart_top_counterparties AS
        SELECT
            watched_label,
            watched_segment,
            watchlist_direction,
            counterparty,
            COUNT(*) AS tx_count,
            ROUND(SUM(value_eth), 4) AS volume_eth,
            ROUND(AVG(gas_price_gwei), 3) AS avg_gas_price_gwei
        FROM mart_watchlist_flow
        WHERE counterparty IS NOT NULL
        GROUP BY watched_label, watched_segment, watchlist_direction, counterparty
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY watched_label, watchlist_direction
            ORDER BY SUM(value_eth) DESC, COUNT(*) DESC
        ) <= 10
        ORDER BY volume_eth DESC
        """
    )

    con.execute("DROP TABLE IF EXISTS mart_alerts")
    con.execute(
        f"""
        CREATE TABLE mart_alerts AS
        SELECT
            block_timestamp,
            'large_transfer' AS alert_type,
            watched_label,
            watchlist_direction,
            counterparty,
            tx_hash,
            ROUND(value_eth, 4) AS value_eth,
            'Transfer >= {whale_threshold_eth} ETH involving watchlist address' AS reason
        FROM mart_watchlist_flow
        WHERE value_eth >= {whale_threshold_eth}
        UNION ALL
        SELECT
            block_timestamp,
            'contract_interaction' AS alert_type,
            watched_label,
            watchlist_direction,
            counterparty,
            tx_hash,
            ROUND(value_eth, 4) AS value_eth,
            'Non-empty calldata indicates contract interaction' AS reason
        FROM mart_watchlist_flow
        WHERE input_size > 4
        ORDER BY block_timestamp DESC
        """
    )
    con.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/processed/chainpulse.duckdb")
    parser.add_argument("--watchlist", default=DEFAULT_WATCHLIST)
    parser.add_argument("--whale-threshold-eth", type=float, default=100.0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_transforms(args.db, args.watchlist, args.whale_threshold_eth)
    print("Built ChainPulse marts")


if __name__ == "__main__":
    main()

