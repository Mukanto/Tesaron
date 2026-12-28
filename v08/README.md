# v08: the code of Tesaron v0.8

Governed by [`../prereg/PREREG_v0.8.md`](../prereg/PREREG_v0.8.md) and [`../prereg/v08/ESTIMATORS.md`](../prereg/v08/ESTIMATORS.md), frozen by `../prereg/v08/FREEZE_v0.8.json`. The generator, the class fit, the scores, the measures and the test are those of [`../v07/`](../v07/README.md), called unchanged.

| Folder or file | What |
|---|---|
| `counting/` | the checks of a world and the estimators S-13 (plain count) and S-14 (weighted count), each in two ways |
| `claims/` | the values of a pair, the two claims, the printed texts and tables |
| `gatecheck/`, `run_gate.py` | the gate |
| `studyrun/`, `run_study.py` | the one study run: `prepare`, `part`, `merge`, `repeat`, and a `rehearse` on worlds of equally reliable sources |
| `freeze.py` | writes and verifies the freeze manifest |
| `find_copies.py` | looks for copies of a secret that it reads from a file |
| `tests/` | unit tests; the `*mutations*.py` files list broken variants that a named test must catch |

With Python 3.14.2 and the packages of `requirements-lock.txt`, from this folder:

```
python -B -m unittest discover -s tests -t .
python -B freeze.py verify
```

The code takes `v07/`, `audit/` and `tesaron/` from the folder above, or from the folder named by `TESARON_FROZEN`. `V08_SLOW=1` adds the slow tests. In the docstrings `TASARIM_v0.8.md` is [`../prereg/v08/background/DESIGN.md`](../prereg/v08/background/DESIGN.md).
