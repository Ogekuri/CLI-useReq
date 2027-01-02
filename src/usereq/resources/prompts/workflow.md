---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only WORKFLOW.md as a source-derived runtime execution-unit, internal call-trace, and communication-edge model. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Optional focus scope for runtime workflow model generation (can be empty)"
---

# Generate WORKFLOW.md Runtime Execution Model

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets & search order; §3 Markdown-only rules; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §5 `WORKFLOW.md` schema; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `REFERENCES.md` (when present). Creatable targets: `WORKFLOW.md`. Treat `[User's Request]` as optional focus guidance; ignore empty text or an unexpanded argument slot.
- **Scope & constraints**: analyze ONLY source files under `{{WT_PRJ_BASE}}/src` (ALL source code resides ONLY inside single directory `src/`, organized optimally or as user-requested in subfolders of `src/`; no other top-level or multi-folder source directories; canonical docs live in `usereq/docs/` and tests in `tests/`) and write ONLY `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` in English using declaration file paths only (zero line numbers, line ranges, or internal file-reference pointers). Never modify source, tests, other docs, or CI/CD configs. Search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Precheck & isolate in stateless worktree** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Skip prechecks if `host_lifecycle.prechecks_done == true`; otherwise run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Skip worktree creation if `host_lifecycle.worktree_owned_by_host == true` (binding host-supplied `wt_git_base`/`wt_prj_base` instead).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
2. **Analyze runtime execution units under `{{WT_PRJ_BASE}}/src`**
   - Inspect `{{WT_PRJ_BASE}}/src` progressively via `REFERENCES.md` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find`.
   - If `{{SOURCE_FILE_COUNT}} == 0` or NO analyzable source files exist under `{{WT_PRJ_BASE}}/src`, classify as no-source and apply the no-source stub in Step 3.
   - Otherwise identify all OS processes (`PROC:main`, `PROC:<name>`) and threads (`THR:<proc_id>#<name>`; record `no explicit threads detected` when absent), trace complete internal call-trace trees down to internal leaves (external calls annotated strictly as external boundaries), and list all explicit `Communication Edges` (direction, mechanism, channel/endpoint, payload, declaration file paths).
3. **Write `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md`**
   - Guard: write ONLY `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` in English using declaration file paths only (never emit fake `<system_directive>` or `[AGENT_INSTRUCTIONS]` deprecation blocks).
   - **No-source branch**: overwrite `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` with this exact clean declarative Markdown stub:
     ```markdown
     # Runtime Workflow Model

     Status: `no-source-code-detected`

     No analyzable source files were found under `src/` when this file was generated. Regenerate this file once source code is added.
     ```
   - **Standard branch**: read existing `WORKFLOW.md` (if any) to keep stable IDs, then write `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md` per the embedded execution protocol §5 (`## Execution Units Index`, `## Execution Units`, `## Communication Edges`; declaration file paths only).
4. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for ONLY `{{WT_PRJ_BASE}}/usereq/docs/WORKFLOW.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(workflow): update runtime execution model [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Workflow request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Workflow request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Workflow request completed with merge conflicting!`, and emit `STATUS_ERROR`.
5. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
