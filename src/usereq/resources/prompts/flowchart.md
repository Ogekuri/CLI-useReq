---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only FLOWCHART.md as a source-derived, domain-neutral Mermaid primary-runtime flowchart. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Optional focus scope for primary-flow Mermaid diagram generation (can be empty)"
---

# Generate FLOWCHART.md Primary Runtime Diagram

## Contract & Pre-Flight
- **Orchestration & shared rules**: delegate only via `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`; under Mode B inline delegation start at `## Steps`). Follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 `context --json`, §2 linear shell/search, §4 stateless worktree honoring `host_lifecycle`, §6 English protocol lock).
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: `FLOWCHART.md`. Treat `[User's Request]` as optional focus guidance; ignore empty text or literal `$ARGUMENTS`.
- **Scope**: derive the primary runtime execution flow from `WORKFLOW.md`, `REFERENCES.md`, and source under `{{WT_SRC_PATHS}}`; write ONLY `{{WT_DOC_PATH}}/FLOWCHART.md` in English. Exclude unimplemented designs and secondary flows. Search via `cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.

## Domain-Neutral Mermaid Output Contract
- `{{WT_DOC_PATH}}/FLOWCHART.md` MUST contain ONLY a single fenced ```` ```mermaid ```` block starting with `graph TD` (zero prose outside the fence; zero internal working tags in visible labels).
- Group non-atomic internal steps into sequential alphabetical phases (`Phase A`, `Phase B`, ...), listing atomic internal operations as sequentially numbered parameterless prototypes (`1. load_config()`, `2. validate_input()`). Quote labels containing parentheses or brackets (`A["Phase A<br/>1. load_config()"]`).
- Represent real code-level branching predicates as diamond decision nodes (`{"condition"}`) in concise pseudo-code.
- **Balanced granularity & explicit bypasses**: keep sibling branches from the same decision node at comparable abstraction granularity. When an always-invoked wrapper internally checks an enable/disable flag, null/empty guard, or early pass-through return, hoist that predicate into an explicit decision diamond showing both the active-work path and the explicit pass-through path before reconverging at a join. Represent only real code-level skips.

## Steps
1. **Prechecks & isolate in stateless worktree** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (error -> `ERROR: Git status unclear!`) and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (error -> `ERROR: Required docs check failed!`).
   - Create `{{WORKTREE_NAME}}` via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` + `cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}}` (error -> `ERROR: Worktree generation failed!`). Bind `{{WT_GIT_BASE}}` / `{{WT_PRJ_BASE}}` / `{{WT_DOC_PATH}}` / `{{WT_SRC_PATHS}}`; never use cross-call `cd`.
2. **Trace primary flow & generate audited `{{WT_DOC_PATH}}/FLOWCHART.md`**
   - Read `WORKFLOW.md` (`## Execution Units Index` + primary call-trace), then inspect involved decision points and wrappers under `{{WT_SRC_PATHS}}` via `cli-usereq --prj-base={{WT_PRJ_BASE}} find`.
   - Draft the Mermaid `graph TD` diagram following the Domain-Neutral Mermaid Output Contract; audit syntax, quoted labels, balanced sibling granularity, explicit conditional/pass-through bypasses, and zero outer prose, then write `{{WT_DOC_PATH}}/FLOWCHART.md`.
3. **Stage, commit, merge & cleanup** (`Execution_Protocol_Common.md` §4; skip host-owned phases)
   - Stage ONLY `{{WT_DOC_PATH}}/FLOWCHART.md` via `git -C {{WT_GIT_BASE}} add`; verify staged list via `git -C {{WT_GIT_BASE}} diff --cached --name-only` (empty -> `No changes to commit.` + `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`).
   - Commit `docs(flowchart): update primary runtime Mermaid flowchart [useReq]`; verify clean with `cli-usereq --git-base={{WT_GIT_BASE}} git-check` (error -> `WARNING: Flowchart request completed with unclean git repository!` + `STATUS_ERROR`).
   - Merge via `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`: success -> `cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-delete {{WORKTREE_NAME}}`; conflict -> `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, `WARNING: Flowchart request completed with merge conflicting!` + `STATUS_ERROR`.
4. **Present report**
   - Follow §6 English protocol lock (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
