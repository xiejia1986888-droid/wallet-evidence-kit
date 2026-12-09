"""Command line.

  python -m wek challenge --entity "Example Fund Ltd" --wallet 0x... \
      --period-end 2026-12-31 --issued-by "Audit team" --out challenge.json

  python -m wek verify --challenge challenge.json --message signed.txt \
      --signature 0x... --by "Audit team" --log evidence.jsonl
"""

import argparse
import json
import sys

from .challenge import make_challenge
from .log import EvidenceLog
from .verify import verify_signature


def cmd_challenge(a):
    c = make_challenge(a.entity, a.wallet, a.period_end, a.issued_by)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(c.to_dict(), f, indent=2, ensure_ascii=False)
    with open(a.out.rsplit(".", 1)[0] + "_message.txt", "w", encoding="utf-8") as f:
        f.write(c.message)
    if a.log:
        EvidenceLog(a.log).add(
            "1 Challenge issued", c.wallet, "Issued", "Auditor", a.issued_by,
            needs_review=False, details={"nonce": c.nonce, "message_sha256": c.message_sha256},
        )
    print(c.message)
    print(f"\nSaved {a.out}. Send the message text to the entity yourself, not through them.")


def cmd_verify(a):
    with open(a.challenge, encoding="utf-8") as f:
        c = json.load(f)
    with open(a.message, encoding="utf-8") as f:
        text = f.read()
    r = verify_signature(c, text, a.signature)
    if a.log:
        EvidenceLog(a.log).add(
            "2 Signature checked", r.wallet, "Pass" if r.passed else "Fail",
            "Signature from entity", a.by, needs_review=True, details=r.to_dict(),
        )
    print(json.dumps(r.to_dict(), indent=2))
    return 0 if r.passed else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="wek")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("challenge", help="issue a challenge for one wallet")
    c.add_argument("--entity", required=True)
    c.add_argument("--wallet", required=True)
    c.add_argument("--period-end", required=True)
    c.add_argument("--issued-by", required=True)
    c.add_argument("--out", default="challenge.json")
    c.add_argument("--log")
    c.set_defaults(func=cmd_challenge)

    v = sub.add_parser("verify", help="check a signed challenge")
    v.add_argument("--challenge", required=True)
    v.add_argument("--message", required=True, help="file with the exact signed text")
    v.add_argument("--signature", required=True)
    v.add_argument("--by", required=True)
    v.add_argument("--log")
    v.set_defaults(func=cmd_verify)

    a = p.parse_args(argv)
    return a.func(a) or 0


if __name__ == "__main__":
    sys.exit(main())
