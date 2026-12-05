# Experiment Protocol — Probability-Measure Preservation

**Version:** 2.0  
**Protocol status:** Frozen before the next controlled GitHub Actions run  
**Purpose:** functional correctness validation, not a performance benchmark

## 1. Research question and hypothesis

**Research question:** When a sparse aggregate output omits a realization because its contribution is known to be zero, do all downstream statistical paths preserve the original realization weights?

**Hypothesis:** Reconstructing the complete realization vector with implicit zeros and applying the original weights produces the same statistics as the equivalent dense representation. A path that renormalizes only the recorded rows violates this relation.

## 2. Primary and secondary checks

**Primary check:** the pre-fix implementation fails the sparse-realization weighted-mean regression, while the corrected implementation passes it.

**Secondary checks:**

- Stored Datastore statistics equal the independent extraction results for every extracted row.
- Total and policy/taxonomy CSV exports equal the corresponding extracted values and group tags.
- Explicit NaNs remain distinct from absent rows with zero semantics.
- Mathematical identities for the mean, variance, CDF and inverse-CDF quantiles pass.
- Selected existing calculator regression tests and Ruff pass.

No performance, throughput or timing claim is made.

## 3. Pinned source and input

- QA fixture: openquake/qa_tests_data/event_based_risk/case_01/job_ins.ini
- Pre-fix baseline: b93308b76a5e8ef207953d34a4b55659ecba6c77
- Upstream fix for the primary case: 33152a45782554e625226fa578c5baaa133cb31f
- Research branch: research/oq11-paper-validation
- Runner OS target: ubuntu-24.04
- Python target: 3.13
- Distribution mode: OQ_DISTRIBUTE=no

The exact workflow commit and checked-out source SHA are recorded in each runner identity record.

## 4. Independent variable and controls

**Independent variable:** source snapshot (pre-fix baseline versus corrected research branch).

**Controlled inputs:** same QA fixture, same test files, same dependency installation instructions, same Python major/minor version, same distribution mode, same numerical tolerances and same failure-detection rule.

The fixture is deterministic. A random seed is not applicable. Warmups, timed iterations, CPU affinity, NUMA binding, prefaulting and compiler flags are not applicable because this experiment measures functional correctness, not performance.

## 5. RED protocol

1. Check out the research branch workflow and test harness.
2. Create a separate worktree at the exact pre-fix baseline SHA.
3. Install the engine dependencies from that pre-fix source.
4. Run test_sparse_realization_research.py.
5. Require a numerical assertion failure in test_sparse_curve_mean.
6. Reject setup, collection or unrelated failures as invalid RED evidence.
7. Preserve the raw log and runner identity.

## 6. GREEN protocol

Two independent GitHub-hosted runner jobs execute the same corrected source and environment instructions.

Within each GREEN job:

1. Capture runner identity and installed dependency versions.
2. Run the native OpenQuake research tests twice.
3. Compare all extracted statistics with the stored agg_curves-stats arrays.
4. Generate the total aggregate CSV and policy/taxonomy CSV.
5. Compare CSV values and group tags with the extracted DataFrame.
6. Run the six mathematical probability-mass contract tests.
7. Run three selected existing calculator regression controls.
8. Run Ruff.
9. Preserve raw logs and runner identity as GitHub Actions artifacts.

The two GREEN jobs are independent runner instances. They are assigned to separate hardware cohorts if their recorded CPU or other material hardware attributes differ. Results are not pooled for performance analysis.

## 7. Runner identity and raw evidence

Each job records:

- GitHub run ID, attempt, job name, workflow commit and checked-out source SHA;
- runner name, OS, architecture and image version where available;
- OS release, kernel and Python version;
- CPU model, logical CPUs, physical-core estimate, sockets, NUMA nodes and cache topology;
- total memory;
- installed package versions and pip-freeze SHA-256;
- protocol file SHA-256, baseline SHA and QA fixture.

Unavailable metadata is recorded as UNKNOWN, never inferred. Raw identity and test logs are uploaded as per-job GitHub Actions artifacts. The run URL and job IDs are recorded in the evidence ledger after completion.

## 8. Failure and exclusion rules

- RED is valid only if the named regression test fails with the expected numerical assertion mismatch.
- A dependency-install, collection or unrelated failure is an invalid RED result.
- GREEN is valid only if every required test and lint step passes.
- No failed run is silently discarded; the reason and corrective action are recorded.
- Hardware-mismatched runs are not combined into one performance cohort.
- This experiment makes no performance ranking or hardware-dependent speed claim.

## 9. Re-run and evidence classification

Runs #5–#7 are preliminary because hardware identity was not captured. Run #9 is invalid because the capture script was absent and the research tests were skipped. Run #10 passed after recovery but used the updated working protocol rather than the frozen v2.0 file; it is supplementary.

Run #8 completed with two independent GREEN runner instances and two within-job repetitions of the native tests. It provided Level B cross-hardware functional corroboration but no matched RED/GREEN hardware pair.

Run #11 repeated the test under the exact frozen v2.0 protocol (SHA-256 c18f5cb3f5881ed6a11a31837b237f8e851108467dda90385e9223941beafd7c). The RED failure and corrected GREEN pass were observed on matched Intel Xeon 6975P-C/AWS runners. A second matched AMD EPYC 7763/Azure cohort is formed by Run #8 RED and Run #11 GREEN 1. The two GREEN jobs in Run #11 each repeated the native suite twice and passed the seven mathematical contract tests, three calculator controls, CSV/Datastore comparisons and Ruff.

**Evidence class: Level A matched-hardware functional regression evidence.** No performance or speed claim is made. The full cross-platform Windows/macOS matrix remains untested.

## 10. Reproduction

All validation runs through .github/workflows/oq11-native-research.yml on GitHub Actions. No local checkout, local Python execution or local test run is part of this protocol.


## 11. Run #8 warning triage

The native and calculator test logs include non-blocking warnings from the existing environment:

- A PytestConfigWarning reports the unknown DJANGO_SETTINGS_MODULE option when the standalone mathematical tests run under the repository's root pytest configuration; the mathematical tests do not require Django.
- Deprecation warnings originate in existing dependency code using datetime.utcfromtimestamp under Python 3.13.18.

No warning points to the changed research tests or the OpenQuake zero-weight correction. These warnings are recorded rather than silently suppressed.
