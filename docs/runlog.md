# GitSkills pilot run log

Dataset: mvaccargiu/gitskills (Hugging Face Parquet mirror of Zenodo 10.5281/zenodo.21875637), July 2026 snapshot.
Status of every number in this log: EXPLORATORY. None is a reportable finding.

## Decision rule (written 2026-10-06, before any query on the data)

Overload direction is GO if at least one holds:
- O1 (size): >=2% of harness-visible libraries hold >=64 skills, OR >=10% hold >=32.
- O2 (loudness): >=5% of valid descriptions contain >=1 selection cue.

Rot direction is GO if both hold:
- R1: >=1% of distinct valid skills contain an expiry-bearing reference (named model, runtime or action version).
- R2: >=20% of those contain a reference already expired at the snapshot (2026-07).

Tie-break if both GO: prefer the direction affecting the larger share of repositories.
If neither GO: stop and revisit directions.

Definitions fixed in advance:
- "valid skill" = filename exactly SKILL.md, frontmatter_valid=1, non-empty name and description.
- "library" = set of valid skills sharing one repository and one parent skills directory
  (path with the trailing <skill-folder>/SKILL.md removed).
- "harness-visible library" = library whose directory is one a tool loads from
  (.claude/skills, .agents/skills, .codex/skills, .cursor/skills, .github/skills, .opencode/skills, .gemini/skills ...).
- Thresholds 32/64/128 come from the published library-size sweep; they are yardsticks, not our measurements.

## Log
Tue Oct  6 22:24:03 UTC 2026

### Run 1 — 2026-10-06 (all numbers exploratory; lexicons and regexes NOT yet hand-validated)

Totals reproduced from the dataset paper: 3,797,117 occurrences; 1,877,981 distinct contents; 282,200 repositories.

1. Loadability funnel (occurrences): 3,797,117 all -> 3,742,828 filename exactly SKILL.md -> 3,385,119 valid front matter
   with name+description (89.2%) -> 3,212,667 meeting spec field limits (84.6%) -> 2,875,590 name equals folder (75.7%).
   Distinct contents: 1,877,981 -> 1,612,967 valid (85.9%) -> 1,515,051 spec fields (80.7%).
   Harness-visible (repo-root dot-dir /skills): 843,271 valid occurrences in 141,458 libraries, 120,929 repositories.

2. Library size, harness-visible libraries (n=141,458): median 2, p90 11, p99 52, max 8,009.
   >=32 skills: 2.23%   >=64: 0.73%   >=128: 0.29%.   Skill-weighted: 25.1% of harness-visible skills sit in libraries >=64.
   => O1 NOT MET (needed >=2% at 64 or >=10% at 32).

3. Selection cues in descriptions (distinct valid, n~1.63M):
   loose lexicon 4.12% (read 40 hits: roughly a quarter were real promotion; most were neutral "use this skill whenever <condition>")
   strict lexicon 1.49% (read 30 hits: roughly 60-65% real).
   => O2 NOT MET (needed >=5%).
   Not in the decision rule, observed: description length by first-commit month, never-edited skills:
   median 167 chars (2026-02) -> 265 (2026-07); share >500 chars 3.5% -> 16.8%; share >1,024 (spec cap) 0.07% -> 1.31%.
   "use this skill whenever" phrasing 0.18% (2026-01) -> 2.71% (2026-07).

4. Templates: 957,168 distinct H2-heading signatures over 1,536,554 skills with headings; top 100 signatures cover 8.3%;
   54.4% singletons; exact match to the OpenAI starter template: 0. Largest single signature: 8,203 distinct contents.
   AI co-author trailer on first commit: 30.3% of 450,633 dated skills.

5. Expired references (distinct valid skills, n=1,612,967):
   names a vendor model identifier: 54,624 (3.39%); any expiry-bearing reference (model, Python/Node version, actions pin): 6.76%.
   of those naming a model: 27.3% name one retired by 2026-07-31 (14,896 skills; 0.92% of valid); 37.2% by 2026-10-23.
   occurrences: 34,534; repositories: 7,188 (2.77% of repositories with a valid skill).
   Born stale (dated subset, n=2,164): 48.8% first committed after the model's retirement; never-edited (n=1,539): 53.5%.
   By first-commit AI co-author: 41.0% (n=648) vs 52.2% (n=1,516) -- unadjusted.
   Read 20 flagged skills in context: about 16 present the retired model as usable; about 4 mention it as a warning.
   => R1 MET (3.39% >= 1%), R2 MET (27.3% >= 20%).

DECISION BY THE PRE-SET RULE: Rot = GO. Overload = NO-GO.

Known gaps: gemini-1.x and text-bison retirement dates are from prior knowledge, not the current vendor page; the
runtime-version regexes also match minimum-version statements; history exists for a non-random 458,548-file subset;
July 2026 is a partial month; harness-visible is approximated by any repo-root dot-directory.

### Run 2 — 2026-10-07 (validation of the rot numbers; still exploratory)

Date table: expiry/retirements.csv, 235 identifiers parsed from the three vendor pages (6 rows from prior knowledge).
Resolver: resolve_only.py (exact match, dated-suffix rule, Anthropic alias rule, dead-family fallback).

CORRECTION to Run 1 item 5. Reading 60 retired-model mentions in context showed one repository (name removed, 2026-12-23)
contributes 4,775 generated skills carrying the front-matter tag "models: [gpt-4, claude-3]". The bare token "claude-3"
is a family name, not a model identifier; it is now excluded.
  Skill level: 54,613 valid distinct skills name a model; 12,143 (22.2%) name one retired by 2026-07-31.
               With the bare token included the figure was 31.1%; with Run 1's hand list it was 27.3%.
  Repository level (one vote per repository): 23,806 repositories have a skill naming a model;
               8,577 (36.0%) have one naming a model retired by 2026-07-31; 53.7% by 2027-04-26 on already-announced dates.
  Born stale: 2,415 dated skills in 1,499 repositories; 43.9% first committed after retirement, median 148 days late;
               45.4% of those repositories have at least one born-stale skill.
               (Earlier variants of the date table gave 48.8% and 56.2%: the estimate is not yet stable.)
  R2 under the corrected definition: 22.2% at skill level (threshold 20%) -- met narrowly; 36.0% at repository level.

Context check (heuristic, +/-90 chars): 98.2% of flagged skills have at least one retired mention with no warning cue nearby.
My reading of 60 mentions (single reader, not a formal validation): about 25 in code/config/CLI as the model to use;
about 20 front-matter or compatibility tags (14 from the one generated family); 6 "e.g." examples; 4 neutral tables;
3 warnings against use; 2 regex artefacts.

Consequence for the design: the repository is the unit of analysis; skill-level figures need cluster-robust intervals;
mentions must be typed (operative / metadata tag / example / warning) before any prevalence claim.

Not done: commit dates for flagged occurrences without history (needs a GitHub token; script fetch_first_commits.py,
input flagged_occurrences.csv). Two-coder labelling of label_sample.csv (200 mentions).

### Run 3 — 2026-10-08 (cut-off correction, sample redraw; still exploratory)

Workspace note: the pilot database (pilot.duckdb) was lost when the cloud workspace was reset. Run 3 was rebuilt from
this package plus the Hugging Face mirror: flagged skill text (fetch_flagged.py) and commit history (fetch_history.py).
Check on the rebuild: born_stale.py with the old cut-off reproduces Run 2 exactly (2,415 skills, 1,499 repositories, 43.9%).

CORRECTION to Runs 1-2: "retired at the snapshot" used a cut-off of 2026-07-31. The dataset's mining runs ran
2026-07-09 to 2026-07-20 (mining_runs table). 17 OpenAI identifiers (gpt-5-codex, gpt-5.1-codex*, gpt-5.2-codex,
gpt-5-chat-latest, ...) were retired on 2026-07-23, after collection, and were wrongly counted. No listed model retired
between 2026-07-01 and 2026-07-22, so any cut-off in that range gives the same result. New cut-off: 2026-07-08.
  Repository level: 7,804 of 23,806 model-naming repositories (32.8%) name a model retired before collection. Was 36.0%.
  Skill level     : 11,231 of 54,613 model-naming skills (20.6%). Was 22.2%. Occurrences: 32,261 (was 34,967).
  The denominators (23,806; 54,613) are carried over from Run 2 and were not recomputed in Run 3.
  The calendar curve (expiry_curve.csv) is unchanged; its 2026-07-31 point (36.0%) is a calendar value, not "at collection".

Born stale under the corrected cut-off (representative copies with history, first commit on or after 2025-10-01):
  2,221 skills in 1,368 repositories; 47.7% first committed after the model's retirement; median 148 days late.
  Never-edited skills: 51.6% (n=1,552). Repositories with at least one born-stale skill: 49.7%.
  By AI co-author trailer on the first commit: 41.1% (n=637) vs 50.4% (n=1,584), unadjusted.
  By when the model retired: before Oct 2025 100% (n=427, by construction); Oct 2025 to May 2026 71.7% (n=710);
  June 2026 11.4% (n=1,084). The pooled figure is a mix of these three groups and depends on the mix.
Recency: 43.4% of flagged repositories are flagged only by models retired in June 2026.
Commit-date-free lower bound: 1,822 repositories (23.3% of flagged; 7.7% of model-naming) name a model retired before
October 2025, i.e. before the skill format was introduced.

Labelling sample redrawn (redraw_sample.py, seed 20261008): frame = 7,804 repositories; simple random sample of 200;
one occurrence, then one retired mention, at random within each. 200 repositories, 200 owners, 182 distinct skill
texts, 171 distinct contexts (29 rows repeat an earlier context: copied skills; column same_context_as_id).
116 of the 200 sampled mentions are of models retired in June 2026. Codebook: label_codebook.md (codes O T E R W N).
The Run 2 sample (label_sample.csv, old definition) is superseded.

GitHub commit-date fetch: use flagged_occurrences_at_collection.csv (32,261 files, 7,804 repositories; about 64,500
requests, roughly 13 hours on one token at 5,000 requests/hour). Not run.

Literature correction: Gao et al. (arXiv:2607.00911) report 53% of reused skills never modified after adoption
(1,295 of 2,462); the 58.8% figure quoted in chat on 2026-10-06 is their share of skills updated at least once.

### Run 4 — 2026-10-08: competing-skills pilot. Decision rule written BEFORE any overlap number was computed.

Why this run: Run 1 judged "overload" by library size and promotional wording only. Whether skills installed
together actually overlap was never measured. The advisor flagged competing/conflicting skills as promising.

Definitions (fixed in advance)
- Valid skill: filename exactly SKILL.md, valid front matter, non-empty name and description (as Run 1).
- Tool-visible library: the valid skills of one repository under one repository-root dot-directory, i.e. a path
  matching ^\.[A-Za-z0-9_-]+/skills/<folder>/SKILL.md (.claude/skills, .agents/skills, .cursor/skills, ...).
  Eligible library: at least 2 valid skills. A repository with several tool directories has several libraries.
- Hard collision (no threshold): two skills in one library with the same name (trimmed, case-insensitive) or the
  same description (whitespace-normalised, case-insensitive).
- Soft collision: cosine similarity of the two descriptions' sentence embeddings >= tau.
  Embedding model fixed in advance: sentence-transformers/all-MiniLM-L6-v2 (fallback if it cannot be installed:
  BAAI/bge-small-en-v1.5). English-centric; non-English descriptions are a known weakness of this pilot.
- Calibration of tau: 30 random within-library pairs per band [0.70,0.75) ... [0.95,1.00), identical descriptions
  excluded. A pair is "competing" if one plausible user request would match both descriptions. tau* = the lowest
  band edge such that that band and every band above it have >= 80% competing pairs (24 of 30).
  Single reader (LLM). Exploratory, not a validation.
- Null: for each library of size n, n skills drawn at random from other repositories' tool-visible skills; same
  statistic. Controls for library size and chance similarity. It does NOT control for a shared project topic.
- Sample: simple random sample of eligible libraries, seed 20261008; size set by a timing test before any
  similarity is computed (all eligible libraries if feasible).

Decision rule: competing-skills direction is GO if all three hold at tau*:
- K1 prevalence : >= 10% of eligible libraries contain at least one soft or hard collision.
- K2 beyond size: the K1 rate is at least 2x the rate in the size-matched null.
- K3 not catalogs only: K1 also holds (>= 10%) among libraries with 2-20 skills.
NO-GO if tau* does not exist (no band reaches 80%) or any of K1-K3 fails.

Reported whatever the verdict: collision rates at tau = 0.80, 0.85, 0.90, 0.95; hard-collision rates; the
skill-weighted share; breakdowns by library size, repository stars and fork status.

Status of the thresholds: 10%, 2x and 80% are draft thresholds, NOT yet approved by the team or the advisor. The full
distributions are saved so any other threshold can be applied without re-running.
rule written 2026-10-08T19:39:45Z

Run 4 progress notes (written before any pair was read)
- Sample: 20,000 of the 82,914 eligible libraries (seed 20261008, md5 ordering): 18,805 repositories, 192,422 skills,
  110,853 distinct descriptions. Full embedding of all eligible libraries would have taken about 75 minutes here.
- Hard collisions, all 82,914 eligible libraries: duplicate name 0.34%, duplicate description 0.88%, either 0.97%
  (0.46% among libraries of 2-20 skills). Hard collisions are rare; K1 will be decided by soft collisions.
- Soft + hard collision rate by tau (sample of 20,000), observed vs size-matched null, and for sizes 2-20:
    tau 0.70: 30.20% vs 1.93%, 2-20: 26.06%      tau 0.85: 6.23% vs 1.36%, 2-20: 4.23%
    tau 0.75: 20.41% vs 1.53%, 2-20: 16.79%      tau 0.90: 3.14% vs 1.34%, 2-20: 1.98%
    tau 0.80: 11.76% vs 1.42%, 2-20:  8.83%      tau 0.95: 1.47% vs 1.33%, 2-20: 0.76%
  Consequence known BEFORE reading pairs: the verdict turns on tau*. GO needs tau* <= 0.75 (at 0.80 K3 fails).
  Because the reader now knows this, the reading is done blind:
