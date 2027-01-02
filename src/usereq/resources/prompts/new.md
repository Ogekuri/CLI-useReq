---
description: "Executive skill delegated only by req-orchestrate: Append strictly additive requirements to REQUIREMENTS.md, then implement, test, verify, and commit the new feature. Requires a completed read-only req-analyze receipt. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Description of the new additive requirement or feature to implement"
---

# Add New Requirements and Implement Feature

## Activation Gate & Pre-Flight
- **Mandatory analysis gate**: requires `req-orchestrate` delegation + completed read-only `req-analyze` receipt bound to this task and current `workflow-state --json` `content_hash` before ANY mutation or worktree creation. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets, repeatable `--include-file <PATH>`, search order; §3 Markdown-only rules; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §5 `WORKFLOW.md` schema; §6 5-state `static-check --json`, inline per-ID cardinality/uniqueness checklist, 5-point inline handoff checklist, English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none.
- **Additive boundary & ambiguity**: append NEW non-colliding IDs without altering existing requirement intent or pre-existing parent-attached tables (route behavior changes to `req-change`). Honor backward-compatibility rules in `REQUIREMENTS.md`; pause/ask on material product ambiguity.
- **Single `src/` layout rule**: ALL source code MUST reside ONLY inside `src/` (no other top-level source directories, no configurable or multi-folder sources) and MUST be organized optimally — or as requested by the user — within subfolders of `src/`; canonical docs live in `usereq/docs/` and tests in `tests/`.
- **Unit-test permissions**: MUST add new unit tests covering appended requirement IDs (`{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md`, with `@satisfies`); MUST NOT weaken existing passing tests. Record `N/A` ONLY when no relevant test suite exists; record `FAIL` when a test runner is present/configured but unlaunchable.
- **Docs, guidelines & tools**: apply `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` on code files (mandatory `@satisfies` on public symbols); load ONLY `RFC2119.md` + `{{LANGUAGES}}` guides from `{{GUIDELINES_DIR}}`. Search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find`; run Python via `uv run` (fallback `.venv/bin/python`).
- **Decision examples**:
  - `PASS`: Request adds a brand-new optional CLI flag `--json-summary` without altering existing commands -> append new non-colliding IDs in `REQUIREMENTS.md`, implement feature + new tests, verify, and commit.
  - `STOP`: Request requires altering an existing requirement's mandatory output format or editing existing passing assertions -> stop without mutating, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`), route to `req-change` in `~~~NEXT_WORKFLOW`, and emit `STATUS_ERROR`.

## Steps
1. **Prechecks, receipt binding & lightweight baseline** (skip prechecks if `host_lifecycle.prechecks_done == true`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error emit `ERROR: Required docs check failed!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` and verify `content_hash` matches the completed `req-analyze` receipt (on mismatch, stop with `STATUS_ERROR` without mutating).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --summary --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Isolate in stateless worktree** (the embedded execution protocol §4; skip creation if `host_lifecycle.worktree_owned_by_host == true`, binding host-supplied `wt_git_base`/`wt_prj_base` instead)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
3. **Append additive `Requirement Delta` to `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`**
   - Guard: append ONLY NEW non-colliding IDs; NEVER alter existing requirement intent or pre-existing parent-attached tables (if needed, stop, apply §4 Golden Cleanup Rule, and route to `req-change`); place lifecycle markers immediately after ID (`- **REQ-001** [UNIMPLEMENTED]: ...`); no code edits yet.
   - Read relevant SRS sections, `{{TEMPLATE_PATH}}/Requirements_Template.md`, and `RFC2119.md`. Append NEW non-colliding IDs (`- **<ID>**: <RFC2119> <single sentence <= 35 words>.` or parent-attached structured table; use `{{TODO: ...}}` only for draft items resolved before Step 4; no comment-formatting requirements).
   - Validate via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` (bounded: initial check + max 2 targeted fixes; on persistent errors, apply §4 Golden Cleanup Rule and stop with `STATUS_ERROR`).
4. **Plan & implement feature + new tests (`Design Delta` / `Implementation Delta`)**
   - Guard: edit ONLY `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only) and new tests under `{{WT_PRJ_BASE}}/tests`; NEVER weaken existing passing tests or tamper with `.usereq.conf`/`~/.config/cli-usereq`.
   - Inspect `WORKFLOW.md` (`## Execution Units Index` + impacted units) and `REFERENCES.md` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` for integration points.
   - Implement the feature under `{{WT_PRJ_BASE}}/src` (organized optimally or as user-requested in subfolders of `src/`; with Doxygen `@satisfies` on public/exportable symbols and `@brief` + `@satisfies` on helpers on code files) and author covering unit tests under `{{WT_PRJ_BASE}}/tests` with `@satisfies`.
5. **Scoped verification & bounded fix loop (max 2 retries)**
   - Guard: fix code or newly added test bugs only (never weaken existing passing tests); on failure or fix-loop exhaustion, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) without committing.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` and audit semantic code evidence on all new requirements + impacted modules (`USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} impact <NEW-AND-IMPACTED-IDS...> --json` + changed files; apply §6 inline per-ID cardinality/uniqueness checklist; use textual/contract verification when `{{SOURCE_FILE_COUNT}} == 0`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --changed --json` and enforce §6 5-state rules (`PASS` = clean; `FAIL` = fix project findings, ignoring external-dependency-only findings; `INCOMPLETE` = BLOCK immediately, never masked; `EMPTY_SELECTION` = promote to full `static-check --json`; `NO_SOURCE_CODE_DETECTED` = verify textual/contract scope).
   - Run relevant unit tests and record per-suite `## **Verification Delta**` (§6: exact command, attempt, `PASS`/`FAIL`, failing test IDs, failure evidence; `N/A` ONLY if no relevant test suite exists; unlaunchable runner = `FAIL`).
   - Fix-loop (initial run + max 2 fixes): run full `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} static-check --json` once cleanly before Step 6 and capture verified `content_hash` via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json`.
   - On failure (`INCOMPLETE`, unresolved static findings, or test fix-loop exhaustion), preserve per-suite failure evidence in `## **Verification Delta**`, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) without committing, emit exact string in `## **Outcome**` (`ERROR: New implementation failed due to inability to complete static analysis!`, `ERROR: New implementation failed due to persistent unit-test failures!`, or `ERROR: New implementation failed due to requirements incompatible with static-analysis constraints!`), and end with `STATUS_ERROR` alone on the final line.
6. **Update `WORKFLOW.md` & `REFERENCES.md`**
   - Guard: when `{{SOURCE_FILE_COUNT}} == 0`, preserve existing `no-source-code-detected` `WORKFLOW.md` stub untouched and skip fabricating processes or `REFERENCES.md` entries.
   - When source files exist, apply targeted edits to `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` from `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` changed paths (§5 schema, declaration paths only).
   - When source files exist, run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and explicit `success`.
7. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify `content_hash` matches Step 5 (allowing only Step 6 `WORKFLOW.md`/`REFERENCES.md` deltas when `{{SOURCE_FILE_COUNT}} > 0`) and inspect all `staged`/`unstaged`/`untracked`/`deleted`/`renamed` paths.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for modified/created source files, new tests, `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`, `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` (if changed), and `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md` (if created/modified).
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "new(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: New implementation completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: New implementation completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: New implementation completed with merge conflicting!`, and emit `STATUS_ERROR`.
8. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
