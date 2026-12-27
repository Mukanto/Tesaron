# Tests of the evaluation chain, part 3 (tests, verdict, printed text)

Run from `v07_kod` (low priority, no byte code):

```
nice -n 19 <python> -B -m unittest discover -p "test_ev3_*.py" -t . -s tests
WORLDGEN_FULL=1 nice -n 19 <python> -B -m unittest discover -p "test_ev3_*.py" -t . -s tests
```

71 tests, about 8 s; 16 s with `WORLDGEN_FULL=1`. `[F]` marks what runs only there. No world is generated or read.

## Critical values: `tests/test_ev3_critical.py`

| Test | Defect it would catch |
|---|---|
| `test_the_table_is_complete` | a missing or extra (alpha, df) |
| `test_every_constant_is_the_nearest_binary64_number` | a wrong or mistyped constant |
| `test_the_bisection_on_the_frozen_cdf_agrees` | the two tool functions drift apart (bound 1e-11; first 1e-12, changed after the measured 1.83e-12 had been seen; the cause is the frozen `t_cdf`) |
| `test_the_integral_agrees_between_50_and_90_digits` | a truncated series or too little precision (bound 1e-40) |
| `test_both_tool_functions_give_the_textbook_values` | a tool function that is wrong away from the pinned df |
| `test_monotone_in_df_and_in_alpha` | exchanged entries |
| `test_the_value_is_the_exact_rational_of_the_constant` | a rounded critical value in the decision |
| `test_outside_the_table_there_is_no_verdict` | a value computed or guessed for another df |

## `verdict.test`: `tests/test_ev3_statistic.py`

| Test | Defect it would catch |
|---|---|
| `test_t_equal_to_the_critical_value_passes`, `test_just_below_and_just_above` | strict inequality, rounding in the decision |
| `test_the_decision_does_not_use_p` | a decision through p |
| `test_degrees_of_freedom_are_n_minus_one` | df = n |
| `test_the_variance_is_the_sample_variance`, `test_a_known_t` | population variance, wrong statistic |
| `test_zero_variance_never_passes` | the v0.6 convention |
| `test_a_negative_mean_never_passes`, `test_one_sided_level` | a two-sided test |
| `test_order_of_the_values_does_not_matter`, `test_a_positive_factor_changes_nothing` | dependence on order or scale |
| `test_one_huge_denominator`, `test_extreme_t_does_not_crash` | loss of exactness, overflow |
| `test_the_tail_is_exact_for_large_t` | p as 1 minus the distribution function |
| `test_outside_the_table`, `test_only_exact_values` | a value where there is no verdict; floats in the decision |
| `test_1000_random_lists` | disagreement with a floating-point t-test |

## `verdict.decide`: `tests/test_ev3_decide.py` (replaces the N4 simulation)

| Test | Defect it would catch |
|---|---|
| `test_every_combination` (12 cells: C2, C4 pass or fail; K below 0.01, between, above 0.05) | "or" for "and", K in the main verdict, K's levels |
| `test_the_main_level_is_004`, `test_the_k_levels_at_the_boundary` | a wrong level |
| `test_the_lists_have_the_stated_p_values` | cells that do not test what they name |
| `test_the_lists_belong_to_the_same_pairs` | lists of different lengths |

## `verdict.ratio_bound`: `tests/test_ev3_ratio.py`

| Test | Defect it would catch |
|---|---|
| `test_the_task_example`, `test_a_negative_y_with_spread`, `test_a_positive_y_that_is_not_significant`, `test_a_constant_positive_y` | a bound without a significant denominator |
| `test_y_exactly_at_the_critical_value` | a non-strict condition (i) |
| `test_a_constant_difference_opens_a_hole` (n = 990, x = y/2 + 0.01), `test_every_constant_difference_is_refused` | a bound where the passing values are not one interval |
| `test_the_printed_bound_is_the_largest_passing_step`, `test_against_a_scan_of_the_whole_grid` | a wrong bisection |
| `test_outside_the_range`, `test_the_ends_of_the_range` | off-by-one at -10 and 10 |
| `test_agreement_with_the_test_at_one_half_on_2000_cases` | bound and test at 1/2 disagree (where a bound exists) |

## Interval, texts, report

| File, test | Defect it would catch |
|---|---|
| `test_ev3_interval.py` | wrong level, rounding inward or by more than one unit |
| `test_ev3_texts.py` | a sentence, line beside the verdict or line of a bound that is not that of Appendix A of the pre-registration, placeholders in another order, another set of approved texts, a label marked approved, forbidden wording |
| `test_ev3_report.py`: `Aucs` | pairs without an AUC counted as zero or averaged in, a missing AUC of D accepted, lists of another length, the line not below the parts of Delta |
| `test_ev3_report.py`: `Snapshots` | any change of the printed text, for each outcome, no verdict and zero variance |
| `test_ev3_report.py`: `Numbers`, `Inputs`, `Wording` | numbers that are not those of the result, dropped pairs not printed, lists that do not agree |

## Simulation and broken code

| File | Content |
|---|---|
| `test_ev3_simulation.py` `[F]` | 20,000 experiments at the boundary: false main 0.0017, false K 0.01045, any 0.01195 |
| `test_ev3_broken.py` | twelve broken variants by patching, each caught by its named test |
