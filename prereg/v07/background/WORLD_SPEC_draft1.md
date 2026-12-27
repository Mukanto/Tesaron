I have no recollection of Tesaron’s present generator. This specification is derived solely from the supplied brief. I have not run or tested it.

Two points in the contract need clarification before the specification.

- **Independence of structure and content.** Literal joint independence of the structure from the truth table, the named reliabilities *and the resulting report rows together* is generally impossible. Given those rows and the truth table, one can learn something about which sources produced them. The smallest repair is to require independence from the entire truth table, the reliability vector and all the independent random inputs used to produce report content. The assignment of topics and sources is completed before those inputs are consulted. The construction below satisfies this requirement. It also gives independence of the structure and the marginal distribution of the ordered polarity vector in a single normal world.
- **Conditioning on eligibility.** Independent worlds before the eligibility test need not remain independent after an arbitrary test. I give a construction in which eligibility depends exclusively on the correctness coins of B. Its probability is independent of the structure, and selection preserves conditional independence of A and B given the reliabilities.

I recommend adopting these interpretations explicitly in the study protocol.

# 1. The world in ten lines, and why this kind of world

1. There are 22 entities, two mutually exclusive classes and three binary relations.
2. Each ordered pair of distinct entities has an independent, fair binary state.
3. The three relations express the same state through three different predicates.
4. Sources report the first two predicates, and rules derive the third.
5. A topic is one ordered entity pair, chosen without consulting its state.
6. Exactly two different sources speak about each selected topic.
7. On some topics they report the same predicate, making disagreement directly visible.
8. On the others they report different predicates, making disagreement visible through rules.
9. Every pair of sources meets equally often in both arrangements.
10. Class evidence is genuine but logically separate from the reporting experiment.

**Why this world.** It provides a controlled distinction between information available from direct contradictions and information made available by rules. It makes coverage, overlap, correctness, conflict counts and eligibility analytically tractable. It requires only four rules and a small vocabulary.

The central design choice is to make predicates redundant in the underlying world. This permits topics to be sampled entirely independently of truth while ensuring that independently produced reports can be compared through valid rules.

The principal limitation is equally important. This is an experiment in reliability learning through redundant descriptions of the same underlying facts. It does not establish that the estimator works for arbitrary logical theories.

# 2. Parameters and derivation of the defaults

## 2.1 Parameter table

The allowed ranges below are the supported configurations of this specification. A singleton means that the parameter is fixed.

| Symbol | Meaning | Default | Allowed range |
|---|---|---:|---|
| \(S\) | Number of sources | 8 | 8 |
| \(E\) | Number of entities | 22 | 22 |
| \(K_c\) | Number of classes | 2 | 2 |
| \(K_r\) | Number of relations | 3 | 3 |
| \(H\) | Available ordered entity pairs | 462 | \(E(E-1)\) |
| \(P\) | Unordered source pairs | 28 | \(\binom S2\) |
| \(L\) | Topics per source pair | 12 | 10, 12, 14 |
| \(J\) | Direct topics per source pair | 3 | 2, 3, 4 |
| \(L-J\) | Indirect topics per source pair | 9 | Derived |
| \(p_T\) | Probability of a true topic | 0.5 | 0.5 |
| \(b_h\) | Center of reliability stratum \(h\) | \(0.600+0.050h\) | \(h=0,\ldots,7\) |
| \(w\) | Reliability jitter, in thousandths | 20 | 20 |
| \(r_{\rm eq}\) | Equal reliability in N1 | 0.775 | 0.775 |
| \(f\) | Feature dimensions | 1 | 1 |
| \(p_0,p_1\) | Class prototypes | \(-2,+2\) | Fixed |
| \(\sigma\) | Feature noise scale | 0.25 | 0.25 |
| \(m\) | Feature rows per entity | 4 | 4 |
| \(M\) | Calibration worlds per grid point | 256 | 256 |
| \(N\) | Study pairs proposed | 200 | 100–250 |
| \(z\) | Pair seed | Externally supplied | Integer in \([0,2^{128})\) |

The vocabulary has

\[
22\cdot 2+22\cdot21\cdot3=1,430
\]

atoms. Even the largest grid point selects only \(28\cdot14=392\) of the 462 available topics.

### Reliability distribution

The external reliability sampler draws eight integers

\[
R_h=600+50h+U_h,\qquad
U_h\sim\operatorname{UniformInteger}(-20,20)
\]

independently, for \(h=0,\ldots,7\).

It assigns these eight integers to the eight named sources by an independent uniform permutation. The supplied reliability is \(r_s=R_s/1000\).

This is a stratified distribution with an independently randomized assignment to source names. The strata have disjoint supports. All eight reliabilities differ, the smallest possible reliability is 0.580, and the largest is 0.970.

There is no subsequent rounding. Thousandths are the exact values used in correctness trials.

For a report about atom \(a\), draw an independent uniform integer \(V\) in \(0,\ldots,999\). Write \(X_a=1\) when \(a\) is true.

| Truth | \(V<R_s\) | \(V\ge R_s\) |
|---|---|---|
| True | POS | NEG |
| False | NEG | POS |

Thus sensitivity and specificity both equal \(r_s\). A source has no separate polarity preference or topic specialization.

## 2.2 Structural counts

Write

\[
T=PL,\qquad T_{\rm dir}=PJ,\qquad T_{\rm ind}=P(L-J).
\]

At the defaults these are 336, 84 and 252.

A direct topic contains two reports of one atom. An indirect topic contains one report of each of two different atoms.

| Quantity | Formula | Default |
|---|---:|---:|
| Reports per source | \((S-1)L\) | 84 |
| Direct reports per source | \(7J\) | 21 |
| Indirect reports per source | \(7(L-J)\) | 63 |
| All reports | \(2PL\) | 672 |
| Distinct reported atoms | \(P(2L-J)\) | 588 |
| Atoms with one reporter | \(2P(L-J)\) | 504 |
| Atoms with two reporters | \(PJ\) | 84 |
| Mean reporters per reported atom | \(2L/(2L-J)\) | 1.142857 |
| Mean reporters per vocabulary relation atom | \(2PL/(3H)\) | 0.484848 |
| Distinct topics reaching the derived predicate | \(PL\) | 336 |
| Feature rows | \(Em\) | 88 |

These counts are exact.

Each reported atom has probability \(1/2\) of being true, independently of its number of reporters. The expected number of true atoms among the 588 reported atoms is 294. The expected number of report rows about true atoms is 336.

The reported atoms within a topic are correlated in truth. Consequently, one should not calculate the sampling variance of the true share as though the 588 atoms were independent.