- Reading protocol (fixed now):
  Set P (the rule's set): 30 uniformly random within-library pairs per band, 6 bands, 180 pairs.
  Set L (added check): 20 libraries per band chosen uniformly among libraries whose most similar pair falls in the
        band; the pair read is that most similar pair. 120 pairs. K1 is a statement about this pair, so set L is the
        more relevant calibration; set P is kept because the rule named it.
  Both sets are merged and shuffled (seed 20261008); the reader sees two descriptions and no similarity, band or set.
  Labels: C = competing (a realistic request exists for which an agent reading only these two descriptions could
          reasonably pick either: same job, or one scope contains the other); N = not competing (same topic or
          template but different object, stage, language or tool); U = cannot tell (counts as not competing).
  Reader A = an LLM instance that knew the stakes (blind to band). Reader B = a separate LLM instance given
  only the definition and the pairs. tau* per the rule uses reader A on set P. Reader B and set L are robustness
  checks; if they give a different tau*, the verdict is reported as not robust.

Run 4 result (pairs unmasked after both readers finished)
- 300 pairs read blind by two readers. Reader A 124 competing, reader B 127; agreement 97.0%, Cohen's kappa 0.94.
  Both readers are LLM instances, so this agreement is not independent human validation.
- Share judged competing, by similarity band (reader A / reader B):
    Set P (30 random pairs per band): 0.70 33/37%, 0.75 37/40%, 0.80 40/43%, 0.85 37/33%, 0.90 20/20%, 0.95 50/50%
    Set L (20 library-max pairs per band): 0.70 45/50%, 0.75 65/65%, 0.80 40/50%, 0.85 50/50%, 0.90 50/45%, 0.95 45/40%
- No band reaches 80% for either reader or either set, and precision does not rise with similarity.
  High-similarity pairs are often template siblings (same wording, different language, service, stage or hook).
- VERDICT BY THE PRE-SET RULE: tau* does not exist => NO-GO for a collision measure defined by a cosine cut-off on
  description embeddings. K1-K3 are not evaluated because there is no valid tau*.
- What the labels still show (not part of the rule): stratified estimate of the share of eligible libraries whose
  most similar pair (>= 0.70) was judged competing: 15.2% +/- 3.2 (reader A), 16.1% +/- 3.2 (reader B);
  libraries of 2-20 skills: 13.1% / 14.0% +/- 2.9. Pairs below 0.70 were not read (70.1% of libraries have no pair
  at or above 0.70), so this is a floor, not a prevalence. 20 pairs per band; exploratory.

Run 4 follow-up (2026-10-08, POST HOC: added after the verdict above; not part of the pre-written rule)
- Question: the floor above stops at 0.70. Does competition continue below it?
- Reading: 60 more library-max pairs, 20 per band for [0.40,0.50), [0.50,0.60), [0.60,0.70) (2,522 / 3,393 / 4,084
  libraries of the 20,000), plus 20 anchor pairs re-drawn from round-one set L. 80 pairs shuffled (seed 20261009),
  similarity hidden, same definition, same two readers (reader B a fresh LLM instance). Script: unmask2.py.
- Agreement on the 80: 96.3%, Cohen's kappa 0.92. Anchors: reader A gave the same label as in round one on 19 of 20
  (one U -> N), reader B on 20 of 20.
- Share of library-max pairs judged competing, all nine bands (reader A / reader B, n = 20 each):
    0.40 15/20%   0.50 30/30%   0.60 45/40%   0.70 45/50%   0.75 65/65%   0.80 40/50%   0.85 50/50%
    0.90 50/45%   0.95 45/40%
  The share rises with similarity up to about 0.70 and is flat at about one half above it. Similarity orders the
  pairs at the low end and stops separating them at the high end.
- Stratified estimate, share of eligible libraries whose most similar pair was judged competing
  (strata = band of the library's most similar pair; 95% half-width from the within-stratum binomial variance):
    most similar pair >= 0.70:        15.2% +/- 3.3 (A)   16.1% +/- 3.3 (B)     [+/- 3.2 above used n, not n-1]
    most similar pair in 0.40-0.70:   16.2% +/- 6.1 (A)   15.8% +/- 6.1 (B)
    most similar pair >= 0.40:        31.3% +/- 6.9 (A)   31.9% +/- 7.0 (B)
  20.1% of libraries have a most similar pair below 0.40; those were not read and count as zero here.
- Limits: 20 pairs per band; both readers are LLM instances; only the most similar pair per library was read;
  "competing" is judged from the two descriptions alone and no agent was run. Exploratory, not reportable.
- Verification (verify.py, separate code path): naive per-library recomputation over all 20,000 libraries
  reproduces the collision rates at every tau (30.20 / 20.41 / 11.76 / 6.23 / 3.14 / 1.47%), largest difference in a
  library's maximum similarity 8e-7; hard collisions recomputed in SQL on all 82,914 eligible libraries:
  0.34% / 0.88% / 0.97%, as logged.
- Reading of the result: a cosine cut-off is not a valid collision detector (verdict stands). Similarity is still
  usable as a sampling stratifier, with human judgement as the measurement. That is a different design from the one
  the rule tested and needs its own gate before it is adopted: two human coders must reach acceptable agreement on
  out/human_pairs_180.csv.

Run 5 (2026-10-08): descriptive probes motivated by the literature and documentation review
(definitions written before any of these numbers were computed; no go/no-go rule, nothing here is reportable)
Why: the review (research brief, same date) showed that (i) every agent product selects skills by having the model
read a name + description listing; (ii) same-name skills are resolved by the product, by rules that differ between
products; (iii) several products read more than one skill directory of a repository at once; (iv) products cap the
listing and drop or shorten descriptions when it is exceeded; (v) skills can opt out of model invocation, in which
case their description is not listed and they cannot compete. Run 4 treated each directory as one library and
ignored (ii)-(v). These probes size those gaps.
P1 Effective catalogues. Product directory sets, from the product docs read 2026-10-08:
     Claude Code {.claude}; Codex {.agents}; Copilot/VS Code {.github,.claude,.agents};
     Cursor {.cursor,.agents,.claude,.codex}; OpenCode {.opencode,.claude,.agents}; Gemini CLI {.gemini,.agents}.
   Per product: repositories with valid skills in >= 2 of its directories; among them, share with a skill name
   (front-matter name, trimmed, lower-cased) present in two directories; each such cross-directory same-name pair
   classed as identical file (same hash) / same description, different file / different description.
P2 Listing size. Per catalogue: sum over valid skills of len(name) + min(len(description), cap), cap 1,536
   (Claude Code) or 1,024 (spec, Codex). Ignores list formatting and `when_to_use`. Reported as the share of
   catalogues above 5,440 / 8,000 / 16,000 / 40,000 characters. Project skills only, so a lower bound on what an
   agent lists (personal, plugin and bundled skills are not in the repository).
P3 Invocation fields. Front matter = text between the first two '---' lines of the representative copy. Flags:
   disable-model-invocation: true; user-invocable: false; paths; when_to_use. Reported for valid skills in eligible
   libraries, and for the Run 4 most-similar pairs.
P4 Boundary wording. (a) negative trigger: description matches
   (do not|don't|never) (use|trigger|invoke|activate|apply|load) | not for | not (intended|meant|suitable) for;
   (b) cross-reference: description contains, as a whole token, the name of another skill of the same library
   (names of >= 6 characters only). Reported for skills and libraries in the Run 4 sample, and by reader label.
Run 5 results (probes.py, probe_p3.py, probe_p4.py, fm_scan.py; exploratory)
P1 Effective catalogues
- 12,875 of 120,929 repositories with tool-visible skills (10.6%) hold valid skills in two or more agent directories.
- Across any two directories: 9,875 of those repositories (76.7%) carry the same skill name in two directories
  (61,159 mirrored names). In 3,591 of the 9,875 (36.4%) at least one mirrored skill has different file content
  between directories (15,489 names, 25.3% of mirrored names); in 1,479 (15.0%) the description differs; in 1,895
  (19.2%) the body length differs by more than 5% and more than 50 characters (a proxy for a non-trivial change).
  Not checked: whether differences are intentional per-agent adaptations. Content was not diffed.
- By product directory set (repositories with any / with >= 2 of the product's directories / same name in two /
  diverged):  Copilot-VS Code 99,467 / 7,428 / 5,777 / 1,906;  Cursor 97,295 / 8,479 / 6,704 / 2,351;
  OpenCode 91,201 / 6,794 / 5,379 / 1,807;  Gemini CLI 38,087 / 287 / 205 / 69.  Claude Code and Codex read one
  project directory each, so they do not see cross-directory mirrors; they see different copies when mirrors diverge.
P2 Listing size (project skills only; lower bound)
- Single directory, all 141,458 libraries: 4.41% exceed 5,440 characters, 2.62% exceed 8,000, 0.90% exceed 16,000,
  0.25% exceed 40,000. Eligible libraries (>= 2 skills): 7.52% exceed 5,440 and 4.47% exceed 8,000. Median size of
  a library above 8,000 characters: 38 skills. The 1,536 vs 1,024 cap changes these by under 0.05 points.
- Union catalogues (Copilot-VS Code, Cursor, OpenCode): 2.7-2.8% exceed 8,000 characters.
- Reading: listing-budget truncation touches few project-level catalogues; treat as a flagged stratum.
P3 Invocation fields (1,704,819 representative copies with front matter scanned)
- Valid tool-visible skills: disable-model-invocation: true 2.45% (.claude/skills 4.77%, .cursor/skills 5.30%,
  .agents/skills 1.39%); user-invocable: false 1.12%; paths 0.17%; when_to_use 0.58%.
- Eligible libraries: 6.81% contain a skill closed to model invocation; 2.66% have fewer than two open skills.
- Run 4 most-similar pairs: 4.10% include a skill closed to model invocation (2.76% of pairs at >= 0.70), so those
  pairs could not compete in Claude Code or Cursor. Codex's equivalent flag lives in agents/openai.yaml; not scanned.
P4 Boundary wording (Run 4 sample: 192,422 skills, 20,000 libraries)
- Negative-trigger wording: 3.31% of skills; 10.17% of libraries have at least one (6.8% of libraries with 2-5
  skills, 12.3% with 6-20, 29.0% with 21+).
- Cross-reference to another skill of the same library: 11.49% of skills with names >= 6 characters (pre-specified;
  inflated by names that are ordinary words), 4.76% with hyphenated names; libraries with any hyphenated-name
  cross-reference 13.79% (6.2% / 20.8% / 47.9% by the same size bands).
- 180 labelled most-similar pairs: 18 cross-reference each other; reader A judged 8 of those 18 competing, against
  69 of the other 162. Too few to say whether cross-referencing separates pairs.
Change to the human labelling file (same 180 pairs): coders now see the skill name and the description in original
case, cut at 1,536 characters, because the review showed the model is given name + description. The LLM readers
in Run 4 saw lower-cased descriptions without names, so their labels are not strictly comparable. The key file now
flags the 4 pairs that include a skill closed to model invocation.

Repository preparation (2026-10-09)
- Files copied into the team repository. One skill description in the Run 4 reading set contained an e-mail address;
  it was replaced with "[e-mail removed]" in pilot/collide/out/pairs_to_label.txt and label_key.parquet. No label
  or number changes. pilot/collide/embed.py now fetches the model from Hugging Face instead of a sandbox path.

Language handling for RQ2 labelling (2026-10-15; written before any human label was recorded)
- Detector: lingua (all languages, confidence >= 0.60) on name + description, with hand correction of 10 rows the
  detector left undecided (short or code-like English; two Spanish rows; one Japanese side). Calibration set:
  29 of 180 pairs (16%) have a non-English side; all 29 have both sides non-English, in the same language.
  Languages (sides): zh 24, ja 16, es 6, ko 6, pt 2, vi 2, nn 2.
- Rule: non-English pairs stay in the sample (the agent reads them; only the human instrument is limited). One
  person machine-translates them once with one service (DeepL API, EN-US), records service and date in a sidecar,
  and both coders label from original + translation. Coders never translate during labelling. Unclear after both
  -> U with "language" in notes.
- Report kappa for all pairs and separately for translated vs English pairs. Prevalence estimates include
  translated pairs; a sensitivity estimate on English-only pairs is reported alongside.
- Main study: same procedure; language detection is logged per catalogue, and the language mix of the sample is
  reported so readers can judge how far English-only tools (and coders) would have gone wrong.

Calibration result, 180 pairs, three coders (2026-10-29)
- Files: labelling/calibration-180/coder-a.csv (human, lead author), coder-b.csv (human, co-author), coder-c.csv
  (LLM reader given the v3 codebook and pairs.csv only, labelled blind 2026-10-21 from the originals, not the
  translations). Script: labelling/agreement.py. Gate (pre-registered 2026-10-09): Cohen's kappa, C versus not C,
  A versus B, at least 0.60. Both human coders labelled separately and did not see each other's file or the
  C file before finishing.
- Repair before computing: coder-b.csv had lost its id column on export. Its 180 rows were in the original order
  (all four text fields equal coder-c.csv row for row), so ids were restored by position. No label, type or note
  was changed.
- Label counts: A 76 C / 94 N / 10 U; B 100 C / 76 N / 4 U; C 70 C / 109 N / 1 U.
- A-B: kappa 0.61 [0.49, 0.72], raw agreement 0.80, kappa on C/N/U 0.58. English subset (151) 0.58 [0.45, 0.71];
  translated subset (29) 0.68 [0.40, 0.97]. GATE MET at the point estimate (0.61 against 0.60); the interval
  includes values below the gate, and this is stated wherever the result is reported.
- A-C 0.68 [0.57, 0.79], agreement 0.84 (English 0.73, translated 0.17: C read originals, not translations).
  B-C 0.37 [0.24, 0.50], agreement 0.68.
- Crosstab A (rows) x B (columns): C/C 70, C/N 6, N/C 27, N/N 66, U row 3/4/3, N/U 1. The disagreement is
  one-directional: B calls C on 27 pairs A calls N (C agrees with A on 24 of them); A calls C on 6 pairs B calls
  N (C agrees with A on all 6). The 27 fall into two families: stages of one workflow (rust-reviewer /
  rust-coder, commit / write-pr, step03-review / step04-review, spec-authoring / tdd-workflow, code / test) and
  one tool on two targets (deslop-prose / deslop-code, phaser4-gamedev / phaser-gamedev, microsoft-foundry /
  microsoft-foundry-classic). B's types on them: O 12, D 9, S 6. A and C treated these as N because a realistic
  request names the stage or the target; B treated "same family" as competing. The codebook's "realistic
  request" test did not pin this down.
- Type agreement on the 70 pairs A and B both call C: agreement 0.40, kappa 0.11 (A: O 40, D 18, S 12; B: D 33,
  S 21, O 16; A's O is split across all three of B's types). A-C on the 53 all-C pairs: 0.72, kappa 0.57.
  The D/S/O types are not reliable between the two human coders as written.
- Decision: proceed to the main RQ2 sample under the C/N measurement. Before drawing it, add two clarifying rules
  to the codebook (v4) for the two disagreement families above, with one worked request each, without changing
  the definition of competing; the clarification is logged here before any main-study pair is read. Types D/S/O
  stay in the label file but are reported as exploratory only, unless a second calibration on types alone reaches
  0.60. The two-bounds fallback (both-C and either-C) is not needed for C/N and is kept for the type breakdown.
  No threshold is changed by this entry.
- Three-way disagreement list: labelling/calibration-180/disagreements.csv (64 pairs where any two coders
  differ), for the codebook discussion.
Codebook v4 (2026-11-03, written before the main sample is drawn)
- docs/codebooks/competing-pairs.md moves to version 4. Rules 9 (stages of one workflow are N) and 10 (one job on
  two targets is N when a realistic request names the target, C when the target is a version or product generation
  that a request omits, per rule 4) are added with worked requests taken from the calibration disagreements. The
  definition of C, N and U is unchanged. Types D/S/O are kept but reported as exploratory (A-B kappa 0.11).
- Rules 9 and 10 are frozen for the main sample. Disagreements they do not settle are noted for a later version,
  not resolved by editing the rules mid-sample.
- Note for the record: on the calibration set rule 10 sides with coder A on target pairs and with coder B on
  version pairs (phaser4-gamedev / phaser-gamedev, microsoft-foundry / microsoft-foundry-classic); the calibration
  labels are not re-coded.

Working dataset v1: population ladder and skill-level exclusions (2026-11-03, written before build_working_set.py runs)
Rules. Every main-study number is reported over each rung; P2 is the headline population. Script:
src/build_working_set.py; outputs data/interim/working_set.parquet (one row per repository: rung membership, flags)
and data/interim/cascade.csv (counts dropped at each step). Seed 20261008 wherever sampling occurs.
- P0: repositories with at least one valid skill under a repository-root agent directory
  (path ~ '^\.[A-Za-z0-9_-]+/skills/[^/]+/SKILL\.md$'; valid = filename exactly SKILL.md, front matter parses,
  non-empty name and description). Expected 120,929.
- P1: P0 minus repos.fork = true.
- P2: P1 minus collection/distribution repositories, defined as ANY of
  (a) lower-cased repository name or description matches one of: awesome, collection, tutorial, course, registry
      (Gao et al. 2607.00911) or, our extension, marketplace, plugins, catalog, catalogue, library, hub, or the name
      has "skills" as a hyphen-delimited affix (e.g. claude-skills, skills-pack); the Gao subset is flagged
      separately so results with the published list alone can be reported;
  (b) skill count (valid occurrences across the repository's root agent directories) above the Tukey upper fence
      (Q3 + 1.5 IQR) of the per-repository distribution over P1; the fence value is logged when computed and not
      moved afterwards;
  (c) repos.language is null AND the repository has no skill with location_class = canonical AND it has two or
      more skills. (Our rule; no published validation; reported with a sensitivity run that drops it.)
- P3: P2 with near-fork and template clusters collapsed. Fingerprint = sorted set of file_sha over the repository's
  valid root-directory skills. Repositories are clustered when fingerprints are identical, or when Jaccard >= 0.8
  and at least five shared hashes. One representative per cluster: earliest first_commit_at among dated copies,
  else most stars, else lexicographically first full name. Results are reported with and without collapsing.
- Skill-level exclusions at every rung: invalid or missing front matter; empty name or description; fewer than ten
  instruction lines in the body (Yan et al. 2610.11647); fewer than five meaningful tokens after stopword removal
  (Zhu et al. 2603.22447); body consisting mainly of TODO/FIXME or template variables ({{...}}, <your-...>).
  disable-model-invocation: true excludes a skill from RQ2 only.
- Bulk/generated flag (sensitivity, never exclusion): skill count above the fence AND, where history exists, at
  least 90% of the repository's skills share a first-commit date; OR at least half of its skills share one body
  skeleton (identical sequence of markdown headings). Every estimate is reported with and without flagged repos.
  Concentration statistics (share of occurrences and of distinct contents in the largest 1, 10, 100 repositories)
  are reported alongside.
- Boilerplate content: a distinct hash that appears in at least N repositories with different owners is flagged.
  N is set at the 99.9th percentile of the hash-spread distribution over P1 (value logged when computed), with
  sensitivity at the 99th and 99.99th percentiles. Flagged content stays in RQ1 (a mirrored boilerplate skill is
  still a mirror) and is excluded from RQ2 pair sampling.
Validation (rule written before any repository is coded):
- 200 repositories drawn with seed 20261008, stratified by predicted class (project, collection, undetermined)
  and skill-count band (1, 2-5, 6-20, 21+), 25 per cell where available. For each, the GitHub API supplies the
  README and the recursive tree. Two coders classify independently from README and file list using a one-page
  guide (project = software or content the skills serve; collection = the skills are the product). Report Cohen's
  kappa and per-class precision and recall of the P2 rule against the agreed labels. If precision for the
  collection class is below 0.80, the headline P2 falls back to rules (a)-Gao and (b) only, and (a)-extension
  and (c) are reported as an attempted refinement.
- The same 200 trees answer the byte-exact question: every SKILL.md path under a root agent directory on GitHub
  is matched against the dataset's rows for that repository. Missing paths are counted and classified (edited
  after July 20, byte-identical sibling, other). If more than 5% of mirrored pairs are missing their identical
  twin, RQ1 is re-expressed over the 12,875 repositories with two or more directories and the correction is stated.
- Amendment 2026-11-03, before the first run: the Tukey fence and rule (c) use the number of distinct skill
  names in the repository (lower-cased), not the occurrence count, so mirrored copies are counted once. Found on
  synthetic test data (a project mirroring six skills into three directories cleared the fence); no real-data
  number had been computed. Scripts: src/body_scan.py (per-hash body flags), src/build_working_set.py (ladder,
  flags, cascade). The fence value, the boilerplate N and the cluster count are appended here when first computed.

Working dataset v1: values as computed (2026-11-02, src/body_scan.py 0 31 then src/build_working_set.py; seed 20261008)
- P0 120,929 repositories / 843,271 valid root-directory skills (matches the pilot count exactly). Skill-level
  exclusions remove 39,290 skills (4.7%); 2,255 repositories lose their last skill. P1 (non-fork) 120,926.
- Collection rules on P1: Gao keywords 1,416 repositories; extension keywords 2,620; skills affix 1,407; over the
  Tukey fence 10,250 (fence = 11 distinct names; Q1 1, Q3 5); language-null rule 51. P2 = 105,182 repositories
  with 317,297 skills (87% of repositories, 39% of skills). P2 with the Gao rules alone: 108,845 / 328,544.
- Over-fence repositories in P1: 10,787; median 19 distinct names, 90th percentile 53, 99th 350. Bulk/generated flag
  (over fence AND same-day first commits >= 90% OR shared body skeleton >= 50%): 3,649 of the 10,787 (34%).
  Within P2 the flag is empty by construction (it requires the fence); it is reported within P1 from now on.
- P3: 93,016 clusters over 105,182 P2 repositories (8,722 LSH candidates, 2,703 confirmed near-fork pairs plus
  identical fingerprints); 93,017 representatives with 289,904 skills. 11.6% of P2 repositories are catalog copies.
- Boilerplate N = 28 owners (99.9th percentile of hash spread; sensitivity 13 and 57); 478 hashes flagged.
- Concentration: largest repository 1.04% of skills, top 10 4.2%, top 100 13.7%.
- Files: docs/working-set-v1/cascade.csv and thresholds.json (committed); data/interim/working_set.parquet and
  skills.parquet (not committed; regenerate with the two scripts).
- Reading before validation: the fence carries the population decision (53% of skills sit above it). Rule (c)
  (language null) is close to inert at 51 repositories because GitHub assigns a language to 99.8% of P1.

Amendment to the validation design (2026-11-02, before any repository is drawn or coded)
- Skill-count bands become 1, 2-5, 6-11, 12-30, 31+ (the fence at 11 splits the old 6-20 band), so the rule is
  tested on both sides of the fence. Predicted classes: collection = Gao keyword, skills affix or over the fence;
  undetermined = extension keyword or language-null rule only; project = none. Available cells in P1:
  collection 1,088 / 1,009 / 389 / 8,283 / 2,504 by band; project 46,828 / 41,421 / 14,779 / 0 / 0;
  undetermined 1,077 / 960 / 334 / 0 / 0.
- Allocation of the 200 (fixed now): collection 15 / 15 / 15 / 40 / 25; project 15 / 25 / 30; undetermined
  7 / 7 / 6. The over-fence cells are over-weighted because that is where the rule decides most of the population.
  Precision and recall are reported per class with the sampling weights applied, and unweighted per cell.
- Draw: src/draw_validation_sample.py, seed 20261008; fetch: src/fetch_trees.py (GitHub REST API, token from
  GITHUB_TOKEN, default-branch tree and README per repository, written to data/private/validation/). Coding sheet
  labelling/validation-200/sheet.csv with columns label (project / collection / other), notes; coders fill a
  copy each (coder-a.csv, coder-b.csv) and do not open each other's.

Byte-exact copy check: result (2026-11-02, src/fetch_trees.py then src/check_twins.py on the 200-repository validation sample)
- 181 of 200 repositories fetched (19 gone, 2 trees truncated). GitHub holds 7,078 root-directory SKILL.md files in
  them today against 3,821 in the dataset; 126 repositories have more skills now than in July, 11 fewer.
- file_sha in GitSkills is the git blob SHA (checked on one repository, name removed 2026-12-23: e7ef43ac... and 1ea12159...
  match the tree). So a path on GitHub missing from the dataset whose blob SHA equals a dataset file_sha of the same
  repository is a byte-identical copy the dataset lacks.
- 266 such paths in 19 repositories. Commit history (commits?path=...&until=2026-07-20T22:26Z): 259 existed at that
  path before the snapshot ended; 7 were added after. The drops are concentrated in multi-directory repositories
  (249 of 259, in 14 of the 28 multi-directory repositories fetched, against 1,311 dataset skills in those 28) but
  also occur within one directory (three single-directory repositories kept 1 of 8 to 12 identical files).
- Reading: GitHub code search returned one copy of byte-identical content and dropped others, not always (one
  27-directory mirror kept 448 of 517) but often enough that identical mirrors are under-represented relative to
  diverged ones. The pre-registered 5% rule is exceeded by a wide margin.
- Consequence for RQ1: the dataset's 36.4% diverged share is biased upward and is reported as a bound (upper bound on
  divergence, lower bound on mirroring), not as the estimate. The pre-registered fallback (re-express over the 12,875
  repositories with two or more directories) does not repair this, because a repository whose only mirror was
  identical and dropped shows one directory in the dataset. Consequence for RQ2: identical copies within one catalog
  are under-represented too, so the 0.97% within-catalog exact-duplicate rate is low and D-type pairs are
  under-sampled; reported as a limitation.
- Decision (to be confirmed with the co-author and advisor before the design is logged): RQ1's headline estimate
  moves to a tree-based sample. For each sampled repository, the last commit before the snapshot end and the
  recursive tree at that commit come from the API, and mirrors are compared by blob SHA exactly as of 2026-07-20.
  Sample of about 2,000 repositories from P2, stratified by the dataset's directory count (1 versus 2 or more),
  seed 20261008, design-based estimate with repository-level intervals. The dataset count stays beside it.
  Design, strata sizes and per-repository rules to be written in a separate entry before the fetch runs.
- Files: data/private/validation/copy_check.csv, twin_verdicts.csv (not committed; regenerate with the scripts).

Coverage of the dataset within its own repositories: correction and measurement (2026-11-04 to 2026-11-17)
- Correction to the "Reading" line of the byte-exact entry above. Code search does not collapse identical content:
  on 2026-11-04 a repository with four SKILL.md files, three of them byte-identical, returned all four. The loss
  comes from the discovery partition. GitSkills splits the search by file size to stay under the 1,000-result cap,
  and single-byte buckets overflow (`filename:SKILL.md size:3140..3140` reports 1,866 results; page 11 returns 422
  "Cannot access beyond the first 1000 results"). A file at a crowded size is lost whether it is unique or a copy.
  The paper keeps every row it received; nothing is deduplicated after the search.
- Snapshot coverage (src/snapshot_coverage.py): for each of the 200 sampled repositories, the tree at the last
  default-branch commit before 2026-07-20T22:26Z against every dataset row for the repository. 181 have a tree
  (19 gone). Root agent directories: 6,822 SKILL.md files at the snapshot, 4,373 in the dataset (64.1% unweighted);
  of the 2,449 missing, 331 are identical copies of a file the dataset holds and 2,118 are content it does not
  hold. Weighted file coverage 0.595 (95% CI 0.524 to 0.670); share of repositories complete 0.349.
- Window check (src/window_check.py): to rule out files added after a repository was mined, only files present at
  both ends of the mining window (2026-07-09T17:26Z and 2026-07-20T22:26Z) count. 180 repositories have trees at
  both ends, 174 of them with at least one file present throughout; 51 changed during the window. 5,223 files present throughout, 3,496 in the dataset (66.9%
  unweighted); missing 331 identical copies and 1,396 unique files. Weighted file coverage 0.606 (95% CI 0.529 to
  0.688, stratified bootstrap); repositories complete 0.362 (weighted). This is the figure we report.
- Consequences. RQ1: the dataset count is not an estimate; the tree-based sample proposed above becomes the headline
  (design entry still to be written before the fetch). RQ2: catalogs built from dataset rows are about 40%
  incomplete, so within-catalog pairs are undercounted; handling to be decided and logged before the main sample
  is drawn. The finding goes to the dataset authors through the advisor, with a reproducible example and a repair
  script (separate private repository).
- Files: data/private/validation/snapshot_coverage.csv, window_coverage.csv (not committed).

Validation-200, amendment 2: instrument version 2 (2026-11-17; written before any version-2 label)
- Pilot: coder B labelled sids 1 to 50 with the version 1 material and guide. Problems found: non-English material
  was not translated, contrary to the language rule of 2026-10-15 (8 of the first 50 have a non-English description
  or README); the material showed repositories as they are now, not as mined (3 of the 50 show no skills today, 3
  are gone); only SKILL.md files under root agent directories were listed, hiding a top-level skills/ folder; README
  excerpts were often badges and HTML; the label definitions left many repositories in between.
- Changes. Material from src/build_validation_material.py: tree and README at the snapshot commit, every SKILL.md
  path in two groups, README cleaned before the 4,000-character cut, lingua language detection (confidence >= 0.60)
  and one DeepL EN-US translation of non-English descriptions and READMEs, recorded in
  data/private/validation/material_translation.json. Guide (labelling/validation-200/README.md): one question (who
  is meant to use these skills, and where), ordered steps, a tie-breaker, a table of in-between kinds. Labels are
  unchanged; `other` is narrowed to material that cannot answer the question.
- Pilot labels stay on branch validation-200-coder-b as a record and are not used for agreement or for the rule's
  precision. Both coders label all 200 with version 2; coder B relabels 1 to 50. Because coder B has seen those 50,
  kappa is also reported on sids 51 to 200 alone. Label files stay local until both coders finish.
- Everything else in the amendment of 2026-11-02 stands: sample, seed, strata, weights, fallback rule.

Decisions after the advisor meeting (2026-11-17)
- Framing: the coverage gap is the paper's lead result. RQ1 is reported twice for the same sampled repositories,
  once from the dataset's rows and once from the repositories' trees at the snapshot, and the difference is the
  evidence that the gap changes answers. RQ2 is optional and is run on about 300 pairs only if time allows.
- The dataset authors are contacted after the paper is submitted, not before.

RQ1 tree-based sample: design (2026-11-17; written before the sample is drawn or any tree is fetched)
- Replaces the proposal in the byte-exact entry of 2026-11-02. Script: src/rq1_tree_sample.py (draw and fetch);
  estimates in src/rq1_estimate.py, to be written before any result is looked at.
- Frame: P1 of working set v1 (120,926 repositories). Strata from the dataset's own view of each repository
  (valid skills): P2 with one agent directory and one skill name (46,715); P2 with one directory and two or more
  names (48,746); P2 with two or more directories (9,721); not in P2 (15,744). Draw 400 / 800 / 800 / 300 = 2,300,
  simple random without replacement within stratum, seed 20261008, repositories sorted by name before drawing.
  Weight = stratum size / number drawn. The P2 strata serve RQ1; all four serve the coverage estimate, which is
  then for the dataset's repositories as a whole and no longer rests on 200.
- Per repository: the last default-branch commit before 2026-07-20T22:26Z and the recursive tree at that commit;
  every file named SKILL.md (any case) with its blob SHA is kept. If that commit is dated on or after
  2026-07-09T17:26Z, the same for the last commit before that time.
- Units, the same for both versions of a repository. Agent directory: the first path component of
  .<agent>/skills/<folder>/SKILL.md at the repository root. Skill name: <folder>, lower-cased (front matter is not
  available from a tree, so the folder name is used on both sides). Mirrored name: a name present in two or more
  agent directories. Diverged: a mirrored name whose copies have two or more distinct blob SHAs. The dataset
  version uses every dataset row for the repository that matches the path pattern, valid or not, because validity
  cannot be judged from a tree.
- RQ1 estimates over P2, each from the tree and from the dataset rows, with the paired difference: share of
  repositories with two or more agent directories; share with at least one mirrored name; among those, share with
  at least one diverged name; share of mirrored names that are diverged. Also over P3 and without bulk-flagged
  repositories, as sensitivity. Product-directory breakdown as in Run 5, tree version only, secondary.
- Coverage estimates over P1 and over P2: files under root agent directories present in the tree at both ends of
  the mining window (at the snapshot end only, when the repository did not change in the window) that the dataset
  holds, as a weighted ratio; share of repositories complete; missing files split by whether the blob SHA is a
  file_sha the dataset holds for the repository. The 200-repository figure of this date is kept beside it.
- Estimation: stratum-weighted ratio estimators; 95% intervals by bootstrap within strata, 2,000 replicates,
  seed 20261008. Repositories with no commit before the snapshot or not reachable now are dropped and counted per
  stratum; the remaining ones in the stratum carry its weight (assumes unavailability is unrelated to the measures
  within a stratum; stated as a limitation). Truncated trees are kept and flagged; every estimate is repeated
  without them.
- Nothing here changes once the first tree is fetched. A change after that is a dated amendment.

RQ1 estimate script (2026-11-18; written and tested on synthetic data before it was run on the sample)
- src/rq1_estimate.py implements the design entry of 2026-11-17. The fetch finished the same day: 2,300 of 2,300
  repositories cached, 217 unavailable, 672 changed during the mining window. No estimate had been computed when
  this entry was written.
- Clarifications the design left open, fixed here before the first run:
  - Root skill file: the path pattern .<agent>/skills/<folder>/SKILL.md with SKILL.md in that exact case, the
    same pattern as snapshot_coverage.py and window_check.py, so the 200- and 2,300-repository figures compare.
  - "Present throughout the window" means the same path exists in the tree at both ends (content may differ), as in
    window_check.py. A repository with no commit before the window opened has nothing present throughout.
  - A missing file is an identical copy when its blob SHA equals any file_sha the dataset holds for the
    repository, root-directory or not, as in window_check.py.
  - Coverage measures use repositories with at least one file present throughout; RQ1 measures use every
    available repository in the domain, including ones whose dataset version has no root skill file.
  - Products: the directory sets of pilot/collide/probes.py (Run 5), reported as estimated numbers of P2
    repositories, point estimates only.
- Outputs: data/private/rq1/per_repo.csv (names repositories, not committed) and data/private/rq1/estimates.csv
  (aggregate).

RQ1 and coverage on the 2,300-repository sample: result (2026-11-18, src/rq1_estimate.py, first and only run)
- Available 2,083 of 2,300 (unavailable 31 / 40 / 81 / 65 in not-P2 / P2 one name / P2 one directory with two or
  more names / P2 two or more directories, 9 to 11% in every stratum). 672 changed during the mining window;
  2 truncated trees (no estimate moves by more than 0.001 without them).
- Coverage, files present throughout the window. P2: file coverage 0.542 (95% CI 0.512 to 0.575), repositories
  complete 0.499 (0.473 to 0.527), identical copies 0.070 of missing files (0.052 to 0.093). P1: 0.626 (0.540 to
  0.677), complete 0.463 (0.438 to 0.488), identical copies 0.101 (0.040 to 0.202). The P1 file figure is
  dominated by a few very large repositories outside P2: the five largest carry 44% of the weighted files (one has
  9,174 files present throughout), hence its wide, asymmetric interval. By stratum, unweighted: not-P2 0.667,
  P2 one name 0.469, P2 one directory 0.589, P2 two or more directories 0.486. The 200-repository figure
  (0.606, 0.529 to 0.688, over P1-weighted cells) agrees with the P1 figure.
- RQ1 over P2, tree / dataset / tree minus dataset (95% CI of the difference):
  two or more agent directories 0.147 / 0.094 / +0.053 (+0.039 to +0.067);
  a mirrored name 0.110 / 0.070 / +0.040 (+0.029 to +0.052);
  of those, a diverged name 0.381 / 0.323 / +0.058 (+0.004 to +0.118);
  mirrored names that are diverged 0.235 / 0.247 / -0.012 (-0.059 to +0.033).
  P3 in the same direction (+0.040, +0.030, +0.078, -0.001).
- Reading: the dataset understates how common mirroring is by about a third, slightly understates the share of
  mirroring repositories with a diverged copy (more mirrored names are visible per repository in the tree, so more
  chances to diverge), and estimates the per-name divergence rate without detectable bias. This corrects the
  expectation in the byte-exact entry of 2026-11-02 that the dataset's divergence share is biased upward; that
  expectation rested on the dedup explanation withdrawn on 2026-11-04.
- "P2 without bulk" equals P2 by construction: the bulk flag requires a skill count above the fence, and the fence
  is a P2 exclusion, so no P2 repository is flagged (50 flagged repositories in the sample, all outside P2). The
  sensitivity is reported within P1 instead, if at all.
- Files: data/private/rq1/per_repo.csv (not committed), data/private/rq1/estimates.csv.

Correction (2026-11-18) to the result entry of the same date: the unavailable share per stratum is 8 to 10%
(31 of 300, 40 of 400, 81 of 800, 65 of 800 = 10.3, 10.0, 10.1, 8.1%), not "9 to 11% in every stratum". No estimate
is affected.

Decision (2026-11-28): RQ2 is not run for the course presentation (Dec 3) or the course paper (Dec 9). Both report
the RQ2 instrument and its calibration (kappa 0.61 on 180 pairs) and state that a prevalence estimate needs skill
lists rebuilt from git trees. Whether RQ2 is added before the MSR submission is decided with the advisor after Dec 9.

Validation agreement script (2026-11-28; written and tested on synthetic labels before the real label files were
compared; coder B had finished, coder A had not started)
- src/validation_agreement.py implements the validation amendments of 2026-11-02 and 2026-11-17. Definitions fixed
  here, before the first run:
  - Kappa: Cohen's kappa over the three labels (project, collection, other), with a 95% bootstrap interval
    (2,000 resamples of repositories, seed 20261008), for all 200, for repositories whose material carries a DeepL
    translation and those whose material does not (data/private/validation/material_languages.csv), and for sids 51
    to 200.
  - The rule as used in the working set excludes a repository when its predicted class is collection or
    undetermined (rules a-Gao, a-extension, b and c). The fallback rule is collection only (Gao keywords and the
    fence). Precision and recall are reported for both rules and both classes, weighted by the sampling weights,
    plus the share labelled collection per predicted class and band, unweighted. Repositories labelled other are
    left out of precision and recall and counted.
  - Reference labels: the coders' label where they agree; where they disagree, a label settled together after both
    files exist, recorded in labelling/validation-200/resolved.csv. Before resolution the script also reports
    agreed labels only and each coder separately, as bounds.
  - The pre-registered decision uses the full rule's collection precision against the resolved reference labels:
    below 0.80, the headline P2 falls back to the Gao keywords and the fence.

Validation result and fallback (2026-11-30)
- First run of src/validation_agreement.py on both coders' files (coder B finished 2026-11-28, coder A 2026-11-30),
  before any disagreement was settled. Coder B's file was saved as Windows-1252; read_coder now falls back to that
  encoding. Only the notes column held non-ASCII characters; no label is affected.
- Kappa over the three labels: all 200, 0.64 (0.52 to 0.75), raw agreement 0.85; translated material (24), 0.83
  (0.00 to 1.00); English material (176), 0.62 (0.49 to 0.74); sids 51 to 200, 0.61 (0.47 to 0.74). 30
  disagreements (coder A / coder B): project/collection 16, collection/project 6, project/other 6,
  other/collection 2.
- Full P2 rule against agreed labels only (n = 161; 9 labelled other, left out): collection precision 0.18, recall
  0.24; project precision 0.92, recall 0.89. Against coder A alone, collection 0.18 / 0.25; coder B alone,
  0.27 / 0.28.
- Pre-registered decision (Validation, and amendment of 2026-11-02): collection precision is below 0.80, so the
  headline P2 falls back to rules (a)-Gao and (b). The full-rule P2 is reported as the attempted refinement.
- Correction to the script entry of 2026-11-28, made before any disagreement is settled and before any fallback
  estimate is computed: the script's fallback excluded the predicted class "collection", which the amendment of
  2026-11-02 defines as Gao keyword, skills affix or over the fence. The skills affix is part of our extension of
  rule (a), so the pre-registered fallback is the Gao keywords and the fence only, as in the working-set column
  p2_gao_only. The first run's fallback row (collection precision 0.18, recall 0.19; project 0.91 / 0.90) was
  therefore Gao, affix and fence. The script now computes the fallback as kw_gao or over_fence, and rejects
  resolved.csv if a label is not project, collection or other.
- Disagreements are settled by the two coders together from the material, with both labels and both notes visible
  and the rule's predictions hidden (data/private/validation/disagreements.csv, not committed). The settled labels
  go to labelling/validation-200/resolved.csv, and the reported precision and recall use them.
- RQ1 under the fallback: src/rq1_estimate.py gains the domain "P2 fallback", p2_gao_only from
  data/interim/working_set.parquet joined to the RQ1 sample on repo. Repositories it adds to P2 (extension keyword,
  skills affix or language-null rule only) lie in the not_p2 stratum and carry that stratum's weight. Measures,
  seed, replicates and intervals are unchanged. The paper's headline P2 figures become this domain's, with the
  full-rule P2 reported beside them. P3 is not rebuilt and remains a check on the full-rule P2.

Validation and fallback results (2026-11-30, after the entry above)
- Resolved labels (labelling/validation-200/resolved.csv, 30 disagreements settled together; 12 repositories
  labelled other, left out): full rule, collection precision 0.22, recall 0.27, project precision 0.91, recall
  0.88; fallback (Gao keywords and fence), collection 0.18 / 0.17, project 0.90 / 0.90. The decision stands. Before
  resolution, settling every disagreement in the rule's favour would have given the full rule a collection precision
  of 0.31, so the decision did not depend on resolution.
- src/rq1_estimate.py with the P2 fallback domain (108,845 repositories; the 3,663 it adds are 74 draws in the
  not_p2 stratum). Full-rule P2 estimates reproduce the entry of 2026-11-18 exactly. P2 fallback (tree / dataset /
  difference, 95% intervals): two or more agent directories 0.143 / 0.092 / +0.052 (+0.039 to +0.065); a mirrored
  name 0.107 / 0.068 / +0.039 (+0.028 to +0.051); of those, a diverged name 0.383 / 0.321 / +0.062 (+0.008 to
  +0.121); mirrored names that are diverged 0.235 / 0.246 / -0.011 (-0.058 to +0.034); 1,880 repositories, 633 and
  557 with a mirrored name. Coverage: file coverage 0.543 (0.513 to 0.575), complete 0.501 (0.475 to 0.528),
  missing files that are identical copies 0.069 (0.051 to 0.091); 1,806 repositories with files present throughout.
  Every P2 estimate lies within 0.4 points of the full-rule P2. The five repositories carrying 44% of P1's weighted
  files are outside both P2 populations.
- The paper's P2 figures now use the fallback domain (abstract, introduction, Section III-B, Section IV, Table II).

Size test: design (2026-11-30, before any file size is computed)
- Question (audit of 2026-11-28, major issue 1): are the root skill files the dataset lacks concentrated at byte
  sizes where the 1,000-result cap of code search binds? Until this test is run the paper says the loss is
  "consistent with" the cap.
- Stage 1, dataset profile (src/size_test.py profile): for every row of the Hugging Face artifacts export, the byte
  size of its file_sha's content (UTF-8 length; exact when content_sha_ok = 1, since the git blob SHA then verifies
  the bytes), and per byte size the number of occurrences. Outputs data/interim/size_profile.csv (aggregate) and
  data/interim/sha_size.parquet. Descriptive. The mechanism predicts that occurrences per size stop rising at a
  ceiling near 1,000 over the sizes where the search had to be split to one byte.
- Stage 2, cut-offs: after viewing the stage-1 profile, and before any sampled file's size is joined to whether the
  dataset holds it, each byte size is classed "at the cap" or "below the cap" by its number of dataset occurrences.
  The cut-offs are written here then.
- Stage 3, sizes in the sample (src/size_test.py fetch; needs GITHUB_TOKEN): for each available repository of the RQ1
  sample, the tree at its cached snapshot commit, with blob sizes (one REST call per repository), kept as root skill
  file path -> size in data/private/rq1/sizes/. Check: for files the dataset holds, the tree size equals the size
  from stage 1 (the share that match is reported).
- Stage 4, test (src/size_test.py analyze): root skill files present throughout the window, as in the RQ1 coverage
  measure, in P1 and in the P2 fallback; repository weights as in src/rq1_estimate.py; the share of files the
  dataset lacks at sizes at the cap and below the cap, each with a 95% percentile interval from 2,000 bootstrap
  replicates within strata (seed 20261008), and the difference. Reading fixed now: the cap is supported as the main
  cause if the share missing below the cap is less than half the share at the cap and the difference's interval
  excludes zero; if the two shares are similar, the cap is not the main cause and the paper says so.

Size test: stage 1 result and stage 2 cut-offs (2026-11-30; written after the profile was viewed and before any
sampled file's size is joined to whether the dataset holds it)
- Profile (src/size_test.py profile, outputs in data/interim/): 3,797,117 occurrences and 1,877,981 distinct
  contents; every occurrence has a size, verified by its blob SHA for 3,763,086; no content has two sizes; 54,887
  distinct byte sizes. The mining_runs table lists seven runs of the query filename:SKILL.md, four of them "closed
  retroactively: process crashed before finishing".
- Occurrences per byte size are mostly far below 1,000: the median over each 250-byte window between 1 and 12,000
  bytes lies between about 100 and 400. Only 53 sizes hold 900 or more (1.4% of occurrences), 38 of them between
  3,001 and 3,260 bytes, where the median is 737 against about 375 on either side. Six sizes exceed 1,000, each made
  of a few heavily copied contents (at most 249). The window 3,501 to 3,750 bytes holds unusually few (median 75,
  against 375 and 217 in the neighbouring windows).
- Reading of the profile, before the test: one-byte buckets at the cap are confined to a narrow band near 3.0 to
  3.3 KB. Elsewhere the dataset holds well under 1,000 files per byte, so even if half the files are missing, most
  one-byte buckets held fewer than 1,000 in July. If files are missing at all sizes, the loss cannot come mainly
  from one-byte buckets; wider ranges cut off at 1,000 because total_count was too low to trigger a split, and the
  crashed runs, remain possible explanations that this test cannot separate.
- Cut-offs: a size is "at the cap" with 900 or more dataset occurrences, "below the cap" with fewer than 500, and
  "between" otherwise (683 sizes, reported apart). The reading fixed in the design entry stands.
- Exploratory, chosen after viewing the profile and fixed now: the share missing by byte band, 1 to 999,
  1,000 to 2,999, 3,000 to 3,299 (the band at the cap), 3,300 to 4,999 (contains the thin window), 5,000 to 9,999,
  and 10,000 or more. Reported as exploratory.
- src/size_test.py: AT_CAP = 900, BELOW_CAP = 500, BANDS as above; sha_size is written as eight parquet parts in
  data/interim/sha_size/. Tested on synthetic data (true missing shares 0.8 at the cap and 0.1 below; recovered
  0.77 and 0.09; one planted size mismatch found) before the real run.

Size test: amendment (2026-11-30, after the fetch and before analyze is run)
- The fetch read 2,066 of the 2,083 available repositories; 17 returned 404 (deleted or made private since their
  trees were cached on 2026-11-17). Their files have no size, so they are left out of the size test, and analyze
  reports how many repositories and files that removes. Weights are not recomputed; the 17 are about 0.8% of the
  available sample.

Size test: result (2026-11-30)
- src/size_test.py analyze: 39,614 root skill files present throughout, in 1,985 repositories; the 17 repositories
  gone since 2026-11-17 (270 such files) are left out. Sizes from the new trees equal the dataset's for all 23,447
  held files compared.
- Share of files the dataset lacks, weighted, 95% intervals:
    P2 fallback: at the cap (216 files) 0.776 (0.689 to 0.855); between (2,750) 0.644 (0.597 to 0.691); below the
    cap (14,931) 0.423 (0.390 to 0.453); at minus below +0.354 (+0.262 to +0.435).
    P1: at the cap (444) 0.582 (0.528 to 0.662); between (5,218) 0.550 (0.493 to 0.621); below the cap (33,952)
    0.348 (0.292 to 0.439); at minus below +0.235 (+0.138 to +0.297).
- Reading fixed in the design: the cap is supported as the main cause only if the share missing below the cap is
  less than half the share at the cap and the difference's interval excludes zero. The interval excludes zero, but
  0.423 is more than half of 0.776 (0.388), and in P1 0.348 is more than half of 0.582 (0.291). Verdict: files at
  crowded sizes are missing more often, so the cap contributes, but it is not the main cause. In the sample, most
  files the dataset lacks lie at sizes below the cap.
- Exploratory bands, P2 fallback: 1 to 999 bytes 0.448; 1,000 to 2,999 0.393; 3,000 to 3,299 0.565; 3,300 to 4,999
  0.588; 5,000 to 9,999 0.416; 10,000 and over 0.454. Files of 10 KB or more, at sizes where the dataset holds about
  100 files per byte, are missing as often as small files.
- Consequence for the paper, as the design requires: the cause is stated as partly the cap, with the rest
  unexplained; untested candidates are size ranges cut off at 1,000 because total_count was too low to trigger a
  split, and the four crashed mining runs. The coverage estimates and the repair do not depend on the cause.

Drift check: design (2026-11-30, before any skill content is fetched)
- Question: how much of the divergence measured in RQ1 (23.5% of mirrored names in project repositories, from the
  trees) is formatting, and how much would make two agents act differently? The paper calls a different blob SHA an
  upper bound on meaningful change; this check measures how far above it is.
- Population: every diverged mirrored name (same folder name, lower-cased, in two or more root agent directories
  of one repository, with two or more distinct blob SHAs) in the tree version of the RQ1 sample, in the P2 fallback
  domain: 881 names in 1,880 repositories, holding 1,626 distinct blobs (counted from the cached trees; no content
  read). Weights are the repository weights of src/rq1_estimate.py.
- Stage 1, fetch (src/drift_check.py fetch; needs GITHUB_TOKEN): each distinct blob through the REST blobs endpoint,
  one call per blob, kept in data/private/drift/blobs/ (not committed). Blobs that cannot be fetched are counted and
  their names reported as unavailable.
- Stage 2, automatic classes (src/drift_check.py classify), for each name, comparing every distinct copy with the
  copy in the alphabetically first agent directory and keeping the most severe result:
    1 line endings or trailing whitespace: equal after CRLF and CR become LF, a leading byte-order mark is dropped,
      trailing whitespace is removed from each line and trailing blank lines from the end;
    2 whitespace or wrapping: equal after every run of whitespace becomes one space;
    3 front matter only: the bodies (text after a closing --- of a leading YAML block) are equal after step 2;
    4 body differs: anything else.
  Reported: the weighted share of diverged names in each class, with 95% intervals from 2,000 bootstrap replicates
  within strata (seed 20261008), and the implied share of mirrored names whose copies differ in class 3 or 4.
- Stage 3, human labels (src/drift_check.py sample): 60 names drawn by simple random sampling (seed 20261008) from
  the names in class 4. Material for each: the name, the two agent directories compared (the alphabetically first
  two with distinct SHAs), and a unified diff of the two files. Material quotes skill text and stays out of git
  (labelling/drift-60/material/). Two coders label each name independently, from the material only:
    substantive: following one copy instead of the other would make the agent do something different (a step,
      command, rule, condition, scope or example that changes what is done is added, removed or changed);
    adapted: the same steps rewritten for a different agent or location (tool names, product names, paths,
      invocation syntax);
    cosmetic: the same meaning (wording, typos, formatting, order with no effect, links, metadata).
  A pair with differences of several kinds takes the most serious label (substantive, then adapted, then
  cosmetic). Disagreements are settled together afterwards in resolved.csv, as for the validation.
- Stage 4 (src/drift_check.py agreement): Cohen's kappa with a bootstrap interval; the weighted share of each label
  among class-4 names (repository weights, bootstrap over sampled names); and the share of all diverged names that
  are substantive, as the class-4 share times the substantive share, with an interval from the product of
  independent bootstrap replicates. Descriptive; no threshold.

Drift check: automatic result (2026-11-30)
- src/drift_check.py fetch: 1,610 of 1,626 blobs; 16 returned 404 (repositories deleted or made private since
  2026-11-17), which leaves out 8 of the 881 diverged names.
- classify, 873 names (unweighted: class 1, 15; class 2, 23; class 3, 60; class 4, 775). Weighted share of diverged
  names, 95% intervals: line endings or trailing whitespace 0.014 (0.003 to 0.031); whitespace or wrapping 0.021
  (0.002 to 0.048); front matter only 0.081 (0.033 to 0.141); body differs 0.884 (0.822 to 0.939).
- Of mirrored names in project repositories, 0.206 (0.169 to 0.248) have copies whose bodies differ, against 0.235
  with any difference in blob SHA (entry of 2026-11-30, P2 fallback). Formatting and front matter account for about
  3 points of the 23.5.
- sample: 60 names drawn from the 775 in class 4; material in labelling/drift-60/material/ (not committed), blank
  sheet labelling/drift-60/sheet.csv. Labelling has not started.

Drift check: amendment (2026-12-01, before any pair is labelled), from the lessons of the validation's first round
- Translation: in 4 of the 60 pairs (04, 32, 42, 51) more than 5% of the letters in changed lines are not Latin
  (Hangul, CJK, Japanese kana). src/drift_check.py translate appends a DeepL EN-US translation of the lines only in
  the first copy and of the lines only in the second, below the diff, for every pair over that 5% mark, as the
  validation material did. Coders read both and translate nothing themselves.
- Guide, version 2 (labelling/drift-60/README.md): ordered decision steps, a tie-breaker (run both copies on the same
  request in the same repository; would the commands run, files written or answer given differ in anything but
  names and paths?), and rules for diffs over 100 changed lines (12 pairs, 2 cut at 400) and for diffs of 5 lines or
  fewer (10 pairs). The labels and their definitions are unchanged.
- Calibration: src/drift_check.py practice draws 5 further class-4 names, outside the 60 (seed 20261009), with
  material in labelling/drift-60/material/practice/. Both coders label them together before labelling the 60. The
  guide may be changed after calibration and before the 60 are labelled; any change is logged here. Practice labels
  are not used in any estimate.

Dataset scope and July bucket sizes: design (2026-12-03)
- Two descriptive counts from the dataset alone, for the limitations and the cause section. No sample, no weights,
  no threshold. Both were first seen in an exploratory check on 2026-12-02 that was not logged; this entry fixes
  their definitions before src/dataset_scope.py computes them for the paper.
- Scope: among all GitSkills repositories, the number (and share of the 282,200) with no dataset row, valid or not,
  whose path matches .<agent>/skills/<folder>/SKILL.md at the repository root, and the number (and share of the
  3,797,117) of rows they hold. P1 is drawn only from repositories with such a path, so these repositories lie
  outside every estimate in the paper.
- July bucket sizes: from data/interim/size_profile.csv (size test, stage 1), the byte sizes whose dataset
  occurrences exceed 1,000, the largest count among them, and the sum of occurrences above 1,000. The dataset is a
  lower bound on what was on GitHub, so each such size held more files in July than one query can return.
- The 2026-12-02 check also split the sampled trees by where SKILL.md files sit (root agent directory, deeper
  layouts, plugin-style folders). It changes no conclusion (the dataset holds files outside root agent directories
  at similar or lower rates) and is not reported.

Dataset scope and July bucket sizes: result (2026-12-03, src/dataset_scope.py)
- 154,393 of 282,200 repositories (54.7%) have no root skill path; they hold 2,499,156 of 3,797,117 rows (65.8%).
- Six sizes hold more than 1,000 dataset occurrences: 4,440 bytes (1,622), 7,068 (1,607), 3,913 (1,545),
  4,201 (1,542), 3,366 (1,355) and 18,676 (1,124); 2,795 occurrences lie above 1,000 at those sizes.

Replication package: results export and pinned dataset revision (2026-12-06)
- src/export_results.py copies the aggregate outputs behind the paper's figures into results/ (committed), reruns
  the steps that only print (drift classes, validation agreement, calibration agreement, dataset scope) and saves
  their output, drops largest_repo from thresholds.json, and fails if any file in results/ matches a repository
  name in the dataset. First run: every figure in results/ matches the entries above; name check passed.
- src/body_scan.py and src/size_test.py now download Hugging Face revision ebab17454a7c (2026-09-11) instead of
  main. It is the revision every earlier download used: the dataset's data files have not changed since
  2026-08-10, and the two later commits edit only its README.

Validation labels published without notes (2026-12-06)
- So that the validation figures can be reproduced from the repository, labelling/validation-200/labels-a.csv and
  labels-b.csv hold each coder's sid and label only, written from coder-a.csv and coder-b.csv through read_coder
  (labels trimmed and lower-cased; the coders' files are unchanged and stay private because their notes can name
  repositories). labelling/validation-200/material_languages.csv is a copy of
  data/private/validation/material_languages.csv (sid and detected languages; no repository names).
- src/validation_agreement.py reads the coders' own files where they exist and the published labels otherwise.
  Check: run from a folder holding only the published files and the redrawn sample, its output is identical to
  results/validation_agreement.txt.

Clean-room run of the README (2026-12-06)
- A fresh clone of main (2330115) on a separate Linux machine, following README.md: setup, the quick check, steps 1, 2,
  5 and 10, and the RQ1 draw (step 3 with --draw-only); the GitHub API steps were not run. Results:
  - uv sync, 4 s; calibration agreement identical to results/calibration_agreement.txt.
  - Step 1, 13 min; step 5, 2.5 min; size_profile.csv identical to results/size_profile.csv.
  - Step 2: working_set.parquet holds the same populations and flags as ours (identical digests of P1, P2, both
    rules, P3, bulk, collection, keyword and fence columns), thresholds identical. Cluster ids differ (the partition
    is the same; ids are arbitrary). cascade.csv differed in one row: our committed copy was written on 2026-11-03
    by the version of the script before commit 2ed415a, whose bulk row counted within P2 (0); the current script
    counts within P1 (3,649 repositories, all over the fence). results/population_cascade.csv now holds the current
    script's output. No reported figure used the bulk row.
  - RQ1 draw: the same 2,300 repositories and strata (identical digest).
  - Validation draw (src/draw_validation_sample.py): different repositories. It samples working_set.parquet in row
    order, and DuckDB returns that file's rows in no fixed order. The original sample of 2026-11-03 stands; its sid,
    predicted class, band, weight and rule flags (no repository names) are now committed as
    labelling/validation-200/sample_flags.csv, and src/validation_agreement.py reads them, so the validation figures
    reproduce from the repository alone (checked: identical output).
  - Step 10: identical to results/dataset_scope.txt.
- README timings corrected from these runs.

Advisor review: tree completeness and symlink screen, quick versions: design (2026-12-15)
- Two checks asked for in review, from data already on disk (no new API calls). Descriptive; no threshold. Exact
  versions (a first-parent walk for the snapshot commit; file modes from the trees) need new API calls and get
  their own entry.
- Tree completeness: over the available sampled repositories (all, and P2 fallback), dataset rows, valid or not,
  whose path is a root skill path, counted by whether the path is in the snapshot-end tree, only in the
  window-start tree, or in neither. Weighted share in neither. A dataset row cannot exist for a file that was never
  on the default branch, so rows in neither tree measure how far our trees fall short of what the search saw
  (wrong snapshot commit, truncated tree) plus files added and removed inside the window.
- Symlink screen: git stores a symlink as a blob holding its target path, and the tree fetch kept no file modes. A
  blob is a symlink candidate when it is one line of at most 255 bytes with no spaces that contains "/" or ends in
  ".md". (a) Among the 1,610 drift blobs: candidates, the diverged names with a candidate copy, and their automatic
  classes. (b) Among all root skill files present throughout (sizes from data/private/rq1/sizes): files of at most
  255 bytes, by whether the dataset holds them, as an upper bound on symlinks in the coverage denominator, since no
  content is on disk for those.

Advisor review: tree completeness and symlink screen, quick versions: result (2026-12-15)
- Tree completeness: of 25,230 dataset rows with a root skill path in the 2,083 available repositories, 25,098 are
  in the snapshot-end tree, 69 only in the window-start tree and 63 in neither (10 repositories; one holds 38).
  Weighted share in neither: 0.23% (P2 fallback: 23 of 9,784 rows in 8 repositories, 0.18%).
- Symlink screen (a): 6 of the 1,610 drift blobs are candidates, each a relative path of the form
  ../../../.<agent>/skills/<folder>/SKILL.md. They touch 6 of the 881 diverged names (weighted 1.4%), all in
  class 4 (body differs); no name has only candidate copies. Share of mirrored names diverged: 0.235 as reported,
  0.233 with those 6 names removed from numerator and denominator.
- Symlink screen (b): files of at most 255 bytes are 523 of 17,897 root skill files present throughout in P2
  fallback (weighted 1.7%; 154 held, 369 missing). Coverage over the files with a recorded size is 0.542; without
  those small files, 0.546. An upper bound: most files this small need not be symlinks.
- Not covered: a symlinked directory (for example .agents/skills pointing at .claude/skills) appears in a tree as
  one blob with no SKILL.md paths beneath it, so such mirrors are counted neither by us nor by the dataset.

Advisor review: snapshot commit, first-parent check: design (2026-12-15, before the script is run)
- Concern: src/rq1_tree_sample.py takes the first result of commits?until=<window end>, which is the newest commit
  by date among the ancestors of today's default-branch head. A commit made on a side branch before the window end
  and merged afterwards would be picked although it was not on the default branch at the snapshot.
- Check (src/snapshot_commit_check.py), every sampled repository with a cached snapshot commit: list the commits
  reachable from today's head with a date after the window end (commits?since=, up to 20 pages of 100), then walk
  first parents from the head until the first commit not in that list, i.e. dated at or before the window end.
  That commit is the first-parent snapshot. Where it differs from the cached commit, fetch its tree and compare the
  root skill files (path and blob SHA) with the cached tree.
- Report: repositories checked, gone, over the page limit (undetermined), same commit, different commit with the
  same root skill files, different commit with different root skill files; weighted shares for P2 fallback. If the
  last share is not negligible, coverage and RQ1 are recomputed with the first-parent trees.
- Cannot detect: history rewritten by force-push since July, and a default branch that was renamed or switched.

Repair: validation on the cached trees: design (2026-12-15)
- The repair (src/repair.py): for a repository, the tree at the snapshot commit gives every path whose file name is
  SKILL.md in any letter case, with its blob SHA; each is a row (repository, path, file_sha). A row the dataset lacks
  is added; a row whose SHA the dataset holds anywhere needs no download; a new SHA is downloaded once.
- Validation, offline, on the 2,083 available sampled repositories (snapshot-end trees; all paths, not only root
  agent directories): (1) of the dataset's rows for them, the share the repair reproduces by path, and by path and
  SHA; (2) rows the repair adds, split into SHA already in the dataset (any repository) and new SHA, and the number
  of distinct new SHAs, which is the number of blob downloads; (3) API calls: two per repository (commit, tree),
  plus one per distinct new SHA; trees the API truncated are counted and not expanded; (4) weighted calls per
  repository in P1, for a cost estimate that includes downloads. Descriptive; no threshold.
- Fields the repair cannot rebuild from a tree are listed from the dataset's schema, not computed.

Repair: validation on the cached trees: result (2026-12-15, src/repair.py validate)
- 2,083 repositories; 2 trees truncated by the API (not expanded).
- All sampled: the dataset holds 30,033 rows for them; the repair reproduces 29,827 by path (99.3%) and 29,408 by
  path and SHA (97.9%; the rest changed between the search and the window end, or are the rows outside our trees
  noted on 2026-12-15). It adds 21,675 rows; 17,892 (82.5%) carry a SHA the dataset already holds, and the others
  need 3,257 blob downloads. Weighted per repository in P1: 8.39 rows added, 1.44 downloads, 3.44 calls including
  the two for commit and tree; 60.2% of repositories need no download.
- P2 fallback (1,880): 12,729 dataset rows, 98.8% reproduced by path, 96.6% by path and SHA; 12,447 rows added,
  79.5% with a known SHA, 2,117 downloads; per repository 4.35 rows, 0.99 downloads, 2.99 calls; 64.0% need none.
- The earlier cost of two calls per repository left out the downloads. At 3.44 calls, the 120,926 P1 repositories
  take about 416,000 calls; the sample says nothing about repositories outside P1.

Advisor review: additions from existing outputs, and the symlink exclusion: design (2026-12-16)
- src/review_additions.py, P2 fallback unless stated; weights, strata and bootstrap (2,000 replicates, seed
  20261008) as in src/rq1_estimate.py. Nothing here changes a rule already applied.
- Cap criterion as a ratio: share missing below the cap over share missing at the cap (classes as fixed on
  2026-11-30), with a percentile interval from the same replicates. The criterion set in advance was a ratio under
  one half for "main cause".
- Per-product mirroring (tree version): for each product's directory set (PRODUCTS in src/rq1_estimate.py), the
  share of project repositories with a skill name in two or more of the directories that product reads, and the
  share of those with a diverged name. Products that read one directory cannot have one and are not listed.
- Symlink exclusion: the 6 candidate blobs of the screen of 2026-12-15 are removed from the trees and from the
  dataset rows (by SHA) of the sampled repositories, and the four RQ1 measures (tree, dataset, difference) and the
  drift classes are recomputed. Reported beside the published figures.
- Frame by agent directory: among P1, the number of repositories with a valid skill under each root agent
  directory (data/interim/skills.parquet), top ten and the count of distinct directories.

Advisor review: additions from existing outputs, and the symlink exclusion: result (2026-12-16, src/review_additions.py)
- Cap criterion: ratio of share missing below the cap to share missing at it, 0.545 (0.484 to 0.623); 7.7% of
  replicates fall under one half.
- Mirroring inside one product's directories, P2 fallback, tree: Copilot / VS Code 6.3% of repositories (5.5 to
  7.3), of which 27.2% diverged (20.9 to 34.3); Cursor 7.6% (6.6 to 8.6), 32.2% (25.6 to 39.4); OpenCode 6.2%
  (5.3 to 7.1), 30.4% (24.0 to 38.3); Gemini CLI 0.2% (0.1 to 0.3), 33.3% (12.5 to 57.1).
- Symlink candidates removed (6 blobs): two or more agent directories 14.2% tree, 9.2% dataset, +5.1 (3.8 to 6.4);
  a mirrored name 10.6%, 6.8%, +3.8 (2.8 to 4.9); of those, a diverged name 37.5%, 31.9%, +5.6 (0.5 to 11.3);
  mirrored names diverged 23.3%, 24.5%, -1.2 (-5.8 to 3.3). Every figure is within 0.8 points of the published one.
  Drift classes over 867 names: line endings 1.4%, whitespace 2.1% (formatting only 3.5%, 1.1 to 6.8), front
  matter only 8.2% (3.3 to 14.3), body differs 88.2% (82.0 to 93.9); 20.4% of mirrored names (16.6 to 24.6)
  differ in body.
- Frame by root agent directory, P1: 803 distinct directories; .claude 57,521 repositories, .agents 36,838,
  .github 12,918, .cursor 7,125, .codex 5,195, .agent 4,618, .opencode 3,855, .gemini 1,535, .trae 951, .pi 836.

Drift check: guide version 3 (2026-12-16, after the practice pairs, before any of the 60 is labelled)
- Coder B's questions on the five practice pairs showed three gaps. Rules added to labelling/drift-60/README.md;
  labels and definitions unchanged; neither coder had labelled any of the 60 (coder A's sheet was blank).
  1. Invocation syntax: the same skill or command name with a different prefix or wrapper is adapted. Coders need
     not know agent conventions; they may read an agent's official documentation (never the repository or a file a
     copy points to) and note "docs".
  2. Steps replaced by a pointer to a skill, command or file the material does not show: substantive, noted
     "delegated", as for a stub against full instructions. Equivalence of the target is not assumed and not looked up.
  3. A pointer in both copies to the same thing under each agent's own name or path: adapted.
  4. Added after reading the five practice pairs against the guide (the 60 were not read): both copies handing a
     side case elsewhere, one by name and one by description, is adapted; the agent named or addressed differently
     is adapted; steps that differ because the agents' features differ are substantive whatever the reason; front
     matter counts (quoting cosmetic, a description that changes when the skill loads substantive, licence and
     metadata cosmetic, permission fields substantive); there is no "unsure" label.
- The agreement step will also report the substantive share with "delegated" pairs set aside, as a sensitivity.

Advisor review: snapshot commit, first-parent check: result (2026-12-17, src/snapshot_commit_check.py report)
- 2,083 repositories: same commit 1,888 (weighted 92.2% of those checked); different commit with the same root
  skill files 93 (4.6%); different commit with different root skill files 26 (1.35%); undetermined 41 (1.9%; more
  than 2,000 commits since the window end, or a root commit after it); gone since our run 35.
- P2 fallback (1,880): same 1,704 (92.2%); different commit, same files 85 (4.6%); different files 24 (1.4%);
  undetermined 36 (1.8%); gone 31.
- Sensitivity, design (before computing): the estimates of src/rq1_estimate.py recomputed (a) without the 26
  repositories whose root skill files differ and (b) also without the 41 undetermined ones, with stratum weights
  recomputed over the repositories kept. Reported beside the published figures. Refetching the first-parent trees
  for the 26 would give corrected rather than restricted estimates and is left as an option.
- Sensitivity, result (src/snapshot_commit_sensitivity.py; P2 fallback; 1,000 replicates): file coverage 54.3%
  published, 54.4% without the 26, 53.8% also without the 41 undetermined; repositories complete 50.1, 50.3, 49.9;
  a mirrored name (tree) 10.7, 10.8, 10.8; mirrored names diverged (tree) 23.5, 23.6, 22.7, (dataset) 24.6, 24.4,
  23.8; tree minus dataset for a mirrored name +3.9 in all three. No estimate moves by more than 0.8 points and
  every interval overlaps the published one almost entirely.

Snapshot commit: refetch of the first-parent trees: design (2026-12-17, before the fetch)
- For the 26 repositories whose first-parent snapshot has different root skill files, src/snapshot_commit_check.py
  refetch reads the tree at the first-parent commit and, where that commit is dated inside the mining window, the
  tree at the first-parent commit before the window opened (same walk, cutoff 2026-07-09T17:26Z). Output in
  data/private/rq1/trees_first_parent/, in the format of trees/. Nothing in trees/ is changed.
- Use: if corrected estimates are wanted, src/rq1_estimate.py is rerun with these 26 trees in place of the cached
  ones; the published estimates stand until then. The 93 repositories with a different commit and the same root
  skill files need no refetch for RQ1; their coverage could differ only through the window-start tree.
- Refetch result (2026-12-17): 25 of the 26 trees fetched. One repository has more than 2,000 commits since the
  window opened, so its window-start commit is undetermined; it keeps its cached tree in the corrected run below.
- Corrected estimates, design (before computing): src/snapshot_commit_corrected.py rebuilds the per-repository
  table with the 25 first-parent trees in place of the cached ones, everything else as in src/rq1_estimate.py
  (2,000 replicates, seed 20261008), and prints P2 fallback estimates beside the published ones. It writes nothing
  to data/private/rq1/, so the published per_repo.csv and estimates.csv are unchanged.
- Corrected estimates, result (src/snapshot_commit_corrected.py, P2 fallback, 25 trees swapped; published in
  brackets): file coverage 54.4% (54.3); repositories complete 50.5 (50.1); two or more agent directories, tree
  14.5 (14.3); a mirrored name, tree 10.8 (10.7); of those, a diverged name 38.7 (38.3); mirrored names diverged,
  tree 24.0 (23.5); dataset figures unchanged; tree minus dataset: mirrored name +3.9 (+3.9), mirrored names
  diverged -0.6 (-1.1; interval -5.3 to 4.0). No estimate moves by more than 0.5 points and no conclusion changes.

Per-product mirroring with the symlink candidates removed (2026-12-17; the measure of 2026-12-16 on the trees of
the symlink exclusion): Cursor 7.4% of project repositories (6.5 to 8.5), of which 31.1% diverged (25.0 to 38.4);
Copilot / VS Code 6.2% (5.4 to 7.1), 25.8% (19.9 to 32.9); OpenCode 6.1% (5.2 to 7.0), 29.1% (22.8 to 36.3);
Gemini CLI 0.2%. These are the figures in the paper.

Advisor review: held against missing files: design (2026-12-17, before computing)
- src/held_vs_missing.py. Population: root skill files present throughout with a recorded size, P2 fallback (the
  files of the size test). For each property, the weighted share missing with a bootstrap interval (replicates and
  seed as before). Descriptive; no threshold; properties fixed here:
  1. agent directory: .claude, .agents, .github, .cursor, .codex, other;
  2. whether the skill name is mirrored in the tree (two or more agent directories);
  3. whether the file's content (blob SHA) is held by the dataset under a different repository;
  4. repository activity, as a stand-in for file age, which the trees do not give: date of the snapshot commit,
     in four classes: inside the mining window; up to 30 days before it opened; 31 to 90 days; more than 90 days.
- Content-based properties (front-matter validity, name mismatch, language) are not computed: the content of a
  missing file is known only when its SHA is held elsewhere, which would bias the comparison.
- Result (src/held_vs_missing.py; 17,897 files, P2 fallback; share missing, 95% interval):
  agent directory: .claude 36.7% (32.6 to 40.7), .agents 54.6% (50.3 to 58.8), .github 41.4% (32.5 to 51.6),
  .cursor 30.4% (21.3 to 40.5), .codex 44.4% (32.7 to 56.1), other 55.2% (47.0 to 62.5);
  name mirrored: yes 57.2% (51.3 to 62.6), no 42.4% (38.6 to 45.9);
  content held by the dataset under another repository: yes 64.5% (60.8 to 68.0), no 23.6% (21.4 to 25.8);
  snapshot commit: inside the window 43.0%, up to 30 days before 47.3%, 31 to 90 days 47.6%, more than 90 days
  45.2% (intervals overlap; no trend with recency).
- Follow-up, design (before computing): the content split is the largest difference and is tied to file size, since
  copies of one content share a size. Two further figures: (a) among missing files, the weighted share whose
  content the dataset holds under another repository; (b) the content split within sizes below the cap (fewer than
  500 dataset files at the size), to see whether it holds where single-size crowding cannot act.
- Follow-up result: of missing files, 76.4% (72.8 to 79.6) carry content the dataset holds under another
  repository, against 35.5% (32.4 to 38.6) of held files. Below the cap the split persists: 60.1% missing (55.9 to
  64.2) where the content is held elsewhere, 24.0% (21.7 to 26.4) where it is not.
- Cap test, attributable share: design (before computing). Reviewers of the draft noted that a ratio of rates does
  not say how much of the loss sits at crowded sizes. Added to src/held_vs_missing.py: the weighted share of all
  missing files (P2 fallback) that lie at sizes with 900 or more dataset files, and at sizes with 500 or more.
- Attributable share, result: 1.9% of missing files (1.4 to 2.5) lie at sizes with 900 or more dataset files, and
  21.7% (19.1 to 24.5) at sizes with 500 or more.

Advisor question: are the missing files recorded in artifact_siblings? Design (2026-12-17, before computing)
- Question: the dataset groups files by content hash. If copies were kept only as sibling records, part of the
  measured loss would be deduplication by design. What the dataset card says (read at the pinned revision):
  artifact_siblings (7,264,865 rows) holds "scripts and reference files stored alongside a representative skill",
  keyed by repository and the skill's path (artifact_path), with entry_name, entry_type (file or dir), entry_size
  and entry_sha; and under Deduplication, "all copies remain in the dataset with their own repository, path, and
  location class". So by the card a copy is an artifacts row, not a sibling. Both statements are tested here.
- src/siblings_check.py fetch: reads from the pinned revision the columns repo_full_name, artifact_path,
  entry_name, entry_type, entry_size, entry_sha of all 45 parts of artifact_siblings, keeps the rows of the sampled
  repositories, and writes them to data/private/rq1/siblings/ (git-ignored; rows name repositories).
- src/siblings_check.py report: population and weights as in src/held_vs_missing.py (root skill files present
  throughout with a recorded size, P2 fallback; 2,000 replicates, seed 20261008). For missing files and, for
  comparison, held files, the weighted share that artifact_siblings records in the file's own repository, under
  three definitions fixed here:
  1. same path: a sibling entry of type file whose full path (folder of artifact_path joined with entry_name)
     equals the file's path;
  2. same content: a sibling entry in that repository whose entry_sha equals the file's blob SHA, at any path;
  3. inside a listed folder: the file's path lies under a sibling entry of type dir (in case folders are listed
     without their contents).
  Also the count of sampled repositories with any sibling row.
