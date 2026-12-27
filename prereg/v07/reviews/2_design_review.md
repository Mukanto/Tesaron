# Adversarial review

**Verdict.** I would retain the two primary criteria, the requirement that both succeed, and the owner's one-half thresholds. The principal problems are the development protocol, the finite-sample error guarantee, and the gap between validating the statistical machinery and validating the actual transfer experiment.

This is a review of the supplied text. I have performed no computation on generated worlds. The examples below are constructed by hand. I distinguish mathematical consequences of the design from implementation risks and empirical expectations.

## Findings

### F01 — Blocking — Part B §§5, 7–8 — The proposed development protocol violates the stated embargo

**Mechanism.** Computing the standard deviation of C2, C4 or K requires evaluating the corresponding quantity, even if the mean is never printed. The correlation requires evaluating two quantities jointly. The gate also explicitly computes these statistics under several generated-world conditions.

There are consequently two different possible commitments here.

- The actual effects on ordinary worlds must remain unknown.
- No C2, C4 or K value may be computed on generated worlds before the final run.

The proposed protocol satisfies neither literally. The second commitment is the one given in the question.

**Example.** Suppose two diagnostic C2 values would be \(0.02,0.06\). Printing their sample standard deviation, \(0.02828\), still requires obtaining information equivalent to their difference, \(0.04\). Sealing the object containing the values does not change that fact.

**Consequence.** This is a contradiction in the protocol before it is a programming problem. A successful audit of the output allowlist cannot resolve it.

**Smallest repair.** Respect the stronger commitment. Remove the generated-world effect pilot. Develop the statistical machinery with hand-constructed numerical inputs and the estimator and scorer with independently labelled fixtures. Move generated-world end-to-end controls behind the freeze, into the single final execution. Freeze their consequences for publication in advance.

If the intended commitment was actually the weaker one, the owner must explicitly amend it before development. F08 explains why even that weaker commitment needs care.

---

### F02 — Blocking — Part A §3, Part B §3 — The advertised finite-sample 0.05 guarantee does not follow from the tests

**Mechanism.** The multiple-testing allocation is sound, conditional on valid individual tests. The proposed one-sample Student tests do not supply an exact level guarantee for an arbitrary bounded, discrete, asymmetric distribution.

The positive-constant zero-variance rule makes the problem particularly transparent.

**Example.** Consider an independent pair-level random variable with

\[
P(X=0.001)=0.99,\qquad P(X=-0.099)=0.01.
\]

Its population mean is exactly zero. With 200 pairs, the probability that every observation is \(0.001\) is

\[
0.99^{200}\approx0.134.
\]

Every such sample passes under the specified zero-variance rule.

This example is a counterexample to the claimed general statistical guarantee. It is **not** a prediction about S2's distribution.

**Consequence.** Exact rational arithmetic, two implementations of the Student distribution and conservative rounding of critical values cannot establish the missing statistical assumption. Nor can passing a gate at a few particular null distributions.

**Smallest repair.** Choose explicitly between two defensible positions.

1. Retain the Student tests and describe the 0.05 control as nominal and asymptotic. Document the distributional assumptions and the limits of the gate.
2. If the unconditional finite-sample guarantee is essential, use valid bounded-mean tests. For example, for \(X\in[-b,b]\), a prespecified mixture of products
   \[
   \prod_i(1+\lambda X_i),\qquad 0\leq\lambda\leq1/b,
   \]
   gives a valid nonnegative test statistic under \(E[X]\leq0\). Reject at \(1/\alpha\). Independence across pairs suffices. Freeze the mixture before seeing outcomes.

Useful safe bounds are \(6/7\) for C2, \(3/2\) for C4 and \(8/7\) for K. A finite-sample guarantee has a potential power cost that belongs in the choice of N.

---

### F03 — Major — Part B §§5–6, 11 — The gate has no effective test of the ordinary learned-degree handoff

**Mechanism.** Examine where ordinary, correctly assigned \(L\) actually enters the gate.

- N2 destroys its association with source names.
- N3, N4, N6, N7, T and B1 replace it.
- N1 removes persistent reliability differences.
- N5 either removes them or makes the estimators identical.
- P1 uses a different generator.

This leaves a sizeable class of defects invisible to the gate.

**Example.** Let the two informative sources have learned degrees \(0.9,0.6\) and B accuracies \(0.9,0.6\). Their contribution before averaging is \(+0.3\). Exchange their names at the handoff and it becomes \(-0.3\).

