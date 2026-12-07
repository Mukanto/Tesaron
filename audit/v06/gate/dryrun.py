"""The structural dry run of the gate (PREREG_v0.6 section 6.3, "The structural dry run before the certificate"; Appendix A49 and A50).

    py -B -m audit.v06.gate.dryrun

It tests the import and generation behaviour of the real study path and produces no H1 result. It does not use Truth_Gate's certification path
(`run_gate`), which loads the study, evaluates the criteria and runs the evaluation twice. In this order (it stops at the first step that fails):

  1. the version lock (`audit.v06.gate.lock.check_checkout`: the frozen trees and the three identity checks of the tag);
  2. the study is loaded under Truth_Gate's leak guard;
  3. one plus sample is generated (sample 0 of `world:plus`);
  4. one sample each of minus, null, the control, noise and zeros is built (Truth_Gate's own `make_sample`, sample 0);
  5. Truth_Gate's general data contract (`dict[str, ndarray]`, `truth_gate.sampling.validate_data`) is checked on every sample;
  6. the paired minus sample of the identical-minus check (sample 0, with the generator of `world:plus`) is generated and checked as well;
  7. `Criterion.fn`, `judge_h1`, `confirm.values` and `h1_test` are never called.

Then the `sys.modules` check of A50: none of the modules `FORBIDDEN` is loaded. The noise and zeros samples are not expected to pass the H1-specific validation
of D3 and must not; only the general form is checked here (the domain validation is tested on fixtures). The dry run prints no HOLDS, no FAILS and no H1 decision
and writes no certificate and no GATE_TOOL.json. It is a command, so it runs in a fresh Python process (the `sys.modules` check is not affected by earlier work).
This module is a driver outside the gate's closure: nothing imports it. NOT to be run on the real study before the author approves.
"""

from __future__ import annotations

import sys
from pathlib import Path

from audit.v06.gate import certify, lock
from truth_gate import checks, guard, sampling, study as truth_study

__all__ = ["FORBIDDEN", "forbidden_loaded", "main", "run"]

# A50: modules that must not be loaded after the gate ran (the truth reader and its seal, the confirmatory runner, v0.5's runner package, the plasmode).
FORBIDDEN = ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner", "audit.v05.runner",
             "audit.v06.plasmode")


def forbidden_loaded() -> list:
    """The modules of `sys.modules` that are a forbidden module or one of its submodules, sorted."""
    return sorted(m for m in sys.modules if any(m == f or m.startswith(f + ".") for f in FORBIDDEN))


def _sample_of(fn, rng):
    try:
        return checks.Sample(sampling.validate_data(fn(rng)), None)
    except Exception as exc:  # the dry run reports it; nothing continues
        return checks.Sample(None, type(exc).__name__)


def _describe(data: dict) -> dict:
    return {key: f"{value.dtype}{list(value.shape)}" for key, value in data.items()}


def run(study_file, checkout, tag, expected) -> dict:
    """The seven steps on the study file `study_file`; `checkout`, `tag` and `expected` are the version lock's parameters. Returns {"steps": [(step, ok,
    detail)], "stopped_at": the step that failed or None, "forbidden": [modules of A50 found loaded], "streams": {name: {key: dtype and shape}}}. A step that
    fails ends the run. Nothing is written."""
    steps: list = []
    streams: dict = {}
    samples: dict = {}

    def stop(n, detail):
        steps.append((n, False, detail))
        return {"steps": steps, "stopped_at": n, "forbidden": forbidden_loaded(), "streams": streams}

    try:
        head, _ = lock.check_checkout(checkout, tag, expected)
    except ValueError as exc:
        return stop(1, str(exc))
    steps.append((1, True, f"version lock passed at {head}"))
    path = str(Path(study_file).resolve())
    source = Path(path).read_bytes()  # before the guard
    with guard.armed(path):
        try:
            study = truth_study.load_study(path, source)
        except Exception as exc:
            return stop(2, f"the study cannot be loaded: {type(exc).__name__}")
        steps.append((2, True, "the study is loaded under the leak guard"))
        seed = study.budget.base_seed
        plus = _sample_of(study.worlds["plus"].generate, sampling.stream_rng(seed, "world:plus", 0))
        if plus.data is None:
            return stop(3, f"the plus sample cannot be generated: {plus.error}")
        samples["world:plus"] = plus.data
        steps.append((3, True, "one plus sample generated"))
        for sd in checks.build_plan(study):
            if sd.name == "world:plus":
                continue
            sample = checks.make_sample(study, sd, 0, plus)
            if sample.data is None:
                return stop(4, f"the sample of {sd.name} cannot be built: {sample.error}")
            samples[sd.name] = sample.data
        steps.append((4, True, "one sample of minus, null, the control, noise and zeros built"))
        paired = _sample_of(study.worlds["minus"].generate, sampling.stream_rng(seed, "world:plus", 0))
        if paired.data is not None:
            samples["paired minus (identity check)"] = paired.data
    for name, data in samples.items():
        try:
            sampling.validate_data(data)
        except TypeError as exc:
            return stop(5, f"{name}: {exc}")
        streams[name] = _describe(data)
    steps.append((5, True, "Truth_Gate's data contract (dict[str, ndarray]) holds for every sample"))
    if paired.data is None:
        return stop(6, f"the paired minus sample cannot be generated: {paired.error}")
    steps.append((6, True, "the paired minus sample of the identical-minus check generated and checked"))
    steps.append((7, True, "no criterion, no judge, no values and no h1_test was called"))
    found = forbidden_loaded()
    if found:
        steps.append((8, False, f"A50: forbidden modules loaded: {', '.join(found)}"))
    return {"steps": steps, "stopped_at": 8 if found else None, "forbidden": found, "streams": streams}


def main(argv=None) -> int:
    """The dry run on the real study, with the version lock's production parameters (`lock.EXPECTED_TAG_IDENTITY`)."""
    result = run(certify.study_path("h1"), certify.checkout_root(), lock.TAG, lock.EXPECTED_TAG_IDENTITY)
    for n, ok, detail in result["steps"]:
        print(f"step {n}: {'ok' if ok else 'STOPPED'}: {detail}")
    for name, arrays in result["streams"].items():
        print(f"  {name}: {arrays}")
    if result["forbidden"]:
        print(f"A50: forbidden modules loaded: {', '.join(result['forbidden'])}")
    print("the dry run computes no HOLDS, no FAILS and no H1 result and writes no certificate and no GATE_TOOL.json")
    return 0 if result["stopped_at"] is None else 3


if __name__ == "__main__":
    sys.exit(main())
