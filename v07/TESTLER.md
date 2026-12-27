# Tests of the world generator

Run from `v07_kod` (low priority, no byte code):

```
nice -n 19 <python> -B -m unittest            # normal suite, about 2 to 3 minutes
WORLDGEN_FULL=1 nice -n 19 <python> -B -m unittest   # with the large tests
```

`[F]` marks what runs only with `WORLDGEN_FULL=1`. Several other tests use larger samples in the full run.

## S2, section 2 (parameters and expected numbers) — `tests/test_s2_numbers.py`

| Section | Test | Defect it would catch |
|---|---|---|
| 2.2 | `S2_2_2_StructuralTotals` | wrong report, atom, block or per-source counts at any grid point; wrong vocabulary size |
| 2.3 to 2.5, 2.7 | `S2_3_*`, `S2_4_*`, `S2_5_*`, `S2_7_*` | a printed expected value that does not follow from the definitions |
| 2.6 | `S2_6_ClassFacts` | unbalanced classes, per-entity flips, unbalanced residuals, unstable class fit, wrong class-fact counts |

## S2, section 3 (algorithm) — `tests/test_streams.py`

| Section | Test | Defect it would catch |
|---|---|---|
| 3.1 | `S3_1_Representation` | different canonical text or true-atom order |
| 3.2 | `S3_2_Streams` | wrong stream input, byte order, shared cursors, unbounded or non-fatal rejection, wrong shuffle direction |
| (tools) | `StatisticsHelpers` | wrong Fisher, Holm, Pearson or permutation procedure in the tests themselves |

## S2, section 7 (contract) — `tests/test_s7_01_05.py`, `test_s7_06_10.py`, `test_s7_11_14.py`

| Section | Test | Defect it would catch |
|---|---|---|
| 7.1 | `S7_01_ExternalReliabilities` | missing stratum, A and B with different vectors, wrong threshold `v < R_s`, lossy serialization; [F] non-uniform assignment to names (8,192 seeds) |
| 7.2 | `S7_02_StructureIndependence` | structure that reads truth, classes, features, reliabilities or correctness tapes ([F] 1,024 seeds) |
| 7.3 | `S7_03_Exchangeability` | a source preferred by some slot or role; incomplete role schedule; a structure stream of one world reaching the other |
| 7.4 | `S7_04_OnlyReliabilitiesShared` | any world stream shared between A and B |
| 7.5 | `S7_05_IndependentErrors` | shared or reused trials, trials consumed in row order; [F] dependent errors (4,096 worlds, Fisher, Holm) |
| 7.6 | `S7_06_ReportCounts` | counts other than the prescribed multiset; a source twice on one atom |
| 7.7 | `S7_07_MultiplicityAndTruth` | topics or overlaps chosen by truth; [F] reporter count depending on truth (4,096 worlds) |
| 7.8 | `S7_08_RuleValidity` | a wrong rule sign or truth construction (all 1,920 ground instances, closure, both truth tables) |
| 7.9 | `S7_09_EligibilityAndAttempts` | D or eligibility depending on structure; draws not bounded; a replaced or duplicated ledger seed |
| 7.10 | `S7_10_Reproducibility` | order- or thread-dependence; error cursors shared between core and extra; grid prefixes or gate runs touching other output |
| 7.11 | `S7_11_RulesCombiningEvidence` | flips not acting on whole groups; wrong admission conventions in A or B; scores other than the table of 4.3 |
| 7.12 | `S7_12_UnequalCounts` | counts not permuted or depending on another stream; [F] non-uniform slots, slots depending on the stratum (8,192 worlds) |
| 7.13 | `S7_13_Fixtures` | wrong facts, closure, conflicts, implicated reports, degrees or D on the hand examples of 8.1 to 8.3; the interventions of 8.4 changing the structure |
| 7.14 | `S7_14_EligibilityRegression` | a change of row order or trial consumption that moves D counts or eligibility |

Of section 8 only facts, closure, conflicts, implicated reports, degrees and the contents of D are tested. Rankings, AUC,
G and the permutation parts belong to a later task; the degree and implication claims of 8.4 are not computed.

## S2, sections 4, 5 and 6, and the two-ways check

