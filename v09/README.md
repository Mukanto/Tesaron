# v09: the code of Tesaron v0.9

Governed by [`../prereg/PREREG_v0.9.md`](../prereg/PREREG_v0.9.md) and the texts it names, frozen by `../prereg/v09/FREEZE_v0.9.json`. The class fit, the closure, the scores, the measures and the test are those of [`../v07/`](../v07/README.md); S-13, S-14 and the checks of a world are those of [`../v08/`](../v08/README.md). Both are called unchanged.

| Folder or file | What |
|---|---|
| `worlds/` | the generator: matched source pairs, copying, the admission check |
| `sharing/` | the estimators S-14R, S-15, S-15C, S-16 and S-17, each in two ways |
| `facts/` | S-14F, S-14RF and S-16F, each in two ways |
| `finding/` | the values of a pair, the claim, the printed texts and tables |
| `gatetest/`, `run_gate.py` | the gate |
| `course/`, `run_study.py` | the one study run: `prepare`, `part`, `merge`, `repeat`, and a `rehearse` on worlds of equally reliable sources |
| `second/` | the second generator, written by the designer |
| `explore/`, `choice/` | the exploration and the selection run; the study does not use them |
| `freeze.py` | writes and verifies the freeze manifest |
| `find_copies.py` | looks for copies of a secret that it reads from a file |
| `tests/` | unit tests; `mutations_*.py` list broken variants that a named test must catch; `large_*.py` are the large tests of the generator |

With Python 3.14.2 and the packages of `requirements-lock.txt`, from this folder:

```
python -B ../.github/scripts/v09_unit_tests.py
python -B freeze.py verify
```

The first command runs every test module in a process of its own; the tests of the gate need that, because the gate refuses code that is loaded later. The code takes `v07/`, `v08/`, `audit/` and `tesaron/` from the folder above, or from the folder named by `TESARON_FROZEN`. `TESARON_SLOW=1` adds the slow tests.
