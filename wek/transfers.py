"""The year's on-chain transfers for each wallet.

Step 4b and the link checks need every transfer into and out of a wallet
during the period, not just the closing balance. A wallet borrowed for the
audit can show the right balance on the right day; its history usually
cannot be made to match the books.

Where the transfers come from:

- Tokens (USDC and so on): read straight from the chain. Every standard token
  emits a "Transfer" event, which any JSON-RPC node can search
  (`transfers_from_rpc`).
- ETH itself: a plain JSON-RPC node has no search for these. Export the
  wallet's history from a block explorer as CSV and load it with
  `load_transfers_csv`. Record which explorer and when, as with any
  third-party report, and spot-check a few lines against the chain.
- Fixture file: the demo and tests use a made-up list.

Every transfer is turned into the same shape:
  tx_hash, block, time (UTC, ISO), asset, from, to, amount (decimal text)
"""

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from eth_utils import to_checksum_address

from .balance import TOKENS, _fmt


@dataclass
class Transfer:
    tx_hash: str
    block: int
    time: str
    asset: str
    sender: str
    receiver: str
    amount: str
    source: str
    fee: str = ""   # ETH fee paid by the sender for the whole transaction, if the export gives it

    def to_dict(self):
        return asdict(self)


@dataclass
class WalletMove:
    """A transfer seen from one wallet: money in or money out."""
    wallet: str
    direction: str          # "in" or "out"
    counterparty: str
    tx_hash: str
    block: int
    time: str
    asset: str
    amount: str
    source: str

    def to_dict(self):
        return asdict(self)


def _addr(a):
    return to_checksum_address(a) if a else ""


def _from_row(r, source):
    fee = (r.get("fee") or "").strip()
    return Transfer(r["tx_hash"].lower(), int(r.get("block") or 0), r["time"], r["asset"].upper(),
                    _addr(r["from"]), _addr(r["to"]), _fmt(Decimal(str(r["amount"]))), source,
                    _fmt(Decimal(fee)) if fee else "")


def load_transfers_csv(path, source_label):
    """Load an exported transfer list.

    Columns: tx_hash, block, time, asset, from, to, amount, and optionally fee
    (the ETH fee the sender paid for that transaction).
    """
    with open(path, newline="", encoding="utf-8") as f:
        return [_from_row(r, source_label) for r in csv.DictReader(f)]


def transfers_from_fixture(fixture):
    return [_from_row(r, fixture.label) for r in fixture.transfers]


def transfers_from_rpc(rpc, wallet, from_block, to_block, tokens=("USDC",), token_map=None, chunk=10_000):
    """Token transfers for one wallet, found through Transfer events."""
    token_map = {**TOKENS, **(token_map or {})}
    out, times, seen = [], {}, set()
    for sym in tokens:
        addr = token_map[sym]
        dec = rpc.token_decimals(addr, to_block)
        for log in rpc.token_logs(addr, wallet, from_block, to_block, chunk):
            # A transfer to oneself shows up in both searches (as sender and as
            # receiver). Each event has its own place in its transaction (logIndex),
            # so two equal payments in one transaction are both kept.
            tx = log["transactionHash"].lower()
            if "logIndex" in log:
                key = (tx, int(log["logIndex"], 16))
            else:   # older nodes may omit logIndex
                key = (tx, log["topics"][1], log["topics"][2], log["data"])
            if key in seen:
                continue
            seen.add(key)
            n = int(log["blockNumber"], 16)
            if n not in times:
                # most providers send the block time with each event; ask only if not
                ts = log.get("blockTimestamp")
                ts = int(ts, 16) if ts else rpc.block(n)["timestamp"]
                times[n] = datetime.fromtimestamp(ts, timezone.utc).isoformat()
            out.append(Transfer(
                tx, n, times[n], sym,
                _addr("0x" + log["topics"][1][-40:]), _addr("0x" + log["topics"][2][-40:]),
                _fmt(Decimal(int(log["data"], 16)) / Decimal(10) ** dec),
                rpc.label,
            ))
    return out


def period_bounds_utc(period_start, period_end, tz="UTC"):
    """Start of the first day and end of the last day of the period, in the entity's time zone."""
    zone = ZoneInfo(tz)
    start = datetime.strptime(period_start, "%Y-%m-%d").replace(tzinfo=zone)
    end = datetime.strptime(period_end, "%Y-%m-%d").replace(hour=23, minute=59, second=59, tzinfo=zone)
    return start, end


def moves_for_wallet(transfers, wallet, period_start, period_end, tz="UTC"):
    """Turn transfers into money in / money out for one wallet, inside the period only."""
    wallet = _addr(wallet)
    start, end = period_bounds_utc(period_start, period_end, tz)
    moves = []
    for t in transfers:
        when = datetime.fromisoformat(t.time)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if not (start <= when <= end):
            continue
        if t.receiver == wallet:
            moves.append(WalletMove(wallet, "in", t.sender, t.tx_hash, t.block, t.time, t.asset, t.amount,
                                    t.source))
        if t.sender == wallet:
            moves.append(WalletMove(wallet, "out", t.receiver, t.tx_hash, t.block, t.time, t.asset, t.amount,
                                    t.source))
    return sorted(moves, key=lambda m: (m.time, m.tx_hash, m.direction))
