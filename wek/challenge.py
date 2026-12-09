"""Step 1: the auditor issues a challenge message for one wallet.

The message names the entity, the wallet and the period end, and carries a
random nonce. The nonce stops anyone from reusing an old signature.
"""

import hashlib
import secrets
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from eth_utils import is_address, to_checksum_address


@dataclass
class Challenge:
    entity: str
    wallet: str
    period_end: str
    issued_at: str
    issued_by: str
    nonce: str
    message: str
    message_sha256: str

    def to_dict(self):
        return asdict(self)


def build_message(entity, wallet, period_end, issued_at, nonce):
    return (
        "Audit wallet control check\n"
        f"Entity: {entity}\n"
        f"Wallet: {wallet}\n"
        f"Period end: {period_end}\n"
        f"Issued: {issued_at}\n"
        f"Nonce: {nonce}\n"
        "By signing this message, the signer shows they control this wallet.\n"
        "Signing does not move any funds."
    )


def make_challenge(entity, wallet, period_end, issued_by, nonce=None, issued_at=None):
    """Create a challenge for one wallet.

    entity      name of the audited entity
    wallet      0x... address the entity says it controls
    period_end  YYYY-MM-DD, the balance date being audited
    issued_by   who issued the challenge (the auditor, not the client)
    """
    if not entity.strip():
        raise ValueError("entity is empty")
    if not is_address(wallet):
        raise ValueError(f"not a valid Ethereum address: {wallet}")
    datetime.strptime(period_end, "%Y-%m-%d")  # raises if the date is wrong

    wallet = to_checksum_address(wallet)
    nonce = nonce or secrets.token_hex(16)
    issued_at = issued_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    message = build_message(entity.strip(), wallet, period_end, issued_at, nonce)
    digest = hashlib.sha256(message.encode("utf-8")).hexdigest()
    return Challenge(entity.strip(), wallet, period_end, issued_at, issued_by, nonce, message, digest)
