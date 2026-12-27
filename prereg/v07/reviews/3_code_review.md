# Adversarial review

This is a static review of the supplied text. I have not executed anything. All numerical examples below are constructed examples for checking the implementation by hand. None uses learned degrees on generated normal worlds.

**My principal concern is the integrity of the final run.** I found no demonstrated arithmetic error in the computation of an eligible normal pair's C2, C4 or K. I did find ways to obtain an accepted verdict from altered records, to overlook a required stop, and to defeat intended independent checks.

Line numbers below are local to the named files.

## Findings

### F01 — blocking — Changed pair values can receive a verdict

**Files:** `study.py:263–293`, `kosu.py:206–217,298–308`, `verdict.py:279–297`, `tables.py:46–58`

**Mechanism.** `belongs` checks the run header, index and seed. It establishes nothing about the contents of a record beyond those fields. `_is_done` accepts such a record without recomputation. The final manifest is generated after the records have been consumed.

The consistency checks in `report` cover some algebraic identities, but omit K entirely. In particular, the reported G(0) is reconstructed from K, although the independently available G(0) is already in the record.

**Example.** Assume the main claim fails. Consider 1,000 K values, five equal to \(1/28\) and the remainder zero. For \(m\) nonzero entries,

\[
t=\sqrt{\frac{999m}{1000-m}}.
\]

Five give approximately 2.241, six give approximately 2.456. Changing one `"K": "0"` to `"K": "1/28"` changes the decision at 0.01. Every header and every consistency check currently made by `report` survives.

Changing `"eligible": true` to `false` is another route. The remaining numerical fields are simply ignored. Up to ten such exclusions can still leave a verdict.

**Consequence.** A false K verdict, changed main verdict, or outcome-dependent exclusion can pass the normal merge command. The descriptive G(0) table can even contradict the G(0) interval in the verdict.

**Smallest repair.** At pair creation, commit each canonical record's digest to a separately protected run ledger. Verify the complete ledger before resuming or merging. Validate the record schema, eligibility against counts, and all available algebraic identities, including `K == G["rules"] - G["no_rules"]`. Pass the recorded G(0) to `report`.

A digest stored only inside the editable record would be insufficient.

### F02 — blocking — The freeze does not identify all executed code or uniquely bind the study schedule

**Files:** `worldgen/adapter.py:16–27`, `seal.py:94–122`, `kosu.py:45–46,59–105,140–145,150–183,192–202`

**Mechanism.** The executed `audit` and `tesaron` packages come from an external repository selected through the environment and Python's import resolution. Neither the mandatory manifest coverage nor `code_hashes()` covers those packages. Python and NumPy version checks do not identify their contents.

Additionally, the salt and plan are authenticated only against values obtained from the plan itself. The manifest authenticates code files but does not establish which salt was authorized. `Run` also ignores the stored values of `g`, `J` and `versions` when checking the plan.

**Example.** Prepare a directory with one valid salt and another directory with a different valid salt, using the same manifest. Both obtain valid, generally different schedules. Alternatively, change `TESARON_FROZEN` between worker invocations to point to another repository with compatible imports. The local code hashes can remain identical.

A simpler metadata example is changing `"J": 40` to `"J": 41` before workers start. The generator still receives the constant 40, while the final JSON describes 41.

**Consequence.** A run can mix implementations, report a configuration it did not use, or select among multiple schedules that the driver considers equally valid. A common change to class encoding could affect both calculation paths and all three tests.

**Smallest repair.** Pin and verify the actual imported frozen-package files and their resolved locations in every process. Bind the authorized manifest digest and exact schedule or salt to an independently retained registration. Check every fixed plan field against its expected value. Verify the same commitments again before publication.

### F03 — blocking — Required stops are not durable barriers to publication

**Files:** `study.py:252–260,271–293`, `kosu.py:206–239,290–308,330–355`

**Mechanism.** There are three related failures in the run lifecycle.

