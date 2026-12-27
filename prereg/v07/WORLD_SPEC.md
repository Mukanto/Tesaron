> **Status: FROZEN** with `prereg/PREREG_v0.7.md`, by the manifest `prereg/v07/FREEZE_v0.7.json`.
>
> *Note of the designer, 2026-12-27.* The text below is the specification as GPT-6.3 Astra wrote and corrected it; only this note was added. The "two matters" of its introduction and the decisions of its §10.3 are settled in the plan and the pre-registration (among them 1,000 pairs, not 200, and all 40,320 assignments). Two things changed after it was written: the criteria of C2 and C4 compare with half of what the true reliabilities give (PREREG §4), and an unusable class fit stops the study instead of the fallback of §3.9. Where the two texts differ, the pre-registration holds. Draft 1, to which some passages refer, is `background/WORLD_SPEC_draft1.md`.

I have no recollection of Tesaron’s present generator. This second draft is derived solely from the supplied brief and first draft. I have not run or tested anything.

# Synthetic world generator — specification, draft 2 with the correction of 2026-12-25

*Author: Astra (GPT-6.3), corrected by Astra; merged by script (`denetim_betikleri/birlestir.py`). Passages marked "as draft 1" refer to `SARTNAME_uretec_taslak1_Astra.md`.*

Two matters need resolution before implementation.

**Eligibility and unequal counts.** Simply introducing unequal counts into draft 1 would break its selection proof. The probability that all reports are correct would depend on which reliabilities received the larger counts. Omitting ineligible pairs could therefore associate structure with reliability. The construction below prevents this by separating the reports that determine eligibility from the reports that introduce unequal coverage.

**Class fitting and class facts in B (settled 2026-12-25).** The existing system uses the squared-membership weighted center update. The degree estimator in A admits class facts with \(u\geq0.7\). The scorer in B has no threshold: every class atom with \(u>0\) is an initial fact with score \(u\). Sections 2.5, 2.6, 2.8, 3.9, 4.3, 7.9, 7.11, 8.4 and 9.3 follow these conventions.

There is also a distinction between a finite example and a study conclusion. Section 8 establishes that each criterion can move in either direction on realizable data. It makes no prediction about the direction or size of any study effect.

# 1. The world in ten lines, and why this kind of world

1. There are 16 entities, two mutually exclusive classes and five binary relations.
2. Each ordered entity pair has three independently drawn fair relation bits.
3. A fourth relation combines one of those bits with the class of the first entity.
4. The fifth relation combines the other two independent relation bits.
5. Eight signed rules express these combinations, all with two premises.
6. Some entities receive convincing feature evidence for the wrong class.
7. One reporting arrangement supplies two reports and a class observation for an inference.
8. Another supplies three reports from different sources for an inference.
9. Additional reports with varying coverage introduce unequal counts and direct contradictions.
10. Every inference target has exactly one report, so its opposite sign, if derived, belongs to D.

**Why this world.** The generator creates two kinds of logical consistency check. One depends on fallible class evidence. The other requires combining independently reported propositions.

A violated rule can implicate two correct reports and one wrong report. Two errors can conceal each other. A wrong class observation can make a correct report look inconsistent and a wrong report look consistent. Different sources also receive unequal amounts of evidence unrelated to the inference schedule.

The resulting world has 1,232 atoms and 1,920 ground rule instances. Its separate inference arrangements make exhaustive local auditing possible.

The main simplification is that inference has one stage. Section 10 discusses the consequences.

# 2. Parameters and expected numbers

## 2.1 Parameter table

A singleton in the last column denotes a fixed design constant.

| Symbol | Meaning | Provisional default | Allowed range |
|---|---|---:|---|
| \(S\) | Sources | 8 | 8 |
| \(E\) | Entities | 16 | 16 |
| \(K_c\) | Classes | 2 | 2 |
| \(K_r\) | Relations | 5 | 5 |
| \(H\) | Ordered entity pairs | 240 | \(E(E-1)\) |
| \(P\) | Unordered source pairs | 28 | \(\binom82\) |
| \(g\) | Active groups for class-dependent inference | 3 | 2, 3, 4 |
| \(J\) | Additional atoms with two reporters | 56 | 40, 56, 72 |
| \(T_c\) | Class-dependent inference targets | 168 | \(56g\) |
| \(T_r\) | Report-dependent inference targets | 168 | 168 |
| \(T_e\) | Additional reported atoms | 72 | 72 |
| \(p_T\) | Probability of each independent relation bit | 0.5 | 0.5 |
| \(p_f\) | Probability of flipping a feature group | 0.25 | 0.25 |
| \(b_h\) | Center of reliability stratum \(h\) | \(0.600+0.050h\) | \(h=0,\ldots,7\) |
| \(w\) | Reliability jitter in thousandths | 20 | 20 |
| \(r_{\rm eq}\) | Equal reliability in N1 | 0.775 | 0.775 |
| \(f\) | Feature dimensions | 1 | 1 |
| \(p_0,p_1\) | Class prototypes | \(-2,+2\) | Fixed |
| \(\sigma\) | Feature noise scale | 0.25 | 0.25 |
| \(m\) | Feature rows per entity | 8 | 8 |
| \(M\) | Calibration worlds per grid point | 256 | 256 |
| \(N\) | Proposed study pairs | 200 | 100–250 |
| \(z\) | Pair seed | Externally supplied | Integer in \([0,2^{128})\) |

The vocabulary size is

\[
16\cdot2+16\cdot15\cdot5=1,232.
\]

The default is provisional. Section 5 specifies the exclusive procedure for fixing the normal configuration.

### Reliability distribution and report correctness

As draft 1, section 2.1, “Reliability distribution”.

In particular, the external vector consists of exact thousandths. Both sensitivity and specificity equal the supplied reliability. Every report has its own correctness trial.

## 2.2 Reporting arrangements

Use three arrangements, called C, R and E in the generator's private metadata. These are separate from the study components OC, OR and D.

| Arrangement | Reports on one ordered entity pair | Number of such pairs | Purpose |
|---|---|---:|---|
| C | One `r0`, one `r1` | \(56g\) | Class evidence determines the inferred sign in A and which inferred sign receives the near score in B |
| R | One `r2`, one `r3`, one `r4` | 168 | Report-dependent inference |
| E | One or two `r2` | 72 | Unequal coverage and direct disagreements |

Arrangements C and R may use the same ordered entity pair. Their predicates are disjoint. Arrangements R and E partition the 240 ordered entity pairs.

There are no other reports.

### Arrangement C

Divide the 16 entities into four fixed groups of four.

For each of the first \(g\) groups, use 14 of the 15 possible second arguments for each first argument. This supplies 56 ordered entity pairs.

Assign the 56 ordered pairs of distinct sources bijectively to these 56 topics, uniformly at random. The first source supplies `r0`, the second `r1`.

Every source receives seven reports of each predicate per active group.

### Arrangement R

Use 168 uniformly selected ordered entity pairs.

For each possible head reporter \(k\), use every unordered pair of different input reporters selected from the remaining seven sources.

There are

\[
8\binom72=168
\]

such assignments.

Randomize which input reporter supplies `r2` and which supplies `r3`.

Every source supplies 21 head reports and 42 input reports.

### Arrangement E

Use the remaining 72 ordered entity pairs for `r2` alone.

Exactly \(J\) atoms receive two different reporters. The remaining \(72-J\) receive one.

The total number of these reports is

\[
Q=72+J.
\]

Define eight fixed offsets

\[
\delta=(-14,-10,-6,-2,2,6,10,14).
\]

The eight anonymous coverage slots have counts

\[
e_i=Q/8+\delta_i,\qquad i=0,\ldots,7.
\]

Assign these slots to the named sources by an independent uniform permutation.

Section 3.4 specifies a construction that realizes these counts without repeating a source on an atom.

### Counts and spread

Every source has the same number of reports in C and R combined,

\[
n_{\rm core}=14g+63.
\]

Its total count is

\[
n_s=n_{\rm core}+Q/8+\delta_{\pi(s)},
\]

where \(\pi\) is a uniform permutation.

The eight default counts, in increasing order, are

\[
107,\ 111,\ 115,\ 119,\ 123,\ 127,\ 131,\ 135.
\]

For each named source the distribution is uniform over those eight values. The counts jointly form a random permutation of this list.

The mean and population standard deviation are

\[
\overline n=14g+63+\frac{72+J}{8},
\]

\[
\operatorname{SD}(n_s)
=\sqrt{\frac18\sum_i\delta_i^2}
=\sqrt{84}\approx9.165.
\]

The default mean is 121.

The smallest possible normal count over the entire grid is 91. No coverage rejection is required.

### Structural totals

| Quantity | Formula | Default |
|---|---:|---:|
| C reports | \(112g\) | 336 |
| R reports | \(3T_r\) | 504 |
| E reports | \(72+J\) | 128 |
| All reports | \(112g+576+J\) | 968 |
| Distinct reported atoms | \(112g+576\) | 912 |
| Atoms with one reporter | \(112g+576-J\) | 856 |
| Atoms with two reporters | \(J\) | 56 |
| Mean reporters per reported atom | \(N_{\rm rep}/(112g+576)\) | 1.061404 |
| Mean reporters per vocabulary relation atom | \(N_{\rm rep}/1200\) | 0.806667 |
| Feature rows | \(8E\) | 128 |

All these counts are exact.

## 2.3 Truth prevalence and reliability moments

Each relation atom has marginal truth probability \(1/2\), including the two predicates computed from other facts. Section 4 proves this.

The expected number of true atoms among reported atoms is therefore

\[
\frac{112g+576}{2}=456
\]

at the default. The expected number of rows concerning true atoms is 484.

Do not use a binomial variance based on 912 independent truths. The relations within an inference arrangement are dependent.

For calculations involving two distinct sources, use the definitions and derivations of \(\mu,v,\overline g,\overline b,\overline q\) as draft 1, section 2.3, through the displayed value of \(\overline q\).

Their values are

\[
\mu=0.775,\qquad v=0.013125,
\]

\[
\overline g=0.59875,\quad
\overline b=0.04875,\quad
\overline q=0.3525.
\]

For three distinct sources another moment is needed.

Write \(p_i=1-r_i\) and \(\bar p=0.225\). The eight error-probability stratum centers are symmetric about \(\bar p\). Independent zero-mean jitter leaves products of distinct strata unchanged in expectation.

The probability that three distinct randomly assigned sources are all wrong is

\[
b_3=\bar p^3-\frac{3\bar p v}{7}=0.010125.
\]

This follows by expanding the product about the mean. The three distinct-pair covariance terms are each \(-v/7\), and the centered third-order product has mean zero by symmetry.

The probability that a specified one of the three is wrong and the other two correct is

\[
b_{100}=\bar p-2\overline b+b_3=0.137625.
\]

These are generator accounting quantities. They are not estimates of study effects.

## 2.4 Expected statements in OR

Count duplicate signed atoms once.

Let

\[
U=112g+576-J
\]

be the number of singly reported atoms.

Each contributes one correct statement with probability \(\mu\) and one wrong statement with probability \(1-\mu\).

An atom with two different reporters contributes a correct sign unless both reporters are wrong. It contributes a wrong sign unless both are correct.

Consequently,

\[
E[\mathrm{OR}_{\rm correct}]
=U\mu+J(1-\overline b),
\]

\[
E[\mathrm{OR}_{\rm wrong}]
=U(1-\mu)+J(1-\overline g).
\]

Fair relation truths and symmetric report errors divide both expectations equally between polarities.

| OR statements | Correct | Wrong |
|---|---:|---:|
| POS | 358.335 | 107.535 |
| NEG | 358.335 | 107.535 |
| **Total** | **716.670** | **215.070** |

These are unconditional expectations before the study eligibility filter.

A derived proof of an already reported sign can change its score. It does not add another OR statement.

## 2.5 Expected statements in D

All rule heads have exactly one report. A derived statement belongs to D precisely when it has the opposite sign from this report.

