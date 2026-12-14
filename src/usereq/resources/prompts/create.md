---
description: "Executive skill delegated only by req-orchestrate: Create or complete REQUIREMENTS.md from existing source-code evidence, validate with srs-lint, and commit cleanly so downstream workflows can chain seamlessly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional focus scope or context for source-derived SRS creation (can be empty)"
---

# Create SRS from Existing Source Code

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: none. Creatable targets: `REQUIREMENTS.md`. Treat `[User's Request]` as optional focus guidance; ignore empty text or literal `$ARGUMENTS`.
- **Scope & authoring**: analyze source under `{{WT_SRC_PATHS}}` (manifests and targeted tests as read-only evidence only), create/update ONLY `REQUIREMENTS.md` in English reflecting actual code ("True State"), and commit via worktree so `req-orchestrate` can chain `req-create -> req-workflow`/`req-references` cleanly. Follow `{{TEMPLATE_PATH}}/Requirements_Template.md` and `{{GUIDELINES_DIR}}/RFC2119.md` (no `"shall"`, no comment-style requirements). Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}`; never use cross-call `cd`.
2. **Analyze source & write `{{WT_DOC_PATH}}/REQUIREMENTS.md`**
   - Read `Requirements_Template.md`, `RFC2119.md`, and any existing `{{WT_DOC_PATH}}/REQUIREMENTS.md` (use existing `WORKFLOW.md`/`REFERENCES.md` selectively if present).
   - Inspect main source under `{{WT_SRC_PATHS}}` (excluding unit tests, doc scripts, and helper launchers from feature inference; read manifests/lockfiles for dependency evidence).
   - Draft English SRS (max 3 heading levels): CLI/TUI/GUI/API behavior, configurability, component relationships, NFRs, and directory tree (max depth 3, or 4 for source dirs; exclude generated dirs). State `No explicit performance optimizations identified` unless code/benchmark evidence exists.
   - Format atomically once: `- **<ID>**: <RFC2119> <single sentence <= 35 words>.` (tables MAY attach to parent ID; preserve pre-existing IDs; ground every requirement in `file + symbol` evidence; record partial/buggy code faithfully as True State).
3. **Validate True State & run `srs-lint`**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` until exit `0`.
   - Verify every drafted requirement against code (`OK` if accurately reflecting code even when buggy; fix immediately if absent or contradicted).
4. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/REQUIREMENTS.md` via `git -C {{WT_GIT_BASE}} add`; check staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(srs): <DESCRIPTION> [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Create request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Create request completed with merge conflicting!` + `STATUS_ERROR`.
5. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
