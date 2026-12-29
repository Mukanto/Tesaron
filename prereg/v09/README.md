# prereg/v09

The records of the pre-registration of Tesaron v0.9, [`../PREREG_v0.9.md`](../PREREG_v0.9.md). The code is in [`../../v09/`](../../v09/README.md).

| File | What | Language |
|---|---|---|
| [`ESTIMATOR_S16F.md`](ESTIMATOR_S16F.md) | the estimator of the claim and the rule of the selection run, as written before its code | English |
| [`ESTIMATORS.md`](ESTIMATORS.md) | the other estimators and the rule of the exploration, as written before it | English |
| [`WORLD_SUPPLEMENT.md`](WORLD_SUPPLEMENT.md) | the worlds with copying sources, written by GPT-6.3 Astra; it amends [`../v07/WORLD_SPEC.md`](../v07/WORLD_SPEC.md) | English |
| `FREEZE_v0.9.json` | the freeze manifest: the code of v0.9, the used code of v0.7 and v0.8, `audit/` and `tesaron/`, the governing documents, the result of the gate | – |
| [`FREEZE_RECORD.md`](FREEZE_RECORD.md) | what was checked before the freeze; later the digests of the salt and of the plan | English |
| [`reviews/`](reviews/) | the readings and answers of GPT-6.3 Astra, with the designer's reply to each finding | English, replies Turkish |
| [`background/`](background/) | roadmap, design, exploration plan, the search for remedies | Turkish |
| [`evidence/`](evidence/) | results of the gate, of the exploration, of the contest and of the selection run; the designer's own programs | tables Turkish |

Only the pre-registration and the texts it names govern the study. Everything else is background, with superseded wordings. The three texts on estimators and worlds stand as they were written, also where their header still calls them a draft; appendix B of the pre-registration lists what is different.

**`reviews/`**

| File | What |
|---|---|
| `1_roadmap.md` | its own view of the roadmap |
| `2_decisions.md` | on the three decisions that the author had to make |
| `3_design_review.md`, `3_design_answers.md` | the design and draft 1 of the pre-registration (then with S-16) |
| `4_own_solution.md` | its own remedies for the weakest points, written without knowing the designer's |
| `5_on_S16F.md` | its opinion on the designer's remedy, S-16F |
| `6_draft3_review.md`, `6_draft3_answers.md` | draft 3 of the pre-registration, with S-16F |

**`background/`**

| File | What |
|---|---|
| `ROADMAP.md`, `DESIGN.md` | roadmap and design (last drafts) |
| `EXPLORATION_plan.md` | the plan of the exploration |
| `SUPPLEMENT_audit.md` | the designer's audit of the world supplement |
| `REMEDY_S16F.md` | the designer's remedy, written before the external answer was opened |
| `WEAK_POINTS.md`, `CONTEST_rules.md` | comparison of the two remedies; the rules of their contest |

**`evidence/`**

| File | What |
|---|---|
| `GATE.json`, `GATE.md`, `GATE_notes.md` | the gate: result, tables, the designer's recount and the events of the run |
| `LARGE_TESTS.json` | the large tests of the generator |
| `EXPLORATION.txt`, `EXPLORATION_notes.md`, `EXPLORATION_values.csv` | the exploration of 1,000 development pairs; G and Δ of every pair and estimator as exact fractions, with and without copying |
| `CONTEST.txt` | the contest on 500 further development pairs |
| `SELECTION.txt`, `SELECTION_notes.md`, `SELECTION_values.csv` | the selection run on 1,000 further development pairs |
| `programs/` | the designer's own programs: the second generator, the second estimators, the recounts, the hand-made examples, the forecasts of the pre-registration. They stand as they were run, with folder names of the working machine |

**The single records of the gate (1,001 experiments) and of the two development runs** are not in the repository. They can be made again from fixed seeds: `v09/run_gate.py` (about 34 hours of one processor core), `v09/explore/`, `v09/choice/`. `v09/tests/data/` holds 22 records of the selection run.

**Names in the background texts:** `TASARIM_v0.9.md` is `background/DESIGN.md`, `YOL_HARITASI_v0.9.md` is `background/ROADMAP.md`, `KESIF_PLANI_v0.9.md` is `background/EXPLORATION_plan.md`, `ZAYIF_NOKTALAR.md` is `background/WEAK_POINTS.md`, `COZUM_Claude.md` is `background/REMEDY_S16F.md`, `YARISMA_kurallari.md` is `background/CONTEST_rules.md`, `DENETIM_dunya_eki.md` is `background/SUPPLEMENT_audit.md`, `SPEC_v0.9_S16F.md` is `ESTIMATOR_S16F.md`, `SPEC_v0.9_estimators_taslak1.md` is `ESTIMATORS.md`, `WORLD_SUPPLEMENT_v0.9_taslak1_Astra.md` is `WORLD_SUPPLEMENT.md`, `INCELEME_KARSILIGI_8.md` and `_9.md` are the answers in `reviews/`, `v09_kod/v09` is `v09/`. Other names (`isler/…`, `GOREV_…`, `oyuncak…`, earlier drafts) are working files that are not published.
