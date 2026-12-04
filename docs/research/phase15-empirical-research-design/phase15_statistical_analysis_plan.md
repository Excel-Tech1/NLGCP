# Phase 15: Statistical Analysis Plan (SAP)

**Document ID:** `NLGCP-P15-SAP-003`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Baseline Audited:** Committed Phase 14D Scientific Closure Audit `27fb3b7`  
**Date:** 2026-12-04  

---

## 1. Statistical Governance Principles

GNSS positioning error time series violate classical i.i.d. (independent and identically distributed) Gaussian assumptions in three systematic ways:

1. **Strong Temporal Autocorrelation (Pseudoreplication Hazard):** Consecutive `30 s` or `1 Hz` RTKLIB Kalman-filter position estimates share carrier-phase ambiguity states, slowly varying satellite geometry, and ionospheric/tropospheric correlation times (`10–40 minutes`; Teunissen & Montenbruck, 2017). Treating `2,880` consecutive `30 s` epochs as `2,880` independent samples inflates effective sample size by `10×–100×`, producing artificially narrow confidence intervals and invalid $p$-values (*pseudoreplication*).
2. **Non-Normality and Heavy Tails:** Horizontal ($h_i = \sqrt{e_i^2+n_i^2}$) and 3D ($d_i$) error magnitudes are strictly non-negative and right-skewed, with heavy tails driven by equatorial ionospheric irregularities (`ROTI` surges), low-elevation multipath, and occasional wrong-integer ambiguity excursions.
3. **Zero-Inflated & Censored Time-to-Event Metrics:** Guard-validated FIX availability can be `0%` under `brdc_saas`, and Time-to-First-FIX (TTFF) or FIX recovery time after an outage can be right-censored if a session ends without regaining `FIX`.

Accordingly, this Statistical Analysis Plan pre-specifies autocorrelation-robust, distribution-free, and exact paired statistical procedures prior to executing Phase 16. **Every test is justified strictly by the research question and data structure.**

---

## 2. Addressing Temporal Dependence and Pseudoreplication

### 2.1 Quantifying Autocorrelation and Effective Sample Size ($N_{\text{eff}}$)

Before any epoch-level inference on a stationary or piecewise-stationary residual series $\{x_1, \dots, x_N\}$, compute the sample autocorrelation function $\hat{\rho}(k)$ at lags $k = 1, 2, \dots, K_{\max}$ (up to `2 hours`, i.e., $K_{\max}=240$ at `30 s` cadence) and estimate the Bartlett / Initial Positive Sequence effective sample size:

$$N_{\text{eff}} = \frac{N}{1 + 2\sum_{k=1}^{K^*} \left(1 - \frac{k}{K^*+1}\right)\hat{\rho}(k)}$$

where $K^*$ is selected by the first lag where $\hat{\rho}(k) + \hat{\rho}(k+1) \le 0$ (or Newey-West automatic bandwidth; Newey & West, 1987). Both raw $N$ and estimated $N_{\text{eff}}$ MUST be reported alongside every epoch-level time-series summary.

### 2.2 Three-Level Anti-Pseudoreplication Strategy

| Analysis Level | Unit of Independent Replication | Method Used to Preserve Dependence Structure | When Applied |
|---|---|---|---|
| **Level A — Within-Day Paired Comparison (e.g., Baseline B vs. A on 24h)** | Contiguous temporal blocks of length $\ell$ (`20–60 min`, e.g., $\ell = 40$ epochs at `30 s` = `20 min`, or automatic Politis-Romano optimal block length) | **Paired Moving-Block Bootstrap (MBB)** (Künsch, 1989) or **Stationary Bootstrap** (Politis & Romano, 1994), resampling *identical block indices* simultaneously from Baseline A and Baseline B | Paired Direct-vs-RTCM parity (**H1**), within-day strategy comparison (**H2**), single-day VRS vs. Single-Base |
| **Level B — Multi-Day / Multi-Baseline Comparison (Phase 16.2)** | **Independent station-day (24h session)** or **6-hour non-overlapping block summary** (`4` blocks/day), NOT individual epochs | **Paired Wilcoxon Signed-Rank Test** (Wilcoxon, 1945) across daily/block summaries + **Mixed-Effects / Repeated-Measures Models** with `station_pair` and `date` random effects | Multi-season 2024 expansion (`EXP-16.2-01`, $M \ge 12$ days), multi-GNSS comparison (**H5**), baseline scaling (`EXP-16.2-02`) |
| **Level C — Multi-Repetition Synthetic Impairment & Field Series (`16.1-06/07`, `16.3`)** | **Independent seeded run** ($R = 5$ per impairment cell) or **independent ISO 17123-8 observation series** ($\ge 2\text{ h}$ separation) | Run-level summary aggregation + **Spearman Rank Correlation / Jonckheere-Terpstra Trend Test** + **Kaplan-Meier Survival Analysis** (for censored TTFF / recovery time) | Network degradation sweep (**H4**), outage recovery, Phase 16.3 field series |

