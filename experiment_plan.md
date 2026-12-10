# Experiment Plan: Proactive Apology and Discount for At-Risk Orders

**Summary.** Customers whose delivered order is flagged as high-risk by the bad review model are randomized into Control (standard process) or Treatment (apology message and R$10 discount code). The primary metric is the bad review rate among flagged orders. The test is powered to detect a 10 percentage point reduction, the cost break-even point, which requires 778 flagged orders, or about **11 weeks** at current flag volume.

---

## 1. Background

The Phase 5 model scores each order at delivery and predicts a 1–2 star review.

| Model performance (test period, May–Aug 2018) | Value |
|---|---|
| Model | `HistGradientBoostingClassifier` |
| Orders in test period | 25,242 (~123 days, ~205 orders/day) |
| Bad review base rate | 10% |
| Decision threshold | 0.33 |
| Orders flagged | 1,263 (5.0%), ~**10/day** |
| Precision among flagged | **51.5%** |
| Recall | 25.7% |

Business assumptions:

* Discount cost: **R$10** per contacted customer
* Value of a retained customer: **R$100**
* Expected effect: contact prevents **30%** of bad reviews

The model identifies at-risk orders but does not establish whether intervention changes the outcome. A randomized experiment is required to estimate the causal effect.

---

## 2. Hypotheses

* **H0:** The bad review rate among flagged orders is equal in Control and Treatment.
* **H1:** The bad review rate differs between groups.

The test is two-sided to detect potential harm (e.g. the message drawing attention to an unnoticed problem). α = 0.05, power = 80%.

---

## 3. Design

### 3.1 Eligibility
All orders scoring ≥ 0.33 at delivery. Orders below the threshold are excluded.

### 3.2 Randomization unit
Randomization is at the customer level (`customer_unique_id`). In Olist, `customer_id` is generated per order; `customer_unique_id` identifies the individual. Customer-level assignment prevents repeat customers from appearing in both groups.

Assignment uses a salted deterministic hash, making it reproducible and independent of future experiments:

```python
import hashlib

def assign_group(customer_unique_id: str, salt: str = "apology_test_v1") -> str:
    h = int(hashlib.md5((salt + customer_unique_id).encode()).hexdigest(), 16)
    return "treatment" if h % 2 == 0 else "control"
```

Allocation: **50/50**.

### 3.3 Treatment

| Group | Action after delivery |
|---|---|
| Control | Standard process |
| Treatment | Within 24 h: apology message and R$10 discount code for the next purchase |

Review requests are sent identically to both groups.

---

## 4. Metrics

### 4.1 Primary metric
**Bad review rate among flagged orders:** flagged orders with a 1–2 star review / flagged orders with any review.

### 4.2 Guardrail metrics

| Guardrail | Rationale | Threshold |
|---|---|---|
| Discount cost per flagged order | Cost side of the business case | Below value saved (Section 5.2) |
| Refund / cancellation rate | Discount may encourage complaints or returns | No significant increase |
| Review response rate | A lower bad review *rate* could result from fewer reviews rather than better experiences | No significant change |
| Sample ratio | Validates randomization | χ² p > 0.01 |

### 4.3 Secondary metrics
* Average review score
* 90-day repeat purchase rate
* Discount redemption rate

---

## 5. Power Analysis and Duration

### 5.1 Method
Sample size is computed with `statsmodels` (`proportion_effectsize` for Cohen's *h*, `NormalIndPower` to solve for n). The control baseline equals model precision (51.5%).

```python
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

baseline = 0.515
target = baseline - 0.03

h = proportion_effectsize(baseline, target)
n_per_group = NormalIndPower().solve_power(
    effect_size=h, alpha=0.05, power=0.80, ratio=1.0, alternative="two-sided"
)
# n_per_group ≈ 4,359
```

### 5.2 Minimum detectable effect

| Scenario | Reduction | Cohen's h | n per group | Total flagged | Days at 10/day |
|---|---|---|---|---|---|
| 3 pp reference | 51.5% → 48.5% | 0.060 | 4,359 | 8,718 | ~872 (2.4 years) |
| **Break-even (selected)** | **51.5% → 41.5%** | **0.201** | **389** | **778** | **~78 (11 weeks)** |
| Expected effect (30% prevented) | 51.5% → 36.0% | 0.314 | 159 | 318 | ~32 (5 weeks) |

The MDE is set at the break-even point. At R$10 per treated order and R$100 per prevented bad review, the intervention is profitable only above a 10 pp reduction. A 3 pp reduction would cost R$1,000 per 100 flagged orders against R$300 in value, so detecting it has no decision value.

**Selected design:** MDE = 10 pp, 389 per group, 778 flagged orders, **11 full weeks (77 days)**. Whole weeks balance day-of-week effects.

### 5.3 Alternative: top 200 orders per day
* The dataset contains ~205 delivered orders/day, so a top-200 rule flags nearly all orders and the baseline falls to ~10%.
* Detecting a 3 pp reduction (10% → 7%) requires 1,346 per group (2,692 total), ~**14 days**.
* At this volume the intervention is unprofitable: R$2,000/day in discounts against R$600/day in value (6 prevented bad reviews).
* Higher volume shortens the test but removes the targeting benefit of the model. At full platform scale, where 200/day is a small high-risk slice, this option may be viable.

### 5.4 Options to shorten duration
* Lower the threshold to increase daily volume (re-run power analysis with the new baseline).
* Test a lower-cost treatment (apology only), which reduces the break-even effect.
* Use a sequential design with pre-specified stopping boundaries.

---

## 6. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Peeking | Repeated significance checks inflate the false positive rate well above 5% | Fixed sample size and duration set before launch; results evaluated once at the end; sequential boundaries (e.g. O'Brien-Fleming) if early stopping is required |
| Multiple metrics | False positives across many comparisons | Single pre-registered primary metric; Bonferroni or Benjamini-Hochberg correction on secondary metrics |
| Novelty effect | Early effect fades over time | Full-week duration; weekly effect trend reviewed |
| Contamination | Customers exposed to both conditions | Customer-level hashing; single-use, customer-bound codes |
| Delayed outcome | Reviews arrive days after delivery | Enrollment stops at week 11; analysis after a 14-day review window |
| Metric gaming | Treatment changes review propensity rather than sentiment | Review response rate guardrail |
| Sample ratio mismatch | Assignment or logging defects bias results | χ² SRM check before analysis |
| Model drift | Seasonal shifts change flag volume | Daily flag volume monitored; duration revised if needed |

---

## 7. Analysis Plan

1. **SRM check:** χ² goodness-of-fit against 50/50. If p < 0.01, investigate before interpreting results.
2. **Primary analysis:** two-proportion z-test (`proportions_ztest`) with a 95% confidence interval for the difference (Wald and bootstrap).
3. **Guardrails:** same tests, evaluated for harm.
4. **Decision rules:**
   * Significant reduction with CI consistent with ≥ 10 pp: roll out to all flagged customers.
   * Significant but below 10 pp: effective but unprofitable; test a lower-cost treatment.
   * Not significant: no rollout.
   * Any guardrail harmed: no rollout.
