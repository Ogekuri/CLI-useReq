---
description: "Executive skill delegated only by req-orchestrate: Reorganize and complete REQUIREMENTS.md from source evidence while preserving all existing requirement IDs and intent, marking unimplemented legacy items cleanly, validating with srs-lint, and committing in a worktree. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.86.1"
metadata:
  version: "0.86.1"
  usereq-protocol: "1"
  argument-hint: "Optional reorganization guidance or focus scope (can be empty)"
---

# Reorganize and Complete SRS While Preserving IDs

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets & search order; §3 Markdown-only rules; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none. Treat `[User's Request]` as optional reorganization guidance; ignore empty text or an unexpanded argument slot.
- **Strict ID preservation**: reorganize ONLY `REQUIREMENTS.md` in English; keep EVERY pre-existing ID unchanged (never renumber — use `req-renumber` for renumbering). Assign NEW non-colliding IDs only for splits, duplicate resolution, or undocumented implemented behaviors. ALL source code resides ONLY inside single directory `src/` (organized optimally or as user-requested in subfolders of `src/`; no other top-level or multi-folder source directories); canonical docs live in `usereq/docs/` and tests in `tests/`. Never touch source, tests, `WORKFLOW.md`, or `REFERENCES.md`.
- **Deadlock resolution for source-absent legacy IDs**: if an existing ID has no matching source behavior, keep it **active** in place tagged `[UNIMPLEMENTED]` immediately after the ID (`- **REQ-001** [UNIMPLEMENTED]: ...`) and note the gap in `## **Evidence**`. Do NOT delete it, do NOT fail validation, and do NOT move it to `[REMOVED]` or `## Removed / Legacy` without explicit retirement decision evidence from the user or authoritative docs.
- **Language normalization scope**: normalize ONLY document-authoring language rules to English; do NOT rewrite functional i18n/l10n requirements that legitimately specify non-English output or UI.
- **Authoring & tools**: follow `{{TEMPLATE_PATH}}/Requirements_Template.md` and `{{GUIDELINES_DIR}}/RFC2119.md` (`{{TODO: ...}}` draft placeholders, parent-attached tables, lifecycle markers right after ID, no comment-style requirements). Search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Prechecks & baseline** (skip prechecks if `host_lifecycle.prechecks_done == true`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error emit `ERROR: Required docs check failed!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --json`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Isolate in stateless worktree** (the embedded execution protocol §4; skip creation if `host_lifecycle.worktree_owned_by_host == true`, binding host-supplied `wt_git_base`/`wt_prj_base` instead)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
3. **Reorganize and complete `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`**
   - Guard: edit ONLY `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`; preserve EVERY pre-existing requirement ID 1-to-1 (never renumber); keep source-absent legacy IDs active tagged `[UNIMPLEMENTED]` immediately after the ID and NEVER move them to `[REMOVED]` or `## Removed / Legacy` without explicit decision evidence; never touch source, tests, `WORKFLOW.md`, `REFERENCES.md`, or `.usereq.conf`.
   - Load full `REQUIREMENTS.md`, `Requirements_Template.md`, and `RFC2119.md`. Enforce strict 1-to-1 ID preservation (keep original ID on one split when splitting > 35-word bullets; assign new IDs to additional splits or pre-existing duplicates and update internal cross-references).
   - Organize cleanly under max 3 heading levels preserving top-level order; omit per-section scope meta-requirements and keep Document Rules in one section.
   - Cross-check `WORKFLOW.md`, `REFERENCES.md`, and source or Markdown/text artifacts under `{{WT_PRJ_BASE}}/src` (ignoring tests/doc scripts) to append NEW non-colliding IDs for critical undocumented behaviors, CLI/UI/config surfaces, NFRs, and directory tree (max depth 3, or 4 for `src/`). Format atomically once: `- **<ID>**: <RFC2119> <single sentence <= 35 words>.` (parent-attached structured tables MAY appear directly beneath their owning ID; place lifecycle markers right after ID; use `{{TODO: ...}}` only for draft gaps resolved before Step 4; no `"shall"`).
4. **Validate via bounded `srs-lint` & True-State check**
   - Validate via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` (bounded: initial check + max 2 targeted fixes; on persistent errors, apply §4 Golden Cleanup Rule and stop with `STATUS_ERROR`).
   - Verify 1-to-1 preservation of all original IDs and confirm active requirements faithfully describe implemented artifacts (True State), with unimplemented legacy items kept active tagged `[UNIMPLEMENTED]`.
5. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for ONLY `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(srs): <DESCRIPTION> [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Recreate request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Recreate request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Recreate request completed with merge conflicting!`, and emit `STATUS_ERROR`.
6. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
