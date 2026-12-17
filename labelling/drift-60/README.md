# Drift check: 60 pairs of mirrored skill copies

Purpose: measure how many diverged mirrored skills would make two agents act differently. Design in
`docs/runlog.md`, "Drift check: design" (2026-11-30). Each pair is one skill kept under the same folder name in two
agent directories of one repository, whose two copies differ in their body text, not only in formatting or front
matter (those were classified automatically). Two coders label all 60 independently.

Version 2 (2026-12-01): ordered decision steps, a tie-breaker, rules for long and short diffs, translations for
the four pairs whose changed lines are mostly not in Latin script, and five practice pairs to label together first.
The labels and their definitions are unchanged.

Version 3 (2026-12-16, after the practice pairs and before any of the 60 is labelled): rules for invocation syntax,
for pointers to other skills and files, for front matter, for steps that differ because the agents differ, and for
what coders may look up. The labels and their
definitions are unchanged.

## Files

- `sheet.csv`: blank sheet (`sid`, `label`, `notes`). Copy it to `coder-a.csv` or `coder-b.csv` and fill in your copy.
  Do not edit `sheet.csv`.
- `material/<sid>.md`: what you read for each pair: the folder name, the two agent directories compared, and a
  unified diff. Lines starting with `-` are only in the first copy, lines starting with `+` only in the second; line
  endings and trailing spaces are already normalised. Not committed, because it quotes skill text.
- `material/practice/p1.md` to `p5.md`: five practice pairs from outside the 60. Label these **together** before
  starting, to check that we read the guide the same way; they are not used in any result. If the practice shows
  a rule is unclear, the guide is changed (and the change logged) before either of us labels the 60.
- Labels stay on your own machine until both coders have finished. Do not open the other coder's file or
  `data/private/drift/` before then. Judge from the material only; do not look the repository up.
  You do not need to know any agent's conventions. If you cannot tell whether a changed token is agent syntax, you
  may read that agent's official documentation (never the repository, its skills or the files a copy points to);
  write `docs` in `notes` when you did.

## The question

**If an agent followed one copy instead of the other, would it do something different?**

| Label | Answer |
|---|---|
| `substantive` | Yes. A step, command, rule, condition, scope or example that changes what is done is added, removed or changed. |
| `adapted` | Only because of where it runs. The same steps, rewritten for a different agent or location: tool names, product names, paths, invocation syntax (for example `.claude/` against `.agents/`, or "the Bash tool" against "a shell command"). |
| `cosmetic` | No. The same meaning: wording, typos, formatting, an order that has no effect, links, metadata. |

A pair with differences of several kinds takes the most serious label: `substantive` before `adapted` before
`cosmetic`.

## How to decide

Work through the steps in order and stop at the first one that settles it.

1. **Read every changed line** (`-` and `+`). Where the changed lines are not in English, the material has a DeepL
   translation below the diff; read both, and do not translate anything yourself.
2. **Does any changed line tell the agent to do something different?** A step, command, file, rule, condition,
   threshold, version, default value or example that changes what is done is added, removed or changed. Yes:
   `substantive`, even if everything else is cosmetic.
3. **Otherwise, are the changes names and places for a different agent?** Tool names, product names, paths,
   directory names, invocation syntax, with the same steps. Yes: `adapted`.
4. **Otherwise:** `cosmetic`.

If you are still torn, use the tie-breaker: **imagine running both copies on the same request in the same
repository. Would the commands run, the files written or the answer given differ in anything other than names and
paths?** Yes: `substantive`. Only names and paths: `adapted`. No: `cosmetic`. Write the label you did not choose,
and why, in `notes`.

**Long diffs** (more than about 100 changed lines, or a diff cut at 400 lines): you do not need to read every line.
Skim for the first changed line that meets step 2; one is enough for `substantive`. Label `cosmetic` or `adapted`
only after checking that no changed line meets step 2. If one copy is a different skill altogether, or a full
rewrite, it is `substantive`.

**Short diffs** (a few changed lines): read each one closely. A single changed number, flag, path or word such as
"never" or "always" can be `substantive`.

## In-between cases, decided

| Kind of difference | Label |
|---|---|
| A step or command added to one copy only | `substantive` |
| A different version number, model name, threshold or default value | `substantive` |
| An extra or missing example that shows a different way of doing the task | `substantive` |
| An example reworded but showing the same thing | `cosmetic` |
| The skill's own description changed only in the body heading or an introductory sentence with the same meaning | `cosmetic` |
| A path or tool name changed to fit the agent that reads that directory | `adapted` |
| One copy is a stub or placeholder and the other has the full instructions | `substantive` |
| The same skill or command name invoked with a different prefix or wrapper (`/run-tests` in Claude Code, `$run-tests` in Codex, `@run-tests`, "use the run-tests skill") | `adapted` |
| Steps written out in one copy are replaced in the other by a pointer to a skill, command or file whose content the material does not show ("use the deploy skill", "see docs/release.md") | `substantive`; write `delegated` in `notes` |
| A pointer in both copies, to the same thing under each agent's own name or path (`.claude/rules/x.md` against `.agents/rules/x.md`, `CLAUDE.md` against `AGENTS.md`) | `adapted` |
| Both copies hand the same side case to something else, and one names it where the other describes it ("use the available PR review workflow" against "use the `codex-review` skill") | `adapted` |
| The agent addressed or named differently ("YOU (Codex)" against "YOU (Claude)") | `adapted` |
| The steps themselves differ because one agent has a feature the other lacks (a subagent in one copy, done inline in the other; a hook against a manual step) | `substantive`: the reason for a difference does not matter, only whether the steps map one to one |
| Front matter: quoting or key order only (`name: "x"` against `name: x`) | `cosmetic` |
| Front matter: a `description` that would make the skill load for different requests | `substantive` |
| Front matter: a `description` reworded with the same meaning; `license`, `compatibility`, `version`, `metadata` | `cosmetic` |
| Front matter: fields that change what the agent may do (`allowed-tools`, `model`, `disable-model-invocation`) | `substantive` |

Why a pointer is `substantive`: the question is what an agent following this copy would do, and a copy that hands
the steps to something we cannot read no longer gives them. Do not assume the target is equivalent, and do not look
it up. The `delegated` note lets us report how many labels rest on this rule.

Do not use: which copy looks newer or better, or how large the diff is.

Every pair was chosen because its body differs, but the diff also shows front-matter lines. Judge the whole diff:
the front matter decides when a skill is loaded, so it counts.

There is no "unsure" label. Pick one with the tie-breaker and say what you were torn between in `notes`.

## Notes column

Write a note when you were unsure, when the diff was cut off, or when the difference is a whole rewrite. Keep it to
a few words.

## Afterwards

`uv run python src/drift_check.py agreement` computes Cohen's kappa and the weighted share of each label. Settle
disagreements together in `resolved.csv` (`sid,label`) and rerun for the reported figures.
