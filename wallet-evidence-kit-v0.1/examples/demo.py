"""Demo: run steps 1 and 2 end to end with a made-up entity and test wallets.

Nothing here touches a real wallet or real money. The wallets are created on
this computer and thrown away. Run:  python examples/demo.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from eth_account import Account  # noqa: E402
from eth_account.messages import encode_defunct  # noqa: E402

from wek.challenge import make_challenge  # noqa: E402
from wek.log import EvidenceLog, workpaper_markdown  # noqa: E402
from wek.verify import verify_signature  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "output")
os.makedirs(OUT, exist_ok=True)
log_path = os.path.join(OUT, "evidence.jsonl")
if os.path.exists(log_path):
    os.remove(log_path)
log = EvidenceLog(log_path)

ENTITY = "Example Fund Ltd (fictional)"
PERIOD_END = "2026-12-31"
AUDITOR = "Audit team"


def sign(account, text):
    return account.sign_message(encode_defunct(text=text)).signature.hex()


def run_case(label, wallet_owner, signer, tamper=False):
    c = make_challenge(ENTITY, wallet_owner.address, PERIOD_END, AUDITOR)
    log.add("1 Challenge issued", c.wallet, "Issued", "Auditor", AUDITOR, needs_review=False,
            details={"case": label, "nonce": c.nonce})
    text = c.message
    if tamper:
        text = text.replace(c.nonce, "0" * 32)  # an old or edited message
    sig = sign(signer, text)
    r = verify_signature(c, text, sig)
    log.add("2 Signature checked", r.wallet, "Pass" if r.passed else "Fail",
            "Signature from entity", AUDITOR, needs_review=True,
            details={"case": label, **r.to_dict()})
    print(f"{label:<38} -> {'PASS' if r.passed else 'FAIL'}: {r.note}")


fund_wallet = Account.create()
other_wallet = Account.create()

run_case("A. Entity signs our challenge", fund_wallet, fund_wallet)
run_case("B. A different wallet signs", fund_wallet, other_wallet)
run_case("C. Signed text was changed", fund_wallet, fund_wallet, tamper=True)

with open(os.path.join(OUT, "workpaper.md"), "w", encoding="utf-8") as f:
    f.write(workpaper_markdown(log.read(), f"Wallet control workpaper: {ENTITY}, period end {PERIOD_END}"))
print(f"\nEvidence log: {log_path}\nWorkpaper:    {os.path.join(OUT, 'workpaper.md')}")
