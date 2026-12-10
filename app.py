"""
Olist bad review dashboard (Phase 7).

Run locally:   streamlit run app.py
Data:          data/order_features_clean.parquet (one row per delivered, reviewed order)

The app trains a small HistGradientBoosting model on startup (cached, a few seconds),
using the same time split as model.ipynb: train on orders before May 2018,
score the test period May-Aug 2018. Orders with risk >= 0.33 are flagged
(threshold from the coupon cost R$10 / customer value R$100 / 30% save rate assumptions).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.ensemble import HistGradientBoostingClassifier

DATA_PATH = Path(__file__).parent / "data" / "order_features_clean.parquet"
TEST_START = pd.Timestamp("2018-05-01")
THRESHOLD = 0.33
BLUE = "#257de0"

NUMERIC = ["delay_days", "delivery_days", "n_items", "n_sellers", "total_price",
           "total_freight", "freight_share", "total_paid", "installments", "distance_km"]
CATEGORICAL = ["customer_state", "seller_state", "category"]
FEATURES = NUMERIC + CATEGORICAL  # all known at the moment of delivery (no review text)

st.set_page_config(page_title="Olist: what drives bad reviews", layout="wide")


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_parquet(DATA_PATH)
    df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
    df["month"] = df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    for c in CATEGORICAL:
        df[c] = df[c].fillna("unknown").astype(str)
    return df


@st.cache_resource
def train_and_score(df: pd.DataFrame) -> pd.Series:
    """Train on months before TEST_START, return risk scores for the test period."""
    X = df[FEATURES].copy()
    for c in CATEGORICAL:
        X[c] = pd.Categorical(X[c], categories=sorted(df[c].unique()))
    train = df["order_purchase_timestamp"] < TEST_START
    test = (df["order_purchase_timestamp"] >= TEST_START) & (df["order_purchase_timestamp"] < "2018-09-01")
    model = HistGradientBoostingClassifier(
        categorical_features="from_dtype", max_iter=300, learning_rate=0.05, random_state=42
    )
    model.fit(X[train], df.loc[train, "bad_review"])
    return pd.Series(model.predict_proba(X[test])[:, 1], index=df.index[test], name="risk")


df = load_data()
risk = train_and_score(df)

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")
states = st.sidebar.multiselect("Customer state", sorted(df["customer_state"].unique()))
cats = st.sidebar.multiselect("Product category", sorted(df["category"].unique()))
st.sidebar.caption("Leave a filter empty to include everything.")

view = df
if states:
    view = view[view["customer_state"].isin(states)]
if cats:
    view = view[view["category"].isin(cats)]

# ---------- Header ----------
st.title("What drives bad reviews at Olist?")
st.markdown(
    "Late delivery is the main driver: orders 8+ days late get a 1-2 star review most of the time. "
    "Multi-seller orders and some categories (office furniture) are the other hot spots."
)

if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------- KPI tiles ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Delivered orders", f"{len(view):,}")
k2.metric("Bad review rate (1-2 stars)", f"{view['bad_review'].mean():.1%}")
k3.metric("Average delay vs estimate", f"{view['delay_days'].mean():+.1f} days",
          help="Negative = arrived before the promised date.")
k4.metric("Orders delivered late", f"{(view['delay_days'] >= 1).mean():.1%}",
          help="At least 1 day after the promised date.")

# ---------- Monthly trend ----------
monthly = (view.groupby("month")
           .agg(orders=("order_id", "count"), bad_rate=("bad_review", "mean"),
                late_rate=("delay_days", lambda s: (s >= 1).mean()))
           .reset_index())
monthly = monthly[monthly["orders"] >= 50]  # tiny early months are just noise

c1, c2 = st.columns(2)
with c1:
    fig = px.line(monthly, x="month", y="bad_rate", markers=True,
                  title="Bad review rate by purchase month",
                  labels={"month": "", "bad_rate": "Bad review rate"})
    fig.update_traces(line_color=BLUE, line_width=2, marker_size=8,
                      hovertemplate="%{x|%b %Y}: %{y:.1%}<extra></extra>")
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(fig, width="stretch")
with c2:
    fig = px.line(monthly, x="month", y="late_rate", markers=True,
                  title="Share of orders delivered late, by purchase month",
                  labels={"month": "", "late_rate": "Late share"})
    fig.update_traces(line_color=BLUE, line_width=2, marker_size=8,
                      hovertemplate="%{x|%b %Y}: %{y:.1%}<extra></extra>")
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(fig, width="stretch")
st.caption("Months with fewer than 50 orders are hidden. The bad review rate rises in the months where late deliveries spike.")

# ---------- Bad review rate by delay ----------
bins = [-np.inf, 1, 4, 8, np.inf]
labels = ["On time or early (<1 day late)", "1-3 days late", "4-7 days late", "8+ days late"]
by_delay = (view.assign(delay_bucket=pd.cut(view["delay_days"], bins=bins, labels=labels, right=False))
            .groupby("delay_bucket", observed=False)
            .agg(orders=("order_id", "count"), bad_rate=("bad_review", "mean"))
            .reset_index())
fig = px.bar(by_delay, x="delay_bucket", y="bad_rate", text_auto=".0%",
             title="Bad review rate by how late the order arrived",
             labels={"delay_bucket": "", "bad_rate": "Bad review rate"},
             hover_data={"orders": ":,"})
fig.update_traces(marker_color=BLUE)
fig.update_yaxes(tickformat=".0%")
st.plotly_chart(fig, width="stretch")

# ---------- Flagged orders ----------
st.subheader("Orders flagged as at risk (test period, May-Aug 2018)")
scored = df.loc[risk.index].assign(risk=risk)
flag_all = scored[scored["risk"] >= THRESHOLD]
flagged = flag_all.loc[flag_all.index.intersection(view.index)].sort_values("risk", ascending=False)

f1, f2, f3 = st.columns(3)
f1.metric("Flagged orders (all states)", f"{len(flag_all):,}",
          help=f"{len(flag_all) / len(scored):.1%} of test-period orders")
f2.metric("Precision: flagged orders that got a bad review",
          f"{flag_all['bad_review'].mean():.1%}" if len(flag_all) else "n/a")
f3.metric("Recall: bad reviews that were flagged",
          f"{flag_all['bad_review'].sum() / scored['bad_review'].sum():.1%}")
st.caption(
    f"The model is retrained here each time the app starts, so these numbers can differ slightly from the notebook. "
    f"Flag rule: risk >= {THRESHOLD} (coupon R$10, customer value R$100, 30% of contacts save the review: assumptions, not measured)."
)

show = flagged[["order_id", "order_purchase_timestamp", "risk", "delay_days", "n_items", "n_sellers",
                "category", "customer_state", "total_paid", "review_score"]].rename(columns={
    "order_purchase_timestamp": "purchased", "risk": "risk score", "delay_days": "days late",
    "n_items": "items", "n_sellers": "sellers", "customer_state": "state",
    "total_paid": "paid (R$)", "review_score": "actual review"})
st.dataframe(
    show,
    hide_index=True,
    width="stretch",
    column_config={
        "risk score": st.column_config.ProgressColumn(format="%.2f", min_value=0.0, max_value=1.0),
        "days late": st.column_config.NumberColumn(format="%.1f"),
        "paid (R$)": st.column_config.NumberColumn(format="%.2f"),
        "purchased": st.column_config.DatetimeColumn(format="YYYY-MM-DD"),
    },
)
st.caption(f"{len(flagged):,} flagged orders match the filters. 'Actual review' is shown only to check the model; "
           "in real use it is not known when the order is flagged.")
st.download_button("Download flagged orders (CSV)", show.to_csv(index=False), "flagged_orders.csv", "text/csv")
