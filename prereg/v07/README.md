# prereg/v07

The records of the pre-registration of Tesaron v0.7, [`../PREREG_v0.7.md`](../PREREG_v0.7.md). The code is in [`../../v07/`](../../v07/README.md).

| File | What | Language |
|---|---|---|
| [`WORLD_SPEC.md`](WORLD_SPEC.md) | world specification, written by GPT-6.3 Astra; frozen with the pre-registration | English |
| `FREEZE_v0.7.json` | the freeze manifest: code, the used modules of `audit/` and `tesaron/`, the two governing documents | – |
| [`FREEZE_RECORD.md`](FREEZE_RECORD.md) | what was checked before the freeze; later the digests of the salt and of the plan | English |
| [`reviews/`](reviews/) | the four readings by GPT-6.3 Astra (plan, evaluation design, code, pre-registration), each with the answers | reviews English, answers Turkish |
| [`background/`](background/) | plan, evaluation design, first draft of the specification, the designer's audits of specification and code | Turkish; the draft English |
| [`evidence/`](evidence/) | results of the gate, the sensitivity table and the calibration; the program of the hand-made example | Turkish |

Only the pre-registration and `WORLD_SPEC.md` govern the study. Everything else is background and shows how the text came about, with superseded wordings.

**The single records of the gate (1,502 experiments) and of the sensitivity table (500)** are not in the repository (19 MB). Both can be made again from fixed seeds with `araclar/kapi.py` and `araclar/duyarlilik.py`; the gate takes about 13 hours of one processor core.

**Names in the background texts.** They were written in a working folder. What they call

| there | is here |
|---|---|
| `SARTNAME_uretec.md`, S2 | `WORLD_SPEC.md` |
| `SARTNAME_uretec_taslak1_Astra.md` | `background/WORLD_SPEC_draft1.md` |
| `TASARIM_degerlendirme.md` | `background/DESIGN_evaluation.md` |
| `SARTNAME_denetimi_1.md`, `_2.md` | `background/AUDIT_world_spec_draft1.md`, `_draft2.md` |
| `DENETIM_1_uretec.md`, `DENETIM_2_degerlendirme.md` | `background/AUDIT_code_generator.md`, `AUDIT_code_evaluation.md` |
| `INCELEME_KARSILIGI_1.md` to `_4.md` | `reviews/*_answers.md` |
| `ORNEK_AB.json` | `v07/tests/ornek_ab.json` |
| `v07_kod/` | `v07/` |

Other names (`isler/…`, `denetim_betikleri/…`, `GOREV_…`, earlier drafts) are working files that are not published.
