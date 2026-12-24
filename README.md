# Replication package: how complete is GitSkills inside the repositories it lists?

Code, sampling rules, label files, aggregate results and rebuilt dataset rows for a short paper submitted to the
MSR 2027 Mining Challenge. The paper is under double-anonymous review, so this file does not give its title or
its authors.

The paper compares the GitSkills dataset with the git trees of the repositories it was mined from. It measures how
many root skill files the dataset lacks inside those repositories and shows that the loss grows with the number of
repositories that carry a file's content. It also replays the search to see where files drop out, and runs one
study from both sources to show what the loss does to a count.

Every rule, threshold, sample size and seed was written in [`docs/runlog.md`](docs/runlog.md) before it was
applied. The run log is the record of the study in date order, corrections included. It is long, and it also
covers work that did not go into the paper (a codebook for competing skills, and a rule that separates projects
from skill collections). Those files are kept here as they were.

## Dataset

| | |
|---|---|
| Dataset | GitSkills v1.0, mined from public GitHub repositories between 2026-07-09 and 2026-07-20 |
| Paper | Destefanis et al., *GitSkills: A Dataset of Agent Skills on GitHub*, arXiv:2608.10906 (v3, 2026-09-11) |
| Archive of v1.0 | Zenodo, doi:10.5281/zenodo.21875637 |
| Copy we used | Hugging Face Parquet export `mvaccargiu/gitskills`, revision `ebab17454a7c236f8f26b183567f1a126f42e3f8` |

The dataset is not redistributed here.

The Hugging Face export was replaced on 2026-12-20 by v1.1, which removes one repository, and the revision above is
no longer served. `src/body_scan.py`, `src/size_test.py` and `src/siblings_check.py` still point at it, so they
fail as written. To rerun them, take v1.0 from the Zenodo archive, or set `REVISION` in those files to the v1.1
revision that `src/discovery_trace.py` uses. With v1.1, counts that include the removed repository differ.

## Words used in the code and the run log

The paper's terms came late, so the code and the log use older ones.

| In the paper | In the code and the run log |
|---|---|
| Frame (non-fork repositories where the dataset holds a valid root skill file) | P1 |
| Collection stratum | `not_p2` |
| The other three strata | `p2_1dir_1name`, `p2_1dir_2plus`, `p2_2plus_dirs` |
| Project repositories (a subset the paper no longer reports on) | P2 |
| Checks numbered in the log | S1 to S21 |

## What is here

| Path | Contents |
|---|---|
| `docs/runlog.md` | Every rule before the data, every run, every correction |
| `src/` | Study code, one script per step. Each docstring gives the script's inputs and outputs and the run-log entry it implements |
| `results/per_repo_hashed.csv` | One row per sampled repository that was read (2,083): stratum, weight and counts from the tree and from the dataset |
| `results/` (other files) | Aggregate outputs of earlier steps. Some belong to the analysis of project repositories, which the paper no longer reports |
| `labelling/drift-60/` | The labels behind Section IV-E: both coders' files for the two draws (60 and 30 pairs), the settled disagreements, and the coders' instructions |
| `labelling/validation-200/`, `labelling/calibration-180/` | Label files of the two strands that are not in the paper |
| `docs/codebooks/`, `docs/references.md`, `docs/challenge.md` | Coders' instructions for the earlier strands, the reading list, and a note on the challenge call |
| `pilot/` | Exploratory scripts from October 2026, kept as they ran |
| `scripts/dec22_checks.sh` | Reruns the checks of 2026-12-22 in order |

`rebuilt_rows.csv.gz` (58 MB) is a separate file in this record, because it is too large for the source tree. Put
it in `results/` before running the check below.

Not included: anything that names a repository or quotes a skill body. That covers the sampled repositories, their
trees, the census output, the search results of the replay, and the material the coders read. The scripts write
those files to `data/private/` and `labelling/*/material/` when they are rerun.

## The rebuilt rows

`rebuilt_rows.csv.gz` lists every `SKILL.md` file in the tree of each frame repository that was still available in
December 2026 (108,619 repositories), at the last commit before the mining window closed. It has 1,736,541 rows.

| Column | Meaning |
|---|---|
| `repo_sha256` | SHA-256 of the repository's full name in lower case |
| `path` | Path of the file in the repository |
| `blob_sha` | Git blob SHA of the file, which is what GitSkills stores as `file_sha` |
| `root_skill_file` | 1 if the path has the form `.<directory>/skills/<name>/SKILL.md` at the repository root |
| `present_throughout` | 1 if the path was in the tree at both ends of the mining window, or the repository did not change during it |
| `held_by_dataset` | 1 if GitSkills v1.0 has a row with this repository and path, valid skill or not |

Of the 1,200,080 root skill files present throughout, the dataset lacks 470,361. Anyone who holds GitSkills can
hash its repository names and join these rows to it. The rows give a path and a SHA only. A file's content has to
be fetched from GitHub, unless the dataset already holds the same SHA under another repository. Commit history is
not rebuilt.

## A check that needs no download

With `rebuilt_rows.csv.gz` in `results/`, this prints the shares behind Fig. 1a and the sentence on the 100 most
carried contents. It uses the Python standard library only (3.10 or later).

```bash
python3 src/census_report.py copies
```

Expected: 84.6%, 78.8%, 41.6% and 13.7% shown for content carried by 1, 2 to 9, 10 to 99 and 100 or more
repositories, and 9.5% for the 100 most carried contents.

