"""Run: python build.py            (expects the CSV files in data/raw)
Builds zippto.duckdb, then prints the answer to every question."""
import sys, pathlib, duckdb
here = pathlib.Path(__file__).parent
raw = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / "data" / "raw"
con = duckdb.connect(str(here / "zippto.duckdb"))
for f in ["01_clean.sql", "02_margin.sql"]:
    con.execute((here / "sql" / f).read_text().replace("{RAW}", raw.as_posix()))
for f in sorted((here / "sql" / "questions").glob("q*.sql")):
    print(f"\n{f.stem.upper()}\n" + con.sql(f.read_text()).df().to_string(index=False))
# Small files for the dashboard. These are safe to commit (no names or phone numbers in this dataset).
out = here / "data" / "clean"; out.mkdir(parents=True, exist_ok=True)
con.execute(f"copy (select m.*, e.experiment_group from order_margin m join experiment e using (customer_id)) to '{(out / 'orders.parquet').as_posix()}' (format parquet, compression zstd)")
con.execute(f"copy store_nights to '{(out / 'store_nights.parquet').as_posix()}' (format parquet)")
con.execute(f"copy (select customer_id, city, experiment_group from experiment join customers using (customer_id)) to '{(out / 'users.parquet').as_posix()}' (format parquet)")