In N2, precomposing a uniform permutation with that exchange leaves its distribution exactly unchanged. In N1, exchanging two named sources leaves the null distribution unchanged. If the same exchange is applied to both N5 estimators, their required equality survives.

The same issue applies to a normal-path bug that independently permutes the A reliability vector relative to B while leaving the special generator entry points intact.

**Consequence.** Every statistical control can behave as intended while the scientific experiment is broken. Comparing two implementations upstream of a shared faulty join does not catch the defect.

**Smallest repair.** Add one deliberately asymmetric, hand-constructed A/B fixture exercising the production entry point all the way through the calculation of the three pair values. Specify by hand the named degrees, B accuracies, claim labels, scores, permutation averages and contrasts.

Run three mutations of this fixture.

- Relabel both worlds together. All results must remain identical.
- Relabel only A. The results must change to specified values.
- Change B while holding A fixed. The learned degrees must remain identical.

Independently verify, by source name, that the supplied reliability vector is identical in A and B. Do this in the generator audit without exposing it to the learner.

The mutations in §11 are valuable. They need these end-to-end assertions in addition to the statistical gate.

---

### F04 — Major — Part A §§1, 3, Part B §§2–3 — The reference quantities are appropriate for two particular estimands, but the wording obscures what they are

**Mechanism.** Write \(E_*\) for expectation conditional on B eligibility, and define

\[
g=E_*G(r),\qquad h=E_*\Delta(r).
\]

The intended tests concern

\[
E_*G(L)>\tfrac12g,\qquad
E_*\Delta(L)>\tfrac12h.
\]

For C2, \(G(r)\) is the appropriate reference for **ordering B accuracy differences by persistent source reliability**. Using \(G(a)\) would instead reward access to B's realized sampling noise.

For C4, the separate permutation centering of each degree vector is appropriate for **the gain attributable to correct assignment of that vector**. That distinction matters when learned degrees have ties.

**Example.** Consider one correct claim scored by \(\max(d_1,d_2)\) and one incorrect claim scored by \(d_3\).

With three distinct degrees, the permutation-average AUC is \(2/3\). With all degrees equal, it is \(1/2\). Suppose the reliability ordering wins the comparison. Then

\[
\Delta(r)=1-\tfrac23=\tfrac13,\qquad
\Delta(\text{equal})=\tfrac12-\tfrac12=0.
\]

The target half-gain is \(1/6\). Using the equal-degree baseline for the reliability vector instead gives a target of \(1/4\). Those are different scientific questions.

**Consequence.** C4 does not establish that the learned system recovers half the maximum attainable AUC improvement. Nor does it compare the absolute performance of the two systems. True reliabilities need not be the optimal scores for this max-min claim-ranking task.

For C2, the interpretation is stronger under S2. Before selection, \(E[a_s\mid r]=r_s\). Selection changes this identity slightly, but cannot reverse any reliability ordering. Indeed, for \(p=P(E_B^c\mid r)<10^{-5}\),

\[
|E[a_s\mid r,E_B]-r_s|\leq p.
\]

The minimum separation between reliability strata is \(0.01\), well above \(2p\). Thus \(r\) still orders the conditional expected B accuracies correctly.

**Smallest repair.** Keep both references and both halves. Define them as ratios of population means when the denominators are positive. Replace “mümkün olanın” in B §8 with “gerçek güvenilirliklerin sağladığı ortalama etkinin”.

State explicitly that C4 uses each vector's own permutation baseline.

---

### F05 — Major — Part B §3 — The proposed ratio lower bound is not generally a lower bound

**Mechanism.** Testing \(E[X-\theta Y]>0\) for a fixed \(\theta\) is legitimate subject to F02. Searching for the largest passing \(\theta\) assumes that the rejection set is a downward interval. The design does not establish that.

Even with a positive population denominator, the sample denominator can have the opposite sign. The standard error also depends on \(\theta\).

**Example.** Suppose every observed pair gives

\[
X=-0.06,\qquad Y=-0.10.
\]

At \(\theta=0.5\), the contrast is \(-0.01\), so it fails. At \(\theta=1\), it is \(0.04\), so it passes. Every \(\theta>0.6\) passes under the specified zero-variance rule.

The proposed largest passing value is unbounded, while the primary half test fails.