With a usable fit, every C arrangement derives both signs and contributes exactly one statement to D. Every R arrangement derives one sign and contributes either zero or one statement to D.

### Arrangement C

Write \(H\) for correctness of the head report and \(I\) for correctness of the input report.

The near class produces the inference associated with the observed class. The far class produces its opposite. Call these the near and weak derivations, respectively.

Exactly one derivation agrees with the head report. The other supplies the D statement.

Consequently the D statement is correct precisely when the head report is wrong. Its correctness probabilities are

\[
P(\text{correct D})=1-\mu=0.225,
\]

\[
P(\text{wrong D})=\mu=0.775.
\]

The near derivation is correct precisely when the input is correct and the group is unflipped, or the input is wrong and the group is flipped.

Thus the probabilities of D statements supplied by the near derivation are

\[
P(\text{correct, near})
=(1-p_f)\frac{\overline q}{2}+p_f\overline b
=\tfrac34(0.17625)+\tfrac14(0.04875)
=0.144375,
\]

\[
P(\text{wrong, near})
=(1-p_f)\frac{\overline q}{2}+p_f\overline g
=\tfrac34(0.17625)+\tfrac14(0.59875)
=0.281875.
\]

The complementary cases give

\[
P(\text{correct, weak})
=(1-p_f)\overline b+p_f\frac{\overline q}{2}
=0.080625,
\]

\[
P(\text{wrong, weak})
=(1-p_f)\overline g+p_f\frac{\overline q}{2}
=0.493125.
\]

The probability of a weak derivation supplying D is therefore

\[
0.080625+0.493125=0.57375.
\]

Its score is \(\min(u_{\rm far},d_{\rm input})\), bounded above by \(u_{\rm far}<0.01\). The near derivation scores \(d_{\rm input}\).

### Arrangement R

The inferred value is correct when the two input reports have the same correctness status. It is wrong when exactly one input is wrong.

A correct statement in D requires either a wrong head alone or three wrong reports.

Its probability is

\[
b_{100}+b_3=0.14775.
\]

A wrong statement in D requires a correct head and exactly one wrong input.

Its probability is

\[
2b_{100}=0.27525.
\]

### Totals

For \(56g\) C topics the expected counts are

\[
56g(0.225)=12.6g\quad\text{correct},
\]

\[
56g(0.775)=43.4g\quad\text{wrong}.
\]

Of these, the expected numbers carrying the weak derivation score are

\[
56g(0.080625)=4.515g\quad\text{correct},
\]

\[
56g(0.493125)=27.615g\quad\text{wrong}.
\]

For the 168 R arrangements the expected counts are

\[
168(0.137625+0.010125)=24.822
\]

correct and

\[
168(2)(0.137625)=46.242
\]

wrong.

At the default \(g=3\):

| D statements | Expected correct | Expected wrong | Expected total |
|---|---:|---:|---:|
| C, near | 24.255 | 47.355 | 71.610 |
| C, weak | 13.545 | 82.845 | 96.390 |
| **C subtotal** | **37.800** | **130.200** | **168.000** |
| R | 24.822 | 46.242 | 71.064 |
| **Total** | **62.622** | **176.442** | **239.064** |

The expected number of D statements supplied by the weak derivation is \(32.13g\), or 96.390 at the default.

These are unconditional generator expectations before eligibility selection.

Each of these expectations divides equally between POS and NEG by the fair base bits.

D contains genuine two-premise derivations. In particular, a correct D statement in R can be obtained from two wrong input reports.

## 2.6 Features, wrong class facts and fit stability

### Truth and observed class

Each group of four entities contains exactly two members of each true class. Allocate the two classes uniformly within each group, independently between groups and worlds.

Independently for each group, draw a flip bit with probability \(1/4\).

For every entity in the group set

\[
\widehat c(x)=c(x)\mathbin{\mathrm{XOR}}\mathrm{flip}(\mathrm{group}(x)).
\]

Generate feature rows around the prototype of \(\widehat c(x)\).

The flip represents a group-level error in the feature-generating measurement process. It has no effect on true class membership.

All feature rows for an affected entity support the wrong class. Averaging more rows does not correct this type of error.

Each group remains balanced between the observed classes, even after a flip. The entire feature dataset therefore always contains eight entities near each prototype.

### Feature noise

For an entity with observed prototype \(p\), use the following eight one-dimensional coordinates, in independently shuffled order:

\[
p,\ p,\ p,\ p,\ p,\ p,\ p-0.50,\ p+0.50.
\]

The within-entity mean equals \(p\) exactly.

The population noise variance is

\[
\frac{0.50^2+0.50^2}{8}=0.0625=\sigma^2.
\]

The rows have deliberately balanced residuals. Independence of feature residuals is not a requirement of the study.

### Stability under the standard PCM center update

For this calculation the center update is

\[
v'=\frac{\sum_j u_j^2 x_j}{\sum_j u_j^2},
\qquad
u_j=\frac1{1+(x_j-v)^2/(2\sigma^2)}.
\]

Consider the center initialized at \(-2\). Suppose it lies within 0.01 of that prototype.

Working per eight-row group of each observed class, the six rows at the nearby prototype contribute at least

\[
6(1+8\cdot0.01^2)^{-2}>5.99
\]

to its weight denominator.

The two nearby off-center rows have distances in \([0.49,0.51]\). For

\[
w(t)=(1+8t^2)^{-2}
\]

