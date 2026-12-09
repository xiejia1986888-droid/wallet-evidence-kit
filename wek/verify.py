"""Step 2: check the signature that comes back.

We recover the address from the signature and compare it with the wallet in
the challenge. We also check the signature came back before the deadline, and
record how long the reply took. The private key is never needed and no funds
move.
"""

import hashlib
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_checksum_address

from .challenge import challenge_from_dict


@dataclass
class VerifyResult:
    wallet: str
    recovered_address: str | None
    message_matches_challenge: bool
    signature_matches_wallet: bool
    on_time: bool
    response_minutes: float | None
    announced: bool
    passed: bool
    note: str

    def to_dict(self):
        return asdict(self)


def verify_signature(challenge, signed_message, signature, received_at=None):
    """Check one signed challenge.

    challenge       the Challenge (or its dict) the auditor issued
    signed_message  the exact text the client signed
    signature       0x... hex signature from the wallet
    received_at     when the auditor received it (ISO time); default now
    """
    c = challenge_from_dict(challenge) if isinstance(challenge, dict) else challenge
    wallet = to_checksum_address(c.wallet)

    received = datetime.fromisoformat(received_at) if received_at else datetime.now(timezone.utc)
    if received.tzinfo is None:
        received = received.replace(tzinfo=timezone.utc)
    issued = datetime.fromisoformat(c.issued_at)
    minutes = round((received - issued).total_seconds() / 60, 1)
    deadline = c.deadline
    on_time = deadline is None or received <= deadline

    same_text = hashlib.sha256(signed_message.encode("utf-8")).hexdigest() == c.message_sha256

    try:
        recovered = to_checksum_address(
            Account.recover_message(encode_defunct(text=signed_message), signature=signature))
    except Exception as exc:  # a broken signature should fail, not crash
        return VerifyResult(wallet, None, same_text, False, on_time, minutes, c.announced, False,
                            f"Signature could not be read: {exc}")

    matches = recovered == wallet
    if not same_text:
        note = "The signed text is not the challenge we issued. Ask for a new signature."
    elif not matches:
        note = "The signature came from a different wallet."
    elif not on_time:
        note = f"Signed by the right wallet, but {minutes} minutes after issue, past the deadline."
    elif c.extensions and minutes > c.window_hours * 60:
        note = (f"Control shown in {minutes} minutes, within the extended deadline. "
                "Reviewer: check the reason for the extension.")
    else:
        note = f"Control shown: the wallet signed our challenge in {minutes} minutes."
    passed = same_text and matches and on_time
    return VerifyResult(wallet, recovered, same_text, matches, on_time, minutes, c.announced, passed, note)
