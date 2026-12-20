#!/usr/bin/env bash
# @file scripts/prompts-update.sh
# @brief Updates bundled useReq prompts and document templates from the latest CLI-Prompts release.
# @details Verifies that the three repository target paths are clean (preserving unrelated
#     edits), clones the upstream CLI-Prompts `master` branch (never `develop`) into a
#     temporary directory, resolves the latest canonical release exclusively from GitHub
#     `releases/latest` JSON (rejecting non-object, draft, prerelease, missing,
#     non-canonical, unresolvable, or non-`master`-reachable tags with zero fallback to
#     `develop` tags or branch HEAD), checks version ordering via `should_proceed_update`,
#     checks out the resolved release tag, validates the upstream catalog pre-swap via
#     `catalog-check --source <clone>/src --tag <tag> --json`, backs up the three target
#     paths in `WORK_DIR`, performs timestamp-preserving synchronization, writes
#     `src/usereq/resources/prompts-version.txt`, and creates one path-limited commit with
#     canonical subject `change(prompts): Update bundled prompts from <previous_version>
#     to <new_version> [useReq]`. Any failure after backup rolls back the three target paths
#     and their git index state to exact pre-run content via the `EXIT` trap. All diagnostic
#     logs route to `stderr` so stdout stays clean for command substitutions.
# @satisfies SRS-375, SRS-376, SRS-377, SRS-378, SRS-379, SRS-380, SRS-496, SRS-599, SRS-600, SRS-601, SRS-602, SRS-603, SRS-604, SRS-800, SRS-801, SRS-802, SRS-826, SRS-827

set -euo pipefail

PROMPTS_REPO_URL_PRIMARY="https://github.com/Ogekuri/CLI-Prompts.git"
PROMPTS_REPO_URL_FALLBACK="https://github.com/Ogekuri/CLI-Prompts"
PROMPTS_REPO_URL_SSH="git@github.com:Ogekuri/CLI-Prompts.git"
PROMPTS_RELEASE_API_URL="https://api.github.com/repos/Ogekuri/CLI-Prompts/releases/latest"
PROMPTS_BRANCH="master"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TARGET_ROOT="${REPO_ROOT}/src/usereq/resources"

## @brief Stores the CLI-Prompts version marker path relative to the repository root.
## @details Read before the update and overwritten with the resolved version after
##     successful synchronization. The constant is immutable at runtime.
## @satisfies SRS-378
PROMPTS_VERSION_REL="src/usereq/resources/prompts-version.txt"

## @brief Stores the upstream prompts source directory, relative to the cloned repository root.
## @details The CLI-Prompts repository keeps every prompt template as one Markdown
##     file below `src/prompts`. The constant is immutable at runtime.
## @satisfies SRS-375
PROMPTS_SOURCE_REL="src/prompts"

## @brief Stores the bundled prompts target directory, relative to the repository root.
## @details Fully replaced by the staged upstream copy during synchronization.
##     The constant is immutable at runtime.
## @satisfies SRS-375
PROMPTS_TARGET_REL="src/usereq/resources/prompts"

## @brief Stores the upstream document-templates source directory, relative to the cloned repository root.
## @details The CLI-Prompts repository keeps every document template as one
##     Markdown file below `src/templates`. The constant is immutable at runtime.
## @satisfies SRS-496
TEMPLATES_SOURCE_REL="src/templates"

## @brief Stores the bundled document-templates target directory, relative to the repository root.
## @details Fully replaced by the staged upstream copy during synchronization.
##     The constant is immutable at runtime.
## @satisfies SRS-496
TEMPLATES_TARGET_REL="src/usereq/resources/templates"

WORK_DIR=""
STAGING_DIR=""
BACKUP_ROOT=""
SWAP_ACTIVE=0
COMMIT_SUCCEEDED=0
PROMPTS_EXISTED=0
TEMPLATES_EXISTED=0
VERSION_EXISTED=0

## @brief Writes one progress message to stderr.
## @details Emits the supplied message fragments joined by single spaces followed
##     by one newline to `stderr` so stdout remains strictly reserved for machine
##     values returned via command substitution. Runtime is O(n) in message length.
##     Side effect: writes to `stderr`.
## @param[in] ... {string} Progress message fragments.
## @return {void} No return value.
## @satisfies SRS-826
log() {
  printf '%s\n' "$*" >&2
}

