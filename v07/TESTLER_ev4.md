# Tests of the evaluation chain, part 4 (the gate)

Run from `v07_kod` (low priority, no byte code, one command at a time):

```
nice -n 19 <python> -B -m unittest discover -p "test_ev4_*.py" -t . -s tests
WORLDGEN_FULL=1 nice -n 19 <python> -B -m unittest discover -p "test_ev4_*.py" -t . -s tests
```

62 tests (2 skipped without `WORLDGEN_FULL=1`), measured 5 min 22 s; the six defect experiments are most of it (task target
was about 3 minutes). With `WORLDGEN_FULL=1` the five other files take 2 min 53 s.

`EV4_SHOW=1` prints which lines of the judgement failed in the defect tests. At most two processes run at any time: the
defect tests start one child, the driver test starts one child and does the other range itself.

The driver tests write under `v07_kod/_gecici6/` and remove what they made.

Worlds: namespace `diagnostic` under `evaluation-part4/` (experiments 0 and 1 of a pool, seeds below 2,000), except the
slow-way test, which uses the gate namespace with the development seeds 990000001 and 990000002 and the pool prefixes
`eval-*` (P1: its fixed name rule). No world of `study` or `calibration`. No clean pass count of a diagnostic experiment is
a result.

| Task test | File | What it covers |
|---|---|---|
| 1 judgement | `test_ev4_judge.py` | records written by hand: missing, doubled, foreign, mixed code/setting/N/versions; 38 passes and 39 fails on all twelve counting lines; no verdict; one broken pair among 500,000; first-experiment requirements; drift at, inside and outside four standard errors, both signs, zero standard error; slow way |
| 2 streams | `test_ev4_streams.py` | pinned answers and a second `hashlib` calculation on 500 seeds; independent of call order; ties and coins; names disjoint from generator streams; `[F]` chi-squared over the 40,320 orders |
| 3 conditions | `test_ev4_conditions.py` | hand-made pair: T (C2 = 19/112, C4 = 1697/40320), N6 (C2 = -57/112, C4 = -3343/40320), N3 (G = 1/28, Delta = -1585/28224), the vectors of N2 and N7; exact zero means of N2 over all 40,320 reassignments with and without a tie and of N7 over coin and reassignments; the normal pool calls no learner (source read, and learners patched to raise) |
| 4 the gate can fail | `test_ev4_defects.py` | the table below |
| 5 driver | `test_ev4_driver.py` | interrupted and resumed run gives the same bytes (clock patched); atomic write; record of another run refused; two processes on disjoint ranges; refusal of incomplete, doubled, foreign, unreadable and mixed sets; exit codes 0, 1, 2, 3; key list of a normal record; `[F]` a trial run of all five pools |
| slow way | `test_ev4_slow.py` | fast against both ways on the gate pools (normal suite: each pool at one seed or both, N1 and N5 at one seed each; `[F]` all at both); a difference is noticed; the pools lie in namespace `gate` under their prefixes |

## The gate can fail

Each defect is patched in and one experiment of the condition is run (N = 1,000, diagnostic, without the slow way).
"Lines" are the lines of `gate.judge` that failed; an experiment's false pass alone does not fail a counting line (the
limit is 38 of 500), so with one experiment the drift, identity and first-experiment lines are what fail.

| # | Defect (patched) | Condition, experiment | Expected, written before the run | Decisions | Failed lines |
|---|---|---|---|---|---|
| 1 | degrees learned from B (`pair._learning_input`) | N1, 1 | C2 passes | C2, C4, K, main all pass | drift C2, C4, K |
| 2 | the half of the reference left out, C2 = G(d) (`pair._c_value`) | N7, 1 | C2 passes | C2, C4, main pass | drift C2, C4 |
| 2a | the factor 1/2 forgotten, C2 = G(d) - G(r) | T, five pairs | identity of T broken | identity false | identity T |
| 3 | G with the opposite sign (`ranking.G`) | T, 0 | T fails | C2 fails, identity holds | required C2 |
| 4 | the normal generator in place of B1 (`gates.b1_pair`) | B1, 0 | identity broken | identity false, C2 and C4 fail | identity B1, required C2, C4 |
| 5 | rules on in both arms of K (`arms.learn`) | P1, 0 | K fails | K fails | required K |
| 6 | a reassignment that changes nothing (`gate.draw_n2`) | N2, 1 | N2 passes | G and Delta pass | drift G, Delta |

"The half forgotten" can be read as in part 2 (the factor 1/2, row 2a) or as the whole term (row 2). Only the second makes
C2 pass on N7; the first breaks the identity of T. Both are caught.
