---
description: "Executive skill delegated only by req-orchestrate: Update existing SRS requirements first, then implement, test, verify, and commit the corresponding code and documentation changes. Requires a completed read-only req-analyze receipt. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of the requirement changes to implement"
---

# Change Existing Requirements and Implement Updates

## Contract, Analysis Gate & Pre-Flight
- **Mandatory analysis gate**: requires `req-orchestrate` delegation + completed read-only `req-analyze` receipt for this task and revision before ANY mutation or worktree creation (direct calls route to `req-orchestrate` or emit `ERROR: Executive skill requires orchestration!`). Under Mode B inline delegation, start at `## Steps`.
- **Shared rules**: follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none.
- **Policies**:
  - **Compatibility & ambiguity**: honor backward-compatibility/migration rules explicitly declared in `REQUIREMENTS.md`; otherwise omit legacy shims. Resolve minor reversible details autonomously; pause/ask on material behavioral ambiguity.
  - **Unit-test permissions**: MUST add tests for new/changed requirements AND update existing tests ONLY where assertions conflict with `Requirement Delta` (mapping each update to its changed REQ ID); MUST NOT weaken unrelated tests (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`).
  - **Docs & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` (mandatory `@satisfies` on public symbols); load ONLY `RFC2119.md` + `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & lightweight baseline** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error emit `ERROR: Required docs check failed!`).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --summary --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Create stateless worktree** (§4; skip if `host_lifecycle.worktree_owned_by_host`): run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`), bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
3. **Update `{{WT_DOC_PATH}}/REQUIREMENTS.md` (`Requirement Delta`)**
   - Read only impacted SRS sections + `RFC2119.md`. Author patch-style English `Before -> After` edits (`- **<ID>**: <RFC2119> <single sentence <= 35 words>.` or structured table under parent ID; keep existing IDs stable; no comment-formatting requirements; no code edits yet).
   - Apply only to `REQUIREMENTS.md` and validate via `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json`.
4. **Plan & implement code + tests (`Design Delta` / `Implementation Delta`)**
   - Scope impacted files via `cli-usereq --prj-base={{WT_PRJ_BASE}} impact <CHANGED-IDS...> --json`, `WORKFLOW.md` `## Execution Units Index` + impacted units, and `REFERENCES.md` / `cli-usereq find`.
   - If an unspecified migration/compatibility conflict blocks delivery, report the proposed SRS update, emit `ERROR: Change request failed due to incompatible requirements!`, run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`, and stop.
   - Implement source changes under `{{WT_SRC_PATHS}}` (with Doxygen `@satisfies`) and add/update unit tests under `{{WT_TEST_PATH}}` per test permissions above.
5. **Scoped verification & bounded fix loop (max 2 retries)**
   - Run global deterministic checks: `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Audit semantic code evidence on all impacted requirements (`Requirement Delta` + `impact` + `git -C {{WT_GIT_BASE}} diff --name-only`).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed` (exit `0` + `NO_SOURCE_CODE_DETECTED` = valid no-source; ignore external-dependency-only findings) and relevant unit tests (`N/A` only if none exist).
   - Fix-loop (up to 2 retries) fixing code and Requirement-Delta-conflicting tests only; run full `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check` once cleanly before Step 6.
   - On unrecoverable failure, delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}` and emit exact string: `ERROR: Change request failed due to inability to complete static analysis!`, `ERROR: Change request failed due to persistent unit-test failures!`, or `ERROR: Change request failed due to requirements incompatible with static-analysis constraints!`.
6. **Update `WORKFLOW.md` & `REFERENCES.md`**
   - Apply targeted edits to `{{WT_DOC_PATH}}/WORKFLOW.md` from `git -C {{WT_GIT_BASE}} diff --name-only` (§5 schema, declaration paths only).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` to update `{{WT_DOC_PATH}}/REFERENCES.md`.
7. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Explicitly `git -C {{WT_GIT_BASE}} add` modified source files, tests, `{{WT_DOC_PATH}}/REQUIREMENTS.md`, `{{WT_DOC_PATH}}/WORKFLOW.md` (if changed), and `{{WT_DOC_PATH}}/REFERENCES.md` (if created/modified).
   - Verify staged list linearly via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (if empty: `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit with `change(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error: `WARNING: Change request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: on success run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; on conflict run `git -C {{ORIG_GIT_BASE}} merge --abort`, keep branch, and report `WARNING: Change request completed with merge conflicting!` + `STATUS_ERROR`.
8. **Present report**: emit §6 English headings (`## **Summary**`, `## **Outcome**`, Deltas, `## **Next Workflow**` + `~~~NEXT_WORKFLOW`, final `STATUS_OK`/`STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
