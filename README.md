# wallet-evidence-kit

Wallet control and year-end balance evidence for crypto audits.

A small, open tool that turns one common audit task into a fixed process:

1. Does the entity really control this wallet?
2. What was the balance on the blockchain at period end?
3. Does that balance agree with the books?

Every step writes a line to an evidence log, so each result can be traced:
what was done, where the evidence came from, when, and which steps a person
still has to sign off.

**Status:** version 0.8. All steps work with test data: control, surprise
tests, period-end balances from two sources, reconciliation (closing balances
and the whole year), a test of the client's own transfer list against the
chain, a rollforward that proves the transfer list is complete, a test of a
custodian's statement against the chain, and evidence that links each wallet
to the entity.
Ethereum only for now. First run against real nodes done on 9 December 2026,
and real block explorer exports tested on 11 December 2026: see
[docs/real-node-trial.md](docs/real-node-trial.md). Custodian statement test
(real chain data, simulated statement): see
[docs/custody-trial.md](docs/custody-trial.md).

## What this tool can show

- **Control of a wallet.** The entity signs a message that the auditor wrote.
  If the signature matches the wallet, someone with the wallet's private key
  signed it. The private key is never shared and no funds move.
- **Fresh evidence.** Each message has a random code (a "nonce"), so an old
  signature cannot be reused.
- **Control on the auditor's timing.** Each challenge has a deadline, 8 hours
  by default. Surprise tests on days the tool picks at random make it hard to
  borrow a wallet just for the audit.
- **The balance at the cut-off.** The tool finds the last block at or before
  23:59:59 on the period-end day, in the time zone the entity reports in, and
  reads ETH and token balances at that block.
- **A second opinion on the data.** The balances are read from two independent
  node providers. The cut-off block, its hash and every balance must agree.
- **Agreement with the books, all year.** Closing balances are compared with
  the ledger, and so is every transfer in the year. Money that came in and
  went straight out with nothing booked shows up here, even when the closing
  balance agrees.
- **What the client's own list leaves out.** Clients often hand over a list
  of transfers from their accounting software. The tool tests it against the
  auditor's own list read from the chain: lines left out, lines that are not
  on chain at all, different amounts or counterparties, merged lines, and
  time-zone shifts.
- **A complete list of transfers.** Opening balance + money in − money out −
  fees must equal the closing balance, all read from the chain. If a
  transfer is missing from the list, this does not add up. (A transfer
  missing from the list could never be flagged as missing from the books.)
- **Signs that the wallet is really the entity's.** Where the money came from
  (the entity's own exchange account or other verified wallets, or unknown
  addresses just before year end), and whether a document dated before the
  period end names the address.
- **A clear trail.** Each step is logged with its source and time, including
  the block number and block hash used.

## What this tool cannot show

Please read this part. It matters as much as the part above.

- **Legal ownership.** A signature shows someone holds the key. It does not
  show who owns the coins under the law, or that no one else holds the key.
- **Completeness.** It only checks the wallets you are given. It cannot find
  wallets the entity did not tell you about.
- **Off-chain deals.** Coins can be lent out, locked to earn rewards, or given
  as security for a loan. A contract or a side agreement can change who
  really owns them. The blockchain may not show this.
- **What happened after the cut-off.** The year match stops at period end.
  Coins could arrive just before it and leave just after. Look at the first
  weeks of the next period too.
- **Value.** It does not measure fair value.

Use it together with other evidence, such as board minutes, bank records,
contracts and your own judgement.

## How it works

