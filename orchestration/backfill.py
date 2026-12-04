import argparse
import sys
from datetime import date, timedelta

from orchestration.run_daily import run_daily_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="Run sequential lakehouse backfill.")
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    args = parser.parse_args()

    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)
    for i in range((end - start).days + 1):
        run_daily_pipeline((start + timedelta(days=i)).isoformat())
    return 0


if __name__ == "__main__":
    sys.exit(main())
