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

Something being computable does not make it true. Tesaron measures truth only against an external reference.

## Status

v0.1 is the core pipeline: world generator, encoder, Belnap interface, decoder, metrics, constrained Pareto and
baselines. It comes with unit tests and a smoke command. The implementation spec, including the revisions made before
any freeze, is in [`SPEC.md`](SPEC.md).

v0.2 is the pre-registration of the tests G1–G8 and of the author's thesis in the form T-1:
[`prereg/PREREG_v0.2.md`](prereg/PREREG_v0.2.md), with its audit layer in [`audit/`](audit/). It was reviewed blind
three times ([`prereg/reviews/`](prereg/reviews/)) and frozen by the manifest `prereg/FREEZE_v0.2.json`; the freeze
record is [`prereg/FREEZE_RECORD.md`](prereg/FREEZE_RECORD.md). The calibration and test worlds were drawn only after
the freeze was public.

**v0.2 results** ([`REPORT_v0.2.md`](REPORT_v0.2.md)), on 30 synthetic test worlds:
- the implementation and criterion checks G1–G7a hold;
- both primary tests fail:
  - G8 (abduction preserves meaning) holds on 15 of 30 worlds;
  - T-1 (admitting weaker evidence does not raise new false conclusions by more than 0.05) holds on 16 of 21 defined
    worlds.

The run was reproduced byte for byte, recomputed independently from blind inputs, and audited blind. The results say
nothing about natural-language input.

v0.3 tests T-1 again, on new worlds: relation evidence from 8 sources with reliabilities drawn per world, and class
evidence that can be wrong. Its pre-registration is [`prereg/PREREG_v0.3.md`](prereg/PREREG_v0.3.md), with
[`SPEC_v0.3.md`](SPEC_v0.3.md) for the worlds and its code in [`audit/v03/`](audit/v03/). It was reviewed blind twice
([`prereg/v03/reviews/`](prereg/v03/reviews/)) and frozen by the manifest `prereg/v03/FREEZE_v0.3.json`; the freeze
record is [`prereg/v03/FREEZE_RECORD.md`](prereg/v03/FREEZE_RECORD.md). No pilot was run on v0.3 worlds before the
freeze, and the worlds were drawn only after the freeze was public.

**v0.3 results** ([`REPORT_v0.3.md`](REPORT_v0.3.md)), on 50 synthetic test worlds:
- the implementation and criterion checks G1–G7a hold (G7a now judges four baselines; on 3 worlds its detector did not
  separate);
- T-1 is not demonstrated: it holds on 21 of 35 defined worlds (Wilson lower bound 0.461, threshold 0.80), and it fails
  under all 20 further calibration draws and under each of its pre-registered variants (I-2, I-6–I-9);
- G8 is reported without a verdict: it holds on 32 of 50 worlds.

The run was reproduced byte for byte, recomputed independently from blind inputs, and audited blind. The results say
nothing about natural-language input.

v0.4 asked why T-1 fails, in two descriptive design studies whose plans were committed before their code
([`REPORT_v0.4.md`](REPORT_v0.4.md); code in [`audit/v04/`](audit/v04/)):
- **Diagnosis:** about nine in ten new false conclusions on the steps where T-1 fails rest on wrong relation reports
  that the lower α admits, and most of these reports are silent (nothing in the evidence contradicts them). The crisp
  decoder turns them into false conclusions.
- **A conflict-aware decoder** (the possibilistic inconsistency cut) does not remove this: only about a fifth of the
  wrong evidence ever shows up as a conflict, and the cut removes about two correct facts for every wrong one.

In this architecture, reducing uncertainty by admitting weaker evidence conflicts with accuracy. The author closed the
Tesaron line with v0.4 and reopened it for v0.5.

v0.5 tests the other reading of the thesis: the system's confidence and its accuracy go together, in the form of an
ordering (statements of higher degree are not less often correct, test T-2). The system now learns its source degrees
from rule consistency instead of being given them.
- **Pre-registration:** [`prereg/PREREG_v0.5.md`](prereg/PREREG_v0.5.md), with [`SPEC_v0.5.md`](SPEC_v0.5.md); code in
  [`audit/v05/`](audit/v05/).
- **Blind reviews:** two ([`prereg/v05/reviews/`](prereg/v05/reviews/)).
- **Freeze:** by the manifest `prereg/v05/FREEZE_v0.5.json`; the freeze record is
  [`prereg/v05/FREEZE_RECORD.md`](prereg/v05/FREEZE_RECORD.md).
- **Protection of the run:**
  - no pilot was run on v0.5 worlds before the freeze;
  - the worlds were drawn only after the freeze was public;
  - the hash of the verdicts was recorded independently before any result was read.

**v0.5 results** ([`REPORT_v0.5.md`](REPORT_v0.5.md)), on 50 synthetic test worlds:
- T-2 is not demonstrated with the learned degrees. It holds on 40 of 50 worlds (Wilson lower bound 0.693, threshold
  0.80; 45 were needed).
- With the true reliabilities, a reference arm without a verdict, it holds on 49 of 50.
- The learned ordering is above a flat error profile, and above the same degrees shuffled among the sources
  (descriptive).
- The verdict sits at the threshold. The post-run audit found that, on development worlds, the pre-registered rule is
  met with two bands instead of three, or at the next report density (m = 5).

The run was reproduced byte for byte, recomputed independently from blind inputs, and audited blind. The results say
nothing about natural-language input or about calibration.

```
py -m unittest discover -s tests
py -m tesaron.smoke --world-seed 900001 --encoder-seed 900101
```

Requires Python ≥ 3.12 and numpy.

## License and author

MIT, see [`LICENSE`](LICENSE). Author: Hazar Şimşek (GitHub: Mukanto), hazar.simsek.research@gmail.com.
