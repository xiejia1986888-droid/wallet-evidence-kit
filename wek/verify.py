"""Step 2: check the signature that comes back.

We recover the address from the signature and compare it with the wallet in
the challenge. The private key is never needed and no funds move.
"""

import hashlib
from dataclasses import asdict, dataclass

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_checksum_address


@dataclass
class VerifyResult:
    wallet: str
    recovered_address: str | None
    message_matches_challenge: bool
    signature_matches_wallet: bool
    passed: bool
    note: str

    def to_dict(self):
        return asdict(self)


def verify_signature(challenge, signed_message, signature):
    """Check one signed challenge.

    challenge       the Challenge (or its dict) the auditor issued
    signed_message  the exact text the client signed
    signature       0x... hex signature from the wallet
    """
    c = challenge if isinstance(challenge, dict) else challenge.to_dict()
    wallet = to_checksum_address(c["wallet"])

    same_text = hashlib.sha256(signed_message.encode("utf-8")).hexdigest() == c["message_sha256"]

    try:
        recovered = Account.recover_message(encode_defunct(text=signed_message), signature=signature)
        recovered = to_checksum_address(recovered)
    except Exception as exc:  # a broken signature should fail, not crash
        return VerifyResult(wallet, None, same_text, False, False, f"Signature could not be read: {exc}")

    matches = recovered == wallet
    if not same_text:
        note = "The signed text is not the challenge we issued. Ask for a new signature."
    elif not matches:
        note = "The signature came from a different wallet."
    else:
        note = "Control shown: the wallet signed our challenge."
    return VerifyResult(wallet, recovered, same_text, matches, same_text and matches, note)
