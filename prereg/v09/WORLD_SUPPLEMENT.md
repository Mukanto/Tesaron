1. Twenty entities replace sixteen, leaving room for agreement without inference.
2. The eight sources form four randomly matched pairs.
3. Each pair reports on forty common atoms in each world.
4. Two randomly chosen pairs contain a copier, with a randomly chosen direction.
5. Each copier has its own copying probability, shared between the two worlds.
6. A copied report repeats the original's sign, including its mistakes.
7. All reports receive independent personal error trials before any copying takes place.
8. Thirty-two additional reports preserve unequal coverage without introducing other agreements.
9. The reference uses each source's expected accuracy over its complete reporting schedule.
10. A matched version switches copying off while preserving every other random input.

# Tesaron v0.9 — World specification supplement

**Generator version `WORLD-SPEC-3`**

This supplement amends the v0.7 world specification used in v0.8. All passages not explicitly amended remain in force, including the inherited primitives in Appendix A, the eight rules, the scoring system, the definitions of \(G\) and \(\Delta\), and the study seed schedule.

The normal configuration is locked at \(g=2,\ J=40\), with 1,000 proposed world pairs. There is no new configuration search.

Three decisions are part of this specification. Coverage is unequal and persists between worlds. Common atoms occur exclusively outside complete rule checks. The uniform copying probability is implemented on an explicitly specified finite grid.

## 1. Parameters and vocabulary

*Amends §§1, 2.1, 3.1, 3.5, 3.6 and 4.1.*

All comparisons below use the locked v0.7 configuration, rather than its provisional defaults.

| Quantity | v0.7 | v0.9 |
|---|---:|---:|
| Proposed study pairs | 200 in the original parameter table | 1,000 |
| Entities | 16 | 20 |
| Groups of four | 4 | 5 |
| Active groups | 2 | 2 |
| Possible second arguments per entity | 15 | 19 |
| Selected second arguments per active entity | 14 | 14 |
| Ordered entity pairs | 240 | 380 |
| Class atoms | 32 | 40 |
| Relation atoms | 1,200 | 1,900 |
| All atoms | 1,232 | 1,940 |
| Independent relation truth bits | 720 | 1,140 |
| Ground rule instances | 1,920 | 3,040 |
| Feature rows | 128 | 160 |
| Matched source pairs | — | 4 |
| Copying pairs | — | 2 |
| Meaning of \(J=40\) | Total double-reported atoms | Common atoms per matched pair |
| Total double-reported atoms | 40 | 160 |
| Single-reporter E atoms | 32 | 32 |
| Total E atoms \(T_e\) | 72 | 192 |
| Total E reports \(Q\) | 112 | 352 |
| Unused ordered pairs outside R and E | 0 | 20 |

Twenty is the smallest multiple of four that accommodates 168 R topics, 160 common topics and the original 32 singly reported E topics on distinct ordered entity pairs.

Use entities `e00` through `e19` and feature identifiers `F000` through `F159`. Replace every entity iteration bound `0..15` with `0..19`, and every group iteration bound `0..3` with `0..4` when iterating over all groups. Within-group loops remain unchanged.

Canonical entity pairs are in increasing numeric order of first argument, then second argument, excluding equal arguments.

The truth construction is unchanged on this enlarged vocabulary. For every ordered pair draw three independent fair bits \(a,b,d\), in that order, and set

\[
r_0=a,\quad r_1=a\oplus c(x),\quad
r_2=b,\quad r_3=d,\quad r_4=b\oplus d.
\]

All eight signed rules retain their original order and meaning.

## 2. Reporting arrangements

*Replaces the affected portions of §§2.2, 3.4, 4.3 and 7.6.*

### 2.1 Arrangements C and R

Preserve the complete v0.7 source-role schedules, canonical report keys and placement algorithms.

C uses the first two groups. For each of their eight entities select 14 of the 19 possible second arguments by the existing shuffle-and-prefix procedure. Five second arguments per active entity are omitted.

R uses the first 168 entries of the shuffled list of 380 ordered entity pairs.

Every source supplies 28 C reports and 63 R reports. Each therefore has 91 core reports.

C may overlap either R or E in ordered entity pairs. Its predicates remain disjoint from theirs.

### 2.2 Arrangement E

Replace the old arbitrary two-reporter construction.

Of the 212 ordered pairs outside R, use 192 for E. Each carries `r2` alone.

- On 160 topics, the two reporters are the members of one matched source pair. Each matched pair receives exactly 40 topics.
- On 32 topics, exactly one source reports.
- The remaining 20 ordered pairs carry no reports of `r2`, `r3` or `r4`.

There are no other reports.

