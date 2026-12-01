"""The plasmode mechanisms as pure functions (PLAN D5, "Designer's plasmode specification" and the implementation contract).

Label-free module: every function takes arrays; the truth-bearing arrays (class truth T_u, wrong-opportunity flags, claim
correctness) are handed in by the sealed runner and never read or kept here. No I/O. Raise statements carry constant messages.

* `reassign_typicalities`: Z_u = lambda_T * T_u + eps_u, the world's sorted real typicality values assigned in the order of Z.
* `blame_probabilities`, `draw_blame`, `learned_degrees`, `r_eff`, `g_eff`: the two-binomial blame model with the saturation rule.
* `arm_degrees`: the L, E and P S arms of one fold.
* `dilution_subset_size`, `dilute`: the H1-only within-component score permutation, nested in pi, never given a label.
* `auc_columns`, `fold_macro`: tie-aware AUC (the Mann-Whitney U with mid ranks), vectorized over a batch of arms, equal to
  `audit.v06.auc.tie_aware_auc` (tests); `macro` = (AUC_OC + AUC_OR + AUC_D) / 3.
* `lambda_of_A`, `A_of_lambda`, `r_of_u`: the bounded calibration scales u = 1 - exp(-kappa), A = Phi(lambda_T / sqrt 2).
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

__all__ = ["A_of_lambda", "arm_degrees", "auc_columns", "blame_probabilities", "dilute", "dilution_subset_size", "draw_blame",
           "equal_degree", "fold_macro", "g_eff", "lambda_of_A", "learned_degrees", "r_eff", "r_of_u", "reassign_typicalities"]

_NORMAL = NormalDist()
N_PERM_DEFAULT = 100


# ----------------------------------------------------------------------------------------------------- bounded scales
def lambda_of_A(A: float) -> float:
    """lambda_T from A = Phi(lambda_T / sqrt 2) in [0.5, 1]: A = 0.5 gives 0, A = 1 gives +infinity."""
    if not (0.5 <= A <= 1.0):
        raise ValueError("A must lie in [0.5, 1]")
    if A == 0.5:
        return 0.0
    if A >= 1.0:
        return math.inf
    return math.sqrt(2.0) * _NORMAL.inv_cdf(A)


def A_of_lambda(lam: float) -> float:
    if lam < 0.0:
        raise ValueError("lambda_T must not be negative")
    return 1.0 if math.isinf(lam) else _NORMAL.cdf(lam / math.sqrt(2.0))


def r_of_u(u: float) -> float:
    """The requested risk ratio r = exp(kappa) from u = 1 - exp(-kappa) in [0, 1]: r = 1 / (1 - u), u = 1 gives +infinity."""
    if not (0.0 <= u <= 1.0):
        raise ValueError("u must lie in [0, 1]")
    return math.inf if u >= 1.0 else 1.0 / (1.0 - u)


# ------------------------------------------------------------------------------------------- typicality reassignment
def reassign_typicalities(typ_sorted: np.ndarray, class_truth: np.ndarray, eps: np.ndarray, lam: float) -> np.ndarray:
    """The reassigned class typicalities, in the class atoms' order.

    Z_u = lam * T_u + eps_u over ALL class units of the world (one ordering pool, no stratification); the units sorted by Z get
    the world's real typicality values, sorted ascending (the smallest Z takes the smallest value). lam = +infinity: the true
    units above the false units, each group in eps order. A negative lam is outside the plasmode's range and refused."""
    typ_sorted = np.asarray(typ_sorted, dtype=float)
    eps = np.asarray(eps, dtype=float)
    truth = np.asarray(class_truth, dtype=bool)
    if not (typ_sorted.shape == eps.shape == truth.shape):
        raise ValueError("typicalities, truth flags and noise must have the same length")
    if not (lam >= 0.0):
        raise ValueError("lambda_T must be non-negative")
    if np.any(np.diff(typ_sorted) < 0):
        raise ValueError("the typicality values must be sorted ascending")
    if math.isinf(lam):
        order = np.lexsort((eps, truth.astype(np.int8)))
    else:
        order = np.argsort(lam * truth.astype(float) + eps, kind="stable")
    out = np.empty_like(typ_sorted)
    out[order] = typ_sorted
    return out