## 2.3 Probability of disagreement

For a source pair \(i,j\), define

\[
\begin{aligned}
g_{ij}&=r_i r_j,\\
b_{ij}&=(1-r_i)(1-r_j),\\
q_{ij}&=r_i(1-r_j)+(1-r_i)r_j.
\end{aligned}
\]

These are the probabilities that both reports are correct, both wrong, or in disagreement.

The means of the eight reliability strata have mean \(\mu=0.775\) and population variance \(v=0.013125\).

Drawing two different strata without replacement gives

\[
\overline g=\mu^2-\frac{v}{7}=0.59875.
\]

The jitters have mean zero and are independent between strata, so this expression is exact over the external reliability sampler.

Similarly,

\[
\overline b=(1-\mu)^2-\frac{v}{7}=0.04875,
\]

and

\[
\overline q=1-\overline g-\overline b=0.3525.
\]

The balanced source-pair schedule makes these averages usable directly for every topic type.

## 2.4 Expected statements in OR and D

Statements are counted after merging duplicate signed atoms.

On a direct topic, OR contains a correct statement whenever at least one report is correct, and a wrong statement whenever at least one is wrong. Its expected counts per topic are therefore

\[
1-\overline b=0.95125,\qquad
1-\overline g=0.40125.
\]

On an indirect topic, OR contains two distinct reported atoms. The expected correct and wrong counts are

\[
2\mu=1.55,\qquad 2(1-\mu)=0.45.
\]

Every topic reaches precisely one derived atom in D. Its signed statements have the same counting law as the signed statements on a direct topic.

| Component and topic type | Expected correct | Expected wrong |
|---|---:|---:|
| OR, direct | 79.905 | 33.705 |
| OR, indirect | 390.600 | 113.400 |
| **OR, total** | **470.505** | **147.105** |
| **D, total** | **319.620** | **134.820** |

Fair truth bits and symmetric errors divide each expectation equally between polarities.

| Component | Correct POS | Wrong POS | Correct NEG | Wrong NEG |
|---|---:|---:|---:|---:|
| OR | 235.2525 | 73.5525 | 235.2525 | 73.5525 |
| D | 159.8100 | 67.4100 | 159.8100 | 67.4100 |

These are unconditional expectations for normal worlds. The eligibility correction is negligible, as shown below.

There are no derived class statements. Every statement in D concerns `r2`.

## 2.5 Expected conflicts and singly supplied reports

On a direct topic, disagreement produces a direct conflict on the reported atom and a derived conflict on `r2`.

On an indirect topic, disagreement produces exactly one conflict, on `r2`.

| Quantity | Formula | Default expectation |
|---|---:|---:|
| Direct conflict atoms | \(PJ\overline q\) | 29.61 |
| Additional conflict atoms from direct topics | \(PJ\overline q\) | 29.61 |
| Additional conflict atoms from indirect topics | \(P(L-J)\overline q\) | 88.83 |
| All conflicts appearing only through rules | \(PL\overline q\) | 118.44 |
| Total conflict atoms with rules | \(P(L+J)\overline q\) | 148.05 |
| Singly supplied reports | \(2P(L-J)+2PJ\overline q\) | 563.22 |
| Fraction singly supplied | \(1-(J/L)(1-\overline q)\) | 0.838125 |
| Implicated reports without rules | \(2PJ\overline q\) | 59.22 |
| Implicated reports with rules | \(2PL\overline q\) | 236.88 |
| Reports newly implicated through rules | \(2P(L-J)\overline q\) | 177.66 |

The distinction between a newly conflicted atom and newly implicated reports matters. A direct disagreement already implicates both reporters. Its additional conflict on `r2` does not implicate further reports.

For the specified estimator, the expected full-rule degree of a source with reliability \(r_i\), conditional on the reliability vector, is

\[
\mathbb E[d_i\mid r]
=
\frac{7L-L\sum_{j\ne i}q_{ij}+1}{7L+2}.
\]

Without rules, replace the factor \(L\) multiplying the sum by \(J\), leaving the denominator unchanged.

The design therefore supplies four times as many independent opportunities for detecting disagreement with the rules as without them at the default setting.

## 2.6 Eligibility

Let \(Z_{s,k}\) indicate correctness of the \(k\)-th report of source \(s\).

OR contains a correct statement if and only if some \(Z_{s,k}=1\). It contains a wrong statement if and only if some \(Z_{s,k}=0\). Both equivalences also hold for D, since every report derives exactly its own sign on an equivalent atom.

Consequently B is ineligible precisely when every report is correct or every report is wrong.

With \(n=7L\),

\[
\Pr(\text{ineligible}\mid r)
=
\prod_s r_s^n+\prod_s(1-r_s)^n.
\]

This expression contains no structural or truth variable.

At the defaults its expectation is extremely small. A conservative bound valid throughout the normal grid is

\[
0.97^{560}+0.42^{560}<4.0\cdot10^{-8}.
\]

A much tighter bound uses the fact that the mean reliability cannot exceed 0.795, giving \(0.795^{560}+0.245^{560}\) by the arithmetic-geometric mean inequality.

The study must still implement the eligibility check.

## 2.7 What requires measurement

The following quantities are deliberately left for measurement or exact numerical enumeration during calibration.

- The fraction of source pairs tied in degree.
- The number of source pairs whose order changes upon adding rules.
- The distributions of the conflict and singly supplied counts across worlds.
- The frequency of unusable class fits.
- Closure and estimator runtime on the implementation.
- The actual sampling variation of the study statistics.

The first two can also be predicted by finite polynomial convolutions. Section 5 gives the relevant variables. They are sufficiently sensitive to integer ties that a continuous approximation should not determine the final configuration.

No empirical result is claimed here.

# 3. Algorithm

## 3.1 Names, representation and serialization

Use the following fixed names.

- Entities `e00` through `e21`.
- Sources `s0` through `s7`.
- Classes `c0`, `c1`.
- Relations `r0`, `r1`, `r2`.
- Polarities `POS`, `NEG`.

Internally use integer indices, and compare names by their numeric indices.

The canonical topic list is

```text
[(x,y) for x in 0..21 for y in 0..21 if x != y]
```

The canonical source-slot-pair list is

```text
[(i,j) for i in 0..7 for j in i+1..7]
```

A slot is an anonymous position to which a source will be assigned.

Feature row identifiers are `F000` through `F087`. Report row identifiers are `R0000`, `R0001`, and so on, in generation order.

Use integer truth values and integer reliability thousandths internally. Feature coordinates are exact multiples of \(1/4\). Serialize coordinates with two digits after the decimal point and reliabilities with three.