## Setup for the rest

Python 3.12 or later, [uv](https://docs.astral.sh/uv/), `git`, and the [GitHub CLI](https://cli.github.com/)
signed in.

```bash
uv sync                               # installs the locked dependencies from uv.lock
export GITHUB_TOKEN=$(gh auth token)  # read from the environment; never write it into a file
```

Run every command from the top folder. Each step can be stopped and started again, and finished work is skipped.

## The steps

Steps that read GitHub see it as it is on the day they run. Repositories deleted or made private since our runs
drop out, so counts of available repositories and the last digit of some estimates can move. Our reads were made
between 2026-11-17 and 2026-12-23.

| Step | Command | Reads | Cost |
|---|---|---|---|
| Dataset, slimmed | `uv run python src/body_scan.py 0 31` | The 31 artifact parts (see the note under Dataset) | About 6 GB downloaded, none kept; about 15 minutes |
| Frame and strata | `uv run python src/build_working_set.py` | The slimmed dataset | Under a minute |
| Sample of 2,300 | `uv run python src/rq1_tree_sample.py` | GitHub REST API, two to four calls per repository | 1.5 to 2 hours |
| Sample estimates | `uv run python src/rq1_estimate.py`, then `uv run python src/spread_checks.py` and the same with `lag`, `more`, `fix` and `example` | Files from the two steps above | Minutes |
| First-parent check | `uv run python src/snapshot_commit_check.py` (see its docstring) | GitHub REST API | Not timed |
| Census | `uv run python src/frame_census.py run` | A bare clone of each frame repository, commits only | Ran overnight for us |
| Census figures and rebuilt rows | `uv run python src/census_report.py validate`, then `estimate`, `names`, `copies`, `reconcile` | The census output | Minutes |
| Outside the frame | `uv run python src/frame_census.py run --outside 2000`, then `uv run python src/census_report.py outside` | Bare clones, as above | Not timed |
| Search replay | `uv run python src/locate_loss.py run`, then `report` and `mechanism` | GitHub code search, 10 queries a minute | About 4 hours |
| Divergence classes | `uv run python src/drift_check.py fetch`, then `classify`; `uv run python src/drift_p1.py fetch`, then `classify` and `estimate` | One REST call per blob | About 30 minutes |
| Repair check | `uv run python src/repair.py validate` | The sample's cached trees | Seconds |
| Rows for one repository | `uv run python src/repair.py rows OWNER/REPO` | Two REST calls | Seconds |

`census_report.py validate` compares the census with the sample's REST trees. We read it before any census
estimate, and the log records it first.

## Where each figure in the paper comes from

The scripts print their results, and each printed figure is recorded in the run log beside the run that produced
it, so the log entry is the reference for a number. The scripts are in `src/`. To find an entry, search the log
for its title.

| In the paper | Script | Run-log entry |
|---|---|---|
| Frame, strata, sample sizes (III-A) | `build_working_set.py`, `rq1_tree_sample.py` | "Working dataset v1" (2026-11-03), "RQ1 tree-based sample: design" (2026-11-17) |
| First-parent check, 1.35% (III-B) | `snapshot_commit_check.py` | "snapshot commit, first-parent check" (2026-12-15 and 2026-12-17) |
| Sample estimates and Table I (IV-A, IV-B, IV-D) | `rq1_estimate.py`, `spread_checks.py` | The sets of checks of 2026-12-22, S1 to S21 |
| Census figures (IV-A, IV-B) | `frame_census.py`, `census_report.py validate` and `estimate` | "Frame census" (2026-12-22) and its results (2026-12-23) |
| Outside the frame (IV-B) | `frame_census.py run --outside 2000`, `census_report.py outside` | "Outside the frame" (2026-12-23) |
| Loss by reuse, Fig. 1a (IV-C) | `census_report.py copies` | "Copies across repositories" (2026-12-23) |
| Copying or file size (IV-C) | `spread_checks.py more` | S10 to S13 (2026-12-22) |
| Search replay, Fig. 1b (IV-C) | `locate_loss.py` | "Locating the loss" (2026-12-22) and its results (2026-12-23) |
| Names per repository (IV-D) | `census_report.py names` | "Census means of skill names" (2026-12-23) |
| Mirrored skills from both sources (IV-E) | `spread_checks.py example`, `census_report.py names` and `reconcile` | S17 (2026-12-22), "Sample and census counts of names, reconciliation" (2026-12-23) |
| Divergence classes and labels (IV-E) | `drift_check.py`, `drift_p1.py`, `labelling/drift-60/` | "Drift check: design" (2026-11-30), "Drift classes and labels on P1" (2026-12-22) |
| Repair check (V) | `repair.py validate` | "Repair: validation on the cached trees" (2026-12-15) |

## Data handling

We used only public data, read with git and the documented GitHub API within its rate limits. No file here lists
repositories by name. `rebuilt_rows.csv.gz` and `results/per_repo_hashed.csv` identify a repository by a hash of
its name, which is pseudonymous: GitSkills publishes the names, so anyone who holds it can reverse the hash. The
label files hold an id, a label and the coder's notes. The calibration files also hold the names and descriptions
of 180 pairs of skills. That text is public front matter, and one description mentions a repository. No file
holds a skill body.

## License

The code and the files in this package are released under the MIT License (see `LICENSE`). GitSkills itself is not
part of the package and keeps its own license.