The unequal single-reporter coverage slots, in increasing order, are

\[
(0,1,2,3,5,6,7,8).
\]

Assign these slots to source names by one independent uniform permutation shared between A and B.

The total report counts are consequently a random permutation of

\[
(131,132,133,134,136,137,138,139).
\]

For comparison, the locked v0.7 counts were

\[
(91,95,99,103,107,111,115,119).
\]

The mean changes from 105 to 135 and the population standard deviation from \(\sqrt{84}\) to \(\sqrt{7.5}\).

All eight counts remain distinct. The count-only control retains eight possible ranks. Its range of coverage differences is smaller, and coverage now persists between worlds. Persistence gives every source the same denominator in both reliability calculations.

### 2.3 Logical status of common atoms

In A, no common atom participates in a complete rule check. Although `r2` occurs in rule bodies, `r3` is absent on every E topic.

The same holds in B. An E atom contributes to OR as follows.

| Reports | OR statements | Scores |
|---|---|---|
| Both correct | One correct | Maximum reporter degree |
| Both wrong | One wrong | Maximum reporter degree |
| Different signs | One correct and one wrong | Each sign receives its reporter's degree |

Neither polarity supplies a derivation. No E atom enters D, changes a derivation score elsewhere or changes eligibility.

Copying can therefore affect OR directly. Its effect on D passes entirely through the degrees learned in A.

## 3. Features and class evidence

*Amends §§2.6 and 3.6.*

Each of the five groups contains two entities of each true class. Generate its class allocation, flip and feature rows by the original procedures.

There are always ten entities near each observed prototype. The feature multiset contains five balanced groups instead of four. The numerator and denominator bounds in the PCM stability argument scale together. The original separation, convergence and membership bounds therefore hold unchanged.

In particular,

\[
u_{\rm near}>0.9992,\qquad 0<u_{\rm far}<0.01.
\]

Use the original numerical implementation, stopping condition and thresholds. The exact max-min formula continues to govern scores for every estimator.

With \(F\sim\mathrm{Binomial}(5,1/4)\), the class accounting becomes

| Quantity | A | B |
|---|---:|---:|
| Admitted or initial class facts | 20 | 40 |
| Wrong class facts | \(4F\) | 20 |
| Expected wrong facts | 5 | 20 |
| Standard deviation of wrong count | \(\sqrt{15}\) | 0 |
| Expected wrong share | 0.25 | 0.50 |
| Expected wrong facts in active groups | 2 | 8 |

In B, \(4F\) wrong facts are near facts and \(20-4F\) are far facts.

The two active groups retain their original distribution. C has the same number of topics and the same distribution of class observation errors as before.

## 4. Random streams

*Amends §3.2.*

The exact SHAKE256 input is

```text
ASCII("WORLD-SPEC-3")
byte(0)
16-byte unsigned big-endian pair seed
byte(0)
ASCII(namespace)
byte(0)
ASCII(stream_name)
```

Retain the namespace, prefix, independent cursor, intervention, `UniformBelow`, `Bit`, `Shuffle` and fatal exhaustion conventions of §3.2 and Appendix A.

The normal study uses namespace `study` without a prefix. The equal-reliability gate uses namespace `gate` and prefix `N1/`. Diagnostic streams retain their test-identifier prefix.

The matched copying-off construction uses precisely the same namespace, prefix, version and seed as its copying-on counterpart. Never incorporate the on/off switch into a stream name or stream input.

### 4.1 Stream changes

Here `W` is replaced with `A` or `B`.

| Stream | Status and purpose |
|---|---|
| `pair/structure/matching` | New. Uniform source matching |
| `pair/structure/extra-sources` | New. Shared coverage-slot assignment |
| `pair/copy/selection` | New. Selection of two copying pairs |
| `pair/copy/direction` | New. Direction within each selected pair |
| `pair/copy/probability` | New. Copying probability numerators |
| `W/copy/decisions` | New. Common-atom copying trials |
| `W/structure/extra-sources` | Retired |
| `W/structure/extra-topics` | Retained. Now permutes 212 available topics for the new E construction |
| `W/structure/relation-topics` | Retained. Now permutes 380 ordered pairs |
| `W/structure/class-topics` | Retained. Now selects from 19 possible second arguments |
| `W/structure/row-order` | Retained. Now permutes 1,080 reports |
| `W/truth/classes` | Retained. Five group allocations |
| `W/truth/relations` | Retained. 1,140 base bits |
| `W/features/flips` | Retained. Five group flips |
| `W/features/noise` | Retained. Twenty residual permutations |
| `W/errors/extra/s0` through `W/errors/extra/s7` | Retained. Personal trials for all new E reports, including reports subsequently copied |