- Deduplication in the artifacts table, from the slim extract: rows, distinct file_sha, rows with dedup_primary = 0;
  and among the held files of the population whose content is held under another repository, the share with
  dedup_primary = 0. If copies are kept as rows, that share is well above zero.
- Reading, fixed before computing: if under any definition 5% or more of missing files are recorded as siblings,
  the paper says that part of the loss is deduplication by design and reports coverage with those files counted as
  held. Below 5%, the paper states the check and its figure in one sentence and the estimates stand.
- Result (src/siblings_check.py; 34,625 sibling rows in 867 of the 2,083 sampled repositories; 17,897 files, P2
  fallback, 8,641 missing and 9,256 held). Missing files recorded in artifact_siblings of their own repository:
  0.16% (0.02 to 0.37), 20 files, the same 20 under all three definitions; among missing files whose content the
  dataset holds under another repository, 0.12% (0.00 to 0.36), 17 of 7,045. Held files: 0.48% (0.13 to 0.95), 36
  files under any definition. Artifacts table: 3,797,117 rows, 1,877,981 distinct file_sha, 1,919,136 rows (50.5%)
  with dedup_primary = 0; of held files whose content is held under another repository, 74.9% (71.1 to 78.5) are
  rows with dedup_primary = 0. So the table keeps copies as rows, as its card says, and the sibling table holds
  the other files of a skill folder, not copies of skill files.
