"""Command line.

  python -m wek challenge --entity "Example Fund Ltd" --wallet 0x... \
      --period-end 2026-12-31 --issued-by "Audit team" --out challenge.json

  python -m wek verify --challenge challenge.json --message signed.txt \
      --signature 0x... --by "Audit team" --log evidence.jsonl

Run `python -m wek -h` for every command.
"""

import argparse
import json
import sys

import csv
from decimal import Decimal
from dataclasses import asdict

from .balance import read_balances
from .chain import FixtureSource, RpcError, RpcSource
from .crosscheck import cross_check
from .link import check_document, load_known_accounts, trace_funding
from .clientlist import check_client_file, compare_lists, load_client_list, parse_map
from .clientlist import summarise as summarise_list
from .explorer import coverage_notes, is_explorer_export, load_explorer_export
from .rollforward import rollforward
from .statement import check_statement, load_statement
from .reconcile import (load_ledger_balances, load_ledger_transactions, reconcile_balances,
                        reconcile_transactions, summarise)
from .transfers import (load_transfers_csv, moves_for_wallet, transfers_from_fixture,
                        transfers_from_rpc)
from .challenge import challenge_from_dict, extend_challenge, make_challenge
from .surprise import pick_surprise_tests
from .log import EvidenceLog
from .verify import verify_signature


def cmd_challenge(a):
    c = make_challenge(a.entity, a.wallet, a.period_end, a.issued_by,
                       window_hours=a.window_hours, announced=not a.surprise)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(c.to_dict(), f, indent=2, ensure_ascii=False)
    with open(a.out.rsplit(".", 1)[0] + "_message.txt", "w", encoding="utf-8") as f:
        f.write(c.message)
    if a.log:
        EvidenceLog(a.log).add(
            "1 Challenge issued", c.wallet, "Issued", "Auditor", a.issued_by,
            needs_review=False,
            details={"nonce": c.nonce, "message_sha256": c.message_sha256, "expires_at": c.expires_at,
                     "announced": c.announced},
        )
    print(c.message)
    print(f"\nSaved {a.out}. Send the message text to the entity yourself, not through them.")


def cmd_verify(a):
    with open(a.challenge, encoding="utf-8") as f:
        c = json.load(f)
    with open(a.message, encoding="utf-8") as f:
        text = f.read()
    r = verify_signature(c, text, a.signature, received_at=a.received_at)
    if a.log:
        EvidenceLog(a.log).add(
            "2 Signature checked", r.wallet,
            f"{'Pass' if r.passed else 'Fail'} ({r.response_minutes} min, {'announced' if r.announced else 'surprise'})",
            "Signature from entity", a.by, needs_review=True, details=r.to_dict(),
        )
    print(json.dumps(r.to_dict(), indent=2))
    return 0 if r.passed else 1


def cmd_extend(a):
    with open(a.challenge, encoding="utf-8") as f:
        c = challenge_from_dict(json.load(f))
    extend_challenge(c, a.hours, a.reason, a.approved_by)
    with open(a.challenge, "w", encoding="utf-8") as f:
        json.dump(c.to_dict(), f, indent=2, ensure_ascii=False)
    if a.log:
        EvidenceLog(a.log).add("2a Deadline extended", c.wallet, f"+{a.hours} h", "Auditor", a.approved_by,
                               needs_review=True, details=c.extensions[-1])
    print(f"New deadline {c.extensions[-1]['new_expires_at']}. Reason saved.")


def cmd_pick(a):
    wallets = [w.strip() for w in a.wallets.split(",") if w.strip()]
    for w, d in pick_surprise_tests(wallets, a.start, a.end, a.count):
        print(f"{d}  {w}")
    print("Keep this list to yourself until each day comes.")


