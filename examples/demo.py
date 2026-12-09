"""Demo: run steps 1 to 3 and surprise tests with a made-up entity.

Nothing here touches a real wallet or real money.
- The two demo wallets come from fixed, public test keys. Never send funds to them.
- Step 3 reads balances from examples/fixture_chain.json, a pretend chain,
  so the demo runs without internet.
Run:  python examples/demo.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from eth_account import Account  # noqa: E402
from eth_account.messages import encode_defunct  # noqa: E402
from eth_utils import keccak  # noqa: E402

from wek.balance import read_balances  # noqa: E402
from wek.chain import FixtureSource  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402

from wek.challenge import extend_challenge, make_challenge  # noqa: E402
from wek.surprise import pick_surprise_tests, slow_reply  # noqa: E402
from wek.log import EvidenceLog, workpaper_markdown  # noqa: E402
from wek.verify import verify_signature  # noqa: E402

OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)
log_path = os.path.join(OUT, "evidence.jsonl")
if os.path.exists(log_path):
    os.remove(log_path)
log = EvidenceLog(log_path)

ENTITY = "Example Fund Ltd (fictional)"
PERIOD_END = "2026-12-31"
TZ = "UTC"
AUDITOR = "Audit team"

# Public demo keys. Anyone can derive them. Never hold real funds here.
wallet_1 = Account.from_key(keccak(text="wek-demo-wallet-1"))
wallet_2 = Account.from_key(keccak(text="wek-demo-wallet-2"))
stranger = Account.create()


def sign(account, text):
    return account.sign_message(encode_defunct(text=text)).signature.hex()


def run_case(label, wallet_owner, signer, tamper=False, hours_to_reply=0.4, announced=True,
             extension=None, history=None):
    issued = "2027-03-10T14:00:00+00:00"   # a working day after year end
    c = make_challenge(ENTITY, wallet_owner.address, PERIOD_END, AUDITOR, issued_at=issued, announced=announced)
    log.add("1 Challenge issued", c.wallet, "Issued" + ("" if announced else " (surprise)"), "Auditor", AUDITOR,
            needs_review=False, details={"case": label, "nonce": c.nonce, "expires_at": c.expires_at})
    if extension:
        extend_challenge(c, *extension)
        log.add("2a Deadline extended", c.wallet, f"+{extension[0]} h: {extension[1]}", "Auditor", extension[2],
                needs_review=True, details=c.extensions[-1])
    text = c.message
    if tamper:
        text = text.replace(c.nonce, "0" * 32)  # an old or edited message
    received = (datetime.fromisoformat(issued) + timedelta(hours=hours_to_reply)).isoformat()
    r = verify_signature(c, text, sign(signer, text), received_at=received)
    flag = history is not None and slow_reply(history, r.response_minutes)
    result = f"{'Pass' if r.passed else 'Fail'} ({r.response_minutes} min)" + (" SLOW vs usual" if flag else "")
    log.add("2 Signature checked", r.wallet, result, "Signature from entity", AUDITOR, needs_review=True,
            details={"case": label, **r.to_dict(), "slow_reply": flag})
    print(f"{label:<40} -> {result}: {r.note}")


print("Steps 1-2: wallet control")
run_case("A. Entity signs our challenge", wallet_1, wallet_1)
run_case("B. A different wallet signs", wallet_1, stranger)
run_case("C. Signed text was changed", wallet_1, wallet_1, tamper=True)

print("\nSurprise tests (no advance notice, 8-hour window)")
picks = pick_surprise_tests([wallet_1.address, wallet_2.address], "2027-03-01", "2027-03-31", 2)
for w, d in picks:
    print(f"  Tool picked {d} for {w[:10]}...")
usual = [22, 30, 25]  # minutes this wallet took in earlier tests
run_case("D. Surprise, replies in 25 minutes", wallet_1, wallet_1, hours_to_reply=25 / 60,
         announced=False, history=usual)
run_case("E. Surprise, replies after 9 hours", wallet_1, wallet_1, hours_to_reply=9,
         announced=False, history=usual)
run_case("F. Cold wallet, 16 h extension given", wallet_2, wallet_2, hours_to_reply=20, announced=False,
         extension=(16, "Cold wallet: device kept in a bank safe", "Audit manager"))

print("\nStep 3: balances at period end")
source = FixtureSource(os.path.join(HERE, "fixture_chain.json"))
blk, lines = read_balances(source, [wallet_1.address, wallet_2.address], PERIOD_END, TZ, tokens=("USDC",))
for ln in lines:
    log.add("3 Balance read", ln.wallet, f"{ln.balance} {ln.asset}", source.label, AUDITOR,
            needs_review=False, details=ln.to_dict())
    print(f"  {ln.wallet[:10]}...  {ln.asset:<5} {ln.balance:>14}   block {ln.block_number}")
print(f"  Cut-off {PERIOD_END} 23:59:59 {TZ} -> block {blk['number']}."
      " The 1,000,000 USDC that arrived one block later is not counted.")

with open(os.path.join(OUT, "workpaper.md"), "w", encoding="utf-8") as f:
    f.write(workpaper_markdown(log.read(), f"Wallet evidence workpaper: {ENTITY}, period end {PERIOD_END}",
                               balances=[ln.to_dict() for ln in lines]))
print(f"\nEvidence log: {log_path}\nWorkpaper:    {os.path.join(OUT, 'workpaper.md')}")