- `_check_complete` converts a missing record into a recoverable refusal before `read_records` can apply the registered stop.
- `_is_done` deletes malformed records and recomputes them. Given the atomic publication protocol, a malformed published record is evidence of corruption.
- `_merge` checks the stop marker only when constructing `Run`. A worker can subsequently stop the run while the merge proceeds. `yinele` also publishes its second verdict before comparing it with the original.

**Example.** Two workers compute index 999 concurrently. The first publishes its record. A merge starts with all 1,000 files present. The other worker detects a different result and writes `DURDU.json`. The merge can nevertheless write `SONUC.json`, `RAPOR.txt` and a manifest that even includes the stop marker.

For the missing-record case, remove an already completed record, request a merge, recompute the missing index, and request another merge. No permanent stop is recorded.

**Consequence.** A verdict can coexist with a registered stop condition. A repetition that disagrees also leaves a complete second verdict available for use.

**Smallest repair.** Introduce an explicit completion boundary and exclusive finalization. Distinguish unfinished work from loss of a committed record. Once finalization starts, missing, corrupt or duplicate committed records must stop the run. Wait for workers to finish, check the stop state under the same lock used for publication, and publish results only after all required checks succeed. Stage repetition outputs until comparison succeeds.

### F04 — blocking — The seal permits pre-freeze computation of the forbidden quantities

**Files:** `pair.py:291–324,347–372,375–414`, `arms.py:35–43,123–124`, `seal.py:89–132`

**Mechanism.** Part A §8 prohibits bringing learned degrees and truth together before freezing. `evaluate` computes `_values` first and seals its completed result afterward. It requires no permit to perform that computation.

There is also an open API whose origin check relies on a caller-supplied string. The same numerical vector can be reconstructed with another declared origin.

**Example.** From the control flow alone, a call to `evaluate` with a normal pair, `ways="both"` and `direct_mean=False` reaches lines 310–317 and computes all three quantities before line 372 creates a seal. No opening is necessary for the prohibited computation to have occurred.

For the origin issue, a mapping containing learned fractions and a mapping containing identical fractions declared synthetic are numerically indistinguishable to the scorer.

**Consequence.** The stated blindness rule is unenforced at the computation boundary. This is separate from whether anyone has actually violated it. I have no evidence of such a violation.

**Smallest repair.** Require the verified study authorization and admitted pair identity before entering the normal learned evaluation path. Restrict open synthetic evaluation to the registered synthetic construction and its inputs. Preserve the explicitly allowed hand and gate paths.

The seal remains useful for accidental disclosure after authorization.

### F05 — major — A single erroneous fast claim set can silently exclude a pair

**Files:** `pair.py:204–217,291–312`, `truth.py:32–42,73–76`

**Mechanism.** Eligibility comes exclusively from `forms.build`, through `_ground` and `truth.labels`. The general scorer is compared with the forms only after the eligibility return.

Therefore, the pairs for which the fast implementation erroneously finds an empty side are precisely the pairs on which the independent calculation is skipped.

**Example.** Suppose OR has both labels, and D has one correct and one wrong claim. If the fast implementation accidentally omits the wrong D derivation, its counts become `(1,0)`. Line 305 returns an ineligible result. The general scorer never gets the opportunity to return both claims and trigger `WaysDiffer`.

If there were otherwise 990 eligible pairs, this changes the run from verdict to no verdict.

**Consequence.** A defect in claim construction can become an undetected selection mechanism affecting C2 and K as well as C4.

**Smallest repair.** In the study, independently construct the general closure and groups with a fixed positive degree vector before deciding eligibility. Compare claim keys, component membership and eligibility on every pair, including rejected pairs. This requires no learned-degree performance calculation outside the authorized run.

This is a demonstrated coverage gap. It is not evidence that the supplied normal-theory forms actually omit a claim.

### F06 — major — Several promised second calculations are missing or insufficiently independent

**Files:** `degrees.py:54–56,87–95`, `arms.py:75–81,98–101`, `ranking.py:36–56,108–110,165–167,201–239`, `pair.py:221–226,254–272`, `study.py:39–40,207–210`

