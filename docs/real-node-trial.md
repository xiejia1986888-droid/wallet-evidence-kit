# First run against real nodes

Date: 9 December 2026. Version: 0.4.1 (follow-up on 10 December, version 0.5).

Until now the kit had only been tested on a pretend chain. This is the first
run against the real Ethereum network, through two node providers from two
different companies, both on free plans.

## What was tested

Two public addresses that belong to protocols, not to any company or person:

| Address | What it is |
| --- | --- |
| `0x00000000219ab540356cBB839Cbe05303d7705Fa` | The Ethereum staking deposit contract |
| `0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2` | The wrapped-ETH (WETH) contract |

Period end: 31 December 2025. Assets: ETH and USDC.

No signature step was run. These are contracts, and nobody holds a key that
could sign for them. Steps 1 and 2 are still covered by the tests.

## Results

### Step 3 and 3+: balances at the cut-off, from two sources

| Time zone | Cut-off | Block | Both sources agree |
| --- | --- | --- | --- |
| UTC | 31 Dec 2025 23:59:59 UTC | 24,136,052 | Yes: block, hash and all four balances |
| America/Cayman | 1 Jan 2026 04:59:59 UTC | 24,137,546 | Yes: block, hash and all four balances |

- Block 24,136,052 was made at exactly 23:59:59 UTC. The next block, 24,136,053,
  came at 00:00:11 on 1 January, after the cut-off. The tool picked the right
  block.
- **The time zone matters.** Moving the cut-off from UTC to Cayman time moved
  it by 1,494 blocks (five hours). In that time the deposit contract's ETH
  went up by about 7,907 ETH and the WETH contract's ETH went down by about
  1,759 ETH. Agree the time zone before reading balances.

Files: [balances_utc.csv](real-node-trial/balances_utc.csv),
[balances_cayman.csv](real-node-trial/balances_cayman.csv),
[evidence.jsonl](real-node-trial/evidence.jsonl).

### Step 4b input: every USDC transfer in 2025

- 2025 runs from block 21,525,891 to block 24,136,052 (UTC).
- Source A found 12 USDC transfers into the two addresses, none out. It took
  about two and a half minutes.
- **Completeness check:** opening balance + money in − money out should equal
  the closing balance. If any transfer had been missed, it would not.

| Address | 1 Jan 2025 | + In | − Out | = | 31 Dec 2025 (read from chain) |
| --- | --- | --- | --- | --- | --- |
| Deposit contract | 20.100000 | 410.933195 | 0 | 431.033195 | 431.033195 |
| WETH contract | 6,124.268984 | 36.761740 | 0 | 6,161.030724 | 6,161.030724 |

Both sources give the same opening and closing balances.

- **Two sources, transfer by transfer.** On a very busy address (a large
  exchange pool, 1,000 blocks, 659 USDC transfers) both sources returned the
  same 659 transfers, field by field.

File: [usdc_transfers_2025.csv](real-node-trial/usdc_transfers_2025.csv).

## Problems found, and fixed in 0.4.1

A real network behaves differently from a pretend one. These came up only here:

1. **Free plans limit how many blocks one search may cover.** One free plan
   allowed only 10 blocks per request. The tool asked for 10,000 and crashed
   with a raw error. Now it halves the range until the provider accepts it,
   and tells you which size worked.
2. **A full reply may be cut off.** Some providers stop at a fixed number of
   results (often 10,000) for each request. Now a reply that comes back full
   is not trusted: the range is split and asked again.
3. **Errors could show internal details.** Now every node error is one plain
   line, and it never shows the node URL (the API key is part of the URL).
   Busy or rate-limited nodes are retried a few times before giving up.
4. **Two equal payments in one transaction.** The old code treated two
   transfers with the same amount, sender and receiver in one transaction as
   one. Now each transfer is identified by its place in the transaction
   (its log index), so both are kept.
5. **Speed.** The tool asked the node for every block's time separately.
   Both providers already send the time with each transfer, so the tool now
   uses it and needs no extra request per block. Reading 1,000 blocks of the
   busy address now takes about two seconds on source A.

## Follow-up, 10 December 2026: the rollforward as a step (version 0.5)

The completeness check above was first done by hand. It is now step 4b+
(`python -m wek rollforward`). Run again on the same addresses and the same
USDC transfer list, against each source separately:

| Address | Asset | Opening (block 21,525,890) | In | Out | Closing (block 24,136,052) | Result, both sources |
| --- | --- | --- | --- | --- | --- | --- |
| Deposit contract | USDC | 20.1 | 410.933195 | 0 | 431.033195 | Rolls forward |
| WETH contract | USDC | 6,124.268984 | 36.76174 | 0 | 6,161.030724 | Rolls forward |
| Both | ETH | | | | | Not tested: no ETH history export was given |

## Follow-up, 11 December 2026: real block explorer exports (version 0.7)

A node cannot list ETH transfers, so ETH history usually comes from a block
explorer's CSV export. To see what such files really contain, the author
(Jia Xie) downloaded two by hand on 11 December 2026 from a public block
explorer's "Download CSV Export" page, for the same deposit contract,
December 2025: the "Transactions" table (date range 1 to 31 December) and the
"Internal Transactions" table (1 to 7 December; longer ranges timed out). They
were then checked against balances read from both node providers. Both files
are kept unchanged, compressed, in `tests/data/`, and the tests run on them.

| What | Found |
| --- | --- |
| Export of the whole year | Not possible: the request timed out. |
| Export of one month (normal transactions) | Exactly 5,000 lines, ending on 23 December 2025. Nothing in the file says it was cut short. |
| Export of internal transactions | A month timed out; 1 to 7 December worked (3,534 lines). |
| Failed transactions | 4 lines (3 in the normal table, 1 in the internal table), three of them for about 32 ETH. The amount column still shows the money; only a status column says it failed. |
| Equal lines in one transaction | One transaction has 150 internal lines of exactly 32 ETH each. Treating "same transaction, same amount" as a duplicate would drop 3,080 of the 3,534 internal lines. |

Rollforward, 1 to 7 December 2025 (opening block 23,914,920, closing block
23,964,385), the same result on both node providers:

| Files used | Money in | Result |
| --- | --- | --- |
| Normal transactions only | 102,957.954951575 ETH | Does not roll forward: 167,616.792329658 ETH not explained (38% explained) |
| Normal + internal transactions | 270,574.747281233 ETH | Rolls forward, difference 0 |

For the whole of December, the same two files leave 1,466,961.7 ETH
unexplained, because the normal table stops on 23 December and the internal
table on 7 December. The kit now reports both files as ending before the period
does.

New in 0.7: the `explorer` command and the loader behind it read both tables
as they are, leave out failed lines (and list them), keep every other line,
flag files that stop at a line limit or before the period end, and pass the
rest straight to the rollforward.

## Still to do

- ETH transfers still need a block-explorer export, which is cut short for busy
  wallets. Next: read ETH transfers (normal and internal) from a node
  provider's transfer API, page by page, and prove them complete with the
  rollforward.
- A full end-to-end run with a wallet that can sign, and real books.