## @brief Aborts the updater with one deterministic diagnostic.
## @details Writes the supplied diagnostic prefixed with `ERROR: ` to `stderr`
##     and terminates the process with exit code `1`. Runtime is O(n) in message
##     length. Side effects include `stderr` output and process exit; the `EXIT`
##     trap rolls back uncommitted target swaps and removes temporary directories.
## @param[in] message {string} Failure diagnostic.
## @return {never} Never returns.
fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

## @brief Restores the three target paths and their index entries from `BACKUP_ROOT`.
## @details Resets git index entries strictly for `${PROMPTS_TARGET_REL}`,
##     `${TEMPLATES_TARGET_REL}`, and `${PROMPTS_VERSION_REL}` without touching any
##     unrelated staged or unstaged edits, removes partially written targets, and
##     restores exact pre-run files or absence from `${BACKUP_ROOT}`. Runtime is O(N)
##     in backed-up file bytes. Side effects: mutates only the three target paths and
##     their index entries.
## @return {void} No return value.
## @satisfies SRS-380, SRS-604, SRS-827
rollback_targets() {
  local target_specs=(
    "${PROMPTS_TARGET_REL}"
    "${TEMPLATES_TARGET_REL}"
    "${PROMPTS_VERSION_REL}"
  )
  log "Rolling back bundled prompts targets and git index state..."
  git -C "${REPO_ROOT}" reset -q HEAD -- "${target_specs[@]}" >/dev/null 2>&1 || true

  rm -rf -- "${REPO_ROOT:?}/${PROMPTS_TARGET_REL}" || true
  if [ "${PROMPTS_EXISTED}" -eq 1 ] && [ -e "${BACKUP_ROOT}/prompts" ]; then
    mkdir -p "$(dirname "${REPO_ROOT}/${PROMPTS_TARGET_REL}")" || true
    cp -a "${BACKUP_ROOT}/prompts" "${REPO_ROOT}/${PROMPTS_TARGET_REL}" || true
  fi

  rm -rf -- "${REPO_ROOT:?}/${TEMPLATES_TARGET_REL}" || true
  if [ "${TEMPLATES_EXISTED}" -eq 1 ] && [ -e "${BACKUP_ROOT}/templates" ]; then
    mkdir -p "$(dirname "${REPO_ROOT}/${TEMPLATES_TARGET_REL}")" || true
    cp -a "${BACKUP_ROOT}/templates" "${REPO_ROOT}/${TEMPLATES_TARGET_REL}" || true
  fi

  rm -f -- "${REPO_ROOT}/${PROMPTS_VERSION_REL}" || true
  if [ "${VERSION_EXISTED}" -eq 1 ] && [ -e "${BACKUP_ROOT}/prompts-version.txt" ]; then
    mkdir -p "$(dirname "${REPO_ROOT}/${PROMPTS_VERSION_REL}")" || true
    cp -a "${BACKUP_ROOT}/prompts-version.txt" "${REPO_ROOT}/${PROMPTS_VERSION_REL}" || true
  fi
}

## @brief Performs transactional rollback on failure and removes temporary directories.
## @details Invoked through the `EXIT` trap on every exit path. When a target swap
##     started (`SWAP_ACTIVE=1`) and commit creation did not complete
##     (`COMMIT_SUCCEEDED=0`), delegates to `rollback_targets` before removing
##     `STAGING_DIR` and `WORK_DIR`. Runtime is O(1) plus rollback and removal cost.
##     Side effects include optional target rollback and temp-directory removal.
## @return {void} No return value.
## @satisfies SRS-379, SRS-604, SRS-827
cleanup() {
  if [ "${SWAP_ACTIVE}" -eq 1 ] && [ "${COMMIT_SUCCEEDED}" -ne 1 ]; then
    rollback_targets
  fi
  if [ -n "${STAGING_DIR}" ]; then
    rm -rf "${STAGING_DIR}" || true
  fi
  if [ -n "${WORK_DIR}" ]; then
    rm -rf "${WORK_DIR}" || true
  fi
}

## @brief Verifies that one required external tool is available.
## @details Probes the executable search path for the requested tool name and
##     aborts through `fail(...)` when the probe fails. Runtime is O(1) plus one
##     `PATH` lookup. No external state is mutated.
## @param[in] tool {string} Executable name to probe.
## @return {void} No return value.
require_tool() {
  command -v "$1" >/dev/null 2>&1 || fail "Required tool not found: $1"
}