def cmd_balance(a):
    import csv
    source = FixtureSource(a.fixture) if a.fixture else RpcSource(a.rpc)
    wallets = [w.strip() for w in a.wallets.split(",") if w.strip()]
    tokens = tuple(t.strip().upper() for t in a.tokens.split(",") if t.strip())
    blk, lines = read_balances(source, wallets, a.period_end, a.tz, tokens=tokens)
    rows = [ln.to_dict() for ln in lines]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if a.log:
        log = EvidenceLog(a.log)
        for r in rows:
            log.add("3 Balance read", r["wallet"], f"{r['balance']} {r['asset']}", r["source"], a.by,
                    needs_review=False, details=r)
    print(f"Cut-off {a.period_end} 23:59:59 {a.tz} -> block {blk['number']}. Saved {a.out}.")


def _source(spec):
    """A source given as a URL (JSON-RPC) or as a .json fixture file."""
    return FixtureSource(spec) if spec.endswith(".json") else RpcSource(spec)


def _wallets(text):
    return [w.strip() for w in text.split(",") if w.strip()]


def _write_csv(path, rows):
    if not rows:
        open(path, "w").close()
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _load_transfers(a, report=None):
    """Load every --transfers file. Block explorer exports are recognised and cleaned;
    if `report` is a list, their ExplorerFile summaries are appended to it."""
    out = []
    for path in a.transfers or []:
        if path.endswith(".json"):
            out += transfers_from_fixture(FixtureSource(path))
        elif is_explorer_export(path):
            rows, info = load_explorer_export(path)
            out += rows
            if report is not None:
                report.append(info)
            for n in info.notes:
                print(f"  ! {path}: {n}")
        else:
            out += load_transfers_csv(path, f"Exported file {path}")
    return out


def cmd_explorer(a):
    report = []
    rows = _load_transfers(a, report)
    notes = []
    for info in report:
        print(f"{info.path}: {info.kind}, {info.lines:,} lines, {info.used:,} used, "
              f"{info.first_time} to {info.last_time}.")
        notes += coverage_notes(info, a.period_start, a.period_end)
    for n in notes:
        print(f"  ! {n}")
    if a.out:
        _write_csv(a.out, [t.to_dict() for t in rows])
        print(f"{len(rows):,} transfers saved to {a.out} in the kit's own format.")
    if a.log:
        log = EvidenceLog(a.log)
        for info in report:
            file_notes = info.notes + coverage_notes(info, a.period_start, a.period_end)
            log.add("Source check: explorer export", info.path,
                    "; ".join(file_notes) or "No problems found in the file itself",
                    f"Explorer export ({info.kind})", a.by, needs_review=True, details=info.to_dict())
    print("Run the rollforward with these files to see whether they are complete.")
    return 0


def cmd_crosscheck(a):
    tokens = tuple(t.strip().upper() for t in a.tokens.split(",") if t.strip())
    r, lines = cross_check(_source(a.source_a), _source(a.source_b), _wallets(a.wallets), a.period_end, a.tz,
                           tokens=tokens)
    if a.log:
        EvidenceLog(a.log).add("3+ Two sources compared", "all listed", "Pass" if r.passed else "Fail",
                               f"{r.source_a} / {r.source_b}", a.by, needs_review=not r.passed,
                               details=r.to_dict())
    if a.out:
        _write_csv(a.out, [ln.to_dict() for ln in lines])
    print(r.note)
    return 0 if r.passed else 1


def cmd_reconcile(a):
    with open(a.balances, newline="", encoding="utf-8") as f:
        onchain = list(csv.DictReader(f))
    rows = [r.to_dict() for r in reconcile_balances(onchain, load_ledger_balances(a.ledger), a.tolerance)]
    _write_csv(a.out, rows)
    if a.log:
        log = EvidenceLog(a.log)
        for r in rows:
            log.add("4a Closing balance", r["wallet"], f"{r['status']} ({r['asset']} diff {r['difference']})",
                    "Step 3 balances vs ledger", a.by, needs_review=not r["status"].startswith("Agreed"),
                    details=r)
    for r in rows:
        print(f"{r['wallet'][:10]}... {r['asset']:<5} chain {r['on_chain']:>12}  ledger {r['ledger']:>12}  {r['status']}")
    return 0


