# Tests of the sensitivity table (`araclar/duyarlilik.py`)

Run from `v07_kod` (low priority, no byte code, one command at a time):

```
nice -n 19 <python> -B -m unittest tests.test_duyarlilik.Mixing tests.test_duyarlilik.Draws tests.test_duyarlilik.Broken
nice -n 19 <python> -B -m unittest tests.test_duyarlilik.Parts tests.test_duyarlilik.Table tests.test_duyarlilik.Isolation
nice -n 19 <python> -B -m unittest tests.test_duyarlilik.ExpectedShare
```

26 tests, measured 4 s, 9 s and 58 s. `ExpectedShare` starts one child and does the other half of its 3,000 pairs
itself; `Parts` has one test that starts one child. At most two processes run at any time. Temporary folders lie in the
system's temporary directory and are removed.

No degree is learned. Worlds: the hand-made pairs of `tests/ornek_ab.json` and generated pairs of the namespace
`diagnostic` under `duyarlilik-test/` (seeds below 5,000). No pair of the run's prefix `duyarlilik/` is built; only its
two stream draws are compared for six seeds. No world of `study`, `calibration` or `gate`.

| Task test | Class | What it covers |
|---|---|---|
| 1 by hand | `Mixing` | the mixing rule at the edges of u; both identities against a direct evaluation of r (hand-made pair with four orders, six generated pairs); decisions and exact sums of 1,000 invented pairs against `verdict.test`; an ineligible pair is dropped; no verdict with 20 pairs |
| streams | `Draws` | u and order against a second `hashlib` calculation; orders and u spread as uniform over 4,000 seeds |
| 2 expected share | `ExpectedShare` | 3,000 pairs: for every X the mean of C2 - (X - 0.5) G(r), and of C4 likewise, within four standard errors of zero |
| 3 determinism | `Parts` | same bytes twice; interrupted and resumed; atomic write; two workers on disjoint ranges |
| 4 refusals | `Parts` | foreign, doubled, unreadable record; changed code; other N; missing experiment; range outside 0:500; stop gives 3 |
| table | `Table` | records written by hand: counts, percent, Wilson interval, both ratios, both standard deviations, the Turkish lines |
| 5 isolation | `Isolation`, `Parts` | every learner patched to raise; streams of `diagnostic` under `duyarlilik-test/` only; `parca` prints progress only |

## Broken variants (`Broken`)

| Patched | Caught by |
|---|---|
| X and 1 - X exchanged (`counts_as_r`) | `Mixing.test_the_mixing_rule_by_hand` |
| one order for all pairs (`draw`) | `Draws.test_every_pair_has_its_own_order_and_u` |
| reference taken from the reassigned vector (`reference_of`) | `Mixing.test_the_two_identities_against_a_direct_evaluation` |
| an ineligible pair counted as zero (`eligible_observations`) | `Mixing.test_an_ineligible_pair_is_dropped` |

`degrees.system_number` is the one function of `evaluation/degrees.py` left unpatched: `Degrees.numbers()` calls it
inside `evaluate_given_many` to turn a given degree into binary64. It learns nothing.

## Time

One process: 23 ms per pair. Two at once: 35 ms per pair each. The real run has 500,000 pairs: with three workers about
1 h 40 min at 35 ms (1 h 5 min if three ran as fast as one); three workers were not measured.

## The run (not started; needs approval)

```
<python> -B araclar/duyarlilik.py parca --deney 0:167   --cikti <DIR>
<python> -B araclar/duyarlilik.py parca --deney 167:334 --cikti <DIR>
<python> -B araclar/duyarlilik.py parca --deney 334:500 --cikti <DIR>
<python> -B araclar/duyarlilik.py birlestir --cikti <DIR>
```
