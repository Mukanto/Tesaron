# Tesaron

Tesaron is a research prototype that turns semantic information into data and back. It then checks three things: whether
the encoded meaning is preserved, whether it becomes correct information, and whether it can be extended validly.
Shannon (encoder, channel, decoder) and Turing (computability and termination) inspired the design.

- **Encoder:** selects data stochastically within a context and assigns fuzzy membership degrees. A membership degree
  is a degree of belonging, never a probability.
- **Meaning unit:** an atom with a degree of support μ⁺ and a degree of refutation μ⁻.
- **Interface:** maps (μ⁺, μ⁻) to Belnap's four values: true, false, both, unknown.
- **Decoder:** two-channel Datalog with deterministic, terminating deduction, plus single-step abduction whose results
  stay hypotheses.
- **Criterion:** constrained Pareto over the share of new true and new false conclusions, measured against reference
  worlds whose meaning is known by construction.
- **Audit layer:** [Truth_Gate](https://github.com/Mukanto/truth_gate), pinned at `v0.5.1` as a separate dependency.

## Principles

- **Implementation is not evidence.**
- **Consistency is not truth.**
- **Synthetic validation is not real-world validation.**

Something being computable does not make it true. Tesaron measures truth only against an external reference.

## Scope

At this stage, Tesaron is not a general semantic-discovery engine. It is a research prototype for studying semantic
representation and rule-based inference under supplied rules, evaluated against finite synthetic reference worlds whose
truth is known by construction.

The current experiments do not establish performance on natural-language input or real-world open-world knowledge.

The limits of the design are listed in [`LIMITATIONS.md`](LIMITATIONS.md).

## Claims

Every claim of the project sits at one of three levels. A claim moves up only through a pre-registered test.

### Implemented

These parts are in the code and covered by unit tests. This says what the code does, not that it serves its purpose.

- **World generator:** finite synthetic worlds whose truth is known by construction. A world has entities, classes,
  relations, six rules and noisy sources.
- **Encoder:**
  - stochastic sampling and a split into derive and validate data;
  - possibilistic c-means typicality for class atoms;
  - source support combined by max for relation atoms.
- **Meaning units and interface:** (μ⁺, μ⁻) per atom, mapped to Belnap's four values at one threshold α.
- **Decoder:** two-channel Datalog with semi-naive, terminating deduction, and single-step abduction whose results stay
  hypotheses outside the verdict.
- **Criterion:** shares of new true and new false conclusions against the reference world, constrained Pareto and
  degenerate baselines.
- **v0.5 additions** (in [`audit/v05/`](audit/v05/)):
  - source degrees learned from conflicts, with the rules and directly between sources;
  - a degree for every statement: the highest α at which the unchanged decoder still makes it.
- **v0.6 additions** (in [`audit/v06/`](audit/v06/)):
  - cross-fitting: source degrees learned on three folds of the relation atoms, used on the fourth;
  - a score without a threshold for every claim, and the AUC of each component (OC, OR, D).
- **Audit layer:**
  - pre-registration tooling and SHA-256 freeze manifests;
  - blind recomputation from independently written code;
  - Truth_Gate certificates.

### Demonstrated

Only verdicts that held under a frozen pre-registration are listed here. All of them come from synthetic worlds.

The implementation and criterion checks G1–G7a held on 30 of 30 test worlds in v0.2 and on 50 of 50 in v0.3:
- **G1:** membership degrees are not turned into probabilities.
- **G2, G4:** the encoder and the decoder are deterministic on the same machine and NumPy build.
- **G3:** a meaning unit disappears or becomes unknown when its data are removed.
- **G5:** validation data do not leak into the fitted patterns.
- **G6:** the decoder makes no claim outside the closure of its evidence.
- **G7a:** none of the named degenerate baselines scores under the criterion. v0.2 named five baselines, v0.3 four. In
  v0.3 the detector did not separate on 3 worlds.

**H1 (v0.6), ordering within components:** the mean macro-AUC of the learned system's final scores exceeds 0.50 (0.686 over 30 of 30 worlds,
t(29) = 25.69). This is a weak claim, and it says little about the learned source degrees: with equal degrees the same test gives 0.636, and even with
the learned degrees inverted it would have been passed (0.623; post hoc). The degrees are cross-fitted, but only 41% of the scored claims are on held-out atoms; the others are
class claims or concern relation atoms of the other folds. See [`REPORT_v0.6`](REPORT_v0.6.md), §1 and §7.