---

## 3. Paired Experimental Design: Direct RINEX vs. RTCM-Mediated Processing

To evaluate **RQ-1** and test **H1** without confounding by satellite visibility, atmospheric state, or observation timing, every Direct-vs-RTCM evaluation follows a strict **matched-epoch paired design**:

1. **Matched Observation Grid:** Baseline A (Direct RINEX) and Baseline B (NTRIP-received RTCM -> `convbin` -> `rnx2rtkp`) execute on the exact same UTC epoch grid $\{t_1, \dots, t_{N_{\text{exp}}}\}$, identical rover RINEX, identical broadcast nav, identical `rtklib.conf` (`config_sha256`), and identical reference frame.
2. **Paired Difference Vector:** At each matched epoch $i$, define:
   - Coordinate discrepancy: $\Delta e_i = e_{B,i} - e_{A,i}$, $\Delta n_i = n_{B,i} - n_{A,i}$, $\Delta u_i = u_{B,i} - u_{A,i}$;
   - Matched-epoch horizontal difference: $\Delta h_i = \sqrt{\Delta e_i^2 + \Delta n_i^2}$;
   - Matched-epoch 3D difference: $\Delta d_i = \sqrt{\Delta e_i^2 + \Delta n_i^2 + \Delta u_i^2}$;
   - Paired absolute-error delta: $\delta_{h,i} = h_{B,i} - h_{A,i}$ (negative values indicate Baseline B closer to truth).
3. **Non-Inferiority / Practical Equivalence Test (H1):** Compute $\text{RMS}_{\Delta H} = \sqrt{\frac{1}{N}\sum_{i=1}^N \Delta h_i^2}$ and its upper one-sided 95% (two-sided 90% / conservative 95%) Moving-Block Bootstrap confidence limit $U_{95}(\text{RMS}_{\Delta H})$ using $B = 5,000$ block resamples (block length $\ell = \max(40, \lceil \hat{\ell}_{\text{opt}} \rceil)$ at `30 s`). Reject $H_{0,1}$ and declare millimeter-level RTCM equivalence iff $U_{95}(\text{RMS}_{\Delta H}) < \Delta_{\text{eq}} = 0.010\text{ m}$.
4. **Separate Handling of Knife-Edge Slip Regime (`brdc_saas`):** Because Phase 14D proved that unmodeled-ionosphere float trajectories exhibit discontinuous bifurcation at `pos2-slipthres = 0.050 m`, **H1** is pre-specified for `long_baseline_est_stec` (primary physical configuration), while `standard_brdc_saas` parity is reported separately with full `-x 2` GF slip-crossing diagnostics so threshold-induced divergence is never concealed inside pooled averages.

---

## 4. Specification of Proposed Statistical Methods (`STAT-01` – `STAT-08`)

