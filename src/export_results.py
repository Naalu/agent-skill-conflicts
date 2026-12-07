"""Collect the aggregate results behind the paper's figures into results/, which is committed.

Row-level outputs name repositories and stay in data/private/ (git-ignored). This script copies the aggregate ones,
drops identifying fields, reruns the steps that only print their results and saves what they print, and then
checks that no file in results/ names a repository in the dataset. Run it last, after the steps in README.md.

    uv run python src/export_results.py

Each output and the step that produces it:

  results/rq1_coverage_estimates.csv   src/rq1_estimate.py (data/private/rq1/estimates.csv)
  results/size_test.csv                src/size_test.py analyze (data/private/rq1/size_test.csv)
  results/size_profile.csv             src/size_test.py profile (data/interim/size_profile.csv)
  results/population_cascade.csv       src/build_working_set.py (data/interim/cascade.csv)
  results/working_set_thresholds.json  src/build_working_set.py (data/interim/thresholds.json, largest_repo dropped)
  results/drift_classes.txt            src/drift_check.py classify
  results/validation_agreement.txt     src/validation_agreement.py (needs the coders' files; see README.md)
  results/calibration_agreement.txt    labelling/agreement.py on the three calibration-180 label files
  results/dataset_scope.txt            src/dataset_scope.py

A step whose inputs are missing is skipped with a message, so the script also runs on a partial reproduction.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

OUT = "results"
PY = sys.executable
COPIES = [
    ("data/private/rq1/estimates.csv", "rq1_coverage_estimates.csv"),
    ("data/private/rq1/size_test.csv", "size_test.csv"),
    ("data/interim/size_profile.csv", "size_profile.csv"),
    ("data/interim/cascade.csv", "population_cascade.csv"),
]
CALIBRATION = [f"labelling/calibration-180/coder-{c}.csv" for c in "abc"]
RUNS = [
    ("drift_classes.txt", [PY, "src/drift_check.py", "classify"], ["data/private/rq1/per_repo.csv", "data/private/drift/blobs"]),
    ("validation_agreement.txt", [PY, "src/validation_agreement.py"],
     ["labelling/validation-200/coder-a.csv", "labelling/validation-200/coder-b.csv", "data/private/validation/sample.parquet"]),
    ("dataset_scope.txt", [PY, "src/dataset_scope.py"], ["data/interim/slim", "data/interim/size_profile.csv"]),
]
REPO_TOKEN = re.compile(r"[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+")


def run(cmd: list[str]) -> str:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if p.returncode:
        sys.exit(f"{' '.join(cmd[1:])} failed:\n{p.stderr[-2000:]}")
    return p.stdout


def save(name: str, text: str) -> None:
    with open(f"{OUT}/{name}", "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"  wrote {OUT}/{name}")


def collect() -> None:
    os.makedirs(OUT, exist_ok=True)
    for src, name in COPIES:
        if os.path.exists(src):
            shutil.copyfile(src, f"{OUT}/{name}")
            print(f"  wrote {OUT}/{name}")
        else:
            print(f"  skipped {name}: {src} not found")
    if os.path.exists("data/interim/thresholds.json"):
        t = json.load(open("data/interim/thresholds.json"))
        t.pop("largest_repo", None)  # names a repository
        save("working_set_thresholds.json", json.dumps(t, indent=2) + "\n")
    for name, cmd, needs in RUNS:
        missing = [p for p in needs if not os.path.exists(p)]
        if missing:
            print(f"  skipped {name}: {', '.join(missing)} not found")
            continue
        save(name, run(cmd))
    # labelling/agreement.py writes disagreements.csv beside its inputs; run it on copies so nothing committed changes
    with tempfile.TemporaryDirectory() as tmp:
        copies = []
        for f in CALIBRATION:
            copies.append(os.path.join(tmp, os.path.basename(f)))
            shutil.copyfile(f, copies[-1])
        save("calibration_agreement.txt", run([PY, "labelling/agreement.py", *copies]).replace(tmp, "<temporary folder>"))


def check_no_repository_names() -> None:
    parts = sorted(glob.glob("data/interim/slim/*.parquet"))
    if not parts:
        print("  name check skipped: data/interim/slim not found")
        return
    names = set(pd.concat(pd.read_parquet(f, columns=["repo_full_name"]) for f in parts).repo_full_name.str.lower())
    bad = [f for f in sorted(glob.glob(f"{OUT}/*"))
           if any(t.lower() in names for t in REPO_TOKEN.findall(open(f, encoding="utf-8").read()))]
    if bad:
        sys.exit(f"repository names found in {', '.join(bad)}; fix before committing")
    print(f"  name check passed: no file in {OUT}/ names a repository in the dataset")


if __name__ == "__main__":
    collect()
    check_no_repository_names()