| Step | What happens | Status |
| --- | --- | --- |
| 1 Challenge | The auditor creates a message naming the entity, wallet, period end and a nonce. | Done |
| 2 Verify | The entity signs it. The tool checks the signature came from that wallet and that the text was not changed. | Done |
| 2+ Surprise tests | The tool picks wallets and days at random. No advance notice, 8-hour deadline, reply time recorded and compared with earlier replies. Extensions need a reason. | Done |
| 3 Balance | Read the wallet balance at the last block of the period from public blockchain data. Record the block number, block hash and source. | Done |
| 3+ Two sources | Read the same cut-off from a second, independent provider. Block, hash and balances must all agree. | Done |
| 4a Closing balances | Compare on-chain balances with the ledger (CSV) and list differences. | Done |
| 4b The year | Match every transfer in the year to a ledger entry: by transaction hash, or by amount and date when the ledger has no hash. List what is only on the chain and what is only in the books. | Done |
| 4b- Client's list | Test the client's own transfer export against the chain list: file checks (period covered, wallets covered, repeats, missing hashes), then line by line. | Done |
| 4b+ Rollforward | Opening balance (last block before the period) + money in - money out - fees = closing balance? Proves the transfer list used in 4b is complete. | Done |
| 4c Custodian statement | When a custodian holds the coins: check that the statement adds up, compare its lines with the chain, and explain the gap between its closing balance and the chain, item by item (pending lines, fees never paid on chain, lines missing or wrong). | Done |
| Link | Trace where each wallet's money came from, against a list of accounts already known to be the entity's. Judge documents that name the address by their date. | Done |
| 5 Workpaper | One workpaper from the evidence log, with a "to sign" mark on every step that needs a reviewer, and the assertion table below. | Done |

## What each step supports

Each step proves something narrow. This table says what, so nobody reads more
into a result than it holds. It is also printed at the end of every workpaper.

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
- **Custody.** When a custodian holds the coins: a confirmation sent straight to the custodian, the custodian's controls report (and what happened between its period and the year end), and whether the address holds only the entity's coins.
- **Valuation.** Price source and fair value at the period end (outside this kit).


## Try it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python examples/demo.py
```

The demo uses a made-up entity, test wallets created on your computer, a
pretend chain (`examples/fixture_chain.json`) and made-up books
(`examples/ledger_*.csv`). The books contain planted problems. The demo should
find all of them:

- a different wallet signs, the signed text was changed, a reply comes too late;
- a large deposit one block after the cut-off (left out, correctly);
- a vendor payment of 2.5 ETH booked as 2.05 ETH (closing balance off by 0.45);
- 100,000 USDC in and out in August with nothing booked. The closing balance
  still agrees, so only the year match catches it;
- a client transfer list (exported from accounting software, in local time,
  with its own column names) that leaves out the August pair, adds a
  50,000 USDC deposit that never happened, books the 2.5 ETH payment as 2.05,
  splits one transfer into two lines, and names the exchange as the source
  of the 30 December deposit;
- an ETH history export with one line missing (5 ETH received in June). The
  rollforward catches it: the chain holds 5 ETH more than the list explains;
- a wallet first funded two days before year end from an unknown address,
  although the books call it a transfer from the entity's exchange account.
  The amounts match, so only the funding trace catches it;
- a wallet register dated after the auditor first asked.

It writes an evidence log and a workpaper to `examples/output/`. See a sample
in [docs/sample-workpaper.md](docs/sample-workpaper.md).

Run the tests:

```
pip install pytest
pytest
```

### Command line

```
python -m wek challenge --entity "Example Fund Ltd" --wallet 0x... \
    --period-end 2026-12-31 --issued-by "Audit team" \
    --out challenge.json --log evidence.jsonl

python -m wek verify --challenge challenge.json \
    --message challenge_message.txt --signature 0x... \
    --by "Audit team" --log evidence.jsonl

python -m wek balance --rpc https://YOUR-NODE-URL --wallets 0x...,0x... \
    --period-end 2026-12-31 --tz UTC --tokens USDC \
    --by "Audit team" --out balances.csv --log evidence.jsonl
```

Steps 3+, 4 and the link checks:

```
python -m wek crosscheck --source-a https://NODE-A-URL --source-b https://NODE-B-URL \
    --wallets 0x...,0x... --period-end 2026-12-31 --tz America/Cayman \
    --by "Audit team" --out balances.csv --log evidence.jsonl

