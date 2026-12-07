# What GitSkills Misses: replication package

Code, sampling rules, coding materials and aggregate results for the short paper *What GitSkills Misses: Nearly Half
the Skill Files in Project Repositories* (MSR 2027 Mining Challenge). The paper compares the GitSkills dataset with
the GitHub repositories it was mined from, measures how many skill files the dataset lacks, tests the code-search cap
as a cause, and measures RQ1 (mirrored and diverged skills) from both sources. RQ2 reports the reliability of a
codebook for competing skills.

Every rule, threshold, sample size and seed was written in [`docs/runlog.md`](docs/runlog.md) before it was
applied. The run log is the full record of the study, including corrections and decisions made along the way.

## Dataset

| | |
|---|---|
| Dataset | GitSkills, mined from public GitHub repositories 2026-07-09 to 2026-07-20 |
| Paper | Destefanis et al., *GitSkills: A Dataset of Agent Skills on GitHub*, arXiv:2608.10906 (v3, 2026-09-11) |
| Archive | Zenodo, doi:10.5281/zenodo.21875637 |
| Copy used | Hugging Face Parquet export `mvaccargiu/gitskills`, revision `ebab17454a7c236f8f26b183567f1a126f42e3f8` (data files unchanged since 2026-08-10). The scripts download this revision. |

The dataset is not redistributed here. Scripts download what they need.

## What is in this repository

| Path | Contents |
|---|---|
| `results/` | Aggregate outputs behind every figure in the paper (see "Where each reported figure comes from") |
| `src/` | Study code, one script per step; each docstring gives inputs, outputs and the run-log entry it implements |
| `labelling/` | Labelling rounds: the calibration pairs with all three label files, the validation sheet and settled labels, the drift-check sheet and coders' guide, and the agreement scripts |
| `docs/runlog.md` | Every rule before the data, every run, every correction |
| `docs/codebooks/` | Coders' instructions (competing skills) |
| `docs/` (other) | Study plan, decision log, literature brief, history of the pilots |
| `pilot/` | Exploratory pilot scripts, kept exactly as they ran; source of the descriptive counts in Section III-A |
| `paper/submission/` | LaTeX source of the submitted paper (`paper/msr2027/` and `paper/checkpoint*/` are earlier drafts) |

Not included: files that name repositories or quote skill bodies (the sampled repositories, their trees, the
validation coders' material, the drift-check diffs) and the notes in the validation coders' label files. They live
in `data/private/` and `labelling/*/material/`, which are git-ignored, and the scripts below rebuild them. The
validation labels themselves are committed without the notes (`labelling/validation-200/labels-a.csv`, `labels-b.csv`).

## Setup

Requires Python 3.12 or later, [uv](https://docs.astral.sh/uv/), `curl`, and for the GitHub steps the
[GitHub CLI](https://cli.github.com/) signed in (`gh auth login`).

```bash
git clone <this repository>
cd <repository folder>
uv sync                                   # installs the locked dependencies from uv.lock into .venv
```

Steps that call the GitHub REST API read a token from the environment. Never write it into a file:

```bash
export GITHUB_TOKEN=$(gh auth token)
```

## Reproduce

Run every command from the repository root. Each step is resumable: stop it and start it again, and finished work is
skipped.

### Quick check (about one minute, no download, no token)

Both reliability studies, from the committed label files:

```bash
uv run python labelling/agreement.py labelling/calibration-180/coder-a.csv \
    labelling/calibration-180/coder-b.csv labelling/calibration-180/coder-c.csv
uv run python src/validation_agreement.py
```

Compare the first output with `results/calibration_agreement.txt` (RQ2) and the second with
`results/validation_agreement.txt` (the collection rule, Section III-B). The first script also rewrites
`labelling/calibration-180/disagreements.csv` with identical content.

### Full pipeline (about 12 GB downloaded, none of it kept; about 10,000 GitHub API calls; about 3 to 4 hours, almost all of it API calls)

| # | Command | What it does | Time |
|---|---|---|---|
| 1 | `uv run python src/body_scan.py 0 31` | Downloads the 31 artifacts parts one at a time (about 6 GB) and keeps a slim copy without file contents in `data/interim/` | about 15 min |
| 2 | `uv run python src/build_working_set.py` | Populations P0 to P3 and the collection rules (`data/interim/working_set.parquet`, `cascade.csv`, `thresholds.json`) | under a minute |
| 3 | `uv run python src/rq1_tree_sample.py` | Draws the 2,300-repository sample (seed 20261008) and reads each repository's tree at the snapshot commit; pauses once for the hourly API limit | 1.5 to 2 h |
| 4 | `uv run python src/rq1_estimate.py` | Coverage and RQ1 estimates with bootstrap intervals (Table II) | about 5 min |
| 5 | `uv run python src/size_test.py profile` | Downloads the parts again for file sizes and keeps a per-size profile | about 3 min |
| 6 | `uv run python src/size_test.py fetch` | File sizes from each sampled repository's tree, one call each | about 40 min |
| 7 | `uv run python src/size_test.py analyze` | The size test (Section IV-B) | seconds |
| 8 | `uv run python src/drift_check.py fetch` | Downloads both copies of every diverged skill, one call per blob | about 30 min |
| 9 | `uv run python src/drift_check.py classify` | Automatic classes of the divergence (Section IV-C) | seconds |
| 10 | `uv run python src/dataset_scope.py` | Repositories outside the frame, and sizes over the cap | about 1 min |
| 11 | `uv run python src/export_results.py` | Copies the aggregate results into `results/` and checks that none names a repository | about 1 min |

Then compare `results/` with the committed copy, for example with `git diff results/`.

**Expect small differences.** Steps 3, 6 and 8 read GitHub as it is today. Repositories deleted or made private
since our runs (2026-11-17 to 2026-12-01) drop out, so counts of available repositories and the last digit of some
estimates can move. Everything read from the dataset (steps 1, 2, 5, 10) and the RQ1 sample draw in step 3 are exact:
on a fresh clone they reproduce the committed files byte for byte. Download times were measured on a cloud machine;
a home connection may be slower.

### Steps not needed to reproduce the figures

- **Drawing the validation sample** (`src/draw_validation_sample.py`). It draws from `working_set.parquet` in row
  order, and DuckDB returns that file's rows in no fixed order, so a fresh draw picks different repositories. The
  quick check therefore reads the drawn sample's rule flags from `labelling/validation-200/sample_flags.csv` (no
  repository names). The RQ1 draw sorts by repository first and is exact.
- **Building coders' material** (`src/build_validation_material.py`, `src/drift_check.py sample`, `translate`). This
  needs a DeepL key, and the result only matters to coders. It is not needed to reproduce any figure.

## Where each reported figure comes from

| In the paper | File in `results/` | Script |
|---|---|---|
| Populations P1, P2 (both rules), P3; Tukey fence | `population_cascade.csv`, `working_set_thresholds.json` | `src/build_working_set.py` |
| Validation: kappa 0.64, collection precision 0.22 and recall 0.27, fallback rule | `validation_agreement.txt` | `src/validation_agreement.py` |
| Table II, all rows; coverage 54.3%, complete 50.1%, identical copies 6.9% | `rq1_coverage_estimates.csv` (domains `P2 fallback` and `P1`) | `src/rq1_estimate.py` |
| Size test: 77.6%, 64.4%, 42.3% missing; 53 sizes with 900 or more files | `size_test.csv`, `size_profile.csv` | `src/size_test.py` |
| Six sizes over 1,000 files; 55% of repositories and 66% of rows outside the frame | `dataset_scope.txt` | `src/dataset_scope.py` |
| Divergence by class: bodies differ for 88.4% of diverged names, 20.6% of mirrored names | `drift_classes.txt` | `src/drift_check.py classify` |
| RQ2: kappa 0.61 (English 0.58, translated 0.68), 36 disagreements, LLM reader 0.68 and 0.37 | `calibration_agreement.txt` | `labelling/agreement.py` |
| Repair cost: about 565,000 calls | arithmetic: 2 calls x 282,200 repositories | |
| Descriptive counts in Section III-A (catalogs, valid share, name mismatch) | recorded in `docs/runlog.md`, 2026-10-06 to 2026-10-09 | `pilot/collide/` |

Any other count in the text is recorded in `docs/runlog.md` next to the run that produced it.

The search-cap demonstration in Section IV-B can be rerun with four read-only queries. Counts change daily as
GitHub's index grows:

```bash
gh api "search/code?q=filename:SKILL.md&per_page=1" --jq '.total_count'
gh api "search/code?q=filename:SKILL.md+size:3140..3140&per_page=1" --jq '.total_count'
gh api "search/code?q=filename:SKILL.md+size:3140..3140&per_page=100&page=10" --jq '.items | length'
gh api "search/code?q=filename:SKILL.md+size:3140..3140&per_page=100&page=11"   # refused: HTTP 422
```

## Data handling

Only public data and the documented GitHub REST API were used, within its rate limits. No committed file lists the
sampled repositories, and `src/export_results.py` checks `results/` against every repository name in the dataset
before it finishes. The committed calibration files contain the names and descriptions of the 180 labelled skill
pairs, which are public front matter, and no skill bodies.

## Reproduction feedback

Another team's attempt to follow these instructions, and what was changed in response, is recorded in
[`docs/reproduction-feedback.md`](docs/reproduction-feedback.md).