### STAT-01 — Robust Descriptive & Distributional Summaries
- **Question Answered:** What is the central tendency, dispersion, tail behavior, and error distribution of positioning error, latency, bandwidth, and FIX metrics across every experimental arm?
- **Why Appropriate:** Positioning magnitudes ($h_i, v_i, d_i$) and latencies are skewed and heavy-tailed; reporting Mean/SD alone hides catastrophic tail excursions (`p95`, `Max`).
- **Formulas:** Arithmetic mean ($\bar{x}$), SD ($s$), RMS ($\sqrt{\frac{1}{N}\sum x_i^2}$), Median ($Q_{0.50}$), IQR ($Q_{0.75} - Q_{0.25}$), `p95` ($Q_{0.95}$), `p99` ($Q_{0.99}$), `Max`, empirical CDF $\hat{F}_N(x)$, and skewness/kurtosis.
- **Assumptions:** Finite observations; exact denominator $N_{\text{expected}}$ and $N_{\text{valid}}$ reported.
- **Required Sample Size:** Full 24h (`2,880` epochs at `30 s`; `≥7,200` epochs for `2 h` at `1 Hz`).
- **Interpretation:** Primary accuracy reported via RMS + `p95` + Median/IQR; empirical CDF plots compare full error distributions visually without parametric distortion.

### STAT-02 — Paired Moving-Block Bootstrap (MBB) Confidence Intervals & Win Probability
- **Question Answered:** Within a matched 24h (or multi-day) paired comparison, what is the autocorrelation-valid 95% confidence interval for the difference in RMS, `p95`, or FIX availability between two correction pathways (**H1, H2, H5**)?
- **Why Appropriate:** Directly preserves within-block temporal dependence across carrier-phase ambiguity correlation spans without assuming Gaussianity or closed-form variance of RMS/`p95` (Künsch, 1989; Politis & Romano, 1994). Already established in NLGCP B-02/B-05/Fixed-VRS analyses (`40`-epoch blocks).
- **Procedure & Formula:** Divide matched indices $\{1,\dots,N\}$ into overlapping blocks $B_j = \{j, \dots, j+\ell-1\}$ of length $\ell$ (default $\ell = 40$ epochs = `20 min` at `30 s`, verified via ACF decay sensitivity check at $\ell \in \{20, 40, 80\}$). For each replicate $b = 1,\dots,B$ ($B = 5,000$, fixed RNG seed), sample $k = \lceil N/\ell \rceil$ blocks with replacement using **identical block indices for both paired arms**, truncate to length $N$, and compute $\hat{\theta}^{*(b)} = T(\mathbf{x}_A^{*(b)}) - T(\mathbf{x}_B^{*(b)})$ (e.g., $\text{RMS}_A^* - \text{RMS}_B^*$ or $\text{RMS}_{\Delta H}^*$). Obtain percentile and BCa 95% CIs $[Q_{0.025}(\hat{\theta}^*), Q_{0.975}(\hat{\theta}^*)]$ and bootstrap win probability $\hat{P}(\text{improvement}) = \frac{1}{B}\sum_b \mathbf{1}(\hat{\theta}^{*(b)} > 0)$.
- **Assumptions:** Weak stationarity / short-range dependence within strata (verified by stratifying into 6h UTC blocks where diurnal non-stationarity is strong).
- **Required Sample Size:** $N / \ell \ge 24$ effective blocks (satisfied by 24h `30 s` data: `2,880 / 40 = 72` blocks).
- **Interpretation:** An improvement is declared statistically conclusive at $\alpha = 0.05$ iff the 95% MBB CI strictly excludes `0` (or excludes $\Delta_{\text{eq}}$ for **H1**); CIs spanning `0` are honestly reported as *statistically inconclusive* (following NLGCP B-02 precedent).

### STAT-03 — Paired Non-Parametric Multi-Day Comparison (Wilcoxon Signed-Rank Test + Matched Effect Size)
- **Question Answered:** Across $M$ independent archived station-days (`EXP-16.2-01`), does one processing strategy (`est_stec` vs. `brdc_saas`, or `Multi-GNSS` vs. `GPS-only`) consistently reduce daily RMS / `p95` error or increase expected-epoch FIX availability (**H2, H5**)?
- **Why Appropriate:** Operates on **independent daily summaries** (eliminating within-day epoch pseudoreplication) without requiring normally distributed daily error deltas (Wilcoxon, 1945).
- **Formula & Effect Size:** Let $D_m = Y_{A,m} - Y_{B,m}$ for day $m = 1,\dots,M$. Compute Wilcoxon statistic $W^+ = \sum_{D_m > 0} \text{rank}(|D_m|)$, Hodges-Lehmann median difference $\hat{\Delta}_{\text{HL}} = \text{median}_{i \le j}\left(\frac{D_i + D_j}{2}\right)$, and matched-pairs rank-biserial correlation:
  $$r_{\text{rb}} = \frac{W^+ - W^-}{W^+ + W^-} \in [-1, +1]$$
