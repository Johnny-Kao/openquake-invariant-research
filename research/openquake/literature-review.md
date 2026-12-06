# Literature Review — OpenQuake Probability-Measure Preservation

**Review date:** 5 December 2026  
**Purpose:** establish the statistical, seismic-risk, quantile and software-verification foundations for the Working Paper.

## 1. Seismic hazard logic trees and probability weights

### Scherbaum and Kuehn (2011)

**“Logic Tree Branch Weights and Probabilities: Summing up to One Is Not Enough.”** *Earthquake Spectra*, 27(4). DOI: https://doi.org/10.1193/1.3652744

This paper argues that branch weights summing to one is not sufficient unless the analyst has specified the probabilistic framework that gives the weights meaning. It supports treating realization weights as part of the model's probability semantics rather than incidental normalization metadata.

**Relevance:** foundational context for why changing the weights of retained realizations changes the model represented by the aggregation.

### Musson (2012)

**“On the Nature of Logic Trees in Probabilistic Seismic Hazard Assessment.”** *Earthquake Spectra*, 28(3), 1291–1296. DOI: https://doi.org/10.1193/1.4000062

Musson discusses the interpretation of logic-tree branch weights as probabilities associated with the relative plausibility of alternative models.

**Relevance:** supports the probabilistic interpretation of branch weights. It does not discuss sparse realization storage or the OpenQuake defect.

### Gerstenberger et al. (2020)

**“Probabilistic Seismic Hazard Analysis at Regional and National Scales: State of the Art and Future Challenges.”** *Reviews of Geophysics*, 58(2), e2019RG000653. DOI: https://doi.org/10.1029/2019RG000653

This review surveys modern probabilistic seismic hazard analysis and the treatment of uncertainty in national and regional models.

**Relevance:** domain background for the role of uncertainty and model aggregation in seismic hazard analysis. It is not a paper about sparse risk-output statistics.

## 2. OpenQuake engine and output semantics

### Pagani et al. (2014)

**“OpenQuake Engine: An Open Hazard (and Risk) Software for the Global Earthquake Model.”** *Seismological Research Letters*, 85(3), 692–702. DOI: https://doi.org/10.1785/0220130087

This paper describes the OpenQuake engine as an open platform for hazard and risk calculations.

**Relevance:** establishes the software system and its scientific purpose. The present paper's evidence about specific implementation paths comes from later source code, issues and pull requests, not from this 2014 article.

### OpenQuake Engine documentation: Event Based Damage and Risk

https://docs.openquake.org/oq-engine/manual/latest/user-guide/outputs/event-based-risk-outputs.html

The documentation describes several distinct output semantics:

- The asset-loss table may be partially stored by discarding losses below the configured minimum_asset_loss threshold. This is a precision/storage tradeoff at the asset-event level.
- PML values may be zero when the requested return period is below the valid range.
- PML values are NaN when the requested return period is outside the investigation range.
- Aggregate loss curves and their statistics are exported as separate outputs.

**Relevance:** this source is important for defining what the paper is not studying. Threshold-discarded small losses, explicit zero PML values, NaN values and absent realization rows are not interchangeable.



### Danciu et al. (2024)

**“The 2020 European Seismic Hazard Model: overview and results.”** *Natural Hazards and Earth System Sciences*, 24, 3049–3073. DOI: https://doi.org/10.5194/nhess-24-3049-2024

This paper presents the European Seismic Hazard Model 2020 and its model structure, logic-tree choices and computational results. Section 6 describes 10,000 sampled end branches, weighted mean and quantile outputs, and the computational consequences of collapsing parts of the earlier ESHM13 logic tree. The article also states that the OpenQuake engine was continuously enhanced during model development and makes the configuration and input files publicly available.

**Relevance:** a recent, large-scale European application of probabilistic seismic hazard modelling and OpenQuake-based computational workflows. It demonstrates that ensemble quantiles and computational choices are material to the reported uncertainty range. It is domain context, not direct prior art on omitted zero-loss risk realizations.

### Markušić et al. (2026)

**“Probabilistic seismic hazard analysis for Croatia: hazard mapping and Eurocode 8 implications.”** *Bulletin of Earthquake Engineering*, 24, 9539–9579. DOI: https://doi.org/10.1007/s10518-026-02691-7

This open-access study was published on 17 September 2026 and subsequently updated following a correction on 14 October 2026. It uses the OpenQuake Engine, a five-model ground-motion logic tree and weighted branches in a national hazard assessment. The authors explicitly identify the Croatia-specific source model and its validation, rather than the OpenQuake computational workflow, as the main scientific contribution.

**Relevance:** current applied context for weighted realizations in OpenQuake. It reinforces the distinction between a scientific model contribution and correctness of the computational pipeline. It does not investigate the zero-loss omission defect.

## 3. Missing-data inference: a boundary, not the model

### Rubin (1976)

**“Inference and Missing Data.”** *Biometrika*, 63(3), 581–592. DOI: https://doi.org/10.1093/biomet/63.3.581

Rubin establishes conditions under which the process generating missing data can be ignored for certain statistical inferences, notably under missing-at-random and distinctness assumptions.

**Relevance:** provides the right conceptual boundary. In this study, the missing row is not an unknown value whose missingness mechanism must be modelled. The producer's semantics establish that the omitted realization contributes zero loss to that aggregation group. It is therefore an implicit zero. If a row is absent because computation failed or data are unavailable, the zero-fill rule does not apply.

## 4. Quantile definitions and implementation contracts

### Hyndman and Fan (1996)

