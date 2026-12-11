# Custodian statement against the chain

Date: 11 December 2026. Version: 0.8.

When a custodian holds the coins, the entity has no key to test. The evidence
becomes the custodian's statement. This trial tests one statement against the
chain with step 4c (`python -m wek statement`).

## What is real and what is made up

- **Real: the chain.** The address is a public Uniswap v3 pool (USDC/1INCH,
  1% fee tier), `0x9febc984504356225405e26833608b17719c82ae`. It is a contract
  that belongs to no company or person. It was chosen because it has a steady
  USDC balance and a moderate number of transfers in a month, like a client
  wallet. Its December 2025 USDC transfers and balances were read from two
  node providers from two different companies.
- **Made up: the statement.** No real custodian statement was used, because
  real ones are confidential. The statement was written by Claude for the
  author (Jia Xie) on 11 December 2026, from the real transfers above, as if a
  custodian held this address for one client. Five problems were planted on
  purpose (below). The file is
  [simulated_custodian_statement_dec2025.csv](custody-trial/simulated_custodian_statement_dec2025.csv).

## The chain side

Period: 1 to 31 December 2025, UTC. Opening block 23,914,920, closing block
24,136,052. Both providers gave the same block hashes, times and balances.

| | USDC |
| --- | --- |
| Opening balance (chain) | 8,735.115339 |
| + In (77 transfers) | 433.595319 |
| − Out (105 transfers) | 619.782988 |
| = Closing balance (chain) | 8,548.927670 |

The transfer list rolls forward on both providers, so it is complete. It has
182 transfers in December, three of them zero-value.
File: [usdc_transfers_dec2025.csv](custody-trial/usdc_transfers_dec2025.csv)
(read from 30 November to 1 January; the tool keeps December).

## The statement

183 lines: opening balance, 179 settled deposits and withdrawals, a custody fee, a
pending withdrawal and a closing balance of 8,470.381959. The statement adds
up: its own lines give its own closing balance.

Planted problems:

1. A real deposit of 19.045711 is left off.
2. A real withdrawal of 28.7516 is typed as 25.7516.
3. A deposit of 50.00 is booked that never reached the chain (no hash).
4. A custody fee of 12.50 is taken off the balance, with no transfer on chain.
5. A withdrawal of 100.00, still pending at 23:10 on 31 December, is taken off
   the balance. It is not on chain by the cut-off.

Also as a real statement would: zero-value transfers are left out, and two real
lines have no transaction hash.

## Result

Same result from both providers.

| Line comparison | Lines |
| --- | --- |
| Matched (some on amount and date only, no hash) | 177 |
| On chain, not on the statement | 4 (the deposit + 3 zero-value) |
| On the statement, not on chain | 1 |
| Amount differs | 1 |

| Statement closing 8,470.381959 vs chain 8,548.927670 | Chain minus statement |
| --- | --- |
| Pending withdrawal, not on chain by the cut-off | 100.000000 |
| Fee on the statement, no transfer on chain | 12.500000 |
| Deposit on the statement, not on chain | −50.000000 |
| Deposit on chain, not on the statement | 19.045711 |
| Withdrawal amount differs | −3.000000 |
| Zero-value transfers (3) | 0 |
| **Total = difference** | **78.545711** |
| Unexplained | 0 |

All five planted problems were found, and they explain the whole difference.
"Identified" does not mean "accepted": each item still needs follow-up. The
pending withdrawal and the fee may be fine; the missing deposit, the wrong
amount and the deposit that never happened are errors.

Files: [statement_check.csv](custody-trial/statement_check.csv) (line by
line), [evidence.jsonl](custody-trial/evidence.jsonl).

## A shared address

A second run used a statement for a different client of the same address:
opening balance 3,000 and five of the real deposits. The tool flags the
opening balance (chain 8,735.115339) and lists every other transfer as missing,
and says the address may be shared. If a custodian keeps several clients' coins
in one address, the chain shows the total, not one client's share. That part
needs the custodian's records and its controls report.

## What this trial does not show

- That the address belongs to the entity: that is what the custodian's
  records, a confirmation and its controls report are for.
- Anything about a real custodian: the statement is simulated.

## Re-run

```
python -m wek statement --source https://NODE-URL \
    --wallets 0x9febc984504356225405e26833608b17719c82ae \
    --transfers docs/custody-trial/usdc_transfers_dec2025.csv \
    --statement docs/custody-trial/simulated_custodian_statement_dec2025.csv \
    --map "time=Date,type=Description,asset=Asset,amount=Amount,tx_hash=Reference,counterparty=Address,status=Status" \
    --asset-map "USD Coin=USDC" --period-start 2025-12-01 --period-end 2025-12-31 --by "Trial run"
```

The same data runs offline in `tests/test_statement.py`.