python -m wek reconcile --balances balances.csv --ledger ledger_balances.csv \
    --by "Audit team" --log evidence.jsonl

python -m wek transfers --rpc https://NODE-A-URL --wallets 0x... \
    --from-block 21500000 --to-block 24000004 --out token_transfers.csv

python -m wek transactions --wallets 0x... --transfers token_transfers.csv \
    --transfers eth_history_export.csv --period-start 2026-01-01 --period-end 2026-12-31 \
    --ledger ledger_transactions.csv --by "Audit team" --log evidence.jsonl

python -m wek clientlist --wallets 0x... --transfers token_transfers.csv \
    --client client_export.csv --client-tz America/Cayman \
    --map "tx_hash=Transaction Hash,time=Date (Local),asset=Currency,from=From Address,to=To Address,amount=Quantity" \
    --asset-map "USD Coin=USDC" --period-start 2026-01-01 --period-end 2026-12-31 \
    --by "Audit team" --log evidence.jsonl

python -m wek explorer --transfers explorer_transactions.csv \
    --transfers explorer_internal_transactions.csv \
    --period-start 2026-01-01 --period-end 2026-12-31 --by "Audit team" --log evidence.jsonl

python -m wek rollforward --source https://NODE-A-URL --wallets 0x... \
    --transfers token_transfers.csv --transfers explorer_transactions.csv \
    --transfers explorer_internal_transactions.csv \
    --period-start 2026-01-01 --period-end 2026-12-31 --tokens USDC \
    --by "Audit team" --log evidence.jsonl

python -m wek statement --source https://NODE-A-URL --wallets 0x... \
    --transfers token_transfers.csv --statement custodian_statement.csv \
    --map "time=Date,type=Description,asset=Asset,amount=Amount,tx_hash=Reference,counterparty=Address,status=Status" \
    --asset-map "USD Coin=USDC" --period-start 2026-12-01 --period-end 2026-12-31 \
    --by "Audit team" --log evidence.jsonl

python -m wek funding --wallets 0x... --transfers token_transfers.csv \
    --transfers eth_history_export.csv --period-start 2026-01-01 --period-end 2026-12-31 \
    --known known_accounts.csv --by "Audit team" --log evidence.jsonl

python -m wek document --wallet 0x... --document "Board minutes" --date 2026-04-02 \
    --names-address --obtained-from "Company secretary, sent to us directly" \
    --period-end 2026-12-31 --first-request 2027-02-01 --by "Audit team" --log evidence.jsonl
```

File formats (CSV, one header row):

| File | Columns |
| --- | --- |
| Ledger balances | `wallet, asset, ledger_balance` |
| Ledger transactions | `date, wallet, asset, direction, amount, tx_hash, reference` (`direction` is `in` or `out`; `tx_hash` may be blank) |
| Transfers | `tx_hash, block, time, asset, from, to, amount`, and optionally `fee` (the ETH fee the sender paid for that transaction) |
| Block explorer exports | Read as they are, no editing: the "Transactions" and the "Internal Transactions" CSV exports. Failed lines are left out and listed. |
| Known accounts | `address, description, evidence` |
| Custodian statement | Any CSV for one address. Name its columns with `--map`: time, type, asset, amount, and optionally tx_hash, counterparty, status. Types: opening balance, closing balance, deposit, withdrawal, fee. Amounts positive; status settled or pending. |
| Client's own transfer list | Any CSV. Name its columns with `--map` (needs a hash, time, asset, from, to and amount column). Times without a zone are read in `--client-tz`. |

### Surprise tests

```
python -m wek pick --wallets 0x...,0x... --start 2027-03-01 --end 2027-06-30 --count 3

python -m wek challenge ... --surprise --window-hours 8

python -m wek extend --challenge challenge.json --hours 16 \
    --reason "Cold wallet kept in a bank safe" --approved-by "Audit manager"
