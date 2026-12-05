# Prior Art and Novelty Boundary

**Review date:** 5 December 2026  
**Scope:** OpenQuake weighted risk aggregation, sparse realization outputs, zero-loss semantics and quantile calculation.

## 1. Main conclusion

The mathematical principle is established prior art. The paper must not claim to invent zero-mass mixture distributions, weighted means, weighted quantiles, probability-mass preservation or metamorphic testing.

The defensible contribution is a longitudinal software-correctness case study: OpenQuake corrected the same underlying measure-preservation rule in several independently implemented aggregation paths, across different versions and statistical outputs. The research adds a formalized contract and a reproducible cross-path verification strategy.

**Novelty assessment: moderate, primarily methodological and empirical rather than mathematical.**

## 2. Direct OpenQuake prior art

| Source | Date | What it established | Relationship to this study |
|---|---|---|---|
| [PR #7584](https://github.com/gem/oq-engine/pull/7584) | 16 Feb 2022 | Changed the shared calc_stats helper to reconstruct full realization vectors with implicit zeros and original weights; added expected-output checks for aggcurves-stats and aggrisk-stats | Direct prior art; proves the invariant was already implemented in one path |
| [PR #12195](https://github.com/gem/oq-engine/pull/12195) | 27 Nov 2026 | Corrected save_curve_stats, which had renormalized only weights for rows present | Primary case contributed by Johnny Kao |
| [Issue #12198](https://github.com/gem/oq-engine/issues/12198) | 26 Nov 2026 | Identified a missing zero-loss GMM branch in scenario-risk quantiles | Independent report of the same general weight-omission risk in another path |
| [PR #12200](https://github.com/gem/oq-engine/pull/12200) | 27 Nov 2026 | Added the missing zero-loss outcome with the aggregate weight of omitted realizations | Independent implementation case; not Johnny's code contribution |
| [PR #12017](https://github.com/gem/oq-engine/pull/12017) | 28 Oct 2026 | Corrected portfolio quantiles to use total losses per GMF rather than summing group quantiles | Adjacent quantile-semantics issue; not counted as the same defect |

### 2.1 Why PR #7584 matters

PR #7584 modified the shared calc_stats helper. The old implementation selected weights for only the rows present in a group and normalized those weights. The corrected implementation allocated a full-length zero vector, inserted recorded values at their realization indices, and applied the original weight vector.

The PR added expected CSV checks for both aggregate curve statistics and aggregate risk statistics. The 3.14 release notes describe the earlier zero-loss-realization exporter error.

This establishes that the principle in #12195 was not new. The research question is why the same semantic requirement was not enforced in a separate function that wrote agg_curves-stats.

### 2.2 Why PR #12200 is related but not identical

PR #12200 handles scenario-risk quantiles over event-level outcomes. When an entire realization is absent for an aggregation group, it adds one zero-loss outcome whose weight equals the sum of the omitted realization weights.

That is not the same data structure or sampling unit as the realization-vector reconstruction in #12195. It is evidence that the same probability-mass requirement appears in a separate quantile path.

### 2.3 Adjacent issue excluded from the defect class

PR #12017 addressed the construction of portfolio quantiles from total losses per GMF rather than by summing group quantiles. It concerns the definition of portfolio quantiles, not the omission of zero-loss realization weight. It may be cited as context for quantile correctness but must not be presented as another instance of the same bug.

## 3. Statistical and scientific-software literature

### Established foundations

- Logic-tree branch weights and their probabilistic interpretation are discussed by Scherbaum and Kuehn (2011), DOI 10.1193/1.3652744 (pp. 1237–1251), and Musson (2012), DOI 10.1193/1.4000062; Gerstenberger et al. (2020) review uncertainty treatment in regional and national seismic hazard models, DOI 10.1029/2019RG000653.
- Danciu et al. (2024), DOI 10.5194/nhess-24-3049-2024, and Markušić et al. (2026), DOI 10.1007/s10518-026-02691-7, provide recent European and national OpenQuake hazard-model applications. They are domain context, not direct prior art on sparse risk-statistics defects.
- The OpenQuake engine and its risk/hazard architecture are described in Pagani et al. (2014), DOI 10.1785/0220130087.
- Rubin (1976), DOI 10.1093/biomet/63.3.581, provides the classical missing-data inference framework. It is a boundary reference: an absent row with guaranteed zero semantics is not an unknown observation subject to a missing-at-random assumption.
- Hyndman and Fan (1996), DOI 10.1080/00031305.1996.10473566, document the variation in sample-quantile definitions across statistical packages. This supports the need to state the quantile definition used by each engine path.
- Metamorphic testing for scientific software is discussed in Lin, Simon and Niu (2018), DOI 10.1109/MCSE.2018.2880577.

### Important semantic distinction

OpenQuake documentation describes zero-valued PML results below the valid return-period range and NaN values outside the investigation range. It also documents minimum_asset_loss, which discards small event-level asset losses to reduce storage. Those are distinct mechanisms from the omitted realization rows examined here. The first two are explicit output semantics; minimum_asset_loss is a threshold approximation; none by itself establishes the meaning of an absent realization row in a grouped statistics table.

The paper must distinguish:

1. **Implicit zero:** no row is stored because the model semantics guarantee zero loss for that realization and group.
2. **Explicit zero:** a row exists and records a zero.
3. **Explicit NaN:** a row exists but the value is undefined or unavailable.
4. **Absent due to incomplete computation:** the absence does not establish zero.

Only the first two are zero-valued outcomes. Treating the fourth as zero would be a different error.

## 4. Novelty boundary

| Claim | Status | Treatment |
|---|---|---|
| Weighted means require original weights | Established | Do not claim as novel |
| A zero atom changes the full distribution and its quantiles | Established probability theory | Use as derivation |
| Sparse omission can cause conditional renormalization | Established mechanism | Explain, do not claim discovery |
| OpenQuake has multiple independent paths with related zero-weight defects | Supported by public PR history | Main empirical contribution |
| One path's fix does not guarantee other paths preserve the same invariant | Supported by the 2022/2026 cases | Main software-maintenance insight |
| Cross-path comparison of stored, extracted and exported statistics | Implemented and tested in this research branch | Methodological contribution |
| This failure class is common across scientific software | Not established | Do not claim |
| The fixes changed production seismic-risk decisions at scale | Not established | Do not claim |

## 5. Recommended positioning

Use the framing:

**A longitudinal case study of probability-measure preservation across sparse risk-aggregation paths.**

Avoid these framings:

- “A new statistical theory of sparse risk data”
- “The first discovery that zero-loss realizations must retain weight”
- “A general solution to missing data”
- “Evidence that OpenQuake risk results are broadly unreliable”

The paper can be independently readable and citable as a software-correctness working paper if it maintains this narrow scope, includes the mathematical derivation, documents the three distinct code paths, and preserves the reproducible GitHub evidence.


## 6. Literature-search boundary

The review used targeted searches for probabilistic seismic hazard logic-tree weights, missing-data inference, quantile definitions, metamorphic testing, OpenQuake risk outputs and the exact public defect descriptions. It identified relevant foundations and the direct OpenQuake engineering precedents listed above.

No directly matching peer-reviewed study of the recurrence across OpenQuake's calc_stats, save_curve_stats and compute_aggrisk paths was identified in this targeted search. This is not a systematic review of Scopus, Web of Science or all software-engineering literature, and it must not be reported as proof that no such work exists.

The most important prior-art result is not a paper but PR #7584: the codebase had already implemented the same zero-preserving approach in a shared helper in 2022. This materially narrows the novelty claim and should remain prominent in the manuscript.
