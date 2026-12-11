"""!
@file static_check.py
@brief Static code analysis dispatch module implementing the Command checker class.
@details Provides `StaticCheckCommand`, the only static-check module, derived from the
  abstract `StaticCheckBase`, for running external static analysis tools resolved on the
  user `PATH` against resolved file lists, directory roots, and project configuration files.
  Exposes `run_static_check(argv)` as the primary entry point for `test-static-check` called
  from cli.py. Also exposes `parse_enable_static_check`, `dispatch_static_check_for_file`,
  `dispatch_static_check_for_directory`, `dispatch_static_check_for_directories`,
  `dispatch_static_check_for_crate`, `dispatch_static_check_fallback_files`,
  `dispatch_static_check_config_file`, `validate_static_check_config`, `entry_scan_by_dir`,
  `entry_scan_by_crate`, `entry_scan_by_config`, `entry_config_scan_spec`,
  `entry_config_scan_file`, `entry_config_scan_allows`,
  `entry_directory_scan_allows_root`, `entry_multi_path_capable`,
  `entry_single_dispatch`, `STATIC_CHECK_LANG_CANONICAL`,
  and `STATIC_CHECK_EXT_TO_LANG` for `--enable-static-check`, `files-static-check`
  and `static-check` subcommand support, and `audit_static_check_installation` for the
  `audit` subcommand installation audit (SRS-621..SRS-628, SRS-643).
  Class hierarchy: StaticCheckBase (abstract) -> StaticCheckCommand.
  Checker output modes selected per instance (mutually exclusive):
  - verbose (`fail_only=False`, `report_commands=False`): SRS-244 header and result block
    with one trailing blank line per checker block.
  - fail-only (`fail_only=True`): passing checks produce no output; failing checks emit the
    SRS-244 failure block (SRS-244).
  - command-report (`report_commands=True`): every executed checker invocation prints the
    markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <executed argv
    joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699
    (`scan-by-config` config-file, `scan-by-dir` directory, `scan-by-file` per-file),
    then the checker stdout+stderr output wrapped between opening and closing ``` fence
    lines when non-empty (SRS-689, SRS-700), followed by the `Result: OK`/`Result: ERROR`
    line resolved from the checker exit code (SRS-688) and exactly one trailing blank
    line (SRS-701), on pass and on fail; drives `static-check` and `files-static-check`.
  File resolution supports: explicit file paths, glob patterns (with full `**` recursive expansion),
  and direct-children-only directory traversal. No custom `--recursive` flag; recursive traversal
  is expressed via `**` glob syntax (e.g., `src/**/*.py`).
  Directory-scan execution (`scan-by-dir`) dispatches recursive checker invocations over the
  configured root directories instead of one invocation per file (SRS-584..SRS-592): a
  multi-path-capable `cmd` (SRS-702: `cppcheck`, `eslint`, `pyright`, `ruff`) executes exactly
  one invocation carrying every qualifying root as consecutive command arguments in
  configured root order (SRS-703, e.g. `ruff check src/ tests/`), while a crate-level
  target-less `cmd` (SRS-633, e.g. `cargo clippy`) executes exactly one invocation per run
  anchored at the first qualifying scan root, and every other `cmd` dispatches one recursive
  invocation per root (SRS-588).
  Config-file scan execution (`scan-by-config`) dispatches one project-scoped checker
  invocation driven by the entry-declared `config-scan-args` field (e.g.
  `tsc -p tsconfig.json`) with the subprocess working directory anchored at the project
  base, replacing crate, per-file, and directory dispatch for the same entry
  (SRS-649..SRS-655); the target configuration file is discovered from `config-scan-args`
  as the token following `-p`/`--project` (SRS-786); when the configuration file is
  missing, the entry falls back to exactly one batched per-file invocation appending the
  entry-declared `config-fallback-args` fallback parameters after the stored `params`
  (SRS-653, SRS-654).
  Crate-scan execution (`scan-by-crate`) dispatches Command `cargo`/`dotnet` entries as
  exactly one `<cmd> [params...]` crate-level invocation per run with the subprocess
  working directory anchored at the project base (SRS-632, SRS-785).
  The stored `"static-check"` section schema is validated by `validate_static_check_config`:
  every language value MUST be an object holding `"enabled"` (`enable`/`disable`) and a
  non-empty `"checkers"` array; the legacy array-based schema and the legacy keys
  `config-file`/`config-args`/`file-args` are rejected with an English `ReqError`
  (SRS-781, SRS-782); languages whose `"enabled"` is `"disable"` are skipped silently
  (SRS-783).
@author useReq
@version 0.0.72
"""

from __future__ import annotations

import abc
import glob
import os
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from .cli import ReqError

# ---------------------------------------------------------------------------
# Schema validation constants (SRS-781, SRS-782)
# ---------------------------------------------------------------------------

STATIC_CHECK_ENABLED_VALUES: tuple[str, ...] = ("enable", "disable")
"""!
@brief Accepted values of the per-language static-check `"enabled"` flag.
@details A language object whose `"enabled"` value falls outside this domain MUST raise
  an English schema-validation `ReqError` with exit code 1 (SRS-781); `"disable"`
  silently skips every checker of that language (SRS-783).
@see validate_static_check_config
@satisfies SRS-781, SRS-783
"""

_LEGACY_ENTRY_KEYS: tuple[str, ...] = ("config-file", "config-args", "file-args")
"""!
@brief Legacy checker keys removed by the v2 static-check schema (SRS-782).
@details Any checker object carrying one of these keys MUST raise an English
  schema-validation `ReqError` with exit code 1; no backward compatibility is provided
  (SRS-782). The replacement keys are `"config-scan-args"` and `"config-fallback-args"`
  combined with the `"scan-by-config"` flag (RF-03).
@see validate_static_check_config
@satisfies SRS-782
"""

_TSC_IGNORE_CONFIG_PARAM: str = "--ignoreConfig"
"""!
@brief Recognized `tsc` pseudo-parameter stripped from batched fallback argv (SRS-654).
@details The token never reaches the `tsc` executable: `run_fallback_files` filters it
  from the composed `[params..., config-fallback-args...]` vector when the configured
  `cmd` normalizes to `tsc`, mirroring the canonical batched fallback contract.
@see StaticCheckCommand.run_fallback_files
@satisfies SRS-654
"""

# ---------------------------------------------------------------------------
# Language configuration constants (SRS-258, SRS-259)
# ---------------------------------------------------------------------------

STATIC_CHECK_LANG_CANONICAL: dict[str, str] = {
    "python": "Python",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "rust": "Rust",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "java": "Java",
    "go": "Go",
    "ruby": "Ruby",
    "php": "PHP",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "scala": "Scala",
    "lua": "Lua",
    "shell": "Shell",
    "sh": "Shell",
    "perl": "Perl",
    "haskell": "Haskell",
    "zig": "Zig",
    "elixir": "Elixir",
}
"""!
@brief Maps lowercase language identifiers (including aliases) to canonical language names.
@details Covers all 20 languages from SRS-249 plus common aliases (cpp, csharp, js, ts, sh).
  Canonical names: Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby,
  PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir.
  Lookup MUST be performed on `value.strip().lower()` of the user-supplied language token.
@see SRS-258, SRS-249
"""

STATIC_CHECK_EXT_TO_LANG: dict[str, str] = {
    ".py": "Python",
    ".c": "C",
    ".cpp": "C++",
    ".cs": "C#",
    ".rs": "Rust",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".ts": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".scala": "Scala",
    ".lua": "Lua",
    ".sh": "Shell",
    ".pl": "Perl",
    ".hs": "Haskell",
    ".zig": "Zig",
    ".ex": "Elixir",
}
"""!
@brief Maps file extensions (lowercase, dot-prefixed) to canonical language names.
@details Uses the extension set defined by SRS-131 language coverage, including both `.js` and `.mjs` for JavaScript.
  Lookup MUST be performed on `Path(filepath).suffix.lower()`.
@see SRS-259, SRS-131
"""

#: Canonical module names (lowercase -> display form).
_CANONICAL_MODULES: dict[str, str] = {
    "command": "Command",
}
"""!
@brief Maps the lowercase static-check module token to its canonical display form (SRS-250).
@details `Command` is the only static-check module; every other module token resolves as
  unknown and MUST raise `ReqError` exit code 1.
@see SRS-244, SRS-250
"""

_DIR_SCAN_EXCLUDE_FLAGS: dict[str, tuple[str, ...]] = {
    "cppcheck": ("-i",),
    "eslint": ("--ignore-pattern",),
    "ruff": ("--exclude",),
}
"""!
@brief Maps directory-scan-capable Command binaries to their exclusion flag tokens.
@details Drives the SRS-590 fixture-corpus exclusion arguments appended to directory-scan
  invocations; capability membership mirrors `STATIC_CHECK_DIR_SCAN_COMMANDS` except
  crate-level `cargo`, which receives no exclusion flags (SRS-634), and `pyright`, whose
  command-line interface exposes no exclusion option; every other `cmd` binary receives no
  exclusion tokens (SRS-590).
@see SRS-584, SRS-590, SRS-634
"""

#: Command binaries dispatched at crate/workspace level (no input path appended).
_CRATE_LEVEL_COMMANDS: frozenset[str] = frozenset({"cargo", "dotnet"})
"""!
@brief Command `cmd` binaries dispatched at crate/workspace level instead of per input path.
@details Members run `<cmd> [params...]` without appending the input file or scan-target
  path; the subprocess working directory is set to the input file's parent directory
  (per-file dispatch, SRS-632) or the scanned root directory (directory-scan dispatch,
  SRS-633). `cargo` performs its native upward `Cargo.toml` discovery; `dotnet` performs
  its native .NET SDK project discovery from the working directory. Membership is
  matched on the lowercased `cmd` token.
@see SRS-632, SRS-633, SRS-634
"""

