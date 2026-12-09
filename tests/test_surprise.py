import os
import sys
from datetime import datetime, timedelta

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.challenge import extend_challenge, make_challenge  # noqa: E402
from wek.surprise import pick_surprise_tests, slow_reply  # noqa: E402
from wek.verify import verify_signature  # noqa: E402

ISSUED = "2027-03-10T14:00:00+00:00"


def sign(acct, text):
    return acct.sign_message(encode_defunct(text=text)).signature.hex()


def at(hours):
    return (datetime.fromisoformat(ISSUED) + timedelta(hours=hours)).isoformat()


def test_default_window_is_8_hours_and_in_message():
    c = make_challenge("Test Ltd", Account.create().address, "2026-12-31", "Auditor", issued_at=ISSUED)
    assert c.window_hours == 8
    assert c.expires_at == "2027-03-10T22:00:00+00:00"
    assert "Respond by: 2027-03-10T22:00:00+00:00" in c.message


def test_reply_within_window_passes_and_records_minutes():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor", issued_at=ISSUED, announced=False)
    r = verify_signature(c, c.message, sign(a, c.message), received_at=at(0.5))
    assert r.passed and r.on_time and r.response_minutes == 30.0 and r.announced is False


def test_late_reply_fails_even_with_right_wallet():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor", issued_at=ISSUED)
    r = verify_signature(c, c.message, sign(a, c.message), received_at=at(9))
    assert r.signature_matches_wallet and not r.on_time and not r.passed


def test_extension_needs_reason_and_moves_deadline():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor", issued_at=ISSUED)
    with pytest.raises(ValueError):
        extend_challenge(c, 16, " ", "Manager")
    extend_challenge(c, 16, "Cold wallet kept in a bank safe", "Audit manager")
    r = verify_signature(c, c.message, sign(a, c.message), received_at=at(20))
    assert r.passed
    assert c.extensions[0]["reason"] == "Cold wallet kept in a bank safe"


def test_pick_surprise_tests_unique_and_in_range():
    picks = pick_surprise_tests(["0xA", "0xB"], "2027-03-01", "2027-03-31", 5)
    assert len(picks) == 5 == len(set(picks))
    assert all("2027-03-01" <= d <= "2027-03-31" for _, d in picks)
    with pytest.raises(ValueError):
        pick_surprise_tests(["0xA"], "2027-03-01", "2027-03-02", 3)


def test_slow_reply_flag():
    assert slow_reply([20, 30, 25], 420)        # 7 hours vs usual 25 minutes
    assert not slow_reply([20, 30, 25], 50)     # a bit slower, under the floor
    assert not slow_reply([], 400)              # no history yet