- Reading: far below the 5% line. The loss is not deduplication by design; the estimates stand and the paper
  states the check in one sentence.

Repeated content: wording after advisor review (2026-12-18)
- Read at the pinned revision for any statement on how the search handles identical files: the dataset card
  (Collection Methodology) describes partitioning by file size and grouping by content hash after discovery, and
  says nothing about identical files in search results; the only published script is scripts/export_to_parquet.py,
  which exports and does not mine. No source for a mechanism.
- The paper therefore reports the content split as an association. The abstract no longer says the loss "follows
  content", and the Results paragraph names the candidate mechanisms as untested hypotheses.

Drift check: agreement, first run and the "delegated" sensitivity (2026-12-21)
- First run of src/drift_check.py agreement with both coders' sheets complete (60 labels each, no resolved.csv):
  Cohen's kappa 0.87 (0.74 to 0.97), raw agreement 0.93, four disagreements (sids 5, 10, 24, 31). The shares
  printed at this point use agreed labels only and are not the reported figures.
- "Delegated" sensitivity, rule fixed here before it is computed (the guide of 2026-12-16 promised the figure but
  not the rule for sheets that differ): a pair is delegated when either coder's notes contain the word
  "delegated" (union; 10 pairs on the first run, 7 noted by both). Two figures are added to the agreement step,
  with the same weights and bootstrap as the label shares:
  (a) set aside: the substantive share among pairs that are not delegated;
  (b) lower bound: the substantive share with delegated pairs kept in the denominator and counted as not
      substantive.
  The reported estimate stays the share over all 60 with disagreements resolved; (a) and (b) go in the paper only
  as a one-clause sensitivity.
- Disagreements are settled by the two coders together in labelling/drift-60/resolved.csv (sid, label), without
  changing either coder's sheet.
- Result with disagreements resolved (labelling/drift-60/resolved.csv: sid 5 adapted, 10 substantive, 24
  substantive, 31 adapted; n = 60; weighted, 95% interval): substantive 56.9% (39.2 to 74.2), adapted 40.6% (23.3 to
  58.2), cosmetic 2.6% (0.0 to 6.9). Cohen's kappa 0.87 (0.74 to 0.97), raw agreement 0.93. Share of diverged names
  that are substantive 50.3% (34.3 to 66.3); share of mirrored names substantively diverged 11.7% (7.7 to 16.4).
  Delegated sensitivity (10 of 60 pairs): set aside 50.4% (31.0 to 70.4); lower bound 43.9% (26.3 to 62.3).
  These are the figures in the paper.

Cold reads before submission (2026-12-21): is P2 selected on the outcome? Design (2026-12-22, before computing)
- Concern raised in a cold read of the draft: the fallback P2 drops repositories over the Tukey fence (more than 11
  distinct skill names), and the name count comes from the dataset. A repository with many skills of which the
  dataset holds few stays in P2, one the dataset holds fully is dropped, so P2 coverage could be pushed down.
