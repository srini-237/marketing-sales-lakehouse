import argparse
import subprocess
import sys


def run_step(name: str, cmd: list[str]) -> None:
    print(f"\n=== [{name}] ===")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Step '{name}' failed with exit code {result.returncode}")


def run_daily_pipeline(run_date: str) -> None:
    dbt_args = [
        "--project-dir",
        "warehouse",
        "--profiles-dir",
        "warehouse",
        "--vars",
        f'{{"run_date": "{run_date}"}}',
    ]

    # 1. Bronze & Silver
    run_step(
        "1. Bronze Ingestion",
        [sys.executable, "-m", "ingestion.b2_uploader", "--run-date", run_date],
    )
    run_step(
        "2. Silver Parquet",
        [sys.executable, "-m", "transformation.cleaner", "--run-date", run_date],
    )

    # 3. dbt 1-Pass Execution (No '+' selector = zero duplicate B2 scans)
    run_step(
        "3. dbt Staging & Date",
        ["dbt", "run", "--select", "staging", "dim_date", *dbt_args],
    )
    run_step("4. dbt SCD2 Snapshots", ["dbt", "snapshot", *dbt_args])
    run_step(
        "5. dbt Dimensions",
        ["dbt", "run", "--select", "dim_customers", "dim_products", *dbt_args],
    )
    run_step("6. dbt Fact Table", ["dbt", "run", "--select", "fct_sales", *dbt_args])
    run_step("7. dbt Quality Tests", ["dbt", "test", *dbt_args])

    # 4. Cross-Layer Reconciliation Gate
    run_step(
        "8. Reconciliation Gate",
        [sys.executable, "-m", "orchestration.reconcile", "--run-date", run_date],
    )
    print(f"\n✅ Pipeline completed cleanly for {run_date}!")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run full daily lakehouse pipeline (1-pass dbt)."
    )
    parser.add_argument(
        "--run-date", required=True, help="Logical run date (YYYY-MM-DD)"
    )
    args = parser.parse_args()
    run_daily_pipeline(args.run_date)
    return 0


if __name__ == "__main__":
    sys.exit(main())
