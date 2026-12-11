"""Read CSV exports from a block explorer, and say what they leave out.

A node cannot list a wallet's ETH transfers, so ETH history often comes from a
block explorer's "CSV export". The first real test (December 2026, one very
busy public address) showed four problems with such files:

1. They are cut short with no warning. The export page gives at most 5,000
   lines per request; a month stopped on day 23, and a year timed out.
2. ETH comes in two tables. Normal transactions are one table; ETH sent by
   contracts ("internal transactions") is another. One table alone explained
   only 38% of a week's change in balance. Both together matched exactly.
3. Failed transactions still show an amount. Only a status column says so.
4. One transaction can hold many equal lines (150 lines of 32 ETH in one). They
   are all real and must all be kept.

This module reads both tables, drops failed lines (and lists them), keeps
every other line, and flags files that look cut short. The result is a list of
Transfer objects that the rollforward and the year match can use directly.
The rollforward against balances read from the chain is what finally shows
whether the files are complete.
"""

import csv
import gzip
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from eth_utils import to_checksum_address

from .balance import _fmt
from .transfers import Transfer

EXPORT_LIMITS = (5000, 10000)   # line limits seen on explorer export pages and APIs

NORMAL = "normal transactions"
INTERNAL = "internal transactions"


def _read(path):
    # Exports can have one more value per line than the header has; keep the named columns.
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        return header, [dict(zip(header, row)) for row in reader if row]


def detect_kind(header):
    cols = set(header)
    if {"Transaction Hash", "Value_IN(ETH)", "Value_OUT(ETH)"} <= cols:
        if "TxTo" in cols or "ParentTxFrom" in cols:
            return INTERNAL
        if "To" in cols and "From" in cols:
            return NORMAL
    return None


def is_explorer_export(path):
    try:
        header, _ = _read(path)
    except (OSError, StopIteration, UnicodeDecodeError):
        return False
    return detect_kind(header) is not None


def _failed(kind, r):
    status = (r.get("Status") or "").strip()
    err = (r.get("ErrCode") or "").strip()
    if err:
        return err
    if kind == NORMAL:
        return status or ""          # blank means success; failures read like "Error(0)"
    return "" if status in ("", "0") else f"status {status}"   # internal: 0 = success, 1 = error


def _time(r):
    ts = (r.get("UnixTimestamp") or "").strip()
    if ts:
        return datetime.fromtimestamp(int(ts), timezone.utc).isoformat()
    return datetime.strptime(r["DateTime (UTC)"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).isoformat()


def _addr(a):
    a = (a or "").strip()
    return to_checksum_address(a) if a else ""


@dataclass
class ExplorerFile:
    path: str
    kind: str
    lines: int
    used: int
    first_time: str
    last_time: str
    failed: list = field(default_factory=list)   # [{time, tx_hash, amount, reason}]
    notes: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


def load_explorer_export(path, label=None):
    """Read one explorer CSV (normal or internal transactions). Returns (transfers, ExplorerFile)."""
    header, rows = _read(path)
    kind = detect_kind(header)
    if kind is None:
        raise ValueError(f"{path} does not look like a block explorer export of ETH transactions")
    label = label or f"Explorer export ({kind}) {path}"
    to_col = "TxTo" if kind == INTERNAL else "To"
    out, failed = [], []
    for r in rows:
        tx = r["Transaction Hash"].strip().lower()
        t = _time(r)
        v_in = Decimal(r.get("Value_IN(ETH)") or 0)
        v_out = Decimal(r.get("Value_OUT(ETH)") or 0)
        why = _failed(kind, r)
        if why:
            failed.append({"time": t, "tx_hash": tx, "amount": _fmt(v_in or v_out), "reason": why})
            continue
        fee = (r.get("TxnFee(ETH)") or "").strip() if kind == NORMAL else ""
        out.append(Transfer(tx, int(r.get("Blockno") or 0), t, "ETH", _addr(r.get("From")), _addr(r.get(to_col)),
                            _fmt(v_in if v_in else v_out), label, _fmt(Decimal(fee)) if fee else ""))
    times = sorted(r_.time for r_ in out) or [""]
    info = ExplorerFile(path, kind, len(rows), len(out), times[0], times[-1], failed)
    if len(rows) in EXPORT_LIMITS:
        info.notes.append(f"The file has exactly {len(rows):,} lines, a common export limit. It is probably cut "
                          "short: later lines may be missing.")
    if failed:
        total = sum((Decimal(f["amount"]) for f in failed), Decimal(0))
        info.notes.append(f"{len(failed)} failed line(s) left out. Together they show {_fmt(total)} ETH that never "
                          "moved.")
    return out, info


def coverage_notes(info, period_start, period_end):
    """Does the file reach the start and end of the period? (Times in UTC.)"""
    notes = []
    if not info.used:
        return [f"{info.path}: no usable lines."]
    first = datetime.fromisoformat(info.first_time).date().isoformat()
    last = datetime.fromisoformat(info.last_time).date().isoformat()
    if first > period_start:
        notes.append(f"{info.path} ({info.kind}) starts on {first}, after the period starts ({period_start}).")
    if last < period_end:
        notes.append(f"{info.path} ({info.kind}) ends on {last}, before the period ends ({period_end}).")
    return notes