on this interval, \(|w'(t)|<0.66\). Their combined displacement numerator relative to the nearby prototype is bounded by

\[
0.50(0.02)(0.66)=0.0066.
\]

Every row of the distant group is at least 3.49 away. Its total displacement contribution is bounded by

\[
8(4.5)(1+8\cdot3.49^2)^{-2}<0.0038.
\]

The updated center therefore remains within

\[
\frac{0.0066+0.0038}{5.99}<0.002
\]

of its prototype.

The same bound applies at \(+2\). Initialization and induction keep both centers within 0.01 of their respective prototypes throughout iteration.

Their separation exceeds 3.98. The collapse threshold is 2.

At each entity mean the nearby class has

\[
u\geq\frac1{1+8(0.01)^2}>0.9992.
\]

The distant class has

\[
0<u_{\rm far}<0.01.
\]

At centers exactly equal to the prototypes its degree is \(1/129\).

The center bounds exclude collapse. They also give convergence under the specified stopping rule. Let \(f(v)\) denote the single-center update. Differentiating the weighted mean gives

\[
|f'(v)|\leq
\frac{\sum_j |\partial_v w_j|\,|x_j-f(v)|}
{\sum_j w_j}.
\]

Within the established neighborhood, the weight derivative magnitudes are bounded by \(0.32\), \(0.66\) and \(0.00013\) for the six prototype rows, two nearby displaced rows and eight distant rows respectively. Hence

\[
|f'(v)|<
\frac{6(0.32)(0.002)+2(0.66)(0.502)
+8(0.00013)(4.502)}{5.99}<0.12.
\]

The first displacement is below \(0.002\). By the fifth update the displacement is below \(0.002(0.12)^4<10^{-6}\).

### Class facts in A

The degree estimator admits only class facts with \(u\geq0.7\). Exactly one fact per entity qualifies, corresponding to the observed class.

### Class facts in B

Every positive membership supplies an initial POS class fact with its membership as score. Both class facts are present for every entity.

The near membership exceeds every normal report degree, whose maximum is at most \(152/153\). Thus the near C derivation scores the input report degree. The opposite derivation scores the minimum of the far membership and that report degree.

### Wrong class facts

Let \(F\sim\operatorname{Binomial}(4,1/4)\) count flipped groups.

| Quantity | A, admitted facts | B, initial facts |
|---|---:|---:|
| Class facts | 16 | 32 |
| Wrong class facts | \(4F\) | 16 |
| Expected wrong class facts | 4 | 16 |
| Expected wrong share | 0.25 | 0.50 |
| Standard deviation of wrong count | \(\sqrt{12}\) | 0 |
| Expected wrong facts in active groups | \(g\) | \(4g\) |

In B the wrong facts consist of \(4F\) near facts and \(16-4F\) far facts.

Each active entity supplies class premises on 14 C topics. A flip changes the selected class in A and can change conflicts and implication counts. In B it exchanges which class supplies the near and weak derivations. It preserves both inferred signs, the conflict and the D statement's correctness, while potentially changing OR and D scores.

Never regenerate a world because of a failed fit.

## 2.7 Expected conflicts and singly supplied reports

A direct contradiction can occur only in E.

A C arrangement conflicts precisely when the inferred head differs from the reported head. This occurs with probability

\[
q_c=(1-p_f)\overline q+p_f(1-\overline q)
=0.42625.
\]

An R arrangement conflicts precisely when an odd number of its three reports are wrong. Its probability is

\[
q_r=3b_{100}+b_3=0.423.
\]

In C, removing either report from a conflicted arrangement eliminates its unique conflict.

In R, removing any of its three reports eliminates its unique conflict.

No other rule can restore these particular conflicting signs.

| Quantity | Formula | Default expectation |
|---|---:|---:|
| Directly conflicted atoms | \(J\overline q\) | 19.740 |
| Conflicts through class rules | \(56gq_c\) | 71.610 |
| Conflicts through report rules | \(168q_r\) | 71.064 |
| All conflicts appearing only through rules | \(56gq_c+168q_r\) | 142.674 |
| All conflict atoms | \(J\overline q+56gq_c+168q_r\) | 162.414 |
| Singly supplied reports | \(U+2J\overline q\) | 895.480 |
| Fraction singly supplied | \((U+2J\overline q)/N_{\rm rep}\) | 0.925083 |
| Implicated reports without rules | \(2J\overline q\) | 39.480 |
| Reports newly implicated through rules | \(112gq_c+504q_r\) | 356.412 |
| Implicated reports with rules | Sum of preceding two counts | 395.892 |

The equality between the expected D count and the expected number of additional conflict atoms follows from the single reported head and single inferred sign in each inference arrangement.

## 2.8 Eligibility

In these worlds D contains only inferred statements opposite to a reported sign.

Consequently,

- every correct D statement has a wrong corresponding OR statement;
- every wrong D statement has a correct corresponding OR statement.

A mixed D therefore guarantees a mixed OR.

The eligibility condition reduces exactly to

\[
E_B=\{\text{at least one correct and one wrong statement in D}\}.
\]

Arrangement E cannot enter D. It cannot affect the eligibility condition, even indirectly.

The C and R reporting schedules contain the same complete collection of source-role assignments in every world. The report-error indexing in section 3 attaches correctness trials to these assignments before they are placed on entity pairs.

With a usable B fit, every C topic contributes the opposite of its head report to D. Its correctness depends only on the head error.

Every R topic contributes to D exactly when the parity of its two input errors differs from its head error. Its D statement is correct precisely when that input parity is zero.

Let \(N_C^+,N_C^-\) count erroneous and correct C head reports respectively. Let \(N_R^+,N_R^-\) count correct and wrong R contributions computed by the parity test.

Then

\[
E_B=
\{N_C^++N_R^+>0\}
\cap
\{N_C^-+N_R^->0\}.
\]

Indeed, these inequalities are necessary for mixed D. They are sufficient because the corresponding opposite OR statements guarantee mixed OR.

Eligibility therefore depends only on the named reliability vector and the indexed B correctness trials for C heads and R reports. It is independent of C input errors, feature flips, incidental structure choices, relation truth bits and true class assignments in the sense established in section 7.9.

A conservative bound on ineligibility can be obtained from R alone. Conditional on the reliability vector, its 168 arrangements use independent report errors.

For a specified head reporter \(k\), the probability of a correct D statement is at least

\[
(1-r_k)0.58^2.
\]

For a wrong D statement, use the two possibilities with exactly one wrong input. The relevant source roles are balanced over the complete schedule.

Using \(1-x\leq e^{-x}\) and the maximum possible mean reliability of 0.795 gives

\[
P(\text{no correct D statement from R}\mid r)
\leq \exp[-168(0.205)(0.58)^2],
\]

\[
P(\text{no wrong D statement from R}\mid r)
\leq \exp[-168(2)(0.205)(0.58)^2].
\]

Their sum is less than \(10^{-5}\).

This bound concerns eligibility alone. The study must implement the exact eligibility check regardless of the bound.

## 2.9 Quantities requiring measurement

The following quantities have no numerical prediction in this specification.

- The fraction of equal-degree source pairs.
- The number of source-pair orders changed by the rules.
- The number of strict reversals.
- The distribution of implication counts among sources and worlds.
- The empirical distribution of class-dependent changes in reported statement scores.
- Runtime, memory consumption and actual class-fit behavior under the existing implementation.
- The sampling variation of the study statistics.

The study criteria and their contrasts remain outside generator calibration.

# 3. Algorithm

## 3.1 Names, representation and serialization

Use the following names.

- Entities `e00` through `e15`.
- Sources `s0` through `s7`.
- Classes `c0`, `c1`.
- Relations `r0` through `r4`.
- Polarities `POS`, `NEG`.

All internal indices are integers. Compare identifiers by numeric index.

The canonical entity-pair list is

```text
[(x,y) for x in 0..15 for y in 0..15 if x != y]
```

Entity group \(b\) consists of indices \(4b,\ldots,4b+3\).

Feature identifiers are `F000` through `F127`. Report identifiers are `R0000`, `R0001`, and so on in final report order.

Use the coordinate, reliability and canonical table serialization conventions as draft 1, section 3.1, beginning with “Use integer truth values”.

For additional audit tables, represent arrangement names as `C`, `R`, `E`, integers in unsigned decimal without leading zeros, and absent fields as `-`. Use the same tab-separated UTF-8 convention.

The true-atom table uses predicate-family order, classes first, followed by numeric predicate and numeric argument order.

## 3.2 Random streams

Use the SHAKE256 stream construction of draft 1, section 3.2, with the following complete replacements for the version label, namespace convention and stream list.

The version label is `WORLD-SPEC-2`.

The exact stream input is

```text
ASCII("WORLD-SPEC-2")
byte(0)
16-byte unsigned big-endian pair seed
byte(0)
ASCII(namespace)
byte(0)
ASCII(stream_name)
```

The namespaces are `study`, `calibration`, `gate` and `diagnostic`.

For calibration prefix every stream name with `G03-J56/`, substituting two-digit zero-padded decimal values of the candidate \(g,J\).

For gate generation prefix every stream name with the mode name followed by `/`, using `N1`, `N3`, `N5` or `B1`.

For diagnostic tests use the test identifier followed by `/` as a prefix.

Ordinary study streams have no prefix.

With `W` replaced by `A` or `B`, use exactly these stream names.

| Stream | Purpose |
|---|---|
| `pair/reliability-values` | Reliability jitters |
| `pair/reliability-assignment` | Assignment to source names |
| `pair/mixture` | N5 branch |
| `W/structure/class-topics` | C topic selection |
| `W/structure/class-assignments` | C source-role placement |
| `W/structure/relation-topics` | R and E topic selection |
| `W/structure/relation-assignments` | R source-role placement |
| `W/structure/orientations` | R input orientations |
| `W/structure/extra-sources` | E anonymous coverage slots |
| `W/structure/extra-topics` | E multiplicity placement |
| `W/structure/row-order` | Final report-row permutation |
| `W/truth/classes` | True class allocation |
| `W/truth/relations` | Three base bits per entity pair |
| `W/features/flips` | Four group flip bits |
| `W/features/noise` | Permutation of feature residuals |
| `W/errors/core/s0` through `W/errors/core/s7` | Canonically indexed C and R report errors |
| `W/errors/extra/s0` through `W/errors/extra/s7` | E report errors |

All streams begin at byte position zero. Their cursors are independent.

Use the intervention interface and the ideal-random-stream convention as draft 1, section 3.2.

### Uniform integers and shuffling

As draft 1, section 3.2, “Uniform integers and shuffling”, including the 64-attempt bound and fatal error handling.

## 3.3 External pair creation

`DrawReliabilities(seed)` is as draft 1, section 3.3.

```text
GenerateNormalPair(seed, locked_configuration):
    require locked_configuration has version WORLD-SPEC-2
    require locked_configuration has mode NORMAL

    (g,J) = locked_configuration.parameters
    require g in [2,3,4]
    require J in [40,56,72]

    R = DrawReliabilities(seed)

    A = GenerateWorld(seed, "A", g, J, R)
    B = GenerateWorld(seed, "B", g, J, R)

    return (A, B, R)
```

The study seed schedule is as draft 1, section 3.3, final paragraph.

## 3.4 Report structure

The normal structure builder receives no truth, reliability, class, feature or content argument.

First define a canonical report key. These keys remain private.

For C, the two reports on a source-role assignment \((b,i,j)\) have keys

```text
(C,b,i,j,0)
(C,b,i,j,1)
```

where source \(i\) is the `r0` reporter and source \(j\) is the `r1` reporter.

For R, let \(i<j\) be the two input sources and \(k\) the head source. The keys are

```text
(R,k,i,j,0)
(R,k,i,j,1)
(R,k,i,j,2)
```

The last index identifies reporter \(i,j,k\), respectively, independently of input-predicate orientation.

Order keys lexicographically with C before R.

### C arrangements

```text
BuildC(seed, W, g):
    topic_rng = stream(W + "/structure/class-topics")
    assignment_rng = stream(W + "/structure/class-assignments")

    rows = []
    blocks = []

    for b in 0..g-1:
        topics = []

        for x in 4*b..4*b+3:
            ys = [y for y in 0..15 if y != x]
            ys = Shuffle(topic_rng, ys)

            for t in 0..13:
                append (x,ys[t]) to topics

        assignments = [(i,j) for i in 0..7
                             for j in 0..7 if i != j]

        assignments = Shuffle(assignment_rng, assignments)

        for t in 0..55:
            (x,y) = topics[t]
            (i,j) = assignments[t]

            append (i,r0(x,y),(C,b,i,j,0)) to rows
            append (j,r1(x,y),(C,b,i,j,1)) to rows

            append (C,b,x,y,i,j) to blocks

    return (rows,blocks)
```

The omitted second arguments vary independently for each first argument.

### R arrangements

```text
BuildR(seed, W):
    topic_rng = stream(W + "/structure/relation-topics")
    assignment_rng = stream(W + "/structure/relation-assignments")
    orientation_rng = stream(W + "/structure/orientations")

    topics = Shuffle(topic_rng, CanonicalEntityPairs())

    relation_topics = topics[0:168]
    extra_topics = topics[168:240]

    assignments = []

    for k in 0..7:
        for i in 0..7:
            for j in i+1..7:
                if i != k and j != k:
                    append (k,i,j) to assignments

    assignments = Shuffle(assignment_rng, assignments)

    rows = []
    blocks = []

    for t in 0..167:
        (x,y) = relation_topics[t]
        (k,i,j) = assignments[t]

        bit = Bit(orientation_rng)
        pi = 2 + bit
        pj = 3 - bit

        append (i,r[pi](x,y),(R,k,i,j,0)) to rows
        append (j,r[pj](x,y),(R,k,i,j,1)) to rows
        append (k,r4(x,y),(R,k,i,j,2)) to rows

        append (R,x,y,k,i,j,bit) to blocks

    return (rows,blocks,extra_topics)
```

Use zero-based, half-open array slices throughout.

### E arrangements

The following procedure realizes the exact unequal count distribution.

```text
BuildE(seed, W, J, extra_topics):
    source_rng = stream(W + "/structure/extra-sources")
    topic_rng = stream(W + "/structure/extra-topics")

    names = Shuffle(source_rng, [0,1,2,3,4,5,6,7])
    topics = Shuffle(topic_rng, extra_topics)

    Q = 72 + J
    L = Q / 2
    offsets = [-14,-10,-6,-2,2,6,10,14]

    sequence = []

    for i in 0..7:
        count = Q / 8 + offsets[i]
        append count copies of names[i] to sequence

    rows = []
    blocks = []
    next_topic = 0

    for t in 0..L-1:
        a = sequence[t]
        b = sequence[t+L]

        if t < J:
            (x,y) = topics[next_topic]
            next_topic += 1

            append (a,r2(x,y),EXTRA) to rows
            append (b,r2(x,y),EXTRA) to rows

            append (E,x,y,a,b) to blocks

        else:
            (x,y) = topics[next_topic]
            next_topic += 1

            append (a,r2(x,y),EXTRA) to rows
            append (E,x,y,a,-) to blocks

            (x,y) = topics[next_topic]
            next_topic += 1

            append (b,r2(x,y),EXTRA) to rows
            append (E,x,y,b,-) to blocks

    assert next_topic == 72

    return (rows,blocks)
```

Each source occupies one contiguous interval of `sequence`. Its interval length is at most 32, while \(L\geq56\). Two entries separated by \(L\) therefore cannot belong to the same source.

There are exactly \(J\) two-reporter atoms and

\[
2(L-J)=72-J
\]

one-reporter atoms.

Every entry of the sequence is used exactly once.

### Final assembly of structure

```text
BuildStructure(seed, W, g, J):
    (c_rows,c_blocks) = BuildC(seed,W,g)
    (r_rows,r_blocks,extra_topics) = BuildR(seed,W)
    (e_rows,e_blocks) = BuildE(seed,W,J,extra_topics)

    rows = concatenate(c_rows,r_rows,e_rows)
    blocks = concatenate(c_blocks,r_blocks,e_blocks)

    rows = Shuffle(stream(W + "/structure/row-order"), rows)

    for t in 0..length(rows)-1:
        rows[t].id = "R" + decimal_zero_padded(t,4)

    return (rows,blocks)
```

The entire reporting structure is now complete.

Do not sort the public report table again.

## 3.5 Truth generation

Use \(c(x)=0\) for membership of `c0` and \(c(x)=1\) for membership of `c1`.

```text
BuildTruth(seed, W):
    class_rng = stream(W + "/truth/classes")
    relation_rng = stream(W + "/truth/relations")

    truth = empty map

    for b in 0..3:
        group = [4*b,4*b+1,4*b+2,4*b+3]
        group = Shuffle(class_rng, group)

        for t in 0..3:
            x = group[t]
            class_of[x] = 0 if t < 2 else 1

    for x in 0..15:
        truth[c0(x)] = integer(class_of[x] == 0)
        truth[c1(x)] = integer(class_of[x] == 1)

    for (x,y) in CanonicalEntityPairs():
        a = Bit(relation_rng)
        b = Bit(relation_rng)
        d = Bit(relation_rng)

        truth[r0(x,y)] = a
        truth[r1(x,y)] = a XOR class_of[x]
        truth[r2(x,y)] = b
        truth[r3(x,y)] = d
        truth[r4(x,y)] = b XOR d

    return (truth,class_of)
```

Generate all 720 independent relation bits regardless of the report structure.

## 3.6 Features

```text
BuildFeatures(seed, W, class_of):
    flip_rng = stream(W + "/features/flips")
    noise_rng = stream(W + "/features/noise")

    for b in 0..3:
        flip[b] = integer(UniformBelow(flip_rng,4) == 0)

    rows = []

    for x in 0..15:
        b = floor(x/4)
        observed = class_of[x] XOR flip[b]
        center = -2 if observed == 0 else 2

        offsets = [0,0,0,0,0,0,-0.50,0.50]
        offsets = Shuffle(noise_rng, offsets)

        for t in 0..7:
            id = "F" + decimal_zero_padded(8*x+t,3)

            append feature_row(
                id=id,
                entity=x,
                vector=[center+offsets[t]]
            ) to rows

    return (rows,[[-2],[2]],0.25,flip)
```

The flip array is private audit data.

Use integer quarter-units for all generated coordinates until serialization.

## 3.7 Report content

The indexed error construction is important. If correctness trials were consumed solely in final row order, the simple eligibility proof would require an additional integration over the random row permutation.

The following implementation avoids that complication.

```text
FillReports(seed, W, rows, truth, R):
    core_trial = empty map

    for s in 0..7:
        rng = stream(W + "/errors/core/s" + decimal(s))

        keys = [row.key for row in rows
                if row.source == s and row.key != EXTRA]

        keys = sort_lexicographically(keys)

        for key in keys:
            core_trial[key] = UniformBelow(rng,1000)

        extra_rng[s] =
            stream(W + "/errors/extra/s" + decimal(s))

    reports = []

    for row in rows, in existing order:
        s = row.source

        if row.key == EXTRA:
            v = UniformBelow(extra_rng[s],1000)
        else:
            v = core_trial[row.key]

        correct = (v < R[s])

        asserted = truth[row.atom]

        if not correct:
            asserted = 1 - asserted

        sign = POS if asserted == 1 else NEG

        append (row.id,s,row.atom,sign) to reports

    return reports
```

For fixed \(g\), every source's sorted core-key list is identical across all realizations of the structure.

The orientation of the two R inputs cannot change the meaning of the corresponding correctness combination because XOR is commutative.

The E error streams are separate so changing \(J\) or E coverage cannot shift any core trial.

## 3.8 World assembly and isolation

```text
GenerateWorld(seed, W, g, J, R):
    (structure,blocks) = BuildStructure(seed,W,g,J)

    (truth,class_of) = BuildTruth(seed,W)

    (features,prototypes,sigma,flips) =
        BuildFeatures(seed,W,class_of)

    reports = FillReports(seed,W,structure,truth,R)

    true_atoms = sorted list of atoms with truth value 1

    system_input = (
        features,
        prototypes,
        sigma,
        reports,
        FixedRules()
    )

    scoring_data = (true_atoms,R)

    audit_data = (
        structure,
        blocks,
        flips,
        generator_version,
        configuration,
        mode
    )

    return (system_input,scoring_data,audit_data)
```

Keep the structure keys, inferred arrangement assignments, flips, scoring data and random seeds outside the estimator and scorer interfaces.

The class fitter belongs to the supplied system. No generator decision depends on its output.

## 3.9 Eligibility, scoring and ties

Apply the eligibility check to the actual B closure and its scoring truth.

Every proposed pair receives exactly one ledger entry. An ineligible pair is omitted without replacement.

For the implication estimator use exact rational degrees and cross-multiplication.

For class memberships, max-min operations and statement scores use the system's fixed numerical implementation. For reproducibility of the reference implementation use IEEE 754 binary64, round-to-nearest ties-to-even, fixed summation order and no reassociation of floating-point sums.

Initialize the PCM centers at the prototypes. Use bandwidth \(2\sigma^2\) and update all centers simultaneously by squared-membership weighted means as in section 2.6.

Stop at the first iteration for which the largest absolute center displacement is strictly below \(10^{-6}\). Permit at most 1,000 updates. Log a nonconvergent fit and treat it as unusable under the same no-class-evidence convention as a collapsed fit.

For a usable fit apply \(u\geq0.7\) in A and \(u>0\) in B. Preserve the actual membership scores in B.

Use these tie conventions:

- \(\operatorname{sign}(0)=0\).
- Equal AUC scores receive half credit.
- No random tie breaking.
- A polarity-specific OR AUC with either correctness class absent is recorded as undefined. It does not change pair eligibility.

# 4. The rules

## 4.1 Exact templates

Use these eight rules in the indicated order.

```text
1  POS r1(X,Y) <- POS c0(X), POS r0(X,Y)
2  NEG r1(X,Y) <- POS c0(X), NEG r0(X,Y)
3  NEG r1(X,Y) <- POS c1(X), POS r0(X,Y)
4  POS r1(X,Y) <- POS c1(X), NEG r0(X,Y)

5  NEG r4(X,Y) <- NEG r2(X,Y), NEG r3(X,Y)
6  POS r4(X,Y) <- NEG r2(X,Y), POS r3(X,Y)
7  POS r4(X,Y) <- POS r2(X,Y), NEG r3(X,Y)
8  NEG r4(X,Y) <- POS r2(X,Y), POS r3(X,Y)
```

All variables range over the 16 entities, with \(X\ne Y\) for relation atoms.

Every head variable occurs in the body. Every NEG premise requires the corresponding NEG fact.

There are eight templates and \(8\cdot240=1,920\) legal ground instances.

There are no implicit converse rules, contrapositives, constraints or empty-body rules.

All eight templates have two premises. Four use class evidence.

## 4.2 Validity by construction

For each ordered entity pair, let \(A,B,D\) be its independent fair base bits. Let \(C\) denote the true class bit of the first entity.

The generator sets

\[
r_0=A,\qquad r_1=A\oplus C,
\]

\[
r_2=B,\qquad r_3=D,\qquad r_4=B\oplus D.
\]

For rules 1–4, the classical truth table is

| True class | `r0` | `r1` |
|---|---:|---:|
| `c0` | 0 | 0 |
| `c0` | 1 | 1 |
| `c1` | 0 | 1 |
| `c1` | 1 | 0 |

For rules 5–8 it is

| `r2` | `r3` | `r4` |
|---:|---:|---:|
| 0 | 0 | 0 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

Every row is represented by one signed rule.

If all premises of a ground rule are correct, the corresponding truth-table row fixes the correct head sign. This proves validity under the signed interpretation.

Reading NEG classically as falsity yields the same truth tables and proves classical closure.

The proof holds for all groundings, including unreported ones.

Every computed relation has marginal truth probability \(1/2\). XOR with a fixed bit preserves a fair bit, and XOR of two independent fair bits is fair. This establishes the prevalence claim in section 2.3, conditional even on the complete true class allocation.

## 4.3 Closure

Neither `r1` nor `r4` occurs in a rule body.

One forward application of all applicable ground rules therefore computes the complete closure.

In A exactly one of rules 1–4 fires per C arrangement with usable class evidence. A conflict occurs precisely when the inferred sign opposes the head report.

In B exactly two of rules 1–4 fire per C arrangement with usable class evidence. They derive opposite signs. The matching sign belongs to OR and the opposite sign belongs to D. Every C arrangement therefore creates a conflict.

Writing \(d_h,d_i\) for the head and input degrees and \(w=\min(u_{\rm far},d_i)\), the B scores are

| Near derivation | OR score | D score |
|---|---:|---:|
| Agrees with head report | \(\max(d_h,d_i)\) | \(w\) |
| Opposes head report | \(\max(d_h,w)\) | \(d_i\) |

Without usable class evidence neither world fires rules 1–4.

In both worlds exactly one of rules 5–8 fires per R arrangement. Agreement can improve the reported score in B. Disagreement creates a conflict and supplies a D statement in B.

In E the absence of `r3` prevents inference.

## 4.4 Implication oracle

For an independent implementation check, write \(e_u=1\) when report \(u\) is wrong.

These error indicators are used only in generator verification.

For a C arrangement with flip \(f\), input error \(e_I\) and head error \(e_H\), the conflict indicator is

\[
z_C=f\oplus e_I\oplus e_H.
\]

For an R arrangement with two input errors and a head error,

\[
z_R=e_1\oplus e_2\oplus e_H.
\]

For an E atom with two reporters,

\[
z_E=e_1\oplus e_2.
\]

The same conflict indicators can be computed without truth by testing observed signs against the supplied rule tables.

| Arrangement | Conflict condition | Implicated reports |
|---|---|---:|
| C | \(z_C=1\) | Both |
| R | \(z_R=1\) | All three |
| E, two reports | \(z_E=1\) | Both |
| E, one report | Never | None |

For C and R each premise report is singly supplied. Removing a premise prevents the unique inference. Removing the head report eliminates its reported sign. Either operation eliminates the conflict.

For E with opposite signs, removing either report eliminates the conflict. With equal signs, neither report is singly supplied.

These arguments also prove that the rule-enabled estimator can implicate correct reports and can overlook wrong reports.

### The four truth and correctness cases

For a particular report define \(P\) to be the parity of the other errors relevant to its arrangement. Include the class flip in \(P\) for C.

For a two-reporter E atom, \(P\) is the other reporter's error indicator. A singly reported E atom is never implicated.

| Atom truth | Report sign | Report correctness | Implicated precisely when |
|---|---|---|---|
| True | POS | Correct | \(P=1\) |
| True | NEG | Wrong | \(P=0\) |
| False | NEG | Correct | \(P=1\) |
| False | POS | Wrong | \(P=0\) |

Thus when the other premises collectively have odd error parity, a correct report is exposed and a wrong report is protected.

For example, consider C with a wrong observed class and another correct report. The correct version of the report under examination produces a conflict. Changing just that report to an error removes the conflict.

The same effect occurs in R when exactly one of the other two reports is wrong.

Exposure depends on the state of the other evidence. Its interpretation is identical for both polarities.

# 5. Label-free information measures and calibration

## 5.1 Definitions

Use the definitions of \(F_0,F_1,C_0,C_1\) and measures M1, M2, M3, M4, M4a, M5, M6 and M6a as draft 1, section 5.1, replacing the reference to four rules with eight throughout.

The measures are summarized here for implementation review.

| Measure | Quantity |
|---|---|
| M1 | Mean number of distinct reporters over reported atoms |
| M2 | Fraction of report rows singly supplying their initial signed atom |
| M3 | Number of atoms initially in conflict |
| M4 | Number of conflict atoms appearing only after closure |
| M4a | Number of reports newly implicated through rules |
| M5 | Fraction of the 28 source pairs tied in full-rule degree |
| M6 | Number of pairwise degree-order signs changed by rules |
| M6a | Number of strict pairwise reversals |

### M7. Reach of class evidence

Compute a second closure from the same reports and the same eight rules, omitting all initial class facts.

Call its conflict set \(C_{\varnothing c}\).

Define

\[
M_7=|C_1\setminus C_{\varnothing c}|.
\]

This counts conflict atoms whose existence requires observed class evidence.

Record two supplementary measures.

\[
M_{7a}=
\#\{\text{reports implicated with classes but not without them}\},
\]

\[
M_{7b}=
\#\{\text{signed relation statements in full closure absent
from the class-free closure}\}.
\]

