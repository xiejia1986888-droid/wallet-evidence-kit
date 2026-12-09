"""Linking the wallet to the entity, not just to "someone with the key".

A signature (step 2) shows that whoever signed holds the key today. It does
not show the wallet belongs to the entity. Someone could lend a wallet for
the audit. Two kinds of evidence help close that gap:

1. Where the money came from (funding trace). Money coming in from accounts
   that are already known to be the entity's (its bank's on-ramp, its exchange
   account, its other verified wallets) points to the entity. Money from
   unknown addresses, especially shortly before the period end, is a question.

2. Documents dated before the period end that name the address: board
   minutes, a key management policy, a wallet register. A document written
   after the auditor asked is much weaker.

Both need a person's judgement, so every result is marked for review.
"""

import csv
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from eth_utils import to_checksum_address

from .balance import _fmt


def load_known_accounts(path):
    """CSV: address, description, evidence. Accounts already shown to be the entity's."""
    with open(path, newline="", encoding="utf-8") as f:
        return {to_checksum_address(r["address"]): {"description": r["description"],
                                                   "evidence": r.get("evidence", "")}
                for r in csv.DictReader(f)}


@dataclass
class FundingTrace:
    wallet: str
    inflows: int
    from_known: dict = field(default_factory=dict)     # asset -> amount
    from_unknown: dict = field(default_factory=dict)   # asset -> amount
    first_funding: dict = field(default_factory=dict)
    first_funding_known: bool = False
    flags: list = field(default_factory=list)          # inflows that need a question
    note: str = ""

    def to_dict(self):
        return asdict(self)


def trace_funding(moves, wallet, known_accounts, period_end, late_days=30):
    """Classify every inflow to `wallet` by where it came from.

    moves           output of wek.transfers.moves_for_wallet for this wallet
    known_accounts  {address: {"description", "evidence"}}
    late_days       inflows from unknown addresses this close to period end are flagged first
    """
    wallet = to_checksum_address(wallet)
    ins = [m if isinstance(m, dict) else m.to_dict() for m in moves]
    ins = [m for m in ins if m["direction"] == "in" and to_checksum_address(m["wallet"]) == wallet]
    known_sum, unknown_sum, flags = {}, {}, []
    cutoff = datetime.strptime(period_end, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=1)
    for m in ins:
        cp = to_checksum_address(m["counterparty"])
        amt = Decimal(m["amount"])
        if cp in known_accounts:
            known_sum[m["asset"]] = known_sum.get(m["asset"], Decimal(0)) + amt
        else:
            unknown_sum[m["asset"]] = unknown_sum.get(m["asset"], Decimal(0)) + amt
            t = datetime.fromisoformat(m["time"])
            t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
            late = cutoff - t <= timedelta(days=late_days)
            flags.append({"time": m["time"], "asset": m["asset"], "amount": m["amount"], "from": cp,
                          "tx_hash": m["tx_hash"],
                          "why": (f"From an unknown address within {late_days} days of period end"
                                  if late else "From an unknown address")})

    first = min(ins, key=lambda m: m["time"]) if ins else {}
    first_known = bool(first) and to_checksum_address(first["counterparty"]) in known_accounts
    late_flags = [f for f in flags if f["why"].startswith("From an unknown address within")]
    if not ins:
        note = "No inflows in the period. Look at earlier periods to see how the wallet was funded."
    elif not flags:
        note = "Every inflow came from an account already known to be the entity's."
    elif late_flags:
        note = (f"{len(late_flags)} inflow(s) from unknown addresses shortly before period end. "
                "Ask who sent them and why; this is the pattern of a wallet topped up for the audit.")
    else:
        note = f"{len(flags)} inflow(s) from unknown addresses. Ask who sent them and get support."
    if ins and not first_known:
        note += " The first funding did not come from a known entity account."

    return FundingTrace(wallet, len(ins), {k: _fmt(v) for k, v in known_sum.items()},
                        {k: _fmt(v) for k, v in unknown_sum.items()},
                        {k: first[k] for k in ("time", "asset", "amount", "counterparty", "tx_hash")} if first else {},
                        first_known, flags, note)


@dataclass
class DocumentEvidence:
    wallet: str
    document: str
    document_date: str
    names_this_address: bool
    obtained_from: str
    before_period_end: bool
    before_first_request: bool
    status: str

    def to_dict(self):
        return asdict(self)


def check_document(wallet, document, document_date, names_this_address, obtained_from, period_end,
                   first_request_date=None):
    """Judge one document that is said to link the wallet to the entity.

    first_request_date  the day the auditor first asked about this wallet. A
                        document dated after that could have been made for the audit.
    """
    d = date.fromisoformat(document_date)
    before_pe = d <= date.fromisoformat(period_end)
    before_req = first_request_date is None or d < date.fromisoformat(first_request_date)
    if not names_this_address:
        status = "Does not name this address: not evidence of the link"
    elif before_pe and before_req:
        status = "Supports the link (dated before period end and before our request)"
    elif before_req:
        status = "Weak: dated after period end"
    else:
        status = "Weak: dated after we first asked; could have been made for the audit"
    return DocumentEvidence(to_checksum_address(wallet), document, document_date, names_this_address,
                            obtained_from, before_pe, before_req, status)