**Consequence.** The claimed equivalence in line 135 is false. Restricting the numerical search to \([0,1]\) does not fix it.

**Smallest repair.** Delete the ratio-bound search. Report the two means, the prespecified half contrast and their intervals. If a ratio interval is important, use a correctly inverted joint confidence procedure such as Fieller's method, disclose unbounded or disconnected results, and establish the positivity interpretation separately.

The original half contrast should remain the decision statistic.

---

### F06 — Major — Part B §§5–6, 11 — Several defects survive every statistical condition even when the learned-degree handoff is correct

The table identifies additional blind spots. These are possible defects, not allegations about existing code.

| Defect or alternative system | Why the gate can miss it | Smallest independent check |
|---|---|---|
| Both implementations divide G by 56 | All G-based statistics and standard errors scale together. The nulls, signs and test decisions survive. | An eight-source fixture with four perfect and four completely wrong sources, correctly ordered, must give \(16/28=4/7\). |
| The entire AUC contrast is multiplied by a positive constant | The statistical decisions and reference identities survive. | Specify an absolute AUC and permutation gain by hand. Require the exact values. |
| K is negated on the S2 path | Its S2 null means remain zero. The invariant branch remains exactly zero. P1 can use the unaffected path. | A hand fixture with \(G(L)=0.2,\ G(0)=0.1\) must give \(K=0.1\). |
| The estimator ignores R, ignores C, or implements only specialized parity counting | Most controls replace its output or impose only null behaviour. A specialized parity checker is observationally equivalent on S2. | Separate C-only, R-only and E-only fixtures, followed by the alternative-proof and deletion fixtures in C §9.4. |
| A strictly increasing transformation replaces the numerical degrees | Order-based measurements are invariant within the class-score separation region. | Compare exact named degrees to the independent implication formula. |
| A shared labelling routine mishandles negative claims | Both score implementations can agree on the same incorrect labels. Strong reference controls can retain power. | Four explicit truth/polarity combinations and a labelled closure fixture. |
| The scorer silently discards or mishandles weak statements | Their contribution to the reassignment contrast can cancel, or the remaining signal can be strong enough. | Compare complete claim identities, component sizes, absolute scores and absolute AUCs. |
| Truth or B information reaches the learner through global state, row metadata or a cached object | Statistical controls test behaviour, not information flow. | Execute learning in isolation on serialized public A input and compare outputs under changes to all excluded data. |

**Worked example.** Scaling the first fixture's \(4/7\) to \(2/7\) halves every G effect while leaving every nondegenerate G-based Student statistic unchanged. T still satisfies its algebraic identity if both sides use the same defective G routine.

**Consequence.** A passing gate cannot certify the semantic correctness of the estimator, scorer or labels. Some of these defects are already anticipated in §11, but the promised mutation tests must be independent of the affected production functions.

**Smallest repair.** Maintain a short register pairing each mutation with a specific expected numerical failure. Include shared downstream routines in the mutation boundary. Do not add more large simulation conditions for these problems.

---

### F07 — Major — Part B §5, Part C §§2.8, 6 — Exact nulls, algebraic identities and empirical power targets are being treated as the same kind of expectation

**Mechanism.** Conditioning on eligibility preserves some symmetries. It does not turn power requirements into identities.

Here is the complete classification. All expectations in the table are over retained pairs.

| Condition | Exact conclusion | What remains empirical |
|---|---|---|
| N1 | \(E_*C2=E_*C4=E_*K=0\). | Rejection frequencies and Student calibration. |
| N2 | \(E_*G=E_*\Delta=0\). Hence \(E_*C2=-g/2,\ E_*C4=-h/2\). | The 1% limits. |
| N3 | Same conclusions as N2. | The 1% limits. |
| N4 | \(C2=G(r)/2\) pairwise. \(E_*C4=-h/2\). | Both pass-rate requirements. |
| N5 | \(E_*K=0\). On the translation branch \(K=0\) pairwise. | The rejection frequency. |
| N6 | \(C2=-3G(r)/2\) pairwise for a strict reversal. The C4 mean is \(E_*\Delta(r_{\rm rev})-h/2\). | Its C4 sign requires a property of the scoring distribution. Zero observed passes is not an identity. |
| N7 | Both contrast means are exactly zero with an independent fair assignment bit. | Rejection frequencies. |
| T | Both stated half-reference identities hold pairwise. | The 99% requirement. |
| B1 | Its two degree orderings agree pairwise. The stated numerical identities follow under the score-separation conditions. | The 99% requirement. |
| P1 | No exact positive-effect result follows from the supplied draft-1 excerpt. | Both power requirements. |

