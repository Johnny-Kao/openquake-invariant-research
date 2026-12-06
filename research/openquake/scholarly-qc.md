# Scholarly QC — OpenQuake Working Paper

**Review version:** 0.4  
**Review date:** 7 December 2026  
**Status:** Conditional pass for continued drafting; not Content Lock.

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
- [x] Only one OpenQuake QA fixture was used.
- [x] No production portfolio was reprocessed.
- [x] The #12200 scenario-risk path was source-reviewed but not independently rerun in this research branch.
- [x] Windows/macOS and full upstream CI matrices were not tested.
- [x] Cross-project prevalence is not established.

## 6. Remaining work before Content Lock

1. Review full text of all cited academic sources and verify page-level support for every claim.
2. Decide whether a second native QA fixture is necessary to broaden the empirical case.
3. Independently reproduce the #12200 scenario-risk quantile test if the paper retains it as a full case study; otherwise narrow it to source-history evidence.
4. Conduct a final line-by-line Claim-Evidence Map audit.
5. Complete language, structure and reference-format QC.
6. Obtain user review and approval before Content Lock.

No PDF, SSRN package or publication metadata has been finalized.

## 7. Expansion in progress

The case_05 output-contract test and an independent three-parameter scenario-risk dense oracle have been committed. Their GitHub Actions run is [47690117026](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47690117026). Results are not claimed before raw-log review. See reference-audit.md for the bibliographic and claim-boundary audit. Restricted full-text access and the absence of a systematic database search remain explicit limitations.
