---
description: "Executive skill delegated only by req-orchestrate: Build and verify an end-to-end implementation from an authoritative REQUIREMENTS.md without modifying the SRS, author covering tests, generate WORKFLOW.md and REFERENCES.md, and commit cleanly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Optional user request or context for SRS-scoped implementation"
---

# Implement Application End-to-End from SRS

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets, repeatable `--include-file <PATH>`, search order; §3 Markdown-only rules; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §5 `WORKFLOW.md` schema; §6 5-state `static-check --json`, inline per-ID cardinality/uniqueness checklist, 5-point inline handoff checklist, English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`. Creatable targets: `WORKFLOW.md`, `REFERENCES.md`. Treat `[User's Request]` as clarifications within existing SRS scope (route out-of-SRS features to `req-change`/`req-new`); ignore empty text or an unexpanded argument slot.
- **Authoritative SRS**: never modify `REQUIREMENTS.md`; honor every active requirement including explicit backward-compatibility rules. Pause/ask on material product ambiguity instead of guessing.
- **Single `src/` layout rule**: ALL source code MUST reside ONLY inside `src/` (no other top-level source directories, no configurable or multi-folder sources) and MUST be organized optimally — or as requested by the user — within subfolders of `src/`; canonical docs live in `usereq/docs/` and tests in `tests/`.
- **Unit-test permissions**: MUST add new unit tests covering implemented requirement IDs (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`); MUST NOT weaken existing passing tests for unchanged requirements. Record `N/A` ONLY when no relevant test suite exists; record `FAIL` when a test runner is present/configured but unlaunchable.
- **Docs, guidelines & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` on code files (mandatory `@satisfies` on public/exportable symbols); load ONLY `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).

## Steps
1. **Prechecks & pre-worktree `srs-lint` stop-gate** (skip prechecks if `host_lifecycle.prechecks_done == true`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Confirm `REQUIREMENTS.md` exists and run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`. **Pre-worktree stop-gate**: if `srs-lint --json` reports any errors, `SRS_NO_ACTIVE_REQUIREMENTS`, or unresolved `{{TODO: ...}}` placeholders, stop BEFORE creating a worktree, record findings under `Blocked Pending Work` in `## **Outcome**`, and emit `STATUS_ERROR`.
2. **Isolate in stateless worktree** (the embedded execution protocol §4; skip creation if `host_lifecycle.worktree_owned_by_host == true`, binding host-supplied `wt_git_base`/`wt_prj_base` instead)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
   - Load full `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md` (required for end-to-end build).
3. **Plan & build full implementation + unit tests**
   - Guard: NEVER modify `REQUIREMENTS.md`, `.usereq.conf`, or `~/.config/cli-usereq`; NEVER weaken existing passing tests; route out-of-SRS asks to `req-change`/`req-new`.
   - Map every active requirement ID in `REQUIREMENTS.md` to modules/symbols (flag any requirement blocked by unavailable external dependencies).
   - Build source code under `{{WT_PRJ_BASE}}/src` (organized optimally or as user-requested in subfolders of `src/`) with Doxygen `@satisfies` on all public/exportable symbols and `@brief` + `@satisfies` on helpers; author covering unit tests under `{{WT_PRJ_BASE}}/tests` with `@satisfies`.
4. **Full 100% SRS verification & bounded fix loop (max 2 retries)**
   - Guard: fix source or newly written test bugs only (never weaken existing passing tests); on failure or fix-loop exhaustion, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) without committing.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Audit 100% of active requirement IDs in `REQUIREMENTS.md` using `trace --json` as index and enforcing the §6 inline per-ID cardinality & uniqueness checklist (every active ID once with compact `file + symbol + line range` for `OK` or excerpts for `FAIL`, zero duplicates, zero `[REMOVED]` counted as `OK`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed --json` and enforce §6 5-state rules (`PASS` = clean; `FAIL` = fix project findings, ignoring external-dependency-only findings; `INCOMPLETE` = BLOCK immediately, never masked; `EMPTY_SELECTION` = promote to full `static-check --json`; `NO_SOURCE_CODE_DETECTED` = verify textual/contract scope).
   - Run relevant unit tests and record per-suite `## **Verification Delta**` (§6: exact command, attempt, `PASS`/`FAIL`, failing test IDs, failure evidence; `N/A` ONLY if no relevant test suite exists; unlaunchable runner = `FAIL`).
   - Fix-loop (initial run + max 2 fixes): run full `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --json` once cleanly before Step 5 and capture verified `content_hash` via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json`.
   - On failure (`INCOMPLETE`, unresolved static findings, or test fix-loop exhaustion), preserve per-suite failure evidence in `## **Verification Delta**`, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) without committing, emit exact string in `## **Outcome**` (`ERROR: Implement request failed due to inability to complete static analysis!`, `ERROR: Implement request failed due to persistent unit-test failures!`, or `ERROR: Implement request failed due to requirements incompatible with static-analysis constraints!`), and end with `STATUS_ERROR` alone on the final line.
5. **Generate `WORKFLOW.md` & `REFERENCES.md`**
   - Guard: write ONLY `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` (§5 schema, declaration paths only, or clean `no-source-code-detected` stub when `{{SOURCE_FILE_COUNT}} == 0`) and regenerate `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md` via CLI.
   - Trace all execution units (`PROC:main`, `PROC:<name>`, `THR:<proc_id>#<name>`), complete internal call-trace trees under `{{WT_PRJ_BASE}}/src`, and communication edges; write `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` strictly per the embedded execution protocol §5 (`## Execution Units Index`, `## Execution Units`, `## Communication Edges`; declaration file paths only; or clean `no-source-code-detected` stub if zero source files exist).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and explicit `success`.
6. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Guard: NEVER stage `REQUIREMENTS.md`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify `content_hash` matches Step 4 (allowing only Step 5 `WORKFLOW.md`/`REFERENCES.md` deltas when `{{SOURCE_FILE_COUNT}} > 0`) and inspect all `staged`/`unstaged`/`untracked`/`deleted`/`renamed` paths.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for all created/modified source files, tests, `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md`, and `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "implement(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Implement request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Implement request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Implement request completed with merge conflicting!`, and emit `STATUS_ERROR`.
7. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
