"""Lessons from the first run against real nodes (v0.4.1).

- Free plans limit how many blocks one eth_getLogs request may cover.
  One provider allowed 10 blocks and answered a 10,000-block request with an
  HTTP 400 error. The tool must shrink the range, not crash.
- A reply that comes back full may have been cut off. Split and ask again.
- Errors must never show the node URL, because the API key is part of it.
- Two equal payments in one transaction are two payments.
"""

import io
import json
import os
import sys
import urllib.error

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.chain import RpcError, RpcSource, TRANSFER_TOPIC, _error_kind  # noqa: E402
from wek.transfers import transfers_from_rpc  # noqa: E402

W = "0x" + "22" * 20
SECRET = "https://node.example/v2/SECRET-KEY-123"


def _padded(addr):
    return "0x" + "0" * 24 + addr.lower().replace("0x", "")


class RangeLimitedRpc(RpcSource):
    """Allows at most `limit` blocks per eth_getLogs; one transfer in at every 25th block."""

    def __init__(self, limit=10, cap=None):
        super().__init__(SECRET)
        self.limit, self.cap, self.getlogs = limit, cap, 0

    def _call(self, method, params):
        if method == "eth_call":
            return hex(6)
        if method == "eth_getLogs":
            self.getlogs += 1
            q = params[0]
            a, b = int(q["fromBlock"], 16), int(q["toBlock"], 16)
            if b - a + 1 > self.limit:
                self._fail(method, -32600, "Under the Free tier plan, you can make eth_getLogs requests "
                                           "with up to a 10 block range.")
            if q["topics"][1] is not None:
                return []
            hits = [{"blockNumber": hex(n), "blockTimestamp": hex(1_700_000_000 + n), "logIndex": "0x0",
                     "transactionHash": f"0x{n:064x}", "data": hex(1_000_000),
                     "topics": [TRANSFER_TOPIC, _padded("0x" + "11" * 20), q["topics"][2]]}
                    for n in range(a, b + 1) if n % 25 == 0]
            if self.cap is not None:
                return hits[: self.cap]   # a provider that silently cuts replies off
            return hits
        if method == "eth_getBlockByNumber":
            raise AssertionError("blockTimestamp was in the log; no extra call needed")
        raise AssertionError(method)


def test_range_limit_shrinks_instead_of_crashing():
    rpc = RangeLimitedRpc(limit=10)
    t = transfers_from_rpc(rpc, W, 0, 999, chunk=10_000)
    assert len(t) == 40                     # blocks 0, 25, ..., 975
    assert rpc.smallest_chunk is not None and rpc.smallest_chunk <= 10


def test_full_reply_is_split_not_trusted():
    # Each reply is cut off at 3 entries. With max_results=3 a full reply is split again.
    rpc = RangeLimitedRpc(limit=10_000, cap=3)
    logs = rpc.token_logs("0xtoken", W, 0, 999, chunk=1000, max_results=3)
    assert len([x for x in logs]) == 40


def test_two_equal_payments_in_one_transaction_are_both_kept():
    class TwoInOneTx(RangeLimitedRpc):
        def _call(self, method, params):
            if method == "eth_getLogs":
                q = params[0]
                if q["topics"][1] is not None:
                    return []
                base = {"blockNumber": "0x5", "blockTimestamp": hex(1_700_000_005), "transactionHash": "0xaa",
                        "data": hex(1_000_000), "topics": [TRANSFER_TOPIC, _padded("0x" + "11" * 20),
                                                           q["topics"][2]]}
                return [{**base, "logIndex": "0x1"}, {**base, "logIndex": "0x2"}]
            return super()._call(method, params)

    t = transfers_from_rpc(TwoInOneTx(), W, 0, 9, chunk=10)
    assert len(t) == 2


def test_self_transfer_counted_once():
    class SelfTransfer(RangeLimitedRpc):
        def _call(self, method, params):
            if method == "eth_getLogs":
                pad = _padded(W)
                return [{"blockNumber": "0x5", "blockTimestamp": hex(1_700_000_005), "transactionHash": "0xbb",
                         "logIndex": "0x3", "data": hex(1_000_000), "topics": [TRANSFER_TOPIC, pad, pad]}]
            return super()._call(method, params)

    assert len(transfers_from_rpc(SelfTransfer(), W, 0, 9, chunk=10)) == 1


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_http_error_message_hides_the_key(monkeypatch):
    def fake_urlopen(req, timeout):
        body = json.dumps({"error": {"code": -32000, "message": "header not found"}}).encode()
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(body))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    rpc = RpcSource(SECRET)
    with pytest.raises(RpcError) as e:
        rpc.latest_block()
    assert "header not found" in str(e.value)
    assert "SECRET" not in str(e.value) and "node.example" in str(e.value)


def test_rate_limit_is_retried(monkeypatch):
    replies = [urllib.error.HTTPError(SECRET, 429, "Too Many Requests", {}, io.BytesIO(b"")),
               _Resp(json.dumps({"jsonrpc": "2.0", "id": 1, "result": "0x10"}).encode())]

    def fake_urlopen(req, timeout):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    rpc = RpcSource(SECRET)
    waits = []
    rpc._sleep = waits.append
    assert rpc.latest_block() == 16 and waits == [1.0]


def test_error_wording_is_sorted():
    assert _error_kind(-32600, "you can make eth_getLogs requests with up to a 10 block range") == "range"
    assert _error_kind(-32005, "query returned more than 10000 results") == "range"
    assert _error_kind(429, "") == "rate"
    assert _error_kind(-32000, "block number out of range") == "other"