**K (v0.7), rules during learning:** in this estimator and these synthetic worlds, switching on the rules and the class evidence together while the system learns its source degrees
improves how well these degrees order the same sources by their accuracy in an independent second world (mean gain 0.053 on a measure where the true reliabilities reach 0.151;
1,000 pairs of worlds, t(999) = 23.9, tested at 0.01). It concerns the ordering of sources, not of claims. See [`REPORT_v0.7`](REPORT_v0.7.md).

**Learned source degrees against half of the reference (v0.8):** without truth labels or true reliabilities, the estimator S-13 learns a degree for every source in one synthetic world: the smoothed share of its checks that hold. In an independent second world these degrees exceed, on average over 1,000 pairs, half of what the true reliabilities give, on two measures (one-sided tests at 0.04). The observed ratios are 0.548 for ordering the sources by accuracy and 0.545 for the gain in the mean AUC of relation claims over all reassignments of the degrees. A weighted count, S-14, does better than S-13 on both (tests at 0.05; 0.599 and 0.596); whether it exceeds the half was not tested. The rules, the class prototypes and the scale of the noise are given, and report errors are independent. S-13 was selected from the results of v0.7, and only claims favoured by an exploration were registered; the new pairs confirm them within the same generator. See [`REPORT_v0.8`](REPORT_v0.8.md).

**Learned source degrees when some sources copy others (v0.9):** in synthetic worlds in which two of eight sources repeat a partner's reports with a probability of their own, the estimator S-16F passed both tests against half of the reference in 1,000 new pairs. It was designed for this way of copying and received the rules, the class prototypes and the scale of the noise, but no truth labels, no reliabilities and nothing that says who copies. Copies could never enter a rule check. In a second world both expected measures exceeded half of what the true reliabilities give (one-sided tests, nominal level 0.04); the observed ratios are 0.627 for ordering the sources by accuracy and 0.624 for the gain in the mean AUC of relation claims over all assignments of the degrees. Descriptively, the rule checks alone gave 0.587 and 0.582, agreements counted in full with the same treatment of class facts 0.538 and 0.538, and S-14 of v0.8 0.487 and 0.484. S-16F was selected on development pairs of the same generator. See [`REPORT_v0.9`](REPORT_v0.9.md).

For v0.6, the run was reproduced byte for byte on its own machine, the numbers behind the verdict were recomputed
independently from blind inputs, and a separate audit examined the further analyses and the records. The reports of the
earlier versions describe their own checks. The runs of v0.7, v0.8 and v0.9 were repeated byte for byte on their own machine, and for each a blind agent recomputed the tests
with its own program.

### Open research questions

