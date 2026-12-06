# Scholarly QC — OpenQuake Working Paper

**Review version:** 0.5  
**Review date:** 7 December 2026  
**Status:** Empirical and claim-evidence review complete within the stated scope; conditional scholarly QC, not Content Lock.

## 1. Research question and contribution

- [x] The research question is explicit and bounded.
- [x] The paper distinguishes a known implicit zero from unknown missing data, explicit NaN and threshold-discarded small losses.
- [x] The mathematical derivations are separated from the empirical OpenQuake case study.
- [x] The manuscript does not claim a new estimator or a new theory of zero-inflated data.
- [x] The 2022 PR #7584 is acknowledged as direct prior art.
- [x] PR #12200 is attributed to its independent contributors, not to Johnny Kao.
- [x] PR #12017 is treated as adjacent quantile semantics, not counted as the same defect.

**Assessment:** Moderate, methodological/empirical contribution. The defensible contribution is the longitudinal synthesis of multiple paths and the cross-path verification strategy.

## 2. Literature and novelty

- [x] Logic-tree probability semantics covered by Scherbaum & Kuehn (2011), Musson (2012) and Gerstenberger et al. (2020).
- [x] Recent OpenQuake applications covered by Danciu et al. (2024) and Markušić et al. (2026).
- [x] OpenQuake architecture covered by Pagani et al. (2014).
- [x] Missing-data inference distinguished using Rubin (1976).
- [x] Quantile-definition differences covered by Hyndman & Fan (1996).
- [x] Scientific-software metamorphic testing covered by Lin et al. (2020).
- [x] Direct software prior art checked against PR #7584, #12195 and #12200.
- [ ] Full systematic database search (e.g. Scopus/Web of Science) not performed.

**Assessment:** Targeted literature review complete for this draft; do not describe it as a systematic review or claim that no prior work exists.

## 3. Mathematical and empirical correctness

- [x] Mean bias derivation checked.
- [x] Variance identity checked, including both possible bias directions.
- [x] CDF mixture identity checked.
- [x] Inverse-CDF quantile relation stated with its definition.
- [x] OpenQuake interpolation quantiles distinguished from scenario-risk inverted-CDF quantiles.
- [x] Seven mathematical contract tests passed on both GREEN runners.
- [x] RED failure reproduced on the pre-fix snapshot.
- [x] Corrected native research suite passed twice on each of two GREEN runners.
- [x] Stored Datastore statistics compared with independent extraction.
- [x] Total and policy/taxonomy CSV outputs compared with extraction.
- [x] Three selected existing calculator regression controls passed on both GREEN runners.
- [x] Ruff passed on both GREEN runners.

**Assessment:** Level A matched-hardware functional regression evidence. Run #11 provides a matched Intel Xeon RED/GREEN pair and a second matched AMD EPYC pair across Run #8 and Run #11. No performance claim is made. See the Run #8 and Run #11 identity records.

Run #9 is excluded: the runner-identity capture script was missing from the documentation commit, so all test steps were skipped. This was a research-branch packaging error, not an OpenQuake test failure. The script and seven-test file were restored. Run #10 passed as a recovery run; Run #11 then passed under the frozen v2.0 protocol and is the primary qualified evidence.

## 4. Source and citation integrity

- [x] Primary claims about code behavior cite the exact upstream PRs/issues.
- [x] Numerical values from PR #12195 are attributed to its report.
- [x] The q95 comparison from Issue #12198 is attributed to the issue author and is not described as independently reproduced.
- [x] DOI references were checked against publisher/index records.
- [x] The OpenQuake documentation's zero, NaN and minimum_asset_loss semantics are not conflated.
- [x] Full text reviewed for Gerstenberger et al. (2020), Danciu et al. (2024), Markušić et al. (2026), Hyndman & Fan (1996) and Lin et al. (2020).
- [x] Restricted-access sources (Scherbaum & Kuehn 2011, Musson 2012, Pagani et al. 2014) and Rubin (1976) are used only for abstract-/metadata-supported background claims; no inaccessible detailed findings are asserted.

## 5. Warnings and limitations

- [x] PytestConfigWarning for DJANGO_SETTINGS_MODULE is recorded; the standalone mathematical tests do not require Django.
- [x] Dependency deprecation warnings under Python 3.13.18 are recorded as pre-existing and outside changed code.
- [x] Two native event-based QA fixtures were executed; case_05 contains 40 sparse groups including six with a positive mean.
- [x] No production portfolio was reprocessed.
- [x] #12200 independently verified on exact upstream parent/merge with three synthetic omission cases; 48 GREEN quantile comparisons and two original regression parameters passed. Original 600-event example remains attributed and unreproduced.
- [x] Windows/macOS and full upstream CI matrices were not tested.
- [x] Cross-project prevalence is not established.

## 6. Final evidence and language review

The expansion run completed successfully (see evidence/run-47690117026.md). Its raw logs were audited against the numerical statements in Section 5. All reported test counts and selected quantile values are traceable. The manuscript distinguishes independently computed means/quantiles from agreement across output paths, and differentiates original issue results from synthetic research results. No cross-hardware performance or production prevalence claims are made. The 2022 correction is source-history evidence only. The first-path hardware cohort label is an internal rubric, not proof of same physical host.

| Dimension | Status | Notes |
|---|---|---|
| Research question | PASS | Bounded sparse weighted-ensemble semantics |
| Contribution / novelty | PASS (moderate) | Longitudinal synthesis plus two-path verification, not new probability theory |
| Literature coverage / recency | CONDITIONAL | Targeted search only; restricted source access; closest scholarly overlap not exhaustively excluded |
| Citation relevance | PASS for reviewed claims | Source-bound claims; [6] now used explicitly |
| Citation authenticity | CONDITIONAL | Prior metadata audit retained; full final reference check and restricted access limitations remain |
| Claim support | PASS for empirical claims | Claims C01–C17; raw expansion logs and reference audit |
| Methodological validity | PASS within scope | Two native event-based fixtures; exact scenario parent/merge; no performance claim |
| Reproducibility | CONDITIONAL | Pinned code and protocol, run records and artifacts exist; durable archive still required |
| Limitations / overclaim | PASS | Synthetic and QA-only results; no original issue rerun or prevalence claim |
| Internal consistency | PASS for revised research scope | Separate quantile definitions; q=1 boundary stated |
| Submission suitability | PENDING | User approval and evidence-preservation/formatting phases |

## 7. Remaining gates

- Restricted full texts of Scherbaum & Kuehn and Musson remain unavailable. Relevant Rubin pages and Pagani introduction were accessed; no unsupported full-text review is claimed.
- Final citation authenticity audit, language review and user approval before Content Lock.
- Preserve expiring Actions artifacts in the evidence-preservation phase.
- No PDF, SSRN package or publication metadata has been finalized.
