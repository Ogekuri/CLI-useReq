---
description: "Executive skill delegated only by req-orchestrate when explicitly requested: Execute GAlias-compatible version inspection (ver), version updates (chver), releases (release), or release publication recovery (release --resume) directly on the target repository using .usereq.conf. Activate only when the target project contains the cli-usereq configuration file .usereq.conf."
compatibility: "cli-usereq 0.88.0"
metadata:
  version: "0.88.0"
  usereq-protocol: "1"
  argument-hint: "Explicit release or version action (e.g., ver, chver 1.2.3, release patch, release minor --dev, release --resume)"
---

# Execute Explicit Release and Version Management

## Activation Gate & Pre-Flight
- **Orchestration & explicit-request gate**: run ONLY on delegation from `req-orchestrate` when `[User's Request]` explicitly asks for a release, release resume, or version action (`ver`, `chver`, `release`, or `release --resume`). Redirect direct user calls unchanged to `req-orchestrate` (emit `ERROR: Executive skill requires orchestration!` only if `req-orchestrate` is unavailable).
- **Mode B inline rule**: under Mode B inline delegation, skip ONLY this section and the final argument slot; MUST always observe `## Role Invariants & Policies` and `## Steps`.
- **Pre-Flight**: follow the embedded execution protocol §1 by resolving `{{ORIG_PRJ_BASE}}`, running `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json`, enforcing the §1 Protocol `"1"` compatibility gate, and binding `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}`.

## Role Invariants & Policies
- Read and apply the complete embedded execution protocol below before acting. Use `%%TEMPLATE_PATH%%` as the fallback authoring template directory only.
- **Shared rules**: follow the embedded execution protocol (§2 linear single-command bullets, release CLI base parameters; §4 non-worktree exception for `req-release`; §6 5-point inline handoff checklist & English protocol lock). Prefix EVERY runnable `cli-usereq` command with `USEREQ_NO_UPDATE_CHECK=1`.
- **Direct non-worktree execution**: NEVER create a stateless worktree for `req-release` because releases create commits, fast-forward merge configured branches (`work` -> `develop` -> `master`), tag `v<version>`, and push to `origin` on the real repository. Always execute strictly against `{{ORIG_PRJ_BASE}}` and `{{ORIG_GIT_BASE}}`.
- **Authorized CLI surface & zero config tampering**: execute ONLY linear `cli-usereq` `ver`, `chver`, or `release` commands with `--prj-base={{ORIG_PRJ_BASE}}` and `--git-base={{ORIG_GIT_BASE}}`. NEVER modify `.usereq.conf`, `~/.config/cli-usereq`, or `.galias.conf`, and NEVER invoke `galias` or `g`.
- **Fail-closed safety**: NEVER guess an ambiguous release level (`patch` vs `minor` vs `major`), NEVER supply an unrequested `--dev` or `--include-patch` flag, NEVER automatically retry a failed `git push`, and NEVER run destructive git resets (`git reset --hard`, `git checkout --`, `git clean -fd`) to recover from a failed release step.
- **Decision examples**:
  - `PASS`: `[User's Request]` explicitly asks to run a minor release on `develop` -> run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} release minor --dev`, capture exact output, and report with empty `~~~NEXT_WORKFLOW` and `STATUS_OK`.
  - `STOP`: `[User's Request]` asks to "release the project" without specifying `patch`, `minor`, `major`, or `--resume` -> refuse without mutating repository state, report the ambiguity under `Blocked Pending Work` in `## **Outcome**`, and emit `STATUS_ERROR`.
  - `STOP`: `pre_release_check`, `build_script`, prerequisite verification, or `git push` fails -> do NOT retry pushes or modify `.usereq.conf`; preserve the exact failure and recovery command verbatim in `## **Outcome**` and emit `STATUS_ERROR`.

## Steps
1. **Validate explicit release intent & capture baseline state**
   - Guard: verify `[User's Request]` unambiguously specifies exactly one supported action (`ver` with optional `--verbose`/`--debug`, `chver <major.minor.patch>`, `release <patch|minor|major>` with optional `--dev`/`--include-patch`, or `release --resume` with optional level and `--dev`); if ambiguous, malformed, or requesting unsupported options (such as removed `--exec`), stop immediately without executing any mutation and emit `STATUS_ERROR`.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` to capture pre-action `branch`, `head_commit`, `is_clean`, and `content_hash`.
   - For read-only `ver` requests, proceed directly to Step 2 without requiring a clean working tree. For `chver`, `release`, or `release --resume`, note pre-action cleanliness and let the CLI fail closed if release prerequisites are unmet.
2. **Execute the requested CLI release or version command**
   - Guard: invoke at most ONE linear `cli-usereq` action matching the user's explicit request directly on `{{ORIG_PRJ_BASE}}` and `{{ORIG_GIT_BASE}}`; NEVER create a worktree, NEVER alter `.usereq.conf`, and NEVER auto-retry a failed push.
   - Version inspection (`ver`): run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} ver` (appending `--verbose` or `--debug` only when requested).
   - Version update (`chver`): run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} chver <major.minor.patch>`.
   - Full or develop release (`release`): run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} release <patch|minor|major>` (appending `--dev` and/or `--include-patch` only when requested).
   - Resume publication (`release --resume`): run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} release --resume` (adding `<patch|minor|major>` and/or `--dev` only when requested).
   - On non-zero exit code, record the exact command, exit code, stdout/stderr diagnostics, and any emitted `--resume` recovery guidance in `## **Outcome**` and `## **Verification Delta**`, leave the repository untouched, and finish with `STATUS_ERROR`.
3. **Capture post-action state & present report**
   - Guard: NEVER enqueue follow-up `req-release` tasks or fabricate recovery actions on failure.
   - Run `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} workflow-state --json` to record post-action `branch`, `head_commit`, `is_clean`, and `content_hash`.
   - Follow §6 English protocol lock and 5-point inline handoff checklist (`## **Summary**`, `## **Outcome**`, `## **Verification Delta**`, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`, `~~~NEXT_WORKFLOW`, `STATUS_OK` / `STATUS_ERROR`) with prose in `[User's Request]` language.

<h2 id="users-request">User's Request</h2>
%%ARGS%%
