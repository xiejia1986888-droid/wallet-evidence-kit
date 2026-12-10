"""Step 4b+: does the list of transfers explain the whole change in balance?

Step 4b matches every transfer in the list to the books. But that only helps
if the list itself is complete. A transfer missing from the list can never be
flagged as missing from the books.

The check is simple arithmetic, done on chain data the auditor reads directly:

    balance at the start of the period
  + money in during the period (from the list)
  - money out during the period (from the list)
  - ETH fees paid (from the list, where given)
  = expected balance at the end of the period

If the expected balance equals the balance read from the chain at the
cut-off block, nothing is missing. If not, something moved that the list does
not show.

Where a difference usually comes from:
- tokens: a transfer left out of the list, or an unusual token (one that
  charges a fee on each transfer, or changes balances on its own);
- ETH: fees not in the list, ETH sent by a contract ("internal
  transactions"), staking rewards, or a transfer left out.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from eth_utils import to_checksum_address

from .balance import _fmt, balances_at_block, period_end_timestamp
from .chain import find_block_at
from .transfers import moves_for_wallet


@dataclass
class RollLine:
    wallet: str
    asset: str
    opening: str
    money_in: str
    money_out: str
    fees: str
    expected_closing: str
    closing: str
    difference: str
    opening_block: int
    closing_block: int
    status: str
    note: str

    def to_dict(self):
        return asdict(self)


def opening_cutoff(period_start, tz="UTC"):
    """The moment before the period starts: 23:59:59 on the day before, local time."""
    day_before = datetime.strptime(period_start, "%Y-%m-%d") - timedelta(days=1)
    return day_before.strftime("%Y-%m-%d"), period_end_timestamp(day_before.strftime("%Y-%m-%d"), tz)


def _note(asset, diff):
    if diff == 0:
        return "The list explains the whole change in balance."
    more = diff > 0
    if asset == "ETH":
        if more:
            return ("The chain holds more ETH than the list explains. Look for ETH sent by contracts "
                    "(internal transactions), staking rewards, or transfers missing from the export.")
        return ("The chain holds less ETH than the list explains. Fees missing from the export are the usual "
                "reason. Otherwise a transfer out is missing.")
    if more:
        return "More arrived than the list shows. A transfer in is missing from the list."
    return ("Less is left than the list explains. A transfer out is missing, or the token takes a fee or "
            "changes balances on its own.")


def fees_paid(transfers, wallet, period_start, period_end, tz="UTC"):
    """ETH fees paid by the wallet, counted once per transaction it sent."""
    zone = ZoneInfo(tz)
    start = datetime.strptime(period_start, "%Y-%m-%d").replace(tzinfo=zone)
    end = datetime.strptime(period_end, "%Y-%m-%d").replace(hour=23, minute=59, second=59, tzinfo=zone)
    by_tx = {}
    for t in transfers:
        if t.sender != wallet or not t.fee:
            continue
        when = datetime.fromisoformat(t.time)
        if when.tzinfo is None:
            when = when.replace(tzinfo=ZoneInfo("UTC"))
        if start <= when <= end:
            by_tx[t.tx_hash] = max(by_tx.get(t.tx_hash, Decimal(0)), Decimal(t.fee))
    return sum(by_tx.values(), Decimal(0)), len(by_tx)


def rollforward(source, wallets, transfers, period_start, period_end, tz="UTC", tokens=("USDC",),
                token_map=None):
    """One RollLine per wallet and asset (ETH plus each token).

    Opening and closing balances are read from `source` (the chain).
    Money in and out come from `transfers` (the list being tested).
    """
    open_day, open_ts = opening_cutoff(period_start, tz)
    open_blk = find_block_at(source, open_ts)
    close_blk = find_block_at(source, period_end_timestamp(period_end, tz))
    opening = balances_at_block(source, wallets, open_blk, tokens, token_map, f"{open_day} 23:59:59 {tz}")
    closing = balances_at_block(source, wallets, close_blk, tokens, token_map, f"{period_end} 23:59:59 {tz}")
    close_by_key = {(c.wallet, c.asset): c for c in closing}

    has_eth = any(t.asset == "ETH" for t in transfers)
    out = []
    for o in opening:
        w = to_checksum_address(o.wallet)
        moves = [m for m in moves_for_wallet(transfers, w, period_start, period_end, tz) if m.asset == o.asset]
        money_in = sum((Decimal(m.amount) for m in moves if m.direction == "in"), Decimal(0))
        money_out = sum((Decimal(m.amount) for m in moves if m.direction == "out"), Decimal(0))
        fees, fee_txs = (fees_paid(transfers, w, period_start, period_end, tz) if o.asset == "ETH"
                         else (Decimal(0), 0))
        expected = Decimal(o.balance) + money_in - money_out - fees
        actual = Decimal(close_by_key[(o.wallet, o.asset)].balance)
        diff = actual - expected
        note = _note(o.asset, diff)
        sent_anything = any(m.direction == "out" for m in moves_for_wallet(transfers, w, period_start,
                                                                            period_end, tz))
        if o.asset == "ETH" and diff < 0 and fee_txs == 0 and sent_anything:
            note += " The list gives no fees, so ETH spent on fees shows up here as a difference."
        status = "Rolls forward" if diff == 0 else "Does not roll forward"
        if o.asset == "ETH" and not has_eth and diff != 0:
            status = "Not tested"
            note = ("The list has no ETH transfers at all, so ETH cannot be rolled forward. Add the wallet's "
                    "ETH history exported from a block explorer.")
        out.append(RollLine(w, o.asset, _fmt(Decimal(o.balance)), _fmt(money_in), _fmt(money_out), _fmt(fees),
                            _fmt(expected), _fmt(actual), _fmt(diff), open_blk["number"], close_blk["number"],
                            status, note))
    return open_blk, close_blk, out
