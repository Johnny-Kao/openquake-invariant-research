# When Sparse Outputs Change the Ensemble

## Probability-Measure Preservation Across OpenQuake Risk Aggregation Paths

**Working Paper — research draft**  
**Version:** 0.5, 7 December 2026  
**Status:** empirical validation complete for the stated scope; scholarly review candidate

## Abstract

Probabilistic risk engines often store sparse intermediate outputs. When a realization produces no loss for a particular aggregation group, the corresponding row may be absent rather than explicitly stored as zero. This representation is efficient, but it creates a correctness obligation: downstream statistics must preserve the realization's original probability weight. If an implementation filters to the rows that exist and renormalizes their weights, it estimates a conditional distribution over the observed subset rather than the intended ensemble.

This paper examines that failure mode through a longitudinal case study of OpenQuake. Three merged changes, spanning 2022 and 2026, address related omissions in different calculation paths: tabular statistical aggregation, stored aggregate loss-curve statistics, and scenario-risk quantiles. The cases show that the underlying statistical principle was already implemented in one path, yet was not consistently carried into independently implemented paths. We formalize the relevant measure-preservation condition, derive the effects on means, variances and quantiles, and evaluate a cross-path verification strategy that compares stored Datastore arrays, independent extraction results and exported CSV files. GitHub-hosted RED/GREEN experiments reproduce the defects in the aggregate-curve and scenario-quantile paths and validate their respective corrections. A second native event-based fixture broadens the output-consistency evidence to unequally weighted realizations.

The contribution is not a new estimator or a new theory of zero-inflated data. It is a bounded software-correctness case study: sparse omission of known zero contributions can silently change the probability measure, and correctness should therefore be tested across the full calculation and output pipeline rather than only within individual functions.

**Keywords:** probabilistic seismic risk; weighted ensembles; sparse outputs; zero-loss realizations; statistical invariants; software verification; OpenQuake

---

## 1. Introduction

Probabilistic seismic risk calculations propagate uncertainty through sets of model realizations. In logic-tree formulations, branch weights carry a probabilistic interpretation; they are not merely normalization factors. Scherbaum and Kuehn argue that summing branch weights to one is not sufficient unless the probability framework is also specified [1]. Musson discusses the interpretation of a branch weight as the probability that its model is the best among those considered [2]. Broader reviews of probabilistic seismic hazard analysis describe how epistemic uncertainty and model alternatives enter national and regional hazard models [3]. Recent ESHM20 synthesis and a 2026 Croatia hazard-model application illustrate contemporary OpenQuake use with logic trees and weighted realizations [4,5]. The ESHM20 study reports 10,000 end-branch samples and publishes weighted mean and quantile summaries; it also explains that earlier computational constraints led to collapsed logic-tree calculations and a narrower uncertainty range [4]. This is not the zero-row defect studied here, but it illustrates why preserving the ensemble structure is part of the scientific result. The Croatia study explicitly identifies its source model, rather than the OpenQuake workflow, as its primary scientific contribution [5]. Its October 2026 corrigendum restores an omitted 95-year hazard map in Figure 7 [17]. These studies provide context, not direct prior art on the cross-path zero-loss output defect examined here.

At the same time, risk engines have strong reasons to avoid storing every zero-valued intermediate result. A realization may produce no loss for a particular aggregation tag, loss type or return period. Omitting such a row can reduce storage and processing costs. The optimization is valid only if later stages reconstruct the same mathematical object that would have been obtained from a dense representation.

A failure occurs when a downstream function treats the rows that remain as the complete statistical sample. If it selects only the recorded realizations and renormalizes their weights to sum to one, it removes the probability mass associated with omitted zero-loss realizations. The program can complete normally and produce plausible-looking results, but the output no longer represents the intended ensemble.

OpenQuake was developed as an open scientific engine with an emphasis on reproducibility, testing and community-based development [6]. It provides a useful case because its public history contains several corrections of this general kind. A 2022 change corrected weighted aggregation in a shared statistics helper. In 2026, a separate storage path for aggregate loss-curve statistics required a similar correction, and a further scenario-risk quantile path required an explicit zero-loss contribution for entirely absent realization groups. These are related cases, not identical implementations.

The research question is:

> How can sparse omission of zero-loss realizations alter the probability measure used by risk statistics, and what verification strategy detects inconsistent treatment across independently implemented calculation paths?

The paper makes three bounded contributions:

1. It states the measure-preservation condition for sparse realization outputs and derives the resulting mean, variance and quantile effects.
2. It documents three OpenQuake correction paths across 2022–2026, distinguishing their mechanisms and statistical units.
3. It evaluates a cross-path test strategy that compares the native calculation, stored statistics, independent extraction and CSV exports.

The paper does not claim that weighted statistics, zero-mass distributions or metamorphic testing are new mathematical ideas.

## 2. Ensemble semantics and sparse representation

Let an aggregation group contain \(R\) realizations. Realization \(r\) has value \(x_r\) and probability weight \(w_r\), with

\[
w_r \geq 0,\qquad \sum_{r=1}^{R}w_r=1.
\]

The intended weighted mean is

\[
\mu=\sum_{r=1}^{R}w_rx_r.
\]

For a particular aggregation group, the sparse table may contain only the subset \(S\) of realizations with recorded loss rows. In the cases examined here, an absent row has a defined semantic meaning: that realization contributes zero loss to that group. It is therefore an implicit zero, not an unknown observation.

The dense representation corresponding to the sparse table is

\[
x_r^* =
\begin{cases}
x_r, & r\in S,\\
0, & r\notin S.
\end{cases}
\]

The correct statistic is computed from the complete vector \(x^*\) and the original weights \(w\). A defective implementation instead uses only the observed subset and renormalizes:

\[
\widetilde w_r =
\frac{w_r}{\sum_{j\in S}w_j},\qquad r\in S.
\]

That calculation describes the conditional distribution among realizations with recorded losses. It is not the original ensemble distribution.

This distinction must not be generalized to every missing value. An explicit NaN, an unavailable calculation, a truncated return-period range and an absent row with documented zero semantics are different states. OpenQuake documentation describes zero PML values below the valid return-period range and NaN values outside the investigation range [10]. It also describes minimum_asset_loss as a separate approximation that discards small event-level asset losses to reduce storage; that is not the whole-realization omission studied here [10]. Rubin's classical missing-data framework concerns assumptions about the process generating unobserved data [7]. The present case is narrower: the omitted value is known to be zero by the producer's semantics, not an unknown value assumed missing at random. The invariant in this paper applies only when the source data semantics establish that an absent realization contributes zero.

## 3. Mathematical consequences

Let \(q\) denote the total weight of omitted zero-loss realizations. The retained realizations (which may include explicit zeros) have total weight \(1-q\). For \(0\leq q<1\), let \(Y\) be their normalized conditional distribution, with mean \(m\) and variance \(s^2\). The full loss variable is a mixture with a point mass at zero:

\[
X \sim q\delta_0+(1-q)Y.
\]

### 3.1 Mean

The correct mean is

\[
E[X]=(1-q)m.
\]

Renormalizing the retained observations returns \(m\). For \(m>0\) and \(q<1\), the relative overstatement is

\[
\frac{m-(1-q)m}{(1-q)m}
=\frac{q}{1-q}.
\]

For two equally weighted realizations with losses 0 and 100, the correct mean is 50. A calculation that drops the zero-loss realization and renormalizes the remaining weight returns 100.

### 3.2 Variance

The full variance is

\[
\operatorname{Var}(X)
=(1-q)s^2+q(1-q)m^2.
\]

The conditional variance \(s^2\) is not generally an upper or lower bound on the full variance. The difference is

\[
s^2-\operatorname{Var}(X)
=q\left[s^2-(1-q)m^2\right].
\]

Consequently, the same omission mechanism that overstates a positive mean can either overstate or understate variance. In the two-point example with equal weights and losses 0 and 100, the full variance is 2,500 while the conditional variance is zero.

### 3.3 Distribution and quantiles

For \(x\geq0\), the full cumulative distribution is

\[
F_X(x)=q+(1-q)F_Y(x).
\]

For the generalized inverse-CDF quantile at \(0<p\leq1\), assuming nonnegative losses and \(q<1\),

\[
Q_X(p)=
\begin{cases}
0, & p\leq q,\\
Q_Y\left(\dfrac{p-q}{1-q}\right), & p>q.
\end{cases}
\]

When \(q=1\), the entire distribution is a point mass at zero and no conditional distribution exists. This expression describes the probability mixture; it does not imply that every software implementation uses the same interpolation rule. Hyndman and Fan document that statistical packages implement multiple sample-quantile definitions, making the selected definition part of the computational contract [8]. OpenQuake's general weighted-quantile helper interpolates over cumulative weights, while the scenario-risk quantile path corrected in 2026 uses an inverted-CDF calculation over event-level weights. Those implementation contracts must be tested separately.

## 4. Longitudinal OpenQuake case study

### 4.1 Earlier correction: shared statistical aggregation, 2022

OpenQuake PR #7584 corrected the aggrisk-stats exporter in the presence of zero losses. Its patch changed the shared calc_stats helper: instead of selecting and renormalizing only the weights associated with rows present in a group, it created a full-length zero vector, inserted the recorded values at their realization indices, and applied the original weight vector.

The same PR added regression checks for both aggregate loss-curve statistics and aggregate risk statistics. The 3.14 release notes describe the earlier exporter error as failing to consider realizations generating zero losses and consequently computing means incorrectly [11].

This is important prior art. The zero-weight-preservation principle was already present in the codebase; the 2026 contribution is not its first discovery.

### 4.2 Separate storage path: aggregate loss-curve statistics, 2026

OpenQuake PR #12195 identified a separate implementation in save_curve_stats. The function read the rows present for an aggregation group and return period, selected the corresponding weights, normalized those weights to one, and computed the statistic on the reduced array.

The existing extraction path already handled the absent realizations as zero. As a result, the extracted statistics and the stored agg_curves-stats dataset could disagree.

For the reported case, policy A and taxonomy RM, the mean nonstructural loss was:

| Return period | Before correction | Correct value |
|---|---:|---:|
| 480 years | 207.80 | 103.90 |
| 960 years | 462.34 | 231.17 |

The correction reconstructed a full-length zero vector, inserted the recorded realization values, and applied the original weights. It did not change the statistical functions, Datastore layout or explicit-NaN handling. The PR was merged on 27 November 2026 [12].

### 4.3 Separate quantile path: scenario risk, 2026

Issue #12198 identified a related but distinct failure in compute_aggrisk. When all ground-motion fields for a realization produced zero loss for a particular aggregation group and loss type, no risk_by_event rows existed for that group. The quantile loop therefore never included that realization.

The issue reported a scenario example in which q95 was 2.13 under the existing calculation and 0.155 when all 600 events were included. This was an issue author's reported comparison, not a result reproduced by the present research branch.

PR #12200 corrected the scenario-risk path by adding a zero-loss outcome whose weight equals the sum of the missing realizations' weights. Its regression test compares the resulting quantiles with an event-level weighted inverted-CDF calculation. The PR was merged on 27 November 2026 [13].

The mechanism differs from #12195. The aggregate-curve path reconstructs a realization vector for each statistic. The scenario-risk path operates on event-level outcomes and adds the total omitted realization weight to the zero outcome. Both preserve the intended ensemble measure.

### 4.4 Adjacent issue that is not the same defect

PR #12017 corrected portfolio scenario quantiles that had been formed by summing quantiles of individual groups rather than computing quantiles from total portfolio losses per GMF [14]. This is a related quantile-semantics issue, but it is not the same zero-loss omission mechanism. It is included as context, not counted as a fourth instance of the invariant studied here.

## 5. Cross-path verification

A unit test of one helper is insufficient when multiple code paths independently construct statistics. A stronger verification relation is:

\[
T_{\mathrm{stored}}
\equiv T_{\mathrm{extracted}}
\equiv T_{\mathrm{CSV}},
\]

provided the three outputs represent the same aggregation, realization set, weights and statistic definition.

The first native event-based-risk QA fixture (case_01, job_ins.ini) performs the following checks:

1. Reconstruct the weighted result independently from the realization-level aggregate-curve rows.
2. Compare every extracted statistic with the corresponding stored Datastore statistic.
3. Run the public aggregate-curve-statistics CSV exporter.
4. Compare the generated total and policy/taxonomy CSV files with the extracted DataFrame, including numeric values and aggregation tags.
5. Preserve the distinction between absent rows, explicit NaNs and zero-valued results.

The RED/GREEN experiment is executed on GitHub Actions, not on a local machine. The frozen v2.0 protocol is preserved as experiment-protocol-run8-frozen.md and is identified by SHA-256 c18f5cb3f5881ed6a11a31837b237f8e851108467dda90385e9223941beafd7c.

Run #8 provided the first controlled cross-hardware confirmation: the pre-fix regression failed as expected and two independent GREEN runners passed the corrected native suite twice, the seven mathematical contract tests, three calculator controls, Datastore/extraction/CSV comparisons and Ruff [15].

Run #11 repeated the experiment under the same frozen protocol. The pre-fix RED failure was reproduced on an Intel Xeon 6975P-C runner; the corrected implementation passed on two independent GREEN runners, one Intel Xeon 6975P-C and one AMD EPYC 7763. Each GREEN runner repeated the native suite twice and passed all mathematical, calculator-control and lint checks [16]. The Intel RED/GREEN pair shared the same CPU model, kernel, OS, Python version and resource envelope. A second matched AMD EPYC 7763 cohort is available across Run #8 RED and Run #11 GREEN 1. The baseline and corrected requirements files are byte-identical; the editable OpenQuake source checkout is the intended code variable.

The recorded hardware cohorts support functional regression corroboration under the project's internal evidence rubric. Matching CPU and kernel descriptions does not prove identical physical hosts. The evidence is not a performance benchmark and does not establish a full Windows/macOS matrix.

### 5.1 Second native event-based fixture

A second existing event-based-risk QA fixture (case_05, job.ini) was executed without altering its configured minimum-loss threshold. Its realization weights were approximately 0.9 and 0.1. The independent reconstruction compared 110 finite weighted mean groups with the stored Datastore results. Forty groups had omitted realization rows, including six with a positive reconstructed mean. All 330 extracted statistic rows agreed with their corresponding stored arrays within the stated numerical tolerance. Four CSV files were generated, and the existing case_05 golden-file regression also passed. Both tests passed in the expansion workflow [18].

This extends the first fixture to unequal weights and a different aggregation configuration. The second fixture checks the means independently and the remaining statistics by cross-path comparison; it does not independently calculate every statistic, nor does it establish that the four generated CSV files were individually compared cell-by-cell by the new test. The existing golden-file test supplies a separate export control.

### 5.2 Independent scenario-risk quantile oracle

To test the distinct scenario-risk path in Section 4.3, the same research-only test was executed against the exact upstream merge of PR #12200 (e6ca9bbf20b62caff36c33f9fc651c07548187ff) and its first parent (dd53467e8ae516c2e801c6fcafb49745a02e622e). No upstream production code was altered. The test used three realizations with weights 0.2, 0.3 and 0.5 and event counts 3, 5 and 4. Each event carried its realization weight divided by the number of events in that realization. For each omission case, one aggregation group omitted all events of a single realization, while a second group retained the full ensemble as a control. An explicit dense vector including the known zero losses was evaluated using NumPy's weighted inverted-CDF quantile.

