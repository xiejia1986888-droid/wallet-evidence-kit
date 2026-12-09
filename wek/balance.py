"""Step 3: read each wallet's balance at the last block of the period.

The cut-off is the end of the period-end day (23:59:59) in the time zone the
entity reports in. We find the last block at or before that moment and read
balances there. Block number, block hash, time and source go into the log.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from eth_utils import to_checksum_address

from .chain import find_block_at

# Well-known token contracts on Ethereum mainnet. Add more as needed.
TOKENS = {
    "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
    "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
}


def period_end_timestamp(period_end, tz="UTC"):
    """End of the period-end day in the given time zone, as a Unix timestamp."""
    day = datetime.strptime(period_end, "%Y-%m-%d")
    local = day.replace(hour=23, minute=59, second=59, tzinfo=ZoneInfo(tz))
    return int(local.timestamp())


@dataclass
class BalanceLine:
    wallet: str
    asset: str
    balance: str
    raw_units: int
    decimals: int
    block_number: int
    block_hash: str
    block_time_utc: str
    cutoff_local: str
    source: str

    def to_dict(self):
        return asdict(self)


def balances_at_block(source, wallets, blk, tokens=("USDC",), token_map=None, cutoff_local=""):
    """Read ETH and token balances for each wallet at one given block."""
    token_map = {**TOKENS, **(token_map or {})}
    block_time = datetime.fromtimestamp(blk["timestamp"], timezone.utc).isoformat()
    lines = []
    for w in wallets:
        w = to_checksum_address(w)
        wei = source.eth_balance(w, blk["number"])
        lines.append(BalanceLine(w, "ETH", _fmt(Decimal(wei) / Decimal(10) ** 18), wei, 18,
                                 blk["number"], blk["hash"], block_time, cutoff_local, source.label))
        for sym in tokens:
            addr = token_map[sym]
            dec = source.token_decimals(addr, blk["number"])
            units = source.token_balance(addr, w, blk["number"])
            lines.append(BalanceLine(w, sym, _fmt(Decimal(units) / Decimal(10) ** dec), units, dec,
                                     blk["number"], blk["hash"], block_time, cutoff_local, source.label))
    return lines


def _fmt(d):
    """Plain decimal text without trailing zeros, e.g. 12.5 not 12.500000000000000000."""
    s = format(d.normalize(), "f")
    return s


def read_balances(source, wallets, period_end, tz="UTC", tokens=("USDC",), token_map=None):
    """Return the cut-off block and one BalanceLine per wallet and asset (ETH plus each token)."""
    cutoff = period_end_timestamp(period_end, tz)
    blk = find_block_at(source, cutoff)
    lines = balances_at_block(source, wallets, blk, tokens, token_map, f"{period_end} 23:59:59 {tz}")
    return blk, lines
