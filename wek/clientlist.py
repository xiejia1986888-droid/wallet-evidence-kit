"""Step 4b-: test the client's own transfer list against the chain.

Clients often hand over a list of transfers exported from their accounting
software or a block explorer. It is information produced by the entity: before
anyone relies on it, it has to be tested for completeness and accuracy.

This module does that in two parts.

1. Checks on the file itself (`check_client_file`): does it cover the whole
   period and every listed wallet, are there duplicate lines, how many lines
   have no transaction hash?
2. A line-by-line comparison with the auditor's own list read from the chain
   (`compare_lists`). Each wallet's money in and money out is grouped by
   transaction and asset, then sorted into:

   - Matched
   - Missing from client list      (on chain, not in the client's file)
   - Not found on chain            (in the client's file, not on chain)
   - Amount differs
   - Counterparty differs
   - Merged or split lines         (same total, different number of lines)
   - Time differs                  (whole hours usually means a time-zone setting)

Every accounting tool names its columns differently, so the loader takes a
column map, e.g. "tx_hash=Txhash,time=Date (UTC),amount=Value".
"""

import csv
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from eth_utils import to_checksum_address

from .balance import _fmt
from .transfers import Transfer, moves_for_wallet, period_bounds_utc

FIELDS = ("tx_hash", "time", "asset", "from", "to", "amount")
OPTIONAL = ("block", "fee")

MATCHED = "Matched"
MISSING = "Missing from client list"
NOT_ON_CHAIN = "Not found on chain"
AMOUNT = "Amount differs"
COUNTERPARTY = "Counterparty differs"
MERGED = "Merged or split lines"
TIME = "Time differs"
ORDER = [NOT_ON_CHAIN, MISSING, AMOUNT, COUNTERPARTY, MERGED, TIME, MATCHED]


def parse_map(text):
    """'tx_hash=Txhash,time=Date' -> {'tx_hash': 'Txhash', 'time': 'Date'}"""
    out = {}
    for part in (text or "").split(","):
        if part.strip():
            ours, _, theirs = part.partition("=")
            out[ours.strip()] = theirs.strip()
    return out


def _time(text, client_tz):
    """Read a time in the common export formats. Times with no zone are read in `client_tz`."""
    s = text.strip()
    if s.isdigit():   # Unix seconds
        return datetime.fromtimestamp(int(s), timezone.utc)
    s = s.replace("Z", "+00:00").replace("/", "-")
    for fmt in (None, "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M:%S", "%m-%d-%Y %H:%M:%S"):
        try:
            t = datetime.fromisoformat(s) if fmt is None else datetime.strptime(s, fmt)
            break
        except ValueError:
            continue
    else:
        raise ValueError(f"cannot read the time {text!r}")
    if t.tzinfo is None:
        t = t.replace(tzinfo=ZoneInfo(client_tz))
    return t.astimezone(timezone.utc)


def _amount(text):
    try:
        return Decimal(text.replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"cannot read the amount {text!r}") from None


def load_client_list(path, column_map=None, client_tz="UTC", asset_map=None, label=None):
    """Read the client's export into Transfer objects (times in UTC)."""
    cmap = {f: f for f in FIELDS + OPTIONAL}
    cmap.update(column_map or {})
    amap = {k.upper(): v.upper() for k, v in (asset_map or {}).items()}
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [f"{ours} (column '{cmap[ours]}')" for ours in FIELDS if cmap[ours] not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"the client file has no column for: {', '.join(missing)}. "
                             f"Its columns are: {', '.join(reader.fieldnames or [])}. Use --map.")
        for r in reader:
            asset = r[cmap["asset"]].strip().upper()
            fee = (r.get(cmap["fee"]) or "").strip()
            out.append(Transfer(
                (r[cmap["tx_hash"]] or "").strip().lower(),
                int(r.get(cmap["block"]) or 0),
                _time(r[cmap["time"]], client_tz).isoformat(),
                amap.get(asset, asset),
                to_checksum_address(r[cmap["from"]].strip()) if r[cmap["from"]].strip() else "",
                to_checksum_address(r[cmap["to"]].strip()) if r[cmap["to"]].strip() else "",
                _fmt(_amount(r[cmap["amount"]])),
                label or f"Client file {path}",
                _fmt(_amount(fee)) if fee else "",
            ))
    return out


@dataclass
class FileCheck:
    lines: int
    first_time: str
    last_time: str
    covers_period: bool
    wallets_without_lines: list
    duplicate_lines: int
    lines_without_hash: int
    notes: list

    def to_dict(self):
        return asdict(self)


