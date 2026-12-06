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

## 4. Preliminary GitHub Actions runs

- [Run #5](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47469810990): first valid RED/GREEN run; native tests, CSV comparison, three calculator controls and Ruff passed. No hardware fingerprint was captured.
- [Run #6](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47470980138): added six mathematical contract tests; passed, but no hardware fingerprint was captured.
- [Run #7](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471310769): repeated the expanded suite after the literature and paper update; passed, but no hardware fingerprint was captured.

Runs #5–#7 are retained as preliminary evidence, not matched replication.
- [Run #10](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473447409): recovery run after restoring the runner-identity script and seven-test suite; all checks passed. It used the updated working protocol file rather than the frozen v2.0 file, so it is supplementary and not used for the primary evidence classification.
- [Run #9](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47472946448) is an invalid harness run: the runner-identity capture script was absent from the documentation commit, so identity capture failed and all research tests were skipped. It is not counted as RED or GREEN evidence. The missing script and the seven-test file are restored in the subsequent research commit.

## 5. Controlled GitHub Actions evidence

[Run #8 — 5 December 2026](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347)

| Job/check | Result | Meaning |
|---|---|---|
| RED: pre-fix snapshot | PASS (expected failure reproduced) | The named sparse-realization regression failed with a numerical assertion mismatch on b93308b |
| GREEN replica 1 | PASS | Native research suite passed twice |
| GREEN replica 2 | PASS | Native research suite passed twice |
| Mathematical contract tests | 7/7 PASS on each GREEN runner | Mean, variance, CDF, inverse-CDF, all-zero and explicit-NaN semantics |
| Datastore vs independent extraction | PASS on both GREEN runners | Every extracted statistic matched the stored dataset |
| Total aggregate CSV | PASS on both GREEN runners | Generated CSV matched extracted statistics |
| Policy/taxonomy CSV | PASS on both GREEN runners | Grouped CSV values and tags matched |
| Existing calculator regression controls | 3/3 PASS on each GREEN runner | Selected upstream event-based risk tests passed |
| Ruff | PASS on both GREEN runners | No lint errors in checked files |

### Run identity and hardware

| Runner | Job ID | CPU | Logical / physical cores | Memory | Kernel |
|---|---:|---|---:|---:|---|
| RED | 145522262819 | AMD EPYC 7763 | 4 / 2 | 16.37 GB | 7.0.0-1020-azure |
| GREEN 1 | 145522263045 | AMD EPYC 9V74 | 4 / 2 | 16.37 GB | 7.0.0-1020-azure |
| GREEN 2 | 145522263197 | Intel Xeon 6975P-C | 4 / 2 | 16.08 GB | 7.0.0-1018-aws |

Both GREEN runners used Ubuntu 24.04.5 LTS, Python 3.13.18, GitHub runner image 20261129.29.1, 77 installed packages and the same pip-freeze SHA-256: 0a1cf7657699ab2733faf3da30a8ad8576d287c3b51853cabe23f70a5c141bcc. The baseline and corrected requirements files have identical Git blob SHAs; the full pip-freeze hashes differ because the editable OpenQuake source checkout differs.

The GREEN runners have a comparable resource envelope but different CPU models and kernels. Runner names were GitHub Actions 1000025307 and 1000025308; the RED runner was GitHub Actions 1000025306. They are retained as separate hardware cohorts; no performance results are pooled.

### Artifacts

- RED: [artifact 15912665315](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347/artifacts/15912665315)
- GREEN 1: [artifact 15912490964](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347/artifacts/15912490964)
- GREEN 2: [artifact 15911269280](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47471919347/artifacts/15911269280)

Each artifact contains runner identity JSON, runner diagnostics, pip-freeze output and the raw test logs for its job.

**Evidence classification for Run #8 alone:** Level B cross-hardware functional corroboration. Run #11 below supplies the matched-hardware replication.

## 6. Controlled matched-hardware run #11

[Run #11 — 5 December 2026](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351)

Run #11 used the frozen v2.0 protocol with SHA-256 c18f5cb3f5881ed6a11a31837b237f8e851108467dda90385e9223941beafd7c.

| Job/check | Result | Meaning |
|---|---|---|
| RED: pre-fix snapshot | PASS (expected failure reproduced) | test_sparse_curve_mean failed with the expected numerical assertion mismatch |
| GREEN replica 1 | PASS | Native suite passed twice |
| GREEN replica 2 | PASS | Native suite passed twice |
| Mathematical contract tests | 7/7 PASS on each GREEN runner | Mean, variance, CDF, inverse-CDF, all-zero and explicit-NaN semantics |
| Datastore vs independent extraction | PASS on both GREEN runners | Every extracted statistic matched the stored dataset |
| Total aggregate CSV | PASS on both GREEN runners | Generated CSV matched extracted statistics |
| Policy/taxonomy CSV | PASS on both GREEN runners | Grouped CSV values and tags matched |
| Existing calculator regression controls | 3/3 PASS on each GREEN runner | Selected upstream event-based risk tests passed |
| Ruff | PASS on both GREEN runners | No lint errors in checked files |

### Run identity and hardware

| Role | Job ID | Runner | CPU | Logical / physical cores | Memory | Kernel |
|---|---:|---|---|---:|---:|---|
| RED | 145527488124 | 1000025326 | Intel Xeon 6975P-C | 4 / 2 | 16.08 GB | 7.0.0-1018-aws |
| GREEN 1 | 145527487905 | 1000025325 | AMD EPYC 7763 | 4 / 2 | 16.37 GB | 7.0.0-1020-azure |
| GREEN 2 | 145527488211 | 1000025327 | Intel Xeon 6975P-C | 4 / 2 | 16.08 GB | 7.0.0-1018-aws |

All three runners used Ubuntu 24.04.5 LTS, Python 3.13.18, pip 26.3 and runner image 20261129.29.1. Each had 77 installed packages. The two GREEN runners shared pip-freeze SHA-256 cf425b9cceba6e1136f8301964a6f67f8c7f299ad19d891a605953317184b8c8. The RED hash differs because the editable OpenQuake source checkout is the pre-fix worktree; the baseline and corrected requirements files have identical Git blob SHAs.

### Matched hardware cohorts

- **Intel Xeon 6975P-C / AWS:** Run #11 RED runner 1000025326 and GREEN runner 1000025327 share the same CPU model, kernel, OS, Python version and resource envelope. Run #8 GREEN 2 provides an additional independent corrected-runner instance in this cohort.
- **AMD EPYC 7763 / Azure:** Run #8 RED runner 1000025306 and Run #11 GREEN 1 runner 1000025325 share the same CPU model, kernel, OS, Python version and resource envelope.

The two GREEN runners each executed the native suite twice. The RED/GREEN comparisons are functional pass/fail checks, not timing comparisons.

### Artifacts

- RED: [artifact 15912428347](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351/artifacts/15912428347)
- GREEN 1: [artifact 15912932627](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351/artifacts/15912932627)
- GREEN 2: [artifact 15912921445](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351/artifacts/15912921445)

Each artifact contains runner identity JSON, runner diagnostics, pip-freeze output and raw test logs.

**Evidence classification: Level A — matched-hardware functional regression evidence.** No performance claim is made.

## 7. Evidence boundaries

- The q95 comparison in Issue #12198 is an issue author's report, not an independent reproduction in this research branch.
- PR #12200 is an independent maintainer contribution, not a Johnny Kao contribution.
- The two event-based native fixtures and the synthetic scenario inputs are controlled tests, not production earthquake portfolios.
- The original CI verifies #12195. The expansion independently verifies the #12200 native function on synthetic inputs; the issue author's original 600-event case remains unreproduced.
- No production impact, cross-project prevalence or broad failure rate has been established.

## 8. Expansion evidence — 7 December 2026

See [the expansion run record](evidence/run-47690117026.md). The run completed successfully; 3 expected scenario RED failures, 3 scenario GREEN passes, 2 upstream regression parameters and 2 second-fixture tests passed. The second fixture yielded 110 mean groups, 40 sparse groups, 6 positive sparse groups, 330 extracted rows and 4 CSVs. The 48 corrected scenario quantile comparisons matched the dense oracle. The expansion's artifacts are subject to 90-day retention and require preservation before publication.