All remaining applicable v0.7 streams retain their names and meanings. In particular, reliability sampling, C and R assignments, R orientations and indexed core error trials are unchanged.

### 4.2 Copying probability representation

Use

\[
L=2^{64}-1=18446744073709551615.
\]

Read an unsigned 64-bit word as eight consecutive stream bytes in big-endian order. Denote this operation by `Word64`.

Draw \(K\) by one `Word64` call and represent the copying probability exactly as

\[
c=\frac K L.
\]

This is uniform on the \(2^{64}\) equally spaced representable probabilities including zero and one. Its mean is exactly \(1/2\).

A continuing real uniform distribution and an always-rational exact reference cannot both be implemented literally. This finite uniform distribution resolves that conflict. Its distribution function differs from the continuous uniform distribution by at most \(2^{-64}\).

For each copying trial draw an independent integer uniformly from \(0,\ldots,L-1\).

```text
CopyTrial(rng):
    for attempt in 1..64:
        q = Word64(rng)
        if q < L:
            return q
    fatal exhaustion
```

Copy exactly when `q < K`. Thus \(K=0\) never copies, \(K=L\) always copies, and the conditional copying probability is exactly \(K/L\).

Use arbitrary-precision integer arithmetic for reference calculations. Never convert \(K/L\) to floating point for generation or comparison.

## 5. Construction algorithm

*Replaces §§3.3, 3.4 E construction, 3.7 and 3.8. Amends §§7.1–7.5.*

All ranges below are inclusive unless expressed as half-open slices.

### 5.1 Shared structure

The structure constructor receives only the seed, namespace, prefix and locked structural parameters.

```text
BuildSharedStructure(seed):
    names = Shuffle(stream("pair/structure/matching"),
                    [0,1,2,3,4,5,6,7])

    pairs = []

    for b in 0..3:
        i = names[2*b]
        j = names[2*b+1]
        append (min(i,j),max(i,j)) to pairs

    pairs = sort_lexicographically(pairs)

    slots = [0,1,2,3,5,6,7,8]

    names = Shuffle(stream("pair/structure/extra-sources"),
                    [0,1,2,3,4,5,6,7])

    for t in 0..7:
        extra[names[t]] = slots[t]

    return (pairs,extra)
```

Pair identifier \(b\) is the zero-based index in the sorted list. The matching is uniform over the 105 possible perfect matchings. Each matching has exactly \(4!2^4=384\) preimages in the source permutation.

### 5.2 World-specific structure

Use the original `BuildC` with the enlarged entity range. Use the original `BuildR`, replacing its extra-topic slice with `topics[168:380]`.

```text
BuildE(seed,W,available,pairs,extra):
    topics = Shuffle(stream(W + "/structure/extra-topics"),
                     available)

    rows = []
    blocks = []

    for b in 0..3:
        (i,j) = pairs[b]

        for t in 0..39:
            (x,y) = topics[40*b+t]

            append (i,r2(x,y),EXTRA) to rows
            append (j,r2(x,y),EXTRA) to rows
            append (E,x,y,i,j) to blocks

            record private link (b,t,x,y,i,j)

    u = 160

    for s in 0..7:
        for t in 0..extra[s]-1:
            (x,y) = topics[u]
            u += 1

            append (s,r2(x,y),EXTRA) to rows
            append (E,x,y,s,-) to blocks

    assert u == 192

    return (rows,blocks)
```

A loop with zero requested iterations consumes no random values and appends nothing.

Construct and concatenate C, R and E rows and blocks in that order. Shuffle all rows using `W/structure/row-order`. Assign identifiers `R0000` through `R1079` in final order. Resolve the private links to these identifiers.

Do not sort the public reports again.

Complete both world structures before drawing any reliability, copying habit, truth, feature or personal error value.

### 5.3 Persistent copying habits

```text
DrawHabits(seed,pairs):
    order = Shuffle(stream("pair/copy/selection"),
                    [0,1,2,3])

    active = sort_ascending(order[0:2])

    direction_rng = stream("pair/copy/direction")
    probability_rng = stream("pair/copy/probability")

    for b in active, in increasing order:
        (i,j) = pairs[b]

        if Bit(direction_rng) == 0:
            original[b] = i
            copier[b] = j
        else:
            original[b] = j
            copier[b] = i

        K[b] = Word64(probability_rng)

    return (active,original,copier,K)
```

Inactive pairs have neither a direction nor a probability draw.

Selection is uniform over the six possible sets of two matched pairs. Directions are independent fair choices. The two probability draws are independent.

All these random inputs are independent of personal reliabilities and coverage.

### 5.4 Personal reports and copying

