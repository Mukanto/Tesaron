# prereg

The pre-registrations of Tesaron and their records. Files named in a freeze manifest never change again, also where their header still calls them a draft; what
happened afterwards stands in the freeze record and in the report of the version.

| Version | Pre-registration | Freeze | Reviews and studies |
|---|---|---|---|
| v0.2 | [`PREREG_v0.2.md`](PREREG_v0.2.md) | [`FREEZE_v0.2.json`](FREEZE_v0.2.json), [`FREEZE_RECORD.md`](FREEZE_RECORD.md) | [`reviews/`](reviews/) (three blind reviews), `DRAW_STUDY.json`, `F4_PREFREEZE.json` |
| v0.3 | [`PREREG_v0.3.md`](PREREG_v0.3.md) | [`v03/FREEZE_v0.3.json`](v03/FREEZE_v0.3.json), [`v03/FREEZE_RECORD.md`](v03/FREEZE_RECORD.md) | [`v03/`](v03/): two blind reviews, design studies |
| v0.4 | plans only, no freeze: [`v04/DIAGNOSIS_PLAN.md`](v04/DIAGNOSIS_PLAN.md), [`v04/PRESTUDY_PLAN.md`](v04/PRESTUDY_PLAN.md) | – | the outputs of both studies |
| v0.5 | [`PREREG_v0.5.md`](PREREG_v0.5.md), plan [`v05/PLAN.md`](v05/PLAN.md) | [`v05/FREEZE_v0.5.json`](v05/FREEZE_v0.5.json), [`v05/FREEZE_RECORD.md`](v05/FREEZE_RECORD.md) | [`v05/`](v05/): two blind reviews, the density study |
| v0.6 | [`PREREG_v0.6.md`](PREREG_v0.6.md), plan [`v06/PLAN_v0.6_A7b.md`](v06/PLAN_v0.6_A7b.md) | [`v06/FREEZE_v0.6.json`](v06/FREEZE_v0.6.json), [`v06/FREEZE_RECORD.md`](v06/FREEZE_RECORD.md) | [`v06/`](v06/): development studies; [`v06/reviews/EVIDENCE_v0.6.md`](v06/reviews/EVIDENCE_v0.6.md) lists the evidence of the reviews with hashes |
| v0.7 | [`PREREG_v0.7.md`](PREREG_v0.7.md), world specification [`v07/WORLD_SPEC.md`](v07/WORLD_SPEC.md) | [`v07/FREEZE_v0.7.json`](v07/FREEZE_v0.7.json), [`v07/FREEZE_RECORD.md`](v07/FREEZE_RECORD.md) | [`v07/`](v07/README.md): plan, design, four external reviews with their answers, gate and sensitivity table |
| v0.8 | [`PREREG_v0.8.md`](PREREG_v0.8.md), estimators [`v08/ESTIMATORS.md`](v08/ESTIMATORS.md) | [`v08/FREEZE_v0.8.json`](v08/FREEZE_v0.8.json), [`v08/FREEZE_RECORD.md`](v08/FREEZE_RECORD.md) | [`v08/`](v08/README.md): roadmap, exploration, design, two external readings, gate |
| v0.9 | [`PREREG_v0.9.md`](PREREG_v0.9.md), estimators [`v09/ESTIMATOR_S16F.md`](v09/ESTIMATOR_S16F.md) and [`v09/ESTIMATORS.md`](v09/ESTIMATORS.md), worlds [`v09/WORLD_SUPPLEMENT.md`](v09/WORLD_SUPPLEMENT.md) | [`v09/FREEZE_v0.9.json`](v09/FREEZE_v0.9.json), [`v09/FREEZE_RECORD.md`](v09/FREEZE_RECORD.md) | [`v09/`](v09/README.md): roadmap, exploration, contest, selection run, design, six external readings, gate |

**Reading a freeze record.** It is written at the freeze and later sections are appended, never changed. "Not yet drawn" in its first part is therefore followed further down by the
section on the salt.

**`*_sealed*.json` in `v06/`** come from sealed development studies with real labels. The designer read only the outputs that were declared open beforehand
(PREREG_v0.6 §2).

The freeze records, the manifests, the reviews and this file are outside the freeze manifests.