# ------------------------------------------------------------------------------------------------------- blame model
def blame_probabilities(M: int, W: int, C: int, r: float) -> tuple:
    """(pi0, pi1): the blame probabilities of a correct and of a wrong opportunity report of one training fold.

    M opportunities (reports supplied by their own report alone), W of them wrong, C the real S-12's implicated reports
    (C <= M), r = e^kappa the requested risk ratio (r = +infinity allowed). Unsaturated: pi0 = C / (M + (r - 1) W), pi1 = r pi0.
    Saturated (C > W and r (C - W) > M - W): pi1 = 1, pi0 = (C - W) / (M - W). r = infinity is the limit. M = 0 needs C = 0;
    C = 0 gives (0, 0); W = 0 gives pi0 = pi1 = C / M for every r. The expected total number of blamed reports is C."""
    if isinstance(M, bool) or not all(isinstance(x, (int, np.integer)) for x in (M, W, C)):
        raise ValueError("M, W and C must be integers")
    M, W, C = int(M), int(W), int(C)
    if not (0 <= W <= M) or C < 0:
        raise ValueError("counts out of range")
    if not r >= 1.0:
        raise ValueError("the risk ratio must be at least 1")
    if M == 0:
        if C != 0:
            raise ValueError("blame invariant violated: C > M")
        return 0.0, 0.0
    if C > M:
        raise ValueError("blame invariant violated: C > M")
    if C == 0:
        return 0.0, 0.0
    if W == 0:
        return C / M, C / M
    if math.isinf(r):
        if C <= W:
            return 0.0, C / W
        return (C - W) / (M - W), 1.0
    if C > W and r * (C - W) > (M - W):
        return (C - W) / (M - W), 1.0
    pi0 = C / (M + (r - 1.0) * W)
    return pi0, min(1.0, r * pi0)


def r_eff(pi0: float, pi1: float) -> float:
    """The realized risk ratio pi1 / pi0 (+infinity if pi0 = 0 < pi1; 1 if both are 0)."""
    if pi0 > 0.0:
        return pi1 / pi0
    return math.inf if pi1 > 0.0 else 1.0


def g_eff(e, e_bar: float, r_effective: float):
    """g^eff(e_s) = (1 + (r_eff - 1) e_s) / (1 + (r_eff - 1) e_bar); e_s / e_bar for r_eff = +infinity. e_s = W_s / M_s,
    e_bar = W / M (weighted by M_s). The blame rate of a source is b_s = (C / M) g^eff(e_s)."""
    e = np.asarray(e, dtype=float)
    if math.isinf(r_effective):
        return e / e_bar
    return (1.0 + (r_effective - 1.0) * e) / (1.0 + (r_effective - 1.0) * e_bar)


def draw_blame(uniforms: np.ndarray, opp_source: np.ndarray, opp_wrong: np.ndarray, pi0: float, pi1: float,
               n_sources: int) -> np.ndarray:
    """c~_s: the number of blamed opportunity reports per source. Report k (sorted by row id) is blamed iff uniform_k < pi of
    its truth status (common random numbers: monotone in pi0 and pi1)."""
    blamed = uniforms < np.where(opp_wrong, pi1, pi0)
    return np.bincount(opp_source[blamed], minlength=n_sources).astype(np.int64)


def learned_degrees(n_s: np.ndarray, c_tilde: np.ndarray) -> np.ndarray:
    """d~_s = (n_s - c~_s + 1) / (n_s + 2), the S-12 formula (equal to float(Fraction(n - c + 1, n + 2)): both are the
    correctly rounded quotient of the same integers)."""
    n_s = np.asarray(n_s, dtype=np.int64)
    return (n_s - c_tilde + 1) / (n_s + 2)


# -------------------------------------------------------------------------------------------------------------- arms
def equal_degree(d: np.ndarray) -> float:
    """The common degree of the equal arm: the median of the learned degrees (as `audit.v06.estimate.equal_c`)."""
    v = sorted(float(x) for x in d)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def arm_degrees(d: np.ndarray, perms: np.ndarray | None) -> np.ndarray:
    """(n_sources, 2 + P) degrees of the arms L, E and the P S arms (the learned values permuted among the sorted sources);
    (n_sources, 1) with only L if `perms` is None. Column p of S: source k gets d[perms[p, k]]."""
    d = np.asarray(d, dtype=float)
    if perms is None:
        return d[:, None].copy()
    out = np.empty((d.size, 2 + perms.shape[0]))
    out[:, 0] = d
    out[:, 1] = equal_degree(d)
    out[:, 2:] = d[perms].T
    return out


