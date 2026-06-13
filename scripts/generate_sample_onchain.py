#!/usr/bin/env python3
"""Generate deterministic Ethereum-like sample blocks for local grading."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


WATCHLIST = [
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
    "0xdac17f958d2ee523a2206206994597c13d831ec7",
    "0x1111111254eeb25477b68fb85ed929f73a960582",
    "0xdef1c0ded9bec7f1a1670819833240f027b25eff",
    "0x00000000006c3852cbef3e08e8df289169ede581",
]

EXCHANGES = [
    "0x28c6c06298d514db089934071355e5743bf21d60",
    "0x21a31ee1afc51d94c2efccaa2092ad1028285549",
    "0xdfd5293d8e347dfe59e90efd55b2956a1343963d",
]


def make_address(seed: str) -> str:
    return "0x" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:40]


def make_hash(seed: str) -> str:
    return "0x" + hashlib.sha256(seed.encode("utf-8")).hexdigest()


def to_hex_wei(eth: float) -> str:
    return hex(int(eth * 10**18))


def tx_for(block_number: int, index: int, rng: random.Random) -> dict[str, str]:
    sender = make_address(f"user-{rng.randint(1, 750)}")
    receiver = make_address(f"user-{rng.randint(1, 750)}")

    roll = rng.random()
    if roll < 0.16:
        receiver = rng.choice(WATCHLIST)
    elif roll < 0.29:
        sender = rng.choice(WATCHLIST)
    elif roll < 0.38:
        receiver = rng.choice(EXCHANGES)

    if rng.random() < 0.035:
        value = rng.uniform(120, 900)
    elif receiver in WATCHLIST or sender in WATCHLIST:
        value = rng.uniform(0.5, 80)
    else:
        value = rng.expovariate(1 / 2.4)

    gas_price_gwei = max(2.0, rng.gauss(21, 8))
    calldata_size = rng.choice([0, 0, 0, 4, 68, 132, 260])
    input_data = "0x" + ("a9059cbb" if calldata_size else "")
    if calldata_size > 4:
        input_data += hashlib.sha256(f"input-{block_number}-{index}".encode()).hexdigest()

    return {
        "hash": make_hash(f"tx-{block_number}-{index}"),
        "nonce": hex(rng.randint(0, 2500)),
        "blockHash": make_hash(f"block-{block_number}"),
        "blockNumber": hex(block_number),
        "transactionIndex": hex(index),
        "from": sender,
        "to": receiver,
        "value": to_hex_wei(value),
        "gas": hex(rng.randint(21000, 210000)),
        "gasPrice": hex(int(gas_price_gwei * 10**9)),
        "input": input_data,
    }


def generate_blocks(count: int = 240, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    start = datetime(2026, 5, 1, tzinfo=timezone.utc)
    first_block = 22_300_000
    blocks = []
    for i in range(count):
        block_number = first_block + i
        timestamp = start + timedelta(minutes=30 * i)
        tx_count = rng.randint(28, 90)
        blocks.append(
            {
                "number": hex(block_number),
                "hash": make_hash(f"block-{block_number}"),
                "timestamp": hex(int(timestamp.timestamp())),
                "transactions": [tx_for(block_number, j, rng) for j in range(tx_count)],
            }
        )
    return blocks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/sample/raw_blocks.jsonl")
    parser.add_argument("--count", type=int, default=240)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    blocks = generate_blocks(args.count, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for block in blocks:
            handle.write(json.dumps(block, separators=(",", ":")) + "\n")
    print(f"Wrote {len(blocks)} sample blocks to {out}")


if __name__ == "__main__":
    main()

