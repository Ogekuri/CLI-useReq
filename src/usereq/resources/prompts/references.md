---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only REFERENCES.md as a source-derived symbol and reverse SRS traceability index via cli-usereq references. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional detail mode guidance (e.g., compact or full; default CLI behavior)"
---

# Generate REFERENCES.md Symbol and Traceability Index

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: none. Creatable targets: `REFERENCES.md`. Treat `[User's Request]` as optional CLI flag guidance (`--detail compact` or `--detail full`); ignore empty text or literal `$ARGUMENTS`.
- **Zero-preload deterministic scope**: generate ONLY `{{WT_DOC_PATH}}/REFERENCES.md` directly via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` (which also emits the reverse `SRS-ID -> Symbols` index). Do NOT preload `REQUIREMENTS.md`, `WORKFLOW.md`, or `REFERENCES.md`, and do NOT manually edit the generated file.

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}`; never use cross-call `cd`.
2. **Generate `{{WT_DOC_PATH}}/REFERENCES.md` via CLI**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` (append `--detail compact` or `--detail full` ONLY if explicitly requested in `[User's Request]`). No output redirection or manual rewrites.
3. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/REFERENCES.md` via `git -C {{WT_GIT_BASE}} add`; verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(references): regenerate symbol and traceability index [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: References request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: References request completed with merge conflicting!` + `STATUS_ERROR`.
4. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