# ---------------------------------------------------------------------------------------------------------- dilution
def dilution_subset_size(n: int, pi: float) -> int:
    """k = floor(pi n + 1/2) claims of a component with n claims."""
    if not (0.0 <= pi <= 1.0):
        raise ValueError("pi must lie in [0, 1]")
    return int(math.floor(pi * n + 0.5))


def dilute(scores: np.ndarray, order: np.ndarray, keys: np.ndarray, pi: float) -> np.ndarray:
    """Within-component score permutation of the H1-only scenario (no labels, no source, no score size is ever consulted).

    `scores` (n, B): the scores of the n claims of one component (claims in sorted order) for a batch of arms; `order`: one
    random order of the n claims; `keys`: n iid uniforms. The subset is the first k = floor(pi n + 1/2) claims of `order`
    (nested in pi); its members are reassigned to a uniformly random permutation of the subset (fixed points allowed): the claim
    S_j takes the score of the claim holding the j-th smallest key among the subset. The same indices and permutation apply to
    every column (every arm). Bijective: the multiset of scores and the tie multiplicities are kept."""
    n = scores.shape[0]
    k = dilution_subset_size(n, pi)
    if k < 2:
        return scores
    subset = order[:k]
    target = subset[np.argsort(keys[subset], kind="stable")]
    out = scores.copy()
    out[subset] = scores[target]
    return out


# ---------------------------------------------------------------------------------------------------------------- AUC
def auc_columns(x: np.ndarray, correct: np.ndarray) -> np.ndarray:
    """Tie-aware AUC per column of x (n, B): P(correct > wrong) + 1/2 P(equal), by the Mann-Whitney U with mid ranks.
    Needs at least one correct and one wrong row. Equal to `audit.v06.auc.tie_aware_auc` (exact: U is a half-integer, the
    division is correctly rounded)."""
    x = np.asarray(x, dtype=float)
    correct = np.asarray(correct, dtype=bool)
    n, b = x.shape
    n_c = int(correct.sum())
    n_w = n - n_c
    if n_c == 0 or n_w == 0:
        raise ValueError("a component needs a correct and a wrong claim")
    order = np.argsort(x, axis=0, kind="stable")
    xs = np.take_along_axis(x, order, axis=0)
    new = np.empty((n, b), dtype=bool)
    new[0] = True
    new[1:] = xs[1:] != xs[:-1]
    end = np.empty((n, b), dtype=bool)
    end[-1] = True
    end[:-1] = new[1:]
    idx = np.arange(n)[:, None]
    first = np.maximum.accumulate(np.where(new, idx, 0), axis=0)
    last = np.minimum.accumulate(np.where(end, idx, n)[::-1], axis=0)[::-1]
    mid_rank = (first + last) / 2.0 + 1.0
    ranks = np.empty((n, b))
    np.put_along_axis(ranks, order, mid_rank, axis=0)
    u = ranks[correct].sum(axis=0) - n_c * (n_c + 1) / 2.0
    return u / (n_c * n_w)


def fold_macro(scores: np.ndarray, comp_rows: tuple, comp_correct: tuple, orders=None, keys=None, pi: float = 0.0):
    """(B,) macro-AUC of one fold: the mean of the three component AUCs (OC, OR, D; equal weights). `comp_rows[g]` are the rows
    of `scores` of component g, `comp_correct[g]` their correctness flags (sealed, handed in by the caller). With pi > 0 the
    component's scores are diluted first (`orders[g]`, `keys[g]`)."""
    total = 0.0
    for g, (rows, correct) in enumerate(zip(comp_rows, comp_correct)):
        x = scores[rows]
        if pi > 0.0:
            x = dilute(x, orders[g], keys[g], pi)
        total = total + auc_columns(x, correct)
    return total / 3.0