In this family, under the stated fit convention,

\[
M_{7a}=2M_7,\qquad M_{7b}=M_7.
\]

These identities are useful implementation checks.

All measures use only features, prototypes, sigma, reports, rules and estimator outputs. The calibration evaluator receives no scoring truth, reliability vector or private arrangement data.

## 5.2 Analytical audit identities

Let \(D_E\) be the observed number of directly disagreeing E atoms, \(D_C\) the number of observed C rule violations and \(D_R\) the number of observed R rule violations.

Then

\[
M_3=D_E,
\]

\[
M_4=D_C+D_R,
\]

\[
M_{4a}=2D_C+3D_R,
\]

\[
M_7=D_C.
\]

For the full estimator, the implication count of a source is the number of violated C and R arrangements containing that source, plus its direct disagreements in E.

The source's actual report count enters the degree denominator.

The equal-denominator and independent pair-disagreement polynomial calculations of draft 1 do not apply. In particular, R violations jointly involve three reporters, while class flips create correlated violations across many C arrangements.

Use exact observed degrees for M5 and M6.

## 5.3 Frozen grid

Evaluate precisely these nine candidates.

| \(g\) \ \(J\) | 40 | 56 | 72 |
|---|---|---|---|
| 2 | (2,40) | (2,56) | (2,72) |
| 3 | (3,40) | **(3,56)** | (3,72) |
| 4 | (4,40) | (4,56) | (4,72) |

For every candidate generate 256 normal A worlds with seeds \(0,\ldots,255\), using its calibration prefix.

Do not generate B for calibration. Do not apply an eligibility test.

Calculate each measure per world and then its arithmetic mean over the 256 worlds.

Store the per-world measures as well as the means.

## 5.4 Target ranges

All endpoints are inclusive.