**“Sample Quantiles in Statistical Packages.”** *The American Statistician*, 50(4), 361–365. DOI: https://doi.org/10.1080/00031305.1996.10473566

This paper compares different sample-quantile definitions used by statistical packages and argues that the chosen definition should be made explicit. The author's current page also records later corrections to details of the original article; this study uses it only for the general point that quantile conventions differ, not as authority for a particular weighted-quantile formula.

**Relevance:** OpenQuake has more than one quantile calculation path. Its general weighted-quantile helper interpolates over cumulative weights, whereas the corrected scenario-risk path uses an inverted-CDF approach over event-level weights. The paper must not treat these as interchangeable. Hyndman and Fan's paper concerns sample quantiles generally, not specifically OpenQuake's weighted algorithms.

## 5. Scientific-software verification

### Lin et al. (2020)

**“Exploratory Metamorphic Testing for Scientific Software.”** *Computing in Science & Engineering*, 22(2), 78–87. DOI: https://doi.org/10.1109/MCSE.2018.2880577

The paper describes metamorphic testing as checking relations between outputs of related executions when an exact oracle is difficult to obtain.

**Relevance:** the present study uses a cross-path relation: when Datastore, extraction and CSV outputs represent the same ensemble and statistic, they should agree within numerical tolerance. The current experiment is a concrete application of that general testing idea, not a new metamorphic-testing method.

## 6. Direct OpenQuake engineering precedents

| Source | Finding | Role in this paper |
|---|---|---|
| [PR #7584 (2022)](https://github.com/gem/oq-engine/pull/7584) | Shared calc_stats helper was corrected to reconstruct full realization vectors with implicit zeros and original weights | Direct prior art; narrows novelty |
| [PR #12195 (2026)](https://github.com/gem/oq-engine/pull/12195) | save_curve_stats was corrected after renormalizing only the weights of recorded rows | Primary author contribution |
| [Issue #12198 (2026)](https://github.com/gem/oq-engine/issues/12198) and [PR #12200](https://github.com/gem/oq-engine/pull/12200) | Scenario-risk quantiles were corrected to include the weight of fully zero-loss realization groups | Independent related case |
| [PR #12017 (2026)](https://github.com/gem/oq-engine/pull/12017) | Portfolio quantiles were changed to use total event losses rather than sums of group quantiles | Adjacent quantile semantics; not counted as the same defect |

## 7. Search scope and unresolved gap

The review used targeted searches for logic-tree weights, sparse weighted aggregation, implicit zero values, missing-data inference, quantile definitions, scientific-software testing, OpenQuake risk outputs and recent European/national hazard applications. It identified the foundations above and a direct earlier implementation precedent in PR #7584.

No directly matching peer-reviewed study of the recurrence across OpenQuake's calc_stats, save_curve_stats and compute_aggrisk paths was identified. This is not a systematic review of Scopus, Web of Science or all software-engineering literature; absence from this targeted search is not proof of absence.

## 8. Implications for the manuscript

The paper should:

1. Treat the probability-mixture mathematics as established theory.
2. Cite PR #7584 prominently as prior art.
3. Explain why the later save_curve_stats and compute_aggrisk implementations are separate paths with different sampling units.
4. Distinguish implicit zero, explicit zero, NaN, threshold-discarded loss and unavailable computation.
5. State the quantile definition used by each implementation.
6. Limit its novelty claim to the longitudinal case synthesis and cross-path verification evidence.


## 9. Full-text access and review record

| Source | Access reviewed | Use in manuscript |
|---|---|---|
| Scherbaum & Kuehn (2011) | Publisher abstract/metadata; full text restricted | Branch weights have a probabilistic interpretation; no detailed claims from inaccessible sections |
| Musson (2012) | Publisher abstract/metadata; full text restricted | Branch weight interpretation; no detailed claims from inaccessible sections |
| Gerstenberger et al. (2020) | Full open-access text reviewed | Logic-tree and ensemble uncertainty framing |
| Danciu et al. (2024) | Full open-access text reviewed, including Section 6 and code/data availability | 10,000 end-branch samples, weighted summaries, computational constraints and OpenQuake workflow context |
| Markušić et al. (2026) | Full open-access text reviewed, including abstract and scope discussion | Current application; explicit distinction between scientific source-model contribution and established computational workflow |
| Pagani et al. (2014) | Publisher abstract/metadata and accessible secondary full-text record | OpenQuake system background only |
| Rubin (1976) | Bibliographic metadata and abstract-level context | Boundary reference distinguishing unknown missing data from known implicit zero |
| Hyndman & Fan (1996) | Full PDF reviewed; later author-noted corrections checked | General quantile-definition differences only |
| Lin et al. (2020) | Full PMC author manuscript reviewed | Metamorphic testing and relation-based scientific software verification |

The accessible full texts support the claims assigned to them. For restricted sources, the manuscript deliberately limits statements to what the abstract and bibliographic record support.

## Additional source-access review (7 December 2026)

Rubin (1976), printed pp. 581–582, inspected in the publicly accessible scan at https://people.csail.mit.edu/jrennie/trg/papers/rubin-missing-76.pdf. Its summary and Section 2 support the restricted missing-data boundary claim; no full-article review is claimed. Pagani et al. (2014), pp. 692–693, author-uploaded text at https://www.researchgate.net/publication/265843096_OpenQuake_Engine_An_Open_Hazard_and_Risk_Software_for_the_Global_Earthquake_Model, supports the specific historical emphasis on reproducibility and testing. Musson's publisher abstract was rechecked. Restricted full texts remain a limitation, not a basis for asserting detailed findings.
