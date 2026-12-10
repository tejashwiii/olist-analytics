import duckdb, glob, os

con = duckdb.connect("olist.duckdb")

for f in glob.glob("data/raw/*.csv"):
    name = os.path.basename(f).replace("olist_", "").replace("_dataset.csv", "").replace(".csv", "")

    con.sql(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_csv_auto('{f}')")

    print(name, con.sql(f"SELECT COUNT(*) FROM {name}").fetchall()[0][0])