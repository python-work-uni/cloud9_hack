# AGENTS.md

Instructions for any AI coding agent working in this repository (Antigravity, Hermes, Junie, or others).

## Context

This is an entry for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (https://cloud9.devpost.com/).
See `hackathon-info.md` for the full rules, categories, and judging criteria.

- Submission deadline: **Wed 13 Jan 2027, 6:00am AEDT**.
- Using JetBrains tools is a **pass/fail gate** (Stage One) and part of the score for **Technological Implementation** (20%, Stage Two).
- Development setup: **PyCharm 2026.3** with **JetBrains Air (Air in IDEs)**. Antigravity and Hermes run inside Air as custom ACP agents (configured in `~/.jetbrains/acp.json`). Junie is used for selected tasks.

## Branch and pull request workflow

`main` is protected server-side by the repository ruleset **"main: pull request required"**
(Settings → Rules; enforcement *active*; bypass list empty). GitHub rejects direct pushes with
`GH013: Changes must be made through a pull request`, and the same ruleset blocks force pushes
and branch deletion. Repository admins cannot bypass it — `current_user_can_bypass` is `never`,
so the only way around it is to disable the ruleset, which is not an option for normal work.

**The default way to get anything into this repository:**

1. **Branch first.** `git switch -c <topic-branch>` before the first edit. Do not commit to
   `main`, even locally — a local commit there can only be pushed by breaking the rules.
2. **Commit on the branch** in small, reviewable units.
3. **Push the branch.** `git push -u origin <topic-branch>`. Pushing a feature branch is allowed;
   pushing `main` is not.
4. **Open a pull request into `main`.** `gh pr create --base main --head <topic-branch>`, or the
   link GitHub prints on push. Say what changed and why.
5. **Stop and hand over.** The human reviews and merges the PR. Agents do not merge their own
   PRs into `main` and do not enable auto-merge unless explicitly asked. Merged head branches are
   deleted automatically, so follow up with `git switch main && git pull`.

**Rules that follow from this:**

- Never `push --force` to `main`, never delete `main`, never disable or loosen the ruleset, and
  never offer to push to `main` "just this once" — it fails. Loosening protection needs explicit
  approval, and a short-lived PR is the correct alternative.
- Do not rewrite history on a branch that has an open PR; add a commit instead. Force-pushing your
  own feature branch (after a rebase) is fine.
- `0` approvals are required, so a solo contributor can open and merge their own PR. That is a
  manual merge step, not a free pass to skip the PR: the PR must exist.
- Keep PR descriptions factual. Rebase onto `origin/main` before merging when `main` has moved.
- If a task genuinely cannot be completed through a PR, stop and report it instead of working
  around the protection.

## Required: keep `AI_SHOWCASE.md` up to date

`AI_SHOWCASE.md` is a running record of how AI agents and JetBrains tools were used to build this project. It serves two purposes:

1. **Tooling explanation**: a required part of the Devpost submission (which JetBrains tools were used, and what each one did).
2. **Bonus prize entry**: "Best AI-Powered Workflow Story" ($1,000 + gift card + JetBrains All Products Pack). The submission links directly to this file.

### When to add an entry

Add an entry to the **Workflow log** in `AI_SHOWCASE.md` after any meaningful unit of work, for example:
- a new feature, module, or data pipeline
- a significant bug fix or refactor
- a design or architecture decision
- a task delegated to a specific agent (especially Junie)

Skip trivial edits (typos, formatting).

### What each entry must include

- **Date** (AEDT)
- **Agent**: Antigravity / Hermes / Junie / other
- **Surface**: where the agent ran, e.g. Air panel in PyCharm, Junie in PyCharm, terminal
- **Task**: what was asked, in one or two lines
- **Outcome**: what was produced or changed (files, features)
- **JetBrains tools involved**: e.g. Air session, IDE inspections, run configuration, debugger, refactoring, DataGrip, IDE MCP tools
- **Challenge / insight** (optional but valuable): what was hard, and how AI or JetBrains tooling helped solve it
- **Screenshot**: path to a screenshot if one exists (see below)

### Screenshots of the Air panel

- Save screenshots in `docs/showcase/` and give them descriptive, dated names, e.g. `2026-12-05-air-antigravity-draft-model.png`.
- Good subjects: the Air panel showing an agent session, the agent picker with multiple agents, diff review in the IDE, Junie task results, IDE inspections or run results.
- Agents cannot take screenshots themselves. When a moment is worth capturing, **tell the user** and add a `TODO: screenshot` placeholder to the entry.

### Rules

- **Be truthful.** Record only what actually happened. Never invent or embellish agent contributions, metrics, or screenshots.
- Keep entries short and factual; the polished narrative goes in the **Summary** section near submission time.
- Do not delete earlier entries; append new ones (newest at the bottom).
- Keep the **Tools used** table in sync if a new tool is introduced.

## JetBrains evidence

- Commit the `.idea/` folder (except `workspace.xml` and `shelf/`), plus `.junie/` and `.air/` if they appear. The hackathon encourages committing these as supporting evidence.
- Prefer IDE-integrated actions (run configurations, inspections, refactoring via IDE MCP tools) where practical, so JetBrains usage is genuine and visible.
