---
description: "Executive skill delegated only by req-orchestrate: Draft or update only REQUIREMENTS.md from user-request text without inspecting source code, validate with srs-lint, and commit cleanly so downstream implementation can chain seamlessly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of the application or requirements to draft (English SRS output)"
---

# Draft SRS from User Request (Source-Free)

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: none. Creatable targets: `REQUIREMENTS.md`.
- **Source-free boundary**: author/update ONLY `REQUIREMENTS.md` in English from `[User's Request]` and explicit assumptions. NEVER read or infer behavior from source code (inspect path metadata only). Commit via worktree so `req-orchestrate` can chain `req-write -> req-implement` with a clean git tree.
- **Ambiguity & rules**: record minor defaults in `## **Assumptions**`; pause/ask on material product ambiguity. Follow `{{TEMPLATE_PATH}}/Requirements_Template.md` and `{{GUIDELINES_DIR}}/RFC2119.md` (no `"shall"`, no comment-style requirements).

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}`; never use cross-call `cd`.
2. **Author `{{WT_DOC_PATH}}/REQUIREMENTS.md` from `[User's Request]`**
   - Read `Requirements_Template.md`, `RFC2119.md`, and any existing `{{WT_DOC_PATH}}/REQUIREMENTS.md` (zero source-file reads).
   - Extract UI/CLI/API interfaces, configurability, component structure, requested libraries, NFRs, requested tests, and proposed directory tree (max depth 3, or 4 for source dirs; exclude generated dirs).
   - Write English atomic requirements (`- **<ID>**: <RFC2119> <single sentence <= 35 words>.` or structured table under parent ID; max 3 heading levels; preserve existing IDs if updating).
3. **Validate via `srs-lint`**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and fix any structural or RFC 2119 findings until exit `0`.
4. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/REQUIREMENTS.md` via `git -C {{WT_GIT_BASE}} add`; check staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(srs): <DESCRIPTION> [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Write request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Write request completed with merge conflicting!` + `STATUS_ERROR`.
5. **Present report**
   - Summarize outline, key requirements, and assumptions without claiming code-level evidence. Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