- Check, src/p2_tree_fence.py (prints; writes nothing): rebuild the fence flag from the tree. Tree name count: the
  number of distinct folder names (lower case) holding a file named exactly SKILL.md anywhere in the snapshot tree.
  This stands in for the dataset's count of distinct front-matter names of valid skills; validity cannot be read
  from a tree, so the tree count is an upper bound on that count. The Gao keyword flag is unchanged (it uses the
  repository's name and description, not its files). Two variants, both fixed here:
  (a) the published fence (11) applied to the tree count;
  (b) the fence recomputed as Q3 + 1.5 IQR of the tree count over P1, from the weighted sample.
  For each: sampled repositories that change side, and file coverage and the share of repositories complete with
  the usual weights and bootstrap (2,000 replicates, seed 20261008), beside the published P2 figures.
- Reading, fixed before computing: if coverage under (a) and (b) is within 3 points of the published 54.3%, the
  paper keeps P2 and says so in one clause. If it differs by more, the paper reports the tree-based figure beside
  the published one.
- Result (src/p2_tree_fence.py). Tree name count over P1, weighted: Q1 1, Q3 10, fence 23.5 (dataset count: fence
  11). The tree count exceeds the dataset count in 1,413 of 2,083 sampled repositories.
  published P2: 1,880 sampled; file coverage 54.3% (51.3 to 57.5); repositories complete 50.1% (47.5 to 52.8).
  (a) tree count, fence 11: 1,548 sampled (333 leave P2, 1 joins); coverage 69.0% (66.7 to 71.4); complete 55.7%
      (52.8 to 58.6).
  (b) tree count, fence 23.5: 1,827 sampled (107 leave, 54 join); coverage 64.2% (61.8 to 66.5); complete 50.4%
      (47.7 to 53.1).
- Reading: both variants differ from 54.3% by more than 3 points, so the concern holds. The published P2 keeps
  repositories with many skills only where the dataset holds few of them, which lowers its file coverage. The share
  of repositories complete is stable (50.1, 55.7, 50.4). P1 (62.6%, 54.0 to 67.7) has no such selection. The
  headline figure, title and abstract must change; decision pending with the co-authors.
- Follow-up, design (before computing): to see which other findings depend on the domain, the same measures on
  P1 and on domain (b), beside published P2: (1) share missing by whether the content is held under another
  repository, and the share of missing files with such content (src/held_vs_missing.py measures); (2) share of
  missing files at sizes with 900 or more and 500 or more dataset files; (3) share of repositories with a mirrored
  name, tree and dataset, and of mirrored names diverged, tree and dataset. Printed by src/p2_tree_fence.py follow.
- Follow-up result (src/p2_tree_fence.py follow; published P2 | P1 | domain (b)):
  missing where content is held under another repository: 64.5% | 40.8% (32.6 to 56.7) | 53.2% (49.7 to 56.8);
  missing where it is not: 23.6% | 27.2% (22.9 to 33.0) | 20.5% (18.9 to 22.1);
  of missing files, content held elsewhere: 76.4% | 82.3% (77.7 to 85.5) | 69.8% (66.1 to 73.1);
  of missing files, at sizes with 900 or more dataset files: 1.9% | 1.7% | 2.4%; with 500 or more: 21.7% | 19.7% |
  23.5%;
  repositories with a mirrored name, tree against dataset: 10.7 against 6.8 | 11.3 against 7.7 | 10.5 against 7.0;
  mirrored names diverged, tree against dataset: 23.5 against 24.6 | 17.5 against 21.9 | 23.5 against 28.3
  (symlink candidates not removed in this run, so tree figures differ from the paper's by 0.1).
- Reading: the direction of every secondary finding holds on all three domains (repeated content is missed more
  often, crowded sizes hold few of the missing files, mirroring is undercounted by about a third, divergence is
  similar within its intervals). The level of file coverage does not: it is the published P2 figure that is low.

P2 selection: verification before any change to the paper (2026-12-22, design before computing)
- The result above would change the headline, so it is checked from independent directions before it is used.
  No thresholds; diagnostics only, printed by src/p2_tree_fence.py verify:
  1. What the tree record holds: confirm that "blobs" lists every SKILL.md path, not root files only, and count
     truncated trees, where the tree name count is an undercount.
  2. Coverage by true size, with no fence at all: repositories without a Gao keyword, binned by tree name count
     (1, 2 to 5, 6 to 11, 12 to 23, 24 to 50, over 50); in each bin, coverage for all, for those inside published
     P2 and for those outside it, with sampled counts and files. If P2 is selected on the outcome, coverage inside
     P2 falls far below coverage outside it within the same size bin, and only in the bins above the fence.
  3. The same binning by root skill names in the tree (per_repo tree_names), a second size measure that does not
     use files outside root agent directories.
  4. Decomposition: the repositories that leave and join P2 under variant (b): their files present throughout,
     their weighted share of P2's files, and their coverage.
  5. The earlier explanation of the gap between P1 (62.6%) and P2 (54.3%), "five very large repositories": P1
     coverage with the five largest weighted file counts removed, and the coverage of those five.
  6. A definition of "project" that does not use any count: the coders' labels on the 200-repository validation
     sample, where coverage was measured (data/private/validation/window_coverage.csv), if the files allow it.
- Verification result (src/p2_tree_fence.py verify).
  1. "blobs" holds every SKILL.md path (non-root paths present); 2 of 2,083 trees are truncated.
  2. Coverage by tree name count, repositories without a Gao keyword: 1 name 94.4%; 2 to 5, 69.7%; 6 to 11, 64.4%;
     12 to 23, 54.9% (inside published P2 43.5%, outside 82.4%); 24 to 50, 56.9% (29.8%, 67.6%); over 50, 62.7%
     (27.2%, 65.8%). Up to 11 names every repository is in P2. Above the fence, coverage inside P2 is far below
     coverage outside it in the same size bin, as the selection predicts; over all repositories of a size, coverage
     is roughly flat (55 to 64%) from 6 names up.
  3. The same pattern with root skill names as the size measure (12 to 23: 42.4% inside, 82.3% outside; 24 to 50:
     22.2%, 67.2%; over 50: 30.2%, 65.8%).
  4. Under variant (b), the 107 sampled repositories that leave P2 carry 23.2% of P2's weighted files at 28.2%
     coverage (20.7 to 36.6); those that stay, 62.1% (59.6 to 64.6); the 54 that join, 82.4%.
     0.768 x 62.1 + 0.232 x 28.2 = 54.2, the published figure.
  5. P1 62.6% (54.0 to 67.7); without the five repositories with the most weighted files (none in P2; the largest
     has 9,174 files, 73.6% held) 58.4% (55.4 to 61.5); outside P2 66.8% (54.1 to 72.5).
  6. Validation sample, coders' labels (agreed, else resolved; simple bootstrap, approximate): labelled project,
     59.1% (50.2 to 68.3; 139 repositories); of those, inside published P2 52.9% (42.3 to 65.3), outside 65.1%;
     labelled collection 71.6% (64.0 to 78.4; 36 repositories).
- Reading: the selection is mechanical, not a sampling fluctuation: a repository with more names in its tree than
  the fence can be in P2 only if the dataset holds few of them. Every population that does not select on the
  dataset's count gives 58 to 64% (P1 62.6, P1 without five 58.4, variant (b) 64.2, hand-labelled projects 59.1);
  variant (a) gives 69.0 but applies a fence fitted to one count to another. The published 54.3% is a correct
  estimate for the population its rule defines and is not an estimate for project repositories. Its bias is of
  the order of 5 to 10 points. The hand-labelled interval (50.2 to 68.3) still contains 54.3.

Why files are missing: sources read again, and a new lead (2026-12-22)
- Dataset release: the Hugging Face repository was squashed on 2026-12-20 for v1.1 (one repository removed at its
  owner's request: 1 row in repos, 340 in artifacts, 347 in artifact_siblings). The revision this study pinned
  (ebab1745...) no longer resolves; it corresponds to v1.0 (Zenodo 10.5281/zenodo.21875637). The removed repository
  is not among the 2,300 sampled, the 200 of the validation sample, or the working set. Counts in this log are v1.0.
- Dataset paper and card on discovery: one query, filename:SKILL.md, through code search, partitioned by file
  size, "splitting any range with more than 1,000 results until every range could be retrieved completely";
  total_count "proved unreliable" (about 349,000 reported against 3.8M retrieved). Neither says what signal decided
  a split, what was done at a one-byte range over 1,000, or how timeouts were handled. Each stage "checkpoints
  progress and resumes after interruptions".
- GitHub documentation (REST search): at most 1,000 results per search; results in best-match order, the only
  other sort (indexed) is closing down; a query that exceeds the time limit returns the matches found so far with
  incomplete_results = true; a query searches at most 4,000 repositories that match its filters; code search
  covers default branches, files under 384 KB, repositories under 500,000 files with activity in the last year,
  and forks only with more stars than the parent. Nothing is documented about identical files.
- mining_runs (7 rows, all with query filename:SKILL.md): run 1, 2026-07-09 17:26 to 18:04, discovered 11,796;
  run 2, 07-09 18:07 to 07-12 06:54, 1,328,473; run 5, 07-14 18:04 to 07-20 05:23, 1,657,948; runs 3, 4, 6 and 7
  "closed retroactively: process crashed before finishing", discovered 0. The three recorded counts sum to
  2,998,217, which is 798,900 short of the 3,797,117 rows. Run 2 finished without a crash and still left at least
  1.66M files for run 5 to find, so one finished pass did not retrieve every range completely.
- New lead: artifacts has a discovered_at timestamp per row, which this study had not used. It should show which
  run found each row, the order in which sizes were searched and, from bursts of rows, the size range and row
  count of single queries.
- Step 1, exploratory, dataset side only (no use of which sampled files are missing): src/discovery_trace.py fetch
  reads repo_full_name, path, file_sha and discovered_at for all artifact parts (from v1.1, the only revision now
  served; 340 rows fewer) into data/private/discovered/; src/discovery_trace.py explore joins sizes
  (data/interim/sha_size) and prints rows per run by timestamp, the size-against-time pattern, and the
  distribution of rows per burst. Tests on the sampled files are specified after this step and before they are run.
- Step 1 result (dataset side). discovered_at is a run-level stamp: every row carries the start time of the run
  that first found it (run 7 has a second stamp, 22:08 on 07-20). Rows first found by each run, with their sizes:
  run 1, 9,703 rows, 3 to 59 bytes; run 2, 1,152,811, 3 to 3,509; run 3 (crashed), 544,879, 3,055 to 7,167 (all but
  3 rows at or below 5,801); run 4 (crashed), 277,963, 5,802 to 6,994; run 5, 1,632,606, 5,118 to 356,567 (all but
  5 rows at or above 6,995); run 6 (crashed), 5,669, 4 to 150; run 7 (crashed), 168,817 at 5,168 to 7,133, then
  4,329 at six sizes (3,366, 3,913, 4,201, 4,440, 7,068, 18,676), the six sizes that hold over 1,000 rows.
  So the search was one ascending walk over file sizes, resumed after each stop, and some sizes were walked twice.
  No run has more than 1,000 rows at any size except run 7 at 3,366 bytes (1,218).
- Every second walk over a size range found rows the first had not: 4 to 150 bytes, 25,820 rows from runs 1 and 2
  and 5,669 more from run 6 (22% more); 3,055 to 3,509, 146,220 from run 2 and 92,789 more from run 3 (63% more);
  5,168 to 5,801, about 69,600 from run 3 and 120,737 more from run 7; 5,802 to 6,994, 277,963 from run 4 and
  43,036 more from run 7 (15% more); 6,995 to 7,133, about 43,000 from run 5 and 5,662 more from run 7 (13% more).
  A walk over a size range therefore does not return every file of that size. Growth of GitHub over eleven days
  cannot account for additions of this order.
- Step 2, design, fixed before any sampled outcome is read by zone. If one walk misses files, sizes walked twice
  should lose fewer. src/discovery_trace.py sample, on the sampled root skill files present throughout with a
  recorded size (weights and bootstrap as before; P1, and published P2 beside it):
  (a) missing rate by zone: one walk 151 to 3,054; two walks 3,055 to 3,509; one walk 3,510 to 5,167 (without the
      three sizes run 7 searched again); two walks 5,168 to 5,801; two walks 5,802 to 6,994; two walks 6,995 to
      7,133; one walk 7,134 and above (without 18,676).
  (b) four contrasts across the boundaries, in bands of 455 bytes on each side so that file sizes are alike:
      2,600 to 3,054 against 3,055 to 3,509; 3,510 to 3,964 against 3,055 to 3,509; 4,713 to 5,167 against 5,168
      to 5,622; 7,134 to 7,588 against 6,679 to 7,133. Difference one walk minus two walks, bootstrap interval,
      and the four pooled (files of the one-walk bands against files of the two-walk bands).
  Reading: if the one-walk side is higher in all four contrasts and the pooled interval excludes zero, the number
  of walks over a size is a cause of missing files, and the paper says so. If not, the paper reports the
  dataset-side fact above and no more.
  (c) repeated content, dataset side: among rows of the two-walk zones, the share whose content is held under
      another repository, for rows found by the first walk and for rows added by the second. If repeated content is
      harder for a walk to return, the second walk's additions hold more of it.
- Step 2 result (src/discovery_trace.py sample; the six re-searched sizes left out).
  (a) Share missing by zone, P1 | published P2: one walk 151 to 3,054, 43.3% | 40.9%; two walks 3,055 to 3,509,
      49.4% | 56.7%; one walk 3,510 to 5,167, 51.5% | 58.0%; two walks 5,168 to 5,801, 31.7% | 41.4%; two walks
      5,802 to 6,994, 27.9% | 38.5%; two walks 6,995 to 7,133, 25.8% | 33.0%; one walk 7,134 and above, 29.7% | 44.4%.
  (b) Contrasts, one walk minus two walks, P1: +2.9 points (-15.0 to +13.4); +18.9 (+13.4 to +23.2); +14.3 (+8.0
      to +18.9); +2.7 (-1.5 to +8.1); pooled +13.8 (+5.2 to +19.9). Published P2: -12.4 (-19.8 to -4.7); +16.7 (+9.8
      to +23.8); +13.3 (+5.7 to +20.8); +5.7 (-2.0 to +13.3); pooled +7.8 (+3.4 to +12.4).
  (c) Share of rows with content held under another repository, first walk | second walk's additions: 3,055 to
      3,509, 59.8% | 46.6%; 5,168 to 5,801, 51.3% | 52.9%; 5,802 to 6,994, 53.8% | 56.4%; 6,995 to 7,133, 58.0% |
      73.8%.
- Reading, by the rule fixed above. P1: the one-walk side is higher in all four contrasts and the pooled interval
  excludes zero, so on P1 the rule is met; two of the four contrasts are small with intervals that include zero.
  Published P2: the first contrast goes the other way, so the rule is not met there. The honest summary is partial
  support: files at sizes walked twice are missing less often in three of four comparisons, by 13 to 19 points
  where the difference is clear, and a second walk does not remove the loss (26 to 49% are still missing after
  two). (c) gives no consistent sign that repeated content is what a single walk fails to return.
- Step 3, design (before computing): the reviewers' cross-tabulation. src/discovery_trace.py crosstab, sampled
  files as above, P1 and published P2: weighted share missing by the dataset's row count at the file's size
  (under 100, 100 to 299, 300 to 499, 500 to 899, 900 and over) crossed with the number of other repositories
  under which the dataset holds the file's content (0, 1 to 9, 10 to 99, 100 and over), with file counts. No
  threshold. The question is whether content held elsewhere is missed more at sizes with few rows, where the
  1,000-result limit on one size cannot act even if the true count is twice the dataset's.
- Step 3 result (src/discovery_trace.py crosstab; weighted share missing, P1 | published P2, by other repositories
  holding the content: 0; 1 to 9; 10 to 99; 100 and over):
  100 to 299 rows at the size: 17.8, 17.8, 52.8, 78.4 | 17.1, 29.1, 77.3, 92.6;
  300 to 499: 12.8, 14.4, 56.1, 76.1 | 12.8, 28.4, 79.4, 88.2;
  500 to 899: 16.6, 32.7, 63.4, 85.0 | 17.3, 31.4, 78.2, 92.3;
  900 and over: 30.2, 48.6, 46.1, 87.7 | 37.3, -, -, 93.6 (cells under 30 files not shown);
  under 100: 58.9, 27.0, 47.2, none | 51.8, 43.4, 69.3, none.
  Reading: at sizes with 100 to 899 dataset rows, content found in no other repository is missing 13 to 18% of the
  time whatever the crowding, and the rate rises steeply with the number of other repositories holding the
  content, to about 80 to 90% at 100 or more. Crowding matters only at 900 and over. Sizes with under 100 rows
  behave differently: content found nowhere else is missing more than half the time there.
- Step 4, design (before computing). Two follow-ups, src/discovery_trace.py within:
  (a) Within one byte size. A loss that acts on a size or a size range (a result limit, a range cut short, a
      crashed walk) cannot tell files of the same size apart. For sizes that have sampled files of both kinds,
      compare content held in 10 or more other repositories with content held in none: Mantel-Haenszel difference
      in share missing, stratified by exact size, sample weights, bootstrap over repositories. If the difference
      within a size is near zero, the content pattern is a size effect in disguise; if it stays large, the search
      treats copies of one content differently from other files of the same size.
  (b) Content held in no other repository, share missing by size band (under 1,500; 1,500 to 3,054; 3,055 to
      5,167; 5,168 to 7,133; 7,134 to 9,999; 10,000 to 19,999; 20,000 and over), to see where the loss of unique
      content sits.
- Step 4 result (src/discovery_trace.py within).
  (a) Within one byte size, P1: 1,793 sizes with sampled files of both kinds; copied content (10 or more other
      repositories) missing 62.5%, unique content 16.6%; Mantel-Haenszel difference +37.5 points (+29.6 to +50.6).
      Published P2: 614 sizes; 81.7% against 19.7%; +56.2 points (+50.0 to +62.7). The content pattern is not a
      size effect: files of the same byte size are returned or not according to how widely their content is copied.
  (b) Unique content, share missing by size, P1: under 1,500, 29.3%; 1,500 to 3,054, 26.3%; 3,055 to 5,167, 50.3%;
      5,168 to 7,133, 10.4%; 7,134 to 9,999, 9.0%; 10,000 to 19,999, 16.3%; 20,000 and over, 17.1%. Published P2:
      28.4, 22.0, 43.3, 10.2, 9.8, 11.5, 10.9. The loss of unique content follows the walk: highest where the run
      that crashed (run 3) walked alone, lowest where a second walk followed or run 5 walked.
- Dataset-side trace of the same thing: rows per 250 bytes of size run at about 95,000 to 100,000 from 1,250 to
  3,000 bytes, drop to 41,819 at 3,500 to 3,749 and 45,184 at 3,750 to 3,999, and recover to about 65,000 to
  75,000 from 4,000. Between 3,055 and 5,167 bytes, 201 sizes hold under a quarter of the local median, most of
  them in runs of exactly three consecutive sizes (3,400 to 3,402, 3,430 to 3,432, ...), as if three-byte queries
  had returned nothing and were not repeated.
- Attribution (P1 | published P2). Content in 10 or more other repositories: 40.0% | 35.6% of files, missing 58.7%
  | 81.4%, and 62.6% (54.2 to 72.4) | 63.3% (58.4 to 67.7) of all missing files. Content in 1 to 9 others: missing
  20.8% | 32.3%, 19.7% | 13.2% of missing files. Unique content: missing 27.2% | 23.6%, 17.7% | 23.6% of missing
  files; inside 3,055 to 5,167 it is missing 50.3% | 43.3%, outside 19.6% | 17.6%.
- Summary of causes as they now stand: (1) widely copied content, about 63% of the missing files, lost at the
  same byte size where unique files are kept: a property of what code search returns, mechanism undocumented;
  (2) the walk: one pass over a size misses files (second passes added 13 to 63%), and the sizes the crashed run
  walked alone lose half of even unique content; (3) the 1,000-result limit at single sizes, about 2% of missing
  files; (4) a floor of about 10% for unique content in the best-covered sizes, unexplained.
- Step 5, design: a live probe, src/search_probe.py, to be run with a token (not run yet). For eight byte sizes
  (four where one content has 200 or more dataset copies and the size holds 300 to 800 rows, four with 300 to 500
  rows and no content over 5 copies; chosen by seed 20261008), the query filename:SKILL.md size:N is paged to the
  end three times. Recorded: total_count, incomplete_results on any page, results returned, overlap between
  repeats, and the most results sharing one blob SHA. It describes code search in December 2026, not July; it can
  show whether identical queries return different or incomplete sets and whether copies of one blob are returned
  in full. No threshold; descriptive.
- Step 5, amendment before any query is run: no size with 300 to 500 rows has every content at 5 copies or
  fewer, so the second group is sizes whose largest content has 25 copies or fewer.

Why files are missing: predictions from the published design of the search engine (2026-12-22, before computing)
- Premise, from the second author's knowledge and consistent with GitHub's changelog of 2023-03-10 (sorting
  removed, separate rate limit): the REST code search endpoint is answered by the engine GitHub described in
  "The technology behind GitHub's new code search" (2023). That post says: a document is a blob; the index is
  sharded by Git blob SHA; a document carries the list of its locations (path, branch, repository); every query is
  sent to every shard; documents are ordered by score and iterators "only read far enough to fetch the requested
  number of results"; repositories are ingested as deltas against a similar repository, so that only "the blobs
  unique to that repository" are crawled.
- Predictions and tests, src/discovery_trace.py engine (no thresholds; each states what would count for it):
  1. Shards. If some shards answered late or not at all (the documented incomplete_results case), losses fall on
     whole ranges of blob SHA. Dataset side: distinct contents by the first two hex digits of file_sha should be
     uniform (SHA-1); a chi-square statistic far above 255, or digits with clearly fewer contents, counts for it.
     Repeated for the sizes 3,055 to 5,167 alone. Sample side: share missing by first hex digit of the blob SHA.
  2. Score order. If results are cut in score order, copies in better-ranked repositories are kept. Sample side,
     files whose content is held in 10 or more other repositories: share missing by the repository's stars (0, 1
     to 9, 10 to 99, 100 and over) and by its creation date (before 2026, January to March 2026, April 2026 on),
     from the dataset's repos table. A clear gradient counts for it.
  3. Deltas. If a repository is indexed only for the blobs it does not share, then inside one repository the
     shared files are the ones missing. Sample side: Mantel-Haenszel difference in share missing between content
     held in 10 or more other repositories and content held in none, stratified by repository (repositories that
     have both kinds). A large difference within repositories counts for it; near zero would mean the copying
     pattern is a property of repositories, not of files.
  4. Location lists. If an engine limit applies to the locations of one document, the number of dataset rows per
     content should show a ceiling. Dataset side: the largest row counts per content, and per content within one
     run.
- Result (src/discovery_trace.py engine).
  1. Shards: not supported. Distinct contents by two-digit SHA prefix are uniform: chi-square 280 on 255 degrees of
     freedom for all sizes, 305 for 3,055 to 5,167 bytes, 265 for 7,134 and above (smallest prefix 7,072 contents,
     largest 7,663, expected 7,336). Sample side, share missing by first hex digit: 26.8% for 0 and 34 to 43% for
     the others, with no pattern.
  2. Score order: mixed. Unique content is missing less in repositories with more stars (28.7% at 0 stars, 31.7% at
     1 to 9, 14.0% at 10 to 99, 5.9% at 100 and over) and more in newer repositories (16.1% created before 2026,
     24.7% January to March 2026, 35.6% April 2026 on). Copied content goes the other way with wide intervals
     (55.8, 67.2, 71.8, 81.7% by stars; 81.3, 57.0, 56.3% by creation date).
  3. Deltas: 443 repositories hold both kinds of file. Inside them copied content is missing 56.7% and unique
     content 45.5%; Mantel-Haenszel difference within a repository +10.7 points (-2.0 to +30.0). The interval
     includes zero, and unique content is missing far more in these repositories than in general (27%). So most of
     the copying pattern sits between repositories, not between files of one repository.
  4. Location lists: no ceiling short of the 1,000-result limit. The largest contents have 1,408, 1,252, 1,244
     rows; within one run 970, 885, 855.
- Follow-up to 3, design (before computing): if the loss is a property of repositories that hold copied content,
  the share of a repository's files that are copied should predict how much of the repository is missing,
  including its unique files. src/discovery_trace.py repos, P1: repositories grouped by the share of their root
  skill files whose content is held in 10 or more other repositories (none; under half; half or more but not all;
  all); for each group the number of repositories, the weighted share of files missing, the share of unique files
  missing, and the share of repositories with every file missing or every file held.
- Follow-up result (src/discovery_trace.py repos, P1), by the share of a repository's root skill files whose
  content is held in 10 or more other repositories:
  none (1,244 sampled, 71.5% of repositories): 19.5% of files missing (17.2 to 21.9); 61.8% of repositories complete;
  under half (253, 9.7%): 31.0% missing; unique files missing 41.4% (23.3 to 56.7); 4.5% complete;
  half or more but not all (352, 13.3%): 55.6% missing; unique files missing 56.0% (47.9 to 64.3); 1.8% complete;
  all (136, 5.6%): 60.0% missing (51.7 to 67.2); 28.8% complete; every file missing in 5.0%.
- Reading: the loss attaches to repositories. A unique file is missing 20% of the time in a repository with no
  widely copied content and 56% of the time in a repository where most files are widely copied. Together with
  prediction 3 this replaces "copies of one content are returned less often" by "repositories made largely of
  widely copied skills are returned less completely, all their files included". Repository size is a possible
  confounder (these repositories hold more files); coverage by size alone was flat from 6 names up (55 to 64%), so
  size does not account for a gap of 20% against 56%. Which engine behaviour does this is not established: shard
  loss is ruled out, a per-content limit is ruled out, and ordering by repository rank fits unique content (fewer
  losses with more stars and age) but not copied content.

Why files are missing: checks of the three-part account before it goes in the paper (2026-12-22, before computing)
- src/discovery_trace.py verify. Four checks, each stated with what would undo the claim it tests.
  V1. Second walks and growth. Claim: a second walk finds files the first walk missed. It would be undone if the
      added rows were new files. Dataset side, for each twice-walked zone: of the rows the second walk added, the
      share in repositories whose last push (repos.pushed_at) is before the first walk of that zone began, so that
      the file was already there; and the share in repositories created after the first walk began.
  V2. Walk effect without the copying confound. Files in repositories with no widely copied content only: share
      missing by walk zone (as in step 2). The claim holds if the crashed run's zone (3,510 to 5,167) is clearly
      highest and the twice-walked zones lowest.
  V3. Repository effect without its confounders. Unique files only (content in no other repository), so the
      file's own copying is fixed. Compare repositories where half or more of the files are widely copied with
      repositories where none are, stratified by walk zone (7), repository size (1 to 5, 6 to 11, 12 to 23, 24 or
      more root skill files) and creation period (before 2026, January to March 2026, April 2026 on):
      Mantel-Haenszel difference, sample weights, bootstrap over repositories. The claim would be undone by a
      difference near zero. The same stratification for creation period (April 2026 on against before 2026)
      within repositories with no copied content.
  V4. Repositories the dataset does not list. A repository enters the dataset only if at least one of its files
      was returned, so the frame hides repositories lost whole. For repositories unchanged in the window, by
      number of root skill files n = 1 to 6 and separately for repositories with no widely copied content: the
      observed share of files held, and the per-file miss rate q that solves E[held | at least one held] =
      n(1 - q)/(1 - q^n) (zero-truncated binomial, files independent). If q is similar across n = 2 to 6 the model
      is tenable and q estimates the share of one-skill repositories absent from the dataset. Files of one
      repository are positively correlated, which makes q an underestimate.
- Verification result (src/discovery_trace.py verify).
  V1. Holds. Of the rows a second walk added, the repository's last push precedes the first walk of that zone for
      67.2% (3,055 to 3,509), 64.3% (5,168 to 5,801), 53.2% (5,802 to 6,994) and 63.7% (6,995 to 7,133); the
      repository was created after the first walk began for 0.5%, 2.0%, 7.7% and 10.5%. Most additions are files
      that were already there when the first walk passed.
  V2. Partly as expected. Repositories with no widely copied content, share missing by zone: 151 to 3,054, 24.6%;
      3,055 to 3,509 (two walks), 29.7%; 3,510 to 5,167 (crashed run), 35.2%; 5,168 to 5,801, 13.4%; 5,802 to
      6,994, 6.7%; 6,995 to 7,133, 2.1%; 7,134 and above (one walk, run 5), 8.1%. The crashed run's zone is
      highest, but the twice-walked zone below it is not low and the once-walked zone above 7,134 is. What
      separates the zones is which runs searched them: sizes up to 5,167 bytes were searched by runs 2 and 3
      (July 9 to 13), larger sizes by runs 4, 5 and 7 (July 13 to 20). This reading was made after seeing the
      result, not before.
  V3. Holds. Unique files, stratified by walk zone, repository size and creation period: repositories half or more
      copied against none, crude 56.7% against 20.1%, within strata +27.1 points (+18.8 to +34.6). The creation
      period does not hold: April 2026 on against before 2026, within strata +1.1 points (-5.2 to +6.9). The
      "newer repositories lose more" pattern was confounded and is dropped.
  V4. Tenable. Implied per-file miss rate for repositories with 2 to 6 files: all, 0.24, 0.27, 0.26, 0.34, 0.30;
      no widely copied content, 0.17, 0.21, 0.17, 0.27, 0.23. No sampled repository of 2 to 6 files has every file
      missing, as the frame requires. By this model about one in five one-skill repositories with ordinary content
      is absent from the dataset altogether (more if files of one repository are lost together), which a repair
      from the trees of listed repositories cannot restore.
- Summary table following V2 and V3 (computed after seeing them; P1, re-searched sizes left out). Share missing,
  files up to 5,167 bytes | 5,168 bytes and above | difference:
  repositories with no widely copied content: 27.8% (25.0 to 30.7) | 8.3% (6.7 to 10.2) | +19.5 (+16.7 to +22.3);
  repositories half or more copied: 65.4% (56.3 to 74.2) | 48.5% (35.9 to 63.9) | +16.9 (+9.4 to +23.6);
  all files: 46.3% | 29.6% | +16.8 (+8.4 to +21.7). 46.8% of files are up to 5,167 bytes.
- Account as it stands after verification. Two things predict whether a file is missing, and each holds within
  levels of the other: (1) its size, by way of which mining runs searched that size (runs 2 and 3 below 5,168
  bytes, runs 4, 5 and 7 above); (2) whether its repository is made largely of widely copied skills. The
  1,000-result limit at single sizes adds about 2% of the missing files. Ruled out: deduplication into
  artifact_siblings, loss of index shards, a limit per content, repository age, file-size crowding as the source
  of the copying pattern. Not established: what in the search engine or the miner produces (1) and (2).
- Consequences for the repair: unchanged in method (trees of listed repositories). Two additions: the repaired
  rows are mostly copies of content the dataset already holds, which is why few downloads are needed; and the
  repair cannot reach repositories the search never returned, about one in five one-skill repositories by V4.

Two-factor table: robustness (2026-12-22, design before computing)
- src/discovery_trace.py robust. The table of share missing by file size (up to 5,167 bytes; 5,168 and above) and
  repository kind (no widely copied content; half or more widely copied) is recomputed on: P1; P1 without the five
  repositories with the most weighted files; published P2; the tree-based project subset (variant (b) of
  src/p2_tree_fence.py); and, on P1, with "widely copied" meaning content held in 2 or more, and in 100 or more,
  other repositories in place of 10 or more. The account stands if every version shows both differences with the
  same sign and intervals that exclude zero; any version that does not is reported.
- Result (src/discovery_trace.py robust). Share missing: none copied, small | large; half or more copied, small |
  large; then the size effect (none; half+) and the repository effect (small; large), in points:
  P1: 27.8 | 8.3; 65.4 | 48.5; size +19.5 (16.7 to 22.3), +16.9 (9.4 to 23.6); repository +37.6 (28.3 to 46.9), +40.2
  (27.4 to 55.5).
  P1 without the five largest: 27.8 | 8.3; 72.2 | 61.0; size +19.5, +11.3 (5.9 to 16.4); repository +44.5 (39.1 to
  49.9), +52.7 (46.3 to 58.9).
  Published P2: 29.1 | 10.1; 78.8 | 72.2; size +19.0 (15.3 to 22.7), +6.6 (2.2 to 11.0); repository +49.7, +62.1.
  Tree-based project subset: 25.6 | 9.4; 71.0 | 62.5; size +16.3 (13.4 to 19.2), +8.6 (2.8 to 14.5); repository
  +45.4, +53.1.
  P1, copied in 2 or more: 25.0 | 6.2; 53.5 | 34.2; size +18.8, +19.3; repository +28.5 (21.6 to 41.3), +28.0 (18.1
  to 48.2). P1, copied in 100 or more: 37.8 | 23.3; 75.4 | 61.8; size +14.5, +13.6 (2.9 to 22.3); repository +37.6,
  +38.5.
- Reading: both differences have the same sign in all six versions and every interval excludes zero. The size
  effect is smaller inside repositories of copied content (7 to 17 points) than outside (16 to 20). The account
  stands.
- Step 5, addition before any query is run: a range check. Two three-byte size ranges are chosen by the same seed:
  one whose three sizes hold 1,200 to 2,400 dataset rows together (so a single query for the range should pass
  the 1,000-result limit) and one holding 300 to 600 (so it should not). For each, the range query
  filename:SKILL.md size:A..B and the three single-size queries are paged to the end once. Recorded: results
  returned by the range and by the three sizes together, how many of the sizes' results the range lacks, and the
  median stars (from the dataset's repos table, where listed) of results the range kept and dropped. If the
  capped range lacks results the single sizes return, a range that is not split loses files; if the dropped
  results sit in repositories with fewer stars, the cut follows repository rank.

Independent review of the account (2026-12-22): the analysis it asked for, design before computing
- A reviewer who saw only this log and the code objected that repository rank (stars) was never put in the strata,
  that file-weighted rates lean on a few large repositories, and that the 5,167-byte cut was picked from six
  boundaries after the fact. src/discovery_trace.py rank, P1, re-searched sizes left out:
  R1. V3 again with stars added: unique files, repositories half or more copied against none, stratified by walk
      zone, repository size and stars (0; 1 to 9; 10 or more). The repository effect stands if the difference stays
      well above zero; it becomes a rank effect if it falls to near zero.
  R2. Stars themselves: unique files in repositories with no copied content, 10 or more stars against 0, stratified
      by walk zone and repository size.
  R3. Repository-averaged two-factor table: each repository's share of missing files among its small and among
      its large files, averaged over repositories with their weights, beside the file-weighted table.
  R4. Every boundary: in repositories with no copied content, the difference in share missing between each zone
      and the next, with intervals. The 5,168 cut is singled out only if its break is clearly the largest.
- Forks are not a stratum: the frame holds non-fork repositories only.
- Result (src/discovery_trace.py rank).
  R1. Stands. Unique files, repositories half or more copied against none: +27.8 points within zone and repository
      size (+19.9 to +35.8); +25.0 with stars added (+17.0 to +33.1).
  R2. Stars matter on their own. Unique files in repositories with no copied content, 10 or more stars against
      none: 9.8% against 23.6%; within zone and repository size -10.2 points (-14.1 to -6.4). Repository rank is a
      third factor, smaller than the other two.
  R3. Averaged over repositories, share missing up to 5,167 bytes | 5,168 and above: no copied content 21.1% | 6.0%,
      difference +15.2 (+12.7 to +17.6); half or more copied 67.7% | 57.3%, +10.4 (+4.3 to +16.8). Repository effect
      +46.5 (+41.6 to +51.4) among small files and +51.3 (+46.2 to +55.9) among large. Both effects hold when every
      repository counts once.
  R4. Each zone against the next, repositories with no copied content: -5.1 (-11.3 to +1.1); -5.5 (-10.9 to +0.2);
      +21.8 at 5,168 bytes (+17.3 to +26.4); +6.7 (+2.5 to +10.7); +4.6 (-1.1 to +9.2); -6.0 (-9.7 to -0.9). The
      break at 5,168 bytes is the largest by a factor of three.
- Corrections to earlier wording, from the same review: second walks added 13 to 63% where the first walk had
  finished, and 173% at 5,168 to 5,801, where the first walk was the run that crashed; "a per-content limit is ruled
  out" is too strong (the largest counts within one run, 970, 885 and 855, sit just under the 1,000-result limit) and
  becomes "no limit below the 1,000-result limit was found"; shard loss is excluded only in its persistent form
  (chi-square 305 on 255 degrees of freedom in 3,055 to 5,167 is about p = 0.02); the "which runs" reading of the
  size break is a reading, since run and size do not vary independently; content counted as unique may include
  copies whose other copies were all missed, which biases copied-against-unique differences toward zero and
  inflates the losses attributed to unique content.

Independent code audit (2026-12-22): outcome and corrections to this log
- A second reviewer, given the three new scripts and this log, found no error in the estimators (weighted ratios,
  bootstrap, Mantel-Haenszel differences, zone and size bins, run assignment from the stamps) and listed the
  following, all acted on here.
- src/search_probe.py, fixed before its first run: a refused query (HTTP 422, 401, or a 403 that is not a rate
  limit) now stops the run and is not saved as an empty result; rate limits wait for the time GitHub gives; server
  errors and timeouts are retried; a query is paged until an empty page, since a short page is not proof of the
  end; files are written whole or not at all; results at the 1,000 limit are flagged in the report.
- Figures in this log that no committed command printed are now printed by src/discovery_trace.py extras
  (attribution, the "all files" row, the size histogram, run 7's stamps). They reproduce as logged.
- What the stamp means is not documented: discovered_at may be the run that first found a row or the run that
  last found it. mining_runs counts more than the stamps for the three runs with a count (11,796 against 9,703;
  1,328,473 against 1,152,811; 1,657,948 against 1,632,606), which either reading could explain. The claim is
  therefore restated in a form true under both: a row carries one stamp, so where two runs walked the same
  sizes, the smaller of the two stamp counts is a floor on the rows that one of the walks did not return. Shares
  of rows carrying the less common stamp (re-searched sizes left out): 4 to 150 bytes, 18.0% (25,820 and 5,669);
  3,055 to 3,509, 38.8% (146,220 and 92,652); 5,168 to 5,801, 32.4% (57,819 and 120,737); 5,802 to 6,994, 13.4%
  (277,963 and 43,036); 6,995 to 7,133, 12.9% (34,005 and 5,044). "The second walk added N%" is withdrawn in favour
  of these, and V1 is read as: in each range, most rows with the later stamp sit in repositories not pushed since
  before the earlier walk, so the difference between the walks is not new files.
- Earlier figures for these ranges mixed range limits (5,118 or 5,168; 7,133 or 7,167) and included a re-searched
  size; the list above replaces them.
- The low sizes between 3,055 and 5,167 bytes: 201 sizes, in 60 single sizes, 20 pairs, 26 runs of three, one of
  five and three of six. "Most in runs of exactly three" was wrong: 96 of the 201 sizes are in runs of three or
  six. No inference about the width of the queries is drawn.
- Statements corrected: "up to 11 names every repository is in P2" holds for all but one sampled repository (one
  has a dataset count above 11 and a tree count of 11 or less, so the tree count is not an upper bound in every
  case); "the size effect is smaller inside repositories of copied content" holds in five of the six versions,
  not at the threshold of 2 or more (19.3 against 18.8); the chi-square of 305 for 3,055 to 5,167 bytes is about
  p = 0.02 and is described as "no sign of persistent shard loss", not "uniform".
- V4: the truncation condition is "any SKILL.md of the repository returned", while n counts root skill files with
  a recorded size. Repositories with other skill files are listed more easily than the model assumes, which
  overstates q; correlated losses understate it. The two biases are of unknown balance, so the "one in five" is
  not used as an estimate; the paper says only that coverage is conditional on a repository being listed.
- Noted, not changed: the five largest repositories are chosen by weighted files present throughout in
  p2_tree_fence.py and by weighted files with a recorded size in robust; the share of copied files per repository
  is computed with the six re-searched sizes in repos and without them elsewhere; a repository with no creation
  date falls in "before 2026" (1 of the 2,083 sampled repositories lack one, 1 lack a star count, and the repos
  table has 0 duplicated names); the stratification of
  V3 has eight zone levels because sizes under 151 bytes form their own.

Reproduction and first probe query (2026-12-22, second author's machine, uv environment)
- scripts/dec22_checks.sh reran steps 1 to 12 (src/p2_tree_fence.py, both modes; src/discovery_trace.py explore,
  sample, crosstab, within, engine, repos, verify, robust, rank, extras). Every figure printed equals the figure
  logged above.
- The probe stopped at its second query, as built: the endpoint refused size:2945 with HTTP 422,
  "ERROR_TYPE_QUERY_PARSING_FATAL unable to parse query". A bare size is not accepted; the range form is. Changed
  before any single-size query ran: single sizes are sent as size:N..N. The report also prints distinct results
  beside results returned.
- The one query that ran, filename:SKILL.md size:2945..2947 at 17:17 UTC: total_count 2,604 on every page,
  incomplete_results false on every page, ten pages of 100 results, and 886 distinct repository and path pairs
  among the 1,000 results. So 114 of the 1,000 results of one paged query repeat an earlier result (the most
  repeated blob appears 55 times across repositories, which is not the repetition meant here: the count is of
  identical repository and path). A query cut at the limit therefore returns fewer than 1,000 distinct files, and
  the files that the repeats displaced are not returned at all. This describes December 2026.

Live probe: result (2026-12-22, 17:17 to 18:03 UTC; src/search_probe.py run and report; 31 queries)
- Identical queries return identical results in identical order. Each of the eight sizes was paged three times,
  about ten minutes apart; the result lists are equal position by position (one size lost one result between
  repeats). No page of any query had incomplete_results set. Nothing here supports results that vary from one
  query to the next, at least in December 2026.
- A paged result list repeats files. Within one query the same repository and path comes back on a later page,
  one to four pages on, identically in every repeat: 2,226 bytes, 1,000 results, 753 distinct; 2,947 bytes, 1,000
  results, 725 distinct; 1,587 bytes, 1,000 and 890; 2,596 bytes, 1,000 and 976; the range 2,945 to 2,947, 1,000 and
  886. Two queries under the limit also repeat: 2,807 bytes, 903 results, 867 distinct; 2,945 bytes, 904 and 864.
  Nine of the fifteen distinct queries have no repeats. Where a list is cut at 1,000 the repeats take the place of
  other files, so a query at the limit yields 725 to 976 distinct files, not 1,000.
- total_count is lower on the first request for a query than afterwards, in 12 of the 15 distinct queries (for
  example 336 then 463; 663 then 726; 777 then 903). For three sizes it starts under 1,000 and ends over it: 2,596
  bytes, 982 then 1,051; 1,587 bytes, 994 then 1,072; 2,947 bytes, 890 then 1,021. A miner that splits a range when
  the first total_count exceeds 1,000 would leave these three unsplit and receive a cut list. This matches the
  dataset authors' remark that total_count "proved unreliable".
- Copies of one content are returned. At 22,624 bytes 431 of the 463 results carry one blob SHA (the dataset has
  452 copies of its largest content at that size); at 2,226 bytes 254 (dataset 269); at 2,596 bytes 238 (240); at
  1,587 bytes 237 (228). The search today does not collapse copies of a content into one result, so the loss of
  widely copied content measured for July is not explained by anything the probe shows.
- Range check. The range 2,945 to 2,947 returned 886 distinct files; its three sizes queried one by one returned
  2,502 (one of them at the limit). The range lacks 1,622 of those, 65%. What it kept is spread evenly over the
  three sizes (282, 292 and 306) and does not differ in repository stars from what it dropped (median 1 and 1,
  among repositories the dataset lists). The range 10,012 to 10,014, under the limit, returned exactly the 882
  files of its three sizes. So a range is complete when it is under the limit and loses most of its files when it
  is not, and the cut does not follow repository stars.
- Reading. The probe shows, first hand and for December 2026, three ways a size-partitioned search loses files
  without any error or flag: a range that is not split is cut at 1,000; the first total_count can sit under 1,000
  for a query that holds more; and a paged list repeats some files in place of others. These bear on the size
  and run pattern. It gives no mechanism for the repository pattern.

Second round of cold reads (2026-12-22, evening): RQ2 moved to P1, and figures added for the paper
- Five cold reads of the revised draft agreed on four points: the frame (P1) is 43% of the dataset's repositories
  and the title, abstract and conclusion must say so; the repository-level figure should lead and both file-level
  figures be given; RQ2 should be reported on P1, not on the subset that selects on the outcome; the statement
  that every rule was logged in advance must except the cuts chosen afterwards. These figures were computed after
  those reads, with the estimators already in src/rq1_estimate.py and src/review_additions.py (called with a mask
  of all sampled repositories in place of the P2 mask); no rule or threshold is new.
- RQ2 on P1, six symlink candidates removed (tree; dataset; tree minus dataset): two or more agent directories
  15.4%; 10.5%; +4.9 (3.8 to 6.1). A mirrored name 11.2%; 7.7%; +3.5 (2.6 to 4.5). Of those, a diverged name 38.0%;
  33.0%; +5.0 (0.4 to 10.2). Mirrored names that diverged 17.4%; 21.7%; -4.3 (-9.2 to +0.3). Undercount of mirroring,
  without the symlink exclusion: 31.8% (25.4 to 38.0) on P1 and 36.3% (29.2 to 42.7) on P2.
- A mirrored name in one product's list, P1, from trees: Cursor 7.9% (6.9 to 8.9), of which 32.7% diverged (26.2 to
  39.6); Copilot / VS Code 6.4% (5.6 to 7.4), 27.1% (21.0 to 34.3); OpenCode 6.3% (5.5 to 7.3), 31.3% (24.9 to 38.9);
  Gemini CLI 0.2%.
- The automatic drift classes and the 60 labels stay on P2: both copies were downloaded only for diverged names of
  P2 repositories, the population planned for that step. The paper says so.
- P1 repositories lacking at least one root skill file present throughout: 53.7% (51.2 to 56.2). Mean coverage per
  repository, P1: 76.4% (74.9 to 77.9). Coverage by stratum: one directory and one name 46.9% (39.5 to 55.0); one
  directory, two or more names 58.9% (54.6 to 63.3); two or more directories 48.6% (43.4 to 53.9); the collection
  stratum 66.7% (54.2 to 72.4).
- Of the 39,614 sampled files with a recorded size, none is 384,000 bytes or larger (largest 239,121) and one is
  empty, so the size limit of code search does not explain missing files in the sample.

Third round of cold reads (2026-12-22, night): spread, validity and size tabulations, designed before they are run
- Five cold reads of the evening draft all scored accept or weak accept. They asked for the spread behind the
  headline, for evidence that the missing files are valid skills, and for the cap claim to rest on something
  other than one threshold. The tabulations below are fixed here before any is computed. All use P1 (2,083
  repositories), the weights and the 2,000 within-stratum bootstrap replicates of src/rq1_estimate.py, and files
  present throughout. Script: src/spread_checks.py.
- S1. By sampling stratum: share of repositories lacking at least one file (coverage by stratum is already above).
- S2. Coverage per repository (files held / files present throughout): weighted quartiles, and the weighted share
  of repositories in the bins 0 to under 25%, 25 to under 50%, 50 to under 75%, 75 to under 100%, and 100%.
- S3. By the number of root skill files present throughout in the tree (1; 2 to 5; 6 to 20; 21 or more): share of
  repositories lacking at least one file, coverage, and the share of P1 repositories and of files in each group.
- S4. What a user would count per repository, tree against dataset (tree_files and ds_files, tree_names and
  ds_names in per_repo.csv): weighted mean, weighted median, share with two or more, share with six or more; the
  paired difference in the mean and in the shares with its interval.
- S5. Validity. A content is a valid skill when the dataset holds its SHA with frontmatter_valid = 1 and a
  non-empty name and description (the definition at the top of this log). For held and for missing files: the
  share whose tree SHA the dataset holds anywhere (validity known), and of those the share valid. Then coverage
  and the share of repositories lacking a file, (a) counting only files known to be valid, and (b) counting
  those and every file of unknown validity. Also the weighted median size of held and missing files and the
  share of each under 200 bytes.
- S6. Share missing by how many files the dataset holds at the file's exact byte size (occurrences in
  data/interim/size_profile.csv): 1 to 99, 100 to 299, 300 to 499, 500 to 699, 700 to 899, 900 or more. A cap at
  1,000 results predicts a rise toward the top bins; no rise below 900 would leave the 900 threshold standing.
- S7. Share missing by file size in bins of 1,000 bytes up to 10,000 and one bin above, for a figure. Placebo
  for the cut at 5,168 bytes: the difference in share missing between the 1,000 bytes below and the 1,000 bytes
  above a cut, at 5,168 and at 2,000, 3,000, 4,000, 6,000, 7,000, 8,000 and 9,000.
- S8. Bounds for the 217 unavailable repositories: the share of repositories lacking a file if every unavailable
  repository lacked one, and if none did, with weights of stratum size over repositories drawn.
- Planned use: the paper is cut to one question (coverage) and one consequence (mirroring). The P2 column, the
  per-product block and the 60-label drift analysis leave the paper and stay in the package.
- S3 addition, logged after S3 was read and before it is run: the same four figures for repositories with two or
  more root skill files present throughout (the union of three S3 groups), because a repository with one such
  file is complete by the definition of P1.
- Results (src/spread_checks.py; P1, weighted, 95% intervals).
  S1. Repositories lacking a file, by stratum: collection stratum 74.4% (69.1 to 79.2); one directory and one
  name 31.1% (26.7 to 35.8); one directory, two or more names 59.5% (56.1 to 63.1); two or more directories
  72.0% (68.7 to 75.1).
  S2. Coverage per repository: 10th percentile 29.3%, lower quartile 53.7%, median 88.9% (85.7 to 92.3), upper
  quartile 100%. Share of repositories by coverage: under 25%, 7.8% (6.3 to 9.2); 25 to under 50%, 8.6% (7.2 to
  9.9); 50 to under 75%, 20.7% (18.6 to 22.9); 75 to under 100%, 16.6% (15.2 to 18.2); complete, 46.3% (43.8 to
  48.8).
  S3. By root skill files present throughout (share of repositories; share of files; lacking a file; coverage):
  1: 27.0%; 1.6%; 0.6% (0.0 to 1.7); 99.4%. 2 to 5: 34.6%; 6.5%; 55.0% (51.0 to 59.1); 73.2% (70.7 to 75.9).
  6 to 20: 27.7%; 17.3%; 86.9% (84.0 to 89.7); 62.2% (59.2 to 65.1). 21 or more: 10.7%; 74.6%; 97.6% (95.4 to
  99.4); 60.9% (46.5 to 67.8). Two or more: 73.0% (71.1 to 75.0); 98.4%; 73.3% (71.0 to 75.6); 62.0% (52.9 to
  67.4). A repository with one file is complete by the definition of P1, so the 53.7% mixes a group that cannot
  be incomplete with one where three in four are.
  S4. Skill names per repository, tree; dataset; difference: mean 15.9; 10.1; 5.9 (3.9 to 8.8). Median 3; 2.
  90th percentile 19; 11. Two or more names 71.2%; 59.8%; +11.4 (9.7 to 13.1). Six or more names 37.3%; 23.9%;
  +13.5 (11.8 to 15.1). Root skill files: mean 17.5; 10.5; 7.0 (4.8 to 9.9); median 4; 2; six or more 39.2%;
  25.2%; +14.0 (12.3 to 15.6).
  S5. Of 39,614 files with a recorded size, 15,872 are missing and 23,742 held. The dataset holds the content of
  82.6% of missing files (78.1 to 85.7) and 98.9% of held files; of those, 99.6% of missing (99.2 to 99.8) and
  97.6% of held (95.3 to 98.7) are valid skills. Under 200 bytes: 0.6% of missing, 0.2% of held. Median size
  4,438 bytes missing, 6,527 held. Coverage counting only files known valid 66.2% (56.9 to 71.4); counting valid
  and unknown 62.0% (53.0 to 67.4). Repositories lacking a file known valid 29.8% (27.6 to 32.0); valid or
  unknown 50.9% (48.5 to 53.2), against 51.1% for any file (these three over all repositories, not only those
  with a file present throughout). So the missing files are valid skills as often as the held ones, and stubs
  do not explain the loss or the size pattern.
  S6. Share missing by dataset files at the same byte size (and share of all missing files): 1 to 99, 40.1%
  (19.9%); 100 to 299, 31.7% (32.0%); 300 to 499, 34.8% (27.7%); 500 to 699, 46.9% (38.4 to 58.1) (10.0%); 700 to
  899, 70.3% (66.0 to 73.3) (8.0%); 900 or more, 58.2% (52.8 to 66.2) (1.7%); none in the dataset, 98.8% (0.8%).
  The rate rises from 500, so the 900 threshold understated the reach of the cap: the dataset's count at a size
  is what survived, and a size holding 600 after losing four in ten had about 1,000. Sizes with 500 or more
  hold 19.7% of missing files; 79.6% sit at sizes with 1 to 499, where about a third of files are still missing.
  The earlier reading (cap about 2% of the loss) is withdrawn in favor of: the cap can account for part of the
  loss at sizes holding 500 or more, about a fifth of missing files at most by this count.
  S7. Share missing by 1,000-byte bin from 0: 46.5, 38.4, 46.0, 56.4, 47.1, 32.6, 28.2, 30.3, 31.6, 30.0%, and
  29.1% from 10,000. Below 5,000 every bin is 38% or more; above, every bin is 33% or less. Step (1,000 bytes
  below minus above): 5,168, +16.3 (10.4 to 20.2); placebo cuts 2,000 -7.6; 3,000 -10.4 (-20.6 to -3.3); 4,000
  +9.3 (5.1 to 12.2); 6,000 +4.4 (1.0 to 8.2); 7,000 -2.0; 8,000 -1.3; 9,000 +1.6. The step at 5,168 is the
  largest, but 4,000 also shows one, so the pattern is a drop near 5,000 bytes, not a clean break at one size.
  S8. Of 2,300 drawn, 2,083 available. Share of drawn repositories lacking a file: 46.4% if no unavailable one
  did, 56.3% if all did (51.5% among the available, with all of them in the denominator).

Fourth round of cold reads (2026-12-22, night): index lag, designed before it is run
- Five reads of the restructured draft (scores 4, 4, 4, 4, 3) all named one gap first: a file in a tree is not
  necessarily in GitHub's search index, so the loss could be index lag that the dataset's authors disclose. The
  earlier check of this (2026-12-17) was on P2 and at file level only.
- S9, fixed here before it is run. P1, same weights and bootstrap. Group repositories by the age of the snapshot
  commit at the start of the mining window (2026-07-09 17:26 UTC): inside the window; 0 to 30 days before; 31 to
  90 days; 91 to 180 days; more than 180 days. For each group and for "more than 30 days" and "more than 90
  days" combined: share of repositories lacking a file (among those with a file present throughout), coverage,
  and the share of P1 repositories in the group. A repository's last commit bounds the age of every file in it
  from below, so in a group settled for more than 90 days no file was newer than 90 days when the search began.
  If the loss is index lag of new files, coverage should rise and the share lacking a file should fall with age.
- S8 is recomputed with the headline's denominator (repositories with a file present throughout), treating every
  unavailable repository as having such a file, because two reads could not reconcile 46% and 56% with 53.7%.
- S9 result (src/spread_checks.py lag). Sampled repositories; share of P1; lacking a file; coverage; lacking a
  file among those with two or more files.
  Inside the window: 672; 30.9%; 55.3% (50.8 to 60.6); 67.1% (53.8 to 71.8); 71.8% (67.2 to 76.2).
  0 to 30 days before: 462; 23.2%; 52.7% (47.4 to 57.8); 56.0% (50.4 to 62.2); 76.4% (71.4 to 80.9).
  31 to 90 days: 567; 27.3%; 54.7% (49.6 to 59.6); 63.0% (53.0 to 71.5); 74.4% (69.9 to 78.8).
  91 to 180 days: 359; 17.1%; 52.8% (46.7 to 59.0); 54.1% (40.8 to 67.2); 72.5% (66.4 to 78.1).
  More than 180 days: 23; 1.6%; 34.5% (14.5 to 55.6); 75.0% (63.6 to 89.5); 47.5% (22.9 to 71.9).
  More than 30 days: 949; 46.0%; 53.3% (49.6 to 56.9); 59.2% (49.5 to 67.9); 72.8% (69.3 to 76.3).
  More than 90 days: 382; 18.7%; 51.3% (45.2 to 57.3); 54.8% (41.6 to 67.4); 70.4% (64.6 to 75.7).
  Reading: no rise in coverage and no fall in the share lacking a file with age, up to 180 days; the group over
  180 days has 23 repositories and a wide interval. In repositories whose last commit was more than 30 days
  before the search began, where no file can be newer than 30 days, the loss is the same as overall. Index lag
  of new files does not explain it. This does not rule out files that were never indexed for another reason.
- S8 on the headline's denominator: 48.2% if no unavailable repository lacked a file, 58.5% if all did (the
  earlier 46.4% and 56.3% divided by all repositories drawn, including those with no file present throughout).
- The three sampled one-file repositories that lack their file hold other root files in the dataset (6, 1 and
  452 rows) that were not present throughout, which is how a one-file repository can be incomplete.

Extension sample (2026-12-22, night): design, fixed before any tree is fetched
- Why. Five reads asked for the repair to be shown at scale and for rebuilt rows that others can use. All of P1
  needs about 416,000 calls, more than three days; the paper is due on 2026-12-23 (AoE). A second, larger sample
  fits in one night and also replicates the headline on repositories the first sample did not touch.
- Draw. A simple random sample without replacement of 25,000 repositories from P1 minus the 2,300 of the first
  sample, seed 20261222, kept in drawn order (src/rq1_tree_sample.py --extension). Trees are fetched in that
  order, with the rule of the first sample (tree at the last default-branch commit before 2026-07-20 22:26 UTC,
  and at the last commit before 2026-07-09 17:26 UTC where the first falls inside the window). Cache:
  data/private/rq1x/.
- Stopping. The fetch runs overnight and is stopped on the morning of 2026-12-23 without looking at any
  estimate. Failed requests are retried once by running the command again. The analysis set is the repositories
  up to the last one cached in drawn order; any that still failed are counted and reported. A prefix of a
  random order is itself a simple random sample, so every repository has the same weight.
- Estimates, same definitions as the first sample, 2,000 bootstrap replicates over repositories: share of
  repositories lacking a root skill file present throughout (among those with such a file); coverage; coverage
  without the five repositories with the most files; the same two by number of files in the tree (1, 2 to 5, 6
  to 20, 21 or more) and for two or more; mean and share with six or more skill names, tree against dataset;
  share with a mirrored name, tree against dataset; share unavailable. The first sample stays the primary
  estimate; the extension is reported beside it as a replication, not pooled.
- Rebuilt rows. For every available repository of both samples: one row per SKILL.md path in the snapshot tree
  (SHA-256 of the lower-cased repository name, path, blob SHA, whether GitSkills holds the path, whether the path
  was present throughout). Repositories are identified by hash, so a holder of GitSkills can join the rows and
  the file itself lists no repository name. No blob is downloaded.

Fourth round of cold reads, continued (2026-12-22, night): S10 to S13, fixed before they are run
- All on P1, files present throughout, same weights and bootstrap (src/spread_checks.py more).
- S10. Joint table of the three file-level patterns, each as two classes with the cuts already used: small
  (under 5,168 bytes), crowded (the dataset holds 500 or more files at the file's byte size), widely copied (the
  dataset holds the content from 10 or more other repositories). For each of the eight cells: files, share of all
  missing files, share missing. For each factor: the difference in share missing, standardized over the four
  cells of the other two factors with weights proportional to the files in each cell, with its interval. This
  replaces the three separate cuts and tests whether one factor carries the others.
- S11. A table keyed on what a user sees, the number of distinct root skill names the dataset shows for the
  repository (1; 2 to 5; 6 to 20; 21 or more): share of P1; share of repositories lacking a file; mean names from
  the tree divided by mean names from the dataset (the factor by which the dataset's count must be raised).
- S12. Every SKILL.md path in the sampled trees that is not a root skill file (any directory, file name in any
  letter case), present throughout by the same rule and matched by path: number of such files, share of
  repositories that have one, and coverage. This says whether the loss extends beyond root files inside P1.
- S13. The RQ2 counts with the tree side restricted to files present throughout (names per repository, share
  with six or more names, share with a mirrored name), against the dataset, so that RQ1 and RQ2 use one file
  population. Also the ratio dataset over tree for the share with a mirrored name, with its interval.
- Planned use of results already in this log: the per-product figures (P1, trees) and the 60 labels return to the
  paper as what the corrected measurement shows about mirrored skills, a maintenance question the challenge
  names. The labels stay on the subset they were drawn from, and the paper says so.
- Results (src/spread_checks.py more).
  S10. Share missing (files; share of all missing files), by small / crowded / widely copied:
  small, crowded, copied 70.8% (3,062; 12.8%); small, crowded, other 29.2% (1,646; 3.5%); small, sparse, copied
  63.9% (4,443; 17.0%); small, sparse, other 36.3% (10,063; 24.9%); large, crowded, copied 68.6% (841; 3.3%);
  large, crowded, other 10.5% (113; 0.1%); large, sparse, copied 51.5% (8,592; 29.4%); large, sparse, other 11.4%
  (10,854; 9.0%). Raw and standardized over the other two factors: copied 58.7% against 23.4%, +36.2 points
  (+23.6 to +48.5); small 46.5% against 29.6%, +18.7 (+14.3 to +21.5); crowded 55.3% against 34.8%, +2.7 (-3.0 to
  +5.3). Reading: crowding has no effect of its own. Sizes are crowded because widely copied content shares one
  byte size, and among files that are not widely copied a crowded size loses no more than a sparse one (29.2%
  against 36.3% small; 10.5% against 11.4% large). The S6 rise with crowding is therefore the copied-content
  pattern seen through byte size, and the reading "the cap can account for part of the loss at crowded sizes"
  is withdrawn: this table gives no sign that the 1,000-result cap at a single size loses files. Widely copied
  content holds 62.5% of the missing files. Copying and small size each keep their difference.
  S11. By root skill names the dataset shows (share of P1; lacking a file; tree names over dataset names; tree
  shows more names): 1: 40.2%; 30.7% (26.3 to 35.3); 2.31 (1.95 to 2.73); 28.8%. 2 to 5: 36.0%; 58.5% (54.8 to
  62.3); 1.90 (1.75 to 2.08); 58.1%. 6 to 20: 19.1%; 81.6% (77.6 to 85.4); 1.64 (1.53 to 1.76); 80.0%. 21 or more:
  4.8%; 95.5% (90.5 to 99.0); 1.48 (1.35 to 1.84); 95.4%.
  S12. Non-root SKILL.md files present throughout: 7,737 in 340 sampled repositories, 4,665 held. 13.8% of P1
  repositories have one (12.2 to 15.6); coverage 59.3% (43.8 to 74.2), 63.6% (54.9 to 71.4) without the five
  largest; 59.5% of those repositories lack one (52.7 to 66.3). All SKILL.md files in P1 repositories: 62.0%
  (54.3 to 67.2). The loss is the same outside root agent directories.
  S13. Tree side restricted to files present throughout; tree, dataset, difference, dataset over tree: mean
  names 14.7; 10.1; +4.7 (2.7 to 7.5); 0.68 (0.60 to 0.74). Six or more names 34.9%; 23.9%; +11.1 (9.4 to 12.6);
  0.68 (0.65 to 0.72). A mirrored name 10.4%; 7.7%; +2.7 (1.7 to 3.7); 0.74 (0.68 to 0.82). The paper's RQ2 uses
  these, so both questions use one file population; the snapshot-tree figures (15.9, 37.3%, 11.2%) include
  files added during the window.
- S10 margin for a figure (same table, crowding pooled): share missing for the four groups small or large by
  widely copied or not, with intervals. No new cut.
  Result: small, not widely copied 35.3% (33.0 to 38.1); small, widely copied 66.7% (57.3 to 75.5); large, not
  widely copied 11.4% (8.8 to 17.3); large, widely copied 52.9% (39.7 to 67.8). Widely copied content is 40.0% of
  files and 62.6% of missing files.
- results/per_repo_hashed.csv written by src/export_per_repo.py (2,083 rows; repository as SHA-256 of its
  lower-cased name; counts, stratum, weight, days from snapshot commit to the window).

Drift classes and labels on P1 (2026-12-22, night): design, fixed before any blob is fetched
- Why. Fifteen cold reads in three rounds discounted the drift classes and the 60 labels because both are for
  P2, which selects on the outcome. Both are measured from trees, so the only gap between P2 and P1 is the 203
  sampled repositories outside P2. They hold 95 diverged names in 14 repositories (27.7% of P1's weighted
  diverged names), and their copies were never downloaded. Known already: mirrored names diverge at 23.3% in P2
  and 17.4% in P1, so the populations do differ in how often copies diverge.
- Step 1 (src/drift_p1.py fetch, classify). Download both copies of every diverged name of the sampled
  repositories outside P2 (about 250 blobs) and class them with the unchanged rules of src/drift_check.py
  (formatting only; front matter only; body). Report the class shares for P1, with the usual weights and
  bootstrap, and beside them for P2 and for the repositories outside P2, so that the effect of the selection is
  visible. Report for P1 the share of mirrored names whose bodies differ.
- Step 2 (src/drift_p1.py sample). A supplementary labelling sample: 30 names drawn at random (seed 20261222)
  from the names outside P2 whose bodies differ, or all of them if there are fewer. Same guide (v3), same two
  coders, blind, same three labels, disagreements settled together. Material under
  labelling/drift-60/material/p1/ (not committed), blank sheet labelling/drift-60/sheet-p1.csv.
- Step 3, after labelling (src/drift_p1.py estimate). P1 label shares by post-stratification: the P2 share
  (from the 60 labels) and the outside share (from the supplementary labels), each weighted by its part's
  weighted count of names whose bodies differ. Interval by resampling repositories within strata, with the
  labelled names of a resampled repository carried along. Agreement (Cohen's kappa) reported for the
  supplementary sample alone and for all labels together.
- If the supplementary labels cannot be had before the deadline, the paper reports the automatic classes on P1
  and the label shares for P2 with bounds for P1 (every unlabelled outside name substantive, or none).
- Step 1 result (src/drift_p1.py fetch, classify; 2026-12-22, night). 195 blobs requested, 18 returned 404; 976
  diverged names in P1 (881 in P2, 95 outside), 9 left out because a copy could not be fetched.
  Of diverged names, P1 | P2 | outside P2: line endings or trailing whitespace 1.0% (0.2 to 2.2) | 1.4% | 0.0%;
  whitespace or wrapping 1.5% (0.1 to 3.6) | 2.1% | 0.0%; front matter only 14.1% (4.6 to 26.1) | 8.1% (3.3 to
  14.1) | 29.8% (0.0 to 70.2); body differs 83.4% (71.5 to 93.1) | 88.4% (82.2 to 93.9) | 70.2% (29.8 to 100).
  Of mirrored names: diverged 17.5% (13.0 to 23.7) | 23.5% (19.3 to 28.2) | 10.6% (4.0 to 21.3); body differs
  14.5% (10.7 to 19.6) | 20.6% (16.9 to 24.8) | 7.3% (1.8 to 16.0). P2 holds 76.7% (61.6 to 93.2) of P1's weighted
  body-differing names, the rest 23.3%.
  These runs do not apply the exclusion of six symlink candidates used for the paper's P2 figures (88.2%, 23.3%,
  20.4%), which is why the P2 column differs from them by 0.2 points; the paper's P1 figures will apply it.
  Reading: the selection does change the result. On P1 a mirrored name has differing bodies in 14.5% of cases,
  not 20.6%, because the repositories outside P2 mirror many names that are nearly all identical. The outside
  part rests on 13 repositories, so P1 intervals are wider.
- Step 2 done: 30 names drawn from the 66 outside P2 whose bodies differ (8 repositories).

Fifth set of checks (2026-12-22, night), fixed before they are run; they answer the third round of cold reads
- S14. All five reads found the Table factors (S11) inconsistent with the RQ2 row (S13): S11 counted names in
  the whole snapshot tree, S13 only files present throughout. Redo S11 with names counted on files present
  throughout, so the two agree, and give each factor also without the five repositories with the most weighted
  files (src/spread_checks.py fix).
- S15. Three reads asked whether the copied-content gap is a repository-size effect, since large repositories
  lose more files. Share missing for widely copied and other files within classes of repository size (root
  skill files present throughout: 1 to 5; 6 to 20; 21 or more), and the copied-minus-other difference
  standardized over size class by small/large file, with weights proportional to files (same command).
- S16. The P1 drift classes of step 1 above with the six symlink candidates removed, as in the paper's earlier
  P2 figures (src/drift_p1.py final): class shares of diverged names, and of mirrored names the share diverged
  and the share whose bodies differ.
- Results.
  S14 (names on files present throughout). Overall tree over dataset 1.47 (14.74 against 10.05), 1.46 without
  the five largest. By names the dataset shows (lacking a file; tree over dataset; tree shows more names;
  median tree names): 1: 30.7%; 2.02 (1.70 to 2.41); 26.2% (22.1 to 30.5); 1. 2 to 5: 58.5%; 1.75 (1.61 to 1.90);
  54.2% (50.6 to 57.9); 4. 6 to 20: 81.6%; 1.51 (1.40 to 1.63); 75.0% (70.6 to 79.2); 11. 21 or more: 95.5%; 1.38
  (1.17 to 1.66), 1.16 (0.88 to 1.43) without the five largest; 89.4%; 40. These replace the S11 factors in the
  paper. The factors are ratios of totals and the top group leans on five repositories.
  S15. Share missing, widely copied against other, by repository size: 1 to 5 files 62.4% (55.0 to 69.0)
  against 15.2% (13.2 to 17.2); 6 to 20 files 76.5% (71.6 to 80.8) against 23.0% (20.9 to 25.2); 21 or more 56.0%
  (42.9 to 70.4) against 24.9% (21.1 to 37.5). Standardized over repository size and small or large file: +37.5
  points (+22.6 to +47.8). The copied-content gap is not a repository-size effect.
  S16. P1 drift classes with the six symlink candidates removed (961 names, 239 repositories): formatting only
  2.6% (0.8 to 5.0); front matter only 14.2% (4.6 to 26.3); body differs 83.2% (71.2 to 93.0). Of mirrored names:
  diverged 17.4% (12.9 to 23.5); body differs 14.4% (10.6 to 19.4). These replace the P2 class figures in the
  paper.
- Citation audit (2026-12-22, night). Every cited source was opened again. Corrected: author order of Gao et
  al. (arXiv listing); Schroder and Cito is Empirical Software Engineering 27(2), article 30, 2022; the date
  field of the Anthropic blog entry. Reworded: the 58.7% of Jia et al. is name sharing, mostly with different
  content, and is no longer cited as evidence of copying; Kalliamvakou et al. is cited for mined data
  misrepresenting activity; the 1,000-result cap is cited to the GitHub documentation with Dabic et al., and the
  keyword-splitting studies (both of which state that results may be missed) are cited where the cap is discussed.
- Supplementary labels (2026-12-22, night). Both coders labelled the 30 pairs blind. Agreement on the 30:
  Cohen's kappa 0.93, raw 0.97, one disagreement (sid 111, adapted against substantive; both notes say torn).
  All 90 pairs: kappa 0.89 (0.78 to 0.98), raw 0.94. Estimator written as src/drift_p1.py estimate (post-
  stratified over P2 and outside P2 by the weighted count of body-differing names; replicates resample
  repositories and carry their labelled pairs). Preview before sid 111 is settled, agreed labels only for the
  30: P1 substantive 58.1% (42.1 to 74.3), adapted 39.1%, cosmetic 2.8%; outside P2 alone 62.1% substantive (20.0
  to 95.2). The reported figures follow once labelling/drift-60/resolved-p1.csv gives the label for sid 111.
- Step 3 result (src/drift_p1.py estimate, run by the first coder after both coders agreed that sid 111 is
  substantive; labelling/drift-60/resolved-p1.csv). Outside P2: kappa 0.93, raw 0.97, one disagreement, settled.
  All 90 pairs: kappa 0.89 (0.78 to 0.98), raw 0.94; five disagreements in all, settled together. P2 holds 76.4%
  of P1's weighted body-differing names. Share of names whose bodies differ, P1 | P2 | outside P2: substantive
  58.4% (42.4 to 74.7) | 56.9% (39.4 to 74.9) | 63.3% (23.1 to 95.7); adapted 38.9% (22.8 to 55.1) | 40.6% | 33.3%;
  cosmetic 2.8% (0.0 to 6.2) | 2.6% | 3.3%. P1 substantive of diverged names 48.6% (33.6 to 63.4); of mirrored
  names 8.4% (5.3 to 12.6). With pairs either coder noted as delegated counted as not substantive: 47.7% (30.9
  to 64.0). Reading: the label shares do not differ between P2 and the rest; the selection changed how often
  copies diverge (S16), not what kind of difference they show. The paper reports the P1 figures.

Sixth set of checks (2026-12-22, night), fixed before they are run; they answer the fourth round of cold reads
- Fourth round: five reads scored 4, 4, 4, 4, 3; one would nominate. Four asked that the mirrored-skill part
  show the effect of the loss, not stand as a second study, and three asked for a published figure recomputed.
- S17. The mirrored-skill example measured from both sources, P1, tree side on files present throughout, six
  symlink candidates removed from both sides: mirrored names per 100 repositories; diverged mirrored names per
  100 repositories; share of repositories with a diverged mirrored name; and for Cursor, Copilot / VS Code and
  OpenCode the share of repositories with a name in two of the directories the product reads. Tree, dataset,
  difference with interval, and dataset over tree (src/spread_checks.py example).
- S18. Two figures the dataset paper gives or asks for, on root skill files present throughout in P1, from the
  files the dataset holds and from all files in the trees: (a) the share of files that are copies of another
  file in the dataset (the dataset holds the same SHA in another row; the dataset paper reports 50.5% for all
  its files); for a missing file any dataset row with its SHA counts, and a missing file with content the
  dataset lacks counts as not a copy, so the tree figure is a lower bound; (b) the share of files under .agents,
  the vendor-neutral location the dataset paper asks about.
- S19. Ground truth independent of later history: the headline two estimates restricted to repositories whose
  head on the default branch in December 2026 was still the snapshot commit (commits_since = 0 in
  data/private/rq1/first_parent/), where no later rewrite or merge can have changed what the tree shows.
- Results (src/spread_checks.py example). Tree; dataset; difference; dataset over tree.
  S17. Mirrored names per 100 repositories 82.7; 33.5; +49.3 (35.2 to 65.1); 0.40 (0.33 to 0.50). Diverged
  mirrored names per 100 repositories 14.6; 7.3; +7.3 (5.1 to 10.2); 0.50 (0.38 to 0.61). Repositories with a
  mirrored name 10.3%; 7.7%; +2.6 (1.7 to 3.5); 0.75 (0.69 to 0.82). Repositories with a diverged mirrored name
  3.9%; 2.6%; +1.3 (0.8 to 2.1); 0.66 (0.54 to 0.78). Mirrored names that diverged 17.7%; 21.8%; -4.1 (-9.7 to
  +1.2). A mirrored name in one product's directories: Cursor 6.9%; 4.8%; +2.1 (1.3 to 2.9); 0.70 (0.62 to 0.79).
  Copilot / VS Code 5.7%; 4.0%; +1.7 (1.0 to 2.5); 0.70 (0.61 to 0.80). OpenCode 5.6%; 3.9%; +1.7 (1.0 to 2.5);
  0.69 (0.60 to 0.79). Of those, copies differ: Cursor 30.8%; 32.2%; -1.4 (-6.9 to +4.7). Copilot 26.3%; 28.0%;
  -1.7 (-7.7 to +4.7). OpenCode 30.9%; 31.1%; -0.2 (-6.8 to +6.7). Reading: every count is low in the dataset,
  by a quarter to a half or more, and every share among the mirrored names it does hold is unchanged within
  its interval. This is the example the paper uses for the effect of the loss.
  S18. Copies of another file in the dataset: 77.0% of all files (lower bound); 73.6% of held files; +3.3 (-0.3
  to +12.0). Files under .agents: 55.0%; 54.0%; +1.0 (-2.5 to +9.5). Neither file-level share moves clearly.
  S19. Head in December still the snapshot commit: 1,063 repositories (50.1%); lacking a file 53.4% (49.8 to
  57.0); coverage 58.1% (48.9 to 66.4). Head moved since: 945; 54.2% (50.4 to 58.0); 65.7%. No record: 75. The
  headline does not depend on history after the snapshot.
- S18 addition, fixed before it is run: the share of files whose content is widely copied (10 or more other
  repositories, as in S10), among held files and among all files in the trees, with the difference.
  Result: widely copied content is 40.0% of all files (28.3 to 56.0) and 26.5% of held files (14.4 to 45.5);
  difference +13.5 points (+8.2 to +19.6). The dataset understates how much root skill content is shared by
  many repositories, while the any-copy share of S18 barely moves.
- Paper (2026-12-22, night): title returns to "Half"; RQ2 is rebuilt around S17 as a worked example measured
  from both sources, with the per-product rows now tree against dataset; S18, S19 and the widely-copied share
  enter the text; the abstract states the nonresponse bounds and that loss in the index cannot be told from
  loss in collection. Placeholders stand for the extension sample and the archive DOI until both exist.

Fifth round of cold reads, and two overnight runs (2026-12-22, night): designs fixed before either is run
- Fifth round: five reads (4, 4, 4, 4, 3), none would nominate. Asked what would change the vote, all five named
  the same two things: the cause of the loss, and rebuilt rows for the whole frame, not a sample.
- Frame census (src/frame_census.py). The REST route needs about 317,000 calls for path and SHA of all P1, 63
  hours with one token. Git itself has no such limit: a bare clone with --filter=tree:0 fetches commits only,
  git rev-list -1 --before gives the snapshot commit and git ls-tree -r its SKILL.md paths and blob SHAs. On six
  first-sample repositories this took about 2 seconds each and gave the same commit and the same blobs as the
  cached REST trees. Plan: every P1 repository (120,926), in a random order (seed 20261223) so that whatever is
  done by morning is a simple random sample of the frame; same rule as the first sample (tree at the last commit
  before 2026-07-20 22:26 UTC by committer date; tree at the last commit before 2026-07-09 17:26 UTC as well where
  the first falls inside the window). Output: data/private/census/trees.jsonl in the format of the REST trees.
  Validation, before any estimate is read: for every repository also in the first sample, the census commit and
  blobs are compared with the cached REST tree; the share that agree is reported. Estimates: the headline pair
  and the RQ2 rows, unweighted over the repositories done (census, or simple random sample if incomplete), with
  the first sample kept as the primary design-based estimate if the census is incomplete, and replaced by the
  census if it is complete. Rebuilt rows for every repository done go to the archive (hashed repository, path,
  SHA, held by the dataset or not, present throughout or not).
- Locating the loss (src/locate_loss.py). Question: are the missing files absent from GitHub's code-search index,
  or in the index and not returned to a size-partitioned search? Limits: it tests the index of December 2026,
  not July, so it is restricted to first-sample repositories whose head is still the snapshot commit, where
  every file is unchanged since.
  Step A. Up to 400 such repositories with two or more root skill files present throughout, in random order
  (seed 20261223). One repository-scoped query each (filename:SKILL.md repo:OWNER/NAME, all pages). For held and
  for missing files: the share the query returns. Prediction if the index lacks the missing files: missing files
  are returned far less often than held ones. Prediction if the loss is in retrieval: both are returned at
  about the same rate.
  Step B. For up to 150 missing and 100 held files that step A found in the index, the query the dataset used,
  by exact byte size (filename:SKILL.md size:N..N, all pages). Recorded per query: total_count on each page,
  results, distinct results, and whether the file is among them. Read only for queries whose total_count stays
  under 1,000 on every page, where the cap cannot be the reason. Prediction if code search returns incomplete
  lists to broad queries: files found by the repository query are missing from the size query, more often for
  widely copied content. Prediction if search is complete under the cap: they are present, and the loss of
  July lies in collection or in an index state we cannot recover.
  The split of widely copied against other content uses the definition of S10.
- S20, fixed before it is run (src/spread_checks.py pairs). The paper said the pairs the dataset misses "are not
  trivial", but the classes and labels cover every diverged name in the trees. Split the diverged names by
  whether the dataset shows them as diverged (it holds two or more of the name's paths in different agent
  directories with different SHAs) or misses them. For each group: names, share whose bodies differ (automatic
  class), and among the 90 labelled pairs the share substantive (each label weighted by its repository weight
  times its part's post-stratification factor; interval by resampling labelled pairs).
- S21, fixed before it is run (same command). Mean skill names per repository from the trees (files present
  throughout) and from the dataset, and their ratio, without the five repositories with the most weighted
  files; the same for mirrored and diverged names per 100 repositories.
- Results (src/spread_checks.py pairs).
  S20. Of the diverged names in the snapshot trees (weighted), the dataset shows 43.0% as diverged and misses
  57.0%. Bodies differ in 78.7% (58.1 to 94.7) of those it shows and 86.9% (77.5 to 95.1) of those it misses.
  Labelled pairs: 44 shown, 64.7% substantive (50.0 to 78.3); 46 missed, 54.1% substantive (33.4 to 73.6). The
  missed pairs are not clearly different from the ones the dataset shows.
  S21. The five repositories with the most weighted files have 1,216 to 9,174 names in their trees and are all
  in the collection stratum. Mean skill names without them: tree 7.80, dataset 5.33, dataset over tree 0.68 (0.63
  to 0.76), against 14.74, 10.05 and 0.68 (0.60 to 0.74) with them. Mirrored names per 100 repositories 82.5
  against 33.5 without them (0.41), and diverged names 14.7 against 7.3 (0.50): unchanged. The level of the
  means depends on the five; the ratios do not.
- Interim look at the locating experiment (2026-12-22, 23:05 MST; 156 of 400 repositories of step A, step B not
  begun), read only to draft the paper's wording; the reported figures will be those of the full run. The
  repository-scoped query returns 98.2% of files the dataset holds (95.6 to 99.7) and 98.0% of files it lacks
  (94.4 to 99.7); widely copied missing files 98.8%, other missing files 96.0%. No query refused, none at 1,000
  results. If this holds, the missing files are in GitHub's index in December, and the loss is not a standing
  gap in what GitHub indexes.
- Census fix (2026-12-22, 23:00 MST): git reports a repository that is no longer public as "unable to get
  password from user"; the first hours of the run logged these as failures (about 10% of repositories, the share
  unavailable in the first sample). The script now records them as unavailable, and the run is repeated once
  after it ends to pick them up.
- Sixth close reading (2026-12-22, 23:20 MST), five readers, on a draft written as though the census and the
  locating experiment were complete (placeholders for every value not yet measured). Each reader voted under two
  outcomes of step B. If the size-restricted queries return missing and held files alike: scores 4, 3, 4, 4, 4;
  one of five would shortlist, as borderline. If they return clearly fewer of the missing files: 5, 4, 5, 5, 4;
  all five would nominate, on condition that the mechanism leads the abstract. Shared reason against in the first
  case: the cause is not located, and a December index cannot stand for July's.
  Corrected in the draft: "outside our frame" is 57% of repositories, not 55% (55% have no root skill file, 2%
  are forks or invalid); the index claim now says December wherever it appears; "rebuilt rows for the whole
  frame" now says every frame repository still available; 0.626 squared is called a benchmark, since the loss is
  not independent.
  To compute before submission, from data already held (design to be logged first): (a) the share of tree-side
  mirrored and diverged names for which the dataset holds both copies, so that "finds half" and "misses 57%" are
  nested figures; (b) expected pair retention under the observed loss by copying class; (c) the three-property
  table without the five largest repositories; (d) what step B excluded as capped, by missing or held and copied
  or other; (e) coverage of all SKILL.md paths in frame repositories from the census trees.
- Census validation (2026-12-23, 08:55 MST; src/census_report.py validate), read before any census estimate, with
  the rerun for unavailable repositories still going (117,307 of 120,926 recorded: 108,619 available, 8,688
  not). Of the 2,226 first-sample repositories recorded so far, the census and the REST trees agree on available
  or not in 98.5%. Of the 2,054 available in both: same snapshot commit 99.4%, same SKILL.md paths and SHAs
  99.7%, same start-of-window tree 99.9%. The differences seen are repositories whose history changed between
  the two reads (a different commit, in a few cases no files at that commit) and one tree the REST API had
  truncated. To be repeated once the rerun ends; the paper reports the final figures.
- locate_loss.py (2026-12-23, 08:47 MST): step B stopped at size 155 of 239 on a response cut off mid-read
  (http.client.IncompleteRead); the script now retries on it and the run was resumed. Sizes already saved are
  not queried again.
- Census complete (2026-12-23, 08:50 MST): 120,923 repositories recorded (three frame names differ only in
  letter case and fall together), 108,619 available, 12,304 unavailable (10.2%), none failed. Validation
  repeated on all 2,300 first-sample repositories: available or not agrees in 97.9%; of the 2,054 available in
  both, same commit 99.4%, same SKILL.md paths and SHAs 99.7%, same start-of-window tree 99.9%.
- Census estimates, design (written before computing; src/census_report.py estimate). As logged, the census is
  complete and so replaces the sample for the headline pair; the sample stays in the paper as the design-based
  estimate made first, with its intervals, and for everything that needed content or labels. Definitions as in
  rq1_estimate.measure_repo: root skill files in the snapshot tree that are also in the start-of-window tree
  where the snapshot commit falls inside the window ("present throughout"); a file is held if the dataset has a
  row with that repository and path. Reported, unweighted over available repositories with at least one such
  file: share incomplete; the same among those with two or more; share of files held, with and without the five
  repositories with most files; share of files in those five; median share held per repository; bounds on the
  share incomplete if every unavailable repository were complete or incomplete; the number of available
  repositories with no such file. No intervals: it is a count of the frame, and its error is nonresponse and
  the snapshot rule, not sampling. Also, for the reader's point on scope: the same share of files held for
  SKILL.md files outside root agent directories in frame repositories (all paths ending in SKILL.md that do not
  match the root pattern, same present-throughout rule). Rebuilt rows: one row per SKILL.md file in the snapshot
  tree of every available repository (SHA-256 of the lower-cased repository name, path, blob SHA, root or not,
  present throughout or not, held or not).
- Census estimates, result (2026-12-23, 09:05 MST; data/private/census/estimates.json). 108,619 available
  repositories; 103,071 have a root skill file present throughout (5,548 available ones have none at the
  snapshot). Incomplete: 52.2% (sample: 53.7%, 51.2 to 56.2). If every unavailable repository were complete
  46.6%, if every one incomplete 57.3%. With two or more files: 73.0% of repositories, 71.3% of them incomplete
  (sample: 73.3%, 71.0 to 75.6). Files: 1,200,080 present throughout, 60.8% held (sample: 62.6%, 54.0 to 67.7;
  58.4% without five). The five repositories with most files have 3.0% of the files in the census (they carried
  44% of the weighted files in the sample because of their sampling weights); without them 60.3%. Median share
  held per repository 90.9% (sample 88.9%). SKILL.md files outside root agent directories in frame
  repositories: 433,622 present throughout, 70.1% held (sample: 59.3%, 43.8 to 74.2). Every census figure lies
  inside the sample's interval. Rebuilt rows: results/rebuilt_rows.csv.gz, 1,736,541 rows (58 MB), of which
  470,361 are root skill files present throughout that the dataset lacks. The file is over GitHub's 50 MB
  advisory size, so it goes to the archive and not into the repository.
- Locating the loss, result (2026-12-23, 10:15 MST; full run). Step A, 400 repositories, none refused, two at
  1,000 results: the repository-scoped query returns 87.9% of held files (79.7 to 98.5) and 85.2% of missing
  files (75.4 to 99.3); missing widely copied 82.4%, missing other 91.7%, held widely copied 77.9%, held other
  97.8%. The interim 98% fell because the two repositories at 1,000 results cannot be listed in full. Step B,
  250 files (150 missing, 100 held, all found in step A) at 239 sizes: where total_count stayed under 1,000
  (188 files), the size-restricted query returns 39.6% of the missing files (42 of 106) and 95.1% of the held
  ones (78 of 82); missing widely copied 27.0% (20 of 74), missing other 68.8% (22 of 32), held widely copied
  90.0% (36 of 40), held other 100% (42 of 42). At sizes with 1,000 or more: 38.7% of 62 files. total_count
  differed between pages in 200 of 239 queries; 39 under 1,000 returned fewer distinct results than total_count;
  incomplete_results was never flagged. So a replay in December of the dataset's kind of query fails to return
  most of the files the dataset lacks, and returns nearly all it holds, among files that are in the index.
- Follow-up on step B, design (written before computing; src/locate_loss.py mechanism). (1) Wilson intervals
  for the two main shares and the difference with a bootstrap over repositories. (2) The capped sizes split by
  missing or held and copied or other, so that the exclusion is visible. (3) For each file the size query did
  not return: does the same query return another file with the same blob SHA (the same content from another
  repository)? If most unreturned files have a returned twin, the search is returning one or a few copies of
  identical content per query. Also the number of distinct repositories returned per SHA at each size against
  the number the dataset holds for that SHA. (4) For unreturned files without a twin: whether the query's
  distinct results fell short of its total_count.
- Follow-up on step B, result (2026-12-23, 10:25 MST). (1) Sizes under 1,000 results: missing files returned
  39.6% (Wilson 30.8 to 49.1; 42 of 106, 60 repositories), held files 95.1% (88.1 to 98.1; 78 of 82, 52
  repositories); held minus missing 55.5 points (42.7 to 69.9, bootstrap over repositories). (2) At sizes of
  1,000 or more: missing widely copied 37 of 111 files (6 returned), missing other 7 of 39 (3), held widely
  copied 7 of 47 (6), held other 11 of 53 (9). (3) Every one of the 64 missing files the size query did not
  return, and each of the 4 held ones, has a twin in the results: the same query returned the same blob SHA
  from other repositories (median 88 twins for the missing ones). (4) No unreturned file lacks a twin. Only 12
  of the 64 came from queries whose distinct results fell short of total_count, so in most cases total_count
  itself leaves these copies out. (5) For widely copied content the query returns a median of 90 copies.
  Reading: for a query across repositories, code search returns some of the copies of identical content and
  not others, reports a total that agrees with what it returns, and sets no flag; a query scoped to the
  repository returns the same file. Which copies are left out is stable enough that a replay five months later
  separates the files the dataset holds from those it lacks. Not shown: why GitHub's search does this, or that
  July's index behaved the same.
- Paper (2026-12-23, 10:30 MST): every placeholder filled from the census and the locating experiment. As logged
  beforehand, the complete census now gives the headline pair (52.2% incomplete, 60.8% of files held) and the
  sample is reported beside it with its intervals; the nonresponse bounds are the census's (46.6% and 57.3%).
  The cause paragraph reports steps A and B and the twin finding. Cut to fit: the delegated-pairs variant
  (47.7%), the missed-pairs label share (54.1%), the per-product "three in ten", the closing sentence on three
  shares in the conclusion. Still to compute from the list of the sixth reading: (a), (b), (c).
- Seventh close reading (2026-12-23, 10:40 to 11:30 MST), on the draft with all results in: five readers, then
  three on the revision, and a check of every number against this log (about 190 values, none unsupported or
  stale). Scores 4, 4, 3.5, 4, 4, then 4, 4, 4; four of five, then three of three, would nominate on conditions
  that were wording or accounting. Corrected: the sample sizes per stratum were printed in the wrong order
  (collection 300, then 400, 800, 800); the conclusion used the sample's 73% beside the census's 71%; the
  first-parent check was run on the project-only subset and is now described so; "470,361" now says present
  throughout; the cause is worded as what a December replay shows (reproduces 64 of 106, July's index and the
  collection run not examined); the repository accounting is stated (120,926 frame names, three repeating
  others in letter case; 12,304 unavailable; 5,548 with no root skill file present throughout; 103,071).
  For the record: the sample's headline uses the same denominator as the census, 2,001 of the 2,083 measured
  repositories with a file present throughout (82 without, 4.1% weighted; census 5.1%). Twins among returned
  files in step B: 91 of 120 (35 of 42 missing, 56 of 78 held). At sizes of 1,000 or more: held 15 of 18
  returned, missing 9 of 44. Cut for space: the 43%/57% split of diverged names, the shares under .agents and of
  copies, the by-files-in-tree breakdown (55/87/98%), the four-group figures in the text (they stay in Fig. 1b).
- Paper (2026-12-23, 11:45 MST), after a third reading by two readers (scores 4 and 4, both would nominate; no
  wrong number found): the means of skill names now lead with the figures without the five largest repositories
  (7.8 and 5.3; 14.7 and 10.1 with them), since the census has 11.6 files per repository; the first-parent
  check is reported as the 1.35% alone, because the 0.5-point comparison was run on the project-only subset;
  the head-unchanged check (53.4%) and the 1.16 factor were cut for space. From the advisor's comments on the
  21 December version, still applicable: how the 200 and the 90 were drawn, and that the five largest
  repositories are all in the collection stratum. Not done: his request to mark each substantive pair as same
  skill or unrelated (needs both coders).
- Paper (2026-12-23, 11:55 MST): the two points readers called not fixable today are argued, not measured. (1)
  July's index: held and missing are defined by what the search returned in July, so the 55-point gap in a
  December replay is itself the evidence that the omission is stable; stated in the cause paragraph. (2) The 57%
  of repositories outside the frame: the omission depends on content and size and not on path, and the dataset
  lacks 30% of non-root SKILL.md files in frame repositories (census), so the rest is expected to be exposed;
  stated as an expectation in the discussion. Cut for space: the symlink limitation.
- Outside the frame, design (2026-12-23, 11:00 MST; written before any tree is read). Readers' standing
  objection is that the frame is 43% of the dataset's repositories. Population: every repository in the dataset
  that is not in P1 (282,200 minus 120,926 = 161,274; forks included, since the dataset lists them). Sample:
  2,000 by simple random sampling, seed 20261224, names sorted before drawing (src/frame_census.py run
  --outside 2000; output data/private/census/outside_v1.jsonl; same git route and snapshot rule as the census).
  Measure (src/census_report.py outside): files whose name is SKILL.md in any letter case, anywhere in the tree
  at the snapshot commit and present throughout the window; a file is held if the dataset has a row with that
  repository and path. Reported, unweighted: repositories unavailable; available repositories with no such
  file; among the rest, share incomplete and share of files held, each with a 95% interval from 2,000 bootstrap
  resamples of repositories; the same without the five repositories with most files; bounds for the share
  incomplete if every unavailable repository were complete or incomplete. Reading fixed in advance: this
  population is conditional on the dataset holding some SKILL.md file of the repository, as the frame is on a
  root skill file, so the figures again favor the dataset. Whatever the result, it is reported in one sentence
  of the discussion in place of the argument written this morning.
- Figure and table (2026-12-23, 12:10 MST). Fig. 1 now has (a) share of files missing by size and copying (the
  S10 margins, as before) and (b) the replay: share of files the size query returned, by held or missing and by
  copying, with 95% Wilson intervals: held other 100% (91.6 to 100; 42 of 42), held widely copied 90.0% (76.9 to
  96.0; 36 of 40), missing other 68.8% (51.4 to 82.0; 22 of 32), missing widely copied 27.0% (18.2 to 38.1; 20
  of 74). The histogram of per-repository coverage (old panel a) is dropped; its figures stay in the text.
  Table I: shorter caption, intervals in a smaller size so the columns no longer touch, no change to any value.
  The symlink limitation is back in.
- Outside the frame, result (2026-12-23, 12:35 MST; src/census_report.py outside; 2,000 repositories read with
  no failures). Unavailable 185 (9.2%); available 1,815, of which 61 have no SKILL.md present throughout; 1,754
  measured. Incomplete: 34.9% (32.7 to 37.1); 31.6% to 41.2% if every unavailable repository were complete or
  incomplete. Files present throughout: 18,108, of which the dataset holds 74.9% (67.8 to 80.5); without the
  five repositories with most files (1,518, 1,326, 798, 421, 395) incomplete 34.8% and held 77.4%. Two or more
  files: 54.5% of repositories, 64.0% of them incomplete; median two files per repository. So the loss is not
  confined to the frame: it is present in the other 57% of the dataset's repositories at a lower rate (about a
  third incomplete against half; a quarter of files missing against four in ten). The paper's discussion
  reports this in place of the argument from path-independence.
- Census means of skill names, design (2026-12-23, 12:50 MST; written before computing; src/census_report.py
  names). A reader noted that the sample's mean of 14.7 names in the tree exceeds the census's 11.6 files per
  repository, which cannot be: the sample mean is inflated by five heavily weighted repositories. The census
  gives the frame's values without sampling error. Same definitions as rq1_estimate.catalog (a name is the
  lower-cased skill folder of a root skill file); tree side on files present throughout, dataset side on the
  dataset's rows for the repository, over the 103,071 measured repositories, unweighted: mean names per
  repository from each source, their ratio, the share of repositories with six or more names from each, and
  mirrored names per 100 repositories from each. These replace the sample's levels in the text where they
  differ; Table I stays the sample's, labelled as such.
- Census means of skill names, result (2026-12-23, 12:55 MST; 103,071 repositories). Mean names per
  repository: tree 9.54, dataset 6.18 (dataset over tree 0.648; tree over dataset 1.544; sample 0.68 and 1.47).
  Six or more names: tree 36.1%, dataset 23.6% (sample 34.9 and 23.9). Mirrored names per 100 repositories:
  tree 109.9, dataset 51.9, ratio 0.472 (sample 82.7 and 33.5, 0.40, interval 0.33 to 0.50). Diverged names per
  100: tree 26.9, dataset 15.2, ratio 0.564 (sample 0.50, 0.38 to 0.61). Repositories with a mirrored name:
  tree 11.4%, dataset 8.4%, ratio 0.744 (sample 10.3 and 7.7, 0.75). Mirrored names diverged: tree 24.5%,
  dataset 29.3% (sample 17.7 and 21.8). Every census ratio lies inside the sample's interval. The sample's
  levels of the means (14.7 and 10.1) were inflated by five heavily weighted repositories; the paper now gives
  the census means and drops the sample's mean row from Table I. With the census rate of files held (60.8%),
  independent loss would leave 37% of pairs; the dataset shows 47% as many mirrored names as the trees.
- GitHub's documentation of its code search (About GitHub Code Search, Limitations; page read 2026-12-23 from a
  copy stored 2026-11-02) states that when a path search matches a file that exists in several repositories
  with similar content, only a few of those files are shown and the rest sit behind "Show identical files".
  The page describes the web interface and does not mention the REST endpoint. This is the documented behaviour
  closest to what the replay found; the paper cites it and no longer says the rule is unknown.
