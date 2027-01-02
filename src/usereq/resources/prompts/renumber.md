---
description: "Executive skill delegated only by req-orchestrate: Deterministically renumber SRS requirement IDs, update internal cross-references and code/test @satisfies tags via cli-usereq srs-renumber, regenerate REFERENCES.md, verify traceability, and commit cleanly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Optional renumbering options (e.g., request flattening prefixes; default preserves prefixes)"
---

# Deterministically Renumber SRS IDs and Update Traceability

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets, repeatable `--include-file <PATH>`, search order; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`. Creatable targets: `REFERENCES.md`. Treat `[User's Request]` as optional options (default `--preserve-prefixes`; pass `--no-preserve-prefixes` ONLY if explicitly requested; pass repeatable `--include-file <PATH>` for explicitly authorized files outside `src/`/`tests/`); ignore empty text or an unexpanded argument slot.
- **Deterministic CLI scope**: delegate all ID rewriting, internal cross-references, and `@satisfies` migrations to `cli-usereq srs-renumber` (dry-run preview before `--apply` on unchanged `content_hash`), and regenerate `REFERENCES.md` via `cli-usereq references`. Never manually rewrite SRS prose, headings, ordering, or application logic; do NOT preload `WORKFLOW.md` or `REFERENCES.md`. For broken-reference triage, search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find` or `rg --`.

## Steps
1. **Prechecks, pre-worktree `srs-lint` stop-gate & isolate in stateless worktree** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Skip prechecks if `host_lifecycle.prechecks_done == true`; otherwise run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`. **Pre-worktree stop-gate**: if `srs-lint --json` reports any errors, `SRS_NO_ACTIVE_REQUIREMENTS`, or unresolved `{{TODO: ...}}` placeholders, stop BEFORE creating a worktree, record findings under `Blocked Pending Work` in `## **Outcome**`, and emit `STATUS_ERROR`.
   - Skip worktree creation if `host_lifecycle.worktree_owned_by_host == true` (binding host-supplied `wt_git_base`/`wt_prj_base` instead).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
2. **Dry-run preview, apply CLI renumbering & regenerate `REFERENCES.md`**
   - Guard: NEVER manually rewrite SRS prose, headings, ordering, or application logic; do NOT preload `WORKFLOW.md` or `REFERENCES.md`; ALWAYS run dry-run preview before `--apply` and verify unchanged `content_hash`.
   - Capture pre-apply `content_hash` via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json`.
   - Run dry-run preview (without `--apply`): `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-renumber --update-code --preserve-prefixes --json` (replace `--preserve-prefixes` with `--no-preserve-prefixes` ONLY if explicitly requested; append repeatable `--include-file <PATH>` for explicitly authorized files).
   - Inspect the dry-run `old -> new` mapping JSON and confirm `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` reports the exact same `content_hash`.
   - Run apply: `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-renumber --apply --update-code --preserve-prefixes --json` (matching dry-run options). On failure, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`), report findings, and emit `STATUS_ERROR`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and explicit `success`.
3. **Verify zero broken references & traceability**
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json` (with matching `--include-file <PATH>` if used; confirm 0 broken references and 0 orphan `@satisfies`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` and confirm source/test diffs touch ONLY `@satisfies` annotations.
4. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`, updated source/test/authorized `--include-file` files (`@satisfies`-only edits), and `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md` (if changed).
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(srs): renumber requirement IDs and update traceability [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Renumber request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Renumber request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Renumber request completed with merge conflicting!`, and emit `STATUS_ERROR`.
5. **Present report**
   - Include the `old -> new` ID mapping summary in `## **Requirement Delta**` / `## **Evidence**`. Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