**Mechanism.**

1. Both degree methods discard implicated row identities before comparison.
2. The two ordinary AUC implementations use essentially the same sorted-list and `bisect_left`/`bisect_right` algorithm.
3. Table construction and direct permutation enumeration share `assignments`, the proof representation and the labelled partition.
4. After the first 100 pairs, `no_class` has no general calculation. A fresh process repeats the fast algorithm.
5. All-equal vectors after the first 50 use the constant identity without enumeration, despite §2's explicit enumeration rule for equal degrees.

**Examples.**

- A source has three reports. One method implicates row 1, the other implicates row 2. Both return \(3/5\). The required disagreement is invisible.
- Correct scores `[0.5, 0.8]`, wrong scores `[0.5, 0.7]` give two wins and one tie, hence \(5/8\). An independent double loop checks this directly. Two copies of the bisect convention provide substantially less protection.
- Suppose a proof should score \(\max(a,b)\) but is represented as \(a\). At the observed assignment \(a>b>c\), comparison with claim \(c\) agrees. Under random reassignment the win probability should be \(2/3\), whereas both permutation methods using the defective proof obtain \(1/2\). The resulting component Δ differs by \(1/6\).

**Consequence.** Shared proof or AUC errors can change C4. Undetected implicated-row disagreements violate the stop rule even when the degrees agree. The reduced `no_class` check affects descriptive results and the required stop behavior.

**Smallest repair.** Compare sorted implicated IDs and exact degrees. Use a genuinely different AUC calculation, such as explicit comparisons or grouped rank counts. Independently construct or validate the enumeration and check selected reassigned scores against the frozen scorer. Run the general `no_class` calculation on every study pair. Enumerate constant vectors wherever the approved design requires enumeration.

The constant-vector shortcut is mathematically correct. Its defect here is compliance with the specified checking procedure.

### F07 — major — The supported main sentence can assert an improvement when the measured improvement is negative

**Files:** `verdict.py:119–132,304–315`, `texts.json:2`

**Mechanism.** The approved C4 test establishes a statement about the mean of \(\Delta(L)-\frac12\Delta(r)\). The printed sentence also asserts that assigning learned degrees to their own sources improved M. The latter does not follow for an arbitrary negative reference mean.

The analogous interpretation issue exists for G.

**Example.** Take 500 pairs of each type:

| Type | Δ(L) | Δ(r) | C4 |
|---|---:|---:|---:|
| 1 | −0.01 | −0.04 | 0.01 |
| 2 | −0.01 | −0.06 | 0.02 |

C4 passes overwhelmingly. The learned assignment worsens M by 0.01 on every pair. Supply any passing C2 list and the code prints “iyileştirdi”.

**Consequence.** The implemented decision follows the approved criterion, but the positive sentence may assert a direction the numbers contradict. The supplied material does not establish that this example's aggregate pattern is attainable under the generator.

**Smallest repair.** Preserve the decision rule. Provide a sign-safe rendering of the supported result when the stronger wording is unwarranted, with the numerical reference means alongside it. For example:

> Ana testlerin ikisi de geçti. Uygun çiftlerde G(L) − ½ G(r) ve Δ(L) − ½ Δ(r) ortalamalarının sıfırdan büyük olduğu gösterildi. Bu karşılaştırmalar, G(L) ve Δ(L) ortalamalarının kendi başlarına pozitif olduğunu göstermez.

This is a reporting repair to an approved sentence. It introduces no additional hypothesis test or gate.

### F08 — major — The no-verdict branch suppresses promised statistics and the reporting API accepts inconsistent counts

**Files:** `verdict.py:268–315`, `kosu.py:251–265,271–281`

**Mechanism.** `report` validates that `dropped` is a nonnegative integer but never checks `n + dropped == 1000`. When `NoVerdict` occurs, it immediately returns the short sentence. The JSON verdict becomes `None`. No raw p values are reported, although §3 says all three are always printed.