**Proof of the exact zero statements.**

- **N1.** The A degree vector is independent of eligible B and exchangeable under source relabelling. For fixed B, each expected pairwise sign is zero. The distribution of the assignment conditional on its multiset is uniform, so its expected M is its own permutation mean. The constant reliability vector gives zero for both reference quantities.
- **N2.** Condition on A, B and the learned multiset. Averaging over a uniform permutation gives zero for every pairwise sign and exactly the subtracted permutation mean for M.
- **N3.** A's coverage slots are a uniform permutation independent of B and its eligibility. Apply the preceding argument.
- **N4.** Substitute the two specified vectors separately. The C4 argument is N2 with \(r\).
- **N5.** Eligibility can change the mixture weights. Each component nevertheless has conditional mean zero, so every resulting mixture has mean zero.
- **N7.** Conditional on the underlying pair, each component's mean is
  \[
  \tfrac12\left(\tfrac12Y\right)+
  \tfrac12\left(-\tfrac12Y\right)=0,
  \]
  where \(Y\) is the relevant reference value and the shuffled arm is averaged over its permutation. Generate the bit independently for each proposed pair. Enforcing exactly half the assignments across an experiment introduces dependence that the Student calculation does not model.

T and B1 follow directly by substitution and order invariance. For B1 the identity is against the reference **in B1's own world**, not the ordinary-world reference.

**Worked counterexample to a common N6 justification.** In F04's max-versus-single comparison, suppose \(d_1>d_3>d_2\). The maximum beats \(d_3\) both before and after reversing the ordering. The gain is \(1/3\) in both cases. Thus reversal does not negate \(\Delta\).

For C2, \(g>0\) follows from F04. For C4, the S2 construction gives a substantive reason to expect positive reference contribution. The simple permutation and eligibility arguments alone do not prove its magnitude or the negative reversed contribution. I would require a separate analytic justification if those signs are to be called mathematical invariants. They are legitimate **empirical gate expectations** without that designation.

**Consequence.** The null conditions are considerably better justified than a superficial selection objection suggests. The proposed pass-rate thresholds, on the other hand, are design requirements. They are not consequences of the generator contract.

**Smallest repair.** Add a column distinguishing *identity*, *conditional expectation*, *expected direction* and *power target*. Specify the treatment of exactly zero standard deviation in the four-standard-error check. The expression \(0<4\times0\) is false.

---

### F08 — Major — Part B §§7–8 — The development outputs leak information about the effects

**Mechanism.** A standard deviation does not generally identify the mean or its sign. That is weaker than ensuring that it reveals no information about them.

For example, with \(X=G(L)\) and \(Y=G(r)\),

\[
\operatorname{Var}(X-\tfrac12Y)
=\operatorname{Var}(X)+\tfrac14\operatorname{Var}(Y)
-\operatorname{Cov}(X,Y).
\]

The reported variance contains information about alignment with the reference. The C2–C4 correlation adds information about joint alignment. Repeated queries on overlapping samples are especially dangerous.

**Example.** If \(x_1=0\) is known and a two-observation diagnostic prints standard deviation \(0.1/\sqrt2\), the unknown \(x_2\) is either \(+0.1\) or \(-0.1\). A second permitted diagnostic using a known anchor \(0.2\) distinguishes them. Its standard deviation is either \(0.1/\sqrt2\) or \(0.3/\sqrt2\).

Even a single variance can constrain a mean when the support is known. A variable supported on \([-0.3,0.1]\) with maximal variance \(0.04\) must have mean \(-0.1\).

**Consequence.** The single fixed pilot does not generally disclose the actual sign uniquely. It also cannot support the stronger statement that the permitted outputs convey no information about the sign. Adaptive diagnostics, interim debugging output and repeated pilots increase the exposure.

The shuffled L in N2 is different. Proper uniform reassignment destroys its named rank association. Information about the degree multiset, including ties, can remain.

**Smallest repair.** Under the stated embargo, delete the pilot. Otherwise authorize one immutable diagnostic dataset, one immutable calculation and one release, with no supplementary queries. Remove the correlation because the proposed separate 95% power calculation does not use it.

---

