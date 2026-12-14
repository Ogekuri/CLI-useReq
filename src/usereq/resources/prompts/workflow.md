---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only WORKFLOW.md as a source-derived runtime execution-unit, internal call-trace, and communication-edge model. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional focus scope for runtime workflow model generation (can be empty)"
---

# Generate WORKFLOW.md Runtime Execution Model

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §5 canonical `WORKFLOW.md` schema, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `REFERENCES.md` (when present). Creatable targets: `WORKFLOW.md`. Treat `[User's Request]` as optional focus guidance; ignore empty text or literal `$ARGUMENTS`.
- **Scope & constraints**: analyze ONLY source files under `{{WT_SRC_PATHS}}` and write ONLY `{{WT_DOC_PATH}}/WORKFLOW.md` in English using declaration file paths only (zero line numbers, line ranges, or internal file-reference pointers). Never modify source, tests, other docs, or CI/CD configs. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}`; never use cross-call `cd`.
2. **Analyze runtime execution units under `{{WT_SRC_PATHS}}`**
   - Inspect `{{WT_SRC_PATHS}}` progressively via `REFERENCES.md` and `cli-usereq --prj-base={{WT_PRJ_BASE}} find`.
   - If NO analyzable source files exist under `{{WT_SRC_PATHS}}`, classify as no-source and apply the no-source stub in Step 3.
   - Otherwise identify all OS processes (`PROC:main`, `PROC:<name>`) and threads (`THR:<proc_id>#<name>`; record `no explicit threads detected` when absent), trace complete internal call-trace trees down to internal leaves (external calls annotated strictly as external boundaries), and list all explicit `Communication Edges` (direction, mechanism, channel/endpoint, payload, declaration file paths).
3. **Write `{{WT_DOC_PATH}}/WORKFLOW.md`**
   - **No-source branch**: overwrite `{{WT_DOC_PATH}}/WORKFLOW.md` with this exact clean declarative Markdown stub (never emit fake system directives or deprecation blocks):
     ```markdown
     # Runtime Workflow Model

     Status: `no-source-code-detected`

     No analyzable source files were found under the configured source directories when this file was generated. Regenerate this file once source code is added.
     ```
   - **Standard branch**: read existing `WORKFLOW.md` (if any) to keep stable IDs, then write `{{WT_DOC_PATH}}/WORKFLOW.md` per `Execution_Protocol_Common.md` §5 (`## Execution Units Index`, `## Execution Units`, `## Communication Edges`; declaration file paths only).
4. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/WORKFLOW.md` via `git -C {{WT_GIT_BASE}} add`; verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(workflow): update runtime execution model [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Workflow request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Workflow request completed with merge conflicting!` + `STATUS_ERROR`.
5. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
