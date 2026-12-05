# Experiment Protocol — Probability-Measure Preservation

## 1. Objective

Verify that an omitted realization row with defined zero-loss semantics does not remove its original probability weight from aggregate statistics, and that equivalent OpenQuake output paths remain consistent.

## 2. Pinned case and baseline

- QA case: openquake/qa_tests_data/event_based_risk/case_01/job_ins.ini
- Pre-fix snapshot for RED: b93308b76a5e8ef207953d34a4b55659ecba6c77
- Corrected source: research branch research/oq11-paper-validation
- Runner: GitHub-hosted Ubuntu 24.04
- Python: 3.13

## 3. RED protocol

1. Check out the pre-fix commit.
2. Install the engine dependencies on the GitHub runner.
3. Run test_sparse_realization_research.py.
4. Require a numerical assertion failure in test_sparse_curve_mean.
5. Treat setup, collection or unrelated failures as invalid RED evidence.

Run #5 reproduced the expected assertion failure against the pre-fix snapshot.

## 4. GREEN protocol

1. Check out the corrected research branch.
2. Run the sparse-realization native regression.
3. Run oq11_research_test.py, which performs a native event-based risk calculation.
4. Compare all extracted statistic rows with the stored agg_curves-stats arrays.
5. Run the public aggcurves-stats CSV exporter.
6. Compare both the total CSV and the policy/taxonomy CSV with the extracted DataFrame, including values and group tags.
7. Run selected existing event-based calculator regression controls.
8. Run Ruff.

Run #5 passed all GREEN steps.

## 5. Mathematical contract tests

The research test suite checks:

- Dense and sparse representations reconstruct the same realization vector.
- Weighted mean is unchanged by representation.
- Weighted variance follows the zero-mass mixture identity.
- The full CDF contains the omitted zero probability mass.
- Inverse-CDF quantiles include the zero atom.
- An all-zero ensemble remains a valid distribution.
- An explicit NaN is not silently converted into zero.

These tests validate the mathematical identities separately from OpenQuake's implementation-specific weighted-quantile interpolation.

## 6. Interpretation

The experiment establishes correctness for the pinned QA case and the tested Linux/Python environment. It does not establish:

- correctness across all OpenQuake calculators;
- correctness on Windows or macOS;
- production-scale impact;
- prevalence of the defect in other scientific software;
- equivalence between OpenQuake's interpolated weighted quantiles and the inverted-CDF quantile definition.

## 7. Reproduction

All validation is run through .github/workflows/oq11-native-research.yml on GitHub Actions. No local checkout or local test execution is part of this protocol.
