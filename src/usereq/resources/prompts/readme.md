---
description: "Executive skill delegated only by req-orchestrate: Maintain only root README.md for human readers from user-visible implementation evidence or explicit editorial requests, and commit cleanly in a worktree. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of additional editorial or documentation updates to apply to README.md"
---

# Maintain Root README.md for Human Users

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: `WORKFLOW.md`, `REFERENCES.md` (when present; otherwise inspect entrypoints directly). Creatable targets: root `README.md`. Treat `[User's Request]` as explicit editorial directives; ignore empty text or literal `$ARGUMENTS`.
- **Human-first scope**: root `README.md` is written in clear English for **human users and integrators** — actionable installation, commands, flags, GUI/TUI flows, public APIs, and config schemas. Exclude internal architecture trivia, private symbols, and algorithm internals. Keep existing layout and non-interface documentary sections (badges, disclaimers, versioning headers, motivations, license, acknowledgments) untouched unless `[User's Request]` explicitly asks to modify them. Never edit source, tests, or canonical `docs/` files. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}`; never use cross-call `cd`.
2. **Detect user-visible surface & update `{{WT_PRJ_BASE}}/README.md`**
   - Inspect `WORKFLOW.md` (`## Execution Units Index` + entrypoints), public symbols in `REFERENCES.md` / `cli-usereq find`, and user-facing entry modules under `{{WT_SRC_PATHS}}` to build an evidence-backed coverage list (CLI flags/defaults, GUI/TUI flows, public APIs, config schema).
   - Read current `{{WT_PRJ_BASE}}/README.md` (if present) and update ONLY missing, outdated, or explicitly requested sections in concise human-facing English Markdown while preserving existing formatting patterns.
3. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_PRJ_BASE}}/README.md` via `git -C {{WT_GIT_BASE}} add`; verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(readme): <DESCRIPTION> [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: README request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: README request completed with merge conflicting!` + `STATUS_ERROR`.
4. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