For reproducibility tests, serialize tables as UTF-8 with LF line endings, no byte-order mark, no header, tab-separated fields and one final LF per row. An atom is represented as `r0(e00,e01)` or `c0(e00)` without spaces.

The structure table used in those tests contains report ID, source and atom, in report order. It excludes polarity.

## 3.2 Random streams

Use SHAKE256 as a deterministic source of pseudorandom bytes. All streams start at byte position zero. No stream shares a cursor with another.

Define the input to a stream as the concatenation of

```text
ASCII("WORLD-SPEC-1")
byte(0)
16-byte unsigned big-endian pair seed
byte(0)
ASCII(namespace)
byte(0)
ASCII(stream_name)
```

The namespace is `study`, `gate` or `calibration`. Calibration uses the namespace `calibration` with the stream names prefixed by the grid point, for example `L12-J03/`.

Stream names for a pair are as follows, with `W` replaced literally by `A` or `B`.

| Stream | Purpose |
|---|---|
| `pair/reliability-values` | Eight stratum jitters |
| `pair/reliability-assignment` | Assignment of reliabilities to names |
| `pair/mixture` | N5 branch |
| `W/structure/sources` | Anonymous slots to source names |
| `W/structure/topics` | Permutation of available topics |
| `W/structure/predicates` | Direct predicate choice and indirect orientation |
| `W/truth/relations` | All 462 relation truth bits |
| `W/truth/classes` | Allocation of entities to classes |
| `W/features/noise` | Feature noise |
| `W/errors/s0` through `W/errors/s7` | Independent per-source report errors |

Use stream names exactly as written, with ASCII characters.

Changing a stream for an intervention means overriding its input independently, leaving the other stream inputs unchanged. An application must expose this ability in its test interface.

### Uniform integers and shuffling

```text
UniformBelow(stream, n):
    require 1 <= n <= 2^64
    limit = floor(2^64 / n) * n
    repeat at most 64 times:
        u = next 8 bytes of stream, interpreted unsigned big-endian
        if u < limit:
            return u mod n
    raise RNG_DRAW_FAILURE

Bit(stream):
    return UniformBelow(stream, 2)

Shuffle(stream, a):
    for i from length(a)-1 down to 1:
        j = UniformBelow(stream, i+1)
        swap a[i], a[j]
    return a
```

The bound concerns the implementation of uniform integers, not acceptance of worlds. Exhaustion is a fatal generation error. Record the seed, stream name and draw index, and stop the run. Do not silently substitute another seed.

For a successful draw the returned residue is uniform independently of the number of rejected words. Stream failures do not select particular residues. The probability of encountering this bound at the specified sizes is negligible.

All statistical independence claims use the ordinary ideal-random-stream model for the deterministic pseudorandom implementation.

## 3.3 External pair creation

The normal pair driver owns the reliability sampler. The world constructor accepts a completed reliability vector.

```text
DrawReliabilities(seed):
    a = stream("pair/reliability-values")
    b = stream("pair/reliability-assignment")

    for h in 0..7:
        stratum[h] = 600 + 50*h + UniformBelow(a, 41) - 20

    names = Shuffle(b, [0,1,2,3,4,5,6,7])

    for h in 0..7:
        R[names[h]] = stratum[h]

    return R
```

```text
GenerateNormalPair(seed, L, J):
    require (L,J) is the locked normal configuration

    R = DrawReliabilities(seed)

    A = GenerateWorld(seed, "A", L, J, R)
    B = GenerateWorld(seed, "B", L, J, R)

    return (A, B, R)
```

Neither world receives the other's generated data.

For a study with master integer seed \(z_0\), use pair seeds \(z_0+t\) for \(t=0,\ldots,N-1\), requiring no overflow. Record all proposed pair seeds before generating any study data.

## 3.4 Structure generation

The normal structure function has no reliability, truth, feature or content argument.

```text
BuildStructure(seed, W, L, J):
    source_rng = stream(W + "/structure/sources")
    topic_rng = stream(W + "/structure/topics")
    predicate_rng = stream(W + "/structure/predicates")

    names = Shuffle(source_rng, [0,1,2,3,4,5,6,7])
    topics = Shuffle(topic_rng, CanonicalTopics())

    rows = empty list
    blocks = empty list
    next_topic = 0

    for (i,j) in CanonicalSlotPairs():
        for t in 0..L-1:
            (x,y) = topics[next_topic]
            next_topic += 1

            b = Bit(predicate_rng)

            if t < J:
                kind = DIRECT
                first_predicate = b
                second_predicate = b
            else:
                kind = INDIRECT
                first_predicate = b
                second_predicate = 1-b

            append row(
                id = next_report_id(),
                source = names[i],
                atom = r[first_predicate](x,y)
            )

            append row(
                id = next_report_id(),
                source = names[j],
                atom = r[second_predicate](x,y)
            )

            append block(
                slots = (i,j),
                topic = (x,y),
                kind = kind,
                row_indices = last_two_row_indices()
            )

    return (rows, blocks)
```

`next_report_id()` starts from zero separately in every world.

The block table is private generator metadata. Do not supply it to the estimator or scorer.

The fixed slot schedule has three useful properties.

1. Every source participates in exactly seven source pairs.
2. Source labels are uniformly exchangeable, including with respect to row positions.
3. The row order of blocks by topic type and anonymous source pair is fixed. The topic permutation, source permutation and predicate choices introduce no dependence on report content.

Do not sort the resulting report rows again.

## 3.5 Relation truth

```text
BuildRelationTruth(seed, W):
    rng = stream(W + "/truth/relations")
    truth = empty map

    for (x,y) in CanonicalTopics():
        state = Bit(rng)
        for p in 0..2:
            truth[r[p](x,y)] = state

    return truth
```

Generate all 462 states, including those of unused topics.

Do not use the report structure to decide which truth values to generate.

## 3.6 Classes and features

```text
BuildClasses(seed, W):
    class_rng = stream(W + "/truth/classes")
    noise_rng = stream(W + "/features/noise")

    entities = Shuffle(class_rng, [0,1,...,21])

    for k in 0..21:
        class_of[entities[k]] = 0 if k < 11 else 1

    rows = empty list

    for x in 0..21:
        for c in 0..1:
            truth[c[c](x)] = integer(class_of[x] == c)

        center = -2 if class_of[x] == 0 else 2

        for j in 0..3:
            noise = -0.25 if Bit(noise_rng) == 0 else 0.25
            append feature_row(
                id = next_feature_id(),
                entity = x,
                vector = [center + noise]
            )

    return (truth, rows, prototypes=[[-2],[2]], sigma=0.25)
```