**Example.** With 989 eligible and 11 dropped pairs, there should be no verdict. For nonconstant observations, the three raw one-sided p values at 988 degrees of freedom still exist mathematically. The current branch omits them. The appended descriptive tables do retain the drop count.

Separately, 995 supplied eligible values and `dropped=0` pass the count validation in `report`.

**Consequence.** The critical-table refusal is appropriate. The output is incomplete, and the standalone reporting interface can describe a study with lost pairs. The ordinary complete-record merge protects against the latter case only while record eligibility is trustworthy.

**Smallest repair.** Check the fixed total at the study reporting boundary. Separate descriptive t and p calculation from the critical-value decision. Report available raw p values without issuing decisions when the table is exceeded. For fewer than two observations or zero variance, identify the actual reason for undefined values.

Suggested wording:

> Hüküm verilmedi. 1.000 çiftten {n} tanesi değerlendirmeye uygun bulundu, {dropped} tanesi uygun olmadığı için atıldı. Uygun çift sayısı sabitlenmiş kritik değer tablosunun dışında kaldı.

> Ham p değerleri (tek yönlü, hüküm verilmeden) — C2 {c2}, C4 {c4}, K {k}.

For insufficient observations:

> tanımsız (ikiden az uygun çift)

### F09 — minor — The ratio bound has an undocumented search range and resolution

**Files:** `verdict.py:27–28,158–191,241–246`, `texts.json:27–30`

**Mechanism.** The mathematical argument for monotonicity is sound. The implementation returns the largest passing grid point at resolution 0.0001, with censoring outside approximately \([-10,10]\). Part A asks for the largest passing θ and does not specify either restriction.

**Example.** Construct 1,000 observations equally divided among the four combinations

\[
y\in\{0.01,0.02\},\qquad x=11y\pm0.001.
\]

The reference passes strictly, and no θ makes all differences constant. At θ = 10.0001 the test still passes easily. The program returns “10'un üstünde” instead of locating the bound near 11.

**Consequence.** No effect on the main decision or the comparison with one half. Descriptive precision is lost and the printed number does not disclose its construction.

**Smallest repair.** Expand the bracket until it encloses the boundary, then retain exact bisection on the chosen grid. State the downward rounding explicitly in the registration and report.

> G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, aşağıya doğru dört ondalık basamağa yuvarlanmış) {bound}.

Use the same wording with Δ.

### F10 — minor — Several descriptive labels obscure the quantity actually computed

**Files:** `pair.py:187–201`, `tables.py:18–24,92–119,132–145`, `texts.json:4–5,10–12,18,32–34`

**Mechanism and examples.**

- The C4 shares are half-weighted contrasts of component improvements. They are described as shares of Δ. For \(\Delta_{\rm OR}(L)=0.10\) and \(\Delta_{\rm OR}(r)=0.06\), the printed OR share is 0.035, rather than either component Δ.
- `D_WEAK` describes proof structure. If the weak membership is 0.20 and the source degree is 0.10, a proof with both scores 0.10. Its score is determined by the source despite the printed “zayıf puanlı” label.
- `OR_SINGLE` counts report rows, not distinct reporting sources. Two same-source rows would be excluded. Whether that can occur in the generator is unspecified.
- The count arm's G is computed and saved but never displayed.
- At zero variance, `interval` prints a collapsed interval, possibly widened solely by outward decimal rounding. For 1,000 values of \(1/3\), it prints `[0,333333; 0,333334]` despite zero sample variance.

**Consequence.** These do not alter the main arithmetic. They can change the reader's interpretation of the reported comparisons.

**Smallest repair.** Count distinct reporting sources, add the stored G of the count arm, identify zero-variance intervals, and use the wording below.

