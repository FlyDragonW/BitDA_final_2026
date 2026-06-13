"""Minimal Ethereum JSON-RPC client used by the ingestion pipeline."""

from __future__ import annotations

import json
import itertools
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class JsonRpcError(RuntimeError):
    """Raised when a JSON-RPC endpoint returns an error response."""


@dataclass
class EthereumRPC:
    url: str
    timeout: int = 30

    _ids = itertools.count(1)

    def call(self, method: str, params: list[Any] | None = None) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": method,
            "params": params or [],
        }
        request = Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            raise JsonRpcError(f"RPC request failed for {method}: {exc}") from exc

        if "error" in data:
            raise JsonRpcError(f"RPC error for {method}: {data['error']}")
        return data.get("result")

    def latest_block_number(self) -> int:
        return hex_to_int(self.call("eth_blockNumber"))

    def block_by_number(self, number: int, full_transactions: bool = True) -> dict[str, Any]:
        block = self.call("eth_getBlockByNumber", [hex(number), full_transactions])
        if not block:
            raise JsonRpcError(f"Block {number} was not found")
        return block


def hex_to_int(value: str | None) -> int | None:
    if value in (None, ""):
        return None
    return int(value, 16)


def wei_to_eth(value: str | int | None) -> float:
    if value is None:
        return 0.0
    if isinstance(value, str):
        value = hex_to_int(value) or 0
    return value / 10**18


def wei_to_gwei(value: str | int | None) -> float:
    if value is None:
        return 0.0
    if isinstance(value, str):
        value = hex_to_int(value) or 0
    return value / 10**9

