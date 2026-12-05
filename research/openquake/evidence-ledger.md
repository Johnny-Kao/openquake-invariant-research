# Evidence Ledger — OpenQuake Sparse-Realization Study

**Last updated:** 5 December 2026  
**Repository:** Johnny-Kao/openquake-invariant-research  
**Research branch:** research/oq11-paper-validation

## 1. Primary upstream evidence

| ID | Source | Date/status | Evidence captured |
|---|---|---|---|
| E01 | [PR #7584](https://github.com/gem/oq-engine/pull/7584) | Merged 16 Feb 2022 | calc_stats changed from selected/renormalized weights to full zero-filled realization vector; tests added for aggcurves-stats and aggrisk-stats |
| E02 | [PR #12195](https://github.com/gem/oq-engine/pull/12195) | Merged 27 Nov 2026 | save_curve_stats changed to preserve missing realization weights; issue examples: 480-year mean 207.80 → 103.90; 960-year mean 462.34 → 231.17 |
| E03 | [Issue #12198](https://github.com/gem/oq-engine/issues/12198) | Closed 27 Nov 2026 | Scenario-risk quantile path omitted a fully zero-loss GMM branch; issue author reported q95 2.13 vs 0.155 when all 600 events were included |
| E04 | [PR #12200](https://github.com/gem/oq-engine/pull/12200) | Merged 27 Nov 2026 | compute_aggrisk now includes a zero-loss outcome carrying the total weight of missing realization groups |
| E05 | [PR #12017](https://github.com/gem/oq-engine/pull/12017) | Merged 28 Oct 2026 | Adjacent but distinct scenario portfolio-quantile correction; excluded from the zero-loss defect count |

## 2. Source-code evidence

- Upstream base snapshot for the #12195 change: 80bc22507cdd3da87cb15bd9892f3a32354ec2c6.
- #12195 merge commit: 33152a45782554e625226fa578c5baaa133cb31f.
- #12195 PR head commit: 7c1c35d6d4c5e56d3b8f8b567218a6b4b617699d.
- Pre-fix research snapshot used for RED: b93308b76a5e8ef207953d34a4b55659ecba6c77.

## 3. Research implementation

| File | Purpose |
|---|---|
| openquake/calculators/tests/test_sparse_realization_research.py | Native sparse-realization regression; expected to fail on the pre-fix snapshot |
| openquake/calculators/tests/oq11_research_test.py | Native OpenQuake case; compares stored Datastore statistics, independent extraction and CSV export |
| .github/workflows/oq11-native-research.yml | GitHub Actions RED/GREEN workflow |

The native test uses the existing case_01/job_ins.ini QA fixture. The tested aggregation group has two equally weighted realizations; the sparse curve rows do not include all realizations.

## 4. GitHub Actions evidence

[Run #5 — 5 December 2026](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47469810990)

| Job/check | Result | Meaning |
|---|---|---|
| RED: pre-fix snapshot | PASS (expected failure reproduced) | The regression test failed on b93308b, with a numerical assertion mismatch |
| GREEN: native research tests | PASS | Corrected implementation passed |
| Datastore vs independent extraction | PASS | Every extracted statistic matched the stored dataset |
| Total aggregate CSV | PASS | Generated CSV matched extracted statistics |
| Policy/taxonomy CSV | PASS | Grouped CSV values and tags matched |
| Existing calculator regression controls | 3/3 PASS | Selected upstream event-based risk tests passed |
| Ruff | PASS | No lint errors in checked files |

The RED job's successful conclusion means that the expected pre-fix failure was detected. It does not mean the old code passed.

The GREEN run used GitHub-hosted Ubuntu 24.04 and Python 3.13. It is not a full operating-system matrix.

## 5. Evidence boundaries

- The q95 comparison in Issue #12198 is an issue author's report, not an independent reproduction in this research branch.
- PR #12200 is an independent maintainer contribution, not a Johnny Kao contribution.
- The current native test is a controlled QA fixture, not a production earthquake portfolio.
- The research branch's CI verifies the #12195 path and cross-output consistency; it does not independently rerun the #12200 scenario-risk test.
- No production impact, cross-project prevalence or broad failure rate has been established.
