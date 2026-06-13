"""DuckDB schema helpers for ChainPulse."""

from __future__ import annotations

from pathlib import Path

import duckdb


def connect(db_path: str | Path) -> duckdb.DuckDBPyConnection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("PRAGMA threads=4")
    return con


def init_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS raw_blocks (
            block_number BIGINT PRIMARY KEY,
            block_hash VARCHAR,
            block_timestamp TIMESTAMP,
            tx_count INTEGER,
            source VARCHAR,
            raw_json VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_transactions (
            tx_hash VARCHAR PRIMARY KEY,
            block_number BIGINT,
            block_timestamp TIMESTAMP,
            block_date DATE,
            tx_index INTEGER,
            from_address VARCHAR,
            to_address VARCHAR,
            value_eth DOUBLE,
            gas BIGINT,
            gas_price_gwei DOUBLE,
            nonce BIGINT,
            input_size INTEGER
        )
        """
    )
