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

CORRECTION to Run 1 item 5. Reading 60 retired-model mentions in context showed one repository (ssrjkk/claude-skills)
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
- file_sha in GitSkills is the git blob SHA (checked on wilsonfreitas/awesome-quant: e7ef43ac... and 1ea12159...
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