- **Assumptions:** Independent paired days ($D_m$ mutually independent, separated by $\ge 24\text{ h}$ or distinct seasons); symmetric distribution of differences around the median (if strongly asymmetric, report Sign Test alongside Wilcoxon).
- **Required Sample Size:** Minimum $M \ge 6$ independent days to achieve two-sided $\alpha = 0.05$ (`p = 0.03125` if all 6 concordant); target $M \ge 12$–$16$ days in `EXP-16.2-01` for `>80%` power on large effects ($|r_{\text{rb}}| \ge 0.70$).
- **Interpretation:** Report exact $p$-value (Holm-Bonferroni adjusted across multi-metric families), $\hat{\Delta}_{\text{HL}}$ with 95% CI, and $r_{\text{rb}}$ effect size.

### STAT-04 — Multiple-Comparison Control (Holm-Bonferroni Step-Down Procedure)
- **Question Answered:** How is the family-wise Type I error rate ($\text{FWER} \le 0.05$) controlled when testing multiple metrics or strategies within a hypothesis family?
- **Why Appropriate:** Uniformly more powerful than classical Bonferroni while making zero assumptions about correlation among test statistics (Holm, 1979).
- **Procedure:** Order the $K$ raw $p$-values within a pre-defined hypothesis family as $p_{(1)} \le p_{(2)} \le \dots \le p_{(K)}$. Reject $H_{(j)}$ sequentially while $p_{(j)} \le \frac{\alpha}{K - j + 1}$; report adjusted $p_{(j)}^{\text{adj}} = \max_{i \le j} \min\left(1, (K - i + 1)p_{(i)}\right)$.
- **Assumptions:** Valid marginal $p$-values.
- **Interpretation:** Primary confirmatory claims (**H1–H5**) are judged strictly on Holm-adjusted $p$-values; exploratory subgroup slices are labelled *exploratory (unadjusted)*.

### STAT-05 — Paired Binary / Proportions Analysis for `FalseFixGuard` (H3)
- **Question Answered:** Does `FalseFixGuard` significantly reduce the accepted false-fix proportion relative to unguarded raw `Q=1` solutions (**H3**), and what is its exact Wilson/Clopper-Pearson uncertainty bound when `0` escapes are observed?
- **Why Appropriate:** Guard decisions are paired binary outcomes (Accept vs. Reject) on the same raw `Q=1` candidate epochs; observing `0` escapes does NOT imply true escape probability equals `0.000`, so exact upper confidence bounds are essential for scientific honesty.
- **Formulas:**
  - **Paired reduction:** Clustered / block-bootstrapped McNemar discordance test comparing false-fix indicator before vs. after guard (clustering by contiguous FIX arc to respect autocorrelation).
  - **Zero-escape upper bound (Rule of Three / Clopper-Pearson exact upper 95% bound):** For $0$ escapes across $n_{\text{arcs}}$ independent FIX arcs (and separately $N_{\text{FIX,guard}}$ epochs):
    $$p_{\text{upper},95} = 1 - (0.05)^{1/n_{\text{arcs}}} \approx \frac{3}{n_{\text{arcs}}}$$
- **Assumptions:** Reporting at both the **epoch level** and the **independent FIX-arc level** prevents over-optimistic upper bounds caused by autocorrelated epochs inside one continuous FIX run.
- **Interpretation:** E.g., `0` escapes across `30` independent FIX arcs bounds true per-arc escape risk at `<9.5%` (95% CI), whereas naive epoch-level `0/6,191` (`<0.05%`) would understate arc-level uncertainty. Both are reported transparently.