| Measure | Permitted calibration mean | Reason |
|---|---:|---|
| M1 | 1.04–1.09 | Direct overlaps are present while most reported atoms retain a single reporter |
| M2 | 0.89–0.96 | Most reports can be examined individually, with a visible minority protected by duplicate support |
| M3 | 12–30 | Direct contradictions provide a measurable rule-free comparison |
| M4 | 110–180 | Logical conflicts are numerous enough to exercise removal behavior |
| M4a | 280–460 | Both two-report and three-report implication patterns contribute appreciably |
| M5 | 0–0.12 | Permit genuine ties while avoiding extensive loss of ordering resolution |
| M6 | 3–21 | Rules change a substantial subset of orders without requiring wholesale reversal |
| M6a | 1–19 | At least some changes involve strict reversals |
| M7 | 35–105 | Class evidence reaches a substantial number of conflict decisions |

The M5, M6 and M6a limits are design judgments. No empirical claim is made that the proposed grid meets them.

The ranges are intended to establish an observable reasoning task with genuine direct comparisons, individually removable reports, class-dependent inferences and changes in ordering.

The calibration procedure does not distinguish beneficial changes from harmful ones.

## 5.5 Deterministic selection

1. Reject a candidate if any of its nine calibration means falls outside its permitted interval.
2. Among the remaining candidates, minimize the following tuple in ascending lexicographic order.

\[
\left(
N_{\rm rep},
\left|\overline M_7-\frac{\overline M_4}{2}\right|,
|\overline M_3-20|,
g,
J
\right).
\]

3. Compare calibration means as exact rational numbers wherever computed from integer counts.
4. Lock the selected candidate for the normal study, N1, N3 and every applicable gate branch.
5. Store the generator version, complete parameter table, calibration stream convention, all grid results and decision tuple.

The first selection term implements the preference for the smallest adequate world. The second avoids unnecessarily favoring one of the two inference mechanisms when report totals coincide. The remaining terms make selection deterministic.

If no candidate qualifies, stop setup and publish all failed measures for every candidate. Any revision of the grid or target ranges requires a new written protocol before study outcomes are examined.

Neither an accuracy measurement nor a label, correctness trial, reliability value, C2, C4 or K result may enter selection.

The fixed flip probability, feature geometry and coverage offsets are design constants. They must not be adjusted after examining the study criteria.

# 6. Special settings and protection of normal runs

## 6.1 N1 — equally reliable sources

Replace the external reliability vector with

\[
R_s=775\qquad(s=0,\ldots,7).
\]

Keep the normal structure, unequal counts, class errors, truth construction, rules and report-error mechanism.

Each named source has the same reliability. Counts and logical roles have the same distribution under every source relabeling.

The eligibility mechanism treats source names symmetrically because each source occupies the complete balanced core schedule and receives an independently assigned E count.

Degrees learned in A can differ for many reasons. The gate must have no persistent named reliability distinction to discover.

## 6.2 N3 — structure-only estimator

Use the ordinary generator without changes.

Supply the alternative estimator only the public structure table, containing report ID, source and atom. It may inspect counts, overlaps, predicate roles and row order.

It must receive neither report polarity nor features, rule-derived information, scoring data, internal keys or random seeds.

An especially useful implementation is

\[
d_s=\frac{n_s}{n_s+1}.
\]

This produces eight distinct degrees in every normal world.

The independently permuted E coverage assignments in A and B prevent A's counts from carrying a persistent source characteristic. The entire A structure is independent of the named reliability vector and of B's eligibility event.

A second diagnostic estimator may rank names by their first appearance in the report table.

## 6.3 N5 — mixture with an estimator-invariant rule branch

Draw one fair bit from `pair/mixture`.

- For bit zero generate an ordinary N1 pair.
- For bit one draw ordinary differing reliabilities and use the gate-only theory below in both worlds.

The differing-reliability branch keeps the complete normal report structure, features, base truth and error generation.

Add a sixth relation `r5` to the gate-only vocabulary. Its truth is

\[
r_5(x,y)=r_4(x,y)
\]

for all ordered entity pairs.

Replace the eight normal rules by exactly these two valid rules:

```text
POS r5(X,Y) <- POS r4(X,Y)
NEG r5(X,Y) <- NEG r4(X,Y)
```

No report mentions `r5`.

Every reported `r4` atom has exactly one reporter. Therefore the rules derive exactly one sign of each reached `r5` atom.

The rules create no conflict atoms. They cannot give an alternative proof of any initially reported sign.

For every deletion of every report, the conflict set remains exactly the direct-conflict set for the remaining reports.

Hence the implication indicator of every report and the degree of every source are identical with and without the rules, in every world of this branch.

D contains 168 translations of the `r4` reports, so the branch supports the ordinary eligibility check. Eligibility reduces to mixed correctness among the 168 head reports. Each named source supplies exactly 21 of them.

This branch has 1,472 vocabulary atoms.

The two mixture branches have identical public report-structure distributions. The branch is determined by whether the reliability vector is constant. Conditioning on that vector therefore determines the theory and preserves conditional independence between A and B.

The classification of the N1 branch as a null and the estimator identity in the other branch are separate gate checks.

## 6.4 B1 — deliberately broken count leakage

Name the switch exactly

```text
BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS
```

Use the ordinary differing reliability vector.

Make one change to `BuildE`. Replace its shuffled assignment of names to coverage slots by

```text
names = source names in ascending order of supplied reliability
```

The strata are disjoint, so this order is unique.

Keep every other generation step unchanged, including independent topic assignments and report errors in A and B.

A source of ascending reliability rank \(h\) receives

\[
n_h=14g+63+\frac{72+J}{8}+\delta_h
\]

reports.

The default count sequence is

\[
107,\ 111,\ 115,\ 119,\ 123,\ 127,\ 131,\ 135.
\]

Its ordering is now the reliability ordering in both worlds.

The count-only estimator

\[
d_s=\frac{n_s}{n_s+1}
\]

recovers that complete ordering without reading any polarity.

This is the intended positive leakage control. Its study result must still be measured with the specified gate procedure.

B1 violates the normal structure-independence contract deliberately. Its mode name and provenance must remain visible in every output.

## 6.5 P1 — unchanged first-draft generator

Preserve draft 1 as a separate generator implementation with its original defaults and original `WORLD-SPEC-1` stream domain.

Use its original:

- vocabulary and entity count;
- truth and class-feature construction;
- balanced two-reporter schedule;
- four rules;
- report-content and eligibility procedures;
- generator tests and disagreement-count oracle.

Do not substitute any draft 2 component affecting generated data.

The P1 gate selects that generator through an explicit versioned entry point. Its gate manifest records the first-draft configuration, version and output provenance.

Keep a version-specific collection of canonical regression fixtures. A change to the new generator must leave those fixtures byte-identical.

P1 retains its original role as an implementation check.

## 6.6 Protection of the normal path

Implement separate entry points.

```text
GenerateNormalPairV2(...)
GenerateGateN1PairV2(...)
GenerateGateN3PairV2(...)
GenerateGateN5PairV2(...)
GenerateBrokenB1PairV2(...)
GenerateGateP1PairV1(...)
```

The normal constructor accepts only a pair seed and a locked normal configuration.

Its structure builder has no reliability argument. Its vocabulary and rules are fixed independently of every gate module.

Before admitting any normal pair to the study, independently verify:

- Generator version `WORLD-SPEC-2`.
- Mode `NORMAL`.
- Locked configuration.
- Exactly five relation predicates and the eight specified rules.
- The complete C and R role schedules.
- The normal E count multiset.
- The independent structural replay from the normal structure streams.
- Absence of any gate-specific vocabulary or setting.

The structural replay is essential. B1 has the same count multiset as a normal world.

A study driver must reject gate provenance even if the public data happen to satisfy all normal shape checks.

# 7. Contract and additional conditions

## 7.1 External reliability vector

**Construction.** Section 3.3 draws one vector externally and supplies it unchanged to both world constructors. Section 3.7 uses the exact threshold \(v<R_s\) for both polarities.

The vector distribution, assignment and threshold implement the required reliability semantics.

**Tests.** As draft 1, section 7.1, including the 8,192-seed source-stratum assignment test and threshold interventions.

## 7.2 Independence of the whole structure

Let \(U_S\) contain all structure streams, \(U_T\) the truth streams, \(U_F\) the feature streams and \(U_E\) all error streams.

For fixed design parameters the complete public and private reporting structure is

\[
\mathcal S=f(U_S,g,J).
\]

The named streams give

\[
U_S\perp(R,U_T,U_F,U_E).
\]

Consequently,

\[
\mathcal S\perp(R,U_T,U_F,U_E).
\]

This argument covers the entire joint arrangement, including counts, overlaps, roles, predicate orientations, row ordering and identifiers.

It does not require joint independence from the resulting report polarities. The accepted clarification in the owner's brief applies.

**Tests.** For 1,024 normal pair seeds, preserve all structure streams and separately override:

1. Every base relation bit.
2. All computed relation truth values with zero.
3. All computed relation truth values with one.
4. The true class assignments.
5. The feature flip bits and feature residual order.
6. The named reliability vector, including a reversed assignment and an equal vector.
7. All core and E correctness tapes.

Require byte-identical report structures, keys, blocks, multiplicity vectors, counts, overlaps, roles and row order.

Instrument `BuildStructure` to fail immediately on an attempted access to any forbidden stream or data field.

## 7.3 Exchangeability and fresh B structure

The C schedule contains every ordered distinct source pair once per active group. A uniform permutation assigns these pairs to topics.

The R schedule contains every possible head reporter with every unordered pair of other reporters. Its uniform assignment permutation and independent orientation bits preserve source-label symmetry.

The E schedule assigns its eight unequal anonymous coverage slots by a uniform permutation.

The final report permutation preserves this symmetry.

Thus applying any permutation to all source names gives the same distribution of the complete reporting structure.

Moreover, because the independent external reliability assignment is uniform, the conditional distribution of the named reliability vector given the entire realized structure remains exchangeable.

This is the relevant interpretation of conditional exchangeability with unequal counts. The realized count vector itself is known once the structure has been observed.

**Tests.**

- Exhaustively enumerate all 40,320 E slot permutations for one fixed schedule. Every named source must occupy every slot 5,040 times.
- Verify exactly seven input and seven head appearances per source per C group.
- Verify exactly 21 head and 42 input appearances per source in R.
- Enumerate all source relabelings of the canonical C and R assignment sets and verify set equality after relabeling.
- Override every A structure stream in turn and require unchanged B structure, then reverse the intervention.
- Verify that A and B never request the same world-specific stream name.

## 7.4 Only reliabilities are shared

| Quantity | Status | Reason |
|---|---|---|
| Source names | Fixed | Required for degree transfer |
| Named reliability vector | Shared random quantity | Intended persistent source characteristic |
| Entity names and count | Fixed | Vocabulary contains no sampled entity state |
| Entity group boundaries | Fixed | Determine the measurement and scheduling design |
| Class names and count | Fixed | Their memberships are redrawn |
| Relation predicates | Fixed | Their truth values are redrawn |
| Rules | Fixed | Define the logical problem in both worlds |
| Prototypes and sigma | Fixed | Define the measurement process |
| Base relation bits | Fresh | Independent truth streams |
| Computed relation truths | Fresh | Functions of fresh base bits and classes |
| True class allocations | Fresh | Separate shuffled allocations |
| Group measurement flips | Fresh | Independent feature streams |
| Feature residual order | Fresh | Independent permutations |
| C, R and E topic assignments | Fresh | Independent structure streams |
| Unequal named coverage | Fresh | Independent coverage-slot assignment |
| Report order | Fresh | Independent final permutation |
| Report errors | Fresh | Independent per-world error streams |
| Derived statements | Recomputed | No inference result transfers between worlds |

Some structural totals and source-role frequencies are fixed by design. They carry no sampled information about which named source received which reliability.

For a normal pair,

\[
P(A,B\mid R)=P(A\mid R)P(B\mid R).
\]

The proof follows because the two world constructors are deterministic functions of their respective disjoint world streams, fixed design constants and the shared vector.

**Tests.** Instrument every stream request. For each world-specific A stream, replace its input independently and require byte-identical B output. Repeat in the opposite direction.

