"""!
@file static_check.py
@brief Static code analysis dispatch module implementing the Command checker class.
@details Provides `StaticCheckCommand`, the only static-check module, derived from the
  abstract `StaticCheckBase`, for running external static analysis tools resolved on the
  user `PATH` (with project-local `node_modules/.bin` fallback) against resolved file
  lists, directory roots, crates, and project configuration files.
  Exposes `run_static_check(argv)` as the primary entry point for `test-static-check` called
  from cli.py. Also exposes `parse_enable_static_check`, `dispatch_static_check_for_file`,
  `dispatch_static_check_for_directory`, `dispatch_static_check_for_directories`,
  `dispatch_static_check_for_crate`, `dispatch_static_check_fallback_files`,
  `dispatch_static_check_config_file`, `validate_static_check_config`,
  `is_static_check_entry_available`, `filter_crate_evidence_lines`, `entry_scan_by_dir`,
  `entry_scan_by_crate`, `entry_scan_by_config`, `entry_config_scan_spec`,
  `entry_config_scan_file`, `entry_config_scan_allows`, `entry_multi_path_capable`,
  `STATIC_CHECK_CONFIG_SCAN_CONTRACTS`, `STATIC_CHECK_LANG_CANONICAL`, and
  `STATIC_CHECK_EXT_TO_LANG` for static-check subcommands and `audit_static_check_installation`
  for the `audit` subcommand (SRS-621..SRS-628, SRS-643).
  Class hierarchy: StaticCheckBase (abstract) -> StaticCheckCommand.
  Checker output modes selected per instance (mutually exclusive):
  - verbose (`fail_only=False`, `report_commands=False`): SRS-244 header and result block
    with one trailing blank line per checker block.
  - fail-only (`fail_only=True`): passing checks produce no output; failing checks emit the
    SRS-244 failure block (SRS-244).
  - command-report (`report_commands=True`): every executed checker invocation prints the
    markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <executed argv
    joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699
    (`scan-by-config`, `scan-by-dir`, `scan-by-crate`, `scan-by-file`), then the checker
    stdout+stderr wrapped between opening and closing ``` fence lines when non-empty
    (SRS-689, SRS-700), followed by `Result: OK`/`Result: ERROR` (SRS-688) and one trailing
    blank line (SRS-701), on pass and on fail; drives `static-check` and `files-static-check`.
  Directory-scan execution (`scan-by-dir`) supports `{cppcheck, eslint, gosec, ruff}`
  (omitted flag defaults `true` for capable basenames, SRS-584, SRS-585, SRS-784) as one
  multi-root invocation executed from `--prj-base` (SRS-588, SRS-589, SRS-702, SRS-703)
  with project-relative fixture exclusion flags (SRS-590).
  Config-file scan execution (`scan-by-config`) supports the `tsc` command contract
  (`tsconfig.json`, default `config-scan-args` and `config-fallback-args` overridden by
  entry-declared fields, omitted flag defaults `true`, SRS-649, SRS-786, SRS-793), falling
  back to one batched per-file invocation from `--prj-base` with `--ignoreConfig` stripped
  for basename-normalized `tsc` (SRS-653, SRS-654, SRS-794).
  Crate-scan execution (`scan-by-crate`) supports `{cargo, dotnet}` (omitted flag defaults
  `true`, SRS-785) executed once per run from `--prj-base` with fixture-root evidence line
  filtering (SRS-632, SRS-792).
  Shell execution triggers `/bin/sh -c` whenever any argument token carries a shell control
  operator (`[|;&<>]`), quote (`'`, `"`), or whitespace, keeping quote-bearing and
  whitespace-free tokens verbatim and double-quoting other whitespace-bearing tokens
  (SRS-713, SRS-739, SRS-748, SRS-749).
  The stored `"static-check"` schema is validated by `validate_static_check_config`:
  language values MUST be JSON objects accepting optional `"enabled"` (`enable`/`disable`)
  and optional `"checkers"` arrays (possibly empty), rejecting legacy arrays and legacy keys
  `config-file`/`config-args`/`file-args` with `ReqError` exit code 1 (SRS-781, SRS-782).
@author useReq
@version 0.76.0
"""

from __future__ import annotations

import abc
import glob
import os
import re
import shlex
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from .cli import ReqError
from .config_schema import (
    STATIC_CHECK_CRATE_SCAN_COMMANDS,
    STATIC_CHECK_DIR_SCAN_COMMANDS,
    normalize_static_check_cmd_basename,
)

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
    "verilog": "Verilog",
    "vlog": "Verilog",
    "systemverilog": "SystemVerilog",
    "sv": "SystemVerilog",
    "system-verilog": "SystemVerilog",
    "system_verilog": "SystemVerilog",
    "vhdl": "VHDL",
    "vhd": "VHDL",
}
"""!
@brief Maps lowercase language identifiers (including aliases) to canonical language names.
@details Covers all 23 languages from SRS-249 plus common aliases (cpp, csharp, js, ts, sh,
  vlog, sv, system-verilog, system_verilog, vhd).
  Canonical names: Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby,
  PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, Verilog, SystemVerilog, VHDL.
  Lookup MUST be performed on `value.strip().lower()` of the user-supplied language token.
@see SRS-258, SRS-249
@satisfies SRS-249, SRS-258, SRS-852
"""

