---
description: "Executive skill delegated only by req-orchestrate: Generate and commit only FLOWCHART.md as a source-derived, domain-neutral Mermaid primary-runtime flowchart. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.87.0"
metadata:
  version: "0.87.0"
  usereq-protocol: "1"
  argument-hint: "Optional focus scope for primary-flow Mermaid diagram generation (can be empty)"
---

# Generate FLOWCHART.md Primary Runtime Diagram

## Activation Gate & Pre-Flight
- **Orchestration gate**: run ONLY on delegation from `req-orchestrate`. Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies`, `## Domain-Neutral Mermaid Output Contract`, and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets & search order; §3 Markdown-only rules; §4 5-flag `host_lifecycle`, 4 elementary pre-write checks, `git-wt-create --json`, Golden Cleanup Rule; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: `FLOWCHART.md`. Treat `[User's Request]` as optional focus guidance; ignore empty text or an unexpanded argument slot.
- **Scope**: derive the primary runtime execution flow from `WORKFLOW.md`, `REFERENCES.md`, and source under `{{WT_PRJ_BASE}}/src`; write ONLY `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md` in English. ALL source code resides ONLY inside single directory `src/` (organized optimally or as user-requested in subfolders of `src/`; no other top-level or multi-folder source directories); canonical docs live in `usereq/docs/` and tests in `tests/`. Exclude unimplemented designs and secondary flows. Search via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find` / `USEREQ_NO_UPDATE_CHECK=1 cli-usereq files-find`; run Python read-only via `uv run` / `.venv/bin/python`.
- **No-source exit policy (`source_file_count == 0`)**: when `{{SOURCE_FILE_COUNT}} == 0` (or `WORKFLOW.md` reports `no-source-code-detected` and no analyzable source files exist under `{{WT_PRJ_BASE}}/src`), NEVER fabricate a runtime flowchart; apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`), record the no-source explanation in `## **Outcome**`, emit an empty `~~~NEXT_WORKFLOW` block, and exit cleanly with a full §6 report and `STATUS_OK`.

## Domain-Neutral Mermaid Output Contract
- `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md` MUST contain ONLY a single fenced ```` ```mermaid ```` block starting with `graph TD` (zero prose outside the fence; zero internal working tags in visible labels).
- Group non-atomic internal steps into sequential alphabetical phases (`Phase A`, `Phase B`, ...), listing atomic internal operations as sequentially numbered parameterless prototypes (`1. load_config()`, `2. validate_input()`). Quote labels containing parentheses or brackets (`A["Phase A<br/>1. load_config()"]`).
- Represent real code-level branching predicates as diamond decision nodes (`{"condition"}`) in concise pseudo-code.
- **Balanced granularity & explicit bypasses**: keep sibling branches from the same decision node at comparable abstraction granularity. When an always-invoked wrapper internally checks an enable/disable flag, null/empty guard, or early pass-through return, hoist that predicate into an explicit decision diamond showing both the active-work path and the explicit pass-through path before reconverging at a join. Represent only real code-level skips.

## Steps
1. **Prechecks & isolate in stateless worktree** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Skip prechecks if `host_lifecycle.prechecks_done == true`; otherwise run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` (on error emit `ERROR: Git status unclear!` and stop with `STATUS_ERROR`).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error emit `ERROR: Required docs check failed!` and stop with `STATUS_ERROR`).
   - Skip worktree creation if `host_lifecycle.worktree_owned_by_host == true` (binding host-supplied `wt_git_base`/`wt_prj_base` instead).
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} git-wt-name` and retain literal `{{WORKTREE_NAME}}`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{ORIG_GIT_BASE}} --prj-base={{ORIG_PRJ_BASE}} git-wt-create {{WORKTREE_NAME}} --json` (on error emit `ERROR: Worktree generation failed!` and stop with `STATUS_ERROR`).
   - Bind `{{WT_GIT_BASE}}` from `wt_git_base` and `{{WT_PRJ_BASE}}` from `wt_prj_base`, set `created_worktree_here = true`, and pass the 4 elementary pre-write consistency checks (§4) without cross-call `cd`.
2. **Trace primary flow & generate audited `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md` (or exit on no-source)**
   - Guard: check `{{SOURCE_FILE_COUNT}}` and `WORKFLOW.md` first; write ONLY `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md` when analyzable source exists.
   - **No-source exit branch**: if `{{SOURCE_FILE_COUNT}} == 0` or `WORKFLOW.md` has `Status: \`no-source-code-detected\`` with no analyzable source files under `{{WT_PRJ_BASE}}/src`, do NOT write or fabricate `FLOWCHART.md`; apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`), document `No analyzable source code detected; FLOWCHART.md not generated.` in `## **Outcome**`, emit an empty `~~~NEXT_WORKFLOW`, and proceed directly to Step 4 with `STATUS_OK`.
   - Read `WORKFLOW.md` (`## Execution Units Index` + primary call-trace), then inspect involved decision points and wrappers under `{{WT_PRJ_BASE}}/src` via `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} find`.
   - Draft the Mermaid `graph TD` diagram following `## Domain-Neutral Mermaid Output Contract`; audit syntax, quoted labels, balanced sibling granularity, explicit conditional/pass-through bypasses, and zero outer prose before writing `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md`.
3. **Stage, commit, merge & cleanup** (the embedded execution protocol §4; honor 5-flag `host_lifecycle`)
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{WT_PRJ_BASE}} workflow-state --json` to verify in-scope `staged`/`unstaged`/`untracked`/`deleted`/`renamed` changes.
   - Run explicit `git -C {{WT_GIT_BASE}} add` for ONLY `{{WT_PRJ_BASE}}/usereq/docs/FLOWCHART.md`.
   - Run `git -C {{WT_GIT_BASE}} diff --cached --name-only`.
   - If staged list is empty AND `workflow-state --json` confirms zero in-scope changes remain, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`) and emit a full §6 report with `No changes to commit.` in `## **Outcome**`, empty `~~~NEXT_WORKFLOW`, and `STATUS_OK`.
   - Skip commit if `host_lifecycle.commit_owned_by_host == true`; otherwise run `git -C {{WT_GIT_BASE}} commit -m "docs(flowchart): update primary runtime Mermaid flowchart [useReq]"` and `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --git-base={{WT_GIT_BASE}} git-check` (on error report `WARNING: Flowchart request completed with unclean git repository!` and emit `STATUS_ERROR`).
   - Skip merge if `host_lifecycle.merge_owned_by_host == true`; otherwise run pre-merge `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` (if origin is dirty or `head_commit` drifted, preserve branch without deleting, report `WARNING: Flowchart request completed with merge conflicting!`, and emit `STATUS_ERROR`), then run `git -C {{ORIG_GIT_BASE}} merge {{WORKTREE_NAME}}`.
   - On clean merge, apply §4 Golden Cleanup Rule (`git-wt-delete` ONLY IF `created_worktree_here == true` AND `cleanup_owned_by_host == false`).
   - On merge conflict, run `git -C {{ORIG_GIT_BASE}} merge --abort`, preserve branch, report `WARNING: Flowchart request completed with merge conflicting!`, and emit `STATUS_ERROR`.
4. **Present report**
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
