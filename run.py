"""python run.py [--smoke]   Download, check, compare, and write out/review.xlsx and out/metrics.json."""
import argparse
import json
import time
from pathlib import Path

import pandas as pd

from vdc import checks, fetch, workbook


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2001-01-01", help="the crimes data starts in 2001")
    parser.add_argument("--smoke", action="store_true", help="first 2,000 rows of each dataset only")
    args = parser.parse_args()
    began = time.perf_counter()
    victims, crimes = fetch.load(Path("data"), args.start, 2000 if args.smoke else None)
    # Compare only the days that both sources cover.
    end = min(victims["date"].max(), crimes["date"].max())[:10]
    in_both = lambda d: d[d["date"].str[:10] <= end]
    table = checks.quality_checks(victims, pd.Timestamp.now())
    rec = checks.reconcile(in_both(victims), in_both(crimes))
    out = Path("out_smoke" if args.smoke else "out")
    workbook.write(out / "review.xlsx", table, rec, checks.neighborhoods(victims), f"{args.start} to {end}")
    gaps = rec["cases"]["days_apart"].dropna()
    metrics = {
        "period": [args.start, end], "victim_rows": len(victims), "crime_rows": len(crimes),
        "failing": dict(zip(table["check"], table["rows_failing"].tolist())),
        "homicide_rows": rec["years"].sum().to_dict(), "cases_in_both": rec["both"],
        "case_results": rec["cases"]["result"].value_counts().to_dict(),
        "different_day": {"total": int((gaps != 0).sum()), "one_day": int((gaps.abs() == 1).sum()),
                          "over_30_days": int((gaps.abs() > 30).sum()), "crimes_later": int((gaps > 0).sum())},
        "cases_moved_year": rec["cases_moved_year"],
        "only_in_crimes_by_type": rec["cases"].query("result == 'Only in crimes data'")["crimes_type"]
        .value_counts().to_dict(),
        "years": rec["years"].to_dict("index"), "seconds": round(time.perf_counter() - began, 1),
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, default=int))
    print(json.dumps(metrics, indent=2, default=int))


if __name__ == "__main__":
    main()
