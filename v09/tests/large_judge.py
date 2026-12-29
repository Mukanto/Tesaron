"""The judgement of the merged tallies of the large run, with the limits of the texts.

Every function returns a list of entries. A deterministic entry passes without a failure; a statistical entry states its
statistic, its p value and its limit.
"""

from __future__ import annotations


import numpy as np

import large_common as lc
from large_common import L, SOURCES, stats
from large_items import CATEGORIES, INTERVENTIONS1, SOURCE_PAIRS, WORLD_STREAMS
from large_items_b import SELECTIONS, variants8

SHOWN = 30


def verdict(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def deterministic(item, name: str, failures: list, checks: int, extra: dict | None = None,
                  also: bool = True) -> dict:
    """`also`: the check was not vacuous (something was exercised)."""
    return {"item": item, "name": name, "type": "deterministic", "checks": checks, "failures": len(failures),
            "first_failures": failures[:SHOWN], **(extra or {}), "limit": "no failure",
            "result": verdict(not failures and checks > 0 and also)}


def judge1(tally, config) -> list:
    changed = {name[len("changed:"):]: n for name, n in tally.counts.items() if name.startswith("changed:")}
    also = tally.counts["seeds"] == config.seeds1 and len(changed) == INTERVENTIONS1 and all(changed.values())
    return [deterministic(1, "section 7.2: structures byte-identical under every intervention; no other stream opens",
                          tally.failures, tally.counts["checks"],
                          {"seeds": tally.counts["seeds"], "seeds_in_which_content_changed": changed}, also)]


def judge2(tally, config) -> list:
    out = [deterministic(2, "section 7.3: permutations, relabellings, role frequencies, isolation of the structures",
                         tally.failures, tally.counts["checks"],
                         {"structure_overrides": tally.counts["structure overrides"],
                          "shared_overrides_changing_both_worlds":
                              tally.counts["shared streams changing both worlds"]})]
    matchings = {k[len("matching:"):]: n for k, n in tally.counts.items() if k.startswith("matching:")}
    table = tally.tables["coverage"]
    if config.perm_step == 1:
        cells = [v for row in table for v in row]
        out.append({"item": 2, "name": "40,320 coverage permutations: every source in every slot", "type": "exhaustive",
                    "table": table, "limit": "5,040 in each of the 64 cells",
                    "result": verdict(cells == [5040] * 64)})
        out.append({"item": 2, "name": "40,320 matching permutations: every matching equally often",
                    "type": "exhaustive", "matchings": len(matchings), "counts": sorted(set(matchings.values())),
                    "permutations": tally.counts["matching permutations"], "limit": "105 matchings, 384 each",
                    "result": verdict(len(matchings) == 105 and set(matchings.values()) == {384})})
    return out


def judge3(tally, config) -> list:
    wanted = 2 * len(WORLD_STREAMS) * config.seeds3
    return [deterministic(3, "section 7.4: every world stream replaced leaves the other world byte-identical",
                          tally.failures, tally.counts["checks"],
                          {"streams_replaced": tally.counts["world streams replaced"], "wanted": wanted},
                          tally.counts["world streams replaced"] == wanted)]


def holm_entries(names: list, p_values: list, level: float) -> tuple:
    """(rejected names, [{name, p, holm_limit}] in ascending order of p)."""
    rejected = [names[i] for i in stats.holm_rejections(p_values, level)]
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    ranked = [{"name": names[i], "p": p_values[i], "holm_limit": level / (len(p_values) - rank)}
              for rank, i in enumerate(order)]
    return rejected, ranked


def judge4(tally, config) -> list:
    exercised = {c: tally.counts[f"exercised:{c}"] for c in CATEGORIES}
    also = (all(exercised.values()) and tally.counts["published signs moved by a share"] > 0
            and tally.counts["references moved by a share"] > 0
            and tally.counts["E streams replaced that changed a report"] > 0)
    out = [deterministic(4, "section 7.5: one trial per report, threshold crossings, copier trials, copying shares",
                         tally.failures, tally.counts["checks"],
                         {"kinds_of_trials_crossed": exercised,
                          "every_common_report_crossed": tally.counts["common reports flipped"],
                          "published_signs_moved_by_a_share": tally.counts["published signs moved by a share"],
                          "references_moved_by_a_share": tally.counts["references moved by a share"],
                          "pairs_with_copy_rules_checked": tally.counts["pairs with copy rules checked"],
                          "E_streams_replaced": tally.counts["E streams replaced"],
                          "E_streams_replaced_that_changed_a_report":
                              tally.counts["E streams replaced that changed a report"]}, also)]
    names = [f"within s{s}" for s in SOURCES] + [f"between s{a}-s{b}" for a, b in SOURCE_PAIRS]
    tables = tally.tables["within"] + tally.tables["between"]
    p_values = [stats.fisher_two_sided(*t) for t in tables]
    rejected, ranked = holm_entries(names, p_values, 0.01)
    out.append({"item": 4, "name": "section 7.5: Fisher tests on personal correctness (8 within, 28 between)",
                "type": "statistical", "worlds": tally.counts["worlds"],
                "tables": {name: t for name, t in zip(names, tables)}, "tests": ranked, "rejected": rejected,
                "p_value": min(p_values), "limit": "Holm over 36 tests at 0.01",
                "result": verdict(len(tables) == 36 and not rejected and tally.counts["worlds"] == config.worlds4
                                  and all(sum(t) > 1000 for t in tables))})
    rows = sorted(tally.rows["copying"])
    p_values = [lc.binomial_two_sided(used, 40, int(K), L) for _, _, used, K in rows]
    rejected, ranked = holm_entries(list(range(len(rows))), p_values, 0.01)
    out.append({"item": 4, "name": "used copying decisions against Binomial(40, c), every copying pair",
                "type": "statistical", "tests_count": len(rows),
                "columns": ["seed", "pair", "used", "K", "p"],
                "tests": [[*row, p] for row, p in zip(rows, p_values)],
                "rejected": [rows[i] for i in rejected], "p_value": min(p_values),
                "smallest": [{**entry, "row": rows[entry["name"]]} for entry in ranked[:5]],
                "used_total": sum(r[2] for r in rows), "expected_total": sum(40 * int(r[3]) / L for r in rows),
                "limit": f"Holm over {len(rows)} tests at 0.01",
                "result": verdict(len(rows) == 2 * config.worlds4 and not rejected)})
    return out


def judge5(tallies: list, config) -> list:
    failures = [row for t in tallies for row in t.rows.get("count failures", [])]
    pairs = sum(t.counts["pairs counted"] for t in tallies)
    wanted = config.worlds4 + config.worlds6 + config.coverage9 + config.habits10
    return [deterministic(5, "section 7.6: counts from the serialized reports, every world of the statistical runs",
                          failures, pairs, {"pairs": pairs, "wanted": wanted, "worlds": 4 * pairs}, pairs == wanted)]


def judge6(tally, config) -> list:
    out = [deterministic(6, "section 7.7: structure and multiplicities ignore the truth", tally.failures,
                         tally.counts["checks"], {"seeds": tally.counts["seeds"]},
                         tally.counts["seeds"] == config.det6)]
    for p, table in enumerate(tally.tables["multiplicity and truth"]):
        statistic, df, value = stats.pearson_independence(table)
        total = sum(map(sum, table))
        out.append({"item": 6, "name": f"section 7.7: multiplicity and truth of r{p}", "type": "statistical",
                    "table_by_reporter_count": table, "observations": total,
                    "true_share_by_reporter_count": {m: row[1] / sum(row) for m, row in enumerate(table) if sum(row)},
                    "statistic": statistic, "df": df, "p_value": value, "limit": "p > 0.002",
                    "result": verdict(value > 0.002 and total == 380 * config.worlds6)})
    return out


def judge7(tally, config) -> list:
    return [deterministic(7, "section 7.8: rules valid on every ground instance, closures, parity calculation",
                          tally.failures, tally.counts["checks"],
                          {"pairs": tally.counts["pairs"], "worlds": tally.counts["worlds"],
                           "ground_instances": tally.counts["ground instances"],
                           "implicated_rows_on_A": tally.counts["implicated rows"]},
                          tally.counts["pairs"] == config.pairs7 and tally.counts["worlds"] == 4 * config.pairs7)]


def judge8(tally, config) -> list:
    wanted = config.seeds8 * len(config.variants8 or variants8())
    return [deterministic(8, "section 7.9: perturbation table with actual closures, 64 rejected words, ledger",
                          tally.failures, tally.counts["checks"],
                          {"variants_run": tally.counts["variants"], "wanted": wanted,
                           "closures": tally.counts["closures"],
                           "published_signs_moved_by_copying": tally.counts["signs moved by copying"]},
                          tally.counts["variants"] == wanted and tally.counts["signs moved by copying"] > 0)]


def assignment_entry(item, name: str, rows: list, config, count: int) -> dict:
    statistic, p = stats.assignment_test(rows, config.replicates)
    cells = np.zeros((8, 8), dtype=int)
    for row in rows:
        for i, value in enumerate(row):
            cells[i, value] += 1
    return {"item": item, "name": name, "type": "statistical", "worlds": len(rows), "table": cells.tolist(),
            "statistic": statistic, "p_value": p, "replicates": config.replicates,
            "reference_seed": stats.REFERENCE_SEED, "limit": "p > 0.001",
            "result": verdict(p > 0.001 and len(rows) == count)}


def judge9(tally, config, digests_of_parts: list | None = None) -> list:
    out = [deterministic(9, "section 7.10: reproducibility, order, streams, entry points; strata and slots",
                         tally.failures, tally.counts["checks"],
                         {"seeds": tally.counts["seeds"], "processes_compared": len(digests_of_parts or [])},
                         tally.counts["seeds"] == config.repro9
                         and tally.counts["error streams replaced that changed a report"] > 0)]
    if digests_of_parts is not None:
        same = len(digests_of_parts) > 1 and all(d == digests_of_parts[0] for d in digests_of_parts)
        out.append({"item": 9, "name": "section 7.10: the same pairs in separate processes", "type": "deterministic",
                    "digests": digests_of_parts[0] if digests_of_parts else [], "processes": len(digests_of_parts),
                    "limit": "identical", "result": verdict(same)})
    out.append(assignment_entry(9, "section 7.12: coverage slot by source", tally.rows["by source"], config,
                                config.coverage9))
    out.append(assignment_entry(9, "section 7.12: coverage slot by reliability stratum", tally.rows["by stratum"],
                                config, config.coverage9))
    out.append(assignment_entry(9, "section 7.1: reliability stratum by source", tally.rows["source by stratum"],
                                config, config.stratum9))
    return out


def judge10(tally, config) -> list:
    out = [deterministic(10, "habits and matching independent of reliability and coverage", tally.failures,
                         tally.counts["checks"])]
    rows = sorted(tally.rows["copiers"])
    selection = tally.tables["selection"]
    seeds = sum(selection)
    expected = seeds / len(SELECTIONS)
    chi = sum((v - expected) ** 2 / expected for v in selection)
    lower = sum(r[2] for r in rows)
    all_c = [int(r[3]) / L for r in rows]
    lower_c = [int(r[3]) / L for r in rows if r[2]]
    d_all, p_all = lc.kolmogorov_smirnov_uniform(all_c)
    d_lower, p_lower = lc.kolmogorov_smirnov_uniform(lower_c)
    tests = [
        ("(a) which two of the four pairs copy: chi-square, 5 df", chi, lc.chi_square_sf_5(chi),
         {"counts": dict(zip((f"{a}{b}" for a, b in SELECTIONS), selection)), "seeds": seeds}),
        ("(b) the copier has the lower personal reliability: exact binomial, 1/2", lower / len(rows),
         lc.binomial_two_sided(lower, len(rows), 1, 2), {"copiers": len(rows), "with_the_lower_reliability": lower}),
        ("(c) c against the uniform distribution, all copiers: Kolmogorov-Smirnov", d_all, p_all,
         {"n": len(all_c)}),
        ("(c) c against the uniform distribution, copiers with the lower reliability: Kolmogorov-Smirnov", d_lower,
         p_lower, {"n": len(lower_c)}),
    ]
    rejected, ranked = holm_entries([t[0] for t in tests], [t[2] for t in tests], 0.01)
    limits = {e["name"]: e["holm_limit"] for e in ranked}
    complete = seeds == config.habits10 and len(rows) == 2 * config.habits10
    for name, statistic, p, extra in tests:
        out.append({"item": 10, "name": name, "type": "statistical", "statistic": statistic, "p_value": p, **extra,
                    "holm_limit": limits[name], "limit": "Holm over four p values at 0.01",
                    "result": verdict(name not in rejected and complete)})
    return out


def judge11(tally, config, variants: int) -> list:
    rows = sorted(tally.rows.get("variants", []), key=lambda r: r["number"])
    missed = [r["number"] for r in rows if not r["caught"]]
    return [{"item": 11, "name": "broken generators, each caught by a named test", "type": "deterministic",
             "variants": len(rows), "not_caught": missed, "table": rows,
             "limit": "at least fifteen, all caught",
             "result": verdict(len(rows) == variants and len(rows) >= 15 and not missed)}]
