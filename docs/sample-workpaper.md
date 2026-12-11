# Wallet evidence workpaper: Example Fund Ltd (fictional), period end 2026-12-31

_Sample output from `examples/demo.py`. Fictional entity, public demo keys, a pretend chain and made-up books with planted problems. Every flagged line below is there on purpose._

## Evidence log

| Time (UTC) | Step | Wallet | Result | Source | Done by | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Pass (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Pass (25.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (540.0 min) SLOW vs usual | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 1 Challenge issued | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 2a Deadline extended | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | +16 h: Cold wallet: device kept in a bank safe | Auditor | Audit manager | **to sign** |
| 2026-12-11T15:08:18+00:00 | 2 Signature checked | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Pass (1200.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 3 Balance read | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | 12.5 ETH | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 3 Balance read | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | 250000 USDC | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 3 Balance read | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | 3 ETH | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 3 Balance read | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | 0 USDC | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 3+ Two sources compared | `all listed` | Pass | Fixture file demo chain (fictional) / Fixture file second provider (fictional) | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4a Closing balance | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Difference (ETH diff -0.45) | Step 3 balances vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4a Closing balance | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Agreed (USDC diff 0) | Step 3 balances vs ledger | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4a Closing balance | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Agreed (ETH diff 0) | Step 3 balances vs ledger | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4a Closing balance | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Agreed (USDC diff 0) | Step 3 balances vs ledger | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4b Transfer match | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Amount differs: 2.5 ETH | On-chain transfers vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b Transfer match | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | On chain, not in ledger: 100000 USDC | On-chain transfers vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b Transfer match | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | On chain, not in ledger: 100000 USDC | On-chain transfers vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b Transfer match | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Matched (amount and date; add tx hash to ledger): 5 ETH | On-chain transfers vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b Transfer match | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Matched (amount and date; add tx hash to ledger): 3 ETH | On-chain transfers vs ledger | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list: file checks | `all listed` | No problems found | Client export from accounting software | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Not found on chain: 50000 USDC in | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Missing from client list: 100000 USDC in | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Missing from client list: 100000 USDC out | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Amount differs: 2.5 ETH out | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Counterparty differs: 3 ETH in | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b- Client list vs chain | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Merged or split lines: 10 ETH in | Chain transfer list vs client file | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b+ Rollforward | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Does not roll forward: difference 5 ETH (first ETH export, one line missing; asked for a new export) | Fixture file demo chain (fictional) (balances) + transfer list | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | 4b+ Rollforward | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Rolls forward: difference 0 ETH | Fixture file demo chain (fictional) (balances) + transfer list | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4b+ Rollforward | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Rolls forward: difference 0 USDC | Fixture file demo chain (fictional) (balances) + transfer list | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4b+ Rollforward | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Rolls forward: difference 0 ETH | Fixture file demo chain (fictional) (balances) + transfer list | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | 4b+ Rollforward | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Rolls forward: difference 0 USDC | Fixture file demo chain (fictional) (balances) + transfer list | Audit team | not needed |
| 2026-12-11T15:08:18+00:00 | Link: funding trace | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | 1 flagged | On-chain transfers + known accounts | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | Link: funding trace | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | 1 flagged | On-chain transfers + known accounts | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | Link: document | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Supports the link (dated before period end and before our request) | Company secretary, sent to us directly | Audit team | **to sign** |
| 2026-12-11T15:08:18+00:00 | Link: document | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Weak: dated after we first asked; could have been made for the audit | Finance team | Audit team | **to sign** |

## Step 3: balances at period end

Cut-off: 2026-12-31 23:59:59 UTC. Block 24000004 at 2026-12-31T23:59:52+00:00 (hash `0x244f6cf9ca5e07f6...`). Source: Fixture file demo chain (fictional).

| Wallet | Asset | Balance | Raw units | Decimals |
| --- | --- | --- | --- | --- |
| `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | ETH | 12.5 | 12500000000000000000 | 18 |
| `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | USDC | 250000 | 250000000000 | 6 |
| `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | ETH | 3 | 3000000000000000000 | 18 |
| `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | USDC | 0 | 0 | 6 |

## Step 3+: two independent sources

**Pass.** Both sources agree on block 24000004, its hash and every balance.

| Check | Source A | Source B | Same? |
| --- | --- | --- | --- |
| Source | Fixture file demo chain (fictional) | Fixture file second provider (fictional) |  |
| Cut-off block | 24000004 | 24000004 | Yes |
| Block hash | `0x244f6cf9ca5e07f6...` | `0x244f6cf9ca5e07f6...` | Yes |
| Balances |  |  | Yes |

## Step 4a: closing balances, chain vs books

| Wallet | Asset | On chain | Ledger | Difference | Status |
| --- | --- | --- | --- | --- | --- |
| `0x656BD458...` | ETH | 12.5 | 12.95 | -0.45 | **Difference** |
| `0x656BD458...` | USDC | 250000 | 250000 | 0 | Agreed |
| `0xE8537029...` | ETH | 3 | 3 | 0 | Agreed |
| `0xE8537029...` | USDC | 0 | 0 | 0 | Agreed |

## Step 4b: the year, transfer by transfer

Amount differs: 1; On chain, not in ledger: 2; Matched (amount and date; add tx hash to ledger): 2; Matched (tx hash): 2.

| Status | Wallet | Asset | In/out | On chain | Ledger | Chain time (UTC) | Ledger date | Tx hash | Ledger ref | Counterparty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Amount differs** | `0x656BD458...` | ETH | out | 2.5 | 2.05 | 2026-09-10T16:45:00+00:00 | 2026-09-10 | `0xf74ba217...` | JV-0102 Vendor payment | `0x77Ef735B...` |
| **On chain, not in ledger** | `0x656BD458...` | USDC | in | 100000 |  | 2026-08-01T12:00:00+00:00 |  | `0x85d5edf9...` |  | `0x285AE4E2...` |
| **On chain, not in ledger** | `0x656BD458...` | USDC | out | 100000 |  | 2026-08-02T08:00:00+00:00 |  | `0xe6116e66...` |  | `0x4981ab6d...` |
| Matched (amount and date; add tx hash to ledger) | `0x656BD458...` | ETH | in | 5 | 5 | 2026-06-20T22:30:00+00:00 | 2026-06-21 | `0x7d45c9d1...` | JV-0077 Transfer from other entity wallet | `0xC7Be8c81...` |
| Matched (amount and date; add tx hash to ledger) | `0xE8537029...` | ETH | in | 3 | 3 | 2026-12-30T18:20:00+00:00 | 2026-12-30 | `0x9e5b865e...` | JV-0155 Transfer from exchange account | `0x76535397...` |
| Matched (tx hash) | `0x656BD458...` | ETH | in | 10 | 10 | 2026-02-03T10:15:00+00:00 | 2026-02-03 | `0x9920a75f...` | JV-0012 Funding from exchange account | `0xcbb53e67...` |
| Matched (tx hash) | `0x656BD458...` | USDC | in | 250000 | 250000 | 2026-03-15T09:00:00+00:00 | 2026-03-15 | `0x8ff9ecdc...` | JV-0031 USDC purchase | `0xcbb53e67...` |

## Step 4b-: the client's own transfer list, tested against the chain

Client file: 7 lines, 2026-02-03T10:15:00+00:00 to 2026-12-30T18:20:00+00:00. Not found on chain: 1; Missing from client list: 2; Amount differs: 1; Counterparty differs: 1; Merged or split lines: 1; Matched: 2.

| Status | Wallet | Asset | In/out | Chain | Client | Chain lines | Client lines | Tx hash | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Not found on chain** | `0x656BD458...` | USDC | in |  | 50000 | 0 | 1 | `0x5c1e0b7a...` | The client's file shows a transfer that is not on chain for this wallet. Ask for support; it may be wrong or made up. |
| **Missing from client list** | `0x656BD458...` | USDC | in | 100000 |  | 1 | 0 | `0x85d5edf9...` | On chain but not in the client's file. Was it left out, or filtered out by the export? |
| **Missing from client list** | `0x656BD458...` | USDC | out | 100000 |  | 1 | 0 | `0xe6116e66...` | On chain but not in the client's file. Was it left out, or filtered out by the export? |
| **Amount differs** | `0x656BD458...` | ETH | out | 2.5 | 2.05 | 1 | 1 | `0xf74ba217...` | Chain 2.5, client 2.05. |
| **Counterparty differs** | `0xE8537029...` | ETH | in | 3 | 3 | 1 | 1 | `0x9e5b865e...` | Same amount, different other party. Read the counterparty, not just the amount. |
| **Merged or split lines** | `0x656BD458...` | ETH | in | 10 | 10 | 1 | 2 | `0x9920a75f...` | 1 line(s) on chain, 2 in the client's file. Same total. |
| Matched | `0x656BD458...` | USDC | in | 250000 | 250000 | 1 | 1 | `0x8ff9ecdc...` |  |
| Matched | `0x656BD458...` | ETH | in | 5 | 5 | 1 | 1 | `0x7d45c9d1...` |  |

## Step 4b+: rollforward, is the transfer list complete?

Opening balance at block 21525000, closing balance at block 24000004, both read from the chain. Opening + in - out - fees should equal closing. If it does not, something moved that the transfer list does not show.

| Wallet | Asset | Opening | In | Out | Fees | Expected | Chain | Difference | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `0x656BD458...` | ETH | 0 | 15 | 2.5 | 0 | 12.5 | 12.5 | 0 | Rolls forward |
| `0x656BD458...` | USDC | 0 | 350000 | 100000 | 0 | 250000 | 250000 | 0 | Rolls forward |
| `0xE8537029...` | ETH | 0 | 3 | 0 | 0 | 3 | 3 | 0 | Rolls forward |
| `0xE8537029...` | USDC | 0 | 0 | 0 | 0 | 0 | 0 | 0 | Rolls forward |

## Linking the wallet to the entity

**Funding trace `0x656BD458...`.** 4 inflow(s). From known entity accounts: 15 ETH, 250000 USDC. From unknown addresses: 100000 USDC. 1 inflow(s) from unknown addresses. Ask who sent them and get support. **to sign**

| Time (UTC) | Asset | Amount | From | Why flagged |
| --- | --- | --- | --- | --- |
| 2026-08-01T12:00:00+00:00 | USDC | 100000 | `0x285AE4E2...` | From an unknown address |

**Funding trace `0xE8537029...`.** 1 inflow(s). From known entity accounts: none. From unknown addresses: 3 ETH. 1 inflow(s) from unknown addresses shortly before period end. Ask who sent them and why; this is the pattern of a wallet topped up for the audit. The first funding did not come from a known entity account. **to sign**

| Time (UTC) | Asset | Amount | From | Why flagged |
| --- | --- | --- | --- | --- |
| 2026-12-30T18:20:00+00:00 | ETH | 3 | `0x76535397...` | From an unknown address within 30 days of period end |

| Wallet | Document | Dated | Names address | Obtained from | Status | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| `0x656BD458...` | Board minutes approving the wallet | 2026-01-20 | Yes | Company secretary, sent to us directly | Supports the link (dated before period end and before our request) | **to sign** |
| `0xE8537029...` | Wallet register | 2027-02-04 | Yes | Finance team | Weak: dated after we first asked; could have been made for the audit | **to sign** |

## What this workpaper supports

| Step | Existence | Rights and control | Completeness | Accuracy and cut-off | Valuation |
| --- | --- | --- | --- | --- | --- |
| 2 Signature | No | Partly: someone holds the key now | No | No | No |
| 2+ Surprise tests | No | Partly: control on our timing, not just once | No | No | No |
| 3 Balance at cut-off | Yes: at this address, at this block | No | No | Yes: amount at the cut-off block | No |
| 3+ Two sources | Makes step 3 reliable | No | No | Makes step 3 reliable | No |
| 4a Closing balances | No | No | Partly: listed wallets only | Yes: books agree with chain | No |
| 4b Year, transfer by transfer | No | Partly: history fits the entity's books | Partly: every transfer of listed wallets is booked | Yes | No |
| 4b- Client's own list | No | No | Tests the client's list: what it left out (or made up) compared with the chain | Tests the client's list | No |
| 4b+ Rollforward | No | No | Makes step 4b reliable: no transfer of a listed wallet is missing from the list | Makes step 4b reliable | No |
| 4c Custodian statement | Partly: the address holds what the statement says, if the address is the entity's alone | No | Tests the statement: lines it left out or made up, compared with the chain | Tests the statement: amounts, pending items and fees at the cut-off | No |
| Link: funding trace | No | Partly: money came from the entity's own accounts | No | No | No |
| Link: dated documents | No | Partly: entity named this address before period end | No | No | No |

Still needed from other evidence:

- **Rights and control.** Legal ownership and off-chain deals (loans, staking, pledges): contracts, confirmations, minutes, enquiry.
- **Completeness.** Wallets the entity did not tell you about: enquiry, analysis of all on-chain counterparties, exchange and bank records.
- **Valuation.** Price source and fair value at the period end (outside this kit).
