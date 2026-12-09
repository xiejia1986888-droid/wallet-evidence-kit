import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from wek.balance import read_balances  # noqa: E402
from wek.chain import FixtureSource, RpcSource, TRANSFER_TOPIC  # noqa: E402
from wek.link import check_document, load_known_accounts, trace_funding  # noqa: E402
from wek.reconcile import (AMOUNT_DIFFERS, CHAIN_ONLY, LEDGER_ONLY, MATCHED_HASH, MATCHED_LOOSE,  # noqa: E402
                           load_ledger_balances, load_ledger_transactions, reconcile_balances,
                           reconcile_transactions, summarise)
from wek.transfers import moves_for_wallet, transfers_from_fixture, transfers_from_rpc  # noqa: E402

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
W1 = "0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f"
W2 = "0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8"


def fixture():
    return FixtureSource(os.path.join(EX, "fixture_chain.json"))


def all_moves():
    t = transfers_from_fixture(fixture())
    return [m for w in (W1, W2) for m in moves_for_wallet(t, w, "2026-01-01", "2026-12-31")]


def test_transfer_after_cutoff_is_left_out_of_the_year():
    moves = moves_for_wallet(transfers_from_fixture(fixture()), W1, "2026-01-01", "2026-12-31")
    assert len(moves) == 6
    assert all(m.time < "2027" for m in moves)


def test_moves_rebuild_the_closing_balance():
    moves = moves_for_wallet(transfers_from_fixture(fixture()), W1, "2026-01-01", "2026-12-31")
    eth = sum(Decimal(m.amount) * (1 if m.direction == "in" else -1) for m in moves if m.asset == "ETH")
    assert eth == Decimal("12.5")


def test_closing_balances_show_the_eth_difference():
    _, lines = read_balances(fixture(), [W1, W2], "2026-12-31")
    rec = {(r.wallet, r.asset): r for r in reconcile_balances(lines, load_ledger_balances(
        os.path.join(EX, "ledger_balances.csv")))}
    assert rec[(W1, "ETH")].status == "Difference" and rec[(W1, "ETH")].difference == "-0.45"
    assert rec[(W1, "USDC")].status == "Agreed"
    assert rec[(W2, "ETH")].status == "Agreed"


def test_year_match_finds_every_kind_of_problem():
    ledger = load_ledger_transactions(os.path.join(EX, "ledger_transactions.csv"))
    res = reconcile_transactions(all_moves(), ledger)
    counts = summarise(res)
    assert counts == {MATCHED_HASH: 2, MATCHED_LOOSE: 2, AMOUNT_DIFFERS: 1, CHAIN_ONLY: 2}
    diff = [r for r in res if r.status == AMOUNT_DIFFERS][0]
    assert (diff.on_chain_amount, diff.ledger_amount) == ("2.5", "2.05")
    # the round trip in August: balance agrees, but neither leg is in the books
    assert {(r.direction, r.on_chain_amount) for r in res if r.status == CHAIN_ONLY} == {
        ("in", "100000"), ("out", "100000")}


def test_ledger_line_with_unknown_hash_is_not_matched():
    ledger = [{"date": "2026-05-01", "wallet": W1, "asset": "ETH", "direction": "in",
               "amount": Decimal("1"), "tx_hash": "0x" + "00" * 32, "reference": "made up"}]
    res = reconcile_transactions([], ledger)
    assert res[0].status == LEDGER_ONLY


def test_loose_match_respects_date_window():
    m = moves_for_wallet(transfers_from_fixture(fixture()), W1, "2026-01-01", "2026-12-31")
    ledger = [{"date": "2026-07-15", "wallet": W1, "asset": "ETH", "direction": "in",
               "amount": Decimal("5"), "tx_hash": "", "reference": "booked weeks late"}]
    res = reconcile_transactions(m, ledger, date_window_days=3)
    assert LEDGER_ONLY in {r.status for r in res}


def test_funding_trace_flags_late_unknown_top_up():
    known = load_known_accounts(os.path.join(EX, "known_accounts.csv"))
    tr = trace_funding(all_moves(), W2, known, "2026-12-31")
    assert tr.from_unknown == {"ETH": "3"} and not tr.first_funding_known
    assert "within 30 days" in tr.flags[0]["why"]
    tr1 = trace_funding(all_moves(), W1, known, "2026-12-31")
    assert tr1.first_funding_known and tr1.from_unknown == {"USDC": "100000"}


def test_document_dates_decide_its_weight():
    ok = check_document(W1, "Board minutes", "2026-04-02", True, "Company secretary", "2026-12-31",
                        first_request_date="2027-02-01")
    late = check_document(W1, "Wallet register", "2027-02-05", True, "Finance team", "2026-12-31",
                          first_request_date="2027-02-01")
    wrong = check_document(W1, "Policy", "2026-01-10", False, "Finance team", "2026-12-31")
    assert ok.status.startswith("Supports")
    assert late.status.startswith("Weak: dated after we first asked")
    assert wrong.status.startswith("Does not name")


class LogRpc(RpcSource):
    """A pretend node with one USDC transfer into the wallet at block 7."""

    def __init__(self):
        super().__init__("https://node.example/key")
        self.calls = []

    def _call(self, method, params):
        self.calls.append((method, params))
        if method == "eth_call":
            return hex(6)
        if method == "eth_getBlockByNumber":
            n = int(params[0], 16)
            return {"number": hex(n), "hash": "0x" + f"{n:064x}", "timestamp": hex(1798761544 - 1000 + n)}
        if method == "eth_getLogs":
            topics = params[0]["topics"]
            if topics[1] is None and int(params[0]["fromBlock"], 16) <= 7 <= int(params[0]["toBlock"], 16):
                return [{"blockNumber": hex(7), "transactionHash": "0xABC",
                         "topics": [TRANSFER_TOPIC, "0x" + "0" * 24 + "11" * 20, topics[2]],
                         "data": hex(1_500_000)}]
            return []
        raise AssertionError(method)


def test_token_transfers_from_rpc_are_read_in_chunks():
    rpc = LogRpc()
    t = transfers_from_rpc(rpc, W1, 0, 24, chunk=10)
    assert len(t) == 1 and t[0].amount == "1.5" and t[0].receiver == W1 and t[0].tx_hash == "0xabc"
    assert sum(1 for c in rpc.calls if c[0] == "eth_getLogs") == 6   # 3 chunks x (from, to)