Let \(R_s\) denote the original v0.7 reliability in integer thousandths and \(r_s=R_s/1000\).

Generate every personal report using the original §3.7 procedure, including the canonical core trial indexing, the final-row-order E trials and the comparison `v < R[s]`.

Retain every personal sign and its trial privately. At this stage no reports have been copied.

```text
ApplyCopying(seed,W,own,links,habits,enabled):
    q_rng = stream(W + "/copy/decisions")
    final = copy(own)

    for b in habits.active, in increasing order:
        for t in 0..39:
            q = CopyTrial(q_rng)

            would_copy = (q < K[b])
            used = enabled AND would_copy

            o = row_id(b,t,original[b])
            s = row_id(b,t,copier[b])

            if used:
                final[s].sign = own[o].sign

            record private trial (b,t,q,would_copy,used)

    return final
```

Exactly 80 copying trials are consumed per world, including in the matched copying-off construction. Inactive pairs consume none.

The original's personal report is always used as the copying input. Copying takes place even when the two personal reports already agree. Such cases count as copying decisions.

### 5.5 Pair assembly

```text
GenerateNormalPairV3(seed,locked):
    require version == WORLD-SPEC-3
    require mode == NORMAL
    require (g,J) == (2,40)

    shared = BuildSharedStructure(seed)

    structure_A = BuildStructure(seed,"A",shared)
    structure_B = BuildStructure(seed,"B",shared)

    R = DrawReliabilities(seed)
    habits = DrawHabits(seed,shared.pairs)

    for W in ["A","B"]:
        truth = BuildTruth(seed,W)
        features = BuildFeatures(seed,W,truth.class_of)

        own = FillPersonalReports(seed,W,structure_W,truth,R)

        construct copying-on and copying-off reports
        from the same own reports and copying trials

    compute both reference vectors

    return paired outputs
```

The matched versions may be constructed in one pass by retaining `own` as the copying-off result.

The two worlds share source names, personal reliabilities, matching, coverage slots and copying habits. All topic placements, role placements, orientations, truth inputs, measurement errors, personal errors, copying trials and final permutations are fresh.

An atom may happen to recur in A and B. Its truth and reporting trials are generated afresh.

## 6. True reliability and the matched reference

*Replaces the reliability interpretation in §§2.1, 3.8 and 7.1.*

Distinguish personal reliability \(r_s\) from the reliability of published reports \(\rho_s\).

For an original or an inactive source,

\[
\rho_s=r_s.
\]

For a copier \(s\) whose original is \(o\), the expected accuracy on a common atom is

\[
(1-c)r_s+cr_o.
\]

There are exactly 40 such reports among \(n_s=131+\operatorname{extra}[s]\) reports. Hence

\[
\boxed{\rho_s=r_s+\frac{40c}{n_s}(r_o-r_s)}.
\]

The exact integer fraction for implementation is

\[
\boxed{
\rho_s=
\frac{n_sLR_s+40K(R_o-R_s)}
     {1000n_sL}
}.
\]

Reduce by the positive greatest common divisor. Store the denominator as a positive integer. Use exact cross-multiplication for comparisons.

The reference uses this vector in both A and B. It is computed from generating probabilities, without conditioning on realized copying frequencies or realized correctness.

In the matched copying-off world,

\[
\rho^{\rm off}_s=R_s/1000
\]

for every source.

The reference can therefore improve or worsen a copier's degree when copying is enabled. The personal reliability of the original never changes.

The scoring reference receives only the applicable eight rational degrees. It receives no copying instructions or common-atom-specific weights.

### Independence qualification

The independence requirements apply to the externally sampled personal reliability vector. Matching, coverage and copying habits are independent of that vector.

Published-report reliability is a derived quantity. It necessarily depends on direction, copying probability and the copier's report count. Independence of these quantities from the resulting \(\rho\) would contradict the required reliability formula.

## 7. Expected counts

*Replaces the affected accounting in §§2.2–2.5 and 2.7.*

All expectations are unconditional, before eligibility. The normal personal-reliability distribution retains

\[
\mu=0.775,\quad
\overline g=0.59875,\quad
\overline b=0.04875,\quad
\overline q=0.3525.
\]

### 7.1 Structural counts

| Quantity | Locked v0.7 | v0.9 |
|---|---:|---:|
| C topics | 112 | 112 |
| R topics | 168 | 168 |
| C reports | 224 | 224 |
| R reports | 504 | 504 |
| E reports | 112 | 352 |
| All reports | 840 | 1,080 |
| Distinct reported atoms | 800 | 920 |
| Singly reported atoms | 760 | 760 |
| Doubly reported atoms | 40 | 160 |
| Unreported relation atoms | 400 | 980 |
| Mean reporters per reported atom | \(840/800\) | \(1080/920\) |
| Mean reporters per relation atom | \(840/1200\) | \(1080/1900\) |
| Expected true reported atoms | 400 | 460 |
| Expected rows concerning true atoms | 420 | 540 |
| Expected correct reports | 651 | 837 |
| Expected wrong reports | 189 | 243 |