All three omission cases failed on the pre-fix source with the expected numerical assertion, and all three passed on the corrected source. The corrected results agreed with the dense reference at eight probabilities for each of two aggregation groups in each omission case (48 comparisons). The two original upstream regression parameters also passed [18]. Selected results for the 40th percentile, Q(0.4), are shown below.

| Omitted realization weight | Pre-fix Q(0.4) | Corrected Q(0.4) | Dense reference Q(0.4) |
|---:|---:|---:|---:|
| 0.2 | 63 | 49 | 49 |
| 0.3 | 63 | 14 | 14 |
| 0.5 | 21 | 0 | 0 |

These are synthetic event-loss units, not monetary estimates for an actual earthquake. The zero result at omitted weight 0.5 illustrates the importance of retaining a zero atom in the full distribution. At other probabilities, the error may differ in magnitude or be absent. The original 600-event issue example was not rerun. The RED and GREEN runners used different CPU models; their results are treated as cross-hardware functional corroboration rather than matched-hardware evidence.

### 5.3 Interpretation of the verification evidence

Cross-output equality alone cannot exclude a shared error in the statistical helper. Here the independently reconstructed weighted means and the explicit dense event quantile oracle supplement the Datastore/extraction/CSV checks. The expansion confirms two distinct computation paths under controlled inputs; the 2022 case remains source-history evidence. No new defect prevalence or performance estimate follows from these tests.

The verification approach is consistent with metamorphic testing for scientific software: related executions are compared through a relation that should hold even when a complete external oracle is difficult to obtain [9].

## 6. Implications

The cases point to a maintenance risk in mature scientific engines: a statistical invariant can be implemented correctly in one helper and still be violated by another function that independently constructs the same result. The 2022 and 2026 corrections show why source-level similarity or the existence of one regression test does not establish end-to-end consistency.

Three design implications follow.

First, sparse storage should carry explicit semantic contracts. A missing row should be interpreted as zero only when the producer guarantees that meaning. Missing because of an unavailable computation must not be silently converted to zero.

Second, calculations should centralize shared statistical semantics where practical. When storage or performance requirements require a separate implementation, that implementation should be tested against a reference path.

Third, regression tests should span output boundaries. Datastore values, extraction APIs and exported files are distinct products consumed by downstream users. Agreement between them is part of correctness, not merely a formatting concern.

## 7. Limitations and novelty boundary

This is a single-system, historical case study. It does not estimate how frequently this defect occurs across scientific software, nor does it quantify its prevalence in production seismic-risk portfolios. The numerical examples are drawn from public issue and pull-request records and two controlled native event-based QA fixtures and synthetic event-level scenario inputs; no production model dataset was reprocessed.

The probability-mixture derivations are standard consequences of weighted probability theory. The paper does not propose a new mean, variance or quantile estimator. The contribution is the synthesis of multiple OpenQuake implementation paths, the explicit distinction between absent-zero and unknown-missing semantics, and a reproducible cross-path verification strategy.

The present GitHub CI covers Ubuntu 24.04 and Python 3.13. The scenario experiments compare different hardware cohorts and exercise three omission cases, not a representative sample of real-world seismic portfolios. It does not constitute a full Windows/macOS matrix or an independent validation of every OpenQuake calculator.

## 8. Conclusion

Sparse representation is safe only when it preserves the statistical object represented by the full ensemble. When an omitted row means zero loss, its probability weight remains part of the model. Renormalizing only the retained rows changes the estimand; omitting an entire realization from a quantile calculation changes the distribution being sampled.

