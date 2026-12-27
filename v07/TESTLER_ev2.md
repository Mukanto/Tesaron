# Tests of the evaluation chain, part 2 (pair values, isolation, seal)

Run from `v07_kod` (one process, low priority, no byte code):

```
nice -n 19 <python> -B -m unittest tests.test_ev2_example tests.test_ev2_generated tests.test_ev2_gate tests.test_ev2_seal tests.test_ev2_isolation tests.test_ev2_broken
```

`WORLDGEN_FULL=1` adds larger samples: 100 pairs per generated-world test, 4 normal pairs on both ways, and N1 and P1 on both
ways. Generated worlds lie in the namespace `diagnostic` under the prefix `evaluation-part2/` (g = 2, J = 40). No world in
`study` or `calibration`. On normal pairs no value that joins learned degrees with scoring data is computed openly, and no
assertion message holds a value. `test_ev2_common.py` holds helpers only; `ornek_ab.json` holds the content of
`v07_plan/ORNEK_AB.json` with LF line ends (SHA-256 recorded and checked).

| Task test | File | What it covers |
|---|---|---|
| 1 hand-made pair | `test_ev2_example.py` | every number of `expected` through `evaluate`, both ways and `direct_mean=True`; the descriptive AUC parts counted by hand; fast ways give the same result |
| 2 changes | `test_ev2_example.py` | renamed together; only A renamed; another B; other true atoms and reliabilities; the separate learning process |
| 3 generated | `test_ev2_generated.py` | sealed on 20 normal pairs (2 on both ways); C2 = G(r)/2, C4 = Delta(r)/2; reversed r; N5 K = 0 on 20 pairs; B1 counts = r on 20 pairs; N1 and P1 open, N5 gives K alone |
| gate calls | `test_ev2_gate.py` | `OnlyK` for N5 (three fields, no value by another way); `full=False` equals the full values and learns L and 0 only; `general_no_class=False`; vectors of one value (`method` "constant", checked by enumeration); `evaluate_given_many` equals single calls and `ranking.delta`; the count arm equals part 1's |
| 4 seal | `test_ev2_seal.py` | texts, pickle, copy, attributes, iteration, comparison, dataclass helpers, forging, logging, subprocess, errors of a sealed evaluation, every refusal of `verify_permit` and `open_sealed` |
| 5 isolation | `test_ev2_isolation.py` | imports and names of the six blind modules; `truth` imported by `pair` alone; the child process loads neither |
| 6 broken variants | `test_ev2_broken.py` | the table below |

## Broken code of part 2

Each variant is patched in inside the test; the named test is run unchanged (passes) and patched (fails by assertion, no
error). The named tests use the hand-made pair only.

| # | Broken variant | Patched | Caught by (`test_ev2_example`; 14 to 16 in `test_ev2_gate`) | Expected, got when broken |
|---|---|---|---|---|
| 1 | degrees learned from B | `pair._learning_input` | `FreshValues.test_learned_degrees` | rules degrees (6/7, 5/6, 3/4, 2/5, 4/7, 2/3, 3/5, 1/2), got (2/5, 2/5, 3/5, 2/3, 1/2, 3/5, 3/5, 1/2) |
| 2 | accuracies from A | `pair._accuracy_world` | `FreshValues.test_accuracies_and_g` | G(L) 41/168, got 13/840 |
| 3 | r in place of L | `pair.SYSTEM` | `FreshValues.test_c2` | C2 25/336, got 19/112 |
| 4 | half on the wrong term | `pair._c_value` | `FreshValues.test_c2` | C2 25/336, got -73/336 |
| 5 | half forgotten | `pair._c_value` | `FreshValues.test_c4` | C4 6017/40320, got 3/28 |
| 6 | labels exchanged | `truth.labels` | `FreshValues.test_the_two_aucs` | (AUC_OR, AUC_D) (37/56, 5/6), got (19/56, 1/6) |
| 7 | NEG labelled like POS | `truth._is_correct` | `FreshValues.test_the_two_aucs` | (37/56, 5/6), got (41/96, 2/3) |
| 8 | K with the opposite sign | `pair._k_value` | `FreshValues.test_k` | K 1/56, got -1/56 |
| 9 | names of A and B shifted | `pair._learning_input` | `FreshValues.test_c2` | C2 25/336, got -9/112 |
| 10 | reliabilities of B permuted, not checked | `truth.reliabilities` | `Refusals.test_reliability_vectors_must_be_the_same_by_name` | `ValueError`, got a result with G(r) -11/56 |
| 11 | ineligible pair replaced silently | `pair._refused` | `Refusals.test_an_ineligible_pair_has_counts_and_no_value` | not eligible, counts OR (5, 3), D (0, 0); got an eligible result of another pair |
| 12 | global cache reaches the learner | `truth.labels` and `arms.learn` | `ChangesOfThePair.test_other_scoring_data_leaves_degrees_and_scores` | rules degrees as above, got each times n/(n+1), n from the pair labelled before |
| 13 | seal opened in development | `pair._is_open` | `FreshValues.test_a_pair_that_looks_generated_is_sealed` | `Sealed`, got `Result` |
| 13 | normal mode listed as open | `pair.OPEN_GATE_MODES` | the same | `Sealed`, got `Result` |
| 14 | N5 returns an open result | `pair._is_only_k` | `FreshGateValues.test_an_n5_pair_gives_k_alone` | `OnlyK`, got `Result` |
| 15 | narrow C4 without the half | `pair._values` | `FreshGateValues.test_the_narrow_c4` | C4 6017/40320, got 3/28 |
| 16 | Delta of a constant vector is M | `pair._constant_mean` | `FreshGateValues.test_the_delta_of_a_constant_reference` | (Delta(r), C4) = (0, 551/2880), got (7/12, -289/2880) |

## What the seal does not do

It guards against accidents, not against intent. Code in the same process can still read the contents: through the closure of
`seal._vault`, `gc.get_objects`, a debugger or a frame hook during `evaluate`, by calling the private `pair._values`, by
patching `pair._is_open`, or by putting a generated world's scoring data into `pair.hand_pair`. The permit check reads the
files at the time of `verify_permit`; it does not check what is already loaded in the process, nor the frozen package.