The last two expectations are unchanged by switching copying off. Random direction and independent assignment of personal reliabilities preserve mean accuracy.

### 7.2 Agreement accounting

There are 80 common atoms in inactive pairs and 80 in active pairs.

For an active pair, conditional on \(c\), the probability of disagreement is

\[
(1-c)\overline q.
\]

A copied original is correct with unconditional probability \(\mu\). Averaging over copying probabilities makes the 160 common atoms equivalent **for first moments only** to 120 independent double reports and 40 repeated single reports.

| Common-atom outcome | Copying on | Copying off |
|---|---:|---:|
| Both correct | 102.850 | 95.800 |
| Both wrong | 14.850 | 7.800 |
| Disagreement | 42.300 | 56.400 |
| Agreement | 117.700 | 103.600 |
| Actual copies | 40.000 | 0 |
| Copies changing the personal sign | 14.100 | 0 |

The shared probability within an active pair induces dependence between its copying decisions after integrating over \(c\). These first moments do not justify an independent-binomial variance calculation.

### 7.3 OR, D and conflicts

Write \(U=760\). Copying-on expectations for OR are

\[
E[\mathrm{OR}_{\rm correct}]
=U\mu+120(1-\overline b)+40\mu,
\]

\[
E[\mathrm{OR}_{\rm wrong}]
=U(1-\mu)+120(1-\overline g)+40(1-\mu).
\]

For copying off, replace the 120 independent and 40 repeated contributions with 160 independent contributions.

| Quantity | Copying on | Copying off |
|---|---:|---:|
| Correct OR | 734.150 | 741.200 |
| Wrong OR | 228.150 | 235.200 |
| Total OR | 962.300 | 976.400 |
| Correct D, C near | 16.170 | 16.170 |
| Wrong D, C near | 31.570 | 31.570 |
| Correct D, C weak | 9.030 | 9.030 |
| Wrong D, C weak | 55.230 | 55.230 |
| Correct D, R | 24.822 | 24.822 |
| Wrong D, R | 46.242 | 46.242 |
| **Correct D** | **50.022** | **50.022** |
| **Wrong D** | **133.042** | **133.042** |
| **Total D** | **183.064** | **183.064** |
| Direct conflicts in A | 42.300 | 56.400 |
| C conflicts in A | 47.740 | 47.740 |
| R conflicts in A | 71.064 | 71.064 |
| All conflict atoms in A | 161.104 | 175.204 |
| Singly supplied reports in A | 844.600 | 872.800 |
| Fraction singly supplied in A | \(844.6/1080\) | \(872.8/1080\) |
| Reports implicated without rules in A | 84.600 | 112.800 |
| Newly implicated through rules in A | 308.672 | 308.672 |
| Reports implicated with rules in A | 393.272 | 421.472 |

Each OR and D correctness expectation divides equally between POS and NEG.

The C and R expectations retain the original \(g=2\) calculations. In particular, the expected number of weak D statements is 64.260.

## 8. Exchangeability, matched worlds and eligibility

*Amends §§2.8, 7.2–7.5 and 7.9.*

### 8.1 Structural independence

Let \(M\) be the matching, \(N\) the named coverage vector, \(H\) the selection, direction and probability draws, and \(R\) the personal reliability vector.

The joint structure is a function only of the shared structure streams and the two sets of world-specific structure streams.

Conditional on the entire realized structure,

- each of the six possible active subsets has probability \(1/6\);
- each direction within a selected pair has probability \(1/2\);
- both copying probabilities retain their independent uniform distributions;
- the personal reliability vector retains its original distribution.

This applies even when every report identifier, atom, source and multiplicity in both worlds is visible.

The matching itself can be recovered from common coverage. With polarities hidden, its active and inactive members are exchangeable.

Random source relabeling preserves the joint structural distribution. Conditional independence between worlds now takes the form

\[
P(A,B\mid R,M,N,H)
=P(A\mid R,M,N,H)P(B\mid R,M,N,H).
\]

### 8.2 Matched copying-off construction

For each proposed seed, generate one matched copying-off version.

The following quantities must agree exactly between versions.

- Shared and world-specific structures, including row identifiers.
- Truth tables, features and class fits.
- Personal reliability vectors and every personal error trial.
- Directions, probability draws and underlying copying trials.
- All C and R reports and every inactive-pair report.

