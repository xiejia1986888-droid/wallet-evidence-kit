"""Step 4b-: the client's own transfer list, tested against the auditor's chain list."""

import csv
import os
import sys

import pytest
from eth_utils import to_checksum_address

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.__main__ import main  # noqa: E402
from wek.chain import FixtureSource  # noqa: E402
from wek.clientlist import (check_client_file, compare_lists, load_client_list, parse_map,  # noqa: E402
                            summarise)
from wek.transfers import transfers_from_fixture  # noqa: E402

HERE = os.path.dirname(__file__)
EX = os.path.join(HERE, "..", "examples")
FIXTURE = os.path.join(EX, "fixture_chain.json")
CLIENT = os.path.join(EX, "client_transfer_list.csv")
MAP = ("tx_hash=Transaction Hash,time=Date (Local),asset=Currency,from=From Address,to=To Address,"
       "amount=Quantity")
W1 = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f"
W2 = "0xE853702970B859EDA7c9dfcd37Fe8FF730EfcCe8"
P = ("2026-01-01", "2026-12-31")


def chain():
    return transfers_from_fixture(FixtureSource(FIXTURE))


def client(tz="America/Cayman"):
    return load_client_list(CLIENT, parse_map(MAP), tz, parse_map("USD Coin=USDC"))


def test_column_map_and_formats_are_read():
    c = client()
    assert len(c) == 7
    first = c[0]
    assert first.time == "2026-02-03T10:15:00+00:00"     # 05:15 Cayman time = 10:15 UTC
    assert first.amount == "6"
    assert any(t.asset == "USDC" and t.amount == "250000" for t in c)   # "250,000.00", "USD Coin"


def test_missing_column_gives_a_clear_message():
    with pytest.raises(ValueError, match="Use --map"):
        load_client_list(CLIENT)


def test_every_planted_problem_is_found():
    res = compare_lists(chain(), client(), [W1, W2], *P)
    by = {(r.status, r.asset, r.direction, r.wallet) for r in res}
    assert ("Not found on chain", "USDC", "in", W1) in by           # the 50,000 USDC that never happened
    assert ("Missing from client list", "USDC", "in", W1) in by     # August in ...
    assert ("Missing from client list", "USDC", "out", W1) in by    # ... and out, both left out
    assert ("Amount differs", "ETH", "out", W1) in by               # 2.5 booked as 2.05
    assert ("Merged or split lines", "ETH", "in", W1) in by         # 10 ETH shown as 6 + 4
    cp = [r for r in res if r.status == "Counterparty differs"]
    assert len(cp) == 1 and cp[0].client_counterparty.lower() == "0xcbb53e6786801ac0fc1c284bbf19dd9dc2ed96d0"
    assert summarise(res)["Matched"] == 2


def test_wrong_time_zone_shows_whole_hours():
    res = compare_lists(chain(), client(tz="UTC"), [W1, W2], *P)
    t = [r for r in res if r.status == "Time differs"]
    assert t and all("5 hour(s) apart" in r.note for r in t)


def test_deposit_after_cut_off_is_not_expected_in_the_client_list():
    res = compare_lists(chain(), client(), [W1, W2], *P)
    assert not any(r.chain_amount == "1000000" for r in res)


def test_file_checks_find_a_file_cut_short_and_missing_wallets(tmp_path):
    path = tmp_path / "short.csv"
    rows = list(csv.DictReader(open(CLIENT, encoding="utf-8")))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows([r for r in rows if r["Date (Local)"] < "2026-07-01"] + [rows[0]])   # first half + a repeat
    c = load_client_list(str(path), parse_map(MAP), "America/Cayman", parse_map("USD Coin=USDC"))
    fc = check_client_file(c, [W1, W2], *P, chain=chain())
    assert not fc.covers_period and any("stops earlier" in n for n in fc.notes)
    assert fc.wallets_without_lines == [to_checksum_address(W2)]
    assert fc.duplicate_lines == 1


def test_lines_without_hash_are_matched_loosely(tmp_path):
    path = tmp_path / "nohash.csv"
    with open(path, "w", newline="") as f:
        f.write("tx_hash,time,asset,from,to,amount\n")
        f.write(f",2026-06-21 09:00:00,ETH,0xC7Be8c8166b4895567898EE6A82e4131cEE33cef,{W1},5\n")
    res = compare_lists(chain(), load_client_list(str(path)), [W1], *P)
    hit = [r for r in res if r.asset == "ETH" and r.direction == "in" and r.chain_amount == "5"][0]
    assert hit.status == "Matched" and "no hash" in hit.note


def test_cli_clientlist(tmp_path):
    out, log = tmp_path / "check.csv", tmp_path / "ev.jsonl"
    code = main(["clientlist", "--wallets", f"{W1},{W2}", "--transfers", FIXTURE, "--client", CLIENT,
                 "--map", MAP, "--client-tz", "America/Cayman", "--asset-map", "USD Coin=USDC",
                 "--period-start", P[0], "--period-end", P[1], "--by", "Tester", "--out", str(out),
                 "--log", str(log)])
    assert code == 0
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 8 and sum(r["status"] == "Matched" for r in rows) == 2
