"""Own arithmetic for the recount of the v0.9 gate: written before the gate's code and before any record. No code of the project.
A decision comes from n, the sum and the sum of squares (exact fractions) with my own t distribution."""
import math
from fractions import Fraction as F
LEVEL, LIMIT, SE = .04, 38, 4.0


def upper(t, df):  # P(T >= t), Simpson
    c = math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi); f = lambda x: c*(1+x*x/df)**(-(df+1)/2)
    n = 400; h = abs(t)/n; s = f(0)+f(abs(t))+sum((4 if k % 2 else 2)*f(k*h) for k in range(1, n)); a = .5-s*h/3
    return a if t >= 0 else 1-a


def crit(df, memo={}):
    if df not in memo:
        lo, hi = 0., 6.
        while hi-lo > 1e-12:
            m = (lo+hi)/2; lo, hi = (m, hi) if upper(m, df) > LEVEL else (lo, m)
        memo[df] = hi
    return memo[df]


def variance(n, s, q): return (q-s*s/n)/(n-1)


def passes(n, s, q):
    """(decision, distance of t from the critical value)"""
    v = variance(n, s, q)
    if v == 0: return s > 0, math.inf
    t = float(s/n)/math.sqrt(float(v)/n); return t >= crit(n-1), abs(t-crit(n-1))


class Line:
    """One binding statistic over all experiments."""
    def __init__(self, name): self.name, self.n, self.s, self.q, self.hits, self.none, self.close, self.experiments = name, 0, F(0), F(0), 0, 0, math.inf, 0
    def add(self, n, s, q, least=2):
        s, q = F(s), F(q); self.experiments += 1; self.n += n; self.s += s; self.q += q
        if n < least: self.none += 1; return None
        d, c = passes(n, s, q); self.hits += d; self.close = min(self.close, c); return d
    def z(self):
        v = variance(self.n, self.s, self.q)
        return (0. if self.s == 0 else math.inf) if v == 0 else float(self.s/self.n)/math.sqrt(float(v)/self.n)
    def ok(self): return self.none == 0 and self.hits <= LIMIT and abs(self.z()) <= SE
    def show(self): return f"{self.name:12s} false passes {self.hits:3d} of {self.experiments} (without a decision {self.none}) | mean {float(self.s/self.n):+.3e}, z {self.z():+.2f}, pairs {self.n} | closest t {self.close:.1e} | {'met' if self.ok() else 'NOT met'}"


if __name__ == "__main__":
    import random, statistics
    assert abs(crit(999)-1.752466) < 1e-5, crit(999)
    r = random.Random(5); hits = 0
    for e in range(400):
        x = [F(r.randint(-1000, 1000), 997) for _ in range(300)]; d, _ = passes(300, sum(x), sum(y*y for y in x)); hits += d
        t = statistics.mean(map(float, x))/(statistics.stdev(map(float, x))/300**.5); assert d == (t >= crit(299)) or abs(t-crit(299)) < 1e-9
    print("critical value for 999 degrees of freedom", round(crit(999), 6), "| made-up experiments:", hits, "of 400 pass at 0.04")
