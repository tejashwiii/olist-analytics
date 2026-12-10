# What drives bad reviews in e-commerce, and can we catch them early?

An end-to-end product analytics project on ~96,000 real orders from Olist, a Brazilian e-commerce marketplace: SQL feature building, exploratory analysis, statistical inference, a predictive model on a time split, an A/B test design, and a live dashboard.

**Live dashboard:** [open the app](https://olist-analytics-8mxujxvemzsqygu2wyj6ej.streamlit.app/) · **Executive memo:** [memo.md](memo.md)

## The business question
Which factors drive 1–2 star reviews, and can we identify at-risk orders **at the moment of delivery**, before the customer writes the review? The stakeholder is the head of customer experience; the success metric is the **bad review rate** (share of reviews scoring 1 or 2). See [problem_statement.md](problem_statement.md).

## Data
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle): ~100,000 orders from 2016–2018 in 9 linked CSV files (orders, items, payments, reviews, customers, sellers, products, geolocation, category names). After cleaning, the analysis table has **95,823 delivered orders with a review, one row per order**; 12.8% got a bad review.

![Entity relationship diagram](docs/er_diagram.png)

Cleaning decisions are logged in [docs/cleaning_log.md](docs/cleaning_log.md).

## Repository structure
```
olist-analytics/
├── app.py                         # Streamlit dashboard
├── requirements.txt
├── memo.md                        # one-page executive memo
├── problem_statement.md           # business question, metric, hypotheses
├── experiment_plan.md             # A/B test design with power analysis
├── build.py                       # runs the SQL and writes the feature tables
├── load_data.py                   # loads the raw CSVs into the database
├── explore.py
├── sql/order_features.sql         # one-row-per-order feature table
├── data/
│   ├── raw/                       # Kaggle CSVs (not committed)
│   ├── order_features.parquet     # not committed
│   └── order_features_clean.parquet  # committed: the dashboard reads it
├── notebooks/
│   ├── eda.ipynb                  # exploratory analysis
│   ├── inference.ipynb            # z-test, bootstrap, logistic regression
│   ├── model.ipynb                # classifiers on a time split
│   └── ab_test.ipynb              # Cookie Cats A/B test analysis
└── docs/
    ├── er_diagram.png
    ├── cleaning_log.md
    └── walkthrough.md             # 5-minute presentation script
```

## How to run
```bash
git clone https://github.com/tejashwiii/olist-analytics.git
cd olist-analytics
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py               # dashboard, uses the committed parquet file
```
To rebuild everything from scratch, download the Kaggle CSVs into `data/raw/`, then run `python load_data.py` and `python build.py`, and open the notebooks in order (eda → inference → model → ab_test). The notebooks also need `statsmodels`, `matplotlib`, `seaborn` and `shap`.

## Top findings
1. **Late delivery is the main driver.** Orders 8+ days late get a bad review **79%** of the time vs **9%** for early orders. Late orders are **7%** of orders but **32%** of bad reviews. Late vs not late: **62.4% vs 9.3%**, a difference of **+53.1 points (95% CI 51.9–54.3**; bootstrap with 10,000 resamples: 51.9–54.4).
2. **Multi-seller orders go badly even when on time:** **47%** bad vs **11%** for single-item orders, although only 1% are late. Review comments describe partial deliveries.
3. **Distance matters only through lateness.** On-time orders have an 8.3–9.8% bad review rate at every distance. Across states, late rate and bad review rate correlate at **r = 0.94** (Rio de Janeiro 11.9% late vs São Paulo 4.4%).
4. **Office furniture** has a **22%** bad review rate; comments cite damage, quality and listings that don't match the product.
5. **Estimates are padded:** 92% of orders arrive early, which makes a missed date a real shock.

**Logistic regression with controls** (odds ratios, 95% CI):

| Factor | Odds ratio | 95% CI |
|---|---|---|
| Each extra day late | 1.24 | 1.23–1.25 |
| Multi-seller order | 7.62 | 6.80–8.54 |
| Freight share of price | 1.08 | 1.01–1.15 |
| Per 100 km distance | 1.01 | |

Each extra day late multiplies the odds of a bad review by 1.24, holding the other factors fixed. These are associations: late delivery is not randomly assigned (remote regions get slower delivery and different sellers), which is why the intervention needs an experiment.

## Model results
Each order is scored **when it is delivered**, using only information known then (no review text). Split by time; test set = **May–Aug 2018** (10% bad review base rate).

| Model | Validation PR-AUC | Test PR-AUC | Test precision at top 200 |
|---|---|---|---|
| Baseline rule: flag every late order (`delay_days`) | 0.507 | 0.228 | 0.665 |
| Logistic regression (L1) | 0.533 | 0.263 | 0.560 |
| Decision tree (depth 3) | 0.537 | 0.270 | 0.655 |
| SVM, RBF kernel (20k subsample) | 0.556 | 0.269 | 0.650 |
| AdaBoost | 0.577 | 0.316 | 0.660 |
| Random forest | 0.592 | 0.320 | 0.675 |
| **HistGradientBoosting** (best) | **0.598** | **0.324** | **0.695** |

Every model beats the baseline rule on PR-AUC, but only random forest and HistGradientBoosting also beat it on precision in the top 200: the simple "late = risky" rule is hard to beat at the very top of the list. Validation PR-AUC is higher across the board, most likely because early 2018 had more bad reviews (about 19–21% in February–March 2018, versus about 10% in the test months), and PR-AUC rises with the base rate.

The best model is well calibrated. Top drivers (permutation importance): `delay_days`, `n_items`, `delivery_days`, `n_sellers`.

**Business threshold:** flag when risk ≥ **0.33**, from assumed coupon cost R$10, saved-customer value R$100 and a 30% save rate. This flags **5%** of orders with **51.5% precision** and **25.7% recall**, for a net of about **R$6,870 over 4 months** under those assumptions.

## Experiment
**Design ([experiment_plan.md](experiment_plan.md)):** randomize flagged customers (by `customer_unique_id`) into control or apology + R$10 coupon. Primary metric: bad review rate among flagged orders; guardrails: discount cost, refund rate, review response rate, sample ratio. The minimum detectable effect is set at the **10-point break-even** drop (51.5% → 41.5%): **389 per group, 778 flagged orders, about 11 weeks** at ~10 flags a day. A 3-point drop would need 2.4 years and would lose money anyway.

**Real A/B test analysis ([notebooks/ab_test.ipynb](notebooks/ab_test.ipynb)):** Cookie Cats (90,189 players) moved a game's first gate from level 30 to 40. 7-day retention fell from **19.0% to 18.2%** (−0.8 pp, p = 0.002, 95% CI 0.3–1.3 pp; z-test and bootstrap agree); 1-day retention showed no significant difference (p = 0.07). Recommendation: keep the gate at level 30. The test narrowly fails the sample ratio mismatch check (44,700 vs 45,489, p = 0.009), so the assignment logging should be confirmed first.

## Dashboard
`app.py` shows KPI tiles (orders, bad review rate, average delay, late share), monthly trends, the bad review rate by days late, filters by customer state and category, and a table of flagged test-period orders with risk scores. It trains a HistGradientBoosting model on startup (cached), so its flagged counts can differ slightly from the notebook.

## Limitations
- Observational data: the findings are associations; the experiment is needed to show that intervening helps.
- Public sample from 2016–2018; volumes and rates on today's platform will differ.
- Only orders with a review are included; silent unhappy customers are missing.
- Threshold economics rest on assumed coupon cost, customer value and save rate.
- Customer and seller locations are approximated from zip code prefixes.