## @brief Executes one git command with every interactive credential prompt disabled.
## @details Runs `git "$@"` with `GIT_TERMINAL_PROMPT=0` and
##     `GIT_ASKPASS=/bin/true` so any credential challenge terminates
##     immediately with an empty answer instead of blocking on terminal or
##     askpass input. Runtime equals the wrapped git command. Side effects are
##     limited to the wrapped git invocation.
## @param[in] ... {string} Git command and arguments.
## @return {integer} Exit status of the wrapped git command.
## @satisfies SRS-379
git_no_prompts() {
  GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/true git "$@"
}

## @brief Verifies the three target paths have no dirty working-tree, index, or untracked state.
## @details Inspects `git status --porcelain --untracked-files=all` restricted strictly
##     to `${PROMPTS_TARGET_REL}`, `${TEMPLATES_TARGET_REL}`, and `${PROMPTS_VERSION_REL}`.
##     Unrelated modified, staged, or untracked files outside those three paths are
##     ignored and preserved untouched. Runtime is O(T) over target files. Side effects:
##     read-only git status probe.
## @return {void} No return value.
## @throws Exits through `fail(...)` when any of the three target paths is dirty.
## @satisfies SRS-380
verify_targets_clean() {
  local target_specs=(
    "${PROMPTS_TARGET_REL}"
    "${TEMPLATES_TARGET_REL}"
    "${PROMPTS_VERSION_REL}"
  )
  local dirty_status
  dirty_status="$(git -C "${REPO_ROOT}" status --porcelain --untracked-files=all -- "${target_specs[@]}")" \
    || fail "Unable to inspect git status for bundled prompts target paths."
  if [ -n "${dirty_status}" ]; then
    fail "Target paths are not clean in git status; commit or revert changes under ${PROMPTS_TARGET_REL}, ${TEMPLATES_TARGET_REL}, and ${PROMPTS_VERSION_REL} before updating."
  fi
}

## @brief Captures exact backups of the three target paths inside `WORK_DIR` before swapping.
## @details Records whether each target path existed prior to the swap and copies every
##     existing target into `${WORK_DIR}/backup` preserving attributes. Marks
##     `SWAP_ACTIVE=1` so the `EXIT` trap rolls back automatically on any subsequent
##     failure before `commit_update` succeeds. Runtime is O(N) over target bytes.
##     Side effects: creates backup files under `WORK_DIR` and mutates backup globals.
## @return {void} No return value.
## @throws Exits through `fail(...)` if backup creation fails.
## @satisfies SRS-604, SRS-827
backup_targets() {
  BACKUP_ROOT="${WORK_DIR}/backup"
  mkdir -p "${BACKUP_ROOT}" || fail "Unable to create backup directory in ${WORK_DIR}."

  PROMPTS_EXISTED=0
  TEMPLATES_EXISTED=0
  VERSION_EXISTED=0

  if [ -e "${REPO_ROOT}/${PROMPTS_TARGET_REL}" ]; then
    PROMPTS_EXISTED=1
    cp -a "${REPO_ROOT}/${PROMPTS_TARGET_REL}" "${BACKUP_ROOT}/prompts" \
      || fail "Unable to back up ${PROMPTS_TARGET_REL}."
  fi
  if [ -e "${REPO_ROOT}/${TEMPLATES_TARGET_REL}" ]; then
    TEMPLATES_EXISTED=1
    cp -a "${REPO_ROOT}/${TEMPLATES_TARGET_REL}" "${BACKUP_ROOT}/templates" \
      || fail "Unable to back up ${TEMPLATES_TARGET_REL}."
  fi
  if [ -e "${REPO_ROOT}/${PROMPTS_VERSION_REL}" ]; then
    VERSION_EXISTED=1
    cp -a "${REPO_ROOT}/${PROMPTS_VERSION_REL}" "${BACKUP_ROOT}/prompts-version.txt" \
      || fail "Unable to back up ${PROMPTS_VERSION_REL}."
  fi

  SWAP_ACTIVE=1
  COMMIT_SUCCEEDED=0
}

## @brief Reads one stored CLI-Prompts version marker file.
## @details Returns the first line of the marker file with all surrounding
##     whitespace removed when the file exists and is non-empty; otherwise
##     returns the literal `unknown` so missing or empty version markers are
##     handled deterministically. Runtime is O(n) in file size. Side effects are
##     limited to filesystem reads.
## @param[in] marker_path {string} Absolute version marker file path.
## @return {string} Trimmed stored version or `unknown` on `stdout`.
## @satisfies SRS-378
read_version_file() {
  local marker_path="$1"
  local version=""
  if [ -f "${marker_path}" ] && [ -s "${marker_path}" ]; then
    version="$(head -n 1 "${marker_path}" | tr -d '[:space:]' || true)"
  fi
  if [ -z "${version}" ]; then
    version="unknown"
  fi
  printf '%s\n' "${version}"
}

