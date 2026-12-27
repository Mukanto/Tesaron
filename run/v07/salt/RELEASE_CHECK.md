# Check before the release of the salt record, Tesaron v0.7

Written by the Independent session (`a71798d5-242f-493a-98a1-30f26a5afe1d`), without a subagent, before the record was released.

| Item | Value |
|---|---|
| Public `main`, read from `https://github.com/Mukanto/Tesaron.git` | `b72e5e18da5c5c7d741bad7e0f3971578038478c` |
| Time of the reading | 2026-12-27T16:12:45Z |
| Freeze commit | `0d02cbd90889276618511b00526cf147f4ba1bd5`, the parent of that commit and so held by `main` |
| Changed since the freeze commit | only `prereg/v07/FREEZE_RECORD.md`; the section "## Digests of the salt and of the plan (addendum)" was added |
| SHA-256 of the salt in that section | `06098a5f6d746743cb6fbc64e1f987129aa758fd63dac0fc78067b331497d2f5` |
| SHA-256 of the salt in my record (own computation, and the program with `--read`, exit 0) | `06098a5f6d746743cb6fbc64e1f987129aa758fd63dac0fc78067b331497d2f5` |
| Result | equal; the record is released |

The copy at `out\release\SALT_RECORD.json` is byte for byte the record of the draw. The digest of `PLAN.json` is not in the section yet; the section says that it follows in a commit of its own.