- Step B as a two-by-two (2026-12-23, 13:20 MST; from the follow-up figures above, no new computation). Among
  the 188 files at sizes under 1,000 results: the query also returned the same content from another repository
  for 159 (99 missing, 60 held) and left out 68 of them (64 missing, 4 held); it returned no other copy for 29
  (7 missing, 22 held) and left out none. The paper states it this way.
- Eighth close reading (2026-12-23, 12:40 to 13:20 MST): number check of about 290 values against this log, no
  mismatch, nothing stale (the archive DOI, 10.5281/zenodo.25553675, reserved on 22 December, is recorded here
  for the first time). Five readers: scores 4, 4, 4, 4, 4; all would nominate on conditions of wording. Changes:
  GitHub's documented collapsing of similar files is cited; the census means replace the sample's in the text
  and the mean row leaves Table I; step A's condition (two or more files) is stated; the conclusion no longer
  generalises to "any dataset"; the contributions sentence, the crowding sentence and the head-unchanged check
  were cut for space.
- Paper stable (2026-12-23, 13:50 MST). Confirming round of three readers (scores 4, 4, 4; two would nominate,
  one conditional) and a last errors-only reader (4; would nominate) found no wrong number; their points were
  wording and labels, all applied: the abstract's 95% and 40% are stated for sizes under 1,000 results;
  "incomplete flag never set" replaces "no sign"; census figures are marked; the outside-frame comparison is
  like for like (74.9% of files held outside the frame against 63% of all SKILL.md files in frame repositories,
  from the census: 60.8% of 1,200,080 root files and 70.1% of 433,622 others); "rebuilt rows for the frame"
  now reads "rebuilt rows". Not settled: whether the repository removed in v1.1 is in the census.
  Still to do before submission: Zenodo record must show no author (sandbox test), deposit and publish, pull
  request for all uncommitted work, tag, HotCRP title, abstract and PDF.