The noise has zero mean and standard deviation 0.25. All entity allocations are drawn anew.

The class fitter belongs to the supplied system. The generator does not inspect its output. An unusable fit is handled by the system's existing no-class-evidence convention, with no regeneration.

## 3.7 Report content

```text
FillReports(seed, W, structure_rows, relation_truth, R):
    for s in 0..7:
        error_rng[s] = stream(W + "/errors/s" + decimal(s))

    reports = empty list

    for row in structure_rows, in existing order:
        s = row.source
        v = UniformBelow(error_rng[s], 1000)
        correct = (v < R[s])
        truth_bit = relation_truth[row.atom]

        if correct:
            asserted_bit = truth_bit
        else:
            asserted_bit = 1 - truth_bit

        polarity = POS if asserted_bit == 1 else NEG

        append report(
            id = row.id,
            source = row.source,
            atom = row.atom,
            polarity = polarity
        )

    return reports
```

Each error stream is consumed in the order in which that source appears in the report rows. There is one draw per report, including reports whose atom and polarity might duplicate another report.

## 3.8 Assembly and isolation of scoring data

```text
GenerateWorld(seed, W, L, J, R):
    (structure_rows, blocks) = BuildStructure(seed, W, L, J)

    relation_truth = BuildRelationTruth(seed, W)
    (class_truth, features, prototypes, sigma) = BuildClasses(seed, W)

    reports = FillReports(
        seed, W, structure_rows, relation_truth, R
    )

    true_atoms = all atoms having truth value 1
                 in relation_truth or class_truth

    system_input = (
        features,
        prototypes,
        sigma,
        reports,
        FixedRules()
    )

    scoring_data = (true_atoms, R)

    audit_data = (structure_rows, blocks)

    return (system_input, scoring_data, audit_data)
```

Keep scoring and audit data outside the estimator's input interface.

Serialize the true atoms in predicate-family order, with classes first, then relations. Within a family use numeric predicate order, then numeric argument order.

## 3.9 Actual eligibility and ties

The study driver computes the closure of B and labels statements using B's scoring truth. It applies the supplied eligibility condition exactly.

An ineligible pair is recorded and omitted. Do not replace it, redraw any part of it or advance sampling until a desired accepted count is obtained.

For the estimator's rational degrees, compare degrees by exact integer cross-multiplication. With equal denominators, compare the numerators.

Use:

- \(\operatorname{sign}(0)=0\) for degree ties.
- Half credit for equal scores in AUC.
- No random tie breaking in generation or calibration.

The rules and component definitions ensure that neither OR nor D contains a class score, so floating-point class-score ties cannot affect these two AUCs.

# 4. Rules

## 4.1 Exact templates

Use the following four rules, in this order.

```text
POS r2(X,Y) <- POS r0(X,Y)
NEG r2(X,Y) <- NEG r0(X,Y)
POS r2(X,Y) <- POS r1(X,Y)
NEG r2(X,Y) <- NEG r1(X,Y)
```

Ground over all ordered pairs of distinct entities. Every variable in the head occurs in the body.

There are four templates and \(4\cdot462=1,848\) legal ground instances.

There are no other rules, implicit converses, class rules, constraints or rules with empty bodies.

## 4.2 Validity

For every ordered pair \((x,y)\), the generator assigns

\[
T(r_0(x,y))=T(r_1(x,y))=T(r_2(x,y)).
\]

Every positive rule therefore maps a true body atom to a true head atom.

Every negative rule maps a false body atom to a false head atom, so a correct negative premise entails a correct negative conclusion.

These facts establish classical validity as well as signed validity. They hold on all topics, including topics that receive no reports.

## 4.3 Closure and implication behavior

Consider one of the 336 selected topics.

| Type | Report signs | Direct conflicts | Additional conflicts | Implicated reports with rules |
|---|---|---:|---:|---:|
| Direct | Agree | 0 | 0 | 0 |
| Direct | Disagree | 1 | 1 | 2 |
| Indirect | Agree | 0 | 0 | 0 |
| Indirect | Disagree | 0 | 1 | 2 |

When indirect reports disagree, each supplies its own signed atom alone. Removing either report removes one sign of `r2`, eliminating its conflict.

When direct reports agree, neither report supplies its signed atom alone. When they disagree, both do.

Distinct topics have disjoint ground relation atoms. Therefore no other report can restore a removed derivation in this table.

This gives an exact independent reference calculation for the estimator. If \(D_{ij}\) is the number of direct disagreements between \(i,j\) and \(I_{ij}\) the number of indirect disagreements, then

\[
c_i^{(0)}=\sum_{j\ne i}D_{ij},
\qquad
c_i^{(1)}=\sum_{j\ne i}(D_{ij}+I_{ij}).
\]

These formulas should be used as an audit oracle for the general closure-and-removal implementation.

They also explain why the rules can improve recognition. For \(r_i>r_j\),

\[
\mathbb E[c_j^{(1)}-c_i^{(1)}\mid r]
=
L(r_i-r_j)\sum_{k\ne i,j}(2r_k-1)>0.
\]

The comparison without rules has the same expectation with \(J\) replacing \(L\).

Increasing the number of independent comparisons raises the expected difference linearly, while the standard deviation grows approximately with the square root of their number. This is a mechanism for improving order recovery. It is not a guarantee about the outcome of a finite study.

# 5. Label-free information measures and calibration

## 5.1 Definitions

All measures in this section can be calculated without the truth table and without the reliability vector.

Let \(F_0\) denote the initial facts and \(F_1\) their closure under the four rules. Include class facts according to the supplied estimator.

Let

\[
C_b=\{a:(\mathrm{POS},a)\in F_b
              \text{ and }(\mathrm{NEG},a)\in F_b\},
\qquad b\in\{0,1\}.
\]

### M1. Reporters per reported atom

For an atom \(a\), define \(m_a\) as the number of distinct sources reporting either sign of \(a\).

\[
M_1=\frac{\sum_{a:m_a>0}m_a}{|\{a:m_a>0\}|}.
\]

Ignore unreported atoms in this measure. Retain the complete multiplicity histogram as an audit output.

### M2. Share of singly supplied reports

For report row \(u\), let \(s(u)\) be its signed atom. Let \(h(s)\) count initial suppliers of signed atom \(s\), including class facts.

\[
M_2=\frac1{N_{\rm rep}}
\sum_u \mathbf 1[h(s(u))=1].
\]

A report contradicted by another sign can still be singly supplied.

### M3. Direct conflicts

\[
M_3=|C_0|.
\]

### M4. Conflicts appearing only through rules

\[
M_4=|C_1\setminus C_0|.
\]

Also record

