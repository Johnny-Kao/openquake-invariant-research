# Reference and claim audit — 7 December 2026

Scope: targeted publisher/repository metadata and accessible source text; not a systematic review. Earlier evidence and restricted-access limitations are retained.

| Source | Verification and claim boundary |
|---|---|
| Scherbaum & Kuehn (2011) | https://doi.org/10.1193/1.3652744 — publisher abstract supports the probabilistic framework for branch weights. pp. 1237–1251. Restricted full text. |
| Musson (2012) | https://doi.org/10.1193/1.4000062 — publisher abstract interprets weights in terms of relative model plausibility; not an assertion of model truth. Restricted full text. |
| Gerstenberger et al. (2020) | https://doi.org/10.1029/2019RG000653 — USGS and publisher records agree on article identifier. Domain context, not evidence of sparse-output defects. |
| Danciu et al. (2024) | https://nhess.copernicus.org/articles/24/3049/2024/ — Section 6/6.1, Figs. 5–6: 10,000 sampled end branches, means and quantiles, and ESHM13 computational limitations. Does not establish the defect in this paper. |
| Markušić et al. (2026) | https://doi.org/10.1007/s10518-026-02691-7 — national hazard model, not a sparse aggregation investigation. The formal correction https://doi.org/10.1007/s10518-026-02706-3 restores the missing 95-year hazard map in Fig. 7. |
| Pagani et al. (2014) | https://doi.org/10.1785/0220130087 — system background; publisher abstract and bibliographic details. |
| Rubin (1976) | https://doi.org/10.1093/biomet/63.3.581 — abstract/metadata-supported distinction from unknown missing data. |
| Hyndman & Fan (1996) | https://doi.org/10.1080/00031305.1996.10473566 — quantile conventions differ; does not establish OpenQuake weighted formulas. |
| Lin et al. | https://doi.org/10.1109/MCSE.2018.2880577 — online 2018, final volume 22(2), pp. 78–87 in 2020. Use issue year 2020. General relation-based verification context; no claim of inventing metamorphic testing. |

Mathematical wording: retained rows can include explicit zeros; q=1 is a separate degenerate case; generalized inverse-CDF probabilities restricted to 0<p<=1. Explicit NaN remains distinct from structural absence. Cross-output agreement is not an independent numerical oracle for every statistic: extraction and storage may share statistical functions. Independent mean reconstruction and scenario dense event oracle provide additional checks.

Remaining: full text of restricted references, exact final claim-to-evidence audit after the expansion GC, final language review and user approval. No Content Lock.

## 7 December follow-up

Rubin (1976): accessible article scan https://people.csail.mit.edu/jrennie/trg/papers/rubin-missing-76.pdf, printed pp. 581–582 (summary and Section 2) directly supports the limited distinction between unobserved data and a known zero. The relevant pages were inspected, not the entire article. Pagani et al. (2014): author-uploaded full text https://www.researchgate.net/publication/265843096_OpenQuake_Engine_An_Open_Hazard_and_Risk_Software_for_the_Global_Earthquake_Model, introduction pp. 692–693, supports the newly explicit OpenQuake reproducibility/testing background citation [6]. Musson (2012): publisher abstract rechecked, supporting the relative-model interpretation. Scherbaum & Kuehn and Musson full-text access remains restricted; claims remain bounded to abstracts. Expansion run [18] and all new numerical claims were cross-checked against the raw RED/GREEN and second-fixture logs; no original issue results are attributed to this study.
