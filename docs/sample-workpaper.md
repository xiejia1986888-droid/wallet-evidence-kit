# Wallet control workpaper: Example Fund Ltd (fictional), period end 2026-12-31

_Sample output from `examples/demo.py`. Fictional entity and throwaway test wallets. Case A passes, cases B and C fail on purpose._

| Time (UTC) | Step | Wallet | Result | Source | Done by | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-09T14:21:50+00:00 | 1 Challenge issued | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T14:21:50+00:00 | 2 Signature checked | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Pass | Signature from entity | Audit team | **to sign** |
| 2026-12-09T14:21:50+00:00 | 1 Challenge issued | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T14:21:50+00:00 | 2 Signature checked | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Fail | Signature from entity | Audit team | **to sign** |
| 2026-12-09T14:21:50+00:00 | 1 Challenge issued | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Issued | Auditor | Audit team | not needed |
| 2026-12-09T14:21:50+00:00 | 2 Signature checked | `0x337e56ecB958A8eE3E2bDD2cAe69028C715BF263` | Fail | Signature from entity | Audit team | **to sign** |
