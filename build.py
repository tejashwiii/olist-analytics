import duckdb
con = duckdb.connect("olist.duckdb")
con.execute(open("sql/order_features.sql").read())

# Check: exactly one row per order?
print(con.sql("SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS orders FROM order_features"))

# First look: bad review rate overall
print(con.sql("SELECT AVG(bad_review) AS bad_review_rate FROM order_features"))
print(con.sql("""
    SELECT customer_state, seller_state, distance_km
    FROM order_features
    LIMIT 5
"""))
print(con.sql("""
    SELECT AVG(distance_km) AS avg_km,
           COUNT(*) - COUNT(distance_km) AS missing_km
    FROM order_features
"""))
print(con.sql("""
    SELECT (SELECT SUM(total_price) FROM order_features) AS features_revenue,
           (SELECT SUM(oi.price) FROM order_items oi
              JOIN orders o USING (order_id)
             WHERE o.order_status = 'delivered'
               AND o.order_delivered_customer_date IS NOT NULL) AS direct_revenue
"""))
con.execute("COPY order_features TO 'data/order_features.parquet' (FORMAT PARQUET)")
print(con.sql("SELECT category, COUNT(*) AS n FROM order_features GROUP BY 1 ORDER BY n DESC LIMIT 5"))