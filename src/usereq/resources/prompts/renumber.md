---
description: "Executive skill delegated only by req-orchestrate: Deterministically renumber SRS requirement IDs, update internal cross-references and code/test @satisfies tags via cli-usereq srs-renumber, regenerate REFERENCES.md, verify traceability, and commit cleanly. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional renumbering options (e.g., request flattening prefixes; default preserves prefixes)"
---

# Deterministically Renumber SRS IDs and Update Traceability

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`. Creatable targets: `REFERENCES.md`. Treat `[User's Request]` as optional options (default `--preserve-prefixes`; pass `--no-preserve-prefixes` ONLY if explicitly requested); ignore empty text or literal `$ARGUMENTS`.
- **Deterministic CLI scope**: delegate all ID rewriting, internal cross-references, and `@satisfies` migrations to `cli-usereq srs-renumber`, and regenerate `REFERENCES.md` via `cli-usereq references`. Never manually rewrite SRS prose, headings, ordering, or application logic; do NOT preload `WORKFLOW.md` or `REFERENCES.md`. For broken-reference triage, search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find` or `rg --`.

## Steps
1. **Precheck & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}` / `{{WT_TEST_PATH}}`; never use cross-call `cd`.
2. **Execute deterministic CLI renumbering & regenerate `REFERENCES.md`**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-renumber --apply --update-code --preserve-prefixes --json` (replace `--preserve-prefixes` with `--no-preserve-prefixes` ONLY if `[User's Request]` explicitly asks to collapse prefixes).
   - Capture the emitted `old -> new` mapping JSON. On failure, delete worktree via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`, report findings, and emit `STATUS_ERROR`.
   - Regenerate `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index`.
3. **Verify zero broken references & traceability**
   - Run `cli-usereq --prj-base={{WT_PRJ_BASE}} srs-lint --json` and `cli-usereq --prj-base={{WT_PRJ_BASE}} trace --json` (confirm 0 broken references and 0 orphan `@satisfies`).
   - Check `git -C {{WT_GIT_BASE}} diff --stat` and source/test diff to confirm code/test edits touch ONLY `@satisfies` annotations.
4. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Explicitly `git -C {{WT_GIT_BASE}} add` `{{WT_DOC_PATH}}/REQUIREMENTS.md`, updated source/test files (`@satisfies`-only edits), and `{{WT_DOC_PATH}}/REFERENCES.md` (if changed).
   - Verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(srs): renumber requirement IDs and update traceability [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Renumber request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Renumber request completed with merge conflicting!` + `STATUS_ERROR`.
5. **Present report**
   - Include the `old -> new` ID mapping summary in `## **Requirement Delta**` / `## **Evidence**`. Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
