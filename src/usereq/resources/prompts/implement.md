---
description: "Executive skill delegated only by req-orchestrate: Build and verify an end-to-end implementation from an authoritative REQUIREMENTS.md without modifying the SRS, author covering tests, generate WORKFLOW.md and REFERENCES.md, and commit cleanly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional user request or context for SRS-scoped implementation"
---

# Implement Application End-to-End from SRS

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`. Creatable targets: `WORKFLOW.md`, `REFERENCES.md`. Treat `[User's Request]` as clarifications within existing SRS scope (route out-of-SRS features to `req-change`/`req-new`); ignore empty text or literal `$ARGUMENTS`.
- **Policies**:
  - **Authoritative SRS**: never modify `REQUIREMENTS.md`; honor every requirement including explicit backward-compatibility rules. Pause/ask on material product ambiguity instead of guessing.
  - **Unit-test permissions**: MUST add new unit tests covering implemented requirement IDs (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`); MUST NOT weaken existing passing tests for unchanged requirements.
  - **Docs, guidelines & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` (mandatory `@satisfies` on public/exportable symbols); load ONLY `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & SRS lint** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Confirm `REQUIREMENTS.md` exists and run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip if `host_lifecycle.worktree_owned_by_host`)
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}` / `{{WT_TEST_PATH}}`; never use cross-call `cd`.
   - Load full `{{WT_DOC_PATH}}/REQUIREMENTS.md` (required for end-to-end build).
3. **Plan & build full implementation + unit tests**
   - Map every requirement ID in `REQUIREMENTS.md` to modules/symbols (flag any requirement blocked by unavailable external dependencies).
   - Build source code under `{{WT_SRC_PATHS}}` with Doxygen `@satisfies` on all public/exportable symbols and `@brief` + `@satisfies` on helpers; author covering unit tests under `{{WT_TEST_PATH}}` with `@satisfies`.
4. **Full 100% SRS verification & bounded fix loop (max 2 retries)**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Audit ALL requirement IDs in `REQUIREMENTS.md` using `trace --json` as index, recording compact `file + symbol + line range` for `OK` and excerpts for `FAIL`.
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed` (`NO_SOURCE_CODE_DETECTED` exit `0` = valid; ignore external-dependency-only findings) and relevant unit tests.
   - Fix-loop (max 2 retries) fixing source or newly written test bugs only; run full `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check` once cleanly before Step 5.
   - Failure gates (delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`): `ERROR: Implement request failed due to inability to complete static analysis!`, `ERROR: Implement request failed due to persistent unit-test failures!`, or `ERROR: Implement request failed due to requirements incompatible with static-analysis constraints!`.
5. **Generate `WORKFLOW.md` & `REFERENCES.md`**
   - Trace all execution units (`PROC:main`, `PROC:<name>`, `THR:<proc_id>#<name>`), complete internal call-trace trees under `{{WT_SRC_PATHS}}`, and communication edges; write `{{WT_DOC_PATH}}/WORKFLOW.md` strictly per `Execution_Protocol_Common.md` §5 (`## Execution Units Index`, `## Execution Units`, `## Communication Edges`; declaration file paths only).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` to generate `{{WT_DOC_PATH}}/REFERENCES.md`.
6. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage via `git -C {{WT_GIT_BASE}} add`: all created/modified source files, tests, `{{WT_DOC_PATH}}/WORKFLOW.md`, and `{{WT_DOC_PATH}}/REFERENCES.md`. Never stage `REQUIREMENTS.md`.
   - Verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `implement(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]`; check worktree with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Implement request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Implement request completed with merge conflicting!` + `STATUS_ERROR`.
7. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