- Paper revised after an outside reader's comments (2026-12-23; 45 marginal comments, treated as the
  priority). His main point: the paper did not say why the loss matters. Changes: the introduction now opens
  with what the dataset is for (its authors offer it for research on reuse, maintenance and security; it is a
  dataset of the MSR 2027 Mining Challenge, whose call is now cited) and states the findings in those terms;
  definitions of skills, root skill files and the dataset moved to the background section; each method choice
  gives its reason (why stratify, what the weights are, why the bootstrap, why 90 pairs were labeled); the
  results open with a roadmap; the outside-the-frame sample is introduced in the method and reported as a fourth
  check; the exploratory subsection says why file size is examined; the discussion is prose; the conclusion
  begins with what was done. To make room, cut from the text (all remain in this log): the dropped
  project-only rule and its 200 validation labels (kappa 0.64, 18%), the median share held per repository, the
  estimate without the five largest repositories, the standardized gap by repository size (37.5), the
  total_count detail (52 of 64) and the capped sizes (15 of 18, 9 of 44) in the replay, the independence
  benchmark (37%), the sample row for six or more names, and the row counts of the repair check (30,033 and
  21,675). No number changed. New figures in the text, all from this log: 161,274 repositories outside the
  frame; "at most 34%" of rows in the frame (100 minus the 66% held by repositories with no root skill file).
  The acknowledgment's statement now covers all sections. Not changed, with reasons: the heading "Acknowledgment" (IEEE
  asks for the AI disclosure there); the term "present throughout" (it is used through the results).