def cmd_transactions(a):
    transfers = _load_transfers(a)
    moves = [m for w in _wallets(a.wallets) for m in moves_for_wallet(transfers, w, a.period_start,
                                                                       a.period_end, a.tz)]
    res = reconcile_transactions(moves, load_ledger_transactions(a.ledger), a.tz, a.date_window)
    rows = [r.to_dict() for r in res]
    _write_csv(a.out, rows)
    if a.log:
        log = EvidenceLog(a.log)
        for r in rows:
            if not r["status"].startswith("Matched (tx hash)"):
                log.add("4b Transfer match", r["wallet"], f"{r['status']}: {r['on_chain_amount'] or r['ledger_amount']} {r['asset']}",
                        "On-chain transfers vs ledger", a.by, needs_review=True, details=r)
    for k, v in summarise(res).items():
        print(f"{v:>4}  {k}")
    return 0


def cmd_clientlist(a):
    chain = _load_transfers(a)
    client = load_client_list(a.client, parse_map(a.map), a.client_tz, parse_map(a.asset_map))
    wallets = _wallets(a.wallets)
    fc = check_client_file(client, wallets, a.period_start, a.period_end, a.tz, chain=chain)
    res = compare_lists(chain, client, wallets, a.period_start, a.period_end, a.tz)
    _write_csv(a.out, [r.to_dict() for r in res])
    counts = summarise_list(res)
    if a.log:
        log = EvidenceLog(a.log)
        log.add("4b- Client list: file checks", "all listed", "; ".join(fc.notes) or "No problems found",
                f"Client file {a.client}", a.by, needs_review=bool(fc.notes), details=fc.to_dict())
        for r in res:
            if r.status != "Matched":
                log.add("4b- Client list vs chain", r.wallet, f"{r.status}: {r.chain_amount or r.client_amount} "
                        f"{r.asset} {r.direction}", "Chain transfer list vs client file", a.by, needs_review=True,
                        details=r.to_dict())
    print(f"Client file: {fc.lines} lines, {fc.first_time} to {fc.last_time}.")
    for n in fc.notes:
        print(f"  ! {n}")
    for k, v in counts.items():
        print(f"{v:>4}  {k}")
    return 0


def cmd_rollforward(a):
    tokens = tuple(t.strip().upper() for t in a.tokens.split(",") if t.strip())
    source = _source(a.source)
    report = []
    transfers = _load_transfers(a, report)
    for info in report:
        for n in coverage_notes(info, a.period_start, a.period_end):
            print(f"  ! {n}")
    open_blk, close_blk, res = rollforward(source, _wallets(a.wallets), transfers, a.period_start,
                                           a.period_end, a.tz, tokens)
    rows = [r.to_dict() for r in res]
    _write_csv(a.out, rows)
    if a.log:
        log = EvidenceLog(a.log)
        for r in res:
            log.add("4b+ Rollforward", r.wallet, f"{r.status}: difference {r.difference} {r.asset}",
                    f"{source.label} (balances) + transfer list", a.by,
                    needs_review=r.status != "Rolls forward", details=r.to_dict())
    print(f"Opening block {open_blk['number']}, closing block {close_blk['number']}.")
    for r in res:
        print(f"  {r.wallet[:10]}...  {r.asset:<5} {r.opening} + {r.money_in} - {r.money_out}"
              f"{' - fees ' + r.fees if r.fees != '0' else ''} = {r.expected_closing};"
              f" chain {r.closing}  {r.status}")
    return 0