#: Command `cmd` binaries accepting multiple scan-target paths in one invocation.
_MULTI_PATH_COMMANDS: frozenset[str] = frozenset({"cppcheck", "eslint", "pyright", "ruff"})
"""!
@brief Command `cmd` binaries accepting multiple scan-target paths in one recursive invocation.
@details Drives the SRS-703 multi-path directory-scan dispatch optimization: a member `cmd`
  receives every qualifying scan root as consecutive command arguments in configured root
  order inside exactly one invocation (e.g. `ruff check src/ tests/`) instead of one
  invocation per root (SRS-588). Membership is matched on the lowercased `cmd` token; every
  other `cmd`, including crate-level `cargo` (SRS-633, working-directory targeted), is not
  multi-path capable (SRS-702).
@see entry_multi_path_capable, dispatch_static_check_for_directories
@see SRS-588, SRS-702, SRS-703
"""

#: Shell operator argv tokens (pipe `|`/`||`, redirection `2>&1`) that switch a
#: Command entry to OS-shell execution.
_SHELL_OPERATOR_TOKENS: frozenset[str] = frozenset({"|", "||", "2>&1"})
"""!
@brief Shell pipe and redirection operator argv tokens forcing OS-shell execution.
@details When the composed checker argv contains any member token, `StaticCheckBase._execute`
  executes the space-joined command line through the OS shell interpreter
  (`/bin/sh -c <joined-command-line>`) so POSIX pipe semantics apply for `|`/`||`
  (SRS-713) and POSIX redirection semantics apply for `2>&1` (SRS-739), e.g.
  `cargo geiger --locked --quiet | jq .report` pipes the checker report through the
  `jq` filter and `cargo geiger ... --color never 2>&1 | awk ...` merges checker stderr
  into the piped stdin before filtering. Matching is exact whole-token equality;
  operator substrings inside larger tokens are not operators.
@see _contains_shell_operator, StaticCheckBase._execute
@satisfies SRS-713, SRS-739
"""


def _contains_shell_operator(cmd: Sequence[str]) -> bool:
    """!
    @brief Report whether a composed checker argv contains a shell pipe or redirection operator token.
    @param cmd {Sequence[str]} Composed subprocess argument vector.
    @return {bool} True exactly when at least one argv token equals `|`, `||`, or
      `2>&1`; False otherwise, including the empty argv.
    @details Exact whole-token equality against `_SHELL_OPERATOR_TOKENS`; operator
      substrings inside larger tokens do not match (SRS-713, SRS-739). Complexity:
      O(n) over the argv length. Side effects: none.
    @see _SHELL_OPERATOR_TOKENS, StaticCheckBase._execute
    @satisfies SRS-713, SRS-739
    """
    return any(token in _SHELL_OPERATOR_TOKENS for token in cmd)


def _strip_quote_delimiters(token: str) -> str:
    """!
    @brief Strip the value-wrapping quote delimiter pair from an argv token for direct-argv execution.
    @param token {str} Raw argv token originating from a static-check entry `params` list
      or an equivalent composed command vector.
    @return {str} Token with one delimiter pair removed when the token is entirely wrapped
      in a matching `'`/`"` pair, or when a matching pair opens immediately after the
      token's first `=` character and closes at the token end; `token` unchanged otherwise.
    @details SRS-748 direct-argv execution contract: a subprocess dispatched without a
      shell receives argv tokens literally, so shell-quoted configuration tokens must lose
      their delimiter pair to reach the checker with shell-equivalent content. Qualifying
      forms:
      - Whole-token wrapping: `'-*,-*...'` maps to `-*,-*...`.
      - Value wrapping after the first `=`: `--checks='-*,clang-analyzer-*,cert-*'`
        maps to `--checks=-*,clang-analyzer-*,cert-*`; quoted values containing spaces
        stay one argv token (e.g. `--template='{a} {b}'` maps to `--template={a} {b}`).
      Non-qualifying tokens stay verbatim: no delimiter, unbalanced pairs, pairs not
      adjacent to the token start or its first `=`, empty tokens, and single-character
      tokens. Tokens carried through shell-mode execution (SRS-713/SRS-739) never pass
      through this helper so the OS shell keeps native POSIX quote semantics (SRS-749).
      Complexity: O(n) over token length. Side effects: none.
    @see _split_csv_like_tokens, _contains_shell_operator, StaticCheckBase._execute
    @satisfies SRS-748, SRS-749
    """
    quote_delimiters = ("'", '"')
    if len(token) >= 2 and token[0] == token[-1] and token[0] in quote_delimiters:
        return token[1:-1]
    eq_index = token.find("=")
    if (
        eq_index + 2 < len(token)
        and token[eq_index + 1] in quote_delimiters
        and token[-1] == token[eq_index + 1]
    ):
        return token[: eq_index + 1] + token[eq_index + 2 : -1]
    return token


#: Per-file dispatch scan-type token rendered in the SRS-673 command-report header.
SCAN_TYPE_PER_FILE: str = "scan-by-file"
"""!
@brief Per-file execution scan-type token of the SRS-673 command-report header.
@details Rendered as `(<scan-type>)` in every command-report header emitted by a
  `run()`/`_check_file()` execution path (SRS-587 per-file dispatch of `static-check`,
  `files-static-check`, and `test-static-check`; the verbose and fail-only modes ignore
  the token). Value is part of the SRS-699 token set.
@see SRS-673, SRS-699, StaticCheckBase._render_block
@satisfies SRS-673, SRS-699
"""

#: Directory-scan dispatch scan-type token rendered in the SRS-673 command-report header.
SCAN_TYPE_DIRECTORY: str = "scan-by-dir"
"""!
@brief Directory-scan execution scan-type token of the SRS-673 command-report header.
@details Rendered as `(<scan-type>)` in every command-report header emitted by a
  `run_directory()` execution path (SRS-588 recursive root dispatch). Value is part of
  the SRS-699 token set.
@see SRS-673, SRS-699, StaticCheckBase.run_directory
@satisfies SRS-673, SRS-699
"""

#: Config-file-scan dispatch scan-type token rendered in the SRS-673 command-report header.
SCAN_TYPE_CONFIG_FILE: str = "scan-by-config"
"""!
@brief Config-file-scan execution scan-type token of the SRS-673 command-report header.
@details Rendered as `(<scan-type>)` in every command-report header emitted by a
  `run_config_file()` execution path (SRS-650 project-scoped config-file dispatch).
  Value is part of the SRS-699 token set.
@see SRS-673, SRS-699, StaticCheckCommand.run_config_file
@satisfies SRS-673, SRS-699
"""

# Crate-scan dispatch scan-type token rendered in the SRS-673 command-report header.
SCAN_TYPE_CRATE: str = "scan-by-crate"
"""!
@brief Crate-scan execution scan-type token of the SRS-673 command-report header.
@details Rendered as `(<scan-type>)` in every command-report header emitted by a
  `run_crate()` execution path (SRS-785 crate-level dispatch of `scan-by-crate`
  Command `cargo`/`dotnet` entries). Value is part of the SRS-699 token set.
@see SRS-673, SRS-699, SRS-785, StaticCheckCommand.run_crate
@satisfies SRS-673, SRS-699, SRS-785
"""

# ---------------------------------------------------------------------------
# Entry capability resolution
# ---------------------------------------------------------------------------


def validate_static_check_config(sc_config: object) -> None:
    """!
    @brief Validate the stored `"static-check"` section against the SRS-781 object schema.
    @param sc_config {object} Raw parsed value of the `"static-check"` configuration key.
    @return {None} Function return value.
    @throws {ReqError} With exit code 1 when the section is not a JSON object keyed by
      non-empty string language names, when any language value is not a JSON object
      carrying a string `"enabled"` in `STATIC_CHECK_ENABLED_VALUES` and a non-empty
      `"checkers"` array of objects — including the legacy array form (SRS-781) — or
      when any checker object carries a legacy `"config-file"`/`"config-args"`/
      `"file-args"` key (SRS-782).
    @details Single schema gate shared by configuration loading and configuration writes;
      no backward compatibility with the v1 array schema exists (SRS-782). Complexity:
      O(L * C) over languages and checkers. Side effects: none.
    @see STATIC_CHECK_ENABLED_VALUES, _LEGACY_ENTRY_KEYS
    @satisfies SRS-781, SRS-782
    """
    if not isinstance(sc_config, dict):
        raise ReqError(
            "Error: invalid static-check configuration: the 'static-check' key must be "
            "a JSON object keyed by canonical language name.",
            1,
        )
    for lang, value in sc_config.items():
        if not isinstance(lang, str) or not lang.strip():
            raise ReqError(
                "Error: invalid static-check configuration: language keys must be "
                "non-empty strings.",
                1,
            )
        if (
            not isinstance(value, dict)
            or "enabled" not in value
            or "checkers" not in value
        ):
            raise ReqError(
                f"Error: invalid static-check configuration for language '{lang}': "
                "each language must be a JSON object with 'enabled' and 'checkers' "
                "properties; the legacy array-based schema is no longer supported.",
                1,
            )
        enabled = value.get("enabled")
        checkers = value.get("checkers")
        if enabled not in STATIC_CHECK_ENABLED_VALUES:
            raise ReqError(
                f"Error: invalid static-check configuration for language '{lang}': "
                f"'enabled' must be 'enable' or 'disable'; got {enabled!r}.",
                1,
            )
        if (
            not isinstance(checkers, list)
            or not checkers
            or not all(isinstance(item, dict) for item in checkers)
        ):
            raise ReqError(
                f"Error: invalid static-check configuration for language '{lang}': "
                "'checkers' must be a non-empty array of checker objects.",
                1,
            )
        for checker in checkers:
            for key in _LEGACY_ENTRY_KEYS:
                if key in checker:
                    raise ReqError(
                        f"Error: invalid static-check configuration for language "
                        f"'{lang}': checker key '{key}' is no longer supported; use "
                        "'config-scan-args' and 'config-fallback-args' with "
                        "'scan-by-config'.",
                        1,
                    )


