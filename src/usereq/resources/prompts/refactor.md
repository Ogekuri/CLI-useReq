---
description: "Executive skill delegated only by req-orchestrate: Refactor internal source structure or performance while strictly preserving public behavior, interfaces, data formats, and REQUIREMENTS.md. Requires a completed read-only req-analyze receipt. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of the behavior-preserving refactor goal"
---

# Behavior-Preserving Internal Refactor

## Contract, Analysis Gate & Pre-Flight
- **Mandatory analysis gate**: requires `req-orchestrate` delegation + completed read-only `req-analyze` receipt for this task and revision before ANY mutation or worktree creation (direct calls route to `req-orchestrate` or emit `ERROR: Executive skill requires orchestration!`). Under Mode B inline delegation, start at `## Steps`.
- **Shared rules**: execute `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none.
- **Policies**:
  - **Semantics-preserving invariant**: preserve all externally observable behavior, public interfaces, data formats, backward-compatibility rules in `REQUIREMENTS.md`, and SRS content. Never claim performance wins without complexity, profiling, or benchmark evidence. Pause/ask on material behavioral ambiguity.
  - **Unit-test permissions**: MUST NOT alter behavioral assertions of existing tests. Permit ONLY mechanical import/module-path updates when internal file layout changes while public interfaces remain identical (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`).
  - **Docs, guidelines & tools**: preserve/update Doxygen `@satisfies` links per `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md`; load ONLY `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & lightweight baseline** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (error -> `ERROR: Required docs check failed!`).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --summary --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip if `host_lifecycle.worktree_owned_by_host`)
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}` / `{{WT_TEST_PATH}}`; never use cross-call `cd`.
3. **Plan `Implementation Delta` & apply internal refactor**
   - Load only impacted SRS requirements, `WORKFLOW.md` `## Execution Units Index` + impacted units, and `REFERENCES.md` / `cli-usereq find` symbols.
   - If the request requires new features, config options, or documented behavior changes, recommend `req-new`/`req-change`, delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`, output `ERROR: Refactor failed due to incompatible requirements!`, and stop.
   - Apply internal refactor under `{{WT_SRC_PATHS}}` preserving public APIs and `@satisfies` tags; apply only mechanical import/path test updates if needed.
4. **Scoped verification & bounded fix loop (max 2 retries)**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json` (confirm zero dropped `@satisfies` links).
   - Audit semantic compliance on impacted requirements (`cli-usereq --prj-base={{WT_PRJ_BASE}} impact <IMPACTED-IDS...> --json` + `git -C {{WT_GIT_BASE}} diff --name-only`).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed` (`NO_SOURCE_CODE_DETECTED` exit `0` = valid; ignore external-dependency-only findings) and relevant unit tests.
   - Fix-loop (max 2 retries) fixing regressions strictly in source code (never alter behavioral test assertions); run full `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check` once cleanly before Step 5.
   - Failure gates (delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`): `ERROR: Refactor failed due to inability to complete static analysis!`, `ERROR: Refactor failed due to persistent unit-test failures!`, or `ERROR: Refactor failed due to requirements incompatible with static-analysis constraints!`.
5. **Update `WORKFLOW.md` & `REFERENCES.md`**
   - Apply targeted edits to `{{WT_DOC_PATH}}/WORKFLOW.md` from `git -C {{WT_GIT_BASE}} diff --name-only` (§5 schema, declaration paths only) and run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index`.
6. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage via `git -C {{WT_GIT_BASE}} add`: refactored source files, mechanical import/path test edits (if any), `{{WT_DOC_PATH}}/WORKFLOW.md` (if changed), and `{{WT_DOC_PATH}}/REFERENCES.md` (if created/modified). Never stage `REQUIREMENTS.md`.
   - Verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `refactor(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]`; check worktree with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Refactor request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Refactor request completed with merge conflicting!` + `STATUS_ERROR`.
7. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
