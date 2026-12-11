"""Block explorer exports: tested on REAL files.

tests/data holds two real CSV exports from a block explorer for the Ethereum
staking deposit contract (a public contract that belongs to no company or
person), December 2025, plus block times and balances read from two node
providers. See docs/real-node-trial.md, follow-up of 11 December 2026.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.__main__ import main  # noqa: E402
from wek.chain import FixtureSource  # noqa: E402
from wek.explorer import INTERNAL, NORMAL, coverage_notes, is_explorer_export, load_explorer_export  # noqa: E402
from wek.rollforward import rollforward  # noqa: E402

D = os.path.join(os.path.dirname(__file__), "data")
NORMAL_CSV = os.path.join(D, "real_explorer_normal_dec2025.csv.gz")
INTERNAL_CSV = os.path.join(D, "real_explorer_internal_dec2025.csv.gz")
CHAIN = os.path.join(D, "real_deposit_contract_dec2025.json")
W = "0x00000000219ab540356cBB839Cbe05303d7705Fa"


def test_both_tables_are_recognised():
    assert is_explorer_export(NORMAL_CSV) and is_explorer_export(INTERNAL_CSV)
    assert load_explorer_export(NORMAL_CSV)[1].kind == NORMAL
    assert load_explorer_export(INTERNAL_CSV)[1].kind == INTERNAL


def test_cut_off_file_is_flagged():
    _, info = load_explorer_export(NORMAL_CSV)
    assert info.lines == 5000
    assert any("exactly 5,000 lines" in n for n in info.notes)
    assert any("ends on 2025-12-23" in n for n in coverage_notes(info, "2025-12-01", "2025-12-31"))


def test_failed_lines_are_left_out_and_listed():
    rows, info = load_explorer_export(NORMAL_CSV)
    assert info.used == 4997 and len(info.failed) == 3
    assert sorted(f["amount"] for f in info.failed)[-1] == "32"
    _, info_i = load_explorer_export(INTERNAL_CSV)
    assert len(info_i.failed) == 1 and info_i.failed[0]["amount"] == "32"


def test_equal_lines_in_one_transaction_are_all_kept():
    rows, _ = load_explorer_export(INTERNAL_CSV)
    tx = [r for r in rows if r.tx_hash.startswith("0xd5d546212b")]
    assert len(tx) == 150 and {r.amount for r in tx} == {"32"}


def _roll(files, end):
    rows = []
    for f in files:
        rows += load_explorer_export(f)[0]
    return rollforward(FixtureSource(CHAIN), [W], rows, "2025-12-01", end, "UTC", tokens=())[2][0]


def test_both_tables_roll_forward_exactly():
    r = _roll([NORMAL_CSV, INTERNAL_CSV], "2025-12-07")
    assert r.status == "Rolls forward" and r.difference == "0"
    assert r.money_in == "270574.747281233"


def test_one_table_alone_does_not():
    r = _roll([NORMAL_CSV], "2025-12-07")
    assert r.status == "Does not roll forward"
    assert r.difference == "167616.792329658"      # what the internal table holds for 1-7 December


def test_cli_explorer_and_rollforward(tmp_path, capsys):
    out = tmp_path / "clean.csv"
    assert main(["explorer", "--transfers", NORMAL_CSV, "--transfers", INTERNAL_CSV, "--period-start", "2025-12-01",
                 "--period-end", "2025-12-31", "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "exactly 5,000 lines" in text and "ends on 2025-12-07" in text
    assert len(list(csv.DictReader(open(out)))) == 4997 + 3533
    rf = tmp_path / "rf.csv"
    assert main(["rollforward", "--source", CHAIN, "--wallets", W, "--transfers", NORMAL_CSV, "--transfers",
                 INTERNAL_CSV, "--period-start", "2025-12-01", "--period-end", "2025-12-07", "--tokens", "",
                 "--by", "Tester", "--out", str(rf)]) == 0
    assert list(csv.DictReader(open(rf)))[0]["status"] == "Rolls forward"
