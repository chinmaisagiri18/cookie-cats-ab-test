"""Run the BigQuery SQL in sql/ against BigQuery, or locally against DuckDB.

The SQL is written once, in BigQuery Standard SQL. For local runs and CI it is
transpiled to DuckDB with sqlglot, so the same files are tested on every push.

BigQuery:  python -m abtest.sql_runner --bigquery --dataset my-project.ab_cookie_cats
Local:     python -m abtest.sql_runner --duckdb data/ab.duckdb
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import sqlglot

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def files() -> list[Path]:
    return sorted(SQL_DIR.glob("*.sql"))


def render(path: Path, dataset: str) -> str:
    return path.read_text().replace("{{dataset}}", dataset)


def statements(sql: str) -> list[str]:
    return [s for s in sqlglot.transpile(sql, read="bigquery", write="bigquery") if s.strip()]


def to_duckdb(sql: str) -> list[str]:
    return [s for s in sqlglot.transpile(sql, read="bigquery", write="duckdb") if s.strip()]


def _farm_fingerprint_stand_in(s: str) -> int:
    """DuckDB has no FARM_FINGERPRINT. Any well-mixed 64-bit hash gives a valid bootstrap."""
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big", signed=True)


def run_duckdb(csv: Path, db: str = ":memory:", only: list[str] | None = None):
    import duckdb

    con = duckdb.connect(db)
    con.execute("CREATE SCHEMA IF NOT EXISTS ab")
    con.execute(f"CREATE OR REPLACE TABLE ab.players AS SELECT * FROM read_csv_auto('{csv}')")
    con.create_function("farm_fingerprint", _farm_fingerprint_stand_in, ["VARCHAR"], "BIGINT",
                        side_effects=False)
    for f in files():
        if only and not any(f.name.startswith(o) for o in only):
            continue
        for stmt in to_duckdb(render(f, "ab")):
            con.execute(stmt)
    return con


def run_bigquery(dataset: str, csv: Path | None = None) -> None:
    from google.cloud import bigquery

    project = dataset.split(".")[0]
    client = bigquery.Client(project=project)
    client.create_dataset(dataset, exists_ok=True)
    if csv:
        job = client.load_table_from_file(
            open(csv, "rb"), f"{dataset}.players",
            job_config=bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1,
                                              autodetect=True, write_disposition="WRITE_TRUNCATE"))
        job.result()
        print(f"loaded {job.output_rows:,} rows into {dataset}.players")
    for f in files():
        for stmt in statements(render(f, dataset)):
            client.query(stmt).result()
        print(f"ran {f.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bigquery", action="store_true")
    ap.add_argument("--dataset", help="project.dataset for BigQuery")
    ap.add_argument("--csv", type=Path, default=Path("data/raw/cookie_cats.csv"))
    ap.add_argument("--duckdb", default=":memory:")
    a = ap.parse_args()
    if a.bigquery:
        if not a.dataset:
            ap.error("--dataset project.dataset is required with --bigquery")
        run_bigquery(a.dataset, a.csv)
    else:
        con = run_duckdb(a.csv, a.duckdb)
        for v in ("v_variant_summary", "v_srm_check", "v_retention_tests", "v_bootstrap_retention_7_ci"):
            print(v)
            print(con.sql(f"SELECT * FROM ab.{v}").df().to_string(index=False))


if __name__ == "__main__":
    main()
