---
description: "Executive skill delegated only by req-orchestrate: Produce a read-only, evidence-backed investigation grounded in SRS, runtime model, symbols, and source code, and route actionable follow-ups. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.1"
  argument-hint: "Description of the analysis or investigation to perform"
---

# Read-Only Analysis and Follow-Up Routing

## Contract & Pre-Flight
- **Orchestration & common rules**: follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 Pre-Flight via `cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, §2 linear shell & search order, §3 progressive loading, §6 delegation & English protocol lock). Direct calls route to `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`). Under Mode B inline delegation, jump straight to `## Steps`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none.
- **Strictly read-only**: zero file/test edits, zero worktrees, zero staging/commits, zero changes to `~/.config/cli-usereq` or `.usereq.conf`. Allowed git commands: `git -C {{ORIG_GIT_BASE}}` `status`, `diff`, `ls-files`, `grep --`, `rev-parse`, `branch --show-current`, `log`.
- **Tools & guidelines**: source search order `cli-usereq --prj-base={{ORIG_PRJ_BASE}} find <TAG> <PATTERN>` -> `ls` -> `find` -> `cli-usereq files-find <TAG> <PATTERN> <FILE...>` -> `grep`/`rg --` -> bounded `read` -> `bash`. Use `uv run` (fallback `.venv/bin/python`) read-only. Load ONLY style guides in `{{GUIDELINES_DIR}}` matching `{{LANGUAGES}}` (plus `RFC2119.md` when SRS edits will be recommended).

## Steps
1. **Verify docs & load lightweight metadata**
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error/`ERROR` emit `ERROR: Required docs check failed!` and stop).
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --summary --json` and `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`.
2. **Investigate `[User's Request]` progressively**
   - Read ONLY relevant sections/IDs in `REQUIREMENTS.md` (via `rg --`, `cli-usereq --prj-base={{ORIG_PRJ_BASE}} impact <REQ-ID...> --json`, or `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-diff --json`), `WORKFLOW.md` (`## Execution Units Index` + impacted units), and impacted symbols in `REFERENCES.md` or `cli-usereq find`.
   - Inspect involved source files under `{{SRC_PATHS}}` (and tests strictly read-only when relevant). Record concrete evidence (`file`, `symbol`, `line range`); label uncertain links as candidates.
3. **Route mandatory follow-ups**
   - Emit entries under `~~~NEXT_WORKFLOW` ONLY when actionable mandatory work remains (otherwise emit an empty block with no-work evidence). For prerequisite analysis, explicitly reconcile the suspended parent task ID.
   - **Mandatory routing map**:
     - Defect / behavior contradicting existing `REQUIREMENTS.md` -> `req-fix`
     - Existing SRS change + corresponding code/test updates -> `req-change`
     - Strictly additive new SRS requirements + implementation -> `req-new`
     - Focused uncovered existing SRS IDs (SRS unchanged) -> `req-cover`
     - End-to-end build from authoritative SRS (SRS unchanged) -> `req-implement`
     - Internal-only refactor (behavior & SRS unchanged) -> `req-refactor`
     - Full read-only requirement compliance audit -> `req-check`
     - Explicitly requested doc-only work -> `req-readme`, `req-workflow`, `req-references`, `req-flowchart`, `req-write`, `req-create`, `req-recreate`, `req-renumber`
   - Each follow-up requiring input gets a self-contained request (objective, REQ IDs, file/line evidence, constraints, acceptance criteria, unknowns). Mark proposed mutations `blocked` in `## **Outcome**` if the user requested read-only analysis only.
4. **Present read-only report**
   - Follow `Execution_Protocol_Common.md` §6: lock headings/tokens to English (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `req-<name>`, `STATUS_OK`/`STATUS_ERROR`); write prose in `[User's Request]` language.
   - Emit `STATUS_OK` on the final line when analysis completes normally (no repository changes is expected and NOT an error); emit `STATUS_ERROR` only on failure or unresolved blockers.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
