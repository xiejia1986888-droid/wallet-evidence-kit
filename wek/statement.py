"""Step 4c: a custodian's statement against the chain.

When a custodian holds the coins, the entity has no key to test. The evidence
becomes the custodian's statement (and a confirmation, and the custodian's
controls report). The statement is the custodian's own ledger. It is not the
chain. This module reads the statement and tests it against the chain:

1. Does the statement add up? Opening + deposits - withdrawals - fees - pending
   should equal its own closing balance.
2. Line by line, settled deposits and withdrawals are compared with the
   transfers read from the chain (the same comparison as step 4b-).
3. The closing balance on the statement is compared with the balance on the
   chain at the cut-off, and the difference is explained item by item:
   pending withdrawals the chain has not seen yet, fees charged on the
   statement but never paid on chain, lines missing or wrong.
   Whatever is left is unexplained. Every item found still needs follow-up:
   identifying a difference is not the same as accepting it.

If the address holds more than the statement explains, the custodian may pool
several clients in one address ("omnibus"). The chain shows the total, not the
entity's share; that part needs the custodian's records and its controls report.

Statement columns (rename with a column map):
    time, type, asset, amount, tx_hash, counterparty, status
`type` is one of: opening balance, closing balance, deposit, withdrawal, fee
(common synonyms are accepted). Amounts are positive. `status` is settled or
pending. `tx_hash` and `counterparty` may be blank.
"""

import csv
from dataclasses import asdict, dataclass, field
from decimal import Decimal

from eth_utils import to_checksum_address

from .balance import _fmt
from .clientlist import AMOUNT, MISSING, NOT_ON_CHAIN, _amount, _time
from .transfers import Transfer

FIELDS = ("time", "type", "asset", "amount")
OPTIONAL = ("tx_hash", "counterparty", "status")

KINDS = {
    "opening balance": "open", "opening": "open", "balance b/f": "open",
    "closing balance": "close", "closing": "close", "balance c/f": "close",
    "deposit": "in", "receive": "in", "received": "in", "credit": "in", "in": "in",
    "withdrawal": "out", "withdraw": "out", "send": "out", "sent": "out", "debit": "out", "out": "out",
    "fee": "fee", "custody fee": "fee", "charge": "fee",
}


@dataclass
class StatementLine:
    time: str
    kind: str          # open, close, in, out, fee
    asset: str
    amount: str
    tx_hash: str
    counterparty: str
    status: str        # settled or pending

    def to_dict(self):
        return asdict(self)


@dataclass
class Statement:
    wallet: str
    lines: list
    transfers: list = field(default_factory=list)   # settled in/out lines, as Transfers, for the comparison
    pending: list = field(default_factory=list)     # pending lines: on the statement, not yet on chain
    off_chain: list = field(default_factory=list)   # fees with no transaction hash
    opening: dict = field(default_factory=dict)     # asset -> Decimal
    closing: dict = field(default_factory=dict)


def load_statement(path, wallet, column_map=None, client_tz="UTC", asset_map=None):
    """Read a custodian's statement for one wallet (address)."""
    wallet = to_checksum_address(wallet)
    cmap = {f: f for f in FIELDS + OPTIONAL}
    cmap.update(column_map or {})
    amap = {k.upper(): v.upper() for k, v in (asset_map or {}).items()}
    st = Statement(wallet, [])
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [f"{ours} (column '{cmap[ours]}')" for ours in FIELDS if cmap[ours] not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"the statement has no column for: {', '.join(missing)}. "
                             f"Its columns are: {', '.join(reader.fieldnames or [])}. Use --map.")
        for r in reader:
            raw = r[cmap["type"]].strip().lower()
            if raw not in KINDS:
                raise ValueError(f"unknown line type {r[cmap['type']]!r}; expected one of: {', '.join(sorted(KINDS))}")
            kind = KINDS[raw]
            asset = r[cmap["asset"]].strip().upper()
            asset = amap.get(asset, asset)
            amount = _amount(r[cmap["amount"]])
            tx = (r.get(cmap["tx_hash"]) or "").strip().lower()
            cp = (r.get(cmap["counterparty"]) or "").strip()
            cp = to_checksum_address(cp) if cp.startswith("0x") and len(cp) == 42 else ""
            status = (r.get(cmap["status"]) or "settled").strip().lower() or "settled"
            t = _time(r[cmap["time"]], client_tz).isoformat()
            line = StatementLine(t, kind, asset, _fmt(amount), tx, cp, status)
            st.lines.append(line)
            if kind == "open":
                st.opening[asset] = amount
            elif kind == "close":
                st.closing[asset] = amount
            elif status != "settled":
                st.pending.append(line)
            elif kind == "fee" and not tx:
                st.off_chain.append(line)
            else:   # settled deposit, withdrawal, or a fee paid on chain
                inbound = kind == "in"
                st.transfers.append(Transfer(tx, 0, t, asset, cp if inbound else wallet,
                                             wallet if inbound else cp, _fmt(amount),
                                             f"Custodian statement {path}"))
    return st


