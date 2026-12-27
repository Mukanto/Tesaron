# Development seeds of WORLD-SPEC-2 / WORLD-SPEC-1

These two pair seeds are **excluded from the study for ever** (no study schedule may contain them):

- `990000001`
- `990000002`

Where they were used:

| Use | Namespace | Seeds |
|---|---|---|
| `tests/test_public.py`: the only call of `GenerateNormalPairV2` in the tests of the generator | `study` | both |
| `tests/test_ev5_public.py`: the driver's generation and admission of a study pair and the tables of both generators; nothing is learned or evaluated | `study` | both |
| `tests/test_fixtures.py`, `tests/test_gates.py`, `tests/test_s7_06_10.py`: gate entry points | `gate` | both / the first |
| `tests/test_fixtures.py`, `tests/test_s7_06_10.py`: one calibration world at single grid points | `calibration` | the first |

Everything else used in development lies in the namespace `diagnostic` with the test identifier as stream prefix.

Added 2026-12-27: `tests/test_ev4_slow.py` uses both seeds in the namespace `gate` under the prefixes `eval-*` as well (slow way of the gate, unit test only; the gate itself uses the seeds 0 to 499999).
