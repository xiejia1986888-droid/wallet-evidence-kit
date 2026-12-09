"""Step 1: the auditor issues a challenge message for one wallet.

The message names the entity, the wallet and the period end, and carries a
random nonce, so an old signature cannot be reused. It also states a deadline:
by default the signature must come back within 8 hours. A short window makes
it hard to borrow a wallet in time.
"""

import hashlib
import secrets
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

from eth_utils import is_address, to_checksum_address

DEFAULT_WINDOW_HOURS = 8


def _iso(dt):
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()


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
    window_hours: float = DEFAULT_WINDOW_HOURS
    expires_at: str = ""
    announced: bool = True          # False = surprise test, no advance notice
    extensions: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @property
    def deadline(self):
        """The deadline that applies now, after any extensions."""
        last = self.extensions[-1]["new_expires_at"] if self.extensions else self.expires_at
        return datetime.fromisoformat(last) if last else None


def build_message(entity, wallet, period_end, issued_at, expires_at, nonce):
    return (
        "Audit wallet control check\n"
        f"Entity: {entity}\n"
        f"Wallet: {wallet}\n"
        f"Period end: {period_end}\n"
        f"Issued: {issued_at}\n"
        f"Respond by: {expires_at}\n"
        f"Nonce: {nonce}\n"
        "By signing this message, the signer shows they control this wallet.\n"
        "Signing does not move any funds."
    )


def make_challenge(entity, wallet, period_end, issued_by, nonce=None, issued_at=None,
                   window_hours=DEFAULT_WINDOW_HOURS, announced=True):
    """Create a challenge for one wallet.

    entity        name of the audited entity
    wallet        0x... address the entity says it controls
    period_end    YYYY-MM-DD, the balance date being audited
    issued_by     who issued the challenge (the auditor, not the client)
    window_hours  how long the entity has to sign (default 8)
    announced     False for a surprise test with no advance notice
    """
    if not entity.strip():
        raise ValueError("entity is empty")
    if not is_address(wallet):
        raise ValueError(f"not a valid Ethereum address: {wallet}")
    datetime.strptime(period_end, "%Y-%m-%d")  # raises if the date is wrong
    if window_hours <= 0:
        raise ValueError("window_hours must be more than 0")

    wallet = to_checksum_address(wallet)
    nonce = nonce or secrets.token_hex(16)
    issued = datetime.fromisoformat(issued_at) if issued_at else datetime.now(timezone.utc)
    if issued.tzinfo is None:
        issued = issued.replace(tzinfo=timezone.utc)
    issued_at, expires_at = _iso(issued), _iso(issued + timedelta(hours=window_hours))
    message = build_message(entity.strip(), wallet, period_end, issued_at, expires_at, nonce)
    digest = hashlib.sha256(message.encode("utf-8")).hexdigest()
    return Challenge(entity.strip(), wallet, period_end, issued_at, issued_by, nonce, message, digest,
                     window_hours, expires_at, announced)


def extend_challenge(challenge, extra_hours, reason, approved_by):
    """Give more time, for example for a cold wallet in a safe or a multi-signature wallet.

    The signed text does not change. The reason and the approver are kept, so
    the reviewer can judge whether the extra time was reasonable.
    """
    if not reason.strip():
        raise ValueError("an extension needs a reason")
    new = challenge.deadline + timedelta(hours=extra_hours)
    challenge.extensions.append({
        "extra_hours": extra_hours,
        "reason": reason.strip(),
        "approved_by": approved_by,
        "new_expires_at": _iso(new),
    })
    return challenge


def challenge_from_dict(d):
    return Challenge(**{k: d[k] for k in Challenge.__dataclass_fields__ if k in d})
