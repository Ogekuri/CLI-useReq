---
description: "Executive skill delegated only by req-orchestrate: Reorganize and complete REQUIREMENTS.md from source evidence while preserving all existing requirement IDs and intent, marking unimplemented legacy items cleanly, validating with srs-lint, and committing in a worktree. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional reorganization guidance or focus scope (can be empty)"
---

# Reorganize and Complete SRS While Preserving IDs

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none. Treat `[User's Request]` as optional reorganization guidance; ignore empty text or literal `$ARGUMENTS`.
- **Policies**:
  - **Strict ID preservation**: reorganize ONLY `REQUIREMENTS.md` in English; keep EVERY pre-existing ID unchanged (never renumber — use `req-renumber` for renumbering). Assign NEW non-colliding IDs only for splits, duplicate resolution, or undocumented implemented behaviors. Never touch source, tests, `WORKFLOW.md`, or `REFERENCES.md`.
  - **Deadlock resolution for source-absent legacy IDs**: if an existing ID has no matching source behavior, do NOT delete it and do NOT fail validation — preserve the ID tagged `[UNIMPLEMENTED]` in place OR move it under `## Removed / Legacy` (`[REMOVED]`/`[UNIMPLEMENTED]`), noting the gap in `## **Evidence**`.
  - **Language normalization scope**: normalize ONLY document-authoring language rules to English; do NOT rewrite functional i18n/l10n requirements that legitimately specify non-English output or UI.
  - **Authoring & tools**: follow `{{TEMPLATE_PATH}}/Requirements_Template.md` and `{{GUIDELINES_DIR}}/RFC2119.md` (no comment-style requirements). Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Prechecks & baseline** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (error -> `ERROR: Required docs check failed!`).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip if `host_lifecycle.worktree_owned_by_host`)
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}`; never use cross-call `cd`.
3. **Reorganize and complete `{{WT_DOC_PATH}}/REQUIREMENTS.md`**
   - Load full `REQUIREMENTS.md`, `Requirements_Template.md`, and `RFC2119.md`. Enforce strict 1-to-1 ID preservation (keep original ID on one split when splitting > 35-word bullets; assign new IDs to additional splits or pre-existing duplicates and update internal cross-references).
   - Organize cleanly under max 3 heading levels preserving top-level order; omit per-section scope meta-requirements and keep Document Rules in one section.
   - Cross-check `WORKFLOW.md`, `REFERENCES.md`, and source under `{{WT_SRC_PATHS}}` (ignoring tests/doc scripts) to append NEW non-colliding IDs for critical undocumented behaviors, CLI/UI/config surfaces, NFRs, and directory tree (max depth 3, or 4 for source dirs). Format atomically once: `- **<ID>**: <RFC2119> <single sentence <= 35 words>.` (tables MAY attach to parent ID; no `"shall"`). Tag source-absent legacy IDs `[UNIMPLEMENTED]` or move to `## Removed / Legacy`.
4. **Validate via `srs-lint` & True-State check**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` until exit `0`. Verify 1-to-1 preservation of all original IDs and confirm active requirements faithfully describe implemented code (True State).
5. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/REQUIREMENTS.md` via `git -C {{WT_GIT_BASE}} add`; check staged list linearly via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(srs): <DESCRIPTION> [useReq]`; check worktree via `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Recreate request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Recreate request completed with merge conflicting!` + `STATUS_ERROR`.
6. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