| Section | Test | Defect it would catch |
|---|---|---|
| 4.4, 7.8, 7.9 | `test_two_ways.TwoWays` (2 worlds, [F] 18) | the general estimator or scorer disagreeing with the local oracle or the formulas of 2.5 and 7.9 |
| 5.1, 5.2 | `test_measures.S5_1_Measures` | wrong definition of M1 to M7 or of the supplementary measures; [F] general and oracle measures differing |
| 5.5 | `test_measures.S5_5_Selection` | exclusive endpoints, wrong decision tuple, float means, missing failure report |
| 6.1 | `test_gates.S6_1_N1` | a reliability draw in N1, structure differing from the normal one, wrong namespace or prefix |
| 6.2 | `test_gates.S6_2_N3` | N3 using another generator; the estimator reading more than the structure table |
| 6.3 | `test_gates.S6_3_N5` | bit not drawn first; wrong theory, truth of r5 or vocabulary; rules changing an implication |
| 6.4 | `test_gates.S6_4_B1` | B1 changing more than the coverage assignment; counts not following the rank; unnamed switch |
| 6.5 | `test_gates.S6_5_P1` | P1 not being the first-draft generator, or sharing code with spec2 |
| 6.6 | `test_gates.S6_6_Admission` | admission of a gate pair (also relabelled NORMAL) or of a tampered pair |
| public entry | `test_public.PublicNormalEntry` | the study constructor accepting another configuration, or changing bytes |
| bytes | `test_fixtures.Fixtures` | any change of output bytes of any entry point |

## S1, section 7 (P1) — `tests/test_p1.py`

| Section | Test | Defect it would catch |
|---|---|---|
| S1 2.2 | `P1_2_2_StructuralTotals` | wrong P1 counts |
| S1 7.1 | `P1_7_01_*` | as 7.1; [F] 8,192 seeds |
| S1 7.2 | `P1_7_02_*` | structure depending on content inputs ([F] 1,024 seeds) |
| S1 7.3 | `P1_7_03_*` | unequal slot use ([F] all 40,320), wrong per-pair topic counts, shared structure streams |
| S1 7.4 | `P1_7_04_*` | streams shared between A and B |
| S1 7.5 | `P1_7_05_*` | more or fewer than one draw per report, tapes affecting other sources; [F] dependent errors |
| S1 7.6 | `P1_7_06_*` | a source without 7L reports |
| S1 7.7 | `P1_7_07_*` | topic choice consulting truth; [F] count depending on truth |
| S1 7.8 | `P1_7_08_*` | invalid rule or truth |
| S1 4.3 | `P1_4_3_DisagreementOracle` | estimator differing from the disagreement counts |
| S1 7.9 | `P1_7_09_*` | wrong eligibility on forced cases; non-fatal rejection exhaustion |
| S1 7.10 | `P1_7_10_*` | irreproducible output |

## Broken generators — `tests/test_broken.py`

Each variant is patched in inside the test; the named test is run unchanged (passes) and patched (fails by assertion).

| # | Broken variant | Caught by |
|---|---|---|
| 1 | the structure reads a reliability (class roles rotated by the most reliable source) | 7.2 intervention test |
| 2 | source order follows reliability (coverage slots), under normal provenance | 6.6 admission; 7.2 intervention test |
| 3 | one report error shared by two sources (double atoms of E) | 7.5 one-trial test; 7.5 extra-stream test |
| 4 | a topic chosen by truth (R topics with true r4 first) | 7.7 truth interventions |
| 5 | wrong rule sign (rule 3) | 7.8 validity |
| 6 | core trials consumed in row order | 7.5 row-permutation test; 7.14 regression |
| 7 | B reuses an A stream (features) | 7.3 disjoint streams; 7.4 isolation |
| 8 | reporter count tied to truth (double atoms on true r2) | 7.7 truth interventions |
| 9 | flip applied to a single entity | 7.11 forced flip; 2.6 balance |
| 10 | counts not permuted | 7.12 coverage-permutation test |
| 11 | classes balanced globally, not within groups | 2.6 balance |
| 12 | extra errors drawn from the core streams | 7.10 cursor independence |
| 13 | feature residuals drawn independently | 2.6 mean equals prototype |
| 14 | head reporter allowed among the inputs (incomplete schedule) | 7.3 role frequencies |

# Tests of the evaluation chain, part 1 (`evaluation/`)

The files `tests/test_ev_*.py` run with the commands above. Generated worlds lie in the namespace `diagnostic` under the
prefix `evaluation-part1/`; on them labels come from a seeded coin and degrees are invented, and learned degrees are only
compared between the two ways (never printed, never combined with labels). `test_ev_common.py` holds helpers only.

