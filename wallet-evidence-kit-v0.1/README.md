# wallet-evidence-kit

Wallet control and year-end balance evidence for crypto audits.

A small, open tool that turns one common audit task into a fixed process:

1. Does the entity really control this wallet?
2. What was the balance on the blockchain at period end?
3. Does that balance agree with the books?

Every step writes a line to an evidence log, so each result can be traced:
what was done, where the evidence came from, when, and which steps a person
still has to sign off.

**Status:** version 0.1. Steps 1 and 2 work today. Steps 3 to 5 are planned.
Ethereum only for now.

## What this tool can show

- **Control of a wallet.** The entity signs a message that the auditor wrote.
  If the signature matches the wallet, someone with the wallet's private key
  signed it. The private key is never shared and no funds move.
- **Fresh evidence.** Each message has a random code (a "nonce"), so an old
  signature cannot be reused.
- **A clear trail.** Each step is logged with its source and time.

## What this tool cannot show

Please read this part. It matters as much as the part above.

- **Legal ownership.** A signature shows someone holds the key. It does not
  show who owns the coins under the law, or that no one else holds the key.
- **Completeness.** It only checks the wallets you are given. It cannot find
  wallets the entity did not tell you about.
- **Off-chain deals.** Coins can be lent out, locked to earn rewards, or given
  as security for a loan. A contract or a side agreement can change who
  really owns them. The blockchain may not show this.
- **Value.** It does not measure fair value.

Use it together with other evidence, such as board minutes, bank records,
contracts and your own judgement.

## How it works

| Step | What happens | Status |
| --- | --- | --- |
| 1 Challenge | The auditor creates a message naming the entity, wallet, period end and a nonce. | Done |
| 2 Verify | The entity signs it. The tool checks the signature came from that wallet and that the text was not changed. | Done |
| 3 Balance | Read the wallet balance at the last block of the period from public blockchain data. Record the block number and source. | Planned |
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
(fail), and the signed text was changed (fail). It writes an evidence log and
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
```

## Process rules

The code is the easy part. These rules are what make the result worth trusting.

- **The auditor sends the challenge directly** to the person who controls the
  wallet, not through someone who could pass it on.
- **Never ask for a private key or a seed phrase.** Only the signature.
- **A person signs off.** Results marked "to sign" in the workpaper need a
  reviewer before they count as audit evidence.
- **Some wallets cannot sign a plain message** (for example some multi-signature
  or smart-contract wallets). Record this and use another method, such as a
  small test transfer.

## About

Built as a personal learning project by an auditor. Examples use made-up data
only. This is not advice, and it does not name or judge any company.

Some parts were drafted with help from AI. The design and final checks are my own.

## License

MIT. See [LICENSE](LICENSE).