| Entry | Exact proposed Turkish wording |
|---|---|
| `main_not_supported` | Ana iddia desteklenmedi. C2 ve C4 için önceden belirlenen koşulların ikisinin birden sağlandığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez. |
| `k_not_supported` | Öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınmasının, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez. |
| `c4_shares` | C4 ortalamasına katkılar — OR {part_or}, D {part_d}. Her katkı, ilgili bileşende öğrenilen derecelerin sağladığı ortalama iyileşme ile gerçek güvenilirliklerin sağladığı ortalama iyileşmenin yarısı arasındaki farkın yarısıdır. |
| `delta_parts` | Bileşen AUC'si ile aynı derecelerin bütün dağıtımlarındaki ortalama AUC arasındaki farkın çiftler üzerinden ortalaması — öğrenilen derecelerde OR {or_l}, D {d_l}. Gerçek güvenilirliklerde OR {or_r}, D {d_r}. |
| `aucs` | Öğrenilen derecelerle, ilgili AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC — OR'un olumlu ifadeleri {or_pos} ({n_pos} çift), OR'un olumsuz ifadeleri {or_neg} ({n_neg} çift), D {d} ({n_d} çift). Rastgele sıralamada beklenen AUC 0,50'dir. |
| `OR_SINGLE` | OR, aynı işaretle yalnız bir kaynağın bildirdiği ifadeler |
| `D_WEAK` | D, her türetiminde en az bir zayıf sınıf olgusu kullanılan ifadeler |
| `D_REST` | D, zayıf sınıf olgusu kullanılmadan da türetilebilen ifadeler |
| `ALL` | OC, OR ve D birlikte, her çift içinde toplu AUC |
| Count G | G, yalnız rapor sayısına dayalı dereceler |
| Count M | M, yalnız rapor sayısına dayalı dereceler |
| Ordinary interval | {label} — ortalama {mean}, iki yönlü nominal %95 t güven aralığı [{lower}, {upper}]. |
| Zero variance | {label} — ortalama {mean}. Çift değerlerinin örneklem varyansı sıfır olduğundan t güven aralığı verilmedi. |
| `bound_y_not_significant` | Gerçek güvenilirliklerle elde edilen ölçütün çiftler üzerindeki ortalamasının aynı düzeyde sıfırdan büyük olduğu gösterilemedi. |
| `bound_y_at_threshold` | Gerçek güvenilirliklerle elde edilen ölçütün t değeri kritik değere tam eşit. Alt sınır için kritik değerin kesin olarak aşılması gerekiyor. |

For `aucs`, supply the already computed third count. For zero variance, suppress the inferential interval in both renderers consistently.

The 0.50 reference is correct for random ranking. It should remain distinguishable from the permutation mean of the actual degree vector, which need not equal 0.50.

---

## Answers to the seven questions

### 1. From system input to C2, C4 and K

The ordinary eligible-pair calculation follows the design.

- A is adapted and fitted, and its degrees use \((n-c+1)/(n+2)\). One report gives \(2/3\) or \(1/3\). Equal degrees contribute zero to G.
- B report accuracy counts positive and negative reports correctly, includes every report, and matches by source name.
- A direct report and a derivation of the same signed atom contribute competing proofs to one OR claim. Opposite polarities are separate claims. A claim with neither a report nor a proof does not enter the universe.
- Weak–weak comparisons retain the actual binary64 values. Equality with the weak or strong boundary correctly disables the table. Repeated degrees are preserved by direct enumeration, including multiplicities.
- G divides by 28 for eight sources. The AUC and permutation-mean divisors, half weights, subtraction directions and K baseline are correct.

A small arithmetic check gives \(G(L)=1/8,\ G(r)=1/6,\ G(0)=1/10,\ \Delta(L)=1/20,\ \Delta(r)=1/15\). The implementation's formulas give C2 \(=1/24\), C4 \(=1/60\), K \(=1/40\), as required.

**No demonstrated generator-reachable numerical counterexample.** A source with zero reports would cause problems in the count arm or accuracy matching. The supplied text does not establish whether such a source is possible, so I do not count it as a finding.

### 2. Independence of the two ways

F05 and F06 are the material gaps.

