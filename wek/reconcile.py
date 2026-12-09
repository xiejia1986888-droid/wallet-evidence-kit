"""Step 4: does the chain agree with the books?

4a  Closing balances. Each wallet's on-chain balance at the cut-off block
    (step 3) is compared with the balance in the ledger.

4b  The whole year, transfer by transfer. Every on-chain transfer into or out
    of each wallet is matched to a ledger entry, and every ledger entry to a
    transfer. A borrowed wallet can show the right closing balance, but its
    year of history will not match the books. Unrecorded transfers that net to
    zero (money in and straight out) are also caught here, not in 4a.

Ledger files are plain CSV, so any accounting system can export them:

  balances:      wallet, asset, ledger_balance
  transactions:  date, wallet, asset, direction, amount, tx_hash, reference
                 (direction is "in" or "out"; tx_hash may be blank)
"""

import csv
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from eth_utils import to_checksum_address

from .balance import _fmt


# ---------- 4a closing balances ----------

@dataclass
class BalanceRecon:
    wallet: str
    asset: str
    on_chain: str
    ledger: str
    difference: str     # on chain minus ledger
    status: str

    def to_dict(self):
        return asdict(self)


def load_ledger_balances(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"wallet": to_checksum_address(r["wallet"]), "asset": r["asset"].upper(),
                 "ledger_balance": Decimal(r["ledger_balance"])} for r in csv.DictReader(f)]


def reconcile_balances(onchain_lines, ledger_rows, tolerance="0"):
    """Compare closing balances. onchain_lines are step 3 BalanceLines (or their dicts)."""
    tol = Decimal(tolerance)
    chain = {}
    for ln in onchain_lines:
        d = ln if isinstance(ln, dict) else ln.to_dict()
        chain[(to_checksum_address(d["wallet"]), d["asset"])] = Decimal(d["balance"])
    ledger = {(r["wallet"], r["asset"]): r["ledger_balance"] for r in ledger_rows}

    out = []
    for key in sorted(set(chain) | set(ledger)):
        c, g = chain.get(key), ledger.get(key)
        if c is None:
            status, diff = "In ledger, balance not read on chain", ""
        elif g is None:
            status, diff = "On chain, not in ledger" if c != 0 else "Agreed (zero, not in ledger)", _fmt(c)
        else:
            d = c - g
            status, diff = ("Agreed" if abs(d) <= tol else "Difference"), _fmt(d)
        out.append(BalanceRecon(key[0], key[1], "" if c is None else _fmt(c), "" if g is None else _fmt(g),
                                diff, status))
    return out


# ---------- 4b the year, transfer by transfer ----------

@dataclass
class TxMatch:
    status: str
    wallet: str
    asset: str
    direction: str
    on_chain_amount: str
    ledger_amount: str
    on_chain_time: str
    ledger_date: str
    tx_hash: str
    reference: str
    counterparty: str

    def to_dict(self):
        return asdict(self)


MATCHED_HASH = "Matched (tx hash)"
MATCHED_LOOSE = "Matched (amount and date; add tx hash to ledger)"
AMOUNT_DIFFERS = "Amount differs"
CHAIN_ONLY = "On chain, not in ledger"
LEDGER_ONLY = "In ledger, not found on chain"


def load_ledger_transactions(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = []
        for r in csv.DictReader(f):
            rows.append({
                "date": r["date"], "wallet": to_checksum_address(r["wallet"]), "asset": r["asset"].upper(),
                "direction": r["direction"].strip().lower(), "amount": Decimal(r["amount"]),
                "tx_hash": (r.get("tx_hash") or "").strip().lower(), "reference": r.get("reference", ""),
            })
        return rows


def _local_date(iso_time, tz):
    t = datetime.fromisoformat(iso_time)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(ZoneInfo(tz)).date()


def reconcile_transactions(moves, ledger_rows, tz="UTC", date_window_days=3):
    """Match on-chain moves (from wek.transfers.moves_for_wallet) to ledger entries.

    1. Ledger lines that carry a tx hash are matched on the hash.
    2. Lines without a hash are matched on wallet, asset, direction and exact
       amount, within `date_window_days` of the on-chain date (closest first).
    3. Whatever is left over is listed on its own side.
    """
    moves = [m if isinstance(m, dict) else m.to_dict() for m in moves]
    free = list(range(len(moves)))
    results = []

    def take(i):
        free.remove(i)
        return moves[i]

    def row(status, m=None, g=None):
        return TxMatch(
            status,
            (m or g)["wallet"], (m or g)["asset"], (m or g)["direction"],
            m["amount"] if m else "", _fmt(g["amount"]) if g else "",
            m["time"] if m else "", g["date"] if g else "",
            m["tx_hash"] if m else g["tx_hash"], g["reference"] if g else "",
            m["counterparty"] if m else "",
        )

    def same_kind(m, g):
        return (to_checksum_address(m["wallet"]) == g["wallet"] and m["asset"] == g["asset"]
                and m["direction"] == g["direction"])

    pending = []
    for g in ledger_rows:
        if not g["tx_hash"]:
            pending.append(g)
            continue
        hit = next((i for i in free if moves[i]["tx_hash"] == g["tx_hash"] and same_kind(moves[i], g)), None)
        if hit is None:
            results.append(row(LEDGER_ONLY, g=g))
            continue
        m = take(hit)
        results.append(row(MATCHED_HASH if Decimal(m["amount"]) == g["amount"] else AMOUNT_DIFFERS, m, g))

    for g in pending:
        gd = date.fromisoformat(g["date"])
        options = []
        for i in free:
            m = moves[i]
            if same_kind(m, g) and Decimal(m["amount"]) == g["amount"]:
                gap = abs((_local_date(m["time"], tz) - gd).days)
                if gap <= date_window_days:
                    options.append((gap, i))
        if options:
            results.append(row(MATCHED_LOOSE, take(min(options)[1]), g))
        else:
            results.append(row(LEDGER_ONLY, g=g))

    for i in list(free):
        results.append(row(CHAIN_ONLY, m=take(i)))

    order = {AMOUNT_DIFFERS: 0, CHAIN_ONLY: 1, LEDGER_ONLY: 2, MATCHED_LOOSE: 3, MATCHED_HASH: 4}
    return sorted(results, key=lambda r: (order[r.status], r.wallet, r.on_chain_time or r.ledger_date))


def summarise(matches):
    counts = {}
    for m in matches:
        counts[m.status] = counts.get(m.status, 0) + 1
    return counts
