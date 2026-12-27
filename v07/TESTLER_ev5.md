# Tests of the evaluation chain, part 5 (the driver of the study run)

Run from `v07_kod` (low priority, no byte code, one command at a time):

```
nice -n 19 <python> -B -m unittest discover -p "test_ev5_*.py" -t . -s tests
```

112 tests, about 3 min, the modules one after another. The broken-variant module alone takes 1 min. No test needs `WORLDGEN_FULL=1`; the full rehearsal is run by hand (below).

No world of the namespace `study` is made: every test class that touches a run folder makes `GenerateNormalPairV2` fail,
and the study path runs on the hand-made pair of `ornek_ab.json` put in its place (generation, the admission check of
`worldgen.verify`, both table writers). The changed-code test runs a copy of the code whose study generator raises. The
manifests with the purpose of the study and the invented salt lie in temporary folders under `_gecici7/`, which the tests
remove. Rehearsal pairs are N1 pairs, `diagnostic`, `evaluation-part5/`.

The one exception is `test_ev5_public.py`: for the two development seeds of `DEV_SEEDS.md` and no other it makes the
study pair, admits it and compares the eight tables of both generators. Nothing is learned or evaluated.

At most two processes run at a time: the resume tests start one worker and do the other range themselves; a learning
process runs while its parent waits.

| Task test | File | What it covers |
|---|---|---|
| 1 schedule | `test_ev5_schedule.py` | pinned answers from `sha256sum` and a second `hashlib` calculation; distinctness; repeated and development seeds fatal (`DEV_SEEDS.md` is read); wrong lengths, upper case, non-hex, line end; core hash; salt file |
| 2 second generator | `test_ev5_second.py` | eight tables byte for byte: 12 diagnostic pairs at (2, 40), 2 at each other setting; the N1 tables of the rehearsal; standard library only (source and loaded modules) |
| 3 tables | `test_ev5_tables.py` | 1,000 records by hand (998 eligible) through `birlestir`; every entry of `SONUC.json`, ratios, verdict values, `RAPOR.txt` against a calculation written in the test (t by Cornish-Fisher); parts undefined in some and in all pairs; record order; no eligible pair |
| 4 stops | `test_ev5_stops.py` | unusable fit of A and of B, two ways, admission, tables, degrees of the separate process, error in a step, missing record (the backstop in `read_records`), early `birlestir` (refused, nothing written, then the same bytes), doubled record, two contents for one pair; then every command refuses; no value in `DURDU.json` |
| 5 resume | `test_ev5_resume.py` | killed worker, half-written record and left temporary file, two workers on disjoint and on equal ranges, interrupted study path: the same record bytes; a record missing at `birlestir`, `prova` and `yinele`: refused, then completed to the bytes of an uninterrupted run |
| 6 refusals | `test_ev5_refusals.py` | no and wrong manifest, unlisted module or `texts.json`, salt, existing folder, disk, Python and NumPy versions, manifest or plan changed after `hazirla`, code changed after `hazirla` (copy of the code), 999 and 1,001 records, record of another run, `yinele` |
| 7 silence | `test_ev5_silent.py` | only progress counts, paths and hashes on the console, nothing logged, no warning; a marker in an error message comes out nowhere |
| success path | `test_ev5_public.py` | real generation, `study_pair` and both table writers on the two development seeds |
| frozen package | `test_ev5_frozen.py` | `frozen_sha256` in both plans, core over both groups; manifest field `frozen` missing, with a file less or more or another hash; modules of `audit` or `tesaron` loaded from elsewhere, also from another place inside the repository than the package's own folder (also between reading and writing); a changed copy through `TESARON_FROZEN` (changed, added, removed file) and a copy found first on `PYTHONPATH`; a process of the gate loads nothing of the driver, and the files it pinned are unchanged |\n| hardening | `test_ev5_hardening.py` | inside of a record: one changed value per identity, `eligible` flipped, fields, at merge and at resume; stop between reading and writing and during the last write; `yinele` with a difference writes no result file; eligible + dropped = N = records; the plan whole; the general way on an ineligible pair; the labels against `pair.py` |\n| path | `test_ev5_path.py` | order and arguments of the steps, the learning process gets `dumps` of A's system input and nothing else, `direct_mean` below 50, `general_no_class` below 100, permit needed, record values of the hand-made example, `prova` and `yinele` on a schedule of three |