\[
M_{4a}=\#\{\text{reports implicated with rules but not without rules}\}.
\]

The extra measure distinguishes useful indirect comparisons from additional conflicts caused by an already visible disagreement.

### M5. Share of equal-degree source pairs

For the full estimator's degrees \(d_i^{(1)}\),

\[
M_5=\frac1{28}\sum_{i<j}\mathbf 1[d_i^{(1)}=d_j^{(1)}].
\]

Use exact comparisons.

### M6. Number of source pairs whose order changes

Let

\[
o_{ij}^{(b)}=\operatorname{sign}
(d_i^{(b)}-d_j^{(b)}).
\]

Define

\[
M_6=\sum_{i<j}\mathbf 1[o_{ij}^{(1)}\ne o_{ij}^{(0)}].
\]

A tie becoming a strict order, or the reverse, counts as a change.

Separately record strict reversals

\[
M_{6a}=\sum_{i<j}\mathbf 1[o_{ij}^{(1)}o_{ij}^{(0)}=-1].
\]

This avoids concealing a configuration in which all changes are tie resolutions.

## 5.2 Analytical reference for M5 and M6

Conditional on the reliability vector,

\[
D_{ij}\sim\operatorname{Binomial}(J,q_{ij}),\qquad
I_{ij}\sim\operatorname{Binomial}(L-J,q_{ij}),
\]

independently across source pairs and topic types.

For a source pair \(i,j\), the shared disagreement count between them cancels in their degree comparison.

Define

\[
X=\sum_{k\ne i,j}(D_{jk}-D_{ik}),
\quad
Y=\sum_{k\ne i,j}(I_{jk}-I_{ik}).
\]

Then the two degree-order signs are \(\operatorname{sign}(X)\) and \(\operatorname{sign}(X+Y)\).

An exact probability-generating expression for \(X\) is

\[
P_X(z)=
\prod_{k\ne i,j}
(1-q_{jk}+q_{jk}z)^J
(1-q_{ik}+q_{ik}z^{-1})^J.
\]

For \(Y\), replace \(J\) by \(L-J\).

Convolving the two coefficient arrays gives the full tie probability. Summing the products of their coefficients for sign-changing outcomes gives the order-change probability.

These formulas explain the measures. **The calibration procedure must use the observed label-free measures**, without substituting probabilities calculated from the actual hidden reliability vectors.

## 5.3 Frozen calibration grid

Use precisely these nine candidates.

| \(L\) \ \(J\) | 2 | 3 | 4 |
|---|---|---|---|
| 10 | (10,2) | (10,3) | (10,4) |
| 12 | (12,2) | **(12,3)** | (12,4) |
| 14 | (14,2) | (14,3) | (14,4) |

For each configuration generate 256 normal A worlds with pair indices \(0,\ldots,255\), in the calibration namespace and with the grid-specific prefixes specified in Section 3.

Use only A. Do not apply the eligibility test.

The generator necessarily uses its normal reliability and truth distributions. The calibration evaluator receives only the system inputs.

Measure the arithmetic mean of each per-world statistic.

## 5.4 Targets fixed in advance

| Measure | Permitted calibration mean |
|---|---:|
| M1, reporters per reported atom | 1.08–1.23 |
| M2, share singly supplied | 0.75–0.92 |
| M3, direct conflicts | 18–43 |
| M4, conflicts only through rules | 90–145 |
| M4a, newly implicated reports | 110–250 |
| M5, equal-degree pair share | 0.01–0.10 |
| M6, changed source-pair orders | 4–14 |
| M6a, strict reversals | 1–11 |

All endpoints are inclusive.

The targets ensure some direct evidence, substantially more indirect evidence, a high fraction of individually removable reports, and room for changes in source ordering.

The M5, M6 and M6a ranges are design judgments. Their suitability has not been empirically verified.

## 5.5 Selection rule

1. Reject a configuration if any of its eight calibration means lies outside its target interval.
2. Among the remaining configurations choose the one minimizing the following tuple, in ascending lexicographic order.

\[
\left(
|L-12|+2|J-3|,
\ |J-3|,
\ L,
\ J
\right)
\]

3. Lock the selected configuration for the normal study and all applicable gate settings.
4. Store the complete grid results, configuration, generator version and calibration seed convention.
5. If nothing fits, stop the study setup and report the failed measures for all nine candidates.

If nothing fits, my recommendation is to reconsider the target ranges or the generator in a new written protocol before producing study outcomes. Do not expand the grid adaptively while inspecting criterion results.

Neither a truth label, a correctness coin, a source reliability, an accuracy measurement nor a value of C2, C4 or K is permitted in the calibration decision.

# 6. Special settings and protection of normal runs

## 6.1 N1 — equally reliable sources

Replace `DrawReliabilities` with the constant vector

\[
R_s=775\qquad \text{for all }s.
\]

Keep the ordinary structure, rules, truth, features and independent error streams.

Every source is exchangeable. There can be degree differences in A and accuracy differences in B through sampling variation. There is no persistent source-specific reliability ordering.

Given any degree assignment learned in A, the expected difference between the B accuracies of any two sources is zero. This remains true under the eligibility condition because that condition is symmetric in the eight equally sized error tapes.

## 6.2 N3 — a structure-only estimator

Make no generator change.

The alternative estimator receives only the report structure, including row IDs and ordering if desired, and any fixed design constants. It cannot access polarities, content-derived conflict counts, the truth, the reliability sampler or the pair seed.

A useful intentionally arbitrary example is to rank sources by the first row in which they appear.

The assignment to slots in A is independent of named reliabilities. Its ordering is also independent of the source assignment to slots in B.

Thus an estimator using this information can obtain chance successes but has no systematic direction for predicting which named source will be more accurate in B.

Use a separate estimator interface for this setting.

## 6.3 N5 — mixture with no expected rule benefit

Draw one fair bit from `pair/mixture`.

- When the bit is zero, generate an N1 pair with the ordinary locked configuration.
- When the bit is one, draw ordinary differing reliabilities. Generate both worlds with the same \(L\) and with \(J=L\).

The second branch is a gate-only extension of the structural parameter domain. All topics are direct.

The four rules remain present and valid. OR and D remain populated.

On every all-direct topic, the closure either creates no conflict or duplicates a direct conflict on `r2`. Removing a report changes the conflict set with rules if and only if it changes the conflict set without rules.

Therefore the full and rule-free degrees are exactly equal for every source, in every world of this branch.

In the equal-reliability branch the expected K contrast is zero by source symmetry. In the differing-reliability branch it is identically zero.

The mixture indicator is determined by whether the reliability vector is constant. Conditioning on the supplied reliability vector therefore resolves the branch, preserving the intended conditional independence of A and B.