def cmd_statement(a):
    tokens = tuple(t.strip().upper() for t in a.tokens.split(",") if t.strip())
    source = _source(a.source)
    chain = _load_transfers(a)
    wallets = _wallets(a.wallets)
    if len(wallets) != 1:
        print("Error: give exactly one address in --wallets: the one the statement is for.", file=sys.stderr)
        return 2
    st = load_statement(a.statement, wallets[0], parse_map(a.map), a.client_tz, parse_map(a.asset_map))
    open_blk, close_blk, roll = rollforward(source, [st.wallet], chain, a.period_start, a.period_end, a.tz, tokens)
    chain_open = {r.asset: Decimal(r.opening) for r in roll}
    chain_close = {r.asset: Decimal(r.closing) for r in roll}
    res = compare_lists(chain, st.transfers, [st.wallet], a.period_start, a.period_end, a.tz)
    checks = check_statement(st, chain_open, chain_close, res)
    _write_csv(a.out, [r.to_dict() for r in res])
    if a.log:
        log = EvidenceLog(a.log)
        for c in checks:
            log.add("4c Custodian statement vs chain", c.wallet, f"{c.status}: unexplained {c.unexplained} {c.asset}",
                    f"{source.label} (balances) + transfer list + statement {a.statement}", a.by,
                    needs_review=c.status != "Agrees with chain", details=c.to_dict())
    print(f"Opening block {open_blk['number']}, closing block {close_blk['number']}.")
    print(f"Statement: {len(st.lines)} lines, {len(st.pending)} pending, {len(st.off_chain)} fee(s) with no transfer.")
    for k, v in summarise_list(res).items():
        print(f"{v:>4}  {k}")
    for c in checks:
        print(f"\n{c.asset}: statement {c.stated_closing}, chain {c.chain_closing}, difference {c.difference}")
        for why, amt in c.explained:
            print(f"  {amt:>14}  {why}")
        print(f"  {c.unexplained:>14}  Unexplained")
        print(f"  {c.status}")
        for n in c.notes:
            print(f"  ! {n}")
    return 0


def cmd_funding(a):
    transfers = _load_transfers(a)
    known = load_known_accounts(a.known)
    for w in _wallets(a.wallets):
        moves = moves_for_wallet(transfers, w, a.period_start, a.period_end, a.tz)
        f = trace_funding(moves, w, known, a.period_end, a.late_days)
        if a.log:
            EvidenceLog(a.log).add("Link: funding trace", f.wallet, f"{len(f.flags)} flagged",
                                   "On-chain transfers + known accounts", a.by, needs_review=True,
                                   details=f.to_dict())
        print(f"{f.wallet}: {f.note}")
    return 0


def cmd_document(a):
    d = check_document(a.wallet, a.document, a.date, a.names_address, a.obtained_from, a.period_end,
                       a.first_request)
    if a.log:
        EvidenceLog(a.log).add("Link: document", d.wallet, d.status, a.obtained_from, a.by,
                               needs_review=True, details=d.to_dict())
    print(d.status)
    return 0