**Tested and not demonstrated**
- **T-1, uncertainty and accuracy** (reading (a) of the author's thesis): admitting weaker evidence does not raise new
  false conclusions by more than 0.05.
  - v0.2: failed, 16 of 21 defined worlds.
  - v0.3: not demonstrated, 21 of 35 defined worlds (Wilson lower bound 0.461, threshold 0.80). It also failed under
    all 20 further calibration draws and under each pre-registered variant.
  - v0.4 traced the failure (descriptive). About nine in ten new false conclusions on the failing steps rest on wrong
    relation reports admitted at the lower α, and most of these reports are silent. A conflict-aware decoder sees only
    about a fifth of the wrong evidence and removes about two correct facts for every wrong one.
- **T-2, confidence and accuracy** (reading (b)): statements of higher degree are not less often correct, with degrees
  the system learns.
  - v0.5: not demonstrated, 40 of 50 worlds (Wilson lower bound 0.693, threshold 0.80; 45 were needed).
  - With the true reliabilities, a reference arm without a verdict, it held on 49 of 50.
  - The learned ordering is above a flat error profile, and above the same degrees shuffled among the sources
    (descriptive).
  - The flat-profile benchmark does not show direction: it counts worlds that meet the tolerance rule, and errors that
    rise slightly from band to band can also exceed it. The direction is seen in the pooled band errors, which fall from
    the lowest to the highest band (0.507, 0.367, 0.179; descriptive). The verdict is unchanged.
  - The observed share, 0.80, equals the threshold; the verdict uses its lower bound. The post-run audit found that, on development worlds, the pre-registered rule is
    met with two bands instead of three, or at the next report density (m = 5).
  - v0.6 (secondary, descriptive): the band rule again did not hold, 26 of 30 worlds (28 were needed).
- **What learned source degrees add** (the open part of reading (b)):
  - v0.6 had no test of it. The learned degrees were 0.013 above the same degrees swapped inside matched pairs of sources. A diagnostic before the run showed that reporting
    opportunities alone can produce an apparent advantage of this kind; how much of the 0.013 they explain is not known.
  - v0.7: not supported. The claim was that degrees learned in one world give, in an independent second world, at least half of what the true reliabilities give, in ordering the
    sources and in the gain in ordering relation claims over reassignment of the degrees. The observed ratios of means were 0.481 and 0.473. Both gains were positive, as expected
    from the design of the worlds (descriptive). See [`REPORT_v0.7`](REPORT_v0.7.md).
  - v0.8 asked the same with an estimator that counts only checked reports, and there the claim is supported (see above). The verdict of v0.7 stands for its estimator, which stays below half on the new pairs too (0.487 and 0.485, descriptive).
  - v0.9 asked it for worlds in which some sources copy others, and there the claim is supported for its estimator (see above). Copies inside the rule checks were explored during development and are not part of this study.
- **G8, abduction preserves meaning:** failed in v0.2 (15 of 30); reported without a verdict in v0.3 (32 of 50).

**Not yet tested**
- aggregation of evidence other than max;
- a confirmatory test with copies inside the rule checks, and other forms of source dependence: chains and groups of copiers, shared mistakes without copying;
- error signals other than the checks by the rules and between sources;
- reference worlds that are themselves incomplete (open world);
- learning or validating rules instead of receiving them;
- natural-language input, real knowledge graphs, and language models as sources.

## Versions

The library and the research versions are numbered separately.

- **Library:** the package `tesaron` (version `0.1.0.dev0` in `pyproject.toml`) is the core pipeline. It has not changed
  since the v0.2 freeze (`8b09a6f`). The freeze manifests of v0.2, v0.3, v0.5 and v0.6 hash it together with
  `pyproject.toml` and `tests/`, so these files stay unchanged. Those of v0.7, v0.8 and v0.9 hash the Python files of `tesaron/` and `audit/`.
- **Research versions:** each is a pre-registration or a study, with its code under [`audit/`](audit/) (v0.7: [`v07/`](v07/), v0.8: [`v08/`](v08/), v0.9: [`v09/`](v09/)) and its outputs
  under [`run/`](run/). Guides: [`prereg/README.md`](prereg/README.md), [`run/README.md`](run/README.md).

| Version | What | Documents |
|---|---|---|
| v0.1 | core pipeline, unit tests, smoke command | [`SPEC.md`](SPEC.md) |
| v0.2 | pre-registration of G1–G8 and T-1; 30 test worlds; three blind reviews | [`PREREG_v0.2`](prereg/PREREG_v0.2.md), [freeze record](prereg/FREEZE_RECORD.md), [`REPORT_v0.2`](REPORT_v0.2.md) |
| v0.3 | T-1 again on new worlds (8 sources, class evidence that can be wrong); 50 test worlds; two blind reviews | [`SPEC_v0.3`](SPEC_v0.3.md), [`PREREG_v0.3`](prereg/PREREG_v0.3.md), [freeze record](prereg/v03/FREEZE_RECORD.md), [`REPORT_v0.3`](REPORT_v0.3.md) |
| v0.4 | two descriptive design studies on why T-1 fails; plans committed before code | [`prereg/v04/`](prereg/v04/), [`REPORT_v0.4`](REPORT_v0.4.md) |
| v0.5 | T-2 with learned source degrees; 50 test worlds; two blind reviews | [`SPEC_v0.5`](SPEC_v0.5.md), [`PREREG_v0.5`](prereg/PREREG_v0.5.md), [freeze record](prereg/v05/FREEZE_RECORD.md), [`REPORT_v0.5`](REPORT_v0.5.md) |
| v0.6 | H1: do the final scores of the learned system rank correct above incorrect claims within a component (macro-AUC above 0.50)? 30 test worlds; blind reviews | [`PREREG_v0.6`](prereg/PREREG_v0.6.md), [freeze record](prereg/v06/FREEZE_RECORD.md), [`REPORT_v0.6`](REPORT_v0.6.md) |
| v0.7 | do source degrees learned in one world predict the accuracy of the same sources in another, and help there, at least half as well as the true reliabilities? 1,000 pairs of worlds; independent generator | [`PREREG_v0.7`](prereg/PREREG_v0.7.md), [freeze record](prereg/v07/FREEZE_RECORD.md), [code](v07/README.md), [`REPORT_v0.7`](REPORT_v0.7.md) |
| v0.8 | v0.7's question with the plain count of checks that hold, expected to pass from an exploration; second claim: a weighted count does better. The worlds of v0.7, 1,000 new pairs | [`PREREG_v0.8`](prereg/PREREG_v0.8.md), [estimators](prereg/v08/ESTIMATORS.md), [freeze record](prereg/v08/FREEZE_RECORD.md), [code](v08/README.md), [`REPORT_v0.8`](REPORT_v0.8.md) |
| v0.9 | the half again, in worlds where in two of four matched source pairs one source copies the other; one estimator that counts agreement less where the rule checks do not explain it, expected to pass from development pairs. 1,000 new pairs | [`PREREG_v0.9`](prereg/PREREG_v0.9.md), [estimator](prereg/v09/ESTIMATOR_S16F.md), [worlds](prereg/v09/WORLD_SUPPLEMENT.md), [freeze record](prereg/v09/FREEZE_RECORD.md), [code](v09/README.md), [`REPORT_v0.9`](REPORT_v0.9.md) |

How the pre-registered runs were protected:
- In every pre-registered version, the worlds were drawn only after the freeze was public.
- No pilot was run on v0.3, v0.5 or v0.6 worlds before their freeze.
- Each result was repeated byte for byte on the machine of the run: up to v0.6 in a fresh clone, from v0.7 on from the same plan into a second folder.
- In v0.5 and v0.6 the hash of the results was recorded independently before any result was read. From v0.6 on the digest of the salt was public before the run, from v0.7 on also that of the plan with all seeds.

The author closed the Tesaron line with v0.4 and reopened it for v0.5. v0.6 to v0.9 were frozen and run in December 2026.

## Installation and use

```
git clone https://github.com/Mukanto/Tesaron
git clone --no-checkout https://github.com/Mukanto/truth_gate
git -C truth_gate checkout v0.5.1
cd Tesaron
python -m pip install -r requirements-lock.txt
python -c "import sys, sysconfig, pathlib; pathlib.Path(sysconfig.get_paths()['purelib'], 'truth_gate_checkout.pth').write_text(str(pathlib.Path(sys.argv[1]).resolve()) + '\n')" ../truth_gate
```

Use a virtual environment. The last line puts the Truth_Gate checkout on the interpreter's path with a `.pth` file. The
audit code also reads the variable `TRUTH_GATE_DIR`, but one test starts an interpreter without environment variables.

Then, from the repository root:

```
python -m unittest discover -s tests
python -m tesaron.smoke --world-seed 900001 --encoder-seed 900101
```

- **Only NumPy is installed**, with jsonschema for the schema tests of v0.3 and v0.6.
  - The tests and the audit modules run from the repository root.
  - Truth_Gate stays a git checkout. The gate driver checks that its `truth_gate/`, `kapi/` and `protocol/` equal tag
    v0.5.1, so it refuses an installed copy. `--no-checkout` avoids paths in later Truth_Gate commits that are too
    long for Windows.
  - An editable install of Tesaron would write `tesaron.egg-info/` into the repository, and one of the tests reports
    that file on Windows.
- **Versions:**
  - The runners need exactly the environment of the runs from v0.5 on: Python 3.14.2 and NumPy 2.4.1.
    [`requirements-lock.txt`](requirements-lock.txt) pins NumPy.
  - The core library alone needs Python ≥ 3.12 and NumPy.
  - On Windows, `py -m` works in place of `python -m`.
- **CI:** [`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs the unit tests and the freeze checks in
  this layout, on Windows and Linux. With other Python versions and the newest NumPy it leaves out the tests that need the pinned environment
  ([`.github/portability.py`](.github/portability.py) lists them). In the v0.8 job one test may differ on processors without AVX-512, in a descriptive value only
  ([`.github/scripts/v08_unit_tests.py`](.github/scripts/v08_unit_tests.py)).
- **Checking v0.6 without repeating the run:**
  - `python -m audit.v06.freeze verify` verifies the freeze;
  - `python -m audit.v06.confirm.run_v06 report` prints the run's own report from the published package;
  - `python -m audit.v06.highest_scored run/v06/run-5cfa967cd6d57d6c` computes all component AUCs again from the published inputs;
  - `F3_INPUTS/` in the run's folder, with [`INSTRUCTIONS_F3.md`](audit/v06/f3/INSTRUCTIONS_F3.md), is enough to recompute every number behind the verdict with
    your own code.
- **`run_v06 reproduce`** repeats the whole run, but it is no command for other machines: it refuses a platform other than that of the run. It
  also needs the commit of the results (`git checkout 861591b`) in a clone of `https://github.com/Mukanto/Tesaron.git`, since later commits hold files that
  its check of the tree does not admit.
- **Checking v0.7:** [`REPORT_v0.7`](REPORT_v0.7.md) §10 says how to compare the digests and compute pairs again; [`run/v07/`](run/v07/README.md) holds everything needed. For v0.8 the same is in [`REPORT_v0.8`](REPORT_v0.8.md) §10 and
  [`run/v08/`](run/v08/README.md), for v0.9 in [`REPORT_v0.9`](REPORT_v0.9.md) §10 and [`run/v09/`](run/v09/README.md).
- **v0.5 commands:**
  - `python -m audit.v05.runner.freeze verify` verifies the freeze. With `--coverage` it also refuses files that the manifest does
    not list. v0.6 has added such files, so use that option at the tag `v0.5-result`;
  - `python -m audit.v05.runner.run_v05 reproduce`, in a fresh clone, repeats the test step into `run/v05_repro/` and
    compares `VERDICTS.json` byte for byte.

## Audit layer: Truth_Gate

[Truth_Gate](https://github.com/Mukanto/truth_gate) is the author's separate kit for pre-registered computational
studies.
- **What it checks:** before a freeze, its gate runs each verdict rule on synthetic worlds, on deliberately broken
  controls and on noise.
- **What it produces:** a hash-addressed certificate saying whether the rule can fail at all (FALSIFIABLE).
- **What it is not:** a certificate is not a verdict on truth.

Tesaron uses Truth_Gate v0.5.1, commit `0aed424`:
- the optional `audit` extra in `pyproject.toml` names the tag;
- the audit code loads a git checkout of the tag, checks that it equals the tag, and records its commit (for v0.5, in
  `audit/v05/gate/GATE_TOOL.json`).

## How this project was made

An AI model (Claude, by Anthropic) wrote Tesaron's design, code, pre-registrations and reports for the author. The
author made the theory decisions; they are summarized in [`docs/decisions.md`](docs/decisions.md).
- Separate Claude sessions ran the blind reviews, the independent recomputations and the post-run audits. They had no
  access to the designer's conversation.
- A model of another family, GPT-6.3 Astra (by OpenAI), has read the work as an adversarial reviewer since December 2026. The designer
  chooses what it is given and checks its findings; the author decides.
- No independent human expert has reviewed the design yet.

**Contributors**

| Who | What |
|---|---|
| Hazar Şimşek | author: theory decisions, approval of the protocols and of all major changes |
| Claude (Anthropic) | design, code, pre-registrations and reports; in separate sessions blind reviews, recomputations and audits |
| GPT-6.3 Astra (OpenAI) | adversarial reviews of v0.6, of v0.7 before its freeze and of its report before publication, of v0.8 before its freeze and of its report before publication, of v0.9 before its freeze and of its report before publication, and of the published v0.4 and v0.5 reports; a separate recomputation program for a synthetic rehearsal of v0.6; the world specification of v0.7 and its supplement for v0.9 |

## Related work

The closest fields, as a starting point:

- **Four values and bilattices**
  - Belnap (1977). [A useful four-valued logic](https://doi.org/10.1007/978-94-010-1161-7_2). In *Modern Uses of
    Multiple-Valued Logic*, 5–37.
  - Ginsberg (1988). [Multivalued logics: a uniform approach to reasoning in artificial
    intelligence](https://doi.org/10.1111/j.1467-8640.1988.tb00280.x). *Computational Intelligence* 4(3), 265–316.
  - Fitting (1991). [Bilattices and the semantics of logic programming](https://doi.org/10.1016/0743-1066(91)90014-G).
    *The Journal of Logic Programming* 11(2), 91–116.
- **Paired degrees of support and refutation**
  - Atanassov (1986). [Intuitionistic fuzzy sets](https://doi.org/10.1016/S0165-0114(86)80034-3). *Fuzzy Sets and
    Systems* 20(1), 87–96.
  - Zhang (1994). [Bipolar fuzzy sets and relations: a computational framework for cognitive modeling and multiagent
    decision analysis](https://doi.org/10.1109/IJCF.1994.375115). *Proc. NAFIPS/IFIS/NASA '94*, 305–309.
- **Annotated logic programs**
  - Kifer and Subrahmanian (1992). [Theory of generalized annotated logic programming and its
    applications](https://doi.org/10.1016/0743-1066(92)90007-P). *The Journal of Logic Programming* 12(4), 335–367.
- **Max–min propagation of degrees**
  - Dubois, Lang and Prade (1994). [Possibilistic logic](https://doi.org/10.1093/oso/9780198537472.003.0009). In
    *Handbook of Logic in Artificial Intelligence and Logic Programming*, vol. 3, 439–513.
- **Combining evidence from sources**
  - Dempster (1967). [Upper and lower probabilities induced by a multivalued
    mapping](https://doi.org/10.1214/aoms/1177698950). *The Annals of Mathematical Statistics* 38(2), 325–339.
  - Shafer (1976). [*A Mathematical Theory of Evidence*](https://doi.org/10.1515/9780691214696). Princeton University
    Press.
  - Jøsang (2016). [*Subjective Logic*](https://doi.org/10.1007/978-3-319-42337-1). Springer.
- **Probabilistic logic programming**
  - De Raedt, Kimmig and Toivonen (2007). [ProbLog: a probabilistic Prolog and its application in link
    discovery](https://www.ijcai.org/proceedings/2007/396). *Proc. IJCAI 2007*, 2462–2466.
- **Learning source reliability without labels**
  - Dawid and Skene (1979). [Maximum likelihood estimation of observer error-rates using the EM
    algorithm](https://doi.org/10.2307/2346806). *Applied Statistics* 28(1), 20–28.
  - Yin, Han and Yu (2008). [Truth discovery with multiple conflicting information providers on the
    web](https://doi.org/10.1109/TKDE.2007.190745). *IEEE Transactions on Knowledge and Data Engineering* 20(6),
    796–808.
  - Li, Gao, Meng, Li, Su, Zhao, Fan and Han (2016). [A survey on truth
    discovery](https://doi.org/10.1145/2897350.2897352). *ACM SIGKDD Explorations Newsletter* 17(2), 1–16.
- **Errors in knowledge graphs**
  - Paulheim (2017). [Knowledge graph refinement: a survey of approaches and evaluation
    methods](https://doi.org/10.3233/SW-160218). *Semantic Web* 8(3), 489–508.
- **Clustering**
  - Krishnapuram and Keller (1993). [A possibilistic approach to clustering](https://doi.org/10.1109/91.227387). *IEEE
    Transactions on Fuzzy Systems* 1(2), 98–110.

Each entry was checked against its Crossref record, or for ProbLog against the IJCAI proceedings.

## License and author

MIT, see [`LICENSE`](LICENSE). Author: Hazar Şimşek (GitHub: Mukanto), hazar.simsek.research@gmail.com.