## @brief Derives the release version from one resolved upstream synchronization ref.
## @details Strips the `refs/tags/` prefix from a release-tag ref so the printed
##     version and the stored version marker share one deterministic release identity.
##     Runtime is O(n) in ref length. No external state is mutated.
## @param[in] release_ref {string} Resolved `refs/tags/<tag>` ref.
## @return {string} Release version on `stdout`.
## @satisfies SRS-376
resolve_release_version() {
  local release_ref="$1"
  case "${release_ref}" in
    refs/tags/*)
      printf '%s\n' "${release_ref#refs/tags/}"
      ;;
    *)
      printf '%s\n' "${release_ref}"
      ;;
  esac
}

## @brief Decides whether the updater proceeds with the synchronization.
## @details Logs the resolved latest CLI-Prompts release version plus the stored
##     version, strips one leading `v` prefix from both values, and compares them
##     as numeric dot-separated component tuples through `sort -V`; returns
##     success when the stored version is `unknown` or when the resolved
##     version is strictly greater than the stored version, and returns
##     failure when the resolved version is lower than or equal to the stored
##     version so callers abort without modifications. No interactive input is
##     read. Runtime is O(1). Side effects are limited to `stderr` writes.
## @param[in] latest_version {string} Resolved upstream release version.
## @param[in] stored_version {string} Stored version of `${PROMPTS_VERSION_REL}`.
## @return {integer} `0` when the update must proceed; `1` when it must abort.
## @satisfies SRS-377, SRS-599, SRS-600
should_proceed_update() {
  local latest_version="$1"
  local stored_version="$2"

  log "Latest CLI-Prompts release : ${latest_version}"
  log "Stored version (${PROMPTS_VERSION_REL}): ${stored_version}"

  if [ "${stored_version}" = "unknown" ]; then
    return 0
  fi
  local latest_tuple="${latest_version#v}"
  local stored_tuple="${stored_version#v}"
  local lowest_tuple
  lowest_tuple="$(printf '%s\n%s\n' "${latest_tuple}" "${stored_tuple}" | sort -V | head -n 1)"
  [ "${lowest_tuple}" != "${latest_tuple}" ]
}

## @brief Validates the checked-out upstream catalog via `catalog-check` before swapping targets.
## @details Executes `catalog-check --source <source_dir> --tag <release_version> --json`
##     strictly read-only against the cloned upstream `src/` directory, verifying both a
##     zero exit status and `"ok": true` in the emitted JSON report. Aborts before any
##     repository target is modified on failure. Runtime is dominated by catalog dry-rendering.
##     Side effects: read-only subprocess invocation.
## @param[in] source_dir {string} Absolute path to `<clone>/src`.
## @param[in] release_version {string} Resolved canonical release tag (e.g. `v0.42.0`).
## @return {void} No return value.
## @throws Exits through `fail(...)` when catalog validation fails.
## @satisfies SRS-601, SRS-826
validate_upstream_catalog() {
  local source_dir="$1"
  local release_version="$2"
  local report_json=""
  local check_status=0

  if command -v uv >/dev/null 2>&1 && [ -f "${REPO_ROOT}/pyproject.toml" ]; then
    report_json="$(USEREQ_NO_UPDATE_CHECK=1 uv run --project "${REPO_ROOT}" python -m usereq.cli catalog-check --source "${source_dir}" --tag "${release_version}" --json)" || check_status=$?
  else
    report_json="$(USEREQ_NO_UPDATE_CHECK=1 PYTHONPATH="${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}" python3 -m usereq.cli catalog-check --source "${source_dir}" --tag "${release_version}" --json)" || check_status=$?
  fi

  if [ "${check_status}" -ne 0 ]; then
    if [ -n "${report_json}" ]; then
      printf '%s\n' "${report_json}" >&2
    fi
    fail "Upstream catalog validation failed for tag ${release_version}; repository targets were not modified."
  fi

  if ! printf '%s' "${report_json}" | python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(1)
sys.exit(0 if isinstance(data, dict) and data.get("ok") is True else 1)
'; then
    fail "Upstream catalog validation returned an invalid or failing JSON report for tag ${release_version}."
  fi
  log "Pre-swap catalog-check passed for tag ${release_version}."
}

## @brief Creates the bundled-prompts update commit on the current branch.
## @details Stages exactly `${PROMPTS_TARGET_REL}`, `${TEMPLATES_TARGET_REL}`, and
##     `${PROMPTS_VERSION_REL}` through `git add -A --` executed with
##     `git -C "${REPO_ROOT}"` so synchronized additions, modifications, and
##     removals are all staged; detects commit content through
##     `git diff --cached --quiet --` restricted to the three synchronized paths
##     and prints one English notice before returning success when no commit
##     content exists; otherwise creates one path-limited commit through
##     `git commit -- <paths>` whose subject follows the canonical repository
##     format `change(prompts): Update bundled prompts from <previous_version>
##     to <new_version> [useReq]` and whose message body states that the bundled
##     prompts were updated from the previous version to the new version
##     including both version numbers. The path-limited commit keeps any pre-existing staged
##     unrelated content outside the created commit. Runtime is dominated by
##     git index and object-database operations. Side effects include index
##     staging, one git commit object, and `stderr` progress output.
## @param[in] previous_version {string} Stored version before the synchronization.
## @param[in] new_version {string} Resolved version written by the synchronization.
## @return {void} No return value.
## @throws Exits through `fail(...)` when staging or commit creation fails while
##     commit content exists.
## @satisfies SRS-601, SRS-602, SRS-603, SRS-604
commit_update() {
  local previous_version="$1"
  local new_version="$2"
  local target_specs=(
    "${PROMPTS_TARGET_REL}"
    "${TEMPLATES_TARGET_REL}"
    "${PROMPTS_VERSION_REL}"
  )

  git -C "${REPO_ROOT}" add -A -- "${target_specs[@]}" \
    || fail "Unable to stage the synchronized bundled prompts paths."
  if git -C "${REPO_ROOT}" diff --cached --quiet -- "${target_specs[@]}"; then
    log "No bundled prompts changes to commit; the synchronization produced no differences."
    return 0
  fi
  git -C "${REPO_ROOT}" commit \
    -m "change(prompts): Update bundled prompts from ${previous_version} to ${new_version} [useReq]" \
    -m "Updated bundled prompts and document templates from CLI-Prompts version ${previous_version} to ${new_version}." \
    -- "${target_specs[@]}" \
    || fail "Unable to create the bundled prompts update commit."
  log "Created commit updating bundled prompts from ${previous_version} to ${new_version}."
}

## @brief Clones the upstream CLI-Prompts `master` branch into one target directory.
## @details Attempts a quiet, no-checkout clone of the `master` branch (`${PROMPTS_BRANCH}`,
##     never `develop`) from `${PROMPTS_REPO_URL_PRIMARY}` with every interactive credential
##     prompt disabled, removes the partial destination on failure, retries once with
##     `${PROMPTS_REPO_URL_FALLBACK}`, then once more with the read-only SSH
##     transport `${PROMPTS_REPO_URL_SSH}` under `ssh BatchMode` with
##     `accept-new` host keys. Prints the resolved upstream URL on `stdout` while
##     sending retry logs to `stderr`. Runtime is dominated by git subprocess
##     execution. Side effects include destination-directory creation and removal.
## @param[in] destination {string} Target directory path for the clone.
## @return {string} Resolved upstream repository URL on stdout.
## @throws Exits through `fail(...)` when all three transports are unavailable.
## @satisfies SRS-379, SRS-826
clone_upstream() {
  local destination="$1"
  rm -rf "${destination}"
  if git_no_prompts clone --quiet --no-checkout --branch "${PROMPTS_BRANCH}" "${PROMPTS_REPO_URL_PRIMARY}" "${destination}" 2>/dev/null; then
    printf '%s\n' "${PROMPTS_REPO_URL_PRIMARY}"
    return 0
  fi
  log "Primary clone failed, retrying with the fallback repository URL ..."
  rm -rf "${destination}"
  if git_no_prompts clone --quiet --no-checkout --branch "${PROMPTS_BRANCH}" "${PROMPTS_REPO_URL_FALLBACK}" "${destination}" 2>/dev/null; then
    printf '%s\n' "${PROMPTS_REPO_URL_FALLBACK}"
    return 0
  fi
  log "Anonymous HTTPS clone unavailable, retrying with the read-only SSH transport ..."
  rm -rf "${destination}"
  if GIT_SSH_COMMAND="ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new" \
    git_no_prompts clone --quiet --no-checkout --branch "${PROMPTS_BRANCH}" "${PROMPTS_REPO_URL_SSH}" "${destination}" 2>/dev/null; then
    printf '%s\n' "${PROMPTS_REPO_URL_SSH}"
    return 0
  fi
  fail "Unable to clone CLI-Prompts from ${PROMPTS_REPO_URL_PRIMARY}, ${PROMPTS_REPO_URL_FALLBACK}, or ${PROMPTS_REPO_URL_SSH} without interactive credentials."
}

## @brief Resolves one non-interactive GitHub authentication token for API requests.
## @details Resolves a GitHub token strictly non-interactively in precedence order:
##     `GITHUB_TOKEN`, `GH_TOKEN`, `gh auth token` (invoked only when `gh` is
##     available on `PATH`, with `GH_PROMPT_DISABLED=1`, stdin redirected from
##     `/dev/null`, and `stderr` suppressed), and `git_no_prompts credential fill`
##     for `protocol=https` and `host=github.com` (with `GH_PROMPT_DISABLED=1` and
##     `stderr` suppressed, extracting the `password=` line), falling back to an
##     empty string when no credential source yields a token. Strips trailing CR/LF
##     characters and never logs or echoes any token to `stderr`. Runtime is O(1)
##     plus at most two local credential helper probes. Side effects: read-only
##     credential helper lookups; writes the resolved token (or nothing) to `stdout`.
## @return {string} Resolved GitHub token on `stdout`, or empty output when unavailable.
## @satisfies SRS-376, SRS-379
resolve_github_token() {
  local token=""
  local cred_output=""
  local line=""

  if [ -n "${GITHUB_TOKEN:-}" ]; then
    token="${GITHUB_TOKEN}"
  fi
  while [[ "${token}" == *$'\r' || "${token}" == *$'\n' ]]; do
    token="${token%[$'\r\n']}"
  done
  if [ -n "${token}" ]; then
    printf '%s' "${token}"
    return 0
  fi

  if [ -n "${GH_TOKEN:-}" ]; then
    token="${GH_TOKEN}"
  fi
  while [[ "${token}" == *$'\r' || "${token}" == *$'\n' ]]; do
    token="${token%[$'\r\n']}"
  done
  if [ -n "${token}" ]; then
    printf '%s' "${token}"
    return 0
  fi

  if command -v gh >/dev/null 2>&1; then
    if token="$(GH_PROMPT_DISABLED=1 gh auth token </dev/null 2>/dev/null)"; then
      while [[ "${token}" == *$'\r' || "${token}" == *$'\n' ]]; do
        token="${token%[$'\r\n']}"
      done
      if [ -n "${token}" ]; then
        printf '%s' "${token}"
        return 0
      fi
    fi
    token=""
  fi

  if command -v git >/dev/null 2>&1; then
    if cred_output="$(GH_PROMPT_DISABLED=1 git_no_prompts credential fill <<< $'protocol=https\nhost=github.com\n' 2>/dev/null)"; then
      while IFS= read -r line || [ -n "${line}" ]; do
        line="${line%$'\r'}"
        case "${line}" in
          password=*)
            token="${line#password=}"
            break
            ;;
        esac
      done <<< "${cred_output}"
      while [[ "${token}" == *$'\r' || "${token}" == *$'\n' ]]; do
        token="${token%[$'\r\n']}"
      done
      if [ -n "${token}" ]; then
        printf '%s' "${token}"
        return 0
      fi
    fi
  fi

  return 0
}

## @brief Resolves the upstream release ref strictly from GitHub `releases/latest` JSON.
## @details Resolves an optional GitHub token non-interactively via
##     `resolve_github_token()`, queries `${PROMPTS_RELEASE_API_URL}` via
##     `curl -fsSL --max-time 20 -K -` passing GitHub API headers and any resolved
##     `Authorization: Bearer` header through stdin (never exposing tokens in argv
##     or `stderr`), parses the JSON payload via `python3 -c`, rejects non-object
##     payloads, `draft: true`, `prerelease: true`, missing tags, and tags not
##     matching `^v[0-9]+\.[0-9]+\.[0-9]+$`, verifies the tag exists in the local
##     clone (`refs/tags/<tag>`), verifies `refs/heads/master` (`${PROMPTS_BRANCH}`)
##     exists, and confirms via `git merge-base --is-ancestor` that
##     `refs/tags/<tag>^{commit}` is reachable from `refs/heads/master`. Rejects
##     `develop`-only or other non-`master`-reachable tags with zero fallback to
##     `develop` tags or branch HEAD. Prints `refs/tags/<tag>` on `stdout`. Runtime
##     is dominated by one HTTPS request plus git ref/ancestry probes. No external
##     state is mutated.
## @param[in] repository {string} Cloned upstream repository path.
## @return {string} Resolved `refs/tags/<tag>` ref on stdout.
## @throws Exits through `fail(...)` on network, JSON, policy, tag-resolution, or
##     `master`-reachability failure.
## @satisfies SRS-376, SRS-379
resolve_release_ref() {
  local repository="$1"
  local release_json=""
  local release_tag=""
  local github_token=""
  local escaped_token=""
  local curl_config=""

  require_tool curl
  require_tool python3

  github_token="$(resolve_github_token)"
  curl_config=$'header = "Accept: application/vnd.github+json"\nheader = "X-GitHub-Api-Version: 2022-11-28"\n'
  if [ -n "${github_token}" ]; then
    if [[ "${github_token}" == *$'\n'* || "${github_token}" == *$'\r'* ]]; then
      fail "Resolved GitHub authentication token contains invalid control characters."
    fi
    escaped_token="${github_token//\\/\\\\}"
    escaped_token="${escaped_token//\"/\\\"}"
    curl_config+="header = \"Authorization: Bearer ${escaped_token}\""$'\n'
  fi

  if ! release_json="$(curl -fsSL --max-time 20 -K - "${PROMPTS_RELEASE_API_URL}" <<< "${curl_config}")"; then
    if [ -n "${github_token}" ]; then
      fail "Unable to fetch latest release metadata from ${PROMPTS_RELEASE_API_URL} (authenticated GitHub API request failed; verify token permissions and network connectivity)."
    else
      fail "Unable to fetch latest release metadata from ${PROMPTS_RELEASE_API_URL} (no GitHub authentication token found; for private repositories set GITHUB_TOKEN or GH_TOKEN, authenticate gh CLI, or configure a non-interactive git credential helper for github.com)."
    fi
  fi

  if ! release_tag="$(printf '%s' "${release_json}" | python3 -c '
import json
import re
import sys

raw = sys.stdin.read()
try:
    data = json.loads(raw)
except Exception as exc:
    sys.stderr.write(f"Invalid JSON from releases/latest: {exc}\n")
    sys.exit(1)

if not isinstance(data, dict):
    sys.stderr.write("GitHub releases/latest payload must be a JSON object.\n")
    sys.exit(1)

draft = data.get("draft", False)
if not isinstance(draft, bool) or draft:
    sys.stderr.write("GitHub releases/latest returned a draft release.\n")
    sys.exit(1)

prerelease = data.get("prerelease", False)
if not isinstance(prerelease, bool) or prerelease:
    sys.stderr.write("GitHub releases/latest returned a prerelease.\n")
    sys.exit(1)

tag_name = data.get("tag_name")
if not isinstance(tag_name, str) or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag_name):
    sys.stderr.write(f"GitHub releases/latest tag_name is missing or non-canonical: {tag_name!r}\n")
    sys.exit(1)

sys.stdout.write(tag_name + "\n")
')"; then
    fail "Invalid or disallowed release metadata from ${PROMPTS_RELEASE_API_URL}."
  fi

  if ! git -C "${repository}" rev-parse --verify --quiet "refs/tags/${release_tag}" >/dev/null 2>&1; then
    fail "Resolved release tag '${release_tag}' is absent in cloned upstream repository."
  fi

  if ! git -C "${repository}" rev-parse --verify --quiet "refs/heads/${PROMPTS_BRANCH}" >/dev/null 2>&1; then
    fail "Upstream branch '${PROMPTS_BRANCH}' is absent in cloned upstream repository."
  fi

  local ancestor_status=0
  git -C "${repository}" merge-base --is-ancestor "refs/tags/${release_tag}^{commit}" "refs/heads/${PROMPTS_BRANCH}" >/dev/null 2>&1 || ancestor_status=$?
  if [ "${ancestor_status}" -eq 1 ]; then
    fail "Resolved release tag '${release_tag}' is not reachable from upstream branch '${PROMPTS_BRANCH}'."
  elif [ "${ancestor_status}" -ne 0 ]; then
    fail "Unable to verify whether release tag '${release_tag}' is reachable from upstream branch '${PROMPTS_BRANCH}' (git exit ${ancestor_status})."
  fi

  printf 'refs/tags/%s\n' "${release_tag}"
}

## @brief Fully synchronizes one upstream directory into one target directory.
## @details Stages every upstream file below `source_dir` into a fresh sibling
##     staging directory using timestamp-preserving copies, then replaces
##     `target_dir` with the staged tree so files removed upstream disappear and
##     existing files are overwritten. Full pre-swap backups remain preserved in
##     `${BACKUP_ROOT}` until `commit_update` succeeds. Runtime is dominated by
##     per-file copy cost. Side effects include staging directory creation,
##     target-directory replacement, and one progress line on `stderr`.
## @param[in] source_dir {string} Absolute upstream source directory path.
## @param[in] target_dir {string} Absolute bundled target directory path.
## @return {void} No return value.
## @throws Exits through `fail(...)` when `source_dir` is not a directory.
## @satisfies SRS-375, SRS-380, SRS-496, SRS-827
sync_directory() {
  local source_dir="$1"
  local target_dir="$2"

  [ -d "${source_dir}" ] || fail "Upstream directory not found: ${source_dir}"

  STAGING_DIR="${target_dir}.staging.$$"
  rm -rf "${STAGING_DIR}"
  mkdir -p "${STAGING_DIR}"

  local relative_path destination parent_dir copied=0
  while IFS= read -r -d '' relative_path; do
    relative_path="${relative_path#./}"
    [ -n "${relative_path}" ] || continue
    destination="${STAGING_DIR}/${relative_path}"
    parent_dir="$(dirname "${destination}")"
    mkdir -p "${parent_dir}"
    cp -p "${source_dir}/${relative_path}" "${destination}"
    copied=$((copied + 1))
  done < <(cd "${source_dir}" && find . -type f -print0)

  rm -rf "${target_dir}"
  mv "${STAGING_DIR}" "${target_dir}"
  STAGING_DIR=""

  log "Synchronized ${copied} file(s) into ${target_dir#"${REPO_ROOT}"/}"
}

## @brief Executes one full bundled-prompts update run.
## @details Validates required tools and target cleanliness, reads the stored
##     CLI-Prompts version marker, clones upstream `master` into a temporary directory,
##     resolves the canonical `master`-reachable release tag strictly from `releases/latest` JSON,
##     applies the version comparison gate, checks out the release tag, runs the
##     pre-swap `catalog-check` gate, backs up the three target paths, performs
##     timestamp-preserving synchronization and version-marker update, and creates
##     one path-limited commit. Any failure after backup rolls back automatically
##     through the `EXIT` trap. Runtime is dominated by clone, catalog validation,
##     and file synchronization. Side effects are strictly confined to the three
##     target paths and one git commit.
## @return {void} No return value.
## @throws Exits through `fail(...)` on any prerequisite, network, validation,
##     synchronization, or commit failure.
## @satisfies SRS-375, SRS-376, SRS-377, SRS-378, SRS-379, SRS-380, SRS-496, SRS-599, SRS-600, SRS-601, SRS-602, SRS-603, SRS-604, SRS-826, SRS-827
main() {
  require_tool git
  require_tool find
  require_tool mkdir
  require_tool cp
  require_tool curl
  require_tool python3

  verify_targets_clean

  local prompts_version
  prompts_version="$(read_version_file "${REPO_ROOT}/${PROMPTS_VERSION_REL}")"

  WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/prompts-update.XXXXXX")" \
    || fail "Unable to create the temporary working directory."
  local repository="${WORK_DIR}/CLI-Prompts"

  local upstream_url
  upstream_url="$(clone_upstream "${repository}")"
  log "Upstream repository: ${upstream_url}"

  local release_ref
  release_ref="$(resolve_release_ref "${repository}")"

  local release_version
  release_version="$(resolve_release_version "${release_ref}")"

  if ! should_proceed_update "${release_version}" "${prompts_version}"; then
    printf 'Update aborted: resolved version %s is lower than or equal to stored version %s; no repository content was modified.\n' "${release_version}" "${prompts_version}" >&2
    return 0
  fi

  git -C "${repository}" checkout --quiet --detach "${release_ref}" \
    || fail "Unable to check out ${release_ref}."
  log "Synchronizing from ref: ${release_ref}"

  validate_upstream_catalog "${repository}/src" "${release_version}"

  mkdir -p "${TARGET_ROOT}"
  backup_targets

  sync_directory "${repository}/${PROMPTS_SOURCE_REL}" "${REPO_ROOT}/${PROMPTS_TARGET_REL}"
  sync_directory "${repository}/${TEMPLATES_SOURCE_REL}" "${REPO_ROOT}/${TEMPLATES_TARGET_REL}"

  printf '%s\n' "${release_version}" > "${REPO_ROOT}/${PROMPTS_VERSION_REL}"

  commit_update "${prompts_version}" "${release_version}"
  COMMIT_SUCCEEDED=1

  log "Bundled prompts and document templates updated to ${release_version}."
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  trap cleanup EXIT
  main "$@"
fi