## Broken variants (`test_ev5_broken.py`)

Each named test passes on the clean code and fails by an assertion with the patch.

| # | Broken form (patched) | Named test |
|---|---|---|
| 1 | schedule without the distinctness check (`study.pair_seeds`) | `test_ev5_schedule...test_a_repeated_seed_is_fatal` |
| 2 | ineligible pair replaced by another seed (`study.compute_pair`) | `test_ev5_path...test_an_ineligible_pair_keeps_its_place` |
| 3 | second generator not called (`study._check_tables`) | `test_ev5_path...test_every_pair_asks_the_second_generator_once` |
| 4 | separate process given B (`study._child_input`) | `test_ev5_path...test_the_separate_process_receives_a_and_nothing_else` |
| 5 | record overwritten (`study.write_new`) | `test_ev5_stops...test_two_contents_for_one_pair_stop_and_the_first_stays` |
| 6 | merge accepts a missing pair (`kosu._check_complete`, the backstop in `study.read_records` and the count of `outputs` removed) | `test_ev5_refusals...test_999_records` |
| 7 | undefined parts counted as zero (`tables._defined`) | `test_ev5_tables...test_a_part_undefined_in_some_pairs_and_in_all` |
| 8 | records taken in the order read (`tables.ordered`) | `test_ev5_tables...test_the_order_of_the_records_does_not_matter` |
| 9 | early `birlestir` stops the run (`kosu._check_complete` removed) | `test_ev5_stops...test_an_early_merge_is_refused_and_the_run_goes_on` |\n| 10 | loaded modules not checked (`kosu.check_loaded_modules`) | `test_ev5_frozen...test_a_module_loaded_from_elsewhere_is_refused` |\n| 11 | the manifest's frozen files not compared (`kosu._check_same`) | `test_ev5_frozen...test_a_wrong_field_frozen_is_refused` |\n| 12 | records not checked inside (`study.check_record`) | `test_ev5_hardening...test_k_changed_alone_stops_the_merge` |\n| 13 | no look for the stop before publication (`study.stopped`) | `test_ev5_hardening...test_a_stop_between_reading_and_writing` |\n| 14 | `yinele` writes before it has compared (`kosu._differences`) | `test_ev5_hardening...test_yinele_with_a_difference_writes_nothing` |\n| 15 | ineligible pair judged by the fast way alone (`study._check_ineligible`) | `test_ev5_hardening...test_a_claim_the_general_way_does_not_find_stops` |
| 16 | a module of `audit` or `tesaron` accepted anywhere inside the repository, the earlier form (`kosu.check_loaded_modules`) | `test_ev5_frozen...test_a_module_elsewhere_inside_the_repository_is_refused` |

## Rehearsal

```
nice -n 19 <python> -B araclar/kosu.py prova --cikti <new folder>
```

Run once completely on 2026-12-27, before the refusal of an early `birlestir` was added to `kosu.py`: 8 min 12 s (492 s), one process and its learning child; 1,000 records of about 4.4 KB,
9.7 MB in all (SONUC.json 4.9 MB). It shows that the path runs; its numbers are not results. It does not
exercise the permit, the seal, the admission of normal pairs or the normal mode of either generator: the tests above do,
on the hand-made pair and on diagnostic pairs.

Measured time of the study path per pair (two N1 pairs, `ways="both"`, one process): pairs 0-49 19 to 24 s, pairs 50-99
19 to 24 s, pairs from 100 on 12 to 15 s; the reference vector of a normal pair, constant on N1, adds about 0.2 s.
