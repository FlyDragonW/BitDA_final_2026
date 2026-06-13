from pathlib import Path

from scripts.generate_sample_onchain import generate_blocks
from chainpulse.ingest import ingest_blocks
from chainpulse.transform import run_transforms
from chainpulse.export_static import build_static_payload


def test_pipeline_builds_dashboard_payload(tmp_path: Path) -> None:
    db = tmp_path / "chainpulse.duckdb"
    blocks = generate_blocks(count=8, seed=7)

    stats = ingest_blocks(blocks, db)
    run_transforms(db)
    payload = build_static_payload(db)

    assert stats["blocks"] == 8
    assert stats["transactions"] > 0
    assert payload["summary"]["transactions"] == stats["transactions"]
    assert payload["summary"]["watchlist_transactions"] > 0
    assert payload["daily_flow"]
    assert "alerts" in payload

