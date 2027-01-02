---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only REFERENCES.md as a source-derived symbol and reverse SRS traceability index via cli-usereq references. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Optional detail mode guidance (e.g., compact or full; default CLI behavior)"
---

# Generate REFERENCES.md Symbol and Traceability Index

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: none. Creatable targets: `REFERENCES.md`. Treat `[User's Request]` as optional CLI flag guidance (`--detail compact` or `--detail full`); ignore empty text or an unexpanded argument slot.
- **Zero-preload deterministic scope**: generate ONLY `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md` directly via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` (which also emits the reverse `SRS-ID -> Symbols` index) and verify exit `0` and explicit `success`. Do NOT preload `REQUIREMENTS.md`, `WORKFLOW.md`, or `REFERENCES.md`, and do NOT manually edit the generated file.

## Steps
1. **Precheck & isolate in stateless worktree** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Skip prechecks if `host_lifecycle.prechecks_done == true`; otherwise run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Skip worktree creation if `host_lifecycle.worktree_owned_by_host == true` (binding host-supplied `wt_git_base`/`wt_prj_base` instead).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
2. **Generate `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md` via CLI**
   - Guard: do NOT preload `REQUIREMENTS.md`, `WORKFLOW.md`, or `REFERENCES.md`; do NOT use output redirection or manually rewrite `REFERENCES.md`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` (append `--detail compact` or `--detail full` ONLY if explicitly requested in `[User's Request]`) and verify exit `0` and explicit `success` (on failure, apply §4 Golden Cleanup Rule and stop with `STATUS_ERROR`).
3. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for ONLY `{{WT_PRJ_BASE}}/usereq/docs/REFERENCES.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(references): regenerate symbol and traceability index [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: References request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: References request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: References request completed with merge conflicting!`, and emit `STATUS_ERROR`.
4. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