STATIC_CHECK_EXT_TO_LANG: dict[str, str] = {
    ".py": "Python",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".hh": "C++",
    ".cs": "C#",
    ".rs": "Rust",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".mts": "TypeScript",
    ".cts": "TypeScript",
    ".tsx": "TypeScript",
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
    ".pm": "Perl",
    ".hs": "Haskell",
    ".zig": "Zig",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".v": "Verilog",
    ".vh": "Verilog",
    ".sv": "SystemVerilog",
    ".svh": "SystemVerilog",
    ".sva": "SystemVerilog",
    ".vhd": "VHDL",
    ".vhdl": "VHDL",
}
"""!
@brief Maps file extensions (lowercase, dot-prefixed) to canonical language names.
@details Uses the extension set defined by SRS-131 language coverage, including both `.js` and `.mjs` for JavaScript, `.v`/`.vh` for Verilog, `.sv`/`.svh`/`.sva` for SystemVerilog, and `.vhd`/`.vhdl` for VHDL.
  Lookup MUST be performed on `Path(filepath).suffix.lower()`.
@see SRS-259, SRS-131
@satisfies SRS-259, SRS-131, SRS-852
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

_DIR_SCAN_EXCLUDE_BUILDERS: dict[str, Callable[[str], list[str]]] = {
    "cppcheck": lambda root: ["-i", root],
    "eslint": lambda root: ["--ignore-pattern", f"{root}/**"],
    "gosec": lambda root: ["-exclude-dir", root],
    "ruff": lambda root: ["--exclude", root],
}
"""!
@brief Maps directory-scan-capable Command basenames to their native exclusion-arg builders.
@details Drives SRS-590 fixture-root exclusion tokens appended to directory-scan invocations
  (`cppcheck -i <root>`, `eslint --ignore-pattern <root>/**`, `gosec -exclude-dir <root>`,
  `ruff --exclude <root>`). Keys match `STATIC_CHECK_DIR_SCAN_COMMANDS` (SRS-584).
@satisfies SRS-584, SRS-590
"""

#: Command basenames dispatched at crate/workspace level (no input path appended).
_CRATE_LEVEL_COMMANDS: frozenset[str] = STATIC_CHECK_CRATE_SCAN_COMMANDS
"""!
@brief Command `cmd` basenames dispatched at crate/workspace level (`cargo`, `dotnet`).
@details Members run `<cmd> [params...]` once per run with subprocess working directory
  anchored at `--prj-base` and captured evidence filtered through
  `filter_crate_evidence_lines` (SRS-632, SRS-634, SRS-785, SRS-792).
@satisfies SRS-632, SRS-634, SRS-785, SRS-792
"""

#: Command basenames accepting multiple scan-target paths in one recursive invocation.
_MULTI_PATH_COMMANDS: frozenset[str] = STATIC_CHECK_DIR_SCAN_COMMANDS
"""!
@brief Command `cmd` basenames accepting multiple scan-target roots in one invocation.
@details All SRS-584 directory-scan-capable commands (`cppcheck`, `eslint`, `gosec`,
  `ruff`) execute one recursive invocation carrying every qualifying root in configured
  root order with `cwd` anchored at `--prj-base` (SRS-588, SRS-589, SRS-702, SRS-703).
@satisfies SRS-588, SRS-589, SRS-702, SRS-703
"""

STATIC_CHECK_CONFIG_SCAN_CONTRACTS: dict[str, dict[str, object]] = {
    "tsc": {
        "config_file": "tsconfig.json",
        "config_scan_args": ["-p", "tsconfig.json"],
        "config_fallback_args": [
            _TSC_IGNORE_CONFIG_PARAM,
            "--types",
            "node",
            "--module",
            "nodenext",
            "--moduleResolution",
            "nodenext",
            "--target",
            "es2022",
            "--skipLibCheck",
        ],
    },
}
"""!
@brief Command config-file scan contracts keyed by lowercased executable basename.
@details Defines `config_file`, default `config_scan_args`, and default
  `config_fallback_args` for config-scan-capable commands (`tsc`, SRS-649, SRS-786).
  Entry-defined `config-scan-args` and `config-fallback-args` override contract defaults;
  omitted entry fields fall back to the contract values.