Only the application of a copying decision and its consequences may differ. The reference vector is recomputed as specified in §6.

The matched version is a counterfactual observation of the same proposed pair. It does not increase the number of independently proposed study pairs.

### 8.3 Eligibility proof

Every C and R head still has exactly one report. Every D statement is still opposite to that report. A mixed D therefore guarantees a mixed OR.

The eligibility condition remains exactly

\[
E_B=\{N_D^+>0\}\cap\{N_D^->0\},
\]

where the two counts denote correct and wrong D statements.

With usable class evidence, C and R contributions obey the original rules.

```text
C:
    in_D = true
    D_correct = head_error

R:
    inferred_error = input_error_1 XOR input_error_2
    in_D = (inferred_error != head_error)
    D_correct = (inferred_error == 0) when in_D
```

All these errors are personal errors. The common atoms cannot supply any of these reports.

Let \(V_B\) contain the indexed B trials for C heads and all R reports. Every structure has the same canonical assignments for these trials. Consequently,

\[
E_B=h(R,V_B)
\]

with exactly the same function \(h\) as in locked v0.7.

In particular,

\[
P(E_B\mid R,M,N,H,\mathcal S_A,\mathcal S_B,T_A,T_B,F_B)
=P(E_B\mid R).
\]

Selection may reweight the personal reliability distribution to precisely the extent already allowed in v0.7. It introduces no additional selection on matching, coverage, copying habits or copying trials.

The original R-only upper bound of \(10^{-5}\) on ineligibility remains valid. Apply the exact eligibility check regardless.

Copying on and off have identical D membership, D correctness and eligibility for every seed. Their D scores may differ.

Retain one ledger entry per proposed pair, no replacement, no coverage rejection and no regeneration for feature quality or fit.

## 9. Files and private audit data

*Amends §§3.1 and 3.8.*

Retain the v0.7 public file schemas, canonical serialization and ordering. The learner receives only the normal A system input. The B system receives the ordinary B input and the applicable degrees through the existing interfaces.

Source matching, pair identifiers, copying habits, personal signs, copying trials, truth and reference degrees are excluded from learner files. No private links or arrangement labels are appended to report identifiers.

Pair membership remains observable indirectly through shared atoms. This is necessary experimental evidence.

Add the following private tables. Paths are relative to the private audit directory of one proposed pair.

Use tab-separated UTF-8, a single header row with the column names in the indicated order, LF line endings including the last row, no BOM, unsigned decimal integers without leading zeros, `0` and `1` for Boolean fields, `-` for absent values, and the ordinary identifier and polarity representations.

### `pairs.tsv`

One row per matched pair in increasing `pair` order.

```text
pair  low  high  active  original  copier  c_num  c_den
```

`low` and `high` are source identifiers in increasing numeric order. For inactive pairs the final four fields are absent. For active pairs store the unreduced \(K,L\) representation.

### `sources.tsv`

One row per source in increasing numeric order.

```text
source  own_milli  single_E  reports  on_num  on_den  off_num  off_den
```

Both reference fractions are reduced. `own_milli` is the integer personal threshold.

### `A/own.tsv` and `B/own.tsv`

One row per report in final report order.

```text
report  trial  own_sign
```

`trial` is the consumed integer in \(0,\ldots,999\), including for every overridden personal report.

### `A/common.tsv` and `B/common.tsv`

One row per common atom, ordered by increasing numeric `(pair,topic)`.

```text
pair  topic  x  y  low_report  high_report  q  would_copy  used_on  used_off
```

`topic` ranges from 0 through 39 within each pair. `x` and `y` are entity identifiers.

For inactive pairs `q` is absent and all three Boolean fields are zero. For active pairs `would_copy` is the result of the exact threshold comparison. `used_on` equals `would_copy`, and `used_off` is zero.

There is one shared audit bundle for the two matched versions. Keep their public reports and scoring references separate.

The original private structure and block tables retain their schemas. E blocks now contain either the canonical low and high reporters or the single reporter and an absent second reporter.

## 10. Gate settings and construction invariants

*Amends §§6.1, 6.6 and 7.1–7.9.*

### 10.1 N1 — equal personal reliabilities with copying

Use the complete v0.9 normal construction with

\[
R_s=775\qquad(s=0,\ldots,7).
\]

Keep unequal coverage, two active copying pairs, random directions, copying probabilities and copying trials.

For every source,

\[
\rho_s=0.775
\]

in both matched versions, regardless of copying frequency.

The reference therefore gives exactly the equal-degree ordering. On the study's gain scales,

\[
\boxed{G_{\rm ref}=0,\qquad \Delta_{\rm ref}=0.}
\]

