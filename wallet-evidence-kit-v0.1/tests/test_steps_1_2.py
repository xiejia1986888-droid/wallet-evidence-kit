import os
import sys

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.challenge import make_challenge  # noqa: E402
from wek.verify import verify_signature  # noqa: E402


def sign(acct, text):
    return acct.sign_message(encode_defunct(text=text)).signature.hex()


def test_right_wallet_passes():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor")
    r = verify_signature(c, c.message, sign(a, c.message))
    assert r.passed and r.recovered_address == a.address


def test_other_wallet_fails():
    a, b = Account.create(), Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor")
    r = verify_signature(c, c.message, sign(b, c.message))
    assert not r.passed and not r.signature_matches_wallet


def test_changed_text_fails():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor")
    old = c.message.replace(c.nonce, "f" * 32)
    r = verify_signature(c, old, sign(a, old))
    assert not r.passed and not r.message_matches_challenge


def test_garbage_signature_fails_without_crashing():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address, "2026-12-31", "Auditor")
    r = verify_signature(c, c.message, "0x1234")
    assert not r.passed


def test_lowercase_address_accepted():
    a = Account.create()
    c = make_challenge("Test Ltd", a.address.lower(), "2026-12-31", "Auditor")
    assert c.wallet == a.address


@pytest.mark.parametrize("wallet,date", [("0xnot-an-address", "2026-12-31"), (None, "31/12/2026")])
def test_bad_input_rejected(wallet, date):
    wallet = wallet or Account.create().address
    with pytest.raises(ValueError):
        make_challenge("Test Ltd", wallet, date, "Auditor")
