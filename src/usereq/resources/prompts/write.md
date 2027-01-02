---
description: "Executive skill delegated only by req-orchestrate: Draft or update only REQUIREMENTS.md from user-request text without inspecting source code, validate with srs-lint, and commit cleanly so downstream implementation can chain seamlessly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.88.0"
metadata:
  version: "0.88.0"
  usereq-protocol: "1"
  argument-hint: "Description of the application or requirements to draft (English SRS output)"
---

# Draft SRS from User Request (Source-Free)

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets; §3 source-free exemption; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: none. Creatable targets: `REQUIREMENTS.md`.
- **Source-free boundary**: author/update ONLY `REQUIREMENTS.md` in English from `[User's Request]` and explicit assumptions. NEVER read or infer behavior from source code (inspect path metadata only), NEVER run `trace`, and skip pre-authoring `srs-lint` even when `REQUIREMENTS.md` already exists. Commit via worktree so `req-orchestrate` can chain `req-write -> req-implement` with a clean git tree.
- **Ambiguity & rules**: record minor defaults in `## **Assumptions**`; pause/ask on material product ambiguity. Follow `{{TEMPLATE_PATH}}/Requirements_Template.md` and `{{GUIDELINES_DIR}}/RFC2119.md` (`{{TODO: ...}}` draft placeholders, parent-attached structured tables, lifecycle markers immediately after ID such as `- **REQ-001** [UNIMPLEMENTED]: ...`, no `"shall"`, no comment-style requirements).

## Steps
1. **Precheck & isolate in stateless worktree** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Guard: NEVER run `trace` or read source files in this workflow; skip pre-authoring `srs-lint` even if `REQUIREMENTS.md` exists.
   - Skip prechecks if `host_lifecycle.prechecks_done == true`; otherwise run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Skip worktree creation if `host_lifecycle.worktree_owned_by_host == true` (binding host-supplied `wt_git_base`/`wt_prj_base` instead).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
2. **Author `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md` from `[User's Request]`**
   - Guard: edit ONLY `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`; zero source-file reads and zero `trace` calls.
   - Read `Requirements_Template.md`, `RFC2119.md`, and any existing `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`.
   - Extract UI/CLI/API interfaces, configurability, component structure, requested libraries, NFRs, requested tests, and proposed directory tree (max depth 3, or 4 for `src/`; ALL source code resides ONLY inside subfolders of `src/` — single directory, canonical docs in `usereq/docs/`, tests in `tests/`; exclude generated dirs).
   - Write English atomic requirements (`- **<ID>**: <RFC2119> <single sentence <= 35 words>.` or parent-attached structured table; max 3 heading levels; place lifecycle markers immediately after ID; use `{{TODO: ...}}` only for open draft fields clearly called out for user resolution; preserve existing IDs if updating).
3. **Validate via bounded `srs-lint`**
   - Validate via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` (bounded: initial check + max 2 targeted fixes for structural or RFC 2119 findings; on persistent errors, apply §4 Golden Cleanup Rule and stop with `STATUS_ERROR`).
4. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for ONLY `{{WT_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(srs): <DESCRIPTION> [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Write request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Write request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Write request completed with merge conflicting!`, and emit `STATUS_ERROR`.
5. **Present report**
   - Summarize outline, key requirements, and assumptions without claiming code-level evidence. Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
