# prereg/v08

The records of the pre-registration of Tesaron v0.8, [`../PREREG_v0.8.md`](../PREREG_v0.8.md). The code is in [`../../v08/`](../../v08/README.md); worlds and measures are those of [`../v07/`](../v07/README.md).

| File | What | Language |
|---|---|---|
| [`ESTIMATORS.md`](ESTIMATORS.md) | the two estimators S-13 and S-14; frozen with the pre-registration | English |
| `FREEZE_v0.8.json` | the freeze manifest: code of v0.8, the used code of v0.7, `audit/` and `tesaron/`, the three governing documents | – |
| [`FREEZE_RECORD.md`](FREEZE_RECORD.md) | what was checked before the freeze; later the digests of the salt and of the plan | English |
| [`reviews/`](reviews/) | the two readings by GPT-6.3 Astra: its own view for the roadmap, and the pre-registration (draft 1) with the answer to each finding | reviews English, answers Turkish |
| [`background/`](background/) | roadmap with the author's three decisions, plan of the exploration, design | Turkish |
| [`evidence/`](evidence/) | results of the gate and of the exploration, and the programs behind the numbers of the pre-registration | tables Turkish |

Only the pre-registration, `ESTIMATORS.md` and `../v07/WORLD_SPEC.md` govern the study. Everything else is background, with superseded wordings.

**Programs in `evidence/`.** They stand as they were run, with folder names of the working machine.

| File | What |
|---|---|
| `exploration_run.py`, `exploration_estimators.py` | the exploration of 1,000 development pairs |
| `EXPLORATION.txt`, `EXPLORATION_values.csv` | its summary; G and Δ of every pair and estimator as exact fractions |
| `forecasts.py` | the forecasts of §2 and the table of §7 |
| `second_program.py` | the second program that computed 20 of these pairs again |
| `hand_example.py` | the hand-made example |
| `gate_recount.py` | the recount of the gate's decisions |

**The single records of the gate (1,001 experiments)** are not in the repository (35 MB). They can be made again from fixed seeds with `v08/run_gate.py`, in about 34 hours of one processor core.

**Names in the background texts:** `TASARIM_v0.8.md` is `background/DESIGN.md`, `KESIF_PLANI.md` is `background/EXPLORATION_plan.md`, `YOL_HARITASI_v0.8.md` is `background/ROADMAP.md`, `SPEC_v0.8_estimators.md` is `ESTIMATORS.md`, `INCELEME_KARSILIGI_6.md` is `reviews/2_prereg_answers.md`, `v08_kod/v08` is `v08/`. Other names (`isler/…`, `kesif/…`, `GOREV_…`, earlier drafts) are working files that are not published.