### STAT-06 — Monotonic Correlation & Trend Analysis (H4 & Atmospheric/Baseline Scaling)
- **Question Answered:** How strongly do synthetic network impairments (latency, packet loss, bandwidth cap; **H4**), baseline length (`km`), and equatorial ionospheric activity (`ROTI`) covary with positioning error, `age_s`, and FIX availability?
- **Why Appropriate:** Relationship between network loss/latency or `ROTI` and GNSS positioning error is typically nonlinear and monotonic (with threshold knees at `pos2-maxage = 30 s` or `ROTI = 0.5 TECU/min`), making rank-based methods superior to Pearson $r$.
- **Methods:**
  - **Spearman Rank Correlation ($\rho_S$)** with block/cluster-bootstrap 95% CI;
  - **Jonckheere-Terpstra Ordered Trend Test** across ordered synthetic impairment levels (`EXP-16.1-06/07`, run-level summaries across $R=5$ repetitions per level).
- **Assumptions:** Ordinal/continuous monotonic ordering; independent seeded repetitions or station-days as observations.
- **Interpretation:** Quantifies direction, strength, and statistical significance of degradation trends; complemented by piecewise/breakpoint visualization to identify practical operational knees.

### STAT-07 — Autocorrelation-Robust Regression & Repeated-Measures Modeling
- **Question Answered:** What is the quantitative scaling law of positioning error as a function of baseline distance ($d_{\text{km}}$), ionospheric activity (`ROTI`), and correction architecture across multi-day Phase 16.2 runs?
- **Why Appropriate:** Standard OLS standard errors are severely downward-biased under repeated measurements on the same station pairs and heteroskedastic residuals.
- **Methods:**
  - **HAC (Newey-West) Robust Regression** (Newey & West, 1987) for continuous error scaling $\log(\text{RMS}_H) = \beta_0 + \beta_1 d_{\text{km}} + \beta_2 \overline{\text{ROTI}} + \beta_3 \mathbf{1}_{\text{arch}} + \varepsilon$ when analyzing ordered sessions;
  - **Linear Mixed-Effects Model (LMM)** with random intercepts for `station_pair` and `observation_date` (or **Friedman Test** with Nemenyi/Holm post-hoc when normality of daily residuals fails, checked via Shapiro-Wilk & Q-Q plots).
- **Assumptions:** Checked explicitly via residual Q-Q plots, Breusch-Pagan heteroskedasticity check, and variance inflation factor (`VIF < 5`); fall back to non-parametric Friedman / quantile regression if residual assumptions fail.
- **Required Sample Size:** Regression fitted ONLY when Phase 16.2 yields $\ge 15$ independent station-day observations across $\ge 3$ baseline lengths; **never fitted to 2 baseline points alone.**
- **Interpretation:** Reports coefficient estimates ($\text{mm/km}$ baseline scaling), HAC/mixed-model 95% CIs, and conditional/marginal $R^2$.

### STAT-08 — Censored Time-to-Event Analysis (TTFF & Post-Outage FIX Recovery)
- **Question Answered:** What is the distribution of Time-to-First-FIX (TTFF) and post-outage FIX recovery time when some sessions/trials never re-acquire `FIX` before the window ends?
- **Why Appropriate:** Dropping unfixed runs creates severe survivor bias (artificially optimistic TTFF), while assigning arbitrary maximum times distorts means.
- **Methods:** **Kaplan-Meier Survival Estimator** $\hat{S}(t)$ for probability of remaining unfixed at elapsed time $t$, reporting median time-to-FIX with Greenwood 95% CI, censoring fraction (`%`), and **Log-Rank Test** to compare recovery curves across outage durations or constellation modes.
- **Assumptions:** Non-informative right censoring (fixed session observation window independent of solver state).
- **Interpretation:** Reports both median TTFF/recovery time and probability of achieving FIX within practical field thresholds (e.g., `60 s`, `300 s`, `900 s`).

---

## 5. Summary Mapping: Research Questions & Hypotheses to Statistical Tests