def entry_scan_by_config(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve whether one static-check entry declares the config-file scan mode.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`,
      `"cmd"`, and `"scan-by-config"` keys.
    @return {bool} True exactly when the entry is a Command entry with a non-empty `cmd`
      and `"scan-by-config": true` (SRS-649).
    @details Non-Command module tokens, missing or blank `cmd` tokens, and absent or
      false `"scan-by-config"` flags resolve as not config-file-scan capable (SRS-649).
      Complexity: O(1). No side effects.
    @see entry_config_scan_spec, entry_config_scan_allows
    @satisfies SRS-649, SRS-784
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return False
    return lang_config.get("scan-by-config") is True


def entry_scan_by_crate(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve the effective crate-scan mode of one static-check entry.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`,
      `"cmd"`, and `"scan-by-crate"` keys.
    @return {bool} True exactly when the entry is a Command entry whose lowercased `cmd`
      belongs to `_CRATE_LEVEL_COMMANDS` and `"scan-by-crate"` is `true` (SRS-785).
    @details The declarative flag and the crate-level `cmd` capability (`cargo`,
      `dotnet`) MUST both hold; a flag on any other `cmd` resolves as false and the
      entry keeps per-file dispatch (SRS-784, SRS-785). Complexity: O(1). No side
      effects.
    @see _CRATE_LEVEL_COMMANDS, dispatch_static_check_for_crate
    @satisfies SRS-785
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return False
    return (
        lang_config.get("scan-by-crate") is True
        and cmd.strip().lower() in _CRATE_LEVEL_COMMANDS
    )


def entry_config_scan_file(lang_config: Mapping[str, object]) -> str | None:
    """!
    @brief Discover the scan-by-config target file from one entry's `config-scan-args`.
    @param lang_config {Mapping[str, object]} Entry mapping with optional
      `"config-scan-args"` array.
    @return {Optional[str]} The token immediately following a `-p` or `--project` token,
      stripped; `None` when the array is absent, not an array, or carries no such flag
      token (SRS-786).
    @details Discovery inspects the declared `config-scan-args` directly, eliminating
      the redundant legacy `"config-file"` key (RF-03). The first matching flag token
      wins; a trailing flag token with no follower resolves `None`. Complexity: O(a)
      over the argument count. No side effects.
    @see entry_config_scan_spec, entry_config_scan_allows
    @satisfies SRS-786
    """
    scan_args = lang_config.get("config-scan-args")
    if not isinstance(scan_args, (list, tuple)):
        return None
    tokens = [str(token) for token in scan_args]
    for flag in ("-p", "--project"):
        if flag in tokens:
            index = tokens.index(flag)
            if index + 1 < len(tokens):
                candidate = tokens[index + 1].strip()
                return candidate or None
    return None


def entry_config_scan_spec(lang_config: Mapping[str, object]) -> dict | None:
    """!
    @brief Resolve the config-file scan specification declared by one static-check entry.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`,
      `"cmd"`, `"scan-by-config"`, `"config-scan-args"`, and `"config-fallback-args"` keys.
    @return {Optional[dict]} Specification dict `{"config-file": str | None,
      "config-scan-args": list[str], "config-fallback-args": list[str]}` when the entry
      is config-file-scan capable per `entry_scan_by_config` (SRS-649); `None` otherwise.
    @details `"config-file"` resolves through `entry_config_scan_file` (SRS-786) and is
      `None` when the declared arguments carry no `-p`/`--project` token;
      `"config-scan-args"` and `"config-fallback-args"` resolve from the same-named
      entry arrays; an absent or non-array value resolves as an empty token list.
      Complexity: O(a) over the argument count. No side effects.
    @see entry_config_scan_allows, dispatch_static_check_config_file
    @satisfies SRS-649, SRS-786
    """
    if not entry_scan_by_config(lang_config):
        return None
    scan_args = lang_config.get("config-scan-args")
    fallback_args = lang_config.get("config-fallback-args")
    return {
        "config-file": entry_config_scan_file(lang_config),
        "config-scan-args": (
            [str(token) for token in scan_args]
            if isinstance(scan_args, (list, tuple))
            else []
        ),
        "config-fallback-args": (
            [str(token) for token in fallback_args]
            if isinstance(fallback_args, (list, tuple))
            else []
        ),
    }


def entry_config_scan_allows(
    lang_config: Mapping[str, object], project_base: Path | None
) -> bool:
    """!
    @brief Resolve whether one config-file-scan-capable entry may dispatch its project scan.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`,
      `"cmd"`, `"scan-by-config"`, and `"config-scan-args"` keys.
    @param project_base {Optional[Path]} Absolute project base resolved against the
      SRS-786-discovered configuration file name.
    @return {bool} True exactly when the entry is config-file-scan capable (SRS-649),
      the target file is discoverable from `"config-scan-args"` (SRS-786), and
      `<project_base>/<config-file>` exists as a regular file (SRS-650, SRS-653).
    @details The probe is a single existence check on the project-managed configuration
      file; it never enumerates directory content. A missing project base or an
      undiscoverable target file resolves as not allowed, driving the SRS-653 batched
      fallback. Complexity: O(1). No side effects.
    @see entry_config_scan_spec, dispatch_static_check_config_file
    @satisfies SRS-650, SRS-653, SRS-786
    """
    spec = entry_config_scan_spec(lang_config)
    if spec is None or project_base is None:
        return False
    config_file = spec["config-file"]
    if not config_file:
        return False
    return (Path(project_base) / config_file).is_file()


def entry_scan_by_dir(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve the effective directory-scan mode of one static-check entry.
    @param lang_config {Mapping[str, object]} Entry mapping with optional boolean `"scan-by-dir"`.
    @return {bool} Stored boolean value; `false` when absent or non-boolean (SRS-585).
    @details The SRS-784 declarative flag defaults to `false` (per-file scan); the legacy
      SRS-584 capability-derived default no longer applies, and the packaged defaults
      carry explicit `"scan-by-dir"` flags. Complexity: O(1). No side effects.
    @satisfies SRS-585, SRS-784
    """
    stored = lang_config.get("scan-by-dir")
    return isinstance(stored, bool) and stored


def entry_directory_scan_allows_root(lang_config: dict, root: Path) -> bool:
    """!
    @brief Resolve whether one static-check entry may dispatch a directory scan on one root.
    @param lang_config {dict} Entry mapping with `"module"` and optional `"cmd"` keys.
    @param root {Path} Absolute scanned root directory under evaluation.
    @return {bool} True when dispatch may proceed; False when the entry is a crate-level
      Command (SRS-633) and neither `root` nor any of its parent directories contains a
      `Cargo.toml` crate manifest (SRS-648).
    @details Crate-level commands target the crate through the subprocess working directory
      (SRS-633) and cargo performs native upward `Cargo.toml` discovery, so a root whose
      directory chain lacks a crate manifest cannot produce a meaningful scan and the
      invocation is skipped (SRS-648). The probe is an O(tree-depth) parent-chain existence
      check; it never enumerates directory content. Non-crate-level entries always allow
      the root. Complexity: O(depth). No side effects.
    @see dispatch_static_check_for_directory, entry_scan_by_dir, _CRATE_LEVEL_COMMANDS
    @satisfies SRS-648
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return True
    if str(lang_config.get("cmd", "")).strip().lower() not in _CRATE_LEVEL_COMMANDS:
        return True
    return any((parent / "Cargo.toml").is_file() for parent in (root, *root.parents))


def entry_multi_path_capable(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve whether one static-check entry dispatches all scan roots in one invocation.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and
      `"cmd"` keys.
    @return {bool} True exactly when the entry is a Command entry whose lowercased `cmd`
      belongs to `_MULTI_PATH_COMMANDS` (SRS-702).
    @details Non-Command module tokens and `cmd` tokens absent from the capability table
      resolve as not multi-path capable and keep the SRS-588 one-invocation-per-root
      dispatch. Complexity: O(1). No side effects.
    @see _MULTI_PATH_COMMANDS, dispatch_static_check_for_directories
    @satisfies SRS-702
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return False
    return cmd.strip().lower() in _MULTI_PATH_COMMANDS


def entry_single_dispatch(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve whether one scan-by-dir Command entry dispatches exactly once per run.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and
      `"cmd"` keys.
    @return {bool} True exactly when the entry is a Command entry whose lowercased `cmd`
      belongs to `_CRATE_LEVEL_COMMANDS`, i.e. its invocation form carries no file or path
      target argument (SRS-633).
    @details Target-less crate-level commands cannot honor a per-root or per-file target,
      so the project scan dispatches them exactly once with the subprocess working
      directory anchored at the first qualifying scan root (SRS-588, SRS-648).
      Non-Command module tokens and `cmd` tokens absent from the crate-level table resolve
      as False and keep the SRS-588 one-invocation-per-root dispatch. Complexity: O(1).
      No side effects.
    @see _CRATE_LEVEL_COMMANDS, entry_directory_scan_allows_root
    @satisfies SRS-633
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return False
    return cmd.strip().lower() in _CRATE_LEVEL_COMMANDS


# ---------------------------------------------------------------------------
# SPEC parsing (SRS-260, SRS-250)
# ---------------------------------------------------------------------------


def _split_csv_like_tokens(spec_rhs: str) -> list[str]:
    """!
    @brief Split a comma-separated SPEC right-hand side with quote-aware token boundaries.
    @param spec_rhs Text after `LANG=` in `--enable-static-check`.
    @return Token list where commas inside `'...'` or `"..."` do not split tokens.
    @details
      - Supported quote delimiters: single quote `'` and double quote `"`.
      - Commas split tokens only when parser is outside a quoted segment.
      - Quote delimiters are not included in output tokens.
      - Leading and trailing whitespace for each token is stripped.
    @see SRS-260, SRS-250, SRS-672
    """
    tokens: list[str] = []
    current: list[str] = []
    active_quote: str | None = None

    for ch in spec_rhs:
        if active_quote is None:
            if ch in ("'", '"'):
                active_quote = ch
            elif ch == ",":
                tokens.append("".join(current).strip())
                current = []
            else:
                current.append(ch)
        else:
            if ch == active_quote:
                active_quote = None
            else:
                current.append(ch)

    tokens.append("".join(current).strip())
    return tokens


def parse_enable_static_check(spec: str) -> tuple[str, dict]:
    """!
    @brief Parse a single `--enable-static-check` SPEC string into a (lang, config_dict) pair.
    @param spec Raw SPEC string in the format `LANG=Command,CMD[,PARAM...]`.
    @return Tuple `(canonical_lang, config_dict)` where `config_dict` contains `"module"`,
      `"cmd"`, and optionally `"params"` (non-empty list only).
    @throws ReqError If `=` separator is absent, language is unknown, module is unknown,
      or the Command `cmd` token is missing.
    @details
      Parse steps:
      1. Split on the first `=`; left side is LANG token, right side is the module tokens.
      2. Normalize LANG via `STATIC_CHECK_LANG_CANONICAL` (case-insensitive).
      3. Parse right side as comma-separated tokens; first token is MODULE
         (case-insensitive, validated against `_CANONICAL_MODULES`; `Command` is the only
         valid module, SRS-250).
      4. The next token is the mandatory `cmd` binary.
      5. All subsequent tokens are `params`; the `params` key is omitted when the list is
         empty.
      6. Surrounding quote delimiters (`'` or `"`) are stripped from parsed tokens.
      Note: PARAM values containing `,` must be wrapped with `'` or `"` in SPEC.
    @see SRS-260, SRS-248, SRS-249, SRS-250, SRS-672
    """
    if "=" not in spec:
        raise ReqError(
            "Error: --enable-static-check requires format LANG=MODULE[,CMD[,PARAM...]]; "
            "missing '=' separator.",
            1,
        )
    lang_raw, rest = spec.split("=", 1)
    lang_key = lang_raw.strip().lower()
    if lang_key not in STATIC_CHECK_LANG_CANONICAL:
        valid = ", ".join(sorted({v for v in STATIC_CHECK_LANG_CANONICAL.values()}, key=str.lower))
        raise ReqError(
            f"Error: unknown language '{lang_raw.strip()}' in --enable-static-check. "
            f"Valid language names (case-insensitive): {valid}",
            1,
        )
    canonical_lang = STATIC_CHECK_LANG_CANONICAL[lang_key]

    parts = _split_csv_like_tokens(rest)
    if not parts or not parts[0].strip():
        raise ReqError(
            "Error: --enable-static-check requires MODULE after '='. "
            "Valid modules (case-insensitive): Command",
            1,
        )

    module_raw = parts[0].strip()
    module_key = module_raw.lower()
    if module_key not in _CANONICAL_MODULES:
        raise ReqError(
            f"Error: unknown module '{module_raw}' in --enable-static-check. "
            "Valid modules (case-insensitive): Command",
            1,
        )
    module = _CANONICAL_MODULES[module_key]
    remaining = [p.strip() for p in parts[1:]]

    if not remaining or not remaining[0]:
        raise ReqError(
            "Error: Command module requires a cmd argument in --enable-static-check. "
            "Format: LANG=Command,CMD[,PARAM...]",
            1,
        )
    config: dict = {"module": module, "cmd": remaining[0]}
    params = [p for p in remaining[1:] if p]
    if params:
        config["params"] = params

    return canonical_lang, config


# ---------------------------------------------------------------------------
# Dispatchers (SRS-261, SRS-587, SRS-588, SRS-650)
# ---------------------------------------------------------------------------


def _build_command_checker(
    lang_config: dict,
    *,
    inputs: Sequence[str],
    extra_args: Sequence[str],
    target: str,
    fail_only: bool,
    project_base: Path | None,
    report_commands: bool,
) -> StaticCheckCommand:
    """!
    @brief Build the `StaticCheckCommand` checker described by one static-check entry.
    @param lang_config {dict} Entry mapping with `"module"`, mandatory `"cmd"` for Command
      entries, and optional `"params"`.
    @param inputs {Sequence[str]} Raw path/pattern/directory entries resolved by the checker.
    @param extra_args {Sequence[str]} Argument vector forwarded after the executable.
    @param target {str} File or directory path named in the English error diagnostic.
    @param fail_only {bool} When True, suppress all stdout output for passing checks.
    @param project_base {Optional[Path]} Project base enabling the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` availability fallback.
    @param report_commands {bool} When True, render SRS-673 command-report blocks.
    @return {StaticCheckCommand} Initialized checker; the SRS-427 pre-flight runs on execution.
    @throws ReqError If the entry module is not `Command` or the `"cmd"` key is missing.
    @details Module dispatch table: `"Command"` (case-insensitive) is the only valid module;
      every other module token raises `ReqError` exit code 1 (SRS-250). Complexity: O(1).
      Side effects: none beyond checker construction (no subprocess, no availability probe).
    @see dispatch_static_check_for_file, dispatch_static_check_for_directory,
      dispatch_static_check_config_file
    @satisfies SRS-244, SRS-250, SRS-261
    """
    module = lang_config.get("module", "")
    cmd: str | None = lang_config.get("cmd")
    if str(module).lower() != "command":
        raise ReqError(
            f"Error: unknown static-check module '{module}'. Valid modules: Command",
            1,
        )
    if not cmd:
        raise ReqError(
            f"Error: Command module requires 'cmd' in static-check config for '{target}'.",
            1,
        )
    return StaticCheckCommand(
        cmd=cmd,
        inputs=inputs,
        extra_args=extra_args,
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )


def dispatch_static_check_for_file(
    filepath: str,
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch static-check for a single file based on a language config dict.
    @param filepath Absolute path of the file to analyse.
    @param lang_config Dict with keys `"module"` (str), `"cmd"` (str), optional
      `"params"` (list[str]).
    @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
    @param project_base Absolute project root used for checker runtime context (SRS-643).
    @param report_commands When True, render SRS-673 command-report blocks instead of the
      SRS-244 header and result block (SRS-253, SRS-256).
    @return Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
    @details
      Entries with effective SRS-785 scan-by-crate mode route to
      `dispatch_static_check_for_crate`; all other entries forward `params` unchanged,
      instantiate the checker with `inputs=[filepath]`, `fail_only`, and
      `report_commands`, and forward `project_base` for the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` availability fallback (SRS-645).
      Delegates the actual check to `checker.run()`.
      Run-level dispatchers MUST collect scan-by-crate entries and dispatch them exactly
      once per run (SRS-785), so this routing serves single-entry API callers.
    @see SRS-261, SRS-253, SRS-256, SRS-645, SRS-785, SRS-673
    """
    params: list[str] = lang_config.get("params", [])
    if entry_scan_by_crate(lang_config):
        return dispatch_static_check_for_crate(
            lang_config,
            fail_only=fail_only,
            project_base=project_base,
            report_commands=report_commands,
        )
    checker = _build_command_checker(
        lang_config,
        inputs=[filepath],
        extra_args=[*params],
        target=filepath,
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    return checker.run()


def dispatch_static_check_for_directory(
    dirpath: str,
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    exclude_dirs: Sequence[str] = (),
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch one recursive directory-scan static check for a language config dict.
    @param dirpath {str} Absolute root directory path passed as the checker target.
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, optional `"params"`,
      and `"scan-by-dir"` keys.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project root forwarded to the checker for
      the SRS-643 availability fallback (SRS-645).
    @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive scan
      through module-native exclusion flags (SRS-590).
    @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
      the SRS-244 header and result block (SRS-256).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
    @details Mirrors `dispatch_static_check_for_file` checker construction, then executes
      exactly one `run_directories((dirpath,), ...)` invocation with the single root as
      target (SRS-588). Directory-scan eligibility is decided by the caller through
      `entry_scan_by_dir` (SRS-584, SRS-585, SRS-588); multi-path-capable entries are
      dispatched through `dispatch_static_check_for_directories` instead (SRS-702, SRS-703);
      crate-level target-less entries are anchored by the caller at the first qualifying
      root so the whole run executes exactly one invocation (SRS-633).
    @see dispatch_static_check_for_file, entry_scan_by_dir, dispatch_static_check_for_directories, entry_single_dispatch
    @satisfies SRS-588, SRS-589, SRS-590, SRS-633, SRS-645, SRS-673
    """
    params: list[str] = lang_config.get("params", [])
    checker = _build_command_checker(
        lang_config,
        inputs=[],
        extra_args=params,
        target=dirpath,
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    return checker.run_directories((dirpath,), exclude_dirs)


def dispatch_static_check_for_directories(
    dirpaths: Sequence[str],
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    exclude_dirs: Sequence[str] = (),
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch one recursive multi-root directory-scan static check for a Command entry.
    @param dirpaths {Sequence[str]} Non-empty sequence of absolute root directory paths
      passed as consecutive checker targets in configured root order (SRS-703).
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and optional
      `"params"` keys; callers MUST pass more than one root only for multi-path-capable
      entries resolved through `entry_multi_path_capable` (SRS-702).
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project root forwarded to the checker for
      the SRS-643 availability fallback (SRS-645).
    @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive
      scan through module-native exclusion flags (SRS-590).
    @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
      the SRS-244 header and result block (SRS-256).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
    @details Mirrors `dispatch_static_check_for_directory` checker construction, then
      executes exactly one `run_directories(...)` invocation carrying every root as
      consecutive command arguments (SRS-703; e.g. `ruff check <src-roots...> <tests-dir>`),
      replacing the SRS-588 one-invocation-per-root dispatch for multi-path-capable
      entries (SRS-702). Single-root sequences are equivalent to
      `dispatch_static_check_for_directory`.
    @see entry_multi_path_capable, dispatch_static_check_for_directory, StaticCheckBase.run_directories
    @satisfies SRS-589, SRS-590, SRS-645, SRS-673, SRS-702, SRS-703
    """
    params: list[str] = lang_config.get("params", [])
    checker = _build_command_checker(
        lang_config,
        inputs=[],
        extra_args=params,
        target=dirpaths[0] if dirpaths else "",
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    return checker.run_directories(dirpaths, exclude_dirs)


def dispatch_static_check_config_file(
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch one project-scoped config-file static-check invocation for a Command entry.
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and `"params"` keys;
      the entry MUST be config-file-scan capable per SRS-649.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project base set as the subprocess working
      directory (SRS-650) and forwarded to the checker for the SRS-643 availability
      fallback (SRS-645).
    @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
      the SRS-244 header and result block (SRS-256).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
      missing `"cmd"`.
    @details Executes exactly one `run_config_file(...)` invocation composed as
      `<cmd> [params...] <config-scan-args>` (SRS-650) with the subprocess working
      directory anchored at `project_base`; `<config-scan-args>` resolves from the
      entry's `"config-scan-args"` field and the target file from the SRS-786 discovery.
      Eligibility is decided by the caller through `entry_config_scan_spec` and
      `entry_config_scan_allows` (SRS-650, SRS-653); when this dispatch executes, the
      caller MUST NOT dispatch the same entry per selected file, per scanned root, or as
      crate scan (SRS-651, SRS-655).
    @see entry_config_scan_spec, entry_config_scan_allows, StaticCheckCommand.run_config_file
    @satisfies SRS-650, SRS-651, SRS-652, SRS-645, SRS-673, SRS-786
    """
    params: list[str] = lang_config.get("params", [])
    spec = entry_config_scan_spec(lang_config)
    if spec is None:
        raise ReqError(
            "Error: config-file scan requires a config-file-scan-capable Command "
            "static-check entry with \"scan-by-config\": true.",
            1,
        )
    config_file = str(spec["config-file"] or "")
    config_args: list[str] = list(spec["config-scan-args"])
    checker = _build_command_checker(
        lang_config,
        inputs=[],
        extra_args=[*params],
        target=config_file or str(lang_config.get("cmd", "")),
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    display_path = (
        str(project_base / config_file) if project_base and config_file else config_file
    )
    return checker.run_config_file(display_path, config_args)


def dispatch_static_check_for_crate(
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch one crate-level static-check invocation for a Command entry.
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and
      `"scan-by-crate"` keys; the entry MUST carry effective SRS-785 scan-by-crate mode.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project base set as the subprocess
      working directory (SRS-785) and forwarded to the checker for the SRS-643
      availability fallback (SRS-645).
    @param report_commands {bool} When True, render SRS-673 command-report blocks instead
      of the SRS-244 header and result block (SRS-256).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the entry does not carry effective scan-by-crate mode or is
      missing `"cmd"`.
    @details Executes exactly one `run_crate()` invocation composed as
      `<cmd> [params...]` with no input target and the subprocess working directory
      anchored at `project_base` (SRS-632, SRS-785). Run-level callers MUST dispatch
      each crate entry exactly once per run (SRS-785); the rendered SRS-673 scan-type
      token is `scan-by-crate` (SRS-699).
    @see entry_scan_by_crate, StaticCheckCommand.run_crate
    @satisfies SRS-632, SRS-645, SRS-673, SRS-699, SRS-785
    """
    params: list[str] = lang_config.get("params", [])
    if not entry_scan_by_crate(lang_config):
        raise ReqError(
            "Error: scan-by-crate dispatch requires a Command static-check entry with "
            "\"scan-by-crate\": true and a crate-level cmd (cargo, dotnet).",
            1,
        )
    checker = _build_command_checker(
        lang_config,
        inputs=[],
        extra_args=[*params],
        target=str(project_base) if project_base else str(lang_config.get("cmd", "")),
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    return checker.run_crate()


def dispatch_static_check_fallback_files(
    file_paths: Sequence[str],
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
) -> int:
    """!
    @brief Dispatch one batched per-file fallback invocation for a config-file-scan entry.
    @param file_paths {Sequence[str]} Absolute file targets collected for the checker
      language; at least one target is required.
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and
      `"scan-by-config"` keys; the entry MUST be config-file-scan capable per SRS-649.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project base set as the subprocess
      working directory (SRS-654) and forwarded to the checker for the SRS-643
      availability fallback (SRS-645).
    @param report_commands {bool} When True, render SRS-673 command-report blocks instead
      of the SRS-244 header and result block (SRS-256).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
      missing `"cmd"`.
    @details Executes exactly one `run_fallback_files()` invocation composed as
      `<cmd> [params...] <config-fallback-args> <files...>` executed from the project
      base, replacing one-process-per-file dispatch when the SRS-786 target
      configuration file is absent (SRS-653, SRS-654); the rendered SRS-673 scan-type
      token is `scan-by-file` (SRS-699).
    @see entry_config_scan_spec, StaticCheckCommand.run_fallback_files
    @satisfies SRS-645, SRS-653, SRS-654, SRS-673, SRS-699
    """
    params: list[str] = lang_config.get("params", [])
    spec = entry_config_scan_spec(lang_config)
    if spec is None:
        raise ReqError(
            "Error: batched per-file fallback requires a config-file-scan-capable "
            "Command static-check entry with \"scan-by-config\": true.",
            1,
        )
    checker = _build_command_checker(
        lang_config,
        inputs=list(file_paths),
        extra_args=[*params, *spec["config-fallback-args"]],
        target=file_paths[0] if file_paths else str(lang_config.get("cmd", "")),
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
    )
    return checker.run_fallback_files()


# ---------------------------------------------------------------------------
# Installation audit helpers (SRS-621..SRS-628, SRS-643)
# ---------------------------------------------------------------------------


def _resolve_command_installation(
    cmd: str, prj_base: str | None = None
) -> str | None:
    """!
    @brief Resolve one external command binary through `PATH` with the project-local fallback.
    @param cmd {str} External command name to resolve.
    @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
    @return {Optional[str]} Resolved executable path: the `shutil.which(cmd)` match when
      the command resolves on `PATH`, otherwise the project-local bin path when it exists
      as a regular file with execute permission, otherwise `None`.
    @details `PATH` resolution stays authoritative and drives both the audit verdict and the
      SRS-427 `Command` checker pre-flight; the SRS-643 fallback runs only when `prj_base`
      is provided and accepts the candidate only when `os.path.isfile` and
      `os.access(..., os.X_OK)` hold. No subprocess executes. Complexity: O(1).
      Side effects: none.
    @see _audit_command_entry_installation, StaticCheckCommand.is_available
    @satisfies SRS-427, SRS-624, SRS-643
    """
    resolved = shutil.which(cmd)
    if resolved is not None:
        return resolved
    if prj_base:
        candidate = os.path.join(prj_base, "node_modules", ".bin", cmd)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def _audit_command_entry_installation(
    entry: Mapping[str, object], prj_base: str | None = None
) -> tuple[bool, str]:
    """!
    @brief Resolve the installation state and the complete audit command of one `Command` static-check entry.
    @param entry {Mapping[str, object]} Raw `Command` entry mapping holding `"cmd"` and the optional `"params"` list.
    @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
    @return {tuple[bool, str]} Tuple `(installed, command_label)` where `installed` resolves
      through `_resolve_command_installation` (`shutil.which(cmd)` `PATH` lookup with the
      SRS-643 project-local fallback) and `command_label` is the complete checker command:
      the `cmd` token followed by every `params` element in stored order, each separated by
      one space (SRS-627), or the empty string when `cmd` is absent or not a non-empty string.
    @details Delegates availability resolution to `_resolve_command_installation` so the
      audit verdict keeps the SRS-427 `PATH` semantics and adds the SRS-643 fallback only
      when `prj_base` is provided. A `Command` entry without a non-empty string `cmd`
      resolves as not installed with an empty label. `params` entries render through their
      string form in stored order so the label stays deterministic; a non-list `params`
      contributes no tokens. No checker subprocess executes.
      Complexity: O(P) over P params. Side effects: none.
    @see audit_static_check_installation, _resolve_command_installation
    @satisfies SRS-624, SRS-627, SRS-643
    """
    cmd_value = entry.get("cmd") if isinstance(entry, Mapping) else None
    if not isinstance(cmd_value, str) or not cmd_value:
        return False, ""
    parts: list[str] = [cmd_value]
    params = entry.get("params")
    if isinstance(params, (list, tuple)):
        parts.extend(str(param) for param in params)
    installed = _resolve_command_installation(cmd_value, prj_base) is not None
    return installed, " ".join(parts)


def audit_static_check_installation(
    static_check_config: Mapping[str, Sequence[Mapping[str, object]]],
    prj_base: str | None = None,
) -> list[tuple[str, str, bool]]:
    """!
    @brief Resolve the installation audit rows of the configured `Command` static-check entries.
    @param static_check_config {Mapping[str, Sequence[Mapping[str, object]]]} Static-check
      configuration keyed by canonical language name with per-language entry lists.
    @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
    @return {list[tuple[str, str, bool]]} One `(canonical_language, complete_command, installed)` tuple per
      configured `Command` entry, where `complete_command` renders the entry `cmd` token
      followed by every `params` element in stored order separated by one space (SRS-627);
      tuples group by canonical language in ascending alphabetical order and preserve
      persisted entry insertion order within each language (SRS-626).
    @details Non-mapping entries and every non-`Command` module token are skipped: only
      `Command` entries are audited through `_resolve_command_installation` (SRS-624,
      SRS-643), which resolves each `cmd` through `shutil.which` on the user `PATH` with
      the optional project-local bin fallback. No checker subprocess executes.
      Complexity: O(L log L + E) over L languages and E entries. Side effects: none.
    @see _audit_command_entry_installation
    @satisfies SRS-623, SRS-624, SRS-626, SRS-627, SRS-643, SRS-675
    """
    rows: list[tuple[str, str, bool]] = []
    for canonical_lang in sorted(static_check_config):
        for entry in static_check_config.get(canonical_lang, []):
            if not isinstance(entry, dict):
                continue
            if str(entry.get("module", "")).lower() != "command":
                continue
            installed, command_label = _audit_command_entry_installation(
                entry, prj_base
            )
            rows.append((canonical_lang, command_label, installed))
    return rows


# ---------------------------------------------------------------------------
# File resolution helpers
# ---------------------------------------------------------------------------


def _resolve_files(inputs: Sequence[str]) -> list[str]:
    """!
    @brief Resolve a mixed list of paths, glob patterns, and directories into regular files.
    @param inputs Sequence of raw path strings (file, directory, or glob pattern).
    @return Sorted deduplicated list of resolved absolute file paths (regular files only).
    @details
      Resolution order per element:
      1. If the element contains a glob wildcard character (`*`, `?`, `[`) expand via
         `glob.glob(entry, recursive=True)`, enabling full `**` recursive expansion
         (e.g., `src/**/*.py` matches all `.py` files under `src/` at any depth).
      2. If the element is an existing directory, iterate direct children only (flat traversal).
      3. Otherwise treat as a literal file path; include if it is a regular file.
      Symlinks to regular files are included. Non-existent paths that do not match a glob produce
      a warning on stderr and are skipped.
    """
    resolved: dict[str, None] = {}  # ordered set via dict

    for entry in inputs:
        if any(c in entry for c in ("*", "?", "[")):
            # Glob pattern; recursive=True enables ** expansion (SRS-245)
            matches = glob.glob(entry, recursive=True)
            for m in sorted(matches):
                p = Path(m)
                if p.is_file():
                    resolved[str(p.resolve())] = None
        else:
            p = Path(entry)
            if p.is_dir():
                # Direct children only; recursive traversal is expressed via ** glob patterns
                for child in sorted(p.iterdir()):
                    if child.is_file():
                        resolved[str(child.resolve())] = None
            elif p.is_file():
                resolved[str(p.resolve())] = None
            else:
                print(
                    f"  Warning: skipping (not found or not a file): {entry}",
                    file=sys.stderr,
                )

    return list(resolved.keys())


# ---------------------------------------------------------------------------
# Checker class hierarchy (SRS-669, SRS-244)
# ---------------------------------------------------------------------------


class StaticCheckBase(abc.ABC):
    """!
    @brief Abstract base of the static-check class hierarchy (SRS-669).
    @details Owns input resolution (`_resolve_files`), the output-mode contract, the
      SRS-427 availability pre-flight, the per-file `run()` loop, the recursive
      `run_directory()` invocation, and the result-block renderer shared by every
      execution path. Subclasses MUST implement `is_available`, `_check_file`, and
      `_directory_command`; the base cannot be instantiated and provides no default
      checker label, default availability, or default pass result.
      Output modes (exactly one active per instance):
      - verbose: `fail_only=False` and `report_commands=False`; emits the SRS-244
        header, `Result: OK` or the `Result: FAIL`/`Evidence:` block, and one trailing
        blank line per checker block.
      - fail-only: `fail_only=True`; a passing check emits nothing, a failing check emits
        the SRS-244 failure block (SRS-244).
      - command-report: `report_commands=True`; every executed invocation emits the
        markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <argv
        joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699, the checker
        stdout+stderr wrapped between opening and closing ``` fence lines when
        non-empty (SRS-689, SRS-700), then the `Result: OK`/`Result: ERROR` line
        resolved from the checker exit code (SRS-688), then exactly one trailing blank
        line (SRS-701), on pass and on fail.
      Configured-but-unavailable checkers are skipped silently with exit code 0 and no
      output in every mode (SRS-427, SRS-428).
    @see StaticCheckCommand
    @satisfies SRS-427, SRS-428, SRS-669
    """

    LABEL: str
    """!
    @brief Tool label rendered in the verbose header line; assigned by subclasses.
    """

    def __init__(
        self,
        inputs: Sequence[str],
        extra_args: Sequence[str] | None = None,
        *,
        fail_only: bool = False,
        report_commands: bool = False,
    ) -> None:
        """!
        @brief Initialize the static checker with resolved inputs, options, and output mode.
        @param inputs Raw path/pattern/directory entries from the CLI.
        @param extra_args Additional CLI arguments forwarded to the external tool (may be None).
        @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
        @param report_commands When True, render SRS-673 command-report blocks.
        @throws ValueError When `fail_only` and `report_commands` are both True.
        @details Resolves `inputs` immediately into `self._files` via `_resolve_files`.
          Recursive traversal is expressed via `**` glob patterns in `inputs` (e.g.,
          `src/**/*.py`); no separate recursive flag exists (SRS-240, SRS-245).
          `fail_only` and `report_commands` are mutually exclusive output modes.
        @return {None} Function return value.
        """
        if fail_only and report_commands:
            raise ValueError(
                "fail_only and report_commands are mutually exclusive output modes"
            )
        self._extra_args: list[str] = list(extra_args) if extra_args else []
        self._fail_only: bool = fail_only
        self._report_commands: bool = report_commands
        self._files = _resolve_files(inputs)

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abc.abstractmethod
    def is_available(self) -> tuple[bool, str]:
        """!
        @brief Probe checker availability before execution (SRS-427).
        @return {tuple[bool, str]} Tuple `(available, reason)`; `(True, "")` when available.
        @details Called before every execution path; an unavailable checker is skipped
          silently with exit code 0 (SRS-428).
        """

    @abc.abstractmethod
    def _check_file(self, filepath: str) -> int:
        """!
        @brief Perform the static analysis for a single file.
        @param filepath Absolute path of the file to check.
        @return 0 on pass, non-zero on failure.
        """

    @abc.abstractmethod
    def _directory_command(
        self, targets: Sequence[str], exclude_args: Sequence[str]
    ) -> list[str]:
        """!
        @brief Build the checker command for one recursive directory-scan invocation.
        @param targets {Sequence[str]} Absolute root directory paths passed as consecutive
          checker targets: exactly one entry for the SRS-588 single-root dispatch, every
          qualifying root in configured root order for the SRS-703 multi-root dispatch.
        @param exclude_args {Sequence[str]} SRS-590 exclusion argument tokens.
        @return {list[str]} Full subprocess argument vector.
        """

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def run(self) -> int:
        """!
        @brief Execute the static check for all resolved files.
        @return Exit code: 0 if all files pass (or file list is empty), 1 if any file fails.
        @details
          If the resolved file list is empty a warning is printed to stderr and 0 is returned.
          Before any file is checked the SRS-427 pre-flight availability probe runs; when the
          checker is unavailable the checker instance is skipped silently: no output in any
          mode, exit code 0, no exception raised, and the caller continues with the
          next configured static-check entry (SRS-428).
          For each file `_check_file` is called; the overall return code is the maximum of all
          per-file return codes (0 = all OK, 1 = at least one FAIL). Each checker block
          carries its own trailing blank line in verbose and command-report modes.
        @satisfies SRS-245, SRS-427, SRS-428, SRS-673
        """
        if not self._files:
            print(
                "  Warning: no files resolved for static check.",
                file=sys.stderr,
            )
            return 0

        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0

        overall = 0
        for filepath in self._files:
            rc = self._check_file(filepath)
            if rc != 0:
                overall = 1
        return overall

    def run_directory(self, target: str, exclude_dirs: Sequence[str] = ()) -> int:
        """!
        @brief Execute one recursive single-root directory-scan checker invocation (SRS-588).
        @param target {str} Absolute root directory path scanned recursively by the checker.
        @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through
          module-native flags (SRS-590).
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Delegates to `run_directories` with the single-root target sequence;
          multi-path-capable entries are dispatched through `run_directories` with every
          qualifying root instead (SRS-702, SRS-703).
        @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699
        """
        return self.run_directories((target,), exclude_dirs)

    def run_directories(
        self, targets: Sequence[str], exclude_dirs: Sequence[str] = ()
    ) -> int:
        """!
        @brief Execute one recursive directory-scan invocation over one or more scan roots.
        @param targets {Sequence[str]} Non-empty sequence of absolute root directory paths
          scanned recursively; multi-path-capable commands receive every qualifying root as
          consecutive command arguments in one invocation (SRS-703), single-root sequences
          drive the SRS-588 per-root dispatch.
        @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through
          module-native flags (SRS-590).
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Runs the SRS-427 availability pre-flight once; an unavailable checker is
          skipped silently with no output and exit code 0 while dispatch continues with the
          next configured entry (SRS-428). Otherwise executes `_directory_command(targets, ...)`
          exactly once, resolving the subprocess working directory through
          `_directory_cwd(targets[0])` (SRS-589, SRS-633), and renders one result block per
          the active output mode with the root paths in place of the filename (SRS-592,
          SRS-673) and the command-report scan-type token `scan-by-dir` (SRS-699).
        @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699, SRS-703
        """
        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0
        exclude_args: list[str] = []
        for exclude_dir in exclude_dirs:
            exclude_args.extend(self._dir_exclude_tokens(exclude_dir))
        cmd = self._directory_command(targets, exclude_args)
        return self._execute(
            cmd,
            self._directory_cwd(targets[0]),
            " ".join(targets),
            SCAN_TYPE_DIRECTORY,
        )

    def _directory_cwd(self, target: str) -> str | None:
        """!
        @brief Resolve the subprocess working directory for one directory-scan invocation.
        @param target {str} Absolute root directory path passed as the checker target.
        @return {Optional[str]} Working directory passed to `subprocess.run`; None inherits
          the process working directory.
        @details Base implementation: always None, so directory commands keep the process
          working directory (SRS-588, SRS-589). Overridden for working-directory-targeted
          checkers such as Command `cargo` (SRS-633).
        @see run_directory, _directory_command
        @satisfies SRS-589
        """
        return None

    def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]:
        """!
        @brief Build the module-native exclusion tokens for one excluded directory.
        @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
        @return {list[str]} Exclusion flag and path tokens appended before the target.
        @details Base implementation: no exclusion tokens; `StaticCheckCommand` resolves
          cmd-native flags per SRS-590.
        @satisfies SRS-590
        """
        return []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _header_line(self, filepath: str) -> str:
        """!
        @brief Build the per-file header line for output.
        @param filepath Absolute path of the file being checked.
        @return Formatted header string including label, filename, and extra args.
        @details Format: `# Static-Check(<LABEL>): <filepath> [<extra_args>]`.
          When `extra_args` is empty the bracket section is omitted.
        """
        opts = f" [{' '.join(self._extra_args)}]" if self._extra_args else ""
        return f"# Static-Check({self.LABEL}): {filepath}{opts}"

    def _execute(
        self, cmd: Sequence[str], cwd: str | None, target: str, scan_type: str
    ) -> int:
        """!
        @brief Execute one checker argv and render its result block per the active output mode.
        @param cmd {Sequence[str]} Full subprocess argument vector.
        @param cwd {Optional[str]} Subprocess working directory; None inherits the process cwd.
        @param target {str} File, directory, or configuration-file path rendered in the
          verbose header line.
        @param scan_type {str} SRS-699 scan-type token rendered in the command-report
          header: `scan-by-file`, `scan-by-dir`, `scan-by-config`, or `scan-by-crate`;
          ignored by the verbose and fail-only modes.
        @return {int} Checker exit code; 1 when the checker executable is missing.
        @details
          Runs one subprocess per invocation with `check=False`, `capture_output=True`,
          `text=True`, and `cwd=cwd` (SRS-713, SRS-739): an argv containing a `|` or
          `||` pipe operator token or a `2>&1` redirection operator token executes as
          the space-joined command line through the OS shell interpreter `/bin/sh -c`;
          every other argv executes as the direct argument vector with the value-wrapping
          quote delimiter pair stripped from every token through
          `_strip_quote_delimiters` (SRS-748), so shell-quoted configuration tokens reach
          the checker as their unquoted content; the shell-mode path forwards tokens
          verbatim so the OS shell keeps native POSIX quote semantics (SRS-749). A `FileNotFoundError` maps to exit code 1 with English evidence naming
          the missing executable. Evidence is the concatenation of stdout and stderr,
          right-stripped. Rendering per mode: verbose emits the header, `Result: OK` with one
          trailing blank line or `Result: FAIL` + `Evidence:` + evidence + one trailing blank
          line; fail-only emits nothing on pass and the failure block otherwise (SRS-244);
          command-report emits the SRS-673 markdown comment header with the `scan_type`
          token, the evidence wrapped between ``` fence lines when non-empty (SRS-689,
          SRS-700), the SRS-688
          `Result: OK`/`Result: ERROR` line, and exactly one trailing blank line
          (SRS-701).
          Complexity: O(1) per invocation plus subprocess time.
          Side effects: stdout emission; one OS process.
        @warning Pipe-operator and redirection-operator argv executes through the OS
          shell; configured entries are trusted user input joined without additional
          quoting (SRS-713, SRS-739) and shell-mode tokens are forwarded verbatim
          (SRS-749). Shell execution is POSIX-only: hosts without
          `/bin/sh` yield rc 1 missing-executable evidence.
        @satisfies SRS-244, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701, SRS-713, SRS-739, SRS-748, SRS-749
        """
        evidence: str
        try:
            if _contains_shell_operator(cmd):
                # SRS-713/SRS-739: pipe-operator or redirection-operator argv executes
                # through the OS shell interpreter (`/bin/sh -c`) so POSIX pipe and
                # redirection semantics apply to the composed command line (e.g.
                # `... || true`, `... 2>&1 | awk ...`); argv form avoids the `shell=` API.
                result = subprocess.run(  # nosec B603
                    ["/bin/sh", "-c", " ".join(cmd)],
                    check=False,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                )
            else:
                result = subprocess.run(  # nosec B603
                    [_strip_quote_delimiters(token) for token in cmd],
                    check=False,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                )
        except FileNotFoundError:
            rc = 1
            evidence = f"  checker executable not available: {cmd[0]}"
        else:
            rc = result.returncode
            evidence = ((result.stdout or "") + (result.stderr or "")).rstrip()
        self._render_block(list(cmd), target, rc, evidence, scan_type)
        return rc

    def _render_block(
        self, cmd: list[str], target: str, rc: int, evidence: str, scan_type: str
    ) -> None:
        """!
        @brief Render one checker result block per the active output mode.
        @param cmd {list[str]} Executed subprocess argument vector.
        @param target {str} File, directory, or configuration-file path for the verbose header.
        @param rc {int} Checker exit code.
        @param evidence {str} Right-stripped checker stdout+stderr, or the English
          missing-executable diagnostic.
        @param scan_type {str} SRS-699 scan-type token rendered in the command-report
          header; ignored by the verbose and fail-only modes.
        @return {None} Function return value.
        @details
          - command-report: `"# Static-Check(<LABEL> (<scan-type>)): <argv joined by
            single spaces>"` markdown comment header (SRS-673, SRS-699), then `evidence`
            when non-empty wrapped between ``` fence lines (SRS-689, SRS-700), then
            `"Result: OK"` when `rc` is 0 or
            `"Result: ERROR"` otherwise (SRS-688), then exactly one empty line as the
            final line of the block (SRS-701).
          - verbose pass: header, `Result: OK`, one empty line; verbose failure: header,
            `Result: FAIL`, `Evidence:`, evidence, one empty line (SRS-244, SRS-592).
          - fail-only pass: no output; fail-only failure: the verbose failure block (SRS-244).
          Complexity: O(1). Side effects: stdout emission.
        @satisfies SRS-244, SRS-592, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701
        """
        if self._report_commands:
            self._emit_line(
                f"# Static-Check({self.LABEL} ({scan_type})): {' '.join(cmd)}"
            )
            if evidence:
                self._emit_line("```")
                self._emit_line(evidence)
                self._emit_line("```")
            self._emit_line("Result: OK" if rc == 0 else "Result: ERROR")
            self._emit_line("")
            return
        if rc == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(target))
                self._emit_line("Result: OK")
                self._emit_line("")
            return
        self._emit_line(self._header_line(target))
        self._emit_line("Result: FAIL")
        self._emit_line("Evidence:")
        self._emit_line(evidence)
        self._emit_line("")

    def _emit_line(self, line: str) -> None:
        """!
        @brief Emit one markdown output line.
        @param line Line content to emit on stdout.
        @details Emits `line` followed by a newline.
        @return {None} Function return value.
        """
        print(line)


class StaticCheckCommand(StaticCheckBase):
    """!
    @brief Command static-check class; runs an external command on each resolved file.
    @details The only static-check module (SRS-244), derived from the abstract
      `StaticCheckBase`; overrides `_check_file` to invoke the user-supplied `cmd` as a
      subprocess resolved on the user `PATH`. Header label: `Command[<cmd>]`.
      `cmd` availability is resolved by the SRS-427 pre-flight through
      `_resolve_command_installation`: `shutil.which(cmd)` on `PATH` first, then the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` executable-regular-file fallback when a project
      base is supplied. PATH-resolved commands keep the literal `<cmd>` subprocess `argv[0]`
      form (SRS-244); fallback-resolved commands execute the resolved binary path (SRS-645).
      An unavailable `cmd` skips this checker silently with no output and no failure
      contribution while dispatch continues with the next configured entry (SRS-428); the
      constructor does not raise. Directory-scan execution runs through `run_directory`
      (SRS-588, SRS-590); config-file scan execution runs through `run_config_file`, which
      dispatches one project-scoped invocation from a project-managed configuration file
      (SRS-650, SRS-652).
    @see StaticCheckBase
    @satisfies SRS-244, SRS-427, SRS-428, SRS-650, SRS-652
    """

    def __init__(
        self,
        cmd: str,
        inputs: Sequence[str],
        extra_args: Sequence[str] | None = None,
        *,
        fail_only: bool = False,
        project_base: Path | None = None,
        report_commands: bool = False,
    ) -> None:
        """!
        @brief Initialize the command checker with optional project-local resolution context.
        @param cmd {str} External command name (availability resolved by the SRS-427 pre-flight).
        @param inputs {Sequence[str]} Raw path/pattern/directory entries from the CLI.
        @param extra_args {Optional[Sequence[str]} Additional CLI arguments forwarded to the
          external command.
        @param fail_only {bool} When True, suppress all stdout output for passing checks (SRS-244).
        @param project_base {Optional[Path]} Project base enabling the SRS-643
          `<prj-base>/node_modules/.bin/<cmd>` availability fallback.
        @param report_commands {bool} When True, render SRS-673 command-report blocks.
        @return {None} Function return value.
        @throws ValueError When `fail_only` and `report_commands` are both True.
        @details Stores `cmd`, resolves and stores the project base, sets `LABEL` dynamically
          to `Command[<cmd>]`, and initializes `self._resolved_cmd` to `None`; the fallback
          binary path is filled by `is_available()` when availability resolves through the
          SRS-643 project-local fallback and consumed as subprocess `argv[0]`.
        @satisfies SRS-427, SRS-645
        """
        self._cmd = cmd
        self.LABEL = f"Command[{cmd}]"
        self._project_base = (
            project_base.resolve() if project_base is not None else None
        )
        self._resolved_cmd: str | None = None
        super().__init__(
            inputs=inputs,
            extra_args=extra_args,
            fail_only=fail_only,
            report_commands=report_commands,
        )

    def is_available(self) -> tuple[bool, str]:
        """!
        @brief Probe the external command binary through the SRS-643 resolution.
        @return {tuple[bool, str]} `(False, reason)` when neither `shutil.which(self._cmd)` nor
          the `<prj-base>/node_modules/.bin/<cmd>` fallback resolves an executable regular file;
          `(True, "")` otherwise.
        @details Delegates to `_resolve_command_installation` (SRS-643): `PATH` resolution first,
          then the project-local bin probe when a project base is supplied. When availability
          resolves through the project-local fallback, the resolved executable path is cached
          in `self._resolved_cmd` and consumed as subprocess `argv[0]` so per-file and
          directory invocations execute the resolved binary (SRS-645); PATH-resolved commands
          keep `self._resolved_cmd` as `None` and the literal `<cmd>` `argv[0]` form (SRS-244).
          On failure `run()`/`run_directory()`/`run_config_file()` skip this checker silently
          (SRS-427, SRS-428).
        @see _resolve_command_installation
        @satisfies SRS-427, SRS-428, SRS-643, SRS-645
        """
        resolved = _resolve_command_installation(
            self._cmd, str(self._project_base) if self._project_base else None
        )
        if resolved is None:
            self._resolved_cmd = None
            return False, (
                f"command '{self._cmd}' is not available on PATH or in the project-local bin directory"
            )
        self._resolved_cmd = None if shutil.which(self._cmd) is not None else resolved
        return True, ""

    def _executable(self) -> str:
        """!
        @brief Resolve the subprocess `argv[0]` for the next invocation.
        @return {str} `self._resolved_cmd` (SRS-643 project-local fallback binary path) when
          set, otherwise the literal `cmd` token (SRS-244).
        @details Mirrors the SRS-645 execution contract: the fallback binary path is cached by
          `is_available()` only when `shutil.which(cmd)` misses. Complexity: O(1).
        @satisfies SRS-645
        """
        return self._resolved_cmd or self._cmd

    def _check_file(self, filepath: str) -> int:
        """!
        @brief Run the external command on `filepath` and emit the result block.
        @param filepath Absolute path of the file to analyse.
        @return 0 when the command exits 0, 1 otherwise.
        @details
          Commands invoke `<cmd> [extra_args...] <filepath>`; entries with effective
          SRS-785 scan-by-crate mode never reach this path (they dispatch through
          `dispatch_static_check_for_crate`).
          Executes `self._resolved_cmd` as `argv[0]` when availability resolved through the
          SRS-643 project-local fallback, keeping the literal `cmd` `argv[0]` form otherwise
          (SRS-645, SRS-244). Result rendering follows the active output mode
          (`StaticCheckBase._execute`).
        @details Renders the SRS-673 command-report header scan-type token
          `scan-by-file` (SRS-699).
        @satisfies SRS-244, SRS-253, SRS-256, SRS-673, SRS-699
        """
        executable = self._executable()
        cmd = [executable, *self._extra_args, filepath]
        return self._execute(cmd, None, filepath, SCAN_TYPE_PER_FILE)

    def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]:
        """!
        @brief Build the cmd-native exclusion tokens for one excluded directory.
        @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
        @return {list[str]} Exclusion flag and path tokens; empty for unknown `cmd` binaries.
        @details Flags: `cppcheck` -> `-i`, `eslint` -> `--ignore-pattern`,
          `ruff` -> `--exclude`; `pyright` exposes no command-line exclusion option and
          every other `cmd` yields no tokens (SRS-590).
        """
        flag = _DIR_SCAN_EXCLUDE_FLAGS.get(self._cmd.strip().lower())
        return [*flag, exclude_dir] if flag else []

    def _directory_command(
        self, targets: Sequence[str], exclude_args: Sequence[str]
    ) -> list[str]:
        """!
        @brief Build the external command for one recursive directory-scan invocation.
        @param targets {Sequence[str]} Absolute root directory paths passed as consecutive
          command targets: one entry per SRS-588 single-root dispatch, every qualifying
          root in configured root order per SRS-703 multi-path dispatch.
        @param exclude_args {Sequence[str]} SRS-590 exclusion tokens for this `cmd`.
        @return {list[str]} `[<resolved-cmd>, <extra_args>..., <exclude_args>..., <targets...>]`;
          `[<resolved-cmd>, <extra_args>...]` for crate-level commands (SRS-633).
          `<resolved-cmd>` is `self._resolved_cmd` (SRS-643 fallback binary path) when set,
          falling back to `cmd` (SRS-645, SRS-244).
        @details Execution order keeps the per-file form `<cmd> [params...] <target>` with
          the root directories replacing the filename (SRS-588, SRS-703; e.g.
          `ruff check --exclude <fixtures> <src-root> <tests-root>`). Crate-level commands
          omit both the exclusion tokens (SRS-634) and the target paths; targeting happens
          through the subprocess working directory resolved by `_directory_cwd` (SRS-633).
        @satisfies SRS-588, SRS-633, SRS-634, SRS-703
        """
        executable = self._executable()
        if self._cmd.strip().lower() in _CRATE_LEVEL_COMMANDS:
            return [executable, *self._extra_args]
        return [executable, *self._extra_args, *exclude_args, *targets]

    def _directory_cwd(self, target: str) -> str | None:
        """!
        @brief Resolve the subprocess working directory for one Command directory-scan invocation.
        @param target {str} Absolute root directory path passed as the checker target.
        @return {Optional[str]} The scan target root for crate-level commands (`cargo`,
          `dotnet`); None for all other commands.
        @details Crate-level commands target the crate or project through the subprocess
          working directory (SRS-633): `cargo` performs its native upward `Cargo.toml`
          discovery from the scanned root and `dotnet` performs its native .NET SDK project
          discovery, so the target root is not appended to the command vector and no
          exclusion flags are emitted (SRS-634). The Cargo.toml manifest gate is reachable
          only for directory-scan-capable members (`cargo`); `dotnet` is never
          directory-scan capable (SRS-584).
        @see StaticCheckBase._directory_cwd, _directory_command
        @satisfies SRS-632, SRS-633
        """
        if self._cmd.strip().lower() in _CRATE_LEVEL_COMMANDS:
            return target
        return None

    def run_config_file(self, config_path: str, config_args: Sequence[str]) -> int:
        """!
        @brief Execute one project-scoped config-file static-check invocation.
        @param config_path {str} Absolute project-managed configuration file path rendered in
          the verbose header in place of the filename (SRS-652).
        @param config_args {Sequence[str]} Configuration-file syntax tokens resolved from
          the entry's `"config-args"` field and appended after the stored `params` (SRS-650).
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Runs the SRS-427 availability pre-flight; an unavailable checker is skipped
          silently with no output and exit code 0 while dispatch continues with the next
          configured entry (SRS-428). Composes
          `<resolved-cmd> [params...] [config_args...]` (SRS-650), resolving
          `argv[0]` through the SRS-643 project-local fallback when availability resolved
          there (SRS-645), and executes it once with the subprocess working directory set to
          the stored project base (SRS-650). Renders the result block per the active output
          mode with `config_path` in place of the filename (SRS-244, SRS-673) and the
          command-report scan-type token `scan-by-config` (SRS-699).
        @see dispatch_static_check_config_file
        @satisfies SRS-427, SRS-428, SRS-645, SRS-650, SRS-652, SRS-673, SRS-699
        """
        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0
        cmd = [self._executable(), *self._extra_args, *config_args]
        cwd = str(self._project_base) if self._project_base is not None else None
        return self._execute(cmd, cwd, config_path, SCAN_TYPE_CONFIG_FILE)

    def run_crate(self) -> int:
        """!
        @brief Execute one crate-level static-check invocation from the project base.
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Runs the SRS-427 availability pre-flight; an unavailable checker is
          skipped silently with no output and exit code 0 while dispatch continues with
          the next configured entry (SRS-428). Composes `<resolved-cmd> [params...]`
          with no input target (SRS-632), resolving `argv[0]` through the SRS-643
          project-local fallback when availability resolved there (SRS-645), and
          executes it once with the subprocess working directory set to the stored
          project base (SRS-785). Renders the result block per the active output mode
          with the project base path in place of the filename and the command-report
          scan-type token `scan-by-crate` (SRS-699).
        @see dispatch_static_check_for_crate
        @satisfies SRS-427, SRS-428, SRS-632, SRS-645, SRS-673, SRS-699, SRS-785
        """
        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0
        cmd = [self._executable(), *self._extra_args]
        cwd = str(self._project_base) if self._project_base is not None else None
        return self._execute(cmd, cwd, cwd or self._cmd, SCAN_TYPE_CRATE)

    def run_fallback_files(self) -> int:
        """!
        @brief Execute one batched per-file fallback invocation from the project base.
        @return {int} Exit code: 0 on pass, 1 on fail; 0 with a stderr warning when the
          resolved file list is empty.
        @details Runs the SRS-427 availability pre-flight; an unavailable checker is
          skipped silently with no output and exit code 0 (SRS-428). Composes
          `<resolved-cmd> [<params...> <config-fallback-args...>] <files...>` executed
          from the stored project base (SRS-653, SRS-654), stripping the `tsc`
          `--ignoreConfig` pseudo-parameter token from the composed argv (SRS-654) and
          resolving `argv[0]` through the SRS-643 project-local fallback when
          availability resolved there (SRS-645). Renders the result block per the active
          output mode with the first resolved file path in place of the filename and the
          command-report scan-type token `scan-by-file` (SRS-699).
        @see dispatch_static_check_fallback_files, _TSC_IGNORE_CONFIG_PARAM
        @satisfies SRS-427, SRS-428, SRS-645, SRS-653, SRS-654, SRS-673, SRS-699
        """
        if not self._files:
            print(
                "  Warning: no files resolved for static check.",
                file=sys.stderr,
            )
            return 0
        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0
        args = [
            token
            for token in self._extra_args
            if not (
                self._cmd.strip().lower() == "tsc"
                and token == _TSC_IGNORE_CONFIG_PARAM
            )
        ]
        cmd = [self._executable(), *args, *self._files]
        cwd = str(self._project_base) if self._project_base is not None else None
        return self._execute(cmd, cwd, self._files[0], SCAN_TYPE_PER_FILE)


# ---------------------------------------------------------------------------
# test-static-check entry point (SRS-240, SRS-668)
# ---------------------------------------------------------------------------


def run_static_check(argv: Sequence[str]) -> int:
    """!
    @brief Parse `test-static-check` sub-argv and dispatch to the Command checker.
    @param argv Remaining argument tokens after `test-static-check` (i.e. [subcommand, ...]).
    @return Process exit code from the checker's `run()` method.
    @throws ReqError If the subcommand is missing, is not `command`, or `command` is
      missing the `<cmd>` argument.
    @details
      Expected argument format: `command <cmd> [FILES...]` (SRS-668). The token after
      `command` is `<cmd>`; all remaining tokens are FILES. Any other first token raises
      `ReqError` exit code 1. No custom `--recursive` flag is parsed; recursive traversal
      is expressed via `**` glob patterns in `[FILES]` (e.g., `src/**/*.py`).
      Dispatches to `StaticCheckCommand(cmd, inputs=FILES)` in verbose output mode (SRS-244).
    @satisfies SRS-240, SRS-668
    """
    tokens = list(argv)
    if not tokens:
        raise ReqError(
            "Error: test-static-check requires a subcommand: command <cmd>.",
            1,
        )

    subcommand = tokens.pop(0)
    if subcommand != "command":
        raise ReqError(
            f"Error: unknown test-static-check subcommand '{subcommand}'. "
            "Valid subcommand: command <cmd>.",
            1,
        )
    if not tokens:
        raise ReqError("Error: test-static-check command requires a <cmd> argument.", 1)
    cmd = tokens[0]
    remaining = tokens[1:]
    checker = StaticCheckCommand(
        cmd=cmd,
        inputs=remaining,
    )
    return checker.run()
