---
description: "Executive skill delegated only by req-orchestrate: Implement focused coverage gaps for uncovered existing SRS requirements without modifying REQUIREMENTS.md, add covering tests, verify, and commit cleanly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional context to focus coverage work (can be empty)"
---

# Cover Uncovered Existing Requirements

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none. Treat `[User's Request]` as optional focus scope; ignore empty text or literal `$ARGUMENTS`.
- **Policies**:
  - **Scope boundary**: never modify `REQUIREMENTS.md`; close focused uncovered IDs only (route full rebuilds to `req-implement`). Honor backward-compatibility rules in `REQUIREMENTS.md`; pause/ask on material behavioral ambiguity.
  - **Unit-test permissions**: MUST add new unit tests covering every newly covered requirement ID (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`); MUST NOT weaken existing passing tests for unchanged requirements.
  - **Docs, guidelines & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` (mandatory `@satisfies` on public/exportable symbols); load ONLY `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & uncover detection** (skip prechecks if `host_lifecycle.prechecks_done`)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (error -> `ERROR: Required docs check failed!`).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`. Confirm uncovered IDs against source via `cli-usereq --prj-base={{ORIG_PRJ_BASE}} find`.
   - If ALL targeted/existing requirements are already covered (`OK`), output `All requirements are already covered. No changes needed.` and terminate without creating a worktree.
2. **Isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip if `host_lifecycle.worktree_owned_by_host`)
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}` / `{{WT_TEST_PATH}}`; never use cross-call `cd`.
3. **Plan & implement uncovered IDs + covering tests**
   - Load only uncovered SRS IDs, `WORKFLOW.md` `## Execution Units Index` + impacted units, and `REFERENCES.md` / `cli-usereq find` symbols.
   - Implement minimal source changes under `{{WT_SRC_PATHS}}` (with Doxygen `@satisfies`) and add covering unit tests under `{{WT_TEST_PATH}}` with `@satisfies`.
4. **Scoped verification & bounded fix loop (max 2 retries)**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Verify semantic code evidence for all covered requirements + impacted modules (`cli-usereq --prj-base={{WT_PRJ_BASE}} impact <COVERED-IDS...> --json` + `git -C {{WT_GIT_BASE}} diff --name-only`).
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed` (`NO_SOURCE_CODE_DETECTED` exit `0` = valid; ignore external-dependency-only findings) and relevant unit tests.
   - Fix-loop (max 2 retries) fixing code or newly added test bugs only; run full `cli-usereq --prj-base={{WT_PRJ_BASE}} static-check` once cleanly before Step 5.
   - Failure gates (delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`): `ERROR: Requirements coverage failed due to inability to complete static analysis!`, `ERROR: Requirements coverage failed due to persistent unit-test failures!`, or `ERROR: Requirements coverage failed due to requirements incompatible with static-analysis constraints!`.
5. **Update `WORKFLOW.md` & `REFERENCES.md`**
   - Update impacted `{{WT_DOC_PATH}}/WORKFLOW.md` sections from `git -C {{WT_GIT_BASE}} diff --name-only` (§5 schema, declaration paths only) and run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index`.
6. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage via `git -C {{WT_GIT_BASE}} add`: modified/created source files, new tests, `{{WT_DOC_PATH}}/WORKFLOW.md` (if changed), and `{{WT_DOC_PATH}}/REFERENCES.md` (if created/modified). Never stage `REQUIREMENTS.md`.
   - Verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `cover(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]`; check worktree with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Requirements coverage completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Requirements coverage completed with merge conflicting!` + `STATUS_ERROR`.
7. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