@dataclass
class StatementCheck:
    wallet: str
    asset: str
    stated_opening: str
    stated_closing: str
    statement_adds_up: bool
    statement_difference: str        # stated closing minus what its own lines give
    chain_opening: str
    chain_closing: str
    difference: str                  # chain closing minus stated closing
    explained: list                  # [(reason, amount)] amounts are chain minus statement
    unexplained: str
    status: str
    notes: list

    def to_dict(self):
        return asdict(self)


def _sum(lines, kind, asset):
    return sum((Decimal(l.amount) for l in lines if l.kind == kind and l.asset == asset), Decimal(0))


def check_statement(st, chain_open, chain_close, results):
    """Reconcile the statement to the chain for each asset on it.

    `chain_open` / `chain_close`: asset -> Decimal, read from the chain at the
    opening and closing cut-off blocks. `results`: the line comparison
    (clientlist.compare_lists of st.transfers against the chain list).
    """
    out = []
    assets = sorted(set(st.opening) | set(st.closing) | {l.asset for l in st.lines if l.kind in ("in", "out", "fee")})
    for asset in assets:
        settled = [l for l in st.lines if l.status == "settled"]
        s_open = st.opening.get(asset, Decimal(0))
        s_close = st.closing.get(asset)
        own = (s_open + _sum(settled, "in", asset) - _sum(settled, "out", asset) - _sum(settled, "fee", asset)
               - _sum(st.pending, "out", asset) - _sum(st.pending, "fee", asset) + _sum(st.pending, "in", asset))
        notes = []
        if s_close is None:
            s_close = own
            notes.append("The statement gives no closing balance; the balance its own lines give is used.")
        adds_up = own == s_close
        if not adds_up:
            notes.append(f"The statement does not add up: its lines give {_fmt(own)}, it states {_fmt(s_close)}.")

        c_open, c_close = chain_open.get(asset, Decimal(0)), chain_close.get(asset, Decimal(0))
        explained = []
        if c_open != s_open:
            explained.append(("Opening balance differs (chain minus statement)", c_open - s_open))
            notes.append("The opening balance on the statement is not the balance on chain. If the custodian "
                         "keeps several clients' coins in this address, the chain shows the total, not the "
                         "entity's share, and the line test will show other clients' transfers as missing.")
        for l in st.pending:
            if l.asset == asset:
                sign = Decimal(1) if l.kind in ("out", "fee") else Decimal(-1)
                explained.append((f"Pending {l.kind} on the statement, not on chain by the cut-off "
                                  f"({l.time[:10]})", sign * Decimal(l.amount)))
        for l in st.off_chain:
            if l.asset == asset:
                explained.append((f"Fee on the statement with no transfer on chain ({l.time[:10]})",
                                  Decimal(l.amount)))
        zero = 0
        for r in results:
            if r.asset != asset:
                continue
            if r.status == MISSING and Decimal(r.chain_amount or 0) == 0:
                zero += 1   # zero-value transfers: statements leave them out; they move nothing
                continue
            c_amt = Decimal(r.chain_amount or 0)
            k_amt = Decimal(r.client_amount or 0)
            sign = Decimal(1) if r.direction == "in" else Decimal(-1)
            if r.status in (MISSING, NOT_ON_CHAIN, AMOUNT):
                label = {MISSING: "On chain, not on the statement",
                         NOT_ON_CHAIN: "On the statement, not on chain",
                         AMOUNT: "Amount differs"}[r.status]
                ref = r.tx_hash[:12] + "..." if r.tx_hash else "no hash"
                explained.append((f"{label}: {r.direction} {ref}", sign * (c_amt - k_amt)))
        if zero:
            explained.append((f"{zero} zero-value transfer(s) on chain, not on the statement", Decimal(0)))
        diff = c_close - s_close
        unexplained = diff - sum((a for _, a in explained), Decimal(0))
        if diff == 0 and not explained:
            status = "Agrees with chain"
        elif unexplained == 0:
            status = "Differences identified"
        else:
            status = "Unexplained difference"
            if unexplained > 0:
                notes.append("The address holds more than the statement explains. If the custodian keeps "
                             "several clients' coins in this address, the chain shows the total, not the "
                             "entity's share: that needs the custodian's records and its controls report.")
            else:
                notes.append("The statement shows more than the address holds. Ask the custodian where the "
                             "rest is held.")
        out.append(StatementCheck(st.wallet, asset, _fmt(s_open), _fmt(s_close), adds_up, _fmt(s_close - own),
                                  _fmt(c_open), _fmt(c_close), _fmt(diff),
                                  [(why, _fmt(a)) for why, a in explained], _fmt(unexplained), status, notes))
    return out