This does not imply that every raw statement AUC equals \(1/2\). The weak class derivations retain their special scores.

An estimator fooled by repeated agreement will tend to raise the degrees of members of high-copying pairs even though their marginal accuracy is unchanged. Such differences can persist into B because the habits persist.

A qualification matters particularly for OR. Copied pairs change the frequency and composition of duplicate signed statements. An estimator may exploit that composition even under equal marginal reliabilities. N1 establishes the absence of genuine source accuracy differences. It does not establish that every possible unequal scoring scheme has zero expected gain on every statement measure.

### 10.2 Entry points and inherited gates

Use separate entry points.

```text
GenerateNormalPairV3(...)
GenerateGateN1PairV3(...)
```

The matched copying-off output belongs to each entry point's paired result.

Retain the existing frozen N3, N5, B1 and P1 constructions under their original versions and namespaces. This supplement introduces no changes to their interventions. They cannot enter the v0.9 normal path.

The normal constructor accepts only its seed and locked configuration. Its structure constructor has no access to reliability, habit or content arguments.

### 10.3 Changes to inherited invariants

Apply the following substitutions to the existing generator conditions and tests.

- Replace the former E schedule invariant with four disjoint shared pairs, 40 overlaps per pair, no other overlaps, the specified coverage permutation and the new total counts.
- Retain the 40,320 coverage permutations and 5,040 occurrences per named source per slot. Apply the same permutation count to matching, with 384 occurrences per matching.
- World-specific structural interventions must leave the other world's structure unchanged. Shared matching and coverage interventions are explicitly exempt from this fresh-world assertion.
- Apply the original error independence conditions and diagnostics to personal reports. Published reports can be dependent within a copying pair.
- Changing an original's personal trial across its threshold also changes the copier's published sign wherever that copying decision is used. Changing an overridden copier trial leaves published signs unchanged.
- A copying-probability intervention can change only the copying decisions, published copier signs and reference data associated with that habit.
- Replace the nine-point grid in the multiplicity conditions with the single locked configuration. Use 1,900 relation atoms, 380 observations per predicate per world and 1,556,480 observations per predicate in the 4,096-world diagnostic.
- Enumerate 3,040 ground instances for rule validity.
- The original eligibility perturbation counts remain unchanged at \(g=2\). Include arbitrary copying interventions among the perturbations that preserve those counts.
- Preserve the original diagnostic sample sizes, statistical thresholds and fatal 64-attempt exhaustion behavior wherever otherwise applicable.

The original truth-independence result holds for all multiplicities. Multiplicity is determined before any truth input, and each of the five relation predicates retains marginal truth probability \(1/2\).

## 11. Worked example

Consider matched pair 0 consisting of `s0` and `s3`. Let `s0` be the original.

Suppose

\[
R_0=900,\qquad R_3=600,\qquad n_0=131,\qquad n_3=136.
\]

The direction draw is zero. The probability word is

\[
K=6148914691236517205=L/3,
\]

so \(c=1/3\).

The private pair row is shown below. Spaces separate columns for display.

```text
pair low high active original copier c_num               c_den
0    s0  s3   1      s0       s3     6148914691236517205 18446744073709551615
```

Take the first four of the pair's forty common topics. All are `r2` atoms.

| Topic | Atom arguments | Truth | Trial `s0` | Trial `s3` | Own `s0` | Own `s3` | Copy trial | Copy? | Final `s3` |
|---:|---|---|---:|---:|---|---|---:|---|---|
| 0 | `e02,e17` | POS | 900 | 599 | NEG | POS | 0 | Yes | NEG |
| 1 | `e04,e11` | NEG | 899 | 600 | NEG | POS | \(K\) | No | POS |
| 2 | `e08,e19` | NEG | 0 | 1 | NEG | NEG | \(K-1\) | Yes | NEG |
| 3 | `e16,e03` | POS | 955 | 611 | NEG | NEG | \(L-1\) | No | NEG |

On topic 0 copying replaces a correct personal report with an error. On topic 2 copying occurs without changing the published sign. On topic 1 equality with the threshold gives no copy.

Suppose the final shuffle assigned the following identifiers. The resulting public report rows, restricted to these four topics and displayed in final order, are

```text
R0000  s0  r2(e02,e17)  NEG
R0007  s3  r2(e02,e17)  NEG
R0012  s3  r2(e04,e11)  POS
R0018  s0  r2(e08,e19)  NEG
R0031  s0  r2(e04,e11)  NEG
R0046  s3  r2(e16,e03)  NEG
R0050  s3  r2(e08,e19)  NEG
R0059  s0  r2(e16,e03)  NEG
```