| Task test | File | What it covers |
|---|---|---|
| 1 two ways | `test_ev_two_ways.py` | degrees general = local for `rules`, `no_rules`, `no_class` (2 worlds, [F] 6; the general way takes about 23 s per world); scores general = fast on 18 worlds with 3 invented vectors (one with ties); AUC by counting = `tie_aware_auc`; permutation mean table = enumeration (6 worlds, [F] 18); fallback for ties, a degree equal to a weak score, below one, equal to a strong one |
| 2 S2 section 8 | `test_ev_examples.py` (8.1 to 8.3), `test_ev_constructions.py` (8.4) | every printed degree, score, AUC, G and reassignment; 8.4 on a hand-written system input with the full schedule at g = 2, J = 40 (general estimator for `rules` there only [F], for `no_rules` always; `local` and `topicwise` always) |
| 3 S2 9.4 | `test_ev_examples.py` | the seven logical fixtures through the general way; the topicwise degrees equal the general ones |
| topicwise way | `test_ev_topicwise.py` | topicwise = general on normal worlds (2, [F] 6), N1, both branches of N5 (on N1 and N5 `no_class` [F] only), two P1 worlds, the A worlds of 8.1 to 8.3, a two-stage chain, an atom outside the vocabulary and 200 random small theories; topicwise = local on 30 normal worlds, three arms; refusals |
| 4 absolute values | `test_ev_examples.py` | G = 4/7; a labelled set with hand-computed AUC, permutation mean and Delta; max(d1, d2) against d3 (2/3, 1/2); two weak scores with different memberships |
| 5 invariances | `test_ev_invariance.py` | renamed sources, reordered reports, mappings, rules and entities, strictly increasing degree change |
| 7 isolation | `test_ev_isolation.py` | of the five modules of part 1 only: import list, forbidden names, no file access, parameters of the public functions |

Of 8.4 not built: the parts of C2 and C4 that need reliabilities (S2 gives the constructions none) and the claim that the
patterns have positive probability under the generator.

## Broken evaluation code — `tests/test_ev_broken.py`

Each variant is patched in inside the test; the named test is run unchanged (passes) and patched (fails by assertion).

| # | Broken variant | Patched | Caught by (`test_ev_examples`) | Expected, got when broken |
|---|---|---|---|---|
| 1 | ties get full credit | `ranking.combine` | 8.1 world B | AUC_OR 1/4, got 1/2 |
| 2 | OR and D pooled | `ranking.split` | 8.2 example | (AUC_OR, AUC_D, M) = (1/8, 0, 1/16), got (1/10, 1/10, 1/10) |
| 3 | weak statements dropped | `forms.build` | weak scores | D scores 0.004 and 0.006, got none |
| 4 | weak statements treated as equal | `forms.class_memberships` | weak scores | 0.004 and 0.006, got 0.005 twice |
| 4 | the same, in the table only | `forms.weak_value` | weak scores in the table | mean AUC_D 0, got 1/2 |
| 5 | strong and weak class exchanged | `forms.class_memberships` | weak scores | OR (b, t) 0.8, got 0.6 |
| 6 | identity assignment left out | `ranking.assignments` | 8.2 example | means (1/2, 1/2, 1/2), got (95/184, 12/23, 191/368) |
| 7 | product in place of max-min | `forms.conjunction` | 8.2 example | D score 1/3, got 1/9 |
| 8 | G divided by 56 | `ranking._number_of_pairs` | four right, four wrong | 4/7, got 2/7 |
| 9 | AUC difference scaled | `ranking._difference` | small labelled set | (delta_or, delta_d, Delta) = (-3/8, 1/24, -1/6), got twice that |
| 10 | estimator blind to R | `degrees.estimate_support` | arrangements | c, d, e 1/3, got 2/3 |
| 11 | estimator blind to C | `degrees.estimate_support` | arrangements | a, b 1/3, got 2/3 |
| 12 | estimator blind to E | `degrees.estimate_support` | arrangements | f, g 1/3, got 1/2 |
| 13 | degrees in the right order with wrong values | `degrees.system_number` | 8.1 degrees | 1/3, got 1/6 |
| 14 | degrees matched by position in place of name | `ranking._paired` | four right, four wrong | 4/7, got -4/7 |
| 15 | the rule-free arm scored with rules off in B | `scoring._theory` | 8.1 world B | two D statements, got none |
| 16 | topicwise: links between pieces skipped | `degrees._link` | 8.2 degrees | world B: a 1/4, got 3/4 |
| 17 | topicwise: two suppliers not counted | `degrees._supply` | 9.4 two initial suppliers | a, b 2/3, got 1/3 |

Variants 10 to 12 patch what the general way uses; the other ways of the same tests are untouched.
