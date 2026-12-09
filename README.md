# wallet-evidence-kit

Wallet control and year-end balance evidence for crypto audits.

A small, open tool that turns one common audit task into a fixed process:

1. Does the entity really control this wallet?
2. What was the balance on the blockchain at period end?
3. Does that balance agree with the books?

Every step writes a line to an evidence log, so each result can be traced:
what was done, where the evidence came from, when, and which steps a person
still has to sign off.

**Status:** version 0.3. Steps 1 to 3 and surprise tests work today. Steps 4 and 5 are planned.
Ethereum only for now.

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
- **What happened around the cut-off.** A balance at one block is a snapshot.
  Coins could arrive just before the period end and leave just after. Look at
  transactions on both sides of the cut-off.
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
| 4 Reconcile | Compare on-chain balances with the ledger (CSV) and list differences. | Planned |
| 5 Workpaper | Produce one workpaper from the evidence log, with reviewer sign-off. | Started |

## Try it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python examples/demo.py
```

The demo uses a made-up entity and test wallets created on your computer. It
runs three cases: the right wallet signs (pass), a different wallet signs
(fail), and the signed text was changed (fail). It then reads balances at the
period end from a pretend chain (`examples/fixture_chain.json`). In that file a
large deposit lands one block after the cut-off, and the tool correctly leaves
it out. It writes an evidence log and
a workpaper to `examples/output/`. See a sample in
[docs/sample-workpaper.md](docs/sample-workpaper.md).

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

### About the data source for step 3

- You need an Ethereum JSON-RPC endpoint that keeps **history** (often called
  an archive node). A normal node can only give today's balance, and will
  return an error for an old block.
- Free plans from several node providers include history. Use your own key.
  The tool writes only the provider's address to the log, never the key.
- Choose the time zone the entity reports in, for example `--tz America/Cayman`.
  The cut-off moves with it: 31 Dec 23:59:59 in Cayman is 1 Jan 04:59:59 UTC.
- Tested so far with a pretend chain and a simulated node. Please report any
  problem you find with a real node.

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
- **Some wallets cannot sign a plain message** (for example some multi-signature
  or smart-contract wallets). Record this and use another method, such as a
  small test transfer.

## About

Built as a personal learning project by an auditor. Examples use made-up data
only. This is not advice, and it does not name or judge any company.

Some parts were drafted with help from AI. The design and final checks are my own.

## License

MIT. See [LICENSE](LICENSE).