def check_client_file(client, wallets, period_start, period_end, tz="UTC", chain=None):
    """Simple tests on the client's file before comparing it with the chain.

    If the auditor's own chain list is given, the file's first and last lines
    are compared with it: a file that starts later or stops earlier than the
    chain was probably cut short by a date range or a row limit.
    """
    wallets = [to_checksum_address(w) for w in wallets]

    def in_period(lst):
        return sorted(m.time for w in wallets for m in moves_for_wallet(lst, w, period_start, period_end, tz))

    times = in_period(client)
    notes = []
    if chain is not None:
        ref = in_period(chain)
        covers = True
        if ref and (not times or _hours_apart(times[0], ref[0]) > 24 and times[0] > ref[0]):
            covers = False
            notes.append(f"The client's file starts later than the chain ({times[0] if times else 'no lines'} "
                         f"vs {ref[0]}). Ask how it was exported (date range, row limit).")
        if ref and (not times or _hours_apart(times[-1], ref[-1]) > 24 and times[-1] < ref[-1]):
            covers = False
            notes.append(f"The client's file stops earlier than the chain ({times[-1] if times else 'no lines'} "
                         f"vs {ref[-1]}). Ask how it was exported (date range, row limit).")
    else:
        start, end = period_bounds_utc(period_start, period_end, tz)
        first = datetime.fromisoformat(times[0]) if times else None
        last = datetime.fromisoformat(times[-1]) if times else None
        covers = bool(first and last and (first - start).days <= 31 and (end - last).days <= 31)
        if not covers:
            notes.append("The file may not cover the whole period: no lines in its first or last month. "
                         "Ask how it was exported (date range, row limit).")
    seen, dups = set(), 0
    for t in client:
        key = (t.tx_hash, t.asset, t.sender, t.receiver, t.amount, t.time)
        dups += key in seen
        seen.add(key)
    no_lines = [w for w in wallets if not any(w in (t.sender, t.receiver) for t in client)]
    no_hash = sum(1 for t in client if not t.tx_hash)
    if no_lines:
        notes.append(f"{len(no_lines)} listed wallet(s) have no lines at all. Were they left out of the export?")
    if dups:
        notes.append(f"{dups} line(s) appear twice. Check whether the export repeats lines.")
    if no_hash:
        notes.append(f"{no_hash} line(s) have no transaction hash and can only be matched loosely.")
    return FileCheck(len(client), times[0] if times else "", times[-1] if times else "", covers, no_lines, dups,
                     no_hash, notes)


@dataclass
class ListMatch:
    status: str
    wallet: str
    asset: str
    direction: str
    tx_hash: str
    chain_amount: str
    client_amount: str
    chain_counterparty: str
    client_counterparty: str
    chain_time: str
    client_time: str
    chain_lines: int
    client_lines: int
    note: str

    def to_dict(self):
        return asdict(self)


def _group(moves):
    g = defaultdict(list)
    for m in moves:
        g[(m.wallet, m.tx_hash, m.asset, m.direction)].append(m)
    return g


def _hours_apart(a, b):
    d = abs((datetime.fromisoformat(a) - datetime.fromisoformat(b)).total_seconds())
    return d / 3600


def compare_lists(chain, client, wallets, period_start, period_end, tz="UTC", time_tolerance_s=120,
                  window_days=3):
    """Compare the client's list with the auditor's list read from the chain."""
    results = []
    for w in [to_checksum_address(x) for x in wallets]:
        cm = moves_for_wallet(chain, w, period_start, period_end, tz)
        km = moves_for_wallet(client, w, period_start, period_end, tz)
        cg = _group(cm)
        kg = _group([m for m in km if m.tx_hash])
        loose = [m for m in km if not m.tx_hash]

        for key in sorted(set(cg) | set(kg)):
            c, k = cg.get(key, []), kg.get(key, [])
            wallet, tx, asset, direction = key
            c_amt = sum((Decimal(m.amount) for m in c), Decimal(0))
            k_amt = sum((Decimal(m.amount) for m in k), Decimal(0))
            c_cp = ";".join(sorted({m.counterparty for m in c}))
            k_cp = ";".join(sorted({m.counterparty for m in k}))
            c_time = c[0].time if c else ""
            k_time = k[0].time if k else ""
            note = ""
            if c and not k:
                status = MISSING
                note = "On chain but not in the client's file. Was it left out, or filtered out by the export?"
            elif k and not c:
                status = NOT_ON_CHAIN
                note = ("The client's file shows a transfer that is not on chain for this wallet. "
                        "Ask for support; it may be wrong or made up.")
            elif c_amt != k_amt:
                status = AMOUNT
                note = f"Chain {_fmt(c_amt)}, client {_fmt(k_amt)}."
            elif k_cp and c_cp != k_cp:   # a blank counterparty in the client's file is not a difference
                status = COUNTERPARTY
                note = "Same amount, different other party. Read the counterparty, not just the amount."
            elif len(c) != len(k):
                status = MERGED
                note = f"{len(c)} line(s) on chain, {len(k)} in the client's file. Same total."
            elif _hours_apart(c_time, k_time) * 3600 > time_tolerance_s:
                h = _hours_apart(c_time, k_time)
                status = TIME
                note = (f"{h:g} hour(s) apart: probably a time-zone setting in the export."
                        if abs(h - round(h)) < 0.01 else f"{h:.2f} hours apart.")
            else:
                status = MATCHED
            results.append(ListMatch(status, wallet, asset, direction, tx, _fmt(c_amt) if c else "",
                                     _fmt(k_amt) if k else "", c_cp, k_cp, c_time, k_time, len(c), len(k), note))

        # Client lines with no hash: match to a chain line that the client file missed, same amount, near in time
        open_missing = [r for r in results if r.wallet == w and r.status == MISSING]
        for m in loose:
            hit = next((r for r in open_missing if r.asset == m.asset and r.direction == m.direction
                        and Decimal(r.chain_amount) == Decimal(m.amount)
                        and _hours_apart(r.chain_time, m.time) <= 24 * window_days), None)
            if hit:
                open_missing.remove(hit)
                hit.status = MATCHED
                hit.client_amount, hit.client_counterparty, hit.client_time = m.amount, m.counterparty, m.time
                hit.client_lines = 1
                hit.note = "Matched on amount and date only (no hash in the client's file)."
            else:
                results.append(ListMatch(NOT_ON_CHAIN, w, m.asset, m.direction, "", "", m.amount, "",
                                         m.counterparty, "", m.time, 0, 1,
                                         "No hash, and no chain transfer with this amount near this date."))
    return sorted(results, key=lambda r: (ORDER.index(r.status), r.wallet, r.chain_time or r.client_time))


def summarise(results):
    counts = {}
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
    return {s: counts[s] for s in ORDER if s in counts}