The corresponding private common rows are

```text
pair topic x   y   low_report high_report q                    would_copy used_on used_off
0    0     e02 e17 R0000      R0007       0                    1          1       0
0    1     e04 e11 R0031      R0012       6148914691236517205  0          0       0
0    2     e08 e19 R0018      R0050       6148914691236517204  1          1       0
0    3     e16 e03 R0059      R0046       18446744073709551614 0          0       0
```

The copying-off version changes `R0007` back to POS. All four personal trial pairs remain identical.

For `s3`, common-atom accuracy is

\[
\frac23(0.600)+\frac13(0.900)=0.700.
\]

Its complete-schedule reliability is

\[
\rho_3
=\frac{96(0.600)+40(0.700)}{136}
=\frac{107}{170}.
\]

The original retains reliability \(9/10\). The corresponding source rows are

```text
source own_milli single_E reports on_num on_den off_num off_den
s0     900       0        131     9      10     9       10
s3     600       5        136     107    170    3       5
```

The four illustrated outcomes have no role in computing either reference fraction.

## 12. What the two claims can establish

### 12.1 Main claim — at least half the reference gain

The complete C and R schedules give every source 91 reports contributing to logical checks. Personal reliability spans a wide range. Copying affects at most 40 reports per copier and leaves all logical checks intact.

These conditions provide substantial information from which an estimator can recover useful source distinctions. A learner that retains those distinctions while discounting misleading agreements can plausibly recover at least half the reference gain.

Failure is also possible. Rule violations identify groups of implicated reports imperfectly. Class flips can systematically mislead entire groups of checks. Repeated copying can give two relatively inaccurate sources convincing agreement evidence. Even a correct estimate of personal reliability can rank a copier incorrectly relative to its complete-schedule reliability.

There is an additional difficulty in D. Its reports and premises have personal error probabilities, whereas the reference assigns complete-schedule reliabilities. The reference is the stipulated source-level benchmark, without a guarantee of optimality for D.

No construction identity forces the half-gain inequality in either measure.

### 12.2 Second claim — superiority over all three competitors

Agreement has genuine information in inactive pairs. Discarding it can cost useful evidence. In active pairs the same observed agreement can arise from very different causes.

For example, personal reliabilities \(0.60\) and \(0.65\) give independent agreement probability \(0.53\). With copying probability \(0.75\), their agreement probability becomes

\[
0.75+0.25(0.53)=0.8825.
\]

Independent sources of reliabilities \(0.90\) and \(0.95\) agree with probability \(0.86\).

A single common cutoff on observed agreement cannot reliably separate these cases. Forty observations add sampling uncertainty. An estimator combining agreement with independent rule evidence has an opportunity to improve on all three competitors.

The reverse outcome is possible as well.

- S-14 can benefit when copying probabilities are small or accurate originals make agreement informative.
- The rule-only competitor can benefit when agreement is especially misleading and its independent logical evidence already gives good rankings.
- A common cutoff can perform well when the realized active and inactive agreement frequencies happen to separate cleanly. A more elaborate estimator can lose through estimation error.

The design particularly **favours the rule-only competitor** by protecting every logical check from copying. It also favours any candidate that can compare paired agreement with a separately estimated logical reliability. It gives S-14 substantial exposure to repeated mistaken agreements.

These advantages are deliberate consequences of isolating the copying mechanism. They do not determine the ordering of the estimators. A stronger assertion about the chosen estimator would require its mathematical definition.

## 13. Scope and weakest point

This world cannot establish performance under shared upstream errors without copying, chains, cross-pair copying, changing habits, copied logical premises or heads, or coverage that responds to truth or source accuracy.

It cannot establish that copying direction is identifiable from agreement alone. Matching is visible through overlap, while direction and copying frequency remain latent.

**The weakest point is the separation of agreement from logical inference.** All dependence is confined to the part of the vocabulary where the rules cannot act. A method can protect itself by ignoring agreement and still receive a complete, balanced, independently generated logical schedule. Success here establishes robustness to contaminated agreement evidence under that favourable condition. It gives less evidence about robustness when copying contaminates the checks themselves.

### Decisions left to the owner

| Decision | Recommendation |
|---|---|
| Retain persistent unequal coverage despite the reduced count spread | Yes. It preserves a meaningful count-only control and a single exact reference vector across A and B. |
| Treat the matched copying-off result as a separate confirmatory claim | No. Use it to quantify the effect of copying on the existing claims, with the same proposed seeds and eligibility. |
| Extend the study to copying within logical checks | Reserve it for a subsequent world version. It changes the eligibility argument and removes the independent evidence that makes the present experiment interpretable. |