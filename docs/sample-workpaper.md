# Wallet evidence workpaper: Example Fund Ltd (fictional), period end 2026-12-31

_Sample output from `examples/demo.py`. Fictional entity, public demo keys and a pretend chain. Cases B, C and E fail on purpose._

| Time (UTC) | Step | Wallet | Result | Source | Done by | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Pass (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (24.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Pass (25.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | Fail (540.0 min) SLOW vs usual | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 1 Challenge issued | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Issued (surprise) | Auditor | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 2a Deadline extended | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | +16 h: Cold wallet: device kept in a bank safe | Auditor | Audit manager | **to sign** |
| 2026-12-09T15:07:24+00:00 | 2 Signature checked | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | Pass (1200.0 min) | Signature from entity | Audit team | **to sign** |
| 2026-12-09T15:07:24+00:00 | 3 Balance read | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | 12.5 ETH | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 3 Balance read | `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | 250000 USDC | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 3 Balance read | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | 3 ETH | Fixture file demo chain (fictional) | Audit team | not needed |
| 2026-12-09T15:07:24+00:00 | 3 Balance read | `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | 0 USDC | Fixture file demo chain (fictional) | Audit team | not needed |

## Balances at period end

Cut-off: 2026-12-31 23:59:59 UTC. Block 24000004 at 2026-12-31T23:59:52+00:00 (hash `0x244f6cf9ca5e07f6...`). Source: Fixture file demo chain (fictional).

| Wallet | Asset | Balance | Raw units | Decimals |
| --- | --- | ---: | ---: | ---: |
| `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | ETH | 12.5 | 12500000000000000000 | 18 |
| `0x656BD458aEDE2e5A2B5Ac83aC6b99D7fDBc9250f` | USDC | 250000 | 250000000000 | 6 |
| `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | ETH | 3 | 3000000000000000000 | 18 |
| `0xE853702970b859eDA7C9dfCD37fE8Ff730eFccE8` | USDC | 0 | 0 | 6 |
