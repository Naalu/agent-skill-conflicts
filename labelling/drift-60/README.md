# Drift check: 60 pairs of mirrored skill copies

Purpose: measure how many diverged mirrored skills would make two agents act differently. Design in
`docs/runlog.md`, "Drift check: design" (2026-11-30). Each pair is one skill kept under the same folder name in two
agent directories of one repository, whose two copies differ in their body text, not only in formatting or front
matter (those were classified automatically). Two coders label all 60 independently.

## Files

- `sheet.csv`: blank sheet (`sid`, `label`, `notes`). Copy it to `coder-a.csv` or `coder-b.csv` and fill in your copy.
  Do not edit `sheet.csv`.
- `material/<sid>.md`: what you read for each pair: the folder name, the two agent directories compared, and a
  unified diff. Lines starting with `-` are only in the first copy, lines starting with `+` only in the second; line
  endings and trailing spaces are already normalised. Not committed, because it quotes skill text.
- Labels stay on your own machine until both coders have finished. Do not open the other coder's file or
  `data/private/drift/` before then. Judge from the material only; do not look the repository up.

## The question

**If an agent followed one copy instead of the other, would it do something different?**

| Label | Answer |
|---|---|
| `substantive` | Yes. A step, command, rule, condition, scope or example that changes what is done is added, removed or changed. |
| `adapted` | Only because of where it runs. The same steps, rewritten for a different agent or location: tool names, product names, paths, invocation syntax (for example `.claude/` against `.agents/`, or "the Bash tool" against "a shell command"). |
| `cosmetic` | No. The same meaning: wording, typos, formatting, an order that has no effect, links, metadata. |

A pair with differences of several kinds takes the most serious label: `substantive` before `adapted` before
`cosmetic`. Decide from what the diff shows; if a change might matter but you cannot tell, ask whether an agent
reading the new line would act differently, and write the doubt in `notes`.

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

Do not use: which copy looks newer or better, or how large the diff is.

## Notes column

Write a note when you were unsure, when the diff was cut off, or when the difference is a whole rewrite. Keep it to
a few words.

## Afterwards

`uv run python src/drift_check.py agreement` computes Cohen's kappa and the weighted share of each label. Settle
disagreements together in `resolved.csv` (`sid,label`) and rerun for the reported figures.