| Shared component or assumption | Possible verdict effect |
|---|---|
| Adapter, class fit, source names, vocabulary and atom conversion | C2, C4, K |
| Truth conversion, correctness labels and eligibility | C2, C4, K |
| Accuracy calculation and G | C2, K |
| Forms, proof membership, assignment enumeration and permutation partitions | C4 |
| Closely duplicated AUC algorithm | C4 |
| Final contrast construction and test aggregation | All three |
| `no_class` fast algorithm after pair 100 | Descriptive results and stop enforcement |

The shared label, G and combination functions are acknowledged in Part A. Their intended protection is the absolute-value checks in §5, which were not supplied. I cannot assess that protection.

### 3. Leakage into learned degrees

**No data-flow leak is visible in the supplied learner.** Both the principal estimator and separate child receive A's system information. Class fitting withholds reports, the reference vector is introduced after learning, and B scoring uses the completed degree vectors.

The global permutation table contains rank outcomes only. The per-B mean cache is created in `_ground` and has no path back to learning. The seal's weak dictionaries also have no visible learner consumer.

The child inherits its environment, so reproducibility of imported code remains an issue under F02. I see no supplied mechanism by which the environment contains truth or B reports.

F04 concerns premature evaluation, which is distinct from leakage into the estimator.

### 4. Decisions, intervals and ratio bounds

The exact sample variance, positive-mean requirement, squared critical comparison, equality at the critical value, zero-variance failure, main conjunction and conditional K level are correct.

The outward interval endpoint algorithm is mathematically correct, including negative means and exact endpoints. The ratio guard correctly excludes constant reference values, exact critical equality and affine dependence. Its monotonicity argument is sound.

The remaining issues are F07–F10. In particular, a passing contrast does not by itself prove a positive raw effect. The zero-variance interval deserves explicit treatment. The no-verdict branch loses raw p values, and the bound's search range needs correction.

I cannot independently assess `t_cdf` or the critical-value table from this material.

### 5. Run integrity, stops, repetition and selection

**Yes, an unjustified verdict is possible.** F01–F03 give concrete mechanisms.

Ordinary foreign headers, wrong seeds, recognizable duplicate indices and changed covered source files are generally rejected. Atomic record publication and pair-order sorting are sensible.

I found no explicit branch that inspects the sign of C2, C4 or K and selectively stops. However, editable eligibility, renewable schedules, discarded corrupt records, inconsistent finalization and the eligibility blind spot create opportunities for outcome-dependent selection. I cannot establish a particular direction of bias from the supplied generator-independent text.

Resume does not intrinsically change the arithmetic of an unchanged pair. The driver fails to establish all of the conditions needed to guarantee that it is resuming the same computation.

### 6. Printed statements

The principal repairs are F07–F10, including the exact Turkish replacements.

The original supported sentences match the approved text. F07 identifies a logical qualification needed for the main sentence. The supported K sentence correctly attributes the contrast jointly to rules and accompanying class evidence.

The ratios in `tables.py` correctly use ratios of means. The two reported K decomposition differences telescope to K. The difference between random-ranking AUC and the degree-permutation baseline should be explicit.

### 7. Approved requirements missing from the supplied implementation

The demonstrated omissions or departures are:

- Implicated-report identity comparisons.
- A genuinely separate ordinary AUC calculation.
- Independent claim-set checking before eligibility rejection.
- General `no_class` calculation after pair 100.
- Enumeration of constant-degree cases outside the initial checks.
- Enforcement of the registered missing-record stop.
- Blindness enforced before learned normal-world computation.
- Raw p reporting in the insufficient-eligibility branch when calculable.
- Unrestricted localization of the descriptive ratio bound.

The synthetic-degree power measurement in §8 and the independent numerical integration of t and p in §7 are **not demonstrated in the supplied files**. They might exist elsewhere. The same applies to the absolute-value checks and gate procedures. I make no finding about those omitted materials.

The approved criterion, one-half threshold, N and significance levels require no change arising from this review.

**not ready**
