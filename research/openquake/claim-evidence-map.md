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

| C13 | Second native fixture has unequal weights and independently verified sparse means | Expansion run 47690117026, job 146210420103 | 110 mean groups; 40 sparse; 6 positive sparse; 330 extracted rows; 4 CSVs generated; 2 tests passed |
| C14 | The scenario omission mechanism reproduces independently on upstream pre-fix source | Expansion run 47690117026, jobs 146210420089 / 146210419936 | 3 expected RED assertion failures, 3 GREEN passes; 2 original upstream passes |
| C15 | The 48 corrected scenario quantiles agree with an explicitly dense event oracle | Same expansion run, GREEN log | 3 omissions × 2 groups × 8 probabilities; synthetic losses only |
| C16 | Q(0.4) values change from 63, 63, 21 to 49, 14, 0 | Expansion RED/GREEN raw logs and run record | Arbitrary synthetic loss units; not original issue results |
| C17 | Cross-path equality is not a fully independent numerical oracle | Test source: shared statistical helpers and independent weighted means | Bound the claim; do not infer all statistics independently verified |

## Source links

- [Scherbaum & Kuehn (2011)](https://doi.org/10.1193/1.3652744)
- [Musson (2012)](https://doi.org/10.1193/1.4000062)
- [Gerstenberger et al. (2020)](https://doi.org/10.1029/2019RG000653)
- [PR #7584](https://github.com/gem/oq-engine/pull/7584)
- [PR #12195](https://github.com/gem/oq-engine/pull/12195)
- [Issue #12198](https://github.com/gem/oq-engine/issues/12198)
- [PR #12200](https://github.com/gem/oq-engine/pull/12200)
- [Run #8](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347); [Run #11](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351)

- [Expansion run](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47690117026)
- [Expansion evidence record](evidence/run-47690117026.md)