def cmd_transfers(a):
    rpc = RpcSource(a.rpc)
    tokens = tuple(t.strip().upper() for t in a.tokens.split(",") if t.strip())
    rows = []
    for w in _wallets(a.wallets):
        rows += [asdict(t) for t in transfers_from_rpc(rpc, w, a.from_block, a.to_block, tokens,
                                                         chunk=a.chunk)]
    for r in rows:   # same columns load_transfers_csv reads
        r["from"], r["to"] = r.pop("sender"), r.pop("receiver")
        r.pop("source")
    _write_csv(a.out, rows)
    if rpc.smallest_chunk:
        print(f"Note: {rpc.label} would not search {a.chunk} blocks at once, so the range was cut down "
              f"to {rpc.smallest_chunk} blocks per request. Next time use --chunk {rpc.smallest_chunk}.")
    print(f"{len(rows)} token transfers saved to {a.out}. ETH itself needs an explorer export (see README).")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="wek")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("challenge", help="issue a challenge for one wallet")
    c.add_argument("--entity", required=True)
    c.add_argument("--wallet", required=True)
    c.add_argument("--period-end", required=True)
    c.add_argument("--issued-by", required=True)
    c.add_argument("--window-hours", type=float, default=8, help="time allowed to sign (default 8)")
    c.add_argument("--surprise", action="store_true", help="no advance notice was given")
    c.add_argument("--out", default="challenge.json")
    c.add_argument("--log")
    c.set_defaults(func=cmd_challenge)

    v = sub.add_parser("verify", help="check a signed challenge")
    v.add_argument("--challenge", required=True)
    v.add_argument("--message", required=True, help="file with the exact signed text")
    v.add_argument("--signature", required=True)
    v.add_argument("--by", required=True)
    v.add_argument("--received-at", help="when you received the signature (ISO time); default now")
    v.add_argument("--log")
    v.set_defaults(func=cmd_verify)

    e = sub.add_parser("extend", help="give more time, with a reason")
    e.add_argument("--challenge", required=True)
    e.add_argument("--hours", type=float, required=True)
    e.add_argument("--reason", required=True)
    e.add_argument("--approved-by", required=True)
    e.add_argument("--log")
    e.set_defaults(func=cmd_extend)

    k = sub.add_parser("pick", help="randomly pick wallets and days for surprise tests")
    k.add_argument("--wallets", required=True)
    k.add_argument("--start", required=True)
    k.add_argument("--end", required=True)
    k.add_argument("--count", type=int, required=True)
    k.set_defaults(func=cmd_pick)

    b = sub.add_parser("balance", help="read balances at the last block of the period")
    src = b.add_mutually_exclusive_group(required=True)
    src.add_argument("--rpc", help="Ethereum JSON-RPC URL (needs history / archive data)")
    src.add_argument("--fixture", help="JSON file with a pretend chain, for testing")
    b.add_argument("--wallets", required=True, help="comma-separated 0x addresses")
    b.add_argument("--period-end", required=True)
    b.add_argument("--tz", default="UTC", help="time zone the entity reports in, e.g. America/Cayman")
    b.add_argument("--tokens", default="USDC", help="comma-separated, e.g. USDC,USDT")
    b.add_argument("--by", required=True)
    b.add_argument("--out", default="balances.csv")
    b.add_argument("--log")
    b.set_defaults(func=cmd_balance)

    x = sub.add_parser("crosscheck", help="step 3+: read the cut-off balances from two sources and compare")
    x.add_argument("--source-a", required=True, help="RPC URL or fixture .json")
    x.add_argument("--source-b", required=True, help="a second, independent RPC URL or fixture .json")
    x.add_argument("--wallets", required=True)
    x.add_argument("--period-end", required=True)
    x.add_argument("--tz", default="UTC")
    x.add_argument("--tokens", default="USDC")
    x.add_argument("--by", required=True)
    x.add_argument("--out", help="save source A balances to this CSV if you want them")
    x.add_argument("--log")
    x.set_defaults(func=cmd_crosscheck)

    r = sub.add_parser("reconcile", help="step 4a: closing balances vs the ledger")
    r.add_argument("--balances", required=True, help="CSV from the balance or crosscheck command")
    r.add_argument("--ledger", required=True, help="CSV: wallet, asset, ledger_balance")
    r.add_argument("--tolerance", default="0")
    r.add_argument("--by", required=True)
    r.add_argument("--out", default="balance_reconciliation.csv")
    r.add_argument("--log")
    r.set_defaults(func=cmd_reconcile)

    def add_period(q):
        q.add_argument("--wallets", required=True)
        q.add_argument("--transfers", action="append", required=True,
                       help="transfer list: explorer CSV export, output of `transfers`, or fixture .json; repeatable")
        q.add_argument("--period-start", required=True)
        q.add_argument("--period-end", required=True)
        q.add_argument("--tz", default="UTC")
        q.add_argument("--by", required=True)
        q.add_argument("--log")

    t = sub.add_parser("transactions", help="step 4b: match every transfer in the year to the ledger")
    add_period(t)
    t.add_argument("--ledger", required=True, help="CSV: date, wallet, asset, direction, amount, tx_hash, reference")
    t.add_argument("--date-window", type=int, default=3, help="days allowed between chain and ledger dates")
    t.add_argument("--out", default="transaction_match.csv")
    t.set_defaults(func=cmd_transactions)

    cl = sub.add_parser("clientlist", help="step 4b-: test the client's own transfer list against the chain")
    add_period(cl)
    cl.add_argument("--client", required=True, help="the client's export (CSV)")
    cl.add_argument("--map", default="", help='column map, e.g. "tx_hash=Txhash,time=Date (UTC),amount=Value"')
    cl.add_argument("--client-tz", default="UTC", help="time zone of the client's times when they carry none")
    cl.add_argument("--asset-map", default="", help='e.g. "USD Coin=USDC"')
    cl.add_argument("--out", default="client_list_check.csv")
    cl.set_defaults(func=cmd_clientlist)

    ex = sub.add_parser("explorer", help="read block explorer CSV exports: drop failed lines, flag cut-off files")
    ex.add_argument("--transfers", action="append", required=True, help="explorer export (repeat for each table)")
    ex.add_argument("--period-start", required=True)
    ex.add_argument("--period-end", required=True)
    ex.add_argument("--by", default="")
    ex.add_argument("--log")
    ex.add_argument("--out", help="save the cleaned transfers in the kit's own CSV format")
    ex.set_defaults(func=cmd_explorer)

    rf = sub.add_parser("rollforward", help="step 4b+: does the transfer list explain the whole change in balance?")
    add_period(rf)
    rf.add_argument("--source", required=True, help="RPC URL or fixture .json, for opening and closing balances")
    rf.add_argument("--tokens", default="USDC")
    rf.add_argument("--out", default="rollforward.csv")
    rf.set_defaults(func=cmd_rollforward)

    sm = sub.add_parser("statement", help="step 4c: a custodian's statement against the chain")
    add_period(sm)
    sm.add_argument("--source", required=True, help="RPC URL or fixture .json, for opening and closing balances")
    sm.add_argument("--statement", required=True, help="the custodian's statement (CSV)")
    sm.add_argument("--map", default="", help='column map, e.g. "time=Date,type=Description,tx_hash=Reference"')
    sm.add_argument("--client-tz", default="UTC", help="time zone of the statement's times when they carry none")
    sm.add_argument("--asset-map", default="", help='e.g. "USD Coin=USDC"')
    sm.add_argument("--tokens", default="USDC")
    sm.add_argument("--out", default="statement_check.csv")
    sm.set_defaults(func=cmd_statement)

    fu = sub.add_parser("funding", help="link: where did the money in each wallet come from?")
    add_period(fu)
    fu.add_argument("--known", required=True, help="CSV: address, description, evidence")
    fu.add_argument("--late-days", type=int, default=30)
    fu.set_defaults(func=cmd_funding)

    d = sub.add_parser("document", help="link: record a document that names the wallet")
    d.add_argument("--wallet", required=True)
    d.add_argument("--document", required=True, help='e.g. "Board minutes, 2 April 2026"')
    d.add_argument("--date", required=True, help="date written on the document")
    d.add_argument("--names-address", action="store_true", help="the document shows this exact address")
    d.add_argument("--obtained-from", required=True)
    d.add_argument("--period-end", required=True)
    d.add_argument("--first-request", help="day the auditor first asked about this wallet")
    d.add_argument("--by", required=True)
    d.add_argument("--log")
    d.set_defaults(func=cmd_document)

    tr = sub.add_parser("transfers", help="fetch token transfers for wallets from a node, to CSV")
    tr.add_argument("--rpc", required=True)
    tr.add_argument("--wallets", required=True)
    tr.add_argument("--from-block", type=int, required=True)
    tr.add_argument("--to-block", type=int, required=True)
    tr.add_argument("--tokens", default="USDC")
    tr.add_argument("--chunk", type=int, default=10_000)
    tr.add_argument("--out", default="token_transfers.csv")
    tr.set_defaults(func=cmd_transfers)

    a = p.parse_args(argv)
    try:
        return a.func(a) or 0
    except RpcError as e:   # a clean message, never the node URL or key
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
