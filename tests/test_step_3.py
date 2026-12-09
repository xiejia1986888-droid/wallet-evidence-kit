import os
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.balance import period_end_timestamp, read_balances  # noqa: E402
from wek.chain import BALANCE_OF, FixtureSource, RpcSource, find_block_at, safe_label  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "examples", "fixture_chain.json")
W1 = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f"


def test_cutoff_utc():
    ts = period_end_timestamp("2026-12-31", "UTC")
    assert datetime.fromtimestamp(ts, timezone.utc).isoformat() == "2026-12-31T23:59:59+00:00"


def test_cutoff_cayman_is_five_hours_later_in_utc():
    ts = period_end_timestamp("2026-12-31", "America/Cayman")
    assert datetime.fromtimestamp(ts, timezone.utc).isoformat() == "2027-01-01T04:59:59+00:00"


def test_fixture_uses_last_block_before_cutoff_and_ignores_later_deposit():
    src = FixtureSource(FIXTURE)
    blk, lines = read_balances(src, [W1], "2026-12-31", "UTC", tokens=("USDC",))
    usdc = [ln for ln in lines if ln.asset == "USDC"][0]
    assert blk["timestamp"] <= period_end_timestamp("2026-12-31")
    assert usdc.balance == "250000"          # not 1,250,000
    assert [ln.asset for ln in lines] == ["ETH", "USDC"]


def test_no_block_before_cutoff_raises():
    with pytest.raises(ValueError):
        read_balances(FixtureSource(FIXTURE), [W1], "2020-01-01")


class FakeRpc(RpcSource):
    """A pretend node: block n has timestamp 1000 + 12n; balance is 7 ETH from block 50."""

    def __init__(self):
        super().__init__("https://node.example/v3/SECRETKEY?apikey=x")
        self.calls = []

    def _call(self, method, params):
        self.calls.append((method, params))
        if method == "eth_blockNumber":
            return hex(100)
        if method == "eth_getBlockByNumber":
            n = int(params[0], 16)
            return {"number": hex(n), "hash": "0x" + f"{n:064x}", "timestamp": hex(1000 + 12 * n)}
        if method == "eth_getBalance":
            return hex(7 * 10**18 if int(params[1], 16) >= 50 else 0)
        if method == "eth_call":
            data = params[0]["data"]
            return hex(6) if data == "0x313ce567" else hex(123_450_000)
        raise AssertionError(method)


def test_rpc_binary_search_finds_last_block_at_or_before():
    rpc = FakeRpc()
    assert find_block_at(rpc, 1000 + 12 * 60)["number"] == 60      # exactly on a block
    assert find_block_at(rpc, 1000 + 12 * 60 + 5)["number"] == 60  # between blocks


def test_rpc_balance_call_shapes():
    rpc = FakeRpc()
    assert rpc.eth_balance(W1, 60) == 7 * 10**18
    assert rpc.token_balance("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", W1, 60) == 123_450_000
    method, params = rpc.calls[-1]
    assert method == "eth_call"
    assert params[0]["data"] == BALANCE_OF + W1.lower()[2:].rjust(64, "0")
    assert params[1] == hex(60)


def test_source_label_hides_api_key():
    assert safe_label("https://node.example/v3/SECRETKEY?apikey=x") == "https://node.example"
    assert "SECRET" not in FakeRpc().label
