"""The large tests, first run against the repetition with the final code: same statistics?  Read-only."""
import json
from pathlib import Path
K = Path("E:/Claude Projects/Tesaron_taslak/v09_kod")
A, B = K / "buyuk_sinamalar", K / "buyuk_sinamalar_son"


def walk(a, b, path=""):
    if type(a) is not type(b):
        yield path, a, b
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                yield f"{path}/{k}", a.get(k, "-"), b.get(k, "-")
            else:
                yield from walk(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            yield path, len(a), len(b)
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                yield from walk(x, y, f"{path}[{i}]")
    elif a != b:
        yield path, a, b


names = sorted(p.name for p in A.glob("item*.json"))
assert names == sorted(p.name for p in B.glob("item*.json")), "other parts"
for n in names + ["BUYUK_SINAMALAR.json"]:
    d = list(walk(json.loads((A / n).read_text("utf-8")), json.loads((B / n).read_text("utf-8"))))
    if d:
        print(n, len(d), [(p, str(x)[:70], str(y)[:70]) for p, x, y in d[:4]])
r = json.loads((B / "BUYUK_SINAMALAR.json").read_text("utf-8"))
print("parts", len(names), "| keys", list(r)[:12])
print("verdicts:", {k: v for k, v in r.items() if isinstance(v, (str, bool, int))})