@satisfies SRS-649, SRS-732, SRS-733, SRS-786
"""

_SHELL_CONTROL_OPERATOR_RE: re.Pattern[str] = re.compile(r"[|;&<>]")
"""!
@brief Pattern matching shell control operator characters triggering `/bin/sh -c` mode.
@details Matches any argument token carrying `|`, `;`, `&`, `<`, or `>` (SRS-713).
@satisfies SRS-713
"""


def _arguments_require_shell(args: Sequence[str]) -> bool:
    """!
    @brief Report whether a checker argument vector requires `/bin/sh -c` execution.
    @details Returns True when at least one token contains a shell control operator
      (`[|;&<>]`), a single or double quote character, or whitespace; returns False for
      completely plain vectors executed directly without shell interpretation (SRS-713,
      SRS-739). Complexity: O(n) in total token characters. Side effects: none.
    @param args {Sequence[str]} Argument tokens passed after the executable.
    @return {bool} True when shell-mode execution is required; False for direct argv.
    @satisfies SRS-713, SRS-739
    """
    return any(
        _SHELL_CONTROL_OPERATOR_RE.search(token) is not None
        or '"' in token
        or "'" in token
        or any(ch.isspace() for ch in token)
        for token in args
    )


def _render_shell_command_line(command: str, args: Sequence[str]) -> str:
    """!
    @brief Render one `/bin/sh -c` command line from an executable and its argument vector.
    @details Emits every quote-bearing token verbatim (preserving protective shell quotes,
      SRS-749), emits every whitespace-free token verbatim (keeping shell operators such as
      `2>&1` and `|` shell-interpreted), wraps every other whitespace-bearing token in
      double quotes so paths with spaces survive shell word splitting, and joins all tokens
      with single spaces (SRS-748). Complexity: O(n) in total token length. Side effects:
      none.
    @param command {str} Resolved executable name or path.
    @param args {Sequence[str]} Complete argument vector following `command`.
    @return {str} Single-space-joined POSIX shell command line.
    @satisfies SRS-713, SRS-748, SRS-749
    """
    rendered: list[str] = []
    for token in (command, *args):
        if '"' in token or "'" in token:
            rendered.append(token)
        elif any(ch.isspace() for ch in token):
            rendered.append(f'"{token}"')
        else:
            rendered.append(token)
    return " ".join(rendered)


def _filter_tsc_ignore_config_args(cmd: str, args: Sequence[str]) -> list[str]:
    """!
    @brief Strip the recognized `tsc` `--ignoreConfig` pseudo-parameter from an arg vector.
    @details Normalizes `cmd` through `normalize_static_check_cmd_basename`; filters
      `--ignoreConfig` only when the basename equals `tsc` so it never reaches the `tsc`
      executable in either per-file or batched fallback invocations while leaving all other
      commands unchanged (SRS-654). Complexity: O(a) in argument count. Side effects: none.
    @param cmd {str} Configured checker executable name or path.
    @param args {Sequence[str]} Candidate argument vector.
    @return {list[str]} Argument list without `--ignoreConfig` for `tsc`.
    @satisfies SRS-654
    """
    if normalize_static_check_cmd_basename(cmd) != "tsc":
        return list(args)
    return [token for token in args if token != _TSC_IGNORE_CONFIG_PARAM]


def filter_crate_evidence_lines(
    evidence: str,
    excluded_dirs: Sequence[str],
    project_base: Path | None,
) -> str:
    """!
    @brief Filter captured crate-level checker output lines referencing excluded fixtures.
    @details Builds slash-normalized absolute and project-relative path-segment boundary
      matchers for every excluded fixture root and drops captured stdout+stderr lines
      matching any excluded root so fixture diagnostics never pollute crate-level reports
      (`cargo`, `dotnet`), while sibling paths sharing a string prefix (e.g.
      `tests/fixtures_live/test.rs`) are preserved (SRS-792, SRS-812). Complexity:
      O(l * r) in line and root counts. Side effects: none.
    @param evidence {str} Captured checker stdout plus stderr text.
    @param excluded_dirs {Sequence[str]} Excluded fixture roots (absolute or project-relative).
    @param project_base {Optional[Path]} Absolute project base used to resolve relative roots.
    @return {str} Filtered evidence text with trailing whitespace stripped.
    @satisfies SRS-792, SRS-812
    """
    if not evidence or not excluded_dirs:
        return evidence
    base = project_base.resolve() if project_base is not None else Path.cwd().resolve()
    patterns: list[re.Pattern[str]] = []
    seen_exprs: set[str] = set()
    for raw_root in excluded_dirs:
        cleaned = raw_root.strip()
        if not cleaned:
            continue
        root_path = Path(cleaned)
        abs_root = (
            root_path.resolve()
            if root_path.is_absolute()
            else (base / root_path).resolve()
        )
        abs_posix = abs_root.as_posix().rstrip("/")
        if abs_posix:
            abs_expr = (
                r"(?<![A-Za-z0-9_./-])"
                + re.escape(abs_posix)
                + r"(?=/|$|[^A-Za-z0-9_.-])"
            )
            if abs_expr not in seen_exprs:
                seen_exprs.add(abs_expr)
                patterns.append(re.compile(abs_expr))
        try:
            rel_posix = abs_root.relative_to(base).as_posix().strip("/")
            if rel_posix and rel_posix != ".":
                rel_expr = (
                    r"(?<![A-Za-z0-9_./-])(?:\./)?"
                    + re.escape(rel_posix)
                    + r"(?=/|$|[^A-Za-z0-9_.-])"
                )
                if rel_expr not in seen_exprs:
                    seen_exprs.add(rel_expr)
                    patterns.append(re.compile(rel_expr))
        except ValueError:
            pass
    if not patterns:
        return evidence
    kept = [
        line
        for line in evidence.split("\n")
        if not any(pat.search(line.replace("\\", "/")) for pat in patterns)
    ]
    return "\n".join(kept).rstrip()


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
    @details Single schema gate shared by configuration loading and writes (SRS-781,
      SRS-782, SRS-791). Requires a JSON object keyed by non-empty language names whose
      values are JSON objects accepting optional `"enabled"` (`"enable"`/`"disable"`) and
      optional `"checkers"` arrays of checker objects (possibly empty `[]`). Rejects
      non-object language values (including legacy JSON arrays) and legacy checker keys
      (`config-file`, `config-args`, `file-args`) with `ReqError` exit code 1. Complexity:
      O(L * C) over languages and checkers. Side effects: none.
    @param sc_config {object} Raw parsed value of the `"static-check"` configuration key.
    @return {None} Function return value.
    @throws {ReqError} With exit code 1 on any SRS-781 or SRS-782 schema violation.
    @see STATIC_CHECK_ENABLED_VALUES, _LEGACY_ENTRY_KEYS
    @satisfies SRS-781, SRS-782, SRS-791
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
        if not isinstance(value, dict):
            raise ReqError(
                f"Error: invalid static-check configuration for language '{lang}': "
                "each language must be a JSON object with 'enabled' and 'checkers' "
                "properties; the legacy array-based schema is no longer supported.",
                1,
            )
        if "enabled" in value:
            enabled = value.get("enabled")
            if enabled not in STATIC_CHECK_ENABLED_VALUES:
                raise ReqError(
                    f"Error: invalid static-check configuration for language '{lang}': "
                    f"'enabled' must be 'enable' or 'disable'; got {enabled!r}.",
                    1,
                )
        if "checkers" in value:
            checkers = value.get("checkers")
            if not isinstance(checkers, list) or not all(
                isinstance(item, dict) for item in checkers
            ):
                raise ReqError(
                    f"Error: invalid static-check configuration for language '{lang}': "
                    "'checkers' must be an array of checker objects.",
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
    @brief Resolve the effective config-file scan mode of one static-check entry.
    @details Capability requires `Command` module and a `cmd` whose lowercased basename
      belongs to `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` (`tsc`, SRS-649). Explicit boolean
      `"scan-by-config"` overrides the default; an omitted or non-boolean flag defaults to
      `True` for contract-capable commands and `False` otherwise (SRS-784). Complexity:
      O(n) in `cmd` length. Side effects: none.
    @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and
      optional `"scan-by-config"` keys.
    @return {bool} True when config-file scan mode is active; False otherwise.
    @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
    @satisfies SRS-649, SRS-784
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    basename = normalize_static_check_cmd_basename(lang_config.get("cmd"))
    if basename not in STATIC_CHECK_CONFIG_SCAN_CONTRACTS:
        return False
    stored = lang_config.get("scan-by-config")
    return stored if isinstance(stored, bool) else True


def entry_scan_by_crate(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve the effective crate-scan mode of one static-check entry.
    @details Capability requires `Command` module and a `cmd` whose lowercased basename
      belongs to `_CRATE_LEVEL_COMMANDS` (`cargo`, `dotnet`, SRS-785). Explicit boolean
      `"scan-by-crate"` overrides the default; an omitted or non-boolean flag defaults to
      `True` for capable commands and `False` otherwise (SRS-784). Complexity: O(n) in
      `cmd` length. Side effects: none.
    @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and
      optional `"scan-by-crate"` keys.
    @return {bool} True when crate-level scan mode is active; False otherwise.
    @see _CRATE_LEVEL_COMMANDS, dispatch_static_check_for_crate
    @satisfies SRS-784, SRS-785
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    basename = normalize_static_check_cmd_basename(lang_config.get("cmd"))
    if basename not in _CRATE_LEVEL_COMMANDS:
        return False
    stored = lang_config.get("scan-by-crate")
    return stored if isinstance(stored, bool) else True


def entry_config_scan_file(lang_config: Mapping[str, object]) -> str | None:
    """!
    @brief Resolve the scan-by-config target file from `config-scan-args` or contract.
    @details Inspects `"config-scan-args"` for the token immediately following `-p` or
      `--project`; when absent or non-array, falls back to the `config_file` declared by
      `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` for the lowercased basename of `cmd` (SRS-786,
      SRS-793). Complexity: O(a) in argument count. Side effects: none.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"cmd"` and
      `"config-scan-args"` keys.
    @return {Optional[str]} Target config filename, or `None` when undiscoverable.
    @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
    @satisfies SRS-786, SRS-793
    """
    scan_args = lang_config.get("config-scan-args")
    if isinstance(scan_args, (list, tuple)):
        tokens = [str(token) for token in scan_args]
        for flag in ("-p", "--project"):
            if flag in tokens:
                index = tokens.index(flag)
                if index + 1 < len(tokens):
                    candidate = tokens[index + 1].strip()
                    if candidate:
                        return candidate
    basename = normalize_static_check_cmd_basename(lang_config.get("cmd"))
    contract = STATIC_CHECK_CONFIG_SCAN_CONTRACTS.get(basename)
    if contract is not None:
        return str(contract["config_file"])
    return None


def entry_config_scan_spec(lang_config: Mapping[str, object]) -> dict | None:
    """!
    @brief Resolve the effective config-file scan specification of one static-check entry.
    @details Returns `None` when `entry_scan_by_config` is False. Otherwise resolves
      `"config-scan-args"` and `"config-fallback-args"` from entry-declared arrays when
      present or from `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` defaults when omitted (SRS-786),
      and resolves `"config-file"` via `entry_config_scan_file` (SRS-793). Complexity:
      O(a) in argument count. Side effects: none.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`,
      `"cmd"`, `"scan-by-config"`, `"config-scan-args"`, and `"config-fallback-args"` keys.
    @return {Optional[dict]} Specification dict `{"config-file": str | None,
      "config-scan-args": list[str], "config-fallback-args": list[str]}` or `None`.
    @see entry_config_scan_allows, dispatch_static_check_config_file
    @satisfies SRS-649, SRS-786, SRS-793
    """
    if not entry_scan_by_config(lang_config):
        return None
    basename = normalize_static_check_cmd_basename(lang_config.get("cmd"))
    contract = STATIC_CHECK_CONFIG_SCAN_CONTRACTS[basename]
    raw_scan_args = lang_config.get("config-scan-args")
    raw_fallback_args = lang_config.get("config-fallback-args")
    default_scan = contract["config_scan_args"]
    default_fallback = contract["config_fallback_args"]
    assert isinstance(default_scan, list) and isinstance(default_fallback, list)  # nosec B101
    scan_args = (
        [str(token) for token in raw_scan_args]
        if isinstance(raw_scan_args, (list, tuple))
        else list(default_scan)
    )
    fallback_args = (
        [str(token) for token in raw_fallback_args]
        if isinstance(raw_fallback_args, (list, tuple))
        else list(default_fallback)
    )
    config_file = entry_config_scan_file(
        {"cmd": lang_config.get("cmd"), "config-scan-args": scan_args}
    )
    return {
        "config-file": config_file,
        "config-scan-args": scan_args,
        "config-fallback-args": fallback_args,
    }


def entry_config_scan_allows(
    lang_config: Mapping[str, object], project_base: Path | None
) -> bool:
    """!
    @brief Resolve whether one config-file-scan-capable entry may dispatch its project scan.
    @details Probes regular-file existence of `<project_base>/<config-file>` where
      `<config-file>` resolves via `entry_config_scan_spec` (SRS-650, SRS-653, SRS-793).
      Complexity: O(1). Side effects: one filesystem stat.
    @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and
      optional `"scan-by-config"` / `"config-scan-args"` keys.
    @param project_base {Optional[Path]} Absolute project base directory.
    @return {bool} True when the target config file exists as a regular file under
      `project_base`; False otherwise.
    @see entry_config_scan_spec, dispatch_static_check_config_file
    @satisfies SRS-650, SRS-653, SRS-793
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
    @details Capability requires `Command` module and a `cmd` whose lowercased basename
      belongs to `STATIC_CHECK_DIR_SCAN_COMMANDS` (`cppcheck`, `eslint`, `gosec`, `ruff`,
      SRS-584). Explicit boolean `"scan-by-dir"` overrides the default; an omitted or
      non-boolean flag defaults to `True` for capable commands and `False` otherwise
      (SRS-585, SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
    @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and
      optional `"scan-by-dir"` keys.
    @return {bool} True when directory-scan mode is active; False otherwise.
    @satisfies SRS-584, SRS-585, SRS-784
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    basename = normalize_static_check_cmd_basename(lang_config.get("cmd"))
    if basename not in STATIC_CHECK_DIR_SCAN_COMMANDS:
        return False
    stored = lang_config.get("scan-by-dir")
    return stored if isinstance(stored, bool) else True


def entry_multi_path_capable(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve whether one static-check entry dispatches all scan roots in one invocation.
    @details Matches lowercased `cmd` basename against `_MULTI_PATH_COMMANDS` (`cppcheck`,
      `eslint`, `gosec`, `ruff`, SRS-702). Complexity: O(n) in `cmd` length. Side effects:
      none.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and
      `"cmd"` keys.
    @return {bool} True for every SRS-584/SRS-702 directory-scan-capable Command entry.
    @see _MULTI_PATH_COMMANDS, dispatch_static_check_for_directories
    @satisfies SRS-702, SRS-703
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return False
    return normalize_static_check_cmd_basename(lang_config.get("cmd")) in _MULTI_PATH_COMMANDS


def is_static_check_entry_available(
    lang_config: Mapping[str, object],
    project_base: Path | None = None,
) -> bool:
    """!
    @brief Probe whether one configured static-check entry's executable is available.
    @details Gates `Command` entries carrying a non-empty `cmd` through
      `_resolve_command_installation` (`PATH` plus `<prj-base>/node_modules/.bin` fallback,
      SRS-427, SRS-643). Non-Command modules and entries without `cmd` return True so
      configuration errors surface at dispatch rather than silently skipping (SRS-428,
      SRS-795). Complexity: O(1) plus PATH probe. Side effects: filesystem stat checks.
    @param lang_config {Mapping[str, object]} Static-check entry mapping.
    @param project_base {Optional[Path]} Optional project base for local bin fallback.
    @return {bool} True when available or non-Command; False when executable is missing.
    @satisfies SRS-427, SRS-428, SRS-643, SRS-795
    """
    if str(lang_config.get("module", "")).strip().lower() != "command":
        return True
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return True
    return (
        _resolve_command_installation(
            cmd.strip(), str(project_base) if project_base is not None else None
        )
        is not None
    )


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
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
    @return {StaticCheckCommand} Initialized checker; the SRS-427 pre-flight runs on execution.
    @throws ReqError If the entry module is not `Command` or the `"cmd"` key is missing.
    @details Module dispatch table: `"Command"` (case-insensitive) is the only valid module;
      every other module token raises `ReqError` exit code 1 (SRS-250). Complexity: O(1).
      Side effects: none beyond checker construction (no subprocess, no availability probe).
    @see dispatch_static_check_for_file, dispatch_static_check_for_directory,
      dispatch_static_check_config_file
    @satisfies SRS-244, SRS-250, SRS-261, SRS-815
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
        records=records,
    )


def dispatch_static_check_for_file(
    filepath: str,
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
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
    @satisfies SRS-253, SRS-256, SRS-261, SRS-645, SRS-673, SRS-785, SRS-815
    """
    params: list[str] = lang_config.get("params", [])
    if entry_scan_by_crate(lang_config):
        return dispatch_static_check_for_crate(
            lang_config,
            fail_only=fail_only,
            project_base=project_base,
            report_commands=report_commands,
            records=records,
        )
    checker = _build_command_checker(
        lang_config,
        inputs=[filepath],
        extra_args=[*params],
        target=filepath,
        fail_only=fail_only,
        project_base=project_base,
        report_commands=report_commands,
        records=records,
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
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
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
    @satisfies SRS-588, SRS-589, SRS-590, SRS-645, SRS-673, SRS-815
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
        records=records,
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
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
    @details Mirrors `dispatch_static_check_for_directory` checker construction, then
      executes exactly one `run_directories(...)` invocation carrying every root as
      consecutive command arguments (SRS-703; e.g. `ruff check src tests`),
      replacing the SRS-588 one-invocation-per-root dispatch for multi-path-capable
      entries (SRS-702). Single-root sequences are equivalent to
      `dispatch_static_check_for_directory`.
    @see entry_multi_path_capable, dispatch_static_check_for_directory, StaticCheckBase.run_directories
    @satisfies SRS-589, SRS-590, SRS-645, SRS-673, SRS-702, SRS-703, SRS-815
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
        records=records,
    )
    return checker.run_directories(dirpaths, exclude_dirs)


def dispatch_static_check_config_file(
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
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
    @satisfies SRS-650, SRS-651, SRS-652, SRS-645, SRS-673, SRS-786, SRS-815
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
        records=records,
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
    exclude_dirs: Sequence[str] = (),
    report_commands: bool = False,
    records: list[dict[str, Any]] | None = None,
) -> int:
    """!
    @brief Dispatch one crate-level static-check invocation for a Command entry.
    @details Executes exactly one `run_crate(exclude_dirs=exclude_dirs)` invocation
      composed as `<cmd> [params...]` with no input target and subprocess working directory
      anchored at `project_base` (SRS-632, SRS-785). Captured stdout+stderr lines
      referencing `exclude_dirs` are filtered before rendering (SRS-792). Complexity: O(1)
      plus external tool execution. Side effects: subprocess execution and stdout output.
    @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and
      optional `"scan-by-crate"` keys; MUST satisfy `entry_scan_by_crate`.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project base set as subprocess cwd.
    @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from crate output.
    @param report_commands {bool} When True, render SRS-673 command-report blocks.
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws {ReqError} If the entry does not satisfy `entry_scan_by_crate` or lacks `cmd`.
    @see entry_scan_by_crate, StaticCheckCommand.run_crate, filter_crate_evidence_lines
    @satisfies SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792, SRS-815
    """
    params: list[str] = lang_config.get("params", [])
    if not entry_scan_by_crate(lang_config):
        raise ReqError(
            "Error: scan-by-crate dispatch requires a Command static-check entry with "
            "effective scan-by-crate mode and a crate-level cmd (cargo, dotnet).",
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
        records=records,
    )
    return checker.run_crate(exclude_dirs=exclude_dirs)


def dispatch_static_check_fallback_files(
    file_paths: Sequence[str],
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    report_commands: bool = False,
    records: list[dict[str, Any]] | None = None,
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
    @param records {list[dict[str, Any]] | None} Optional collector receiving structured
      execution records while suppressing stdout text block rendering (SRS-815).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
      missing `"cmd"`.
    @details Executes exactly one `run_fallback_files()` invocation composed as
      `<cmd> [params...] <config-fallback-args> <files...>` executed from the project
      base, replacing one-process-per-file dispatch when the SRS-786 target
      configuration file is absent (SRS-653, SRS-654); the rendered SRS-673 scan-type
      token is `scan-by-file` (SRS-699).
    @see entry_config_scan_spec, StaticCheckCommand.run_fallback_files
    @satisfies SRS-645, SRS-653, SRS-654, SRS-673, SRS-699, SRS-815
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
        records=records,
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
        timeout: int | None = 300,
        records: list[dict[str, Any]] | None = None,
    ) -> None:
        """!
        @brief Initialize the static checker with resolved inputs, options, and output mode.
        @param inputs Raw path/pattern/directory entries from the CLI.
        @param extra_args Additional CLI arguments forwarded to the external tool (may be None).
        @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
        @param report_commands When True, render SRS-673 command-report blocks.
        @param timeout Optional per-invocation subprocess timeout in seconds (default 300).
        @param records {list[dict[str, Any]] | None} Optional structured execution record sink;
          when provided, suppresses stdout text block printing and appends execution dicts (SRS-815).
        @throws ValueError When `fail_only` and `report_commands` are both True.
        @details Resolves `inputs` immediately into `self._files` via `_resolve_files`.
          Recursive traversal is expressed via `**` glob patterns in `inputs` (e.g.,
          `src/**/*.py`); no separate recursive flag exists (SRS-240, SRS-245).
          `fail_only` and `report_commands` are mutually exclusive output modes.
        @return {None} Function return value.
        @satisfies SRS-240, SRS-244, SRS-245, SRS-673, SRS-815
        """
        if fail_only and report_commands:
            raise ValueError(
                "fail_only and report_commands are mutually exclusive output modes"
            )
        self._extra_args: list[str] = list(extra_args) if extra_args else []
        self._fail_only: bool = fail_only
        self._report_commands: bool = report_commands
        self._timeout: int | None = timeout
        self._records: list[dict[str, Any]] | None = records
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
            target_count=len(targets),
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
        self,
        cmd: Sequence[str],
        cwd: str | None,
        target: str,
        scan_type: str,
        *,
        evidence_filter: Callable[[str], str] | None = None,
        target_count: int = 0,
    ) -> int:
        """!
        @brief Execute one checker argv and render its result block per the active output mode.
        @details Runs one subprocess per invocation with `check=False`, `capture_output=True`,
          `text=True`, `cwd=cwd`, and bounded `timeout`. Only configured option tokens (not
          trailing filesystem target paths) trigger `/bin/sh -c`; when shell mode is needed by
          configured params, trailing target paths are escaped via `shlex.quote` so filenames
          containing spaces, quotes, `$`, or shell metacharacters can never inject commands or
          break quoting. When `evidence_filter` strips every line of non-empty diagnostic output
          (e.g. fixture-only crate warnings), exit status is normalized to 0.
        @param cmd {Sequence[str]} Full subprocess argument vector.
        @param cwd {Optional[str]} Subprocess working directory; None inherits process cwd.
        @param target {str} File, directory, or config-file path rendered in verbose header.
        @param scan_type {str} SRS-699 scan-type token (`scan-by-file`, `scan-by-dir`,
          `scan-by-config`, `scan-by-crate`).
        @param evidence_filter {Optional[Callable[[str], str]]} Optional transform applied
          to captured stdout+stderr before block rendering.
        @param target_count {int} Number of trailing filesystem target tokens in `cmd` to keep
          strictly data-escaped (never shell-interpreted).
        @return {int} Checker exit code; 1 when the checker executable is missing or times out.
        @satisfies SRS-244, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701, SRS-713, SRS-739, SRS-748, SRS-749, SRS-792, SRS-812
        """
        evidence: str
        split_at = len(cmd) - target_count if target_count > 0 else len(cmd)
        configured_args = list(cmd[1:split_at])
        target_args = list(cmd[split_at:])
        try:
            if _arguments_require_shell(configured_args):
                shell_line = _render_shell_command_line(cmd[0], configured_args)
                if target_args:
                    shell_line += " " + " ".join(shlex.quote(t) for t in target_args)
                result = subprocess.run(  # nosec B603
                    ["/bin/sh", "-c", shell_line],
                    check=False,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                    timeout=self._timeout,
                )
            else:
                result = subprocess.run(  # nosec B603
                    list(cmd),
                    check=False,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                    timeout=self._timeout,
                )
        except FileNotFoundError:
            raw_rc = 1
            effective_rc = 1
            normalized_fixture_only = False
            evidence = f"  checker executable not available: {cmd[0]}"
        except subprocess.TimeoutExpired:
            raw_rc = 1
            effective_rc = 1
            normalized_fixture_only = False
            evidence = f"  checker timed out after {self._timeout}s: {cmd[0]}"
        else:
            raw_rc = result.returncode
            effective_rc = raw_rc
            normalized_fixture_only = False
            raw_evidence = ((result.stdout or "") + (result.stderr or "")).rstrip()
            evidence = raw_evidence
            if evidence_filter is not None:
                evidence = evidence_filter(raw_evidence)
                if raw_rc != 0 and raw_evidence.strip() and not evidence.strip():
                    effective_rc = 0
                    normalized_fixture_only = True
        if self._records is not None:
            cmd_token = getattr(self, "_cmd", cmd[0] if cmd else "")
            self._records.append(
                {
                    "cmd": str(cmd_token),
                    "label": self.LABEL,
                    "scan_type": scan_type,
                    "argv": list(cmd),
                    "target": target,
                    "raw_exit_code": raw_rc,
                    "effective_exit_code": effective_rc,
                    "passed": effective_rc == 0,
                    "evidence": evidence,
                    "normalized_fixture_only": normalized_fixture_only,
                }
            )
        else:
            self._render_block(list(cmd), target, effective_rc, evidence, scan_type)
        return effective_rc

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
        records: list[dict[str, Any]] | None = None,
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
        @param records {list[dict[str, Any]] | None} Optional collector receiving structured
          execution records while suppressing stdout text block rendering (SRS-815).
        @return {None} Function return value.
        @throws ValueError When `fail_only` and `report_commands` are both True.
        @details Stores `cmd`, resolves and stores the project base, sets `LABEL` dynamically
          to `Command[<cmd>]`, and initializes `self._resolved_cmd` to `None`; the fallback
          binary path is filled by `is_available()` when availability resolves through the
          SRS-643 project-local fallback and consumed as subprocess `argv[0]`.
        @satisfies SRS-427, SRS-645, SRS-815
        """
        self._cmd = cmd
        self.LABEL = f"Command[{cmd}]"
        self._project_base = (
            project_base.resolve() if project_base is not None else None
        )
        self._resolved_cmd: str | None = None
        forwarded_args = (
            _filter_tsc_ignore_config_args(cmd, extra_args)
            if extra_args is not None
            else None
        )
        super().__init__(
            inputs=inputs,
            extra_args=forwarded_args,
            fail_only=fail_only,
            report_commands=report_commands,
            records=records,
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
        cwd = str(self._project_base) if self._project_base is not None else None
        return self._execute(cmd, cwd, filepath, SCAN_TYPE_PER_FILE, target_count=1)

    def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]:
        """!
        @brief Build the cmd-native exclusion tokens for one excluded fixture root.
        @details Dispatches through `_DIR_SCAN_EXCLUDE_BUILDERS` keyed by lowercased `cmd`
          basename: `cppcheck` -> `["-i", root]`, `eslint` -> `["--ignore-pattern",
          f"{root}/**"]`, `gosec` -> `["-exclude-dir", root]`, `ruff` -> `["--exclude",
          root]`; unknown basenames emit no tokens (SRS-590). Complexity: O(1). Side
          effects: none.
        @param exclude_dir {str} Project-relative or absolute fixture root path.
        @return {list[str]} Checker-native exclusion tokens.
        @satisfies SRS-584, SRS-590
        """
        builder = _DIR_SCAN_EXCLUDE_BUILDERS.get(
            normalize_static_check_cmd_basename(self._cmd)
        )
        return builder(exclude_dir) if builder is not None else []

    def _directory_command(
        self, targets: Sequence[str], exclude_args: Sequence[str]
    ) -> list[str]:
        """!
        @brief Build the external command for one recursive directory-scan invocation.
        @details Composes `[<resolved-cmd>, <extra_args>..., <exclude_args>..., <targets...>]`
          where `<resolved-cmd>` uses the SRS-643 local-bin fallback path when resolved
          there or the literal `cmd` otherwise (SRS-588, SRS-589, SRS-703). Complexity:
          O(a + t). Side effects: none.
        @param targets {Sequence[str]} Qualifying scan root paths in configured order.
        @param exclude_args {Sequence[str]} SRS-590 exclusion tokens for this `cmd`.
        @return {list[str]} Complete subprocess argument vector.
        @satisfies SRS-588, SRS-589, SRS-703
        """
        return [self._executable(), *self._extra_args, *exclude_args, *targets]

    def _directory_cwd(self, target: str) -> str | None:
        """!
        @brief Resolve the subprocess working directory for one directory-scan invocation.
        @details Returns `str(self._project_base)` when a project base is supplied so
          project-relative fixture exclusions and checker config files resolve against
          `--prj-base` regardless of caller cwd (SRS-589, SRS-590). Complexity: O(1).
          Side effects: none.
        @param target {str} First qualifying scan root path (unused).
        @return {Optional[str]} Absolute project base string, or None if unavailable.
        @satisfies SRS-589, SRS-590
        """
        del target  # Unused; working directory anchors at project_base per SRS-589.
        return str(self._project_base) if self._project_base is not None else None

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

    def run_crate(self, exclude_dirs: Sequence[str] = ()) -> int:
        """!
        @brief Execute one crate-level static-check invocation from the project base.
        @details Runs the SRS-427 availability pre-flight; composes
          `<resolved-cmd> [params...]` with no input target (SRS-632) and cwd anchored at
          `self._project_base` (SRS-785). Filters captured stdout+stderr through
          `filter_crate_evidence_lines` when `exclude_dirs` is non-empty so fixture-root
          lines are excluded (SRS-792). Complexity: O(1) plus external command execution.
          Side effects: subprocess execution and stdout emission.
        @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from evidence.
        @return {int} Exit code: 0 on pass, 1 on fail.
        @see dispatch_static_check_for_crate, filter_crate_evidence_lines
        @satisfies SRS-427, SRS-428, SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792
        """
        available, _reason = self.is_available()
        if not available:
            return 0
        cmd = [self._executable(), *self._extra_args]
        cwd = str(self._project_base) if self._project_base is not None else None
        evidence_filter = (
            (lambda text: filter_crate_evidence_lines(text, exclude_dirs, self._project_base))
            if exclude_dirs
            else None
        )
        return self._execute(
            cmd,
            cwd,
            cwd or self._cmd,
            SCAN_TYPE_CRATE,
            evidence_filter=evidence_filter,
        )

    def run_fallback_files(self) -> int:
        """!
        @brief Execute one batched per-file fallback invocation from the project base.
        @details Runs the SRS-427 availability pre-flight; composes
          `<resolved-cmd> [<params...> <config-fallback-args...>] <files...>` from
          `self._project_base` (SRS-653, SRS-654), with `--ignoreConfig` already stripped
          for basename-normalized `tsc` during initialization (SRS-654). Complexity: O(f)
          plus external command execution. Side effects: subprocess execution and stdout.
        @return {int} Exit code: 0 on pass or empty files, 1 on fail.
        @see dispatch_static_check_fallback_files, _filter_tsc_ignore_config_args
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
            return 0
        cmd = [self._executable(), *self._extra_args, *self._files]
        cwd = str(self._project_base) if self._project_base is not None else None
        return self._execute(
            cmd,
            cwd,
            self._files[0],
            SCAN_TYPE_PER_FILE,
            target_count=len(self._files),
        )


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
