---
description: "Executive skill delegated only by req-orchestrate: Diagnose and fix an evidenced defect against existing SRS requirements without changing REQUIREMENTS.md, verify with regression tests and static analysis, and commit cleanly. Requires a completed read-only req-analyze receipt. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of the defect or bug to fix"
---

# Fix Defect Without Changing Requirements

## Contract, Analysis Gate & Pre-Flight
- **Mandatory analysis gate**: requires `req-orchestrate` delegation + completed read-only `req-analyze` receipt for this task and revision before ANY mutation, worktree, or reproducer test (direct calls route to `req-orchestrate` or emit `ERROR: Executive skill requires orchestration!`). Under Mode B inline delegation, start at `## Steps`.
- **Shared rules**: follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none.
- **Policies**:
  - **SRS conflict gate**: never edit `REQUIREMENTS.md`. If fixing the request conflicts with documented SRS behavior, stop without applying the edit, emit a 3-column table (`Requirement ID`, `Conflicting Excerpt`, `Conflict Reason + Interrupted Implementation Intent`), queue `req-change` in `~~~NEXT_WORKFLOW`, run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`, report `ERROR: Defect fix failed due to incompatible requirements!` in `## **Outcome**`, and emit `STATUS_ERROR`.
  - **Compatibility, ambiguity & tests**: honor backward-compatibility rules in `REQUIREMENTS.md`; pause/ask on material ambiguity. MAY add targeted reproducer/regression tests (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`); MUST NOT weaken existing passing tests.
  - **Docs & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md`; load ONLY `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & lightweight baseline** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error emit `ERROR: Required docs check failed!`).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --summary --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Create stateless worktree** (§4; skip if `host_lifecycle.worktree_owned_by_host`): run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`), bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
3. **Plan `Implementation Delta`, add reproducer (when feasible) & apply minimal fix**
   - Load only impacted SRS requirements, `WORKFLOW.md` `## Execution Units Index` + impacted units, and `REFERENCES.md` / `cli-usereq find` symbols. Confirm SRS alignment (else trigger the SRS conflict gate above).
   - When relevant suites exist and single-test isolation is feasible, add one failing regression/reproducer test in `{{WT_TEST_PATH}}` (`@satisfies`) and observe failure first.
   - Apply the smallest safe source fix under `{{WT_SRC_PATHS}}` and keep Doxygen `@satisfies` documentation accurate.
4. **Scoped verification & bounded fix loop (max 2 retries)**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Audit semantic compliance on impacted requirements (`cli-usereq --prj-base={{WT_PRJ_BASE}} impact <REQ-IDS...> --json` + `git -C {{WT_GIT_BASE}} diff --name-only`) and record before/after defect resolution evidence.
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed` (exit `0` + `NO_SOURCE_CODE_DETECTED` = valid no-source; ignore external-dependency-only findings) and relevant unit tests (confirming any reproducer now passes).
   - Fix-loop (up to 2 retries): fix root cause in source code (never weaken existing tests); run full `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check` once cleanly before Step 5.
   - On unrecoverable failure, delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}` and emit exact string: `ERROR: Defect fix failed due to inability to complete static analysis!`, `ERROR: Defect fix failed due to persistent unit-test failures!`, or `ERROR: Defect fix failed due to requirements incompatible with static-analysis constraints!`.
5. **Update `WORKFLOW.md` & `REFERENCES.md`**
   - Apply targeted edits to `{{WT_DOC_PATH}}/WORKFLOW.md` from `git -C {{WT_GIT_BASE}} diff --name-only` (§5 schema, declaration paths only).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` to update `{{WT_DOC_PATH}}/REFERENCES.md`.
6. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Explicitly `git -C {{WT_GIT_BASE}} add` modified source files, regression tests (if added), `{{WT_DOC_PATH}}/WORKFLOW.md` (if changed), and `{{WT_DOC_PATH}}/REFERENCES.md` (if created/modified). Never stage `REQUIREMENTS.md`.
   - Verify staged list linearly via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (if empty: `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit with `fix(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error: `WARNING: Defect fix completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: on success run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; on conflict run `git -C {{ORIG_GIT_BASE}} merge --abort`, keep branch, and report `WARNING: Defect fix completed with merge conflicting!` + `STATUS_ERROR`.
7. **Present report**: emit §6 English headings (`## **Summary**`, `## **Outcome**`, Deltas, `## **Next Workflow**` + `~~~NEXT_WORKFLOW`, final `STATUS_OK`/`STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