## 6.4 B1 — deliberately broken count leakage

Name the setting exactly:

```text
BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS
```

It uses the ordinary differing reliability vector and ordinary truth and error mechanisms.

Replace the normal balanced block schedule with the following one, separately in A and B.

Let \(h_s\in\{0,\ldots,7\}\) be the ascending reliability rank of source \(s\), with rank zero least reliable. Since the normal strata do not overlap, ranks are unique.

For each anonymous slot pair \(i,j\), let

\[
L_{ij}=L-7+h_{\mathrm{names}[i]}+h_{\mathrm{names}[j]}.
\]

In `BuildStructure`, replace the loop bound \(L\) by \(L_{ij}\), retaining \(J\) direct topics first and making all remaining topics indirect.

All grid points satisfy \(L_{ij}\ge J\).

The number of topics remains \(28L\), since the mean rank sum over source pairs is seven.

A source of rank \(h\) now has

\[
n_h=\sum_{k\ne h}(L-7+h+k)=7L-21+6h
\]

reports.

At the defaults the counts are

\[
63,\ 69,\ 75,\ 81,\ 87,\ 93,\ 99,\ 105.
\]

The broken setting therefore leaks the complete reliability order through counts in each world.

For a count-only estimator, use the degree

\[
d_s=\frac{n_s}{n_s+1}.
\]

Its source ordering is the reliability ordering. Before the negligible eligibility correction,

\[
\mathbb E[G\mid r]
=
\frac1{28}\sum_{i<j}|r_i-r_j|>0.
\]

Averaged over the specified strata, this value is 0.15.

This setting deliberately violates the structure–reliability independence requirement. It is a positive control for the gate's ability to detect that violation.

## 6.5 Protection of the normal path

Implement separate constructors.

```text
GenerateNormalPair(...)
GenerateGateN1Pair(...)
GenerateGateN5Pair(...)
GenerateBrokenB1Pair(...)
```

N3 uses `GenerateNormalPair` with a separate estimator.

The normal constructor:

- accepts only a locked grid configuration and a pair seed;
- has no gate-mode argument;
- calls a structure function whose signature contains no reliability input;
- asserts exactly \(7L\) reports per source;
- asserts exactly \(L\) topics and \(J\) direct topics per source pair;
- records the mode as `NORMAL`.

Place the B1 schedule builder in the gate module. The normal generator must have no dependency on it.

The study driver rejects any pair whose mode is not `NORMAL`, including a structurally plausible pair produced by a gate constructor.

An independently recomputed structural audit must also pass before the study accepts a generated pair.

# 7. Contract compliance and tests

## 7.1 External, randomly assigned reliabilities

**Construction.** Section 3.3 draws a new vector for each pair and hands it to both constructors. Section 3.7 uses exact integer thresholds.

**Tests.**

- Verify that the eight values occupy the eight specified strata exactly once.
- Verify the same named vector in A and B.
- Across 8,192 independent normal pair seeds, test the \(8\times8\) source-name-by-stratum table for uniform assignment using a permutation test of its Pearson statistic, with 9,999 independent reference permutations of the stratum assignment within each pair. Flag at \(p\le0.001\).
- Inject correctness draws \(R_s-1\) and \(R_s\) for both true and false atoms. Verify all four boundary outcomes.
- Verify exact thousandth serialization and restoration.

The fixed N1 vector and purposely broken B1 schedule have separate expected results.

## 7.2 Independence of the whole structure

**Construction.** `BuildStructure` consumes only the three structure streams, fixed constants and the configured \(L,J\). It completes before truth and report content are constructed.

More formally, let \(U_S\) denote the complete structure-stream inputs, \(U_T\) the truth and feature inputs, \(U_E\) the error tapes, and \(R\) the external vector. Then

\[
\mathcal S=f(U_S,L,J),
\qquad
U_S\perp(U_T,U_E,R).
\]

This is independence of the entire random structure.

The ordered polarity vector also has the same marginal distribution for every realized normal structure. Each block has a fresh fair truth bit, and its two reports are correct independently conditional on their reliabilities. Changing a predicate orientation or topic identity does not change this law. Relabeling slots permutes an exchangeably assigned reliability vector.

**Tests.**

For 1,024 normal pair seeds, preserve both structure stream inputs and replace, one at a time:

1. the entire relation truth table by its complement;
2. the truth table by all zeros;
3. the truth table by all ones;
4. the reliability vector by its reverse assignment;
5. the reliability vector by eight equal values;
6. every report error tape by a predetermined different tape;
7. the class allocation and feature noise.

Require the canonical structure bytes, complete block table, all per-source counts, overlaps, roles, row order and row IDs to be identical in every intervention.

Additionally, instrument `BuildStructure` so that an attempted read of a forbidden input or stream fails immediately.

These tests examine the whole joint output of the structural procedure.

## 7.3 Exchangeability and fresh B structure

**Construction.** The independent uniform slot permutation treats every source name symmetrically. Every slot participates in the same number of direct and indirect comparisons. All reliability assignments are independent of these permutations.

Given the structure, the distribution of the named reliability vector remains exchangeable.

**Tests.**

- Exhaustively enumerate the 40,320 slot permutations for one fixed topic and predicate schedule. Each named source must occupy each slot exactly 5,040 times.
- Verify that both worlds use their own structure stream names.
- Override the A structure streams and verify byte-identical B structure.
- Override the B structure streams and verify byte-identical A structure.
- Confirm exact per-source-pair topic counts in both worlds.

A fixed or reused topic permutation would fail the intervention or stream-access checks.

## 7.4 Only reliabilities shared between A and B

| Quantity | Status | Reason |
|---|---|---|
| Source names | Fixed | Required to transfer learned degrees |
| Named reliability vector | Shared random quantity | Intended transfer mechanism |
| Entity names and count | Fixed vocabulary | No shared entity state |
| Class names and count | Fixed vocabulary | No shared class assignments |
| Relation names and count | Fixed vocabulary | No shared topic truth |
| Rule templates | Fixed theory | The same valid reasoning task is applied twice |
| Prototypes and sigma | Fixed measurement model | No sampled feature information is transferred |
| Class assignments | Fresh per world | Separate shuffled allocations |
| Feature noise | Fresh per world | Separate random draws |
| All relation truth values | Fresh per world | Independent topic bits |
| Report structure | Fresh per world | Separate topic and source permutations and predicate draws |
| Report errors | Fresh per world | Separate per-source error streams |
| Derived statements | Recomputed per world | No facts carried from A into B |