OpenQuake's 2022 and 2026 corrections show that this is not a new statistical principle but a recurring implementation risk across separate calculation paths. The practical contribution of this study is to make that invariant explicit and test it across the native calculation, stored statistics, extraction and exported outputs.

---

## References

[1] Scherbaum, F., and Kuehn, N. M. (2011). “Logic Tree Branch Weights and Probabilities: Summing up to One Is Not Enough.” *Earthquake Spectra*, 27(4), 1237–1251. https://doi.org/10.1193/1.3652744

[2] Musson, R. (2012). “On the Nature of Logic Trees in Probabilistic Seismic Hazard Assessment.” *Earthquake Spectra*, 28(3), 1291–1296. https://doi.org/10.1193/1.4000062

[3] Gerstenberger, M. C., Marzocchi, W., Allen, T., et al. (2020). “Probabilistic Seismic Hazard Analysis at Regional and National Scales: State of the Art and Future Challenges.” *Reviews of Geophysics*, 58(2), e2019RG000653. https://doi.org/10.1029/2019RG000653

[4] Danciu, L., et al. (2024). “The 2020 European Seismic Hazard Model: overview and results.” *Natural Hazards and Earth System Sciences*, 24, 3049–3073. https://doi.org/10.5194/nhess-24-3049-2024

[5] Markušić, S., et al. (2026). “Probabilistic seismic hazard analysis for Croatia: hazard mapping and Eurocode 8 implications.” *Bulletin of Earthquake Engineering*, 24, 9539–9579. https://doi.org/10.1007/s10518-026-02691-7

[6] Pagani, M., Monelli, D., Weatherill, G., et al. (2014). “OpenQuake Engine: An Open Hazard (and Risk) Software for the Global Earthquake Model.” *Seismological Research Letters*, 85(3), 692–702. https://doi.org/10.1785/0220130087

[7] Rubin, D. B. (1976). “Inference and Missing Data.” *Biometrika*, 63(3), 581–592. https://doi.org/10.1093/biomet/63.3.581

[8] Hyndman, R. J., and Fan, Y. (1996). “Sample Quantiles in Statistical Packages.” *The American Statistician*, 50(4), 361–365. https://doi.org/10.1080/00031305.1996.10473566

[9] Lin, X., Simon, M., and Niu, N. (2020; online 2018). “Exploratory Metamorphic Testing for Scientific Software.” *Computing in Science & Engineering*, 22(2), 78–87. https://doi.org/10.1109/MCSE.2018.2880577

[10] OpenQuake Engine documentation. “Event Based Damage and Risk — The PML and the loss curves.” https://docs.openquake.org/oq-engine/manual/latest/user-guide/outputs/event-based-risk-outputs.html

[11] OpenQuake Engine PR #7584 (2022). “Fixed the exporter aggrisk-stats in the case of zero losses.” https://github.com/gem/oq-engine/pull/7584

[12] OpenQuake Engine PR #12195 (2026). “Fix aggregate loss curve statistics for missing realizations.” https://github.com/gem/oq-engine/pull/12195

[13] OpenQuake Engine Issue #12198 and PR #12200 (2026). “Consider zero-loss GMM branches in scenario_risk quantiles.” https://github.com/gem/oq-engine/issues/12198 and https://github.com/gem/oq-engine/pull/12200

[14] OpenQuake Engine PR #12017 (2026). “Fix scenario aggregate risk quantiles.” https://github.com/gem/oq-engine/pull/12017

[15] Research validation repository, GitHub Actions Run #8. https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347

[16] Research validation repository, GitHub Actions Run #11. https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351

[17] Markušić, S., et al. (2026). Correction: Probabilistic seismic hazard analysis for Croatia: hazard mapping and Eurocode 8 implications. *Bulletin of Earthquake Engineering*, 24, 12433. https://doi.org/10.1007/s10518-026-02706-3

[18] Research validation repository, OQ Paper Expansion, GitHub Actions run 47690117026. https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47690117026
