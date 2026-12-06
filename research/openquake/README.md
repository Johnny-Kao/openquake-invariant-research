# OpenQuake Probability-Measure Preservation Study

This directory contains a Working Paper and reproducible research records concerning zero-loss realization handling in OpenQuake risk aggregation.

## Research question

When sparse output omits a realization because its contribution is known to be zero, how can downstream statistical paths preserve the original ensemble probability measure?

## Contents

- [Working Paper](working-paper.md)
- [Literature review](literature-review.md)
- [Prior-art and novelty boundary](prior-art-and-novelty.md)
- [Evidence ledger](evidence-ledger.md)
- [Experiment protocol](experiment-protocol.md)
- [Expansion protocol v3.0](expansion-protocol.md)
- [Expansion GC (completed successfully)](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47690117026)
- [Reference audit](reference-audit.md)
- [Run #8 frozen protocol](experiment-protocol-run8-frozen.md)
- [Claim-evidence map](claim-evidence-map.md)
- [Scholarly QC](scholarly-qc.md)
- [Run #8 identity record](evidence/run-47471919347.md)
- [Run #11 identity record](evidence/run-47473520351.md)
- [Expansion v3.0 results](evidence/run-47690117026.md)
- [Mathematical contract tests](tests/test_probability_mass_contract.py)

## Validation

All tests run on GitHub Actions. No local test environment is used.

- [Research branch](https://github.com/Johnny-Kao/openquake-invariant-research/tree/research/oq11-paper-validation)
- [Primary OQ-11 validation, Run #11](https://github.com/Johnny-Kao/openquake-invariant-research/actions/runs/47473520351)

## Scope

This is a bounded, single-system case study. It does not claim a new statistical estimator, a general missing-data method, or a measured defect prevalence across scientific software. See the novelty-boundary document before reusing the research claims.