| Hypothesis / RQ | Primary Test(s) | Effect Size & Uncertainty | Multiple-Testing Control | Unit of Replication |
|---|---|---|---|---|
| **H1** (RTCM parity $\Delta_{\text{eq}}=10\text{ mm}$) | `STAT-02` Paired MBB non-inferiority | $\text{RMS}_{\Delta H}$ + upper 95% MBB CI | Holm across modes (`static`, `kin`) | Overlapping `20 min` blocks (`B=5,000`) |
| **H2** (`est_stec` vs `brdc_saas`; Fixed-VRS vs Single-Base) | `STAT-02` (within-day) + `STAT-03` Wilcoxon (multi-day) | $\Delta\text{RMS}$ (`%`), $\hat{\Delta}_{\text{HL}}$, $r_{\text{rb}}$ | `STAT-04` Holm-Bonferroni | Blocks (16.1); Independent station-days (16.2) |
| **H3** (`FalseFixGuard` false-fix reduction) | `STAT-05` Clustered McNemar + Clopper-Pearson upper bound | Risk difference, Detection rate, Arc-level $p_{\text{upper},95}$ | Separate primary & sensitivity thresholds | Independent FIX arcs & candidate epochs |
| **H4** (Network impairment monotonic degradation) | `STAT-06` Jonckheere-Terpstra + Spearman $\rho_S$ + `STAT-08` Kaplan-Meier | $\rho_S$ (95% CI), Median recovery time, Censoring `%` | `STAT-04` Holm across impairment axes | $R=5$ independent seeded runs per cell |
| **H5** (Multi-GNSS vs GPS-only, post-14E) | `STAT-02` + `STAT-03` Paired Wilcoxon | $\Delta A_{\text{FIX}}$ (`pp`), $\Delta\text{RMS}_H$, $r_{\text{rb}}$ | `STAT-04` Holm across `G+R`, `G+E`, `G+R+E` | Blocks (16.1); Independent station-days (16.2) |
| **RQ-2** (Bandwidth & resource profiling) | `STAT-01` Descriptive + Pareto frontier | Median, IQR, p95 `bit/s`, `MB/24h`, `ms/ep` | N/A (descriptive engineering profiling) | $R=5$ timing runs per RTCM profile |

---

## 6. Reproducible Statistical Analysis Workflow

Per Technical Baseline Doc 23 (§4, §6), **manual copying or editing of numeric results in spreadsheets or word processors is prohibited.** All Phase 17 statistical analyses will execute via versioned Python scripts (`numpy`, `scipy.stats`, `statsmodels`, `lifelines` or pure-Python Kaplan-Meier) in an isolated analysis package:

1. **Raw Artifact Ingestion:** Read raw `.pos` files, impairment logs, and `validation_summary.json` manifests strictly read-only, asserting SHA-256 checksums before computing any statistic.
2. **Independent Metric Recalculation:** Recompute all Category A–E metrics from raw `.pos` / wire logs (matching the Phase 14D closure audit pattern; asserting `0` discrepancies against runner summaries).
3. **Diagnostic Assumption Checks:** Automatically compute ACF/effective sample size $N_{\text{eff}}$, Shapiro-Wilk normality checks on daily summaries, and censoring rates; log diagnostics to `statistical_diagnostics.json`.
4. **Seeded Inference Execution:** Execute all bootstrap (`seed = 20261601`, `B = 5,000`), Wilcoxon, Holm-Bonferroni, McNemar, and Kaplan-Meier calculations deterministically, writing machine-readable `statistical_results.json` and LaTeX/Markdown tables.
5. **Script-Generated Publication Figures:** Generate vector (`SVG`/`PDF`) and high-DPI (`300 DPI PNG`) figures directly from `statistical_results.json` with embedded provenance metadata (Git commit, dataset IDs, seed).

---

## 7. Authoritative Statistical References

1. Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. https://doi.org/10.2307/4615733
2. Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics*, 17(3), 1217–1241. https://doi.org/10.1214/aos/1176347265
3. Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708. https://doi.org/10.2307/1913610
4. Politis, D. N., & Romano, J. P. (1994). The stationary bootstrap. *Journal of the American Statistical Association*, 89(428), 1303–1313. https://doi.org/10.1080/01621459.1994.10476870
5. Teunissen, P. J. G., & Montenbruck, O. (Eds.). (2017). *Springer Handbook of Global Navigation Satellite Systems*. Cham: Springer. https://doi.org/10.1007/978-3-319-42928-1
6. Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83. https://doi.org/10.2307/3001968
