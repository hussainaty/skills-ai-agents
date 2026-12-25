---
name: skill-eval
description: Measures whether a skill actually helps by running its eval cases with the skill and without it (same model, same prompt, at least 3 runs each, in an isolated home so personal skills and CLAUDE.md cannot leak in), scoring with free deterministic checks, and reporting the lift per case. Checks the bench first with a lift skill and a placebo skill. Use before adding or keeping a skill in any repo, when a skill seems not to work, or when the user asks whether a skill is worth it.
metadata:
  short-description: With/without test bench for skills
---

# Skill eval

Most skills that look useful do not change what the model does. Studies of agent skills
(SkillsBench, arXiv 2602.12670; OpenSkillEval, 2605.23657) found many popular skills gave little
or no lift. The only way to know is to run the same task with and without the skill and count.

This skill is a thin layer over `claude plugin eval`, which already does the hard part:
- It runs every case in two arms: with the skill, and a no-skill baseline.
- Each run gets a throwaway home and working folder, so the user's own skills, CLAUDE.md, hooks,
  MCP servers and memory are absent in both arms.

## Write the cases

Put an `evals/` folder inside the skill folder, with one folder per case:

```
my-skill/
  SKILL.md
  evals/<case>/prompt.md        frontmatter: runs, max_turns, allowed_tools
  evals/<case>/graders/*.md     one check per file
```

Rules that make the number mean something:
1. **Ask for what the skill teaches, not what any model already knows.** If the baseline also
   passes, the case measures nothing; the summary flags this as "too easy".
2. **Score with free checks, not a judge.** Use `file_exists`, `regex` (point `target` at a file with
   `{source: file, path: <name>}`; the plain `files` target did not match in testing), `tool_used`
   and `tool_order`. Use an `llm` grader only for what no pattern can catch.
3. **Plant the defects.** For a checking skill, the case input holds known problems and the graders
   check each one was found by its exact identifier. Add one clean input that must stay clean.
4. **Same prompt in both arms.** Don't name the skill in the prompt.
5. **At least 3 runs per arm.** Agent runs vary; one run proves nothing.

## Run

```
python scripts/skill_eval.py calibrate                         # once per model or Claude Code update
python scripts/skill_eval.py run path/to/my-skill --allow-tools Write
```

`calibrate` runs two built-in skills:
- `cal-lift` holds a house rule the model cannot know. It must show lift.
- `cal-placebo` is about cooking pasta. It must show none.

If either fails, the bench is leaking or the checks are broken. Fix that before trusting any number.

**Safe defaults:**
- Reports stay local (`--no-publish`), and results go to a temp folder, not the repo.
- Every run has a cost ceiling (`--max-cost`, default $1.00). haiku is the default model; pass `--model` to test the model that will really use the skill.
- Tools beyond read-only must be granted by name (`--allow-tools Write Bash`). Never use skip-permissions flags.

## Read the result

| Verdict | Meaning | Do |
|---|---|---|
| helps | At least one more passing run in three than without the skill | Keep the skill; record the numbers in its README row |
| no measurable lift | Within noise of the baseline | Sharpen the case, or cut the skill |
| too easy | Passes without the skill | Rewrite the case around what only the skill knows |
| hurts | Worse than without | Find what the skill makes the model do wrong |
| unclear | Between noise and lift | Add runs (`--runs 6`) or sharper checks |

Report the numbers as they came out, with cost and run count. A skill with no lift is a finding, not a failure to hide.

## Measured

- Calibration on 2026-12-24 with haiku, 3 runs per arm: cal-lift +1.00 (3 of 3 vs 0 of 3), cal-placebo 0.00. Cost was about $0.015 per skill.
- Unit tests (`tests/`) use a fake runner and never call a model, so CI stays free.
- **Windows limit:** `plugin eval` refuses any case that grants Bash or PowerShell, because it can't sandbox a shell on Windows. The refused run shows as an error, and this script marks the whole result **invalid** rather than reading a score from it. Measure shell-using skills on Linux or macOS; read-only and Write-only cases run anywhere.
- **First real results:** two security skills scored "too easy" on read-only cases (1.00 with and without). A read-only case can't run a skill's scripts, so it tests only the skill's text; don't report it as the skill's lift.
- **Twelve skills measured on Linux (2026-12-25, haiku, calibration passed):** three gave better answers (`sheet-metal-bend`,
  `printability-check`, `agent-and-mcp-safety`). Nine made no difference to the result, because the model solved the case
  without them; two of those were at least twice as fast (`backtest-leakage-guard`, `qasm-verify`), and `structural-precheck`
  only added its safety reminder. Each skill's numbers are in its own `SKILL.md`.
- **Read every miss before reporting a gain.** In the first round `circuit-rules` seemed to help (9 of 9 against 4 of 9); the
  "wrong" answers were right and the check only accepted the skill's own LED voltage. Give every assumption in the prompt, accept
  any justified answer, and test each pattern on sample right and wrong reports first.
- **Repeat small samples:** one bad run in three turned a gain into a loss. Use `--runs 6` for anything you report.
- **Files from a Windows checkout** can have CRLF line endings, which break `scaffold.sh` in Linux. Copy the skill into
  the Linux home folder and strip them first (`sed -i 's/\r$//'`).
