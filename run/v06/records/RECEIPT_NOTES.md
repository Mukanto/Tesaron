# Notes to the receipt, task tesaron_v06_receipt

Written by the Independent session (`a71798d5-242f-493a-98a1-30f26a5afe1d`), without a subagent.

## Own computation, before the call of the script (sha256sum, wc; again with Get-FileHash)

| File | SHA-256 | Bytes |
|---|---|---|
| `in\RUN_MANIFEST.json` | `97dd10e5238cb6b8df985fce755d68824de38275532c550ff86e1f7e25ff88f5` | 145926 |
| `in\RUN_LOG.jsonl` | `c75893631195bddc4d8f5c1284b0b0658ca45d6385a63f75dce32cf2280a538f` | 4329 |

The manifest's hash is the one that was sent. The three values in `RECEIPT_RECORD.json` equal these.

## From the manifest, for the post-run recomputation (step 13)

| Path in the run package | SHA-256 | Bytes |
|---|---|---|
| `RESULTS.json` | `8d821782c5c570ebf0cf2b93b9d5ac9257bf9873557ae0c03c0b9a203e7a9af5` | 6180307 |
| `F3_INPUTS/MANIFEST.json` | `4ef61e76706d599c11a3657f88b8857c83ccec003518fcd318133044831f827e` | 2965 |

These two hashes are read from the manifest; the files themselves were not in the task folder.
