"""Ingest Ethereum blocks from JSON-RPC or sample JSONL into DuckDB."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator, Any

import pandas as pd

from .rpc import EthereumRPC, hex_to_int, wei_to_eth, wei_to_gwei
from .warehouse import connect, init_schema


BLOCK_COLUMNS = [
    "block_number",
    "block_hash",
    "block_timestamp",
    "tx_count",
    "source",
    "raw_json",
]

TX_COLUMNS = [
    "tx_hash",
    "block_number",
    "block_timestamp",
    "block_date",
    "tx_index",
    "from_address",
    "to_address",
    "value_eth",
    "gas",
    "gas_price_gwei",
    "nonce",
    "input_size",
]


def iter_sample_blocks(path: str | Path) -> Iterator[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def fetch_rpc_blocks(rpc_url: str, start_block: int, end_block: int) -> Iterator[dict[str, Any]]:
    client = EthereumRPC(rpc_url)
    for block_number in range(start_block, end_block + 1):
        yield client.block_by_number(block_number, full_transactions=True)


def block_timestamp(block: dict[str, Any]) -> datetime:
    ts = block.get("timestamp")
    if isinstance(ts, str):
        ts_int = hex_to_int(ts) or 0
    else:
        ts_int = int(ts)
    return datetime.fromtimestamp(ts_int, tz=timezone.utc).replace(tzinfo=None)


def normalize_transaction(block: dict[str, Any], tx: dict[str, Any]) -> tuple[Any, ...]:
    ts = block_timestamp(block)
    block_number = hex_to_int(block.get("number")) if isinstance(block.get("number"), str) else int(block["number"])
    input_data = tx.get("input") or "0x"
    return (
        tx.get("hash"),
        block_number,
        ts,
        ts.date().isoformat(),
        hex_to_int(tx.get("transactionIndex")) or 0,
        (tx.get("from") or "").lower(),
        (tx.get("to") or "").lower(),
        wei_to_eth(tx.get("value")),
        hex_to_int(tx.get("gas")) or 0,
        wei_to_gwei(tx.get("gasPrice") or tx.get("maxFeePerGas")),
        hex_to_int(tx.get("nonce")) or 0,
        max((len(input_data) - 2) // 2, 0),
    )


def ingest_blocks(
    blocks: Iterable[dict[str, Any]],
    db_path: str | Path,
    raw_out: str | Path | None = None,
    source: str = "sample",
) -> dict[str, int]:
    con = connect(db_path)
    init_schema(con)

    raw_path = Path(raw_out) if raw_out else None
    if raw_path:
        raw_path.parent.mkdir(parents=True, exist_ok=True)

    block_rows: list[tuple[Any, ...]] = []
    tx_rows: list[tuple[Any, ...]] = []

    raw_handle = raw_path.open("w", encoding="utf-8") if raw_path else None
    try:
        for block in blocks:
            transactions = block.get("transactions") or []
            ts = block_timestamp(block)
            block_number = (
                hex_to_int(block.get("number"))
                if isinstance(block.get("number"), str)
                else int(block["number"])
            )
            raw_json = json.dumps(block, separators=(",", ":"))
            block_rows.append(
                (
                    block_number,
                    block.get("hash"),
                    ts,
                    len(transactions),
                    source,
                    raw_json,
                )
            )
            for tx in transactions:
                if isinstance(tx, dict):
                    tx_rows.append(normalize_transaction(block, tx))
            if raw_handle:
                raw_handle.write(raw_json + "\n")
    finally:
        if raw_handle:
            raw_handle.close()

    block_df = pd.DataFrame(block_rows, columns=BLOCK_COLUMNS)
    tx_df = pd.DataFrame(tx_rows, columns=TX_COLUMNS)
    con.register("block_rows_df", block_df)
    con.register("tx_rows_df", tx_df)

    con.execute(
        """
        INSERT OR REPLACE INTO raw_blocks
        (block_number, block_hash, block_timestamp, tx_count, source, raw_json)
        SELECT block_number, block_hash, block_timestamp, tx_count, source, raw_json
        FROM block_rows_df
        """,
    )
    con.execute(
        """
        INSERT OR REPLACE INTO fact_transactions
        (tx_hash, block_number, block_timestamp, block_date, tx_index, from_address,
         to_address, value_eth, gas, gas_price_gwei, nonce, input_size)
        SELECT tx_hash, block_number, block_timestamp, block_date, tx_index, from_address,
               to_address, value_eth, gas, gas_price_gwei, nonce, input_size
        FROM tx_rows_df
        """,
    )
    con.close()
    return {"blocks": len(block_rows), "transactions": len(tx_rows)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", help="Path to raw block JSONL sample")
    parser.add_argument("--rpc-url", default=os.getenv("ETH_RPC_URL"), help="Ethereum JSON-RPC URL")
    parser.add_argument("--start-block", type=int)
    parser.add_argument("--end-block", type=int)
    parser.add_argument("--raw-out", help="Optional JSONL copy of raw fetched blocks")
    parser.add_argument("--db", default="data/processed/chainpulse.duckdb")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.sample:
        blocks = iter_sample_blocks(args.sample)
        source = "sample"
    else:
        if not args.rpc_url or args.start_block is None or args.end_block is None:
            raise SystemExit("Provide --sample or --rpc-url with --start-block and --end-block")
        blocks = fetch_rpc_blocks(args.rpc_url, args.start_block, args.end_block)
        source = "json_rpc"
    stats = ingest_blocks(blocks, args.db, args.raw_out, source=source)
    print(f"Ingested {stats['blocks']} blocks and {stats['transactions']} transactions")


if __name__ == "__main__":
    main()
