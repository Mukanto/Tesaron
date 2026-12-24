# Final record of the post-run recomputation (PRR) of Tesaron v0.6

Written by the Independent session (`a71798d5-242f-493a-98a1-30f26a5afe1d`) by the rule of PREREG v0.6 §8 step 13, point 6, beside `COMPARE_1.json`, which is not changed.

- **Confirmed:** none
- **Withdrawn:** none
- **Open:** none

Status line of the last report: `status complete; withdrawn blocks: none`

## The material

| Item | Value |
|---|---|
| Results commit (public `main` when it was cloned) | `861591b68b4cafdb2761a496df14a2dc06b66255` |
| Freeze commit | `48e0037a58a9733eaaa35303c35733f668d4857f`; no file under `audit/`, `tesaron/` or `prereg/PREREG_v0.6.md` differs between the two |
| `RUN_MANIFEST.json` | `97dd10e5238cb6b8df985fce755d68824de38275532c550ff86e1f7e25ff88f5`, the one received in step 12 |
| `RESULTS.json` | `8d821782c5c570ebf0cf2b93b9d5ac9257bf9873557ae0c03c0b9a203e7a9af5`: the receipt notes, the entry in the manifest and the file agree |
| `F3_INPUTS/MANIFEST.json` | `4ef61e76706d599c11a3657f88b8857c83ccec003518fcd318133044831f827e`: the receipt notes, the entry in the manifest and the file agree |

## The tools, in the order of the calls

| Call | Exit status | Report | SHA-256 of the report |
|---|---|---|---|
| `inputs_check.py` on the run's `F3_INPUTS/` | 0, "the same: 33 files" | none | |
| `check_inputs.py` on the run's `F3_INPUTS/`, before any agent | 0; 153 checks and 33 field entries, none failed | `INPUT_CHECK_1.json` | `81cca7033c4dc178e07c5b48203ab354fb0ef72e470fe8b98b2ded62597c7fe2` |
| `inputs_check.py` on the agent's `inputs/`, before the start | 0, "the same: 33 files" | none | |
| `inputs_check.py` on the agent's `inputs/`, after the end | 0, "the same: 33 files" | none | |
| Format check, round 1: `compare.py` with the synthetic reference | 4 (by design); `valid` true, `json_error` null, 0 `schema_errors` | `FORMAT_CHECK_1.json` | `2970da3ab81596673d71a16e7c9715dcb65badc3fefe7ef34a69513c489edc29` |
| `compare.py` with the run's `RESULTS.json` | 0 | `COMPARE_1.json` | `00e2d9cff332cea080e02544e9c58a6a2f8d813921b011fdcc347fcfc612c995` |

`COMPARE_1.json` holds: 0 disagreements, 0 objections, 0 input failures, nothing pending, the PRR and the input check complete, the presence of `BOOTSTRAP.json` "agrees", 14 identities
of the run's file checked and none failed. Of the format check only the three named fields were read. `INPUT_CHECK_2.json`, `COMPARE_2.json` and a settlement were not needed.

## The register of agents (`AGENTS.md`)

| No. | Role | Task folder | Time before the start (UTC) | Agent id |
|---|---|---|---|---|
| 1 | PRR agent, first attempt | `E:\Independent\tasks\tesaron_v06_prr` | 2026-12-24T17:34:27Z | `a9f086145e8fe7087` |

This is the only line. No resolution agent and no further PRR agent was started. The agent was not stopped by a usage limit and not resumed. Its whole prompt was `MESSAGE.txt`,
whose text I compared with §6.1 (the same, with the folder and the interpreter filled in).

## The versions of the agent's files

| File | SHA-256 |
|---|---|
| `output\PRR_RESULT.json`, the only version (copy in `format_1\`); no correction was needed | `3b1914923738e45016e962d10be708bc217b010571ae4cb67cf94eb77feca9bb` |
| `output\INPUT_CHECKS.json`, the only version | `c187b9e3c2c7f1e98639534817aa83f1beaa30db915758a19beb48626c1bfde1` |
| `output\code\prr.py` | `20906921fb3b663c899fe73485fd5e26182050b81484690a179b6486a7618ec4` |
| `output\code\verify.py` | `632f0ce3b109c82a8afb89b1ae6b2793a2261d49092ce48b7f920adca0191270` |
| `output\code\check_schema.py` | `121d4743a274f1f12bd145cc3e496bbb607e2163925602ccf4731b3b2a497735` |
| `output\code\mutate.py` | `0b887bf0e0b3aa5c76cf882b3a83e46adba9224c603d887fd636149fd315c0ca` |

**Notes:** the agent wrote no `NOTES.md`. Its closing message says that it found nothing unclear and no difference between the instructions and sections 3, 4 and 6.1 of the PREREG.

## What the transcript shows about the rules of the folder

Transcript: `agent-a9f086145e8fe7087.jsonl` in this session's `subagents` folder, 90 lines, SHA-256 `33cc62bfc345969943ff31bd85f96c6d7a9d884b860bcab915fc9e27899b0708` (as it is, account
identifiers not removed). I read the list of its 17 tool calls with their commands, not every line of its code.

- **Reads outside the folder:** one. The agent read the log of its own background command, which the harness keeps in this session's temporary folder. It holds one status line, the run time and the exit code.
- **Writes outside the folder:** none by the agent. The harness itself saved that log and one long output (an excerpt of the PREREG) in its temporary folder; the agent did not read the excerpt there.
- **Network, git, other agents, search in earlier material:** none.
- **Blindness:** a search of the transcript for the results commit, the run's folder, the salt digest, this check folder and the repository's address found nothing. The agent did not list or open anything beside its task folder.
- **The PREREG:** it read lines 168 to 715 (§3 and §4) and 733 to 965 (§6.1), and the list of all headings of the file.
- **Imports:** the standard library only.
- **Deleted file:** a test copy with planted errors, `output\scratch\mutated.json`, written and deleted by the agent; it says so itself.
- **Processes:** its two long programs use `ProcessPoolExecutor()` with the default number of processes. They ran for about 9 and 5 seconds; the test with planted errors ran the second one again.

## An additional look, no part of the rule

A direct comparison of the two JSON files by a few lines of my own: 143,884 single values, the same keys, lengths and types; one value is not the same string, `h1.p`, which the rule compares with the tolerance of 10⁻¹².
