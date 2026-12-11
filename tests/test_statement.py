"""Step 4c: a custodian's statement against the chain.

The chain side is REAL: a public Uniswap v3 USDC pool (a contract that belongs
to no company or person), December 2025, read from two node providers (block
hashes, times, balances and 182 transfers agreed). The statement is SIMULATED:
built from those real transfers, with five problems planted on purpose.
See docs/custody-trial.md.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.__main__ import main  # noqa: E402
from wek.statement import check_statement, load_statement  # noqa: E402
from decimal import Decimal  # noqa: E402

D = os.path.join(os.path.dirname(__file__), "data")
CHAIN = os.path.join(D, "real_pool_dec2025.json")
TRANSFERS = os.path.join(D, "real_pool_usdc_transfers_dec2025.csv")
STATEMENT = os.path.join(D, "simulated_custodian_statement_dec2025.csv")
P = "0x9febc984504356225405e26833608b17719c82ae"
MAP = "time=Date,type=Description,asset=Asset,amount=Amount,tx_hash=Reference,counterparty=Address,status=Status"


def _run(tmp_path, statement=STATEMENT):
    out = tmp_path / "check.csv"
    log = tmp_path / "log.jsonl"
    rc = main(["statement", "--source", CHAIN, "--wallets", P, "--transfers", TRANSFERS,
               "--statement", str(statement), "--map", MAP, "--asset-map", "USD Coin=USDC",
               "--period-start", "2025-12-01", "--period-end", "2025-12-31", "--by", "test",
               "--log", str(log), "--out", str(out)])
    return rc, list(csv.DictReader(open(out))), log


def test_statement_is_read():
    from wek.clientlist import parse_map
    st = load_statement(STATEMENT, P, parse_map(MAP), asset_map={"USD Coin": "USDC"})
    assert st.opening["USDC"] == Decimal("8735.115339")
    assert st.closing["USDC"] == Decimal("8470.381959")
    assert len(st.pending) == 1 and len(st.off_chain) == 1


def test_every_planted_problem_is_found(tmp_path, capsys):
    rc, rows, log = _run(tmp_path)
    assert rc == 0
    by = {}
    for r in rows:
        by.setdefault(r["status"], []).append(r)
    assert len(by["Matched"]) == 177                      # includes lines with no hash, matched loosely
    assert len(by["Amount differs"]) == 1                 # 28.7516 typed as 25.7516
    assert len(by["Not found on chain"]) == 1             # a 50.00 deposit that never reached the chain
    missing = by["Missing from client list"]
    assert len(missing) == 4                              # one real deposit left off + 3 zero-value lines
    assert sum(Decimal(r["chain_amount"]) for r in missing) == Decimal("19.045711")
    out = capsys.readouterr().out
    assert "difference 78.545711" in out
    assert "Pending out" in out and "Fee on the statement with no transfer" in out
    assert "Differences identified" in out
    assert log.read_text().count("4c Custodian statement vs chain") == 1


def test_differences_add_up_exactly():
    from wek.clientlist import compare_lists, parse_map
    from wek.transfers import load_transfers_csv
    st = load_statement(STATEMENT, P, parse_map(MAP), asset_map={"USD Coin": "USDC"})
    chain = load_transfers_csv(TRANSFERS, "chain")
    res = compare_lists(chain, st.transfers, [P], "2025-12-01", "2025-12-31")
    (c,) = check_statement(st, {"USDC": Decimal("8735.115339")}, {"USDC": Decimal("8548.92767")}, res)
    assert c.unexplained == "0" and c.status == "Differences identified"
    assert sum(Decimal(a) for _, a in c.explained) == Decimal("78.545711")


def test_shared_address_is_flagged(tmp_path, capsys):
    # A statement for one client of an address the custodian shares: opening 3,000 of 8,735.
    rows = list(csv.DictReader(open(STATEMENT)))
    deposits = [r for r in rows if r["Description"] == "Deposit" and r["Reference"]][:5]
    total = Decimal(3000) + sum(Decimal(r["Amount"]) for r in deposits)
    mine = [dict(rows[0], Amount="3000")] + deposits + [dict(rows[-1], Amount=str(total))]
    path = tmp_path / "client_b.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(mine)
    rc, res, _ = _run(tmp_path, path)
    out = capsys.readouterr().out
    assert rc == 0
    assert "Opening balance differs" in out
    assert "chain shows the total, not the entity's share" in out


def test_statement_that_does_not_add_up(tmp_path, capsys):
    rows = list(csv.DictReader(open(STATEMENT)))
    rows[-1]["Amount"] = "9000"
    path = tmp_path / "bad.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    _run(tmp_path, path)
    assert "does not add up" in capsys.readouterr().out