### F09 — Major — Part B §§2, 4, 6, Part C §§3.9, 9.3 — The numerical and ordering contracts are inconsistent at their boundaries

**Mechanism.** Part B says all quantities are exact fractions. Part C requires binary64 class memberships and max-min scoring. These can coexist only through an explicitly specified numerical interface.

The fast scoring argument also needs strict separation and correct treatment of comparisons between two weak scores. The stated stop rule rejects degrees below the weak score or above the strong score. It permits equality.

**Example.** Let a weak score and a source degree both be \(0.009\). A comparison between them receives half credit. A lookup assuming that every source degree strictly exceeds every weak score gives full credit.

Two weak scores of \(0.007\) and \(0.009\) must also remain distinguishable in an absolute AUC calculation. A single generic weak-score category cannot replace their comparison without further handling.

**Consequence.** The 233-form shortcut may give a wrong absolute AUC even when a difference cancels the error. The excerpt does not establish that the separation check is guaranteed to succeed for every estimator and every reachable degree configuration.

**Smallest repair.**

- Specify binary64 for membership calculation and the production score comparisons. Specify exact fractions for counts, G, AUC credits, permutation averages and contrasts.
- Require strict separation when invoking the simplified ordering argument.
- Compare actual weak memberships in weak-versus-weak comparisons.
- Fall back to direct scoring and enumeration when a shortcut's preconditions fail, unless the condition independently constitutes a generator violation.

Also reconcile A §3 line 43 with B §2. If exact enumeration is the decision, remove all language about choosing the number of sampled permutations.

---

### F10 — Major — Part B §8, Part C §2.1 — N cannot be justified from X alone

**Mechanism.** The owner must choose a scientifically worthwhile alternative above one half. Power also depends on variability under that alternative, the size of each reference effect, eligibility and the chosen test.

Let \(s_j\) be the pair-level standard deviation of the half contrast and \(m_j\) the relevant positive reference mean. Under the working Student/normal approximation, the proposed separate 95% power calculation gives

\[
N_j\approx
\left[
\frac{(1.751+1.645)s_j}{(X-0.5)m_j}
\right]^2.
\]

Take the larger requirement. Two marginal powers of at least 0.95 imply joint power of at least 0.90 without knowing the correlation.

**Example.** Suppose purely for illustration that \(s_j/m_j=1\).

| Assumed recovery X | Approximate required N |
|---|---:|
| 0.75 | 185 |
| 0.625 | 738 |
| 0.60 | 1,154 |

The same marginal power target costs four times as many observations when the distance above the threshold halves.

**Consequence.** The allowed range of 100–250 may be insufficient. A pilot estimating variance at the actual hidden effect would not automatically establish the variance under a hypothetical alternative either.

**Smallest repair.** I recommend that the owner adopt \(X=0.75\) for **planning both endpoints**, provided that recovering three quarters of the reference gain would be scientifically worthwhile. This is a planning preference, not an estimate of the hidden effect.

Under the strict embargo, choose the maximum already authorized N of 250, publish a prospective sensitivity table in terms of \(s_j/m_j\), and make no unconditional 90% power claim. At \(X=0.75\), the approximate 250-pair design supports the proposed power target when both ratios are at most about 1.16.

If the owner requires a verified 90% target, the owner must supply defensible prospective variability assumptions or change the embargo. If using the finite-sample alternative in F02, calculate power for that test separately.

K's meaningful effect and its desired power require a separate decision. Plan against \(\alpha=0.01\) if its power must be protected regardless of the main result.

---

### F11 — Minor — Part B §§5–6, 9 — The validation workload is disproportionate to its evidential value

**Mechanism.** Thousands of repeated N-pair experiments largely test the same statistical path. They do little to detect the shared semantic defects in F03 and F06.

**Example.** At N = 200, one 1,000-experiment condition consumes 200,000 pairs. Retaining six such conditions entails 1.2 million pair evaluations before the smaller conditions. A single shared factor-of-two error in G can survive all of them.

The Wilson criterion is also relatively permissive. A one-sided 95% Wilson upper bound at 84 successes in 1,000 is approximately 0.10. A procedure with an actual false-positive rate appreciably above 0.05 may therefore pass.

**Consequence.** The gate is a useful gross malfunction detector. It cannot certify the 0.05 guarantee or replace exact fixtures.