Check that no world constructor accepts generated data from the other world.

## 7.5 Independent report errors

Conditional on the supplied reliability vector, each canonical C and R key has an independent uniform correctness trial, and each E row has an independent uniform trial from a separate stream.

Every report uses exactly one trial. No report content participates in generating another report.

Shared atom truth can correlate reported polarities. Shared group flips can correlate conflicts. Neither mechanism correlates the independent report errors conditional on reliability.

**Tests.**

- Assert uniqueness of all core keys.
- Assert exactly one consumed trial per report.
- Override one core trial across its threshold. Exactly its associated report polarity must change.
- Override one source's E stream. Only that source's E report polarities may change.
- Override the final row permutation. The mapping of core keys to their correctness trials must remain identical.

For a statistical diagnostic generate 4,096 worlds with fixed injected reliabilities. Apply two-sided Fisher exact tests to disjoint adjacent correctness pairs within each source and to matched reports between each source pair.

Use the eight within-source tests and 28 between-source tests. Apply Holm correction at familywise level 0.01.

These are generator verification tests. Their labels cannot enter calibration.

## 7.6 Positive, unequal report counts

Every source appears in \(14g\) C reports and 63 R reports before E is constructed.

The minimum core count is 91.

The E procedure allocates the prescribed nonnegative offsets exactly. In the smallest grid configuration the minimum E count is zero, which still leaves every source with its complete core coverage.

All eight total counts are different.

The random permutation of coverage slots is independent of reliability, truth and content inputs.

**Tests.**

For every generated world recompute counts from the final serialized reports and require

\[
\operatorname{sort}(n_s)=
\left[
14g+63+\frac{72+J}{8}+\delta_i
\right]_{i=0}^7.
\]

Require the exact separate C, R and E counts and verify that no atom receives two reports from the same source.

There is no coverage rejection.

## 7.7 Independence of reporter multiplicity and truth

For any particular relation atom \(a\), its multiplicity

\[
m_a\in\{0,1,2\}
\]

is determined exclusively by structure.

Its truth is determined by the independent base bits and class allocation.

Every predicate has marginal truth probability \(1/2\), including the two computed relations.

Therefore for every multiplicity value in the support of the predicate,

\[
P(T_a=1\mid m_a=k)=1/2.
\]

The result also holds when aggregating across relation predicates, since each has the same marginal prevalence.

It includes zero-report atoms.

### Deterministic test

For all nine grid points and 128 normal seeds per grid point:

1. Generate and serialize the full structure.
2. Compute the multiplicity vector over all 1,200 relation atoms.
3. Repeat generation with every base bit flipped.
4. Repeat with every supplied relation truth set to zero.
5. Repeat with every supplied relation truth set to one.
6. Repeat with a truth intervention marking precisely the currently reported atoms true.
7. Repeat with the complementary intervention.
8. Repeat with classes exchanged and feature flips reversed.

For every intervention require byte-identical structures and complete multiplicity vectors.

The artificial truth-table interventions may violate the theory. They are dependency tests performed on the structure constructor, outside ordinary world generation.

### Statistical test

Use 4,096 independent worlds at the locked configuration in the diagnostic namespace.

For each of the five predicates separately collect the multiplicity and truth of all 240 ordered entity pairs in every world.

This gives

\[
4,096\cdot240=983,040
\]

observations per predicate.

Build the following table for every predicate.

| Number of reporters | False | True |
|---|---:|---:|
| 0 | \(n_{00}\) | \(n_{01}\) |
| 1 | \(n_{10}\) | \(n_{11}\) |
| 2 | \(n_{20}\) | \(n_{21}\) |

Remove rows with structurally zero total.

For a table with \(k\) remaining rows, use Pearson's independence statistic with \(k-1\) degrees of freedom. Flag a predicate if its upper-tail probability is at most 0.002.

The Bonferroni familywise nominal size over five predicates is at most 0.01.

Within each individual predicate, the 240 truth bits are independent and fair conditional on the structure and the class assignment. For `r1` this follows from its independent `r0` bits even though class membership is shared across topics.

The five tables need not be independent of one another.

For exact testing, condition on the row totals and total true count, calculate the multivariate hypergeometric distribution of true counts, and use the Pearson statistic for tail ordering.

Record the observed truth share for each supported multiplicity, including zero.

## 7.8 Rule validity

The truth construction and truth tables of section 4 prove validity for the complete vocabulary.

The true atom set satisfies every applicable positive conclusion. Correct negative premises and conclusions are evaluated using the complement of the true set.

**Tests.** For every generated world:

1. Enumerate all 1,920 ground instances.
2. Evaluate the correctness of both premises and the conclusion.
3. Require that every pair of correct premises has a correct conclusion.
4. Construct the complete set containing exactly the correct sign of every atom.
5. Close this set under the rules.
6. Require no incorrect signed fact and no conflict.
7. Repeat local closure tests for every row of both truth tables.

Also verify that the general closure implementation and the parity-based audit calculation give identical conflict sets and implication counts on ordinary worlds.

## 7.9 Rejection, eligibility and bounded attempts

The generator constructs each proposed world once.

There is no rejection for coverage, prevalence, class balance, feature quality, conflict counts, class fit, statement counts or estimated degrees.

Uniform integer generation has the independent 64-attempt bound inherited from draft 1. Failure terminates the run and preserves the failed seed and stream position.

### Selection proof

Let \(\mathcal S_A,\mathcal S_B\) denote the complete structures. Let \(V_B\) contain the canonical B correctness trials for C heads and all R reports.

With usable B class evidence, compute D membership and correctness as follows.

For C:

```text
in_D = true
D_correct = head_error
```

For R:

```text
inferred_error = first_input_error XOR second_input_error
in_D = (inferred_error != head_error)
D_correct = (inferred_error == 0)    # when in_D
```

These formulas determine correctness without determining the actual POS or NEG signs.

Every structure contains the same canonical C head assignments. Topic placement, C input correctness and class flips cannot change their D correctness counts. Every structure also contains the same R role assignments, and input parity is invariant under predicate orientation. E contributes nothing to D.

By section 2.8 there is consequently a deterministic function \(h\) such that

\[
E_B=h(R,V_B),
\]

where \(R\) denotes the named reliability vector.

The tuple \((R,V_B)\) is independent of both structures, both truth tables and the feature flips. In particular,

\[
P(E_B\mid\mathcal S_A,\mathcal S_B,T_A,T_B,R,F_B)
=P(E_B\mid R).
\]

Conditioning on eligibility preserves the joint independence of the normal structures from reliability, truth and content random inputs. Eligibility may reweight the reliability distribution identically across structures. Conditional independence of A and B given reliability survives selection.

The proof requires complete role schedules, canonical error indexing and both positive B memberships per entity. Groupwise constancy of flips is unnecessary for this selection argument.

A structure-independent complete absence of class evidence removes C contributions and leaves the R-only proof valid.

### Tests

Hold the named reliability vector fixed. Start each perturbation from all reports correct unless otherwise specified.

| B pattern | Correct D | Wrong D | Eligible |
|---|---:|---:|---|
| All reports correct | 0 | \(56g\) | No |
| All reports wrong | \(56g+168\) | 0 | No |
| One R head wrong | 1 | \(56g\) | Yes |
| One R input wrong | 0 | \(56g+1\) | No |
| Both R perturbations on distinct topics | 1 | \(56g+1\) | Yes |
| One C head wrong | 1 | \(56g-1\) | Yes |
| One C input wrong | 0 | \(56g\) | No |

Verify actual closure, D correctness and eligibility against these counts.

Repeat with changed topic placements, predicate orientations, E allocations, row orders, true classes, relation truth bits, C input errors and feature flips. Holding the canonical C head and R trials fixed must preserve D correctness counts and eligibility. Check scores separately against section 4.3.

Force exactly 64 consecutive rejected random words and require a fatal failure without seed substitution.

Verify that every proposed seed appears exactly once in the study ledger.

## 7.10 Reproducibility

All generator operations have fixed stream names, draw order, index conventions, integer arithmetic and serialization.

The versioned domain separates draft 2 from P1.

**Tests.** As draft 1, section 7.10, supplemented by:

- Compare the complete canonical core-key trial mapping across structural interventions.
- Verify independence of E and core error cursors.
- Verify that changing the candidate grid prefix changes no stream belonging to another grid point.
- Verify that generating a gate pair cannot alter any normal study output.
- Verify byte-identical P1 fixtures after every draft 2 change.

## 7.11 Additional condition 1 — rules combining evidence

All eight rules have two premises. Four require a class fact.

A group flip creates confident evidence for a false class. The expected wrong share among admitted A facts and among near B facts is one quarter. Exactly half of all initial B class facts are wrong.

Section 2.6 establishes fit usability. Section 4 identifies how class evidence affects inference and implication.

**Tests**

- Force one group flip with truth, structure and report trials fixed.
- In A verify four changed class selections and, for an active group, 56 reversed inferred signs. Check conflicts and implications against the local truth tables.
- In B verify unchanged class-fact membership in the initial fact set and exchanged near and far roles for four entities.
- For an active B group verify both inferred signs on all 56 targets, unchanged D membership and correctness, and exchange of the near and weak derivations.
- Verify OR and D scores against section 4.3, including max-min ties.
- Check convergence, center bounds and both worlds' class admission conventions.

## 7.12 Additional condition 2 — unequal counts

The distribution is specified exactly in section 2.2 and realized by `BuildE`.

Its randomness comes exclusively from the E coverage-slot permutation.

**Tests.** In addition to the count identities in section 7.6, perform a source-by-coverage-slot uniformity test over 8,192 diagnostic worlds. Use the same permutation-test procedure and significance level as the source-stratum test inherited from draft 1.

Cross-tabulate assigned reliability stratum and coverage slot. Test their independence by independently permuting the eight coverage assignments within each diagnostic world, using 9,999 reference replicates and a threshold of 0.001.

## 7.13 Additional condition 3 — criteria capable of failure

The implication table in section 4 covers both truth values and both correctness states.

Section 8 supplies hand-worked failures and full-schedule constructions showing that the signs in those examples are attainable without changing the generator.

**Tests.**

Use the examples as deterministic closure, removal, degree, ranking and permutation fixtures.

Verify that the complete generator accepts the full-schedule error interventions of section 8.4 without changing the specified structures or requiring regeneration.

## 7.14 Additional condition 4 — new proofs

The proofs in sections 4 and 7 establish the new truth construction, structure independence, exchangeability, report generation, coverage, overlap, selection and reproducibility directly.

The inherited parts concern unchanged primitives and procedures only.

The most important new regression test combines arbitrary structural interventions with fixed canonical core errors and flips. It protects the eligibility argument against seemingly harmless changes in row order or correctness-trial consumption.

# 8. How C2, C4 and K can fail

The examples below are small deterministic fixtures for the estimator and scorer. They use the exact rule templates, implication definition and degree formula.

Each fixture contains at most twelve reports across its displayed A and B worlds. Unmentioned ground facts are absent from the fixture's initial facts.

The fixtures omit the unused sources to keep the arithmetic visible. They are local examples and do not satisfy the complete normal coverage schedule in isolation. Section 8.4 supplies constructions within the full eight-source generator.

Use the following notation.

- \(+p\) denotes POS of predicate \(p\) on the indicated topic.
- \(-p\) denotes NEG.
- The predicate indices identify `r0` through `r4`.
- A topic letter denotes a different ordered entity pair.
- Class scores are taken above all displayed report degrees, as in the feature construction.
- Each displayed class fact is part of the initial fact set.
- No other rules apply.

## 8.1 C2 — recognition can fail

### Mechanism

A correct source can repeatedly participate in arrangements with wrong class observations or wrong partners. A second source can escape implication through an absence of challenging evidence or through errors that cancel other errors.

The estimator assigns responsibility to reports necessary for a conflict. Necessity does not establish which premise was wrong.

### World A

Use sources \(a,b,c\).

Topic \(t\) has true class `c0` but observed class `c1`. Its true `r0` and `r1` are both positive.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(t\) | \(a\) | \(+0\) | Yes |
| \(t\) | \(b\) | \(+1\) | Yes |
| \(u\) | \(c\) | \(+2\) | Yes |

The last report is an E singleton.

Initial facts are

\[
+c1(x_t),\quad +0_t,\quad +1_t,\quad +2_u.
\]

Rule 3 derives

\[
-1_t.
\]

There are no further conclusions.

The conflict set is

\[
C(F)=\{r1_t\}.
\]

Removing \(a\)'s report prevents the inference. Removing \(b\)'s report removes the positive head. Removing \(c\)'s report changes no conflict.

| Source | \(n\) | Implicated | Degree |
|---|---:|---:|---:|
| \(a\) | 1 | 1 | \(1/3\) |
| \(b\) | 1 | 1 | \(1/3\) |
| \(c\) | 1 | 0 | \(2/3\) |

All reports were correct.

### World B

Both observed and true classes are `c0`. All four reported atoms are true.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(v\) | \(a\) | \(+0\) | Yes |
| \(v\) | \(b\) | \(-1\) | No |
| \(w\) | \(c\) | \(-0\) | No |
| \(w\) | \(a\) | \(+1\) | Yes |

Rules 1 and 2 derive

\[
+1_v,\qquad -1_w.
\]

Both head atoms conflict. All four reports would be implicated if the A estimator were applied here.

D contains one correct and one wrong statement. OR contains both correctness states.

The realized source accuracies are

\[
a_a=1,\qquad a_b=0,\qquad a_c=0.
\]

The three source-pair contributions in the order \(ab,ac,bc\) are

\[
0,\quad -1,\quad 0.
\]

The three-source analogue of the recognition statistic is

\[
G=-1/3.
\]

### What disappeared from draft 1

Draft 1 reduced every inference comparison to a direct comparison with another reporter of the same underlying bit.

Here two completely correct reports can be implicated by an erroneous class observation. There are also three-report violations, error cancellation and unequal degree denominators.

The draft 1 pairwise argument does not establish the ordering of this estimator.

### Why recognition remains possible

With a correct class observation and an otherwise correct partner, an isolated report error creates a conflict. In R an isolated error similarly violates the inferred relationship.

Such arrangements provide observable distinctions between different report histories. The estimator can also assign the higher degree to the source with better realized B accuracy, as section 8.4 demonstrates.

## 8.2 C4 — contribution can fail

### Mechanism

A high learned degree can protect a wrong reported statement directly or enter a false two-premise proof.

The max-min calculation can give a wrong conclusion a stronger proof than a correct conclusion. A correct derived statement may depend on two sources that were both penalized during training.

### World A

Use the same incorrect class observation and two correct reports on \(t\) as in section 8.1.

Add two correct E singleton reports on different atoms.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(t\) | \(a\) | \(+0\) | Yes |
| \(t\) | \(b\) | \(+1\) | Yes |
| \(u\) | \(c\) | \(+2\) | Yes |
| \(v\) | \(d\) | \(+2\) | Yes |

Rule 3 derives \(-1_t\).

The sole conflict is \(r1_t\). Only \(a\) and \(b\) are implicated.

| Source | \(n\) | Implicated | Degree |
|---|---:|---:|---:|
| \(a\) | 1 | 1 | \(1/3\) |
| \(b\) | 1 | 1 | \(1/3\) |
| \(c\) | 1 | 0 | \(2/3\) |
| \(d\) | 1 | 0 | \(2/3\) |

### World B

Use two R arrangements.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(p\) | \(a\) | \(+2\) | Yes |
| \(p\) | \(b\) | \(-3\) | Yes |
| \(p\) | \(c\) | \(-4\) | No |
| \(q\) | \(c\) | \(+2\) | No |
| \(q\) | \(d\) | \(-3\) | Yes |
| \(q\) | \(a\) | \(-4\) | Yes |

The true bits are

\[
(r2_p,r3_p,r4_p)=(1,0,1),
\]

\[
(r2_q,r3_q,r4_q)=(0,0,0).
\]

Rule 7 derives \(+4_p\) and \(+4_q\).

Both head atoms conflict. All six reports are singly supplied and each would change its corresponding conflict upon deletion.

The closure contains the six initial reports and the two derived statements.

#### OR

There are four correct and two wrong statements.

| Correct statement | Score |
|---|---:|
| \(+2_p\) | \(1/3\) |
| \(-3_p\) | \(1/3\) |
| \(-3_q\) | \(2/3\) |
| \(-4_q\) | \(1/3\) |

Both wrong statements score \(2/3\).

Of eight correct-wrong comparisons, six lose and two tie.

\[
\operatorname{AUC}_{OR}=\frac18.
\]

#### D

The correct conclusion \(+4_p\) has score

\[
\min(d_a,d_b)=1/3.
\]

The wrong conclusion \(+4_q\) has score

\[
\min(d_c,d_d)=2/3.
\]

Thus

\[
\operatorname{AUC}_{D}=0.
\]

The learned mean AUC is

\[
\frac12\left(\frac18+0\right)=\frac1{16}.
\]

#### Random reassignment

Over all \(4!=24\) assignments of these four degrees to the four sources, each comparison of scores belonging to different individual sources is symmetric under swapping their names. Its permutation mean is \(1/2\).

The two D proofs use disjoint source pairs. Exchanging the pairs exchanges their scores and also gives a permutation mean of \(1/2\).

The permutation mean of the combined AUC is therefore \(1/2\).

The contrast in this fixture is

\[
\frac1{16}-\frac12=-\frac7{16}.
\]

### What disappeared from draft 1

In draft 1 every D statement was a translation of one report, possibly with another proof of the same sign.

Here a derived statement requires two premises, and its accuracy depends on their joint error pattern. The score depends on their minimum degree.

In particular, two wrong reports may produce a correct statement, while a single wrong high-degree premise can support a wrong statement.

The translation argument no longer determines the contribution of learned degrees.

### Why contribution remains possible

Correctly ordered degrees can favor a correct reported sign and can raise the minimum degree of a correct two-premise proof.

Interchanging the high and low degree assignments in this example reverses the D ordering. It also improves the OR comparisons.

Both directions are possible without modifying the rule system.

## 8.3 K — rules can reduce recognition

### Mechanism

An initially direct conflict can identify a source whose B accuracy is poor. Adding class-dependent or multi-report conflicts can implicate other sources with accurate reports and erase that distinction.

The estimator has no mechanism for assigning blame preferentially to an incorrect premise of a violated rule.

### World A

Use four sources.

Topic \(t\) again has true class `c0`, wrong observed class `c1` and two true relation atoms.

Topic \(u\) is an E double-report atom and is true.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(t\) | \(a\) | \(+0\) | Yes |
| \(t\) | \(b\) | \(+1\) | Yes |
| \(u\) | \(c\) | \(+2\) | Yes |
| \(u\) | \(d\) | \(-2\) | No |

Without rules the conflict set is \(\{r2_u\}\). Only \(c,d\) are implicated.

With rules, rule 3 derives \(-1_t\). The conflict set becomes \(\{r1_t,r2_u\}\). All four reports are implicated.

| Source | Degree without rules | Degree with rules |
|---|---:|---:|
| \(a\) | \(2/3\) | \(1/3\) |
| \(b\) | \(2/3\) | \(1/3\) |
| \(c\) | \(1/3\) | \(1/3\) |
| \(d\) | \(1/3\) | \(1/3\) |

### World B

Use correct `c0` observations. All four reported atoms are true.

| Topic | Source | Report | Correct? |
|---|---|---|---|
| \(v\) | \(a\) | \(+0\) | Yes |
| \(v\) | \(c\) | \(-1\) | No |
| \(w\) | \(d\) | \(-0\) | No |
| \(w\) | \(b\) | \(+1\) | Yes |

The additional closure facts are \(+1_v\) and \(-1_w\).

Both head atoms conflict. All four reports would be implicated under the full estimator.

OR and D are mixed.

The B accuracies are

\[
(1,1,0,0).
\]

Without rules, four of the six source-pair comparisons receive unit credit. The other two contribute zero.

\[
G_{\rm without}=4/6.
\]

With rules all degrees tie.

\[
G_{\rm with}=0.
\]

The rule contrast in this fixture is

\[
K=-2/3.
\]

### What disappeared from draft 1

The extra rule comparisons in draft 1 had the same disagreement mechanism as the direct comparisons.

The additional conflicts here can arise solely because the class measurement is wrong, even when every implicated relation report is correct.

The number of extra conflicts therefore does not establish their usefulness for recognition.

### Why a rule contribution remains possible

An isolated wrong report on an R arrangement can be implicated despite having no direct contradiction. Similarly, a correct class observation can expose an isolated wrong C report.

The rule-free estimator cannot observe these violations. The rule-enabled estimator can change an ordering in either direction.

## 8.4 Realizability with all eight sources and the complete schedule

The small examples illustrate the calculations. The following constructions establish that their qualitative failures are possible in the actual generator, including its unequal counts and complete role schedules.

They are deterministic verification cases. They must never be used as a calibration distribution.

Choose one distinguished source \(s\).

### Construction I

In A:

1. Assign \(s\) the smallest normal count.
2. Flip all active class groups.
3. Make every C report by \(s\) wrong.
4. Make every other C report correct.
5. Make all R and E reports correct.

On a C arrangement containing \(s\), the report error cancels the class error. There is no conflict.

Every C arrangement avoiding \(s\) conflicts because both reports are correct and the class evidence is wrong.

The implication counts are therefore

\[
c_s=0,\qquad c_i=12g\quad(i\ne s).
\]

Without rules all implication counts are zero. The degree ordering is then the count ordering, placing \(s\) last.

With rules, \(s\) has degree

\[
1-\frac1{n_s+2},
\]

and each other source has degree

\[
1-\frac{12g+1}{n_i+2}.
\]

Over the whole grid these inequalities place \(s\) strictly first.

In B:

1. Use correct class observations.
2. Choose another source \(a\).
3. Choose a C arrangement with \(a\) as input and \(s\) as head. Make only the head report wrong.
4. Choose another C arrangement with \(s\) as input and \(a\) as head. Make only the input report wrong.
5. Make every other report correct.

Both required ordered source assignments exist in each active group.

Every source except \(s\) has accuracy one. Source \(s\) has accuracy \(1-2/n_s^{B}\).

Write \(N=56g\). There are exactly \(N\) D statements, all from C.

The first exceptional topic supplies the sole correct D statement, scoring \(d_a\). The second supplies a wrong D statement scoring \(d_s\). The remaining \(N-2\) statements are wrong and carry weak scores.

All degrees in this construction and Construction II exceed \(0.01\), including under reassignment. Thus every weak score lies below both exceptional scores.

The two wrong OR statements belong to \(s\) and score \(d_s\). All remaining OR statements are correct. Every C topic conflicts.

The full estimator places the only imperfect source strictly first. The rule-free estimator places it strictly last.

The correct D statement outranks the \(N-2\) weak wrong statements and loses to the exceptional wrong statement. Its D AUC is

\[
\frac{N-2}{N-1}.
\]

Uniform reassignment preserves all weak comparisons and treats the exceptional comparison symmetrically between \(a\) and \(s\).

Assigning the largest degree to \(s\) minimizes OR comparison credit against its two wrong statements. Other assignments can strictly improve that credit through correct singleton statements.

This gives an eligible eight-source realization exhibiting failures of all three criteria, despite the high absolute D AUC.

### Construction II

Use the same B error pattern.

In A:

1. Assign \(s\) the largest count.
2. Use correct class observations.
3. Make every C report by \(s\) wrong.
4. Make all other reports correct.

Every C arrangement containing \(s\) conflicts. No other C arrangement conflicts.

The implication counts are

\[
c_s=14g,\qquad c_i=2g\quad(i\ne s).
\]

Without rules \(s\) is strictly first by count. With rules \(s\) is strictly last, since throughout the grid

\[
\frac{14g+1}{n_s+2}>
\frac{2g+1}{n_i+2}.
\]