- Coder files checked before release (2026-12-23): the eight label files hold only an id, a label and free-text
  notes; no personal name, repository name, URL or path in any. One file is in Windows-1252 encoding (curly
  quotes and ellipses in notes) and is left as its coder saved it.
- Copies across repositories, design (2026-12-23; written before computing; src/census_report.py
  copies, from results/rebuilt_rows.csv.gz alone). Readers of the revised draft note that the paper argues from
  reuse across repositories but measures it only through "widely copied" as judged from the dataset (10 or more
  other repositories in the dataset), in the sample. The census trees allow a measure that does not depend on
  the dataset: for each content (blob SHA) of a root skill file present throughout, the number of census
  repositories that carry it. A repository carries a content if it has at least one such file with that SHA;
  the dataset shows the pair if it holds at least one of those files. Reported: the share of (repository,
  content) pairs the dataset shows, by the number of census repositories carrying the content (1, 2 to 9, 10 to
  99, 100 or more), with the number of contents and pairs in each band; and, for the 100 contents carried by the
  most repositories, the pooled share of carrying repositories the dataset shows and the median over the 100.
  No intervals (census). Fixed in advance: whatever the direction, the banded shares go into the discussion in
  place of the sample's 58.7% clause.
- Copies across repositories, result (2026-12-23, after the design entry above; census, from results/rebuilt_rows.csv.gz).
  501,640 contents and 1,016,815 (repository, content) pairs; the dataset shows 63.5% of the pairs. By the
  number of census repositories carrying the content: 1 repository, 427,516 contents and pairs (42.0% of pairs),
  84.6% shown; 2 to 9, 61,103 contents, 193,965 pairs (19.1%), 78.8% shown; 10 to 99, 12,452 contents, 276,141
  pairs (27.2%), 41.6% shown; 100 or more, 569 contents, 119,193 pairs (11.7%), 13.7% shown. The 100 most
  carried contents are in 271 to 2,869 repositories each; the dataset shows 9.5% of the carrying repositories
  pooled (median over the 100: 9.7%). So the loss grows with reuse, measured from the trees alone: for content
  in 100 or more repositories the dataset shows about one carrying repository in seven. This replaces, in the
  paper, the sample's 58.7% / 23.4% split and the 63% share, which depended on "widely copied" as judged from
  the dataset; Fig. 1a now shows the four census bands.
- Replay, independent units (2026-12-23): the 188 files at sizes under 1,000 results come from 181 distinct
  sizes (queries), 182 distinct contents and 96 repositories (missing: 106 files, 102 sizes, 102 contents, 60
  repositories; held: 82 files, 80 sizes, 81 contents, 52 repositories).
- For the record: the challenge call (2027.msrconf.org/track/msr-2027-mining-challenge, read 2026-12-23) says
  the challenge features two datasets, GitSkills and SpecMine, and that skills have no central registry or
  package manager and spread by direct copying between repositories. The rebuilt rows count 1,736,541 files at
  the snapshot commit: 1,200,080 root skill files present throughout, 433,622 other SKILL.md files present
  throughout, and 102,839 files not present throughout (by subtraction). Among the paired figures in the paper,
  every census value lies inside the sample's interval except the difference in diverged names per 100
  repositories (census 26.9 minus 15.2 = 11.7; sample 7.3, 5.1 to 10.2); the ratios agree (0.56 inside 0.38 to
  0.61). Shares of repositories agree closely (mirroring: 11.4% and 8.4% census, 10.3% and 7.7% sample) while
  counts of names per 100 repositories are higher in the census (109.9 and 51.9 against 82.7 and 33.5).
- Ninth close reading (2026-12-23), on the draft revised for the outside reader: number
  check of about 310 values, no mismatch, nothing stale; six readers, scores 4, 4, 4, 4, 4, 4; one "yes,
  borderline", five conditional. Conditions: say which figures are census; word "47%" as a ratio of counts,
  not as recall; state that the replay covered 250 files and did not rerun the mining; measure reuse across
  repositories directly (done above); explain the totals in the package.
- Final text (2026-12-23, 15:56 MST). Changes to the paper after the ninth close reading. The abstract,
  introduction, results and conclusion give the census shares by the number of repositories carrying a content
  (85% and 14%, rounded from 84.6% and 13.7%); Fig. 1a shows the four census bands and Fig. 1b the replay.
  "47% as many" replaces "finds 47%". The abstract says the replay "points to" code search, and the limitations
  say that it covered 250 files (188 at sizes under the cap) and did not rerun the mining. The results say that
  the census figures of sections IV-A and IV-B lie inside the sample's intervals. Cut for space: the sentence
  citing Gao et al. (the reference leaves the list; 22 references remain, cited in order), the 1,736,541 total,
  the sample's 58.7% / 23.4% split and 63% share (replaced by the census bands), and "Five disagreements were
  settled together". Correction to the list of cuts above: the total_count detail (52 of 64) stays in the paper.
- Tenth close reading (2026-12-23), on the final text. Number check: 342 values (239 distinct) and the 16
  coordinates of Fig. 1, no mismatch, none in the body without support. Errors-only reader: no numerical error,
  score 4, conditional on the archive being public and anonymous at review; its wording points were applied.
  Section II no longer uses "census" before its definition ("the 103,071 repositories we later measured"). The
  per-product count is described as what Table I reports: repositories that mirror a name, for three products.
  "Without a commit before the snapshot" now reads "before the end of the window". The first-parent figure
  (1.35%) is marked as the sample's. "About 70%" points to Table I. The abstract's release sentence names the
  120,926 repositories. The conclusion no longer says "with no flag": total_count exceeded the results returned
  for 12 of the 64 missing files left out, and only incomplete_results was never set. The reason offered for
  the sample's lower counts of names ("a few very large repositories dominate them") had no support in this log
  and is removed; the text now says that the sample's ratios agree with the census (see the census means entry).
  Layout: 5 pages, body and acknowledgment end on page 4.
- Eleventh close reading (2026-12-23), five readers on the final text (methods, domain, consistency, award,
  first-time): scores 4, 4, 4, 4, 4; one "shortlist, narrowly", four conditional. All five note the same two
  points. (1) The abstract's release sentence said "each of the 120,926 repositories still available"; the rows
  cover the 108,619 available ones (an error introduced in the final text). (2) Table I's counts of names per
  100 repositories (trees: 82.7 mirrored, 14.6 diverged) are lower than the census's (109.9, 26.9) with no
  reason given, and the census difference in diverged names (11.7) lies above the sample's interval (5.1 to
  10.2). Other points: the replay isolates search across repositories, not size-partitioning as such; "skills
  kept for several agents" should say skill names in two or more agent directories; Fig. 1a gives no group
  sizes; the conclusion says "the repositories it lists" for the frame.
- Sample and census counts of names, reconciliation, design (16:07 MST, 2026-12-23; written before computing;
  src/census_report.py reconcile). From the census reads (data/private/census/trees_v2.jsonl), the dataset rows
  (data/interim/slim), the frame (data/interim/working_set.parquet, strata as in src/rq1_tree_sample.py) and the
  sample's per-repository table (data/private/rq1/per_repo.csv), with the rules of `names`. (a) Same
  repositories, two reads: for the sampled repositories with a root skill file present throughout in both
  reads, the share whose mirrored and diverged counts (tree side, dataset side) are equal between the REST read
  and the census read, and the weighted estimates per 100 repositories from each read with the sample's
  weights. (b) Concentration: the share of the census's tree-side mirrored names, and of its diverged names,
  held by the 10, 100 and 1,000 repositories with the most, and the largest count. (c) Sampling distribution:
  2,000 stratified samples drawn without replacement from the frame with the sample's allocation (300, 400,
  800, 800), seed 20261223, each measured from the census reads and weighted as the sample was (stratum size
  over repositories available in the draw; ratios over repositories with a file present throughout); for
  mirrored and diverged names per 100 (tree, dataset), their differences and ratios: the 2.5th and 97.5th
  percentiles over the 2,000 samples, and the percentile at which the real sample's estimate falls. Fixed in
  advance: if (a) shows the two reads agree and (c) puts the sample's estimates inside the range, the paper
  says the gap is the sampling variation of a count that a few repositories dominate, with the figure from
  (b); if (a) shows the reads differ, the paper reports that instead. In either case the paper states that the
  census difference in diverged names lies above the sample's interval. No change to any estimate in Table I.
- Sample and census counts of names, reconciliation, result (16:09 MST, 2026-12-23; src/census_report.py
  reconcile; a first run stopped at step (c) on a missing parquet reader and was rerun with the frame read
  through DuckDB, steps (a) and (b) unchanged). Departure from the design, found on reading (a): the tree
  columns of per_repo.csv count every root skill file at the snapshot, not only files present throughout, so
  they are not the quantities of Table I (S17, src/spread_checks.py example). The like-for-like comparison is
  therefore the census read of the sampled repositories against Table I, and the percentile in (c) is that of
  the census read of the real sample, which is measured as the redraws are.
  (a) Of the 2,001 sampled repositories with a file present throughout in the REST read, 1,957 also have one in
  the census read. Dataset-side counts are equal in 100.0% of them (mirrored and diverged). Tree-side counts
  from per_repo.csv (all snapshot files) are equal in 98.3% (mirrored) and 99.2% (diverged). Weighted per 100
  repositories from the census read of these 1,957, files present throughout: tree mirrored 83.3, tree
  diverged 14.9, dataset mirrored 31.2, dataset diverged 7.4. Table I (2,001 repositories): 82.7, 14.6, 33.5,
  7.3. The two reads agree on the same repositories.
  (b) In the census (103,071 repositories), 11,700 repositories have a mirrored name in their tree and 4,697 a
  diverged one. Mirrored names: 113,310 in all (109.9 per 100); the largest repository has 1,442; the 10, 100
  and 1,000 repositories with the most hold 4.5%, 14.5% and 49.4%. Diverged names: 27,765 (26.9 per 100);
  largest 319; 5.5%, 24.1% and 71.2%.
  (c) Strata of the frame (frame; available; with a file throughout): one directory and one name 46,715;
  42,279; 39,538. One directory, two or more names 48,746; 43,727; 41,849. Two or more directories 9,721;
  8,648; 8,278. Collection 15,744; 13,967; 13,408. Frame value weighted by stratum for the unavailable: tree
  mirrored 111.0, tree diverged 27.2, dataset mirrored 52.5, dataset diverged 15.4. Over 2,000 redraws of the
  design (2.5th percentile; median; 97.5th; then the real sample's census-read estimate and its percentile):
  tree mirrored 82.9; 108.4; 163.6; sample 83.3 at 2.8. Dataset mirrored 36.5; 50.8; 83.5; sample 31.2 at
  0.2. Mirrored, tree minus dataset 42.2; 57.2; 82.1; sample 52.1 at 28.8. Mirrored, dataset over tree 0.37;
  0.47; 0.59; sample 0.38 at 2.9. Tree diverged 17.4; 26.5; 40.5; sample 14.9 at 0.3. Dataset diverged 9.1;
  14.7; 26.3; sample 7.4 at 0.2. Diverged, tree minus dataset 6.7; 11.4; 18.6; sample 7.6 at 7.2. Diverged,
  dataset over tree 0.42; 0.56; 0.71; sample 0.49 at 16.1.
  Reading. The reads agree, so the gap between Table I and the census is in which repositories were drawn. The
  counts are concentrated (1% of repositories hold half of the mirrored names), the design's sampling range for
  the levels is wide (83 to 164 for tree-side mirrored names), and the real sample is a low draw: at the edge
  of that range for tree-side mirrored names and below it for dataset-side mirrored names and for diverged
  names (percentiles 0.2 to 2.8). Its differences and ratios fall inside their ranges (percentiles 2.9 to
  28.8). This does not fit either branch fixed in advance cleanly: the paper says that the sample is a low
  draw of a concentrated count, gives the range and the concentration, and states that the census difference
  in diverged names (11.7) lies above the sample's interval (5.1 to 10.2), whose bootstrap is too narrow for
  such a count. The census figures remain the paper's headline for RQ2; Table I is unchanged.
- Text as submitted (16:19 MST, 2026-12-23), after the eleventh close reading and a last errors-only read and
  number check (about 357 values and the 16 figure coordinates; no value differs from this log). Changes:
  the abstract's release sentence names the 108,619 of the 120,926 repositories still available; the RQ2
  quantity reads "skill names in two or more agent directories" in the abstract, introduction, results and
  conclusion (section IV-E is titled "A worked example, mirrored skills"); section IV-E gives the
  reconciliation above (the 1,000 repositories with the most hold 49% of the census's mirrored names; 2,000
  redraws give 83 to 164 per 100 in the trees; the census read of 1,957 sampled repositories gives 83.3 against
  Table I's 82.7, and their diverged and dataset-side counts fall below the redraws' ranges; the census
  difference in diverged names, 11.7, lies above the sample's interval); "finds 74%" and "finds about 70%"
  now read "shows 74% as many" and "about 70% as many", since both are ratios of shares, not recall; Fig. 1's
  caption gives the shares of pairs in the four groups (42%, 19%, 27%, 12%) and the under-1,000-results
  condition; the conclusion names the frame and says "code search across repositories" where it said
  "size-partitioned code search", since the replay contrasts a search inside one repository with a search
  across repositories; "which we did not examine" reads "which we could not observe" (the run records in the
  dataset were analysed on 2026-12-22, the collection run itself was not); the repair sentence says
  the 99.3% and 97.9% are from rows rebuilt from the sample's REST trees (src/repair.py), not from the census
  script that made the released rows. One reference added, cited in section II for exact file copies being
  common across non-fork GitHub projects: Lopes et al., DejaVu, Proc. ACM Program. Lang. 1 (OOPSLA), 2017,
  doi 10.1145/3133908 (Crossref record and abstract read 2026-12-23; no correction or retraction notice);
  23 references, cited in order. Cut for space: "A diverged name is thus rarely a formatting accident", the
  opening line of section IV-C, the sentence on GitHub's web interface at the end of IV-C (its content is in
  section II), and several clauses. Layout: 5 pages, body and acknowledgment end on page 4.
- Correction (2026-12-23): the share of occurrences that are valid skills is 3,385,119 / 3,797,117 = 89.15%,
  which rounds to 89.1%; Run 1 of 2026-10-06 printed 89.2% and the paper carried it. The paper now says 89.1%.
  No other figure depends on it.
- Archive check (16:39 MST, 2026-12-23). A trial archive of the tree (without paper/ and the files listed below)
  was scanned for author names, handles, addresses, the repository's address, absolute paths and tokens: none
  found. The same files were scanned for every repository name in the dataset (282,191 distinct names in
  data/interim/slim). Names found and removed: two in this log (an example in Run 1's correction and the
  repository used to check that file_sha is the git blob SHA), one in a comment of src/fetch_trees.py, and the
  largest_repo field of docs/working-set-v1/thresholds.json, which results/working_set_thresholds.json already
  omits. One name remains by design: a skill description in the calibration files mentions a repository, and
  that text is public front matter. Left out of the archive: paper/, labelling/getting-started.md, the planning
  documents (docs/plan.md, project-history.md, decisions.md, proposal.md, reproduction-feedback.md) and
  docs/research-brief.md, which cites an issue thread by repository name. The four parquet files under
  pilot/collide/out hold numeric library ids and no names. README.md rewritten for the submitted paper: it
  described the earlier draft (old title, old tables, no census or rebuilt rows) and said the coders' notes were
  not included, which stopped being true on 2026-12-23. It now states that the three scripts pinned to the
  v1.0 Hugging Face revision fail as written, since that revision is no longer served.
- Before the commit (2026-12-23): README.md no longer gives the paper's title, since the repository is public and
  the paper is under double-anonymous review; an MIT license is added (LICENSE), with the copyright holder given
  as "The authors of this replication package" until the review ends. To do after the decision: put the
  authors' names in LICENSE and the title in README.md; point src/body_scan.py, src/size_test.py and
  src/siblings_check.py at a dataset revision that is still served (or at the Zenodo archive of v1.0) and test
  them; restore the documents left out of the archive if wanted.
