"""Command line.

  python -m wek challenge --entity "Example Fund Ltd" --wallet 0x... \
      --period-end 2026-12-31 --issued-by "Audit team" --out challenge.json

  python -m wek verify --challenge challenge.json --message signed.txt \
      --signature 0x... --by "Audit team" --log evidence.jsonl
"""

import argparse
import json
import sys

from .balance import read_balances
from .chain import FixtureSource, RpcSource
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

    a = p.parse_args(argv)
    return a.func(a) or 0


if __name__ == "__main__":
    sys.exit(main())