A fixed vocabulary and theory specify the population of possible worlds. Their reuse supplies no sampled evidence about B.

For normal worlds,

\[
P(A,B\mid R)=P(A\mid R)P(B\mid R).
\]

**Tests.**

Instrument all random-stream requests during world construction. Require disjoint A and B stream names. Independently override every A world stream and verify unchanged canonical B output, excluding audit records describing the intervention. Repeat in the other direction.

Check that neither world constructor accepts the other world's generated state.

## 7.5 Independent errors

**Construction.** There is one uniform correctness trial for every report, using separate streams per source and world. No report content is used in generating another report.

The two reports on a topic share its truth. Their errors are independent conditional on the supplied reliability vector.

**Tests.**

- Check exactly one error draw per report.
- Override one source's error tape. Only that source's report polarities may change.
- Override one designated correctness draw across its threshold. Exactly one polarity must change.
- With injected fixed reliabilities, generate a separate diagnostic sample and test within-source adjacent error independence and between-source same-topic error independence using the known correctness indicators.

For the statistical diagnostic use 4,096 worlds, the 8 adjacent-error tests and the 28 source-pair tests. Use two-sided Fisher exact tests on disjoint adjacent pairs within a source and matched topics between sources. Apply Holm correction at familywise level 0.01.

These diagnostics use scoring information only for generator verification, never for calibration.

## 7.6 Positive report counts by construction

**Construction.** Every source appears in seven slot pairs, each with \(L\) topics. Normal counts are \(7L\ge70\).

The N5 all-direct branch has the same count. B1 has minimum count \(7L-21\ge49\).

**Test.** For every generated world recompute counts from the final report rows, including every source name in the count table. Require the exact mode-specific formula. Any missing source fails generation.

No coverage rejection is permitted.

## 7.7 Independence of reporter multiplicity and truth

For either reportable predicate \(p\in\{0,1\}\) and any fixed ordered pair \((x,y)\),

\[
m_{p,x,y}\in\{0,1,2\}
\]

is determined exclusively by structure. Its truth is the separately drawn fair state of \((x,y)\).

Hence

\[
\Pr(T=1\mid m=k)=\frac12
\]

for every multiplicity having positive probability. The never-reported predicate `r2` has multiplicity zero and the same truth distribution.

### Deterministic test

For each of all nine grid configurations and for 128 normal seeds:

1. Generate and serialize the structure.
2. Construct the complete per-atom multiplicity vector, including zeros.
3. Repeat with every relation state flipped.
4. Repeat with all states true.
5. Repeat with all states false.
6. Repeat with a truth table setting precisely the currently selected topics to true.
7. Repeat with the complementary truth table.

In all cases regenerate from the same structure streams while injecting the specified truth table. Require byte-identical structures and multiplicity vectors.

The last two interventions explicitly challenge a procedure that consults truth when choosing topics or allocating overlaps.

### Statistical test

Use 4,096 independent normal worlds from a diagnostic seed namespace disjoint from calibration and study seeds.

For each predicate `r0` and `r1` separately, collect all 462 ordered entity pairs per world, including unreported atoms. This provides 1,892,352 atom observations per predicate.

Build the following table for each predicate.

| Reporter count | False | True |
|---|---:|---:|
| 0 | \(n_{00}\) | \(n_{01}\) |
| 1 | \(n_{10}\) | \(n_{11}\) |
| 2 | \(n_{20}\) | \(n_{21}\) |

Use the Pearson independence statistic with two degrees of freedom, and reject if its upper-tail probability is at most 0.005 for either predicate.

The familywise nominal size is at most 0.01 by Bonferroni correction. The asymptotic approximation has ample expected cell counts. For an exact implementation, use the conditional multivariate hypergeometric distribution of the true counts given the row totals and total true count, with the Pearson statistic as the tail ordering.

Within either predicate, different topics have independent truth bits conditional on the entire structure. Dependence between the two predicate tests is harmless under the correction.

Report the true shares by multiplicity as well as the test results.

The test includes zero-report atoms because a leak may occur in selecting topics even when overlap among selected atoms appears unbiased.

## 7.8 Rule validity

**Construction.** The three atoms belonging to a topic receive the same state before report content is generated.

**Tests.**

For every world:

1. Enumerate all 1,848 ground rules.
2. Evaluate each premise and conclusion against the complete truth table.
3. Require that every correct premise has a correct conclusion.
4. Construct the complete set of correct signed facts and close it under the rules.
5. Require that the closure contains no incorrect signed fact and no conflict.

Also test small manually constructed single-topic inputs against the four-row implication table in Section 4.

## 7.9 Rejection, eligibility and bounded attempts

**Construction.** The generator proposes each world exactly once. There is no rejection based on coverage, truth prevalence, report content, class fitting, conflict counts or source degrees.

The uniform-integer subroutine has the independent 64-attempt bound described in Section 3.2. Exhaustion stops the run.

For the study, write \(E_B\) for the eligibility event and \(\mathcal S_A,\mathcal S_B\) for the structures.

At fixed \(r\),

\[
P(E_B\mid \mathcal S_A,\mathcal S_B,T_A,T_B,r)
=
1-\prod_s r_s^{7L}-\prod_s(1-r_s)^{7L}.
\]

This does not depend on either structure or either truth table.

Indeed, with one error tape per source, eligibility depends only on whether the first \(7L\) correctness indicators of each B tape are collectively all equal.

Consequently the normal structures retain their joint distribution independently of the truth and reliabilities after selection. The selected reliability distribution is technically reweighted by eligibility, but this reweighting is independent of structure.

Conditional independence of A and B also survives selection since eligibility concerns B alone.

In B1 the eligibility expression uses the mode-specific counts \(n_s\). Its intentional dependence between structure and reliability already exists before selection and is confined to the broken control.

**Tests.**

- Force every B report correct and verify rejection.
- Force every B report wrong and verify rejection.
- Force exactly one correct report and verify acceptance.
- Force exactly one wrong report and verify acceptance.
- Repeat each case across changes in topic allocation, predicate orientation and truth.
- Verify that all proposed seeds appear exactly once in the study ledger.
- Inject a random-integer stream that forces 64 rejected words and verify a fatal error without seed substitution.

## 7.10 Reproducibility

**Construction.** All randomness has a named stream, a specified byte representation and a specified consumption order. There is no reliance on process-global RNG state, hash-map iteration order or platform-dependent floating-point comparisons in report generation.

**Tests.**

