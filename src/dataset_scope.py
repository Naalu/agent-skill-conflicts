"""Two descriptive counts from the dataset alone: repositories outside the paper's frame, and sizes over the cap.

Implements docs/runlog.md, "Dataset scope and July bucket sizes: design" (2026-12-03). Aggregate output only.

  data/interim/slim/*.parquet       every dataset row (repo_full_name, path, file_sha), valid or not
  data/interim/size_profile.csv     occurrences per byte size (src/size_test.py profile)

    uv run python src/dataset_scope.py
"""
import glob
import re

import pandas as pd

ROOT_SKILL = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")  # as in src/rq1_estimate.py
CAP = 1000


def scope() -> None:
    rows = pd.concat(pd.read_parquet(f, columns=["repo_full_name", "path"]) for f in sorted(glob.glob("data/interim/slim/*.parquet")))
    per_repo = rows.assign(root=rows.path.str.match(ROOT_SKILL.pattern)).groupby("repo_full_name").root.agg(["any", "size"])
    outside = per_repo[~per_repo["any"]]
    print(f"repositories: {len(per_repo):,}; with no root skill path: {len(outside):,} ({len(outside) / len(per_repo):.1%})")
    print(f"rows: {len(rows):,}; held by those repositories: {outside['size'].sum():,} ({outside['size'].sum() / len(rows):.1%})")


def over_cap() -> None:
    prof = pd.read_csv("data/interim/size_profile.csv")
    over = prof[prof.occurrences > CAP].sort_values("occurrences", ascending=False)
    print(f"sizes with more than {CAP:,} dataset occurrences: {len(over)}")
    print(over[["size", "occurrences", "occurrences_skill_md"]].to_string(index=False))
    print(f"occurrences above {CAP:,} at those sizes: {int((over.occurrences - CAP).sum()):,}")


if __name__ == "__main__":
    scope()
    over_cap()
