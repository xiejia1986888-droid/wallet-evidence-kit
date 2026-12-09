"""Step 3+: read the same cut-off block from two independent sources.

Step 3 reads the chain directly, but always through a middleman: the node
provider. One provider could be wrong, out of date, or (in a bad case) feed
made-up data. So we ask a second, independent provider for the same thing:

1. Each source finds its own cut-off block. They must agree on the number.
2. The block hash must be the same in both. A block hash fingerprints the
   whole block, so a match means both sources describe the same chain.
3. Every balance must be the same in both.

Only if all three hold does the check pass. Any difference is listed.
"""

from dataclasses import asdict, dataclass, field

from .balance import balances_at_block, period_end_timestamp
from .chain import find_block_at


@dataclass
class CrossCheckResult:
    source_a: str
    source_b: str
    block_a: int
    block_b: int
    hash_a: str
    hash_b: str
    same_block: bool
    same_hash: bool
    same_balances: bool
    passed: bool
    differences: list = field(default_factory=list)
    note: str = ""

    def to_dict(self):
        return asdict(self)


def cross_check(source_a, source_b, wallets, period_end, tz="UTC", tokens=("USDC",), token_map=None):
    """Read the cut-off balances from two sources and compare them.

    Returns (CrossCheckResult, lines_from_a). Use lines_from_a as the step 3
    balances only when the result passed.
    """
    if source_a.label == source_b.label:
        raise ValueError("the two sources are the same; use two different providers")

    cutoff = period_end_timestamp(period_end, tz)
    cutoff_local = f"{period_end} 23:59:59 {tz}"
    blk_a = find_block_at(source_a, cutoff)
    blk_b = find_block_at(source_b, cutoff)

    same_block = blk_a["number"] == blk_b["number"]
    # Compare hashes at the block source A chose, so a wrong cut-off and a
    # wrong hash are reported separately.
    try:
        hash_b_at_a = source_b.block(blk_a["number"])["hash"]
    except Exception:  # source B does not have that block at all
        hash_b_at_a = "not available"
    same_hash = hash_b_at_a.lower() == blk_a["hash"].lower()

    lines_a = balances_at_block(source_a, wallets, blk_a, tokens, token_map, cutoff_local)
    lines_b = balances_at_block(source_b, wallets, {**blk_a, "hash": hash_b_at_a}, tokens, token_map,
                                cutoff_local)
    differences = []
    for la, lb in zip(lines_a, lines_b):
        if la.raw_units != lb.raw_units:
            differences.append({"wallet": la.wallet, "asset": la.asset,
                                "balance_a": la.balance, "balance_b": lb.balance})
    same_balances = not differences

    passed = same_block and same_hash and same_balances
    if passed:
        note = f"Both sources agree on block {blk_a['number']}, its hash and every balance."
    else:
        problems = []
        if not same_block:
            problems.append(f"cut-off block differs ({blk_a['number']} vs {blk_b['number']})")
        if not same_hash:
            problems.append("block hash differs")
        if not same_balances:
            problems.append(f"{len(differences)} balance(s) differ")
        note = "Do not rely on step 3 yet: " + "; ".join(problems) + ". Find out why before going on."

    result = CrossCheckResult(source_a.label, source_b.label, blk_a["number"], blk_b["number"],
                              blk_a["hash"], hash_b_at_a, same_block, same_hash, same_balances, passed,
                              differences, note)
    return result, lines_a
