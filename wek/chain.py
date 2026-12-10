"""Where on-chain data comes from.

Two sources share the same small interface:

- RpcSource talks to any Ethereum JSON-RPC endpoint. Reading a balance at an
  old block needs a node that keeps history (an "archive" node).
- FixtureSource reads a JSON file. It is used by the demo and the tests, so
  they run without internet.
"""

import json
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

BALANCE_OF = "0x70a08231"  # balanceOf(address)
DECIMALS = "0x313ce567"    # decimals()
# keccak("Transfer(address,address,uint256)"), the event every standard token emits
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def safe_label(url):
    """Show where data came from without leaking an API key in the path or query."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.hostname}"


class RpcError(RuntimeError):
    """A node refused or failed a request. The message never contains the URL or key."""


class RangeTooLarge(RpcError):
    """The provider will not search this many blocks (or return this many results) at once."""


def _error_kind(code, message):
    """Sort a provider's error into 'range', 'rate' or 'other' by its wording.

    Providers word these differently, so we look for common phrases:
    'block range', 'query returned more than 10000 results', 'too many requests'.
    """
    m = (message or "").lower()
    if "out of range" in m:   # e.g. a block that does not exist yet
        return "other"
    if "range" in m or ("more than" in m and "result" in m) or "too many results" in m \
            or "response size" in m:
        return "range"
    if code == 429 or "rate limit" in m or "too many requests" in m or "rate-limit" in m:
        return "rate"
    return "other"


class RpcSource:
    def __init__(self, url, timeout=30, retries=3, backoff=1.0):
        self.url = url
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self.label = f"JSON-RPC {safe_label(url)}"
        self._id = 0
        self._sleep = time.sleep
        self.smallest_chunk = None   # set by token_logs if the provider made us shrink the range

    def _clean(self, text):
        return str(text).replace(self.url, self.label)

    def _fail(self, method, code, message):
        text = f"{method} failed at {self.label}: {self._clean(message)}"
        if _error_kind(code, message) == "range":
            raise RangeTooLarge(text)
        raise RpcError(text)

    def _call(self, method, params):
        """One JSON-RPC request. Busy or rate-limited nodes are retried a few times."""
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}).encode()
        for attempt in range(self.retries + 1):
            wait = self.backoff * 2 ** attempt
            req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read())
            except urllib.error.HTTPError as e:
                try:
                    err = json.loads(e.read()).get("error") or {}
                    message = err.get("message", "") if isinstance(err, dict) else str(err)
                except Exception:   # body is not JSON
                    message = ""
                message = message or f"HTTP {e.code}"
                kind = _error_kind(e.code, message)
                if (kind == "rate" or e.code >= 500) and attempt < self.retries:
                    self._sleep(wait)
                    continue
                self._fail(method, e.code, message)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt < self.retries:
                    self._sleep(wait)
                    continue
                reason = getattr(e, "reason", e)
                raise RpcError(f"{method}: could not reach {self.label} ({self._clean(reason)})") from None
            err = data.get("error")
            if err:
                code = err.get("code") if isinstance(err, dict) else None
                message = err.get("message", str(err)) if isinstance(err, dict) else str(err)
                if _error_kind(code, message) == "rate" and attempt < self.retries:
                    self._sleep(wait)
                    continue
                self._fail(method, code, message)
            return data["result"]
        raise RpcError(f"{method} failed at {self.label}: gave up after {self.retries} retries")

    def latest_block(self):
        return int(self._call("eth_blockNumber", []), 16)

    def block(self, number):
        b = self._call("eth_getBlockByNumber", [hex(number), False])
        return {"number": int(b["number"], 16), "hash": b["hash"], "timestamp": int(b["timestamp"], 16)}

    def eth_balance(self, wallet, number):
        return int(self._call("eth_getBalance", [wallet, hex(number)]), 16)

    def token_balance(self, token, wallet, number):
        data = BALANCE_OF + wallet.lower().replace("0x", "").rjust(64, "0")
        return int(self._call("eth_call", [{"to": token, "data": data}, hex(number)]), 16)

    def token_decimals(self, token, number):
        return int(self._call("eth_call", [{"to": token, "data": DECIMALS}, hex(number)]), 16)

    def token_logs(self, token, wallet, from_block, to_block, chunk=10_000, max_results=10_000):
        """Token Transfer events into or out of `wallet`, read in chunks.

        Providers limit how many blocks one request may cover (some free plans
        allow only 10), and some cut a reply off at a fixed number of results.
        We start with `chunk` blocks. If the provider refuses the range, or a
        reply comes back full (`max_results` entries, so it may be cut off),
        we halve the range and ask again, so nothing is silently left out.
        Returns raw log entries.
        """
        padded = "0x" + wallet.lower().replace("0x", "").rjust(64, "0")
        logs = []
        start, size = from_block, max(1, chunk)
        while start <= to_block:
            end = min(start + size - 1, to_block)
            part = []
            try:
                for topics in ([TRANSFER_TOPIC, padded], [TRANSFER_TOPIC, None, padded]):
                    got = self._call("eth_getLogs", [{"address": token, "fromBlock": hex(start),
                                                      "toBlock": hex(end), "topics": topics}])
                    if len(got) >= max_results:
                        raise RangeTooLarge(f"reply has {len(got)} entries and may be cut off")
                    part += got
            except RangeTooLarge:
                if end == start:
                    raise RpcError(f"eth_getLogs at {self.label}: block {start} alone has too many "
                                   f"results to read safely") from None
                size = max(1, (end - start + 1) // 2)
                self.smallest_chunk = size
                continue
            logs += part
            start = end + 1
        return logs


class FixtureSource:
    """A pretend chain stored in JSON (see examples/fixture_chain.json)."""

    def __init__(self, path_or_dict):
        if isinstance(path_or_dict, dict):
            d, path = path_or_dict, "in memory"
        else:
            path = path_or_dict
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        self.label = f"Fixture file {d.get('name', path)}"
        self.transfers = d.get("transfers", [])   # full-year transfers, see wek/transfers.py
        self.blocks = sorted(d["blocks"], key=lambda b: b["number"])
        self.balances = d["balances"]          # {block: {wallet: {"ETH": wei, token: units}}}
        self.decimals = d.get("decimals", {})  # {token: decimals}

    def latest_block(self):
        return self.blocks[-1]["number"]

    def block(self, number):
        for b in self.blocks:
            if b["number"] == number:
                return dict(b)
        raise KeyError(f"block {number} not in fixture")

    def _at(self, wallet, number):
        known = [int(n) for n in self.balances if int(n) <= number]
        if not known:
            return {}
        return self.balances[str(max(known))].get(wallet.lower(), {})

    def eth_balance(self, wallet, number):
        return int(self._at(wallet, number).get("ETH", 0))

    def token_balance(self, token, wallet, number):
        return int(self._at(wallet, number).get(token.lower(), 0))

    def token_decimals(self, token, number):
        return int(self.decimals[token.lower()])


def find_block_at(source, ts, low=0, high=None):
    """Return the last block whose timestamp is at or before ts (binary search).

    Block numbers in a fixture may not start at 0, so we search by list
    position when the source has one, and by number for a live node.
    """
    if isinstance(source, FixtureSource):
        candidates = [b for b in source.blocks if b["timestamp"] <= ts]
        if not candidates:
            raise ValueError("no block at or before the period end")
        return dict(candidates[-1])

    high = source.latest_block() if high is None else high
    if source.block(low)["timestamp"] > ts:
        raise ValueError("no block at or before the period end")
    if source.block(high)["timestamp"] <= ts:
        raise ValueError("the chain has not reached the period end yet")
    while high - low > 1:
        mid = (low + high) // 2
        if source.block(mid)["timestamp"] <= ts:
            low = mid
        else:
            high = mid
    return source.block(low)
