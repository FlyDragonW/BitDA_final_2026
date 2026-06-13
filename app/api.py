"""Small API surface for embedding ChainPulse metrics."""

from __future__ import annotations

from pathlib import Path

import duckdb
from fastapi import FastAPI, HTTPException

from chainpulse.export_static import build_static_payload


DB_PATH = Path("data/processed/chainpulse.duckdb")
app = FastAPI(title="ChainPulse API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok" if DB_PATH.exists() else "missing_db"}


@app.get("/summary")
def summary() -> dict:
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Run make demo first")
    return build_static_payload(DB_PATH)["summary"]


@app.get("/alerts")
def alerts(limit: int = 25) -> list[dict]:
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Run make demo first")
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        frame = con.execute(
            """
            SELECT block_timestamp, alert_type, watched_label, watchlist_direction,
                   counterparty, tx_hash, value_eth, reason
            FROM mart_alerts
            ORDER BY block_timestamp DESC
            LIMIT ?
            """,
            [limit],
        ).fetchdf()
    return frame.to_dict(orient="records")

