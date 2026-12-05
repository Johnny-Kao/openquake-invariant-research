# Claim-Evidence Map

| Claim ID | Manuscript claim | Primary evidence | Status and boundary |
|---|---|---|---|
| C01 | Realization weights carry the probabilistic meaning of the ensemble | Scherbaum & Kuehn 2011; Musson 2012; Gerstenberger et al. 2020 | Established theory; not a new contribution |
| C02 | An absent realization row in the examined QA case means zero loss | OpenQuake aggregation semantics; PR #12195 source and tests | Applies only where producer semantics guarantee zero |
| C03 | The pre-fix save_curve_stats path renormalized weights of recorded rows | PR #12195 patch; pre-fix RED test on commit b93308b | Directly supported |
| C04 | Omitting zero mass changes mean and variance | Algebra in Section 3; seven mathematical contract tests | Derived result; standard probability theory |
| C05 | Quantile treatment depends on the selected definition | Hyndman & Fan 1996; OpenQuake weighted-quantile helper; PR #12200 test | Implementation-specific; interpolation and inverted-CDF definitions are kept separate |
| C06 | The same measure-preservation rule appeared in multiple OpenQuake paths | PR #7584, PR #12195, Issue #12198 and PR #12200 | Three related cases; mechanisms and statistical units differ |
| C07 | A prior fix in calc_stats did not guarantee consistency in save_curve_stats | PR #7584 and PR #12195 source diffs | Supported by public source history |
| C08 | The corrected native path agrees across Datastore, extraction and CSV | oq11_research_test.py; GitHub Actions Runs #8 and #11 | Verified on the specified QA fixture and two GREEN runner environments |
| C09 | The mathematical contract tests pass on independent runners | Run #11 logs and runner artifacts; matched RED/GREEN hardware cohorts documented in the Run #11 identity record | Seven tests on each GREEN runner; no performance claim |
| C10 | The defect class is common across scientific software | No denominator or cross-project sample | Not established; do not claim |
| C11 | The reported q95 change in Issue #12198 is independently reproduced here | Issue #12198 only | Not established; attribute as issue-author report |
| C12 | The fixes materially changed production risk decisions at scale | No production portfolio was reprocessed | Not established; do not claim |

## Source links

- [Scherbaum & Kuehn (2011)](https://doi.org/10.1193/1.3652744)
- [Musson (2012)](https://doi.org/10.1193/1.4000062)
- [Gerstenberger et al. (2020)](https://doi.org/10.1029/2019RG000653)
- [PR #7584](https://github.com/gem/oq-engine/pull/7584)
- [PR #12195](https://github.com/gem/oq-engine/pull/12195)
- [Issue #12198](https://github.com/gem/oq-engine/issues/12198)
- [PR #12200](https://github.com/gem/oq-engine/pull/12200)
- [Run #8](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347); [Run #11](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351)