- Generate the same pair twice and compare canonical bytes for every table.
- Generate A before B and B before A. Outputs must agree.
- Generate pairs in ascending and descending seed order. Match by seed and require equality.
- Generate serially and in parallel. Match by seed and require equality.
- Change only the truth stream and require byte-identical structure.
- Change only the externally supplied reliability vector and require byte-identical normal structure.
- Change only one error stream and require all other sources' rows to remain identical.
- Preserve a small collection of canonical outputs and their SHA-256 digests as versioned regression fixtures after the first verified implementation.

# 8. Which wrong systems could still pass

The three criteria test different properties, but none uniquely identifies an implementation.

| Alternative or faulty system | C2 | C4 | K | Reason |
|---|---|---|---|---|
| Report-count estimator | Zero expected direction in normal worlds | No systematic gain | Zero if unchanged by rules | All normal counts are equal |
| Row-order or source-name estimator | Chance | Chance | No systematic gain | Names and slots have independent reliability assignments |
| Always equal degrees | Exactly zero | Exactly zero learned-versus-shuffled difference | Zero | Every reassignment is identical |
| Always trust POS more | No persistent source ordering | No expected polarity advantage | No systematic gain | Truth is fair and errors are polarity symmetric |
| Only count direct disagreements | Can pass | Can pass | Zero if rules ignored | Direct disagreements already contain reliability information |
| Count all disagreements by matching entity pairs | Can pass | Can pass | Depends on whether the implementation changes behavior when rules are supplied | The fixed theory permits a specialized shortcut |
| Count conflicts without individual removal | Can pass in some implementations | Can pass | Can pass | The specially isolated topics make certain removal shortcuts equivalent to the intended estimator |
| Apply a strictly increasing transformation to every degree | Same G | Same ranking behavior here | Same G contrast | The criteria primarily measure ordering |
| Assign scores using only agreement or number of supporters | No degree recognition by itself | May produce good absolute AUC | No transfer advantage if degree reassignment has no effect | Absolute ranking quality and the estimated contribution are different quantities |
| Use B's own content to estimate source reliability | Could pass | Could pass | Could pass if the rule comparison is also contaminated | Leakage across the prescribed training and evaluation boundary |
| Access scoring truth | Can pass | Can pass | Can be made to pass | An input-isolation failure |
| Deliberately exploit report counts in B1 | Expected to pass | May pass | Depends on implementation | Intended broken-control behavior |

Several specific concerns deserve emphasis.

### A specialized disagreement estimator can pass all three

An implementation could group reports by ordered entity pair, compare their signs, and count disagreements. It could restrict comparisons to identical predicates when rules are absent.

For this world family that calculation reproduces the intended implication counts exactly. It need never implement general Datalog closure or report removal.

A separate collection of small logical correctness tests is therefore essential if the study is supposed to validate the general implementation of the estimator.

### A poorly calibrated degree scale can pass

C2 uses only source order. In these worlds, the OR and D scores involve maxima of source degrees and single-premise propagation. A strictly increasing transformation preserves both statement ordering and ties.

The study can establish useful relative ordering without establishing a probabilistic interpretation of degree magnitudes.

### Direct disagreement already carries signal

At the default configuration each source has 21 direct comparisons. A system that ignores all indirect evidence may still achieve positive C2 and C4.

K is the criterion that asks whether the rules provide additional recognition. Its measured effect may be small if the direct estimator is already accurate enough.

The design ensures extra independent information is available. Whether the intended estimator extracts enough of that information at the planned study size is an empirical question.

### Gate controls require repeated trials

A single positive C2, C4 or K value can occur by chance under a null. The generator cannot determine the acceptable false-positive rate or the statistical decision procedure.

Those decisions belong to the study protocol.

# 9. Limitations, weakest point and owner decisions

## 9.1 What the worlds cannot show

This family cannot establish performance under:

- unequal or sparse report coverage in normal worlds;
- strongly imbalanced truth prevalence;
- systematic source-specific sensitivity and specificity;
- dependent errors, copying or collusion;
- topic specialization or source–topic selection effects;
- changing reliability between A and B;
- incorrect or incomplete logical rules;
- multi-premise inference and long derivation chains;
- logical cycles, interacting derivations or alternative proofs spanning topics;
- rules connecting uncertain class evidence to reported relations;
- meaningful calibration of numerical degree magnitudes;
- arbitrary relational theories.

The exclusion of these effects is deliberate. Each introduces additional mechanisms that can obscure the particular transfer and rule-contribution questions.

## 9.2 Weakest point

**The weakest point is the semantic simplicity of D.**

Every derived statement is a translation of a report into a common predicate. The rules combine evidence by taking the best available derivation, and they reveal disagreements that are hidden from direct atom matching.

However, they add no new uncertainty about the logical relation between premise and conclusion. No derived statement requires two premises to be simultaneously correct.

As a result, OR and D provide related views of the same independent report errors. Their AUCs are statistically dependent, and they should never be treated as independent observations when calculating uncertainty.

I recommend reporting both component AUC contrasts separately alongside their prescribed mean, and treating the pair of worlds as the sole sampling unit for inference.

## 9.3 Decisions for the owner

| Decision | Recommendation |
|---|---|
| Interpretation of structure independence | Adopt independence of the whole structure from the external reliability vector, all truth tables and all content-generating random inputs, as stated at the beginning |
| Scientific scope | Describe the first study as reliability transfer through logically redundant relational descriptions |
| Default configuration | Start from \(L=12,J=3\), subject to the frozen calibration procedure |
| Reliability population | Use the eight stratified, jittered reliabilities exactly as specified |
| Study size | Predeclare 200 proposed pairs and report the actual eligible count |
| Gate size and significance | Predeclare independently of generator calibration, with the pair as the sampling unit |
| C4 random reassignment | Average over all 40,320 permutations if runtime permits, otherwise use a predeclared independent sample of permutations shared across comparisons |
| Treatment of failed class fits | Retain the world and follow the supplied no-class-evidence convention |
| Generator verification failures | Stop and diagnose them before study execution |
| Future extension | Add a separate world family with valid multi-premise signed rules after evaluating the present family under its declared scope |

For C4, including the identity among the 40,320 assignments gives the uniform random reassignment expectation. If sampled permutations are used, their randomness should have its own named study-analysis stream, outside every generator stream.

## 9.4 Final recommendation

Implement this construction as a small, independently auditable generator with a general estimator and an independent disagreement-count reference oracle.

The proposed defaults yield 672 reports, 588 distinct reported atoms, approximately 148 conflicted atoms after closure, and approximately 178 reports newly implicated through indirect comparisons. Expected correct and wrong statement counts are substantial in both OR and D, without consulting the truth during topic selection.

The generator's analytical properties support the intended experiment. The calibration targets, observed ranking changes, computational cost and statistical power remain to be verified before any study conclusions are drawn.
