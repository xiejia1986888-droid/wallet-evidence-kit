"""Step 4b+: the rollforward proves the transfer list is complete (or shows that it is not)."""

import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.__main__ import main  # noqa: E402
from wek.chain import FixtureSource  # noqa: E402
from wek.log import EvidenceLog, workpaper_markdown  # noqa: E402
from wek.rollforward import opening_cutoff, rollforward  # noqa: E402
from wek.transfers import Transfer, transfers_from_fixture  # noqa: E402

HERE = os.path.dirname(__file__)
FIXTURE = os.path.join(HERE, "..", "examples", "fixture_chain.json")
W1 = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f"
W2 = "0xE853702970B859EDA7c9dfcd37Fe8FF730EfcCe8"


def _run(transfers, wallets=(W1, W2)):
    src = FixtureSource(FIXTURE)
    return rollforward(src, list(wallets), transfers, "2026-01-01", "2026-12-31", "UTC", tokens=("USDC",))


def _by(rows):
    return {(r.wallet, r.asset): r for r in rows}


def test_opening_cutoff_is_the_moment_before_the_period():
    day, ts = opening_cutoff("2026-01-01", "UTC")
    assert day == "2025-12-31" and ts == 1767225599
    # Cayman is UTC-5, so its opening moment is five hours later in UTC
    assert opening_cutoff("2026-01-01", "America/Cayman")[1] == 1767225599 + 5 * 3600


def test_complete_list_rolls_forward():
    open_blk, close_blk, rows = _run(transfers_from_fixture(FixtureSource(FIXTURE)))
    assert open_blk["number"] == 21525000 and close_blk["number"] == 24000004
    assert all(r.status == "Rolls forward" for r in rows), [r.to_dict() for r in rows]
    eth = _by(rows)[(W1, "ETH")]
    assert (eth.opening, eth.money_in, eth.money_out, eth.closing) == ("0", "15", "2.5", "12.5")


def test_deposit_after_cut_off_does_not_break_it():
    # the fixture has 1,000,000 USDC arriving one block after the cut-off; it is outside the period
    _, _, rows = _run(transfers_from_fixture(FixtureSource(FIXTURE)))
    assert _by(rows)[(W1, "USDC")].money_in == "350000"


def test_missing_transfer_is_caught():
    full = transfers_from_fixture(FixtureSource(FIXTURE))
    partial = [t for t in full if not (t.asset == "USDC" and t.amount == "100000" and t.receiver == W1)]
    _, _, rows = _run(partial)
    usdc = _by(rows)[(W1, "USDC")]
    assert usdc.status == "Does not roll forward"
    assert usdc.difference == "100000" and "transfer in is missing" in usdc.note
    # the other lines still roll
    assert _by(rows)[(W1, "ETH")].status == "Rolls forward"


def test_missing_outgoing_transfer_is_caught():
    full = transfers_from_fixture(FixtureSource(FIXTURE))
    partial = [t for t in full if not (t.asset == "ETH" and t.amount == "2.5")]
    _, _, rows = _run(partial)
    eth = _by(rows)[(W1, "ETH")]
    assert eth.status == "Does not roll forward" and eth.difference == "-2.5"
    assert "less ETH" in eth.note


def test_fees_from_the_export_are_taken_off_once_per_transaction():
    full = transfers_from_fixture(FixtureSource(FIXTURE))
    # the chain was made without fees, so add a fee to the export and to the closing balance view:
    # give the 2.5 ETH payment a 0.01 fee, appearing on two rows of the same transaction
    out = []
    for t in full:
        if t.asset == "ETH" and t.amount == "2.5":
            t = Transfer(t.tx_hash, t.block, t.time, t.asset, t.sender, t.receiver, t.amount, t.source, "0.01")
            out.append(Transfer(t.tx_hash, t.block, t.time, "USDC", t.sender, t.receiver, "0", t.source, "0.01"))
        out.append(t)
    _, _, rows = _run(out)
    eth = _by(rows)[(W1, "ETH")]
    assert eth.fees == "0.01" and eth.expected_closing == "12.49"
    # the pretend chain has no fees, so now the chain shows 0.01 more than expected
    assert eth.difference == "0.01"


def test_no_fees_hint_only_when_chain_holds_less():
    full = transfers_from_fixture(FixtureSource(FIXTURE))
    # chain holds LESS than the list explains: fees are a likely reason, so the hint is given
    fake_in = full + [Transfer("0xfeed", 23000000, "2026-08-20T00:00:00+00:00", "ETH", "0x" + "33" * 20, W1,
                               "1", "test")]
    eth = _by(_run(fake_in)[2])[(W1, "ETH")]
    assert eth.difference == "-1" and "gives no fees" in eth.note
    # chain holds MORE than the list explains: fees cannot be the reason, so no hint
    missing_in = [t for t in full if not (t.asset == "ETH" and t.amount == "5")]
    eth = _by(_run(missing_in)[2])[(W1, "ETH")]
    assert eth.difference == "5" and "gives no fees" not in eth.note


def test_cli_rollforward_writes_csv_log_and_workpaper(tmp_path):
    out, log = tmp_path / "roll.csv", tmp_path / "ev.jsonl"
    code = main(["rollforward", "--source", FIXTURE, "--wallets", f"{W1},{W2}", "--transfers", FIXTURE,
                 "--period-start", "2026-01-01", "--period-end", "2026-12-31", "--by", "Tester",
                 "--out", str(out), "--log", str(log)])
    assert code == 0
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 4 and {r["status"] for r in rows} == {"Rolls forward"}
    entries = EvidenceLog(str(log)).read()
    assert all(e["step"] == "4b+ Rollforward" and not e["needs_review"] for e in entries)
    md = workpaper_markdown(entries, rollforward=rows, assertions=True)
    assert "Step 4b+: rollforward" in md and "4b+ Rollforward" in md


def test_cli_reads_fee_column_from_csv(tmp_path):
    full = json.load(open(FIXTURE))["transfers"]
    path = tmp_path / "export.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["tx_hash", "block", "time", "asset", "from", "to", "amount", "fee"])
        w.writeheader()
        for t in full:
            w.writerow({**t, "fee": "0.002" if t["from"].lower() == W1.lower() else ""})
    out = tmp_path / "roll.csv"
    main(["rollforward", "--source", FIXTURE, "--wallets", W1, "--transfers", str(path),
          "--period-start", "2026-01-01", "--period-end", "2026-12-31", "--by", "Tester", "--out", str(out)])
    eth = [r for r in csv.DictReader(open(out)) if r["asset"] == "ETH"][0]
    # two transactions sent by W1 in 2026 (USDC out in August, ETH out in September)
    assert eth["fees"] == "0.004"


def test_eth_not_tested_when_list_has_no_eth():
    tokens_only = [t for t in transfers_from_fixture(FixtureSource(FIXTURE)) if t.asset != "ETH"]
    rows = _by(_run(tokens_only)[2])
    assert rows[(W1, "ETH")].status == "Not tested" and "explorer" in rows[(W1, "ETH")].note
    assert rows[(W1, "USDC")].status == "Rolls forward"