The B closure again contains one correct D statement scoring \(d_a\), one wrong D statement scoring \(d_s\), and \(56g-2\) weak wrong D statements.

The source with the only two B errors receives the lowest full-rule degree. The correct D statement now outranks every wrong statement, giving D AUC one.

Uniform reassignment again preserves every weak comparison and treats the exceptional comparison symmetrically. OR comparisons against the two wrong statements receive the greatest available credit.

The corresponding reassignment and rule-free comparisons therefore reverse the directions exhibited in Construction I.

Every specified class flip pattern and report correctness pattern in these constructions has positive probability under the supplied random mechanism. The count assignments also belong to the supported structure distribution.

Neither construction establishes the average behavior of the study. Together they exclude a deterministic finite-data outcome imposed solely by the schedules and rules.

# 9. Which wrong or trivial systems could still pass

The three criteria cannot identify a unique reasoning implementation.

| Alternative system | C2 | C4 | K | Explanation |
|---|---|---|---|---|
| Count-only estimator | Chance in normal worlds | Chance in normal worlds | Zero if unchanged by rules | Coverage is independently permuted |
| Source-name or row-order estimator | Chance | Chance | Zero if unchanged by rules | No persistent connection to reliability |
| Constant degrees | Zero | Zero contrast | Zero | All permutations preserve the assignment |
| Direct disagreement counter | Can pass | Can pass | Zero if rules ignored | Direct contradictions supply information |
| Pairing program using class-adjusted signs | Can pass | Can pass | Can pass | C permits specialized two-source comparisons |
| Pairing program comparing arbitrary same-topic signs | Can pass by chance or partial signal | Can pass | Can change when rules are supplied | It can exploit the C portion and direct overlaps |
| Specialized parity checker | Can pass | Can pass | Can pass | It can exactly reproduce the implication oracle |
| Complete violation counter without report removal | Can pass | Can pass | Can pass | Unique local proofs make removal predictable here |
| Estimator ignoring class evidence | Can pass | Can pass | Can pass | R and E remain available |
| Estimator ignoring R arrangements | Can pass | Can pass | Can pass | C and E remain available |
| Strictly increasing degree transformation | Preserves orders | Can preserve rankings | Preserves orders | Ordering criteria give limited scale information |
| Scorer using supporter counts alone | Does not estimate reliability | Can achieve useful absolute AUC | Does not establish rule recognition | Degree reassignment may have no effect |
| Estimator using B reports to learn degrees | Can pass | Can pass | Can pass | Violates the transfer boundary |
| Estimator reading hidden truth | Can pass | Can pass | Can pass | Input isolation has failed |
| B1 count-only estimator | Intended positive control | May show contribution | Depends on implementation | Coverage deliberately reveals reliability rank |

“Can pass” refers to the possibility of satisfying a criterion. It carries no prediction about the study result.

## 9.1 A simple program that pairs statements

Consider this program.

```text
for each source:
    disagreements[source] = 0

for each atom with two opposite reports:
    charge one disagreement to each reporter

if rules are supplied:
    for each topic with r0 and r1 reports:
        obtain the observed class from the features

        if observed class is c0:
            inconsistent = signs of r0 and r1 differ
        else if observed class is c1:
            inconsistent = signs of r0 and r1 agree
        else:
            continue

        if inconsistent:
            charge one disagreement to each reporter

for each source:
    degree = (report_count - disagreements + 1)
             / (report_count + 2)
```

This program uses only direct comparisons and class-adjusted pairs. It ignores all R inferences.

It reproduces the estimator's implication counts on C and E exactly. It has enough access to the data to produce changes in recognition and contribution when the rules are enabled.

The study must therefore include this program as a comparator if it is intended to distinguish general logical reasoning from specialized disagreement counting.

A still simpler program might compare `r2` and `r3` directly. Their true bits are independent. Their sign agreement alone does not determine consistency with `r4`.

For example,

```text
POS r2
NEG r3
POS r4
```

is consistent, while

```text
POS r2
NEG r3
NEG r4
```

is inconsistent.

The pair of input statements is identical in the two cases.

A program examining only one report pair cannot reconstruct the R conflict indicator in general.

## 9.2 A specialized program can reproduce the entire estimator

The following shortcut is exact on normal worlds with the specified class evidence.

1. Count direct opposite-sign pairs in E.
2. Compare the two C reports using the observed class as a sign adjustment.
3. Compute the XOR of the two R input signs and compare it with the head sign.
4. Charge a violation to every participating reporter.
5. Apply the specified degree formula.

This program requires neither general Datalog evaluation nor repeated closure after removal.

It is a useful independent audit oracle. Its equivalence also limits the conclusions that can be drawn from success on these worlds.

In particular, a program that simply charges every report in a violated arrangement happens to implement the correct local removal behavior here. It need not handle alternative proofs correctly in a different theory.

## 9.3 Degree scale and scoring shortcuts

C2 depends only on degree order.

The scoring operator uses maxima and minima. A strictly increasing transformation commutes with both operations when applied consistently to all evidence degrees.

In B the near class degrees exceed every normal report degree. The far class degrees are positive and below \(0.01\).

A strictly increasing transformation of report degrees alone preserves statement ordering whenever it preserves all relevant comparisons, including ties, between report degrees and fixed class memberships.

In particular, when every report degree lies strictly between the far and near memberships, preserving both separations suffices. If a report degree reaches or falls below a far membership, retain the actual max-min comparisons when assessing invariance.

The criteria therefore give limited evidence about the numerical calibration of degrees.

Likewise, a scorer can benefit from the number of supporters or the existence of multiple proofs without using learned source reliability correctly. The reassignment contrast helps distinguish these mechanisms, but does not uniquely validate the scoring implementation.

## 9.4 Separate implementation tests

Alongside P1 and the statistical gate, retain manually constructed logical fixtures containing:

- A report whose sign also has an independent derived proof.
- A signed fact with two initial suppliers.
- A conflict that survives removal because of a second derivation.
- Two distinct conflicts dependent on the same report.
- A cyclic rule set with a well-defined least closure.
- A NEG premise that is absent while its POS counterpart is present.
- A max-min scoring case with two competing multi-premise proofs.

These tests exercise behavior intentionally absent from the small normal generator.

**Reading the AUC of D.** Weak statements contribute genuine correct-wrong comparisons, so the absolute AUC of D can reflect the separation between derivation scores even when the source ordering is poor, as Construction I demonstrates.

# 10. Limitations, weakest point and owner decisions

## 10.1 What the worlds cannot show

This family cannot establish general performance under:

- Strongly imbalanced truth prevalence.
- Source-specific sensitivity and specificity.
- Topic-dependent reliability.
- Copying, collusion or correlated report errors.
- Coverage determined by source expertise or subject matter.
- Reliability changes between A and B.
- Incorrect logical rules.
- Recursive inference.
- Long derivation chains.
- Alternative inference paths supporting the same derived sign.
- Interacting conflicts spanning multiple inference arrangements.
- Arbitrary class distributions and natural feature noise.
- General numerical calibration of degrees.
- Arbitrary relational theories.

The unequal coverage is also deliberately restricted. It affects total counts and direct comparison opportunities, while the logical inference schedule remains balanced.

The eligibility proof benefits from that restriction. A future generator allowing unequal participation in every logical role would need another selection argument.

## 10.2 Weakest point

**The weakest point is the isolation of logical conflicts.**

The rules genuinely combine evidence. The correctness of their conclusions depends on combinations of errors, and some of those combinations can mislead the estimator.

Nevertheless, every conflicted inference arrangement is logically isolated. Each rule-dependent conflict has one reported head and one applicable proof. Every participating report is essential.

Consequently there is no distinction in this world family between counting attendance at violated local constraints and performing the specified removal calculation correctly.

This limitation is substantial if the scientific claim concerns individual logical responsibility.

The second weakness is the measurement model. A wrong class observation affects an entire group of four entities and can therefore create a large correlated collection of misleading inferences. That was chosen to make the measurement error explicit, auditable and compatible with the selection proof.

It does not represent a natural model for all feature-generating processes.

A third limitation concerns the interpretation of D. Every D statement contradicts its reported head. This gives a particularly clean eligibility proof, but excludes derived statements concerning entirely unreported atoms.

OR and D are statistically dependent. They should never be treated as independent samples for uncertainty calculation.

## 10.3 Decisions for the owner

| Decision | Recommendation |
|---|---|
| Class-fact threshold in B | Settled 2026-12-25: none, every positive degree is a fact |
| PCM center update | Settled 2026-12-25: squared-membership update, confirmed in the existing code |
| Scientific scope | Describe the task as reliability transfer with valid two-premise constraints, unequal coverage and fallible class evidence |
| Normal parameters | Use the frozen grid and label-free selection rule without examining study outcomes |
| Reliability population | Retain the draft 1 external sampler exactly |
| Proposed study size | Predeclare 200 pair seeds and report the actual eligible count |
| Gate significance and repetitions | Predeclare independently of generator calibration |
| C4 reassignment | Use all 40,320 permutations if feasible, otherwise freeze an independent permutation sample before the study |
| P1 | Preserve the original generator and version-specific fixtures |
| Simple comparator | Run the class-adjusted pairing program and the full specialized parity oracle separately |
| Failed class fit | Retain the proposed world under the supplied convention and verify whether the eligibility proof still applies to the actual fitter |
| Generator verification failure | Stop and diagnose before producing study outcomes |
| Further generator development | Introduce alternative proofs and overlapping logical conflicts in a separate future world family |

For C4, uniform reassignment over eight labeled sources includes the identity. Duplicate numerical degrees still occupy distinct source-assignment positions.

If sampling assignments, use an analysis-only random stream outside the generator's stream domain. Use the same predeclared permutation list for comparisons requiring common randomization.

Treat the pair of worlds as the sampling unit for all three criteria, and report the OR and D contribution contrasts separately alongside their prescribed mean.

## 10.4 Final recommendation

Implement the generator with two independent ways of calculating the estimator's implication counts:

1. The supplied general logical closure and report-removal algorithm.
2. The specialized local consistency calculation in section 4.4.

Require exact agreement at every source and every report before relying on the study results.

The provisional configuration produces 968 reports, 912 distinct reported atoms, approximately 20 direct conflict atoms and approximately 143 conflict atoms introduced by rules. Its expected class-error count is four, and every inference rule combines two premises.

These accounting results establish the intended workload and evidence pathways. The calibration measurements, implementation cost and study outcomes remain open.

---

# Appendix A. Passages inherited unchanged from draft 1

These are the normative references incorporated into draft 2. All other design-dependent passages are replaced by the present specification.

| Draft 1 reference | Passage retained | Used in draft 2 |
|---|---|---|
| Section 2.1 | Reliability distribution, external sampling, exact rounding and both-polarity correctness table | 2.1, 7.1 |
| Section 2.3 | Two-source probability definitions and reliability moment derivations through the value of \(\overline q\) | 2.3 |
| Section 3.1 | Coordinate and reliability representation and canonical table serialization beginning with “Use integer truth values” | 3.1 |
| Section 3.2 | Independent stream intervention interface and ideal-random-stream convention | 3.2 |
| Section 3.2 | `UniformBelow`, `Bit`, `Shuffle`, bounded rejection and fatal exhaustion behavior | 3.2 |
| Section 3.3 | `DrawReliabilities(seed)` | 3.3 |
| Section 3.3 | Master-seed schedule and overflow restriction | 3.3 |
| Section 5.1 | Definitions of M1 through M6a and conflict sets, with the rule-count reference updated to eight | 5.1 |
| Section 7.1 | External reliability assignment and threshold verification tests | 7.1 |
| Section 7.10 | Reproducibility test suite | 7.10 |
| Entire first-draft generator | Frozen, independent `WORLD-SPEC-1` implementation for P1 only | 6.5 |

The first-draft analytical arguments for balanced pair disagreements, uniform report counts, isolated class evidence, translated D statements and all-correct/all-wrong eligibility are **not inherited** by the normal draft 2 generator.
