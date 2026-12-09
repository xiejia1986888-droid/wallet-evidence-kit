import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.chain import FixtureSource  # noqa: E402
from wek.crosscheck import cross_check  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "examples", "fixture_chain.json")
W1 = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"


def load(name):
    with open(FIXTURE, encoding="utf-8") as f:
        d = json.load(f)
    d["name"] = name
    return d


def test_two_sources_that_agree_pass():
    a, b = FixtureSource(load("provider A")), FixtureSource(load("provider B"))
    r, lines = cross_check(a, b, [W1], "2026-12-31")
    assert r.passed and r.same_block and r.same_hash and r.same_balances
    assert [ln.balance for ln in lines] == ["12.5", "250000"]


def test_different_balance_fails_and_is_listed():
    d = load("provider B")
    d["balances"]["24000000"][W1.lower()][USDC] = "999000000"   # B reports 999 USDC
    r, _ = cross_check(FixtureSource(load("provider A")), FixtureSource(d), [W1], "2026-12-31")
    assert not r.passed and r.same_hash and not r.same_balances
    assert r.differences == [{"wallet": W1, "asset": "USDC", "balance_a": "250000", "balance_b": "999"}]


def test_different_block_hash_fails():
    d = load("provider B")
    d["blocks"][4]["hash"] = "0x" + "ab" * 32      # block 24000004 is the cut-off block
    r, _ = cross_check(FixtureSource(load("provider A")), FixtureSource(d), [W1], "2026-12-31")
    assert not r.passed and not r.same_hash and "hash differs" in r.note


def test_stale_provider_picks_a_different_cutoff_block():
    d = load("provider B")
    d["blocks"] = [b for b in d["blocks"] if b["number"] != 24000004]   # B is missing the last block
    r, _ = cross_check(FixtureSource(load("provider A")), FixtureSource(d), [W1], "2026-12-31")
    assert not r.same_block and not r.passed


def test_same_source_twice_is_refused():
    a = FixtureSource(load("provider A"))
    with pytest.raises(ValueError):
        cross_check(a, FixtureSource(copy.deepcopy(load("provider A"))), [W1], "2026-12-31")
