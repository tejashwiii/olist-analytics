# Late deliveries drive most bad reviews. Fix the estimate, then test a proactive apology.

**To:** Head of Customer Experience  **From:** [Your name]  **Re:** What drives 1–2 star reviews, and what to do about it

**The answer:** Late delivery is the single biggest cause of bad reviews. Orders that arrive 8 or more days late get a 1–2 star review 79% of the time, against 9% for orders that arrive early. We can spot about a quarter of tomorrow's bad reviews at the moment of delivery, which gives the team a chance to step in before the customer writes the review.

## What we looked at
95,823 delivered Olist orders from 2016 to 2018 that received a review. 12.8% of them got a bad review (1 or 2 stars).

## Top 3 findings

1. **Lateness, not distance, is what customers punish.** Only 7% of orders arrive late, but they account for 32% of all bad reviews. Late orders get bad reviews 62% of the time, against 9% for on-time orders (a gap of 53 points, and we are confident it lies between 52 and 54). Long distances only matter because they make orders late: on-time orders get bad reviews 8–10% of the time whatever the distance. States follow the same pattern: Rio de Janeiro has 11.9% late orders against 4.4% in São Paulo, and across states the late rate and the bad review rate move almost in lockstep.
2. **Orders split across several sellers go badly even when they are on time.** 47% of multi-seller orders get a bad review, against 11% for single-item orders, although only 1% of them are late. Customer comments point to the cause: items arrive separately, and customers think part of their order is missing.
3. **Some categories have quality problems, not delivery problems.** Office furniture gets bad reviews 22% of the time; comments mention damage, poor quality, and products that don't match the listing.

A side note: 92% of orders arrive *before* the promised date, because estimates are padded. That hides how slow delivery really is, and means a missed date is a real shock to the customer.

## Recommendation

1. **Warn customers early when an order will be late,** and give more honest delivery dates in the states where lateness is common (Rio first).
2. **Tell customers clearly when an order ships in several parcels,** at checkout and at each delivery.
3. **Review the listings and packaging of office furniture sellers.**
4. **Use the risk score to contact customers proactively, but test it first** (below). Our model, checked on the four most recent months of data it had never seen, flags 5% of orders. Half of those (51.5%) really do get a bad review, five times the 10% base rate in those months, and they cover about a quarter of all bad reviews. If a R$10 coupon saves 30% of those reviews and a saved customer is worth R$100, the programme would net about R$6,870 over four months. Those three numbers are assumptions, which is why we need the test.

## Proposed experiment
For about 10 flagged orders a day, randomly split customers into two groups: one gets an apology and a R$10 coupon, the other gets nothing extra. We split by customer so nobody gets both treatments. The coupon only pays for itself if it cuts bad reviews among flagged orders by at least 10 points (from about 51% to 41%), so we size the test to detect that: about 390 customers per group, which takes **11 weeks** at today's volume. We will watch coupon cost, refunds, and whether customers simply stop leaving reviews, and we will not read the results early.

## Limitations
- **This shows association, not proof of cause.** Late orders differ in other ways (region, product, seller). The experiment is what will prove whether acting on the score helps.
- The data covers 2016–2018 on a public sample of Olist, so volumes and rates today may differ.
- The coupon cost, customer value and 30% save rate are assumptions, not measurements.
- We only see customers who left a review; unhappy customers who stayed silent are invisible.