```

Why 8 hours: a day is long enough to borrow a wallet from someone. Some
wallets really are slow (a hardware device kept in a safe, or a
multi-signature wallet that needs several people). For those, give an
extension and write down why. The reviewer decides if the reason is fair.

A reply that is far slower than this wallet's earlier replies is flagged
("SLOW vs usual") even when it is on time. It is a question to ask, not a
failure.

A surprise test is a first filter, not the last word. If the person who
lent the wallet is willing to sign whenever asked, a surprise test will not
catch it. Trace where the funds came from, and match the year's transactions
to the books.

### About the data sources

- You need an Ethereum JSON-RPC endpoint that keeps **history** (often called
  an archive node). A normal node can only give today's balance, and will
  return an error for an old block.
- Free plans from several node providers include history. Use your own key.
  The tool writes only the provider's address to the log, never the key.
- Choose the time zone the entity reports in, for example `--tz America/Cayman`.
  The cut-off moves with it: 31 Dec 23:59:59 in Cayman is 1 Jan 04:59:59 UTC.
- For the two-source check, use two **different companies**, not two keys at
  the same provider. One of them can be a node you run yourself.
- Token transfers for the year are found through the token's `Transfer`
  events (`eth_getLogs`). Providers limit the block range per request (some
  free plans allow only 10 blocks), so the tool asks in pieces: 10,000 blocks
  by default, `--chunk` to change. If a provider refuses the range, or a reply
  comes back full and may have been cut off, the tool halves the range and
  asks again, and tells you which size worked.
- Busy or rate-limited nodes are retried a few times. Error messages never
  show the node URL, because the API key is part of it.
- ETH transfers cannot be searched on a plain node. Export the wallet's
  history from a block explorer as CSV and pass it with `--transfers`. Treat
  it as a third-party report: note where and when you got it, and check a few
  lines against the chain. The rollforward then tests the whole export.
- Real explorer exports (tested 11 December 2026) have four traps, and the
  kit handles each: (1) they stop at a line limit (5,000 on the export page)
  with no warning, so a file with exactly that many lines is flagged, and so is
  a file that ends before the period does; (2) ETH sent by contracts is in a
  separate "Internal Transactions" table, so pass both tables; (3) failed
  transactions still show an amount, so failed lines are left out and listed;
  (4) one transaction can hold many equal lines, and all are kept.
- For ETH to roll forward, the files must include the fees the wallet paid
  and ETH sent to it by contracts. If the list has no ETH at all, the
  rollforward marks ETH "Not tested" rather than failing it.
- Tried on the real network with two free plans from different companies.
  Please report any problem you find with other providers.

## Process rules

The code is the easy part. These rules are what make the result worth trusting.

- **Keep the surprise list private** until each test day comes.
- **The auditor sends the challenge directly** to the person who controls the
  wallet, not through someone who could pass it on.
- **Never ask for a private key or a seed phrase.** Only the signature.
- **A person signs off.** Results marked "to sign" in the workpaper need a
  reviewer before they count as audit evidence.
- **Fix the cut-off first.** Agree the period-end time zone before reading
  balances, and keep the block number and hash in the file.
- **Build the known-accounts list from your own evidence**, not from the
  entity's say-so: an exchange statement you confirmed directly, a wallet that
  passed your own signature test. Otherwise the funding trace proves nothing.
- **Ask for the client's export with clear settings:** all wallets, all
  assets, the whole period, one line per transfer (not totals), with the
  transaction hash and times in UTC. Watch it being exported, or keep a
  screenshot of the settings. Then test it against your own chain list.
  Never use it as the base.
- **A match is not the end.** A transfer can match the books and still be a
  problem. In the demo, the books call a deposit "from our exchange account",
  but it came from an unknown address. Read the counterparty column.
- **Some wallets cannot sign a plain message** (for example some multi-signature
  or smart-contract wallets). Record this and use another method, such as a
  small test transfer.

## About

Built as a personal learning project by an auditor. Examples use made-up data
only. This is not advice, and it does not name or judge any company.

Some parts were drafted with help from AI. The design and final checks are my own.

## License

MIT. See [LICENSE](LICENSE).
