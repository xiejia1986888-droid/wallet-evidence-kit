"""Demo: run every step of the kit with a made-up entity.

Nothing here touches a real wallet or real money.
- The two demo wallets come from fixed, public test keys. Never send funds to them.
- Steps 3 and 4 read examples/fixture_chain.json, a pretend chain with a
  made-up year of transfers, so the demo runs without internet.
- The made-up books (ledger_*.csv) contain planted problems on purpose.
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
from wek.crosscheck import cross_check  # noqa: E402
from wek.link import check_document, load_known_accounts, trace_funding  # noqa: E402
from wek.clientlist import check_client_file, compare_lists, load_client_list, parse_map  # noqa: E402
from wek.rollforward import rollforward  # noqa: E402
from wek.reconcile import (load_ledger_balances, load_ledger_transactions, reconcile_balances,  # noqa: E402
                           reconcile_transactions, summarise)
from wek.transfers import moves_for_wallet, transfers_from_fixture  # noqa: E402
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
PERIOD_START = "2026-01-01"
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
WALLETS = [wallet_1.address, wallet_2.address]
blk, lines = read_balances(source, WALLETS, PERIOD_END, TZ, tokens=("USDC",))
for ln in lines:
    log.add("3 Balance read", ln.wallet, f"{ln.balance} {ln.asset}", source.label, AUDITOR,
            needs_review=False, details=ln.to_dict())
    print(f"  {ln.wallet[:10]}...  {ln.asset:<5} {ln.balance:>14}   block {ln.block_number}")
print(f"  Cut-off {PERIOD_END} 23:59:59 {TZ} -> block {blk['number']}."
      " The 1,000,000 USDC that arrived one block later is not counted.")

print("\nStep 3+: same cut-off from a second, independent source")
source_b = FixtureSource(os.path.join(HERE, "fixture_chain_b.json"))
cc, _ = cross_check(source, source_b, WALLETS, PERIOD_END, TZ, tokens=("USDC",))
log.add("3+ Two sources compared", "all listed", "Pass" if cc.passed else "Fail",
        f"{cc.source_a} / {cc.source_b}", AUDITOR, needs_review=not cc.passed, details=cc.to_dict())
print(f"  {cc.note}")

print("\nStep 4a: closing balances, chain vs books")
recon = reconcile_balances(lines, load_ledger_balances(os.path.join(HERE, "ledger_balances.csv")))
for r in recon:
    log.add("4a Closing balance", r.wallet, f"{r.status} ({r.asset} diff {r.difference})",
            "Step 3 balances vs ledger", AUDITOR, needs_review=not r.status.startswith("Agreed"), details=r.to_dict())
    print(f"  {r.wallet[:10]}...  {r.asset:<5} chain {r.on_chain:>8}  books {r.ledger:>8}  {r.status}")

print("\nStep 4b: the whole year, transfer by transfer")
transfers = transfers_from_fixture(source)
moves = [m for w in WALLETS for m in moves_for_wallet(transfers, w, PERIOD_START, PERIOD_END, TZ)]
matches = reconcile_transactions(moves, load_ledger_transactions(os.path.join(HERE, "ledger_transactions.csv")), TZ)
for m in matches:
    if not m.status.startswith("Matched (tx hash)"):
        log.add("4b Transfer match", m.wallet, f"{m.status}: {m.on_chain_amount or m.ledger_amount} {m.asset}",
                "On-chain transfers vs ledger", AUDITOR, needs_review=True, details=m.to_dict())
for k, v in summarise(matches).items():
    print(f"  {v}  {k}")
print("  The USDC balance agrees at year end, yet 100,000 USDC came in and went out in August"
      " with nothing in the books. Only the full-year match shows it.")

print("\nStep 4b-: the client's own transfer list, tested against the chain")
CLIENT_MAP = parse_map("tx_hash=Transaction Hash,time=Date (Local),asset=Currency,from=From Address,"
                       "to=To Address,amount=Quantity")
client = load_client_list(os.path.join(HERE, "client_transfer_list.csv"), CLIENT_MAP, "America/Cayman",
                          parse_map("USD Coin=USDC"), "Client export from accounting software")
fcheck = check_client_file(client, WALLETS, PERIOD_START, PERIOD_END, TZ, chain=transfers)
list_check = compare_lists(transfers, client, WALLETS, PERIOD_START, PERIOD_END, TZ)
log.add("4b- Client list: file checks", "all listed", "; ".join(fcheck.notes) or "No problems found",
        "Client export from accounting software", AUDITOR, needs_review=bool(fcheck.notes), details=fcheck.to_dict())
for r in list_check:
    if r.status != "Matched":
        log.add("4b- Client list vs chain", r.wallet, f"{r.status}: {r.chain_amount or r.client_amount} {r.asset}"
                f" {r.direction}", "Chain transfer list vs client file", AUDITOR, needs_review=True, details=r.to_dict())
for r in list_check:
    print(f"  {r.status:<26} {r.wallet[:10]}...  {r.asset:<4} {r.direction:<3} chain {r.chain_amount or '-':>7}"
          f"  client {r.client_amount or '-':>7}")
print("  The client's list left out the August 100,000 USDC in and out, added a 50,000 USDC deposit that"
      " never happened, and calls the 30 December deposit a transfer from the exchange.")

print("\nStep 4b+: rollforward. Is the transfer list itself complete?")
rf_open, rf_close, roll = rollforward(source, WALLETS, transfers, PERIOD_START, PERIOD_END, TZ, tokens=("USDC",))
print(f"  Opening block {rf_open['number']} (31 Dec 2025), closing block {rf_close['number']}.")
for r in roll:
    print(f"  {r.wallet[:10]}...  {r.asset:<5} {r.opening} + {r.money_in} - {r.money_out} = {r.expected_closing};"
          f" chain {r.closing}  {r.status}")
# Planted problem: an ETH history export that left out the 5 ETH received on 20 June.
partial = [t for t in transfers if not (t.asset == "ETH" and t.amount == "5")]
_, _, roll_bad = rollforward(source, WALLETS, partial, PERIOD_START, PERIOD_END, TZ, tokens=("USDC",))
bad = [r for r in roll_bad if r.status != "Rolls forward"]
for r in bad:
    print(f"  With an export missing one line: {r.wallet[:10]}...  {r.asset} {r.status}, chain holds"
          f" {r.difference} more. {r.note}")
for r in bad:   # the first try, with the incomplete export
    log.add("4b+ Rollforward", r.wallet, f"{r.status}: difference {r.difference} {r.asset}"
            " (first ETH export, one line missing; asked for a new export)",
            f"{source.label} (balances) + transfer list", AUDITOR, needs_review=True, details=r.to_dict())
for r in roll:  # the second try, with the complete list
    log.add("4b+ Rollforward", r.wallet, f"{r.status}: difference {r.difference} {r.asset}",
            f"{source.label} (balances) + transfer list", AUDITOR, needs_review=r.status != "Rolls forward",
            details=r.to_dict())
print("  A transfer missing from the list can never be flagged as missing from the books."
      " The rollforward catches it.")

print("\nLinking the wallets to the entity")
known = load_known_accounts(os.path.join(HERE, "known_accounts.csv"))
funding = []
for w in WALLETS:
    f = trace_funding([m for m in moves if m.wallet == w], w, known, PERIOD_END)
    funding.append(f)
    log.add("Link: funding trace", w, f"{len(f.flags)} flagged", "On-chain transfers + known accounts", AUDITOR,
            needs_review=True, details=f.to_dict())
    print(f"  {w[:10]}...  {f.note}")
docs = [
    check_document(wallet_1.address, "Board minutes approving the wallet", "2026-01-20", True,
                   "Company secretary, sent to us directly", PERIOD_END, first_request_date="2027-02-01"),
    check_document(wallet_2.address, "Wallet register", "2027-02-04", True, "Finance team", PERIOD_END,
                   first_request_date="2027-02-01"),
]
for d in docs:
    log.add("Link: document", d.wallet, d.status, d.obtained_from, AUDITOR, needs_review=True, details=d.to_dict())
    print(f"  {d.wallet[:10]}...  {d.document} ({d.document_date}): {d.status}")

with open(os.path.join(OUT, "workpaper.md"), "w", encoding="utf-8") as f:
    f.write(workpaper_markdown(log.read(), f"Wallet evidence workpaper: {ENTITY}, period end {PERIOD_END}",
                               balances=[ln.to_dict() for ln in lines], cross_check=cc.to_dict(),
                               balance_recon=[r.to_dict() for r in recon],
                               tx_matches=[m.to_dict() for m in matches],
                               client_list={"file_check": fcheck.to_dict(),
                                            "matches": [r.to_dict() for r in list_check]},
                               rollforward=[r.to_dict() for r in roll],
                               funding=[f.to_dict() for f in funding], documents=[d.to_dict() for d in docs],
                               assertions=True))
print(f"\nEvidence log: {log_path}\nWorkpaper:    {os.path.join(OUT, 'workpaper.md')}")