**Smallest repair.** Keep logical fixtures, independent generator replay, mutation testing, one exact permutation implementation and a small number of structurally distinct controls. Remove redundant Monte Carlo conditions and exploratory reporting branches. See answer 8.

## Answers to the eight questions

### 1. Are C2 and C4 measuring the printed claim?

**Yes, with a narrower and more explicit interpretation.** Keep \(G(r)\) and \(\Delta(r)\) as the respective references. Both thresholds should remain one half of their own population reference means.

C2 measures ordering of observed accuracy differences. C4 measures the benefit of matching degrees to their intended sources, with each vector separately centered. Neither establishes calibration or maximum attainable performance.

Use ratios of means, never averages of pairwise ratios. Establish the positive-reference interpretation before reporting percentages. See F04–F05.

### 2. Which wrong systems or defects can pass the gate?

The most consequential are the ordinary-path source-name exchange, failure to share named reliabilities across A and B, a shared scaling or labelling error, an S2-specific K sign error, and specialized estimators that reproduce the tested behaviour without the intended general reasoning mechanism.

F03 and F06 give the mechanisms and minimum checks. The highest-value addition is one asymmetric, completely hand-labelled A/B fixture processed through the real production entry point.

A specialized parity implementation that agrees on every S2 input is scientifically indistinguishable on S2. No additional S2 simulation can distinguish it. Use the out-of-domain logical fixtures if implementation generality matters.

### 3. Are the gate expectations exact after dropping ineligible pairs?

The zero expectations in N1, N2, N3, N5 and N7 are exact under their specified independent randomizations. The N4, T and B1 identities have the qualifications in F07 and F09.

Dropping ineligible pairs does not preserve the exact identity \(E[a_s\mid r]=r_s\), but its effect is bounded tightly enough to preserve reliability ordering.

None of the pass-rate requirements is an exact consequence of selection or symmetry. In particular, reversal of degrees does not algebraically negate C4. The complete classification and proofs are in F07.

### 4. Does the decision rule control the probability of any false claim at 0.05?

**The allocation does, provided the constituent tests are valid at their stated levels.** Let \(A\) denote rejection of the main null and \(B_\alpha\) rejection of K at level \(\alpha\).

If the main null is true, at least one constituent null is true, so \(P(A)\leq0.04\).

| True null hypotheses | Upper bound on probability of any false claim |
|---|---:|
| Main and K | \(P(A)+P(B_{.01})\leq0.05\) |
| Main only | \(P(A)\leq0.04\) |
| K only | \(P(B_{.05})\leq0.05\) |
| Neither | 0 |

This argument includes equality boundaries and requires no independence between tests. It uses nesting of the K rejection regions.

The proposed Student tests prevent an unconditional finite-sample claim. F02 gives the counterexample. Conditional on the retained count, the eligible observations remain independent draws from the eligible population. That aspect is sound.

### 5. What should the printed sentence say?

The following changes align each clause with the experiment.

| Current expression | Recommended Turkish replacement |
|---|---|
| “Tanımlanan sentetik dünyalarda” | “Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında” |
| “sınıf prototipleri verilmiş olarak” | “gerçek sınıf prototipleri ve özellik gürültüsünün ölçeği verilerek” |
| “doğruluk etiketi kullanılmadan” | “öğrenme sırasında doğruluk etiketleri ve gerçek kaynak güvenilirlikleri kullanılmadan” |
| “bağımsız bir dünyadaki” | “aynı kaynak güvenilirlikleri korunarak bağımsız üretilen ikinci dünyadaki” |
| “doğruluk farklarını … öngördü” | “kaynakları ikinci dünyadaki rapor doğruluk oranlarının farklarına göre sıralamada … başarı sağladı” |
| “türetilen ve öbür ifadelerin” | “aynı işaretle doğrudan bildirilmemiş ilişki ifadelerinin” |
| “aynı dereceleri rastgele dağıtmaya göre” | “aynı derecelerin kaynaklara bütün olası dağıtımlarındaki ortalamaya göre” |
| “gerçek güvenilirliklerin sağladığının ortalamada en az yarısıydı” | “gerçek güvenilirliklerin kendi rastgele dağıtım ortalamalarına göre sağladığı ortalama artışın en az yarısıydı” |

I would print the following complete version **only if both primary tests succeed and the reference interpretation is supported**.

> Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sisteme gerçek sınıf prototipleri ve özellik gürültüsünün ölçeği verildi. Kaynak dereceleri ilk dünyada, doğruluk etiketleri ve gerçek kaynak güvenilirlikleri kullanılmadan öğrenildi. İkinci dünya, aynı kaynak güvenilirlikleri korunarak bağımsız üretildi.
>
> Öğrenilen derecelerle kaynakların ikinci dünyadaki rapor doğruluk oranlarını sıralamada elde edilen ortalama başarı, gerçek güvenilirliklerle elde edilen ortalama başarının en az yarısıydı. Sıralama başarısı, her kaynak çiftinin doğruluk oranları arasındaki farkın doğru sıralamada artı, ters sıralamada eksi, eşit derecelerde sıfır katkı verdiği ölçütle hesaplandı.
>
> Öğrenilen dereceleri kendi kaynaklarına vermek, aynı derecelerin kaynaklara bütün olası dağıtımlarındaki ortalamaya göre ifade sıralama ölçütünü iyileştirdi. Ortalama iyileşme, gerçek güvenilirliklerin kendi dağıtım ortalamalarına göre sağladığı ortalama iyileşmenin en az yarısıydı.
>
> İfade sıralama ölçütü, doğrudan aynı işaretle bildirilen ve bildirilmeyen ilişki ifadeleri için ayrı ayrı hesaplanan AUC değerlerinin eşit ağırlıklı ortalamasıydı. Her iki grupta da en az bir doğru ve bir yanlış ifade bulunan dünya çiftleri değerlendirmeye alındı.
>
> Etkilerin yönü dünya tasarımından bekleniyordu. Sınanan, ortalama etkilerin önceden belirlenen büyüklüğe ulaşıp ulaşmadığıydı.

For a successful K test, print separately:

> Bu kestiricide, öğrenme sırasında kuralların ve kurallar yoluyla kullanılan sınıf kanıtının birlikte devreye alınması, kaynakların ikinci dünyadaki rapor doğruluk oranlarını sıralama başarısını ortalamada artırdı.

The current sentence omits eligibility and the supplied noise scale. It also leaves the scoring of tied degrees, separate permutation baselines and conditional independence implicit. The revised wording addresses those omissions. A positive test supports the weaker published phrase “en az yarısı”, although the statistical alternative is strictly greater than one half.

### 6. How should N be chosen?

The owner must choose the smallest recovery fraction above one half for which a well-powered study is worth conducting. I recommend **0.75 as the planning alternative** and **250 proposed pairs under the present embargo**, with explicit sensitivity calculations and no unsupported power guarantee.

If the actual recovery fraction is 0.625, equivalent power requires approximately four times the sample size under unchanged variability. The cost of an optimistic planning assumption is an increased chance of an inconclusive result. It does not justify relaxing the primary criterion. See F10.

### 7. Can a reader infer the hidden effect or its sign?

The permitted statistics do not generally identify a unique effect or sign from one fixed batch. They can nevertheless constrain the effect, disclose covariance information and support inference through repeated or anchored queries.

Most importantly, the proposed pilot already breaches the explicit prohibition on computing the underlying quantities. Remove it under the present commitment. See F01 and F08.

### 8. What would I delete for one author working alone?

**Delete first**

- The normal-world effect pilot and the unused diagnostic correlation.
- The largest-passing-\(\theta\) search.
- P1's full statistical power exercise, if maintaining a second generator is solely for that purpose. Preserve its canonical regression fixtures.
- N4's large simulation programme. Its asymmetric decision logic is better tested with prescribed arithmetic examples.
- N6's zero-pass requirement. Retain reversal as a directional diagnostic.
- The exploratory C1, pooled AUC, top-ranked accuracy and class-decomposition analyses unless separately motivated.
- Exhaustive duplicate permutation evaluation on every study pair, once exact representative fixtures and an independently selected audit subset establish agreement across all relevant forms and tie patterns.

**Keep**

- The two primary tests and the separately protected K decision.
- Independent generator replay and provenance checks.
- The complete asymmetric A/B fixture, mutation tests and logical fixtures.
- N1, N2, N3, N5's deterministic branch, N7, T and B1 in a reduced validation programme consistent with the embargo.
- The component AUCs, reference means, raw learned effects, uncertainty intervals, exclusions and the two K-arm G values.

The most important expenditure of the author's time is independent verification of the scientific data path. Increasing the number of repetitions of a statistically correct but semantically defective calculation has little value.

**Ready after the named repairs.**
