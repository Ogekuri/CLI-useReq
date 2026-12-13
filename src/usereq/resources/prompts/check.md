---
description: "Executive skill delegated only by req-orchestrate: Audit every SRS requirement against source code, traceability, and static-analysis evidence without modifying files. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq %%CLIUSEREQVERSION%%"
metadata:
  version: "0.41.0"
  argument-hint: "Optional context to focus the compliance audit (can be empty)"
---

# Read-Only Requirements Compliance Audit

## Contract & Pre-Flight
- **Orchestration & common rules**: follow `%%TEMPLATE_PATH%%/Execution_Protocol_Common.md` (§1 Pre-Flight via `cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, §2 linear shell & search order, §6 delegation & English protocol lock). Direct calls route to `req-orchestrate` (else emit `ERROR: Executive skill requires orchestration!`). Under Mode B inline delegation, jump straight to `## Steps`.
- **Doc contract**: Required inputs: `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`. Creatable targets: none. Treat `[User's Request]` as optional focus context; ignore empty text or literal `$ARGUMENTS`.
- **Strictly read-only**: zero file edits, zero test authoring/edits, zero worktrees, zero staging/commits, zero changes to `~/.config/cli-usereq` or `.usereq.conf`. Allowed git commands: `git -C {{ORIG_GIT_BASE}}` `status`, `diff`, `ls-files`, `grep --`, `rev-parse`, `branch --show-current`.
- **100% Audit invariant**: every requirement ID in `REQUIREMENTS.md` MUST receive an evidenced `OK` or `FAIL` verdict before finishing Step 2 (process in bounded batches if large).
- **Tools & guidelines**: source search order `cli-usereq --prj-base={{ORIG_PRJ_BASE}} find <TAG> <PATTERN>` -> `ls` -> `find` -> `cli-usereq files-find <TAG> <PATTERN> <FILE...>` -> `grep`/`rg --` -> bounded `read` -> `bash`. Load ONLY style guides in `{{GUIDELINES_DIR}}` matching `{{LANGUAGES}}` when drafting proposed patches.

## Steps
1. **Verify docs & run deterministic baselines**
   - Run `cli-usereq --prj-base={{ORIG_PRJ_BASE}} docs-check` (on error/`ERROR` emit `ERROR: Required docs check failed!` and stop).
   - Run in parallel:
     - `cli-usereq --prj-base={{ORIG_PRJ_BASE}} srs-lint --json`
     - `cli-usereq --prj-base={{ORIG_PRJ_BASE}} trace --json`
     - `cli-usereq --prj-base={{ORIG_PRJ_BASE}} static-check`
   - Treat `static-check` exit `0` with `NO_SOURCE_CODE_DETECTED` as valid no-source state. Ignore findings solely from external third-party dependencies while recording all project-code findings.
   - Read full `{{ORIG_PRJ_BASE}}/{{DOC_PATH}}/REQUIREMENTS.md`; use `trace --json` as the starting index and inspect `WORKFLOW.md`/`REFERENCES.md` selectively.
2. **Audit every requirement & draft `Implementation Delta` (only if gaps exist)**
   - Cross-reference every SRS requirement ID against actual source under `{{SRC_PATHS}}` (starting from `trace --json` `@satisfies` mappings, verified with `cli-usereq find` or bounded reads). Flag uncovered IDs, dangling `@satisfies`, and tombstoned IDs still referenced in code.
   - Progressive disclosure per ID: `OK` = compact `file + symbol + tool-verified line range` (or structural proof for architectural/negative rules; never `OK` without evidence); `FAIL` = file path, line numbers, and concise gap explanation.
   - If ALL requirements are `OK` and project `static-check` is clean, output exactly `All requirements are already covered. No changes needed.` and terminate.
   - If any `FAIL` exists, emit a patch-oriented `Implementation Delta` (file, symbol, changed snippet mapped to `FAIL` REQ IDs, conforming to `{{TEMPLATE_PATH}}/Document_Source_Code_in_Doxygen_Style.md` and `{{LANGUAGES}}` style guides). Do NOT author files or tests. Emit `req-cover` in `~~~NEXT_WORKFLOW` if authorized, or mark `blocked` in `## **Outcome**` for audit-only requests.
3. **Present audit report**
   - Follow `Execution_Protocol_Common.md` §6: lock headings/tokens to English (`## **Summary**`, `## **Outcome**`, Deltas, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `req-<name>`, `STATUS_OK`/`STATUS_ERROR`); write prose in `[User's Request]` language.
   - Emit `STATUS_OK` on the final line whenever the read-only audit completes normally (zero repo changes is expected and NOT an error); emit `STATUS_ERROR` only if the audit could not complete.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
