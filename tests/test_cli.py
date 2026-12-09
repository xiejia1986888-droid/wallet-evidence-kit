import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.__main__ import main  # noqa: E402

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
WALLETS = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f,0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8"


def test_steps_3_to_4_from_the_command_line(tmp_path):
    bal, log = str(tmp_path / "b.csv"), str(tmp_path / "e.jsonl")
    assert main(["crosscheck", "--source-a", f"{EX}/fixture_chain.json", "--source-b", f"{EX}/fixture_chain_b.json",
                 "--wallets", WALLETS, "--period-end", "2026-12-31", "--by", "T", "--out", bal, "--log", log]) == 0
    assert main(["reconcile", "--balances", bal, "--ledger", f"{EX}/ledger_balances.csv", "--by", "T",
                 "--out", str(tmp_path / "r.csv"), "--log", log]) == 0
    assert main(["transactions", "--wallets", WALLETS, "--transfers", f"{EX}/fixture_chain.json",
                 "--period-start", "2026-01-01", "--period-end", "2026-12-31",
                 "--ledger", f"{EX}/ledger_transactions.csv", "--by", "T", "--out", str(tmp_path / "t.csv"),
                 "--log", log]) == 0
    with open(tmp_path / "r.csv", newline="") as f:
        statuses = [r["status"] for r in csv.DictReader(f)]
    assert statuses.count("Difference") == 1
    with open(log) as f:
        steps = [json.loads(line)["step"] for line in f]
    assert steps[0] == "3+ Two sources compared" and "4b Transfer match" in steps
