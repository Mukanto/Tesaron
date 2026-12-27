# v07: the code of Tesaron v0.7

Governed by [`../prereg/PREREG_v0.7.md`](../prereg/PREREG_v0.7.md) and frozen by `../prereg/v07/FREEZE_v0.7.json`. The system under test (`tesaron/`, estimator S-12) is used unchanged from this repository.

| Folder | What |
|---|---|
| `worldgen/` | the generator, after the world specification, and its admission checks |
| `second/` | a second generator from the same text, standard library only; both must give the same bytes |
| `evaluation/` | degrees, scores, the values of a pair, tests, verdict, printed texts |
| `araclar/` | commands: `kosu.py` (the study), `kapi.py` (the gate), `duyarlilik.py` (sensitivity table), `ayar_secimi.py` (calibration), `dondur.py` (freeze manifest) |
| `tests/` | unit tests; `TESTLER*.md` say what each covers and which broken variants it catches |

With Python 3.14.2 and the packages of `requirements-lock.txt`, from this folder:

```
export TESARON_FROZEN="$(cd .. && pwd)" PYTHONDONTWRITEBYTECODE=1
python -B -m unittest discover -t . -s tests
python -B araclar/dondur.py dogrula
```

`TESARON_FROZEN` is the folder that holds `audit/` and `tesaron/`; without it the code looks at the place of the designer's machine. In PowerShell set the two variables with `$env:TESARON_FROZEN = (Resolve-Path ..).Path; $env:PYTHONDONTWRITEBYTECODE = "1"`.

The two seeds in `DEV_SEEDS.md` are excluded from the study for ever.
