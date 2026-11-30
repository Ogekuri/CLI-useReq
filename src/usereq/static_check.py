"""!
@file static_check.py
@brief Static code analysis dispatch module implementing Dummy/Pylance/Ruff/Command check classes.
@details Provides a class hierarchy for running static analysis tools against resolved file lists.
  Exposes `run_static_check(argv)` as the primary entry point for `test-static-check` called
  from cli.py. Also exposes `parse_enable_static_check`, `dispatch_static_check_for_file`,
  `dispatch_static_check_for_directory`, `dispatch_static_check_config_file`, `entry_scan_by_dir`,
  `entry_config_file_scan_spec`, `entry_config_file_scan_allows`,
  `entry_directory_scan_allows_root`, `STATIC_CHECK_LANG_CANONICAL`,
  and `STATIC_CHECK_EXT_TO_LANG` for `--enable-static-check`, `files-static-check`
  and `static-check` subcommand support, and `audit_static_check_installation` for the
  `audit` subcommand installation audit (SRS-621..SRS-628, SRS-643).
  Class hierarchy: StaticCheckBase (Dummy) -> StaticCheckPylance, StaticCheckRuff, StaticCheckCommand.
  File resolution supports: explicit file paths, glob patterns (with full `**` recursive expansion),
  and direct-children-only directory traversal. No custom `--recursive` flag; recursive traversal
  is expressed via `**` glob syntax (e.g., `src/**/*.py`).
  Directory-scan execution (`scan-by-dir`) dispatches one recursive checker invocation per
  configured root directory instead of one invocation per file (SRS-584..SRS-592).
  Config-file scan execution dispatches one project-scoped checker invocation driven by a
  project-managed configuration file (e.g. `tsc -p tsconfig.json`) with the subprocess
  working directory anchored at the project base, replacing per-file and directory dispatch
  for the same entry (SRS-649..SRS-655); when the configuration file is missing the entry
  falls back to per-file dispatch with cmd-specific fallback parameters (SRS-653, SRS-654).
  Command `cargo` entries dispatch crate-level `<cmd> [params...]` invocations with the
  subprocess working directory anchored at the input file's parent directory (per-file)
  or the scan root (scan-by-dir) instead of appending the input path (SRS-632..SRS-634).
@author useReq
@version 0.0.72
"""

from __future__ import annotations

import glob
import importlib.util
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from .cli import ReqError
from .config_schema import static_check_dir_scan_default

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
    "dummy": "Dummy",
    "pylance": "Pylance",
    "ruff": "Ruff",
    "command": "Command",
}

_DIR_SCAN_EXCLUDE_FLAGS: dict[str, tuple[str, ...]] = {
    "cppcheck": ("-i",),
    "eslint": ("--ignore-pattern",),
    "ruff": ("--exclude",),
    "pyright": ("--exclude",),
}
"""!
@brief Maps directory-scan-capable Command binaries to their exclusion flag tokens.
@details Drives the SRS-590 fixture-corpus exclusion arguments appended to directory-scan
  invocations; capability membership mirrors `STATIC_CHECK_DIR_SCAN_COMMANDS` except
  crate-level `cargo`, which receives no exclusion flags (SRS-634).
@see SRS-584, SRS-590, SRS-634
"""

#: Command binaries dispatched at crate/workspace level (no input path appended).
_CRATE_LEVEL_COMMANDS: frozenset[str] = frozenset({"cargo"})
"""!
@brief Command `cmd` binaries dispatched at crate/workspace level instead of per input path.
@details Members run `<cmd> [params...]` without appending the input file or scan-target
  path; the subprocess working directory is set to the input file's parent directory
  (per-file dispatch, SRS-632) or the scanned root directory (directory-scan dispatch,
  SRS-633), so cargo performs its native upward `Cargo.toml` discovery. Membership is
  matched on the lowercased `cmd` token.
@see SRS-632, SRS-633, SRS-634
"""

_CONFIG_FILE_SCAN_COMMANDS: dict[str, dict[str, object]] = {
    "tsc": {
        "config-file": "tsconfig.json",
        "config-args": ("-p", "tsconfig.json"),
        "file-args": (
            "--ignoreConfig",
            "--types",
            "node",
            "--module",
            "nodenext",
            "--moduleResolution",
            "nodenext",
            "--target",
            "es2022",
            "--skipLibCheck",
        ),
    },
}
"""!
@brief Maps Command `cmd` binaries to their project-managed config-file scan specification.
@details Drives the SRS-650 config-file scan dispatch priority level. Each specification
  carries: `"config-file"`, the project-managed configuration file name resolved against
  `<prj-base>` (SRS-649); `"config-args"`, the tokens appended after the stored `params`
  for the single project-scoped invocation (SRS-650, SRS-652); and `"file-args"`, the
  cmd-specific fallback parameters appended after the stored `params` on every per-file
  dispatch when the configuration file is missing (SRS-653, SRS-654). Membership is
  matched on the lowercased `cmd` token; every other `cmd` is not config-file-scan
  capable (SRS-649).
@see entry_config_file_scan_spec, entry_config_file_scan_allows,
  dispatch_static_check_config_file
@see SRS-649, SRS-650, SRS-652, SRS-653, SRS-654
"""


def entry_config_file_scan_spec(lang_config: Mapping[str, object]) -> dict | None:
    """!
    @brief Resolve the config-file scan specification of one static-check entry.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and
      `"cmd"` keys.
    @return {Optional[dict]} The `_CONFIG_FILE_SCAN_COMMANDS` specification dict when the
      entry is a Command entry whose lowercased `cmd` is config-file-scan capable;
      `None` otherwise (SRS-649).
    @details Non-Command modules and Command `cmd` tokens absent from the capability table
      resolve as not capable. Complexity: O(1). No side effects.
    @see _CONFIG_FILE_SCAN_COMMANDS, entry_config_file_scan_allows
    @satisfies SRS-649
    """
    if str(lang_config.get("module", "")).lower() != "command":
        return None
    cmd = lang_config.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    return _CONFIG_FILE_SCAN_COMMANDS.get(cmd.strip().lower())


def entry_config_file_scan_allows(
    lang_config: Mapping[str, object], project_base: Path | None
) -> bool:
    """!
    @brief Resolve whether one config-file-scan-capable entry may dispatch its project scan.
    @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and
      `"cmd"` keys.
    @param project_base {Optional[Path]} Absolute project base resolved against the stored
      configuration file name.
    @return {bool} True exactly when the entry is config-file-scan capable (SRS-649) and
      `<project_base>/<config-file>` exists as a regular file (SRS-650, SRS-653).
    @details The probe is a single existence check on the project-managed configuration
      file; it never enumerates directory content. A missing project base resolves as not
      allowed. Complexity: O(1). No side effects.
    @see entry_config_file_scan_spec, dispatch_static_check_config_file
    @satisfies SRS-650, SRS-653
    """
    spec = entry_config_file_scan_spec(lang_config)
    if spec is None or project_base is None:
        return False
    config_file = str(spec["config-file"])
    return (Path(project_base) / config_file).is_file()


def entry_scan_by_dir(lang_config: Mapping[str, object]) -> bool:
    """!
    @brief Resolve the effective directory-scan mode of one static-check entry.
    @param lang_config {Mapping[str, object]} Entry mapping with optional boolean `"scan-by-dir"`.
    @return {bool} Stored boolean when present, otherwise the SRS-584 capability default.
    @details Non-boolean stored values fall back to the capability default resolved through
      `static_check_dir_scan_default(module, cmd)`. Complexity: O(1). No side effects.
    @satisfies SRS-584, SRS-585
    """
    stored = lang_config.get("scan-by-dir")
    if isinstance(stored, bool):
        return stored
    return static_check_dir_scan_default(
        lang_config.get("module"), lang_config.get("cmd")
    )


# ---------------------------------------------------------------------------
# Configuration parsing helpers (SRS-260)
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
    @see SRS-260, SRS-250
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
    @param spec Raw SPEC string in the format `LANG=MODULE[,CMD[,PARAM...]]`.
    @return Tuple `(canonical_lang, config_dict)` where `config_dict` contains `"module"` and
      optionally `"cmd"` (Command only) and `"params"` (non-empty list only).
    @throws ReqError If `=` separator is absent, language is unknown, or module is unknown.
    @details
      Parse steps:
      1. Split on the first `=`; left side is LANG token, right side is `MODULE[,...]`.
      2. Normalize LANG via `STATIC_CHECK_LANG_CANONICAL` (case-insensitive).
      3. Parse right side as comma-separated tokens; first token is MODULE
         (case-insensitive, validated against `_CANONICAL_MODULES`).
      4. For Command: next token is `cmd` (mandatory); all subsequent tokens are `params`.
      5. For all other modules: all tokens after MODULE are `params`.
      6. `params` key is omitted when the list is empty.
      7. `cmd` key is omitted for non-Command modules.
      8. Surrounding quote delimiters (`'` or `"`) are stripped from parsed tokens.
      Note: PARAM values containing `,` must be wrapped with `'` or `"` in SPEC.
    @see SRS-260, SRS-248, SRS-249, SRS-250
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
            "Valid modules (case-insensitive): Dummy, Pylance, Ruff, Command",
            1,
        )

    module_raw = parts[0].strip()
    module_key = module_raw.lower()
    if module_key not in _CANONICAL_MODULES:
        raise ReqError(
            f"Error: unknown module '{module_raw}' in --enable-static-check. "
            "Valid modules (case-insensitive): Dummy, Pylance, Ruff, Command",
            1,
        )
    module = _CANONICAL_MODULES[module_key]
    remaining = [p.strip() for p in parts[1:]]

    config: dict = {"module": module}
    if module == "Command":
        if not remaining or not remaining[0]:
            raise ReqError(
                "Error: Command module requires a cmd argument in --enable-static-check. "
                "Format: LANG=Command,CMD[,PARAM...]",
                1,
            )
        config["cmd"] = remaining[0]
        params = [p for p in remaining[1:] if p]
        if params:
            config["params"] = params
    else:
        params = [p for p in remaining if p]
        if params:
            config["params"] = params

    return canonical_lang, config


# ---------------------------------------------------------------------------
# Per-file dispatch helper (SRS-261)
# ---------------------------------------------------------------------------

def dispatch_static_check_for_file(
    filepath: str,
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
) -> int:
    """!
    @brief Dispatch static-check for a single file based on a language config dict.
    @param filepath Absolute path of the file to analyse.
    @param lang_config Dict with keys `"module"` (str), optional `"cmd"` (str, Command only),
      optional `"params"` (list[str]).
    @param fail_only When True, suppress all stdout output for passing checks (SRS-253, SRS-256).
    @param project_base Absolute project root used for checker runtime context.
    @return Exit code: 0 on pass, 1 on fail.
    @throws ReqError If module is unknown, or Command module is missing `"cmd"`.
    @details
      Module dispatch table:
      - `"Dummy"` (case-insensitive) -> `StaticCheckBase`
      - `"Pylance"` -> `StaticCheckPylance`
      - `"Ruff"` -> `StaticCheckRuff`
      - `"Command"` -> `StaticCheckCommand` (requires `"cmd"` key)
      For a config-file-scan-capable Command `cmd` (SRS-649), the cmd-specific
      `"file-args"` fallback parameters are appended after the stored `params`
      (SRS-654); all other entries forward `params` unchanged.
      Instantiates the checker with `inputs=[filepath]`, and `fail_only`.
      For Pylance and Command, forwards `project_base` runtime context; Command uses it for
      the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` availability fallback (SRS-645).
      Delegates actual check to `checker.run()`.
    @see SRS-261, SRS-253, SRS-256, SRS-341, SRS-645, SRS-654
    """
    module = lang_config.get("module", "")
    params: list[str] = lang_config.get("params", [])
    cmd: str | None = lang_config.get("cmd")

    module_key = module.lower()
    checker: StaticCheckBase
    if module_key == "dummy":
        checker = StaticCheckBase(inputs=[filepath], extra_args=params, fail_only=fail_only)
    elif module_key == "pylance":
        checker = StaticCheckPylance(
            inputs=[filepath],
            extra_args=params,
            fail_only=fail_only,
            project_base=project_base,
        )
    elif module_key == "ruff":
        checker = StaticCheckRuff(inputs=[filepath], extra_args=params, fail_only=fail_only)
    elif module_key == "command":
        if not cmd:
            raise ReqError(
                f"Error: Command module requires 'cmd' in static-check config for '{filepath}'.",
                1,
            )
        spec = entry_config_file_scan_spec(lang_config)
        file_args: list[str] = list(spec["file-args"]) if spec else []
        checker = StaticCheckCommand(
            cmd=cmd,
            inputs=[filepath],
            extra_args=[*params, *file_args],
            fail_only=fail_only,
            project_base=project_base,
        )
    else:
        raise ReqError(
            f"Error: unknown static-check module '{module}'. "
            "Valid modules: Dummy, Pylance, Ruff, Command",
            1,
        )
    return checker.run()


def dispatch_static_check_for_directory(
    dirpath: str,
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
    exclude_dirs: Sequence[str] = (),
) -> int:
    """!
    @brief Dispatch one recursive directory-scan static check for a language config dict.
    @param dirpath {str} Absolute root directory path passed as the checker target.
    @param lang_config {dict} Entry mapping with `"module"`, optional `"cmd"`, `"params"`,
      and `"scan-by-dir"` keys.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project root forwarded to `StaticCheckPylance`.
    @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive scan
      through module-native exclusion flags (SRS-590).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If module is unknown, or Command module is missing `"cmd"`.
    @details Mirrors `dispatch_static_check_for_file` checker construction, then executes
      exactly one `run_directory(...)` invocation with the root directory as target.
      Forwards `project_base` to Command checkers for the SRS-643 availability fallback
      (SRS-645).
      Directory-scan eligibility is decided by the caller through `entry_scan_by_dir`
      (SRS-584, SRS-585, SRS-588).
    @see dispatch_static_check_for_file, entry_scan_by_dir
    @satisfies SRS-588, SRS-589, SRS-590, SRS-645
    """
    module = lang_config.get("module", "")
    params: list[str] = lang_config.get("params", [])
    cmd: str | None = lang_config.get("cmd")

    module_key = module.lower()
    checker: StaticCheckBase
    if module_key == "dummy":
        checker = StaticCheckBase(inputs=[], extra_args=params, fail_only=fail_only)
    elif module_key == "pylance":
        checker = StaticCheckPylance(
            inputs=[],
            extra_args=params,
            fail_only=fail_only,
            project_base=project_base,
        )
    elif module_key == "ruff":
        checker = StaticCheckRuff(inputs=[], extra_args=params, fail_only=fail_only)
    elif module_key == "command":
        if not cmd:
            raise ReqError(
                f"Error: Command module requires 'cmd' in static-check config for '{dirpath}'.",
                1,
            )
        checker = StaticCheckCommand(
            cmd=cmd,
            inputs=[],
            extra_args=params,
            fail_only=fail_only,
            project_base=project_base,
        )
    else:
        raise ReqError(
            f"Error: unknown static-check module '{module}'. "
            "Valid modules: Dummy, Pylance, Ruff, Command",
            1,
        )
    return checker.run_directory(dirpath, exclude_dirs)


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


def dispatch_static_check_config_file(
    lang_config: dict,
    *,
    fail_only: bool = False,
    project_base: Path | None = None,
) -> int:
    """!
    @brief Dispatch one project-scoped config-file static-check invocation for a Command entry.
    @param lang_config {dict} Entry mapping with `"module"`, optional `"cmd"`, and
      `"params"` keys; the entry MUST be config-file-scan capable per SRS-649.
    @param fail_only {bool} When True, suppress all stdout output for passing scans.
    @param project_base {Optional[Path]} Absolute project base set as the subprocess working
      directory (SRS-650) and forwarded to `StaticCheckCommand` for the SRS-643 availability
      fallback (SRS-645).
    @return {int} Exit code: 0 on pass, 1 on fail.
    @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
      missing `"cmd"`.
    @details Executes exactly one `run_config_file(...)` invocation composed as
      `<cmd> [params...] <config-args>` (SRS-650, SRS-652) with the subprocess working
      directory anchored at `project_base`. Eligibility is decided by the caller through
      `entry_config_file_scan_spec` and `entry_config_file_scan_allows` (SRS-650, SRS-653);
      when this dispatch executes, the caller MUST NOT dispatch the same entry per selected
      file or per scanned root (SRS-651).
    @see entry_config_file_scan_spec, entry_config_file_scan_allows, StaticCheckCommand.run_config_file
    @satisfies SRS-650, SRS-651, SRS-652, SRS-645
    """
    module = lang_config.get("module", "")
    params: list[str] = lang_config.get("params", [])
    cmd: str | None = lang_config.get("cmd")
    spec = entry_config_file_scan_spec(lang_config)
    if str(module).lower() != "command" or spec is None or not cmd:
        raise ReqError(
            "Error: config-file scan requires a config-file-scan-capable Command static-check entry.",
            1,
        )
    checker = StaticCheckCommand(
        cmd=cmd,
        inputs=[],
        extra_args=params,
        fail_only=fail_only,
        project_base=project_base,
    )
    config_file = str(spec["config-file"])
    config_args: list[str] = list(spec["config-args"])
    display_path = str(project_base / config_file) if project_base else config_file
    return checker.run_config_file(display_path, config_args)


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
      SRS-427 `Command` checker pre-flight; the SRS-643 fallback runs only when `prj_base` is
      accepts the candidate only when `os.path.isfile` and `os.access(..., os.X_OK)` hold.
      No subprocess executes. Complexity: O(1). Side effects: none.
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
    @details Non-mapping entries and every internally implemented module (`Dummy`,
      `Pylance`, `Ruff`, and unknown tokens) are skipped: only `Command` entries are
      audited through `_resolve_command_installation` (SRS-624, SRS-643). No checker
      subprocess executes. Complexity: O(L log L + E) over L languages and E entries.
      Side effects: none.
    @see _audit_command_entry_installation
    @satisfies SRS-623, SRS-624, SRS-626, SRS-627, SRS-643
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
# Base class
# ---------------------------------------------------------------------------

class StaticCheckBase:
    """!
    @brief Dummy static-check class; base of the static analysis class hierarchy.
    @details Iterates over resolved input files and emits a per-file header line plus `Result: OK`.
      Subclasses override `_check_file` to provide tool-specific logic.
      File resolution is delegated to `_resolve_files`.
      When `fail_only` is True, passing files produce no output (SRS-241, SRS-253, SRS-256).
    """

    #: Tool label used in the header line. Subclasses override this.
    LABEL: str = "Dummy"

    def __init__(
        self,
        inputs: Sequence[str],
        extra_args: Sequence[str] | None = None,
        *,
        fail_only: bool = False,
    ) -> None:
        """!
                @brief Initialize the static checker with resolved inputs and options.
                @param inputs Raw path/pattern/directory entries from CLI.
                @param extra_args Additional CLI arguments forwarded to the external tool (may be None).
                @param fail_only When True, suppress all stdout output for passing checks (SRS-241).
                @details Resolves `inputs` immediately into `self._files` via `_resolve_files`.
                  Recursive traversal is expressed via `**` glob patterns in `inputs` (e.g., `src/**/*.py`);
                  no separate recursive flag exists (SRS-240, SRS-245).
        @return {None} Function return value.
        """
        self._extra_args: list[str] = list(extra_args) if extra_args else []
        self._fail_only: bool = fail_only
        self._files = _resolve_files(inputs)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def is_available(self) -> tuple[bool, str]:
        """!
        @brief Probe checker availability before execution.
        @return {tuple[bool, str]} Tuple `(available, reason)`; `(True, "")` when available.
        @details Base implementation (Dummy): always available. Subclasses override to
          verify tool module or binary availability (SRS-427).
        @satisfies SRS-427
        """
        return True, ""

    def run(self) -> int:
        """!
        @brief Execute the static check for all resolved files.
        @return Exit code: 0 if all files pass (or file list is empty), 1 if any file fails.
        @details
          If the resolved file list is empty a warning is printed to stderr and 0 is returned.
          Before any file is checked the SRS-427 pre-flight availability probe runs; when the
          checker is unavailable the checker instance is skipped silently: no output in either
          `fail_only` mode, exit code 0, no exception raised, and the caller continues with the
          next configured static-check entry (SRS-428).
          For each file `_check_file` is called; the overall return code is the maximum of all
          per-file return codes (0 = all OK, 1 = at least one FAIL).
          When `fail_only` is True, trailing blank separator lines are emitted only for failing files.
        @satisfies SRS-427, SRS-428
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
            if not self._fail_only or rc != 0:
                self._emit_line("")
        return overall

    def run_directory(self, target: str, exclude_dirs: Sequence[str] = ()) -> int:
        """!
        @brief Execute one recursive directory-scan checker invocation.
        @param target {str} Absolute root directory path scanned recursively by the checker.
        @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through
          module-native flags (SRS-590).
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Runs the SRS-427 availability pre-flight; an unavailable checker is skipped
          silently with no output and exit code 0 while dispatch continues with the next
          configured entry (SRS-428). An unsupported directory command emits header,
          `Result: FAIL`, English evidence, and one trailing blank line in both fail_only
          modes, returns 1, and never raises.
          Otherwise executes `_directory_command(...)` exactly once with the root directory as
          target, resolving the subprocess working directory through `_directory_cwd(target)`
          (SRS-589, SRS-633), aggregates the subprocess exit code, and renders the
          SRS-241..SRS-244 block shape with the directory path in place of the filename
          (SRS-592); when `fail_only` is True a passing scan produces no output.
        @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592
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
        cmd = self._directory_command(target, exclude_args)
        if cmd is None:
            self._emit_line(self._header_line(target))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line(
                f"Error: static checker {self.LABEL} does not support directory scanning."
            )
            self._emit_line("")
            return 1
        try:
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                cwd=self._directory_cwd(target),
            )
        except FileNotFoundError:
            self._emit_line(self._header_line(target))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line("  checker executable not available for directory scanning")
            self._emit_line("")
            return 1
        if result.returncode == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(target))
                self._emit_line("Result: OK")
                self._emit_line("")
            return 0
        self._emit_line(self._header_line(target))
        self._emit_line("Result: FAIL")
        self._emit_line("Evidence:")
        evidence = (result.stdout or "") + (result.stderr or "")
        self._emit_line(evidence.rstrip())
        self._emit_line("")
        return 1

    def _directory_command(
        self, target: str, exclude_args: Sequence[str]
    ) -> list[str] | None:
        """!
        @brief Build the checker command for one recursive directory-scan invocation.
        @param target {str} Absolute root directory path passed as the checker target.
        @param exclude_args {Sequence[str]} SRS-590 exclusion argument tokens.
        @return {Optional[List[str]]} Full subprocess argument vector; None when the module
          does not support directory scanning.
        @details Base implementation (Dummy): directory scanning is unsupported (SRS-584).
        """
        return None

    def _directory_cwd(self, target: str) -> str | None:
        """!
        @brief Resolve the subprocess working directory for one directory-scan invocation.
        @param target {str} Absolute root directory path passed as the checker target.
        @return {Optional[str]} Working directory passed to `subprocess.run`; None inherits
          the process working directory.
        @details Base implementation (Dummy, Pylance, Ruff): always None, so directory
          commands keep the process working directory (SRS-588, SRS-589). Subclasses override
          for working-directory-targeted checkers such as Command `cargo` (SRS-633).
        @see run_directory, _directory_command
        @satisfies SRS-589, SRS-633
        """
        return None

    def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]:
        """!
        @brief Build the module-native exclusion tokens for one excluded directory.
        @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
        @return {List[str]} Exclusion flag and path tokens appended before the target.
        @details Built-in module checkers exclude through `--exclude` (SRS-590).
        """
        return ["--exclude", exclude_dir]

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

    def _check_file(self, filepath: str) -> int:
        """!
        @brief Perform the static analysis for a single file.
        @param filepath Absolute path of the file to check.
        @return 0 on pass, non-zero on failure.
        @details Base implementation (Dummy): always passes.
          When `fail_only` is False, prints the header and `Result: OK`.
          When `fail_only` is True, produces no output (SRS-241).
          Subclasses override this method to invoke external tools.
        """
        if not self._fail_only:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: OK")
        return 0

    def _emit_line(self, line: str) -> None:
        """!
                @brief Emit one markdown output line.
                @param line Line content to emit on stdout.
                @details Emits `line` followed by a newline.
        @return {None} Function return value.
        """
        print(line)


# ---------------------------------------------------------------------------
# Pylance (pyright) checker
# ---------------------------------------------------------------------------

class StaticCheckPylance(StaticCheckBase):
    """!
    @brief Pylance static-check class; runs pyright on each resolved file via `sys.executable -m pyright`.
    @details Derived from `StaticCheckBase`; overrides `_check_file` to invoke `pyright`
      via `[sys.executable, '-m', 'pyright']` subprocess using the active runtime interpreter,
      without requiring external PATH availability, and parse its exit code.
      Header label: `Pylance`.
      Evidence block is emitted on failure by concatenating stdout and stderr from pyright.
    @see StaticCheckBase
    @satisfies SRS-242, SRS-339, SRS-341
    """

    LABEL = "Pylance"

    def is_available(self) -> tuple[bool, str]:
        """!
        @brief Probe pyright module availability in the active interpreter.
        @return {tuple[bool, str]} `(False, reason)` when `importlib.util.find_spec('pyright')`
          is `None`; `(True, "")` otherwise.
        @details Availability matches the `[sys.executable, '-m', 'pyright']` dispatch exactly:
          the module must be importable by the running interpreter (SRS-427).
        @satisfies SRS-427
        """
        if importlib.util.find_spec("pyright") is None:
            return (
                False,
                f"module 'pyright' is not installed for the active interpreter '{sys.executable}'",
            )
        return True, ""

    def __init__(
        self,
        inputs: Sequence[str],
        extra_args: Sequence[str] | None = None,
        *,
        fail_only: bool = False,
        project_base: Path | None = None,
    ) -> None:
        """!
        @brief Initialize Pylance checker with runtime context.
        @param inputs Raw path/pattern/directory entries from CLI.
        @param extra_args Additional CLI arguments forwarded to pyright.
        @param fail_only When True, suppress all stdout output for passing checks.
        @param project_base Absolute project root available as runtime context.
        @return {None} Function return value.
        @details Stores runtime context for uv-first pyright invocation. No `.venv` probing is used.
        @satisfies SRS-242, SRS-339, SRS-341
        """
        super().__init__(inputs=inputs, extra_args=extra_args, fail_only=fail_only)
        self._project_base = project_base.resolve() if project_base is not None else None

    def _check_file(self, filepath: str) -> int:
        """!
        @brief Run pyright on `filepath` via `sys.executable -m pyright` and emit OK or FAIL with evidence.
        @param filepath Absolute path of the file to analyse with pyright.
        @return 0 when pyright exits 0, 1 otherwise.
        @details
          Invokes `[sys.executable, '-m', 'pyright', '--pythonpath', sys.executable,
          <filepath>, <extra_args>...]` to use the active runtime interpreter without requiring
          external PATH availability or project `.venv` detection.
          No `--extra-path` argument is passed.
          Captures combined stdout+stderr.
          When `fail_only` is False: prints header, then `Result: OK` or `Result: FAIL` with evidence.
          When `fail_only` is True: on pass produces no output; on fail emits header, FAIL, evidence (SRS-242).
        @exception ReqError Not raised; subprocess errors are surfaced as FAIL evidence.
        @satisfies SRS-242, SRS-339, SRS-341
        """
        cmd = [
            sys.executable,
            "-m",
            "pyright",
            "--pythonpath",
            sys.executable,
            filepath,
            *self._extra_args,
        ]
        try:
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line("  pyright module not available via sys.executable")
            return 1

        if result.returncode == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(filepath))
                self._emit_line("Result: OK")
            return 0
        else:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            evidence = (result.stdout or "") + (result.stderr or "")
            self._emit_line(evidence.rstrip())
            return 1

    def _directory_command(
        self, target: str, exclude_args: Sequence[str]
    ) -> list[str] | None:
        """!
        @brief Build the pyright command for one recursive directory-scan invocation.
        @param target {str} Absolute root directory path passed as the pyright target.
        @param exclude_args {Sequence[str]} SRS-590 `--exclude` tokens.
        @return {Optional[List[str]]} `[sys.executable, '-m', 'pyright', '--pythonpath',
          sys.executable, <extra_args>..., <exclude_args>..., <target>]`.
        @details Uses the active runtime interpreter without external PATH resolution or
          `.venv` discovery and passes the root directory as the final target so pyright
          performs its own recursive discovery (SRS-339, SRS-588).
        @satisfies SRS-339, SRS-588
        """
        return [
            sys.executable,
            "-m",
            "pyright",
            "--pythonpath",
            sys.executable,
            *self._extra_args,
            *exclude_args,
            target,
        ]


# ---------------------------------------------------------------------------
# Ruff checker
# ---------------------------------------------------------------------------

class StaticCheckRuff(StaticCheckBase):
    """!
    @brief Ruff static-check class; runs `ruff check` on each resolved file via `sys.executable -m ruff`.
    @details Derived from `StaticCheckBase`; overrides `_check_file` to invoke `ruff check`
      via `[sys.executable, '-m', 'ruff', 'check']` subprocess using the package-installed ruff module,
      without requiring external PATH availability, and parse its exit code.
      Header label: `Ruff`.
      Evidence block is emitted on failure by concatenating stdout and stderr from ruff.
    @see StaticCheckBase
    @satisfies SRS-243, SRS-339
    """

    LABEL = "Ruff"

    def is_available(self) -> tuple[bool, str]:
        """!
        @brief Probe ruff module availability in the active interpreter.
        @return {tuple[bool, str]} `(False, reason)` when `importlib.util.find_spec('ruff')`
          is `None`; `(True, "")` otherwise.
        @details Availability matches the `[sys.executable, '-m', 'ruff']` dispatch exactly:
          the module must be importable by the running interpreter (SRS-427).
        @satisfies SRS-427
        """
        if importlib.util.find_spec("ruff") is None:
            return (
                False,
                f"module 'ruff' is not installed for the active interpreter '{sys.executable}'",
            )
        return True, ""

    def _check_file(self, filepath: str) -> int:
        """!
        @brief Run `ruff check` on `filepath` via `sys.executable -m ruff` and emit OK or FAIL with evidence.
        @param filepath Absolute path of the file to analyse with ruff.
        @return 0 when ruff exits 0, 1 otherwise.
        @details
          Invokes `[sys.executable, '-m', 'ruff', 'check', <filepath>, <extra_args>...]` to use the
          package-installed ruff module without requiring external PATH availability.
          Captures combined stdout+stderr.
          When `fail_only` is False: prints header, then `Result: OK` or `Result: FAIL` with evidence.
          When `fail_only` is True: on pass produces no output; on fail emits header, FAIL, evidence (SRS-243).
        @exception ReqError Not raised; subprocess errors are surfaced as FAIL evidence.
        @satisfies SRS-243, SRS-339
        """
        cmd = [sys.executable, "-m", "ruff", "check", filepath] + self._extra_args
        try:
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line("  ruff module not available via sys.executable")
            return 1

        if result.returncode == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(filepath))
                self._emit_line("Result: OK")
            return 0
        else:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            evidence = (result.stdout or "") + (result.stderr or "")
            self._emit_line(evidence.rstrip())
            return 1

    def _directory_command(
        self, target: str, exclude_args: Sequence[str]
    ) -> list[str] | None:
        """!
        @brief Build the ruff command for one recursive directory-scan invocation.
        @param target {str} Absolute root directory path passed as the ruff target.
        @param exclude_args {Sequence[str]} SRS-590 `--exclude` tokens.
        @return {Optional[List[str]]} `[sys.executable, '-m', 'ruff', 'check',
          <extra_args>..., <exclude_args>..., <target>]`.
        @details Uses the package-installed ruff module without external PATH resolution
          and passes the root directory as the final target so ruff performs its own
          recursive discovery (SRS-339, SRS-588).
        @satisfies SRS-339, SRS-588
        """
        return [
            sys.executable,
            "-m",
            "ruff",
            "check",
            *self._extra_args,
            *exclude_args,
            target,
        ]


# ---------------------------------------------------------------------------
# Arbitrary external command checker
# ---------------------------------------------------------------------------

class StaticCheckCommand(StaticCheckBase):
    """!
    @brief Command static-check class; runs an arbitrary external command on each resolved file.
    @details Derived from `StaticCheckBase`; overrides `_check_file` to invoke the user-supplied
      `cmd` as a subprocess.
      Header label: `Command[<cmd>]`.
      `cmd` availability is resolved by the SRS-427 pre-flight through
      `_resolve_command_installation`: `shutil.which(cmd)` on `PATH` first, then the SRS-643
      `<prj-base>/node_modules/.bin/<cmd>` executable-regular-file fallback when a project base
      is supplied. PATH-resolved commands keep the literal `<cmd>` subprocess `argv[0]` form
      (SRS-244); fallback-resolved commands execute the resolved binary path (SRS-645).
      An unavailable `cmd` skips this checker silently with no output and no failure
      contribution while dispatch continues with the next configured entry (SRS-428); the
      constructor does not raise.
      Config-file scan execution runs through `run_config_file`, which dispatches one
      project-scoped invocation from a project-managed configuration file (SRS-650, SRS-652).
    @see StaticCheckBase
    @satisfies SRS-427, SRS-428, SRS-650, SRS-652
    """

    def __init__(
        self,
        cmd: str,
        inputs: Sequence[str],
        extra_args: Sequence[str] | None = None,
        *,
        fail_only: bool = False,
        project_base: Path | None = None,
    ) -> None:
        """!
        @brief Initialize the command checker with optional project-local resolution context.
        @param cmd {str} External command name (availability resolved by the SRS-427 pre-flight).
        @param inputs {Sequence[str]} Raw path/pattern/directory entries from CLI.
        @param extra_args {Optional[Sequence[str]]} Additional CLI arguments forwarded to the
          external command.
        @param fail_only {bool} When True, suppress all stdout output for passing checks (SRS-244).
        @param project_base {Optional[Path]} Project base enabling the SRS-643
          `<prj-base>/node_modules/.bin/<cmd>` availability fallback.
        @return {None} Function return value.
        @details Stores `cmd`, resolves and stores the project base, sets `LABEL` dynamically
          to `Command[<cmd>]`, and initializes `self._resolved_cmd` to `None`; the fallback
          binary path is filled by `is_available()` when availability resolves through the
          SRS-643 project-local fallback and consumed as subprocess `argv[0]`.
        @satisfies SRS-427, SRS-645
        """
        self._cmd = cmd
        self.LABEL = f"Command[{cmd}]"
        self._project_base = project_base.resolve() if project_base is not None else None
        self._resolved_cmd: str | None = None
        super().__init__(inputs=inputs, extra_args=extra_args, fail_only=fail_only)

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
          On failure `run()`/`run_directory()` skip this checker silently (SRS-427, SRS-428).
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

    def _check_file(self, filepath: str) -> int:
        """!
        @brief Run the external command on `filepath` and emit OK or FAIL with evidence.
        @param filepath Absolute path of the file to analyse.
        @return 0 when the command exits 0, 1 otherwise.
        @details
          Classic commands invoke `<cmd> [extra_args...] <filepath>`.
          Crate-level commands (SRS-632, `_CRATE_LEVEL_COMMANDS`) invoke
          `<cmd> [extra_args...]` without the filepath, executing with the subprocess working
          directory set to the input file's parent directory.
          Executes `self._resolved_cmd` as `argv[0]` when availability resolved through the
          SRS-643 project-local fallback, keeping the literal `cmd` `argv[0]` form otherwise
          (SRS-645, SRS-244).
          Captures combined stdout+stderr.
          When `fail_only` is False: prints header, then `Result: OK` or `Result: FAIL` with evidence.
          When `fail_only` is True: on pass produces no output; on fail emits header, FAIL, evidence (SRS-244).
        @satisfies SRS-244, SRS-253, SRS-256, SRS-632
        """
        executable = self._resolved_cmd or self._cmd
        if self._cmd.strip().lower() in _CRATE_LEVEL_COMMANDS:
            cwd: str | None = str(Path(filepath).parent)
            cmd = [executable] + self._extra_args
        else:
            cwd = None
            cmd = [executable] + self._extra_args + [filepath]
        try:
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                cwd=cwd,
            )
        except FileNotFoundError:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line(f"  command '{self._cmd}' not found on PATH")
            return 1

        if result.returncode == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(filepath))
                self._emit_line("Result: OK")
            return 0
        else:
            self._emit_line(self._header_line(filepath))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            evidence = (result.stdout or "") + (result.stderr or "")
            self._emit_line(evidence.rstrip())
            return 1

    def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]:
        """!
        @brief Build the cmd-native exclusion tokens for one excluded directory.
        @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
        @return {List[str]} Exclusion flag and path tokens; empty for unknown `cmd` binaries.
        @details Flags: `cppcheck` -> `-i`, `eslint` -> `--ignore-pattern`,
          `ruff`/`pyright` -> `--exclude` (SRS-590).
        """
        flag = _DIR_SCAN_EXCLUDE_FLAGS.get(self._cmd.strip().lower())
        return [*flag, exclude_dir] if flag else []

    def _directory_command(
        self, target: str, exclude_args: Sequence[str]
    ) -> list[str] | None:
        """!
        @brief Build the external command for one recursive directory-scan invocation.
        @param target {str} Absolute root directory path passed as the command target.
        @param exclude_args {Sequence[str]} SRS-590 exclusion tokens for this `cmd`.
        @return {Optional[List[str]]} `[<resolved-cmd>, <extra_args>..., <exclude_args>...,
          <target>]`; `[<resolved-cmd>, <extra_args>...]` for crate-level commands (SRS-633).
          `<resolved-cmd>` is `self._resolved_cmd` (SRS-643 fallback binary path) when set,
          falling back to `cmd` (SRS-645, SRS-244).
        @details Execution order keeps the per-file form `<cmd> [params...] <target>` with the
          root directory replacing the filename (SRS-588). Crate-level commands omit both the
          exclusion tokens (SRS-634) and the target path; targeting happens through the
          subprocess working directory resolved by `_directory_cwd` (SRS-633).
        @satisfies SRS-588, SRS-633, SRS-634
        """
        executable = self._resolved_cmd or self._cmd
        if self._cmd.strip().lower() in _CRATE_LEVEL_COMMANDS:
            return [executable, *self._extra_args]
        return [executable, *self._extra_args, *exclude_args, target]

    def _directory_cwd(self, target: str) -> str | None:
        """!
        @brief Resolve the subprocess working directory for one Command directory-scan invocation.
        @param target {str} Absolute root directory path passed as the checker target.
        @return {Optional[str]} The scan target root for crate-level commands (`cargo`); None
          for all other commands.
        @details Crate-level commands target the crate through the working directory so cargo
          performs its native upward `Cargo.toml` discovery from the scanned root (SRS-633);
          the target root is not appended to the command vector and no exclusion flags are
          emitted (SRS-634).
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
          the result block header in place of the filename (SRS-652).
        @param config_args {Sequence[str]} Configuration-file syntax tokens appended after the
          stored `params`, e.g. `['-p', 'tsconfig.json']` for `tsc` (SRS-652).
        @return {int} Exit code: 0 on pass, 1 on fail.
        @details Runs the SRS-427 availability pre-flight; an unavailable checker is skipped
          silently with no output and exit code 0 while dispatch continues with the next
          configured entry (SRS-428). Composes
          `<resolved-cmd> [params...] [config_args...]` (SRS-650, SRS-652), resolving
          `argv[0]` through the SRS-643 project-local fallback when availability resolved
          there (SRS-645), and executes it once with the subprocess working directory set to
          the stored project base (SRS-650). Renders the SRS-241..SRS-244 block shape with
          `config_path` in place of the filename; when `fail_only` is True a passing scan
          produces no output.
        @see dispatch_static_check_config_file
        @satisfies SRS-427, SRS-428, SRS-645, SRS-650, SRS-652
        """
        available, _reason = self.is_available()
        if not available:
            # SRS-428: a configured-but-unavailable checker is skipped silently; it emits no
            # output, contributes no failure, and dispatch continues with the next configured
            # static-check entry.
            return 0
        executable = self._resolved_cmd or self._cmd
        cmd = [executable, *self._extra_args, *config_args]
        cwd = str(self._project_base) if self._project_base is not None else None
        try:
            result = subprocess.run(
                cmd, check=False, capture_output=True, text=True, cwd=cwd
            )
        except FileNotFoundError:
            self._emit_line(self._header_line(config_path))
            self._emit_line("Result: FAIL")
            self._emit_line("Evidence:")
            self._emit_line(f"  command '{self._cmd}' not found on PATH")
            self._emit_line("")
            return 1
        if result.returncode == 0:
            if not self._fail_only:
                self._emit_line(self._header_line(config_path))
                self._emit_line("Result: OK")
                self._emit_line("")
            return 0
        self._emit_line(self._header_line(config_path))
        self._emit_line("Result: FAIL")
        self._emit_line("Evidence:")
        evidence = (result.stdout or "") + (result.stderr or "")
        self._emit_line(evidence.rstrip())
        self._emit_line("")
        return 1


# ---------------------------------------------------------------------------
# CLI dispatcher
# ---------------------------------------------------------------------------

def run_static_check(argv: Sequence[str]) -> int:
    """!
    @brief Parse `test-static-check` sub-argv and dispatch to the appropriate checker class.
    @param argv Remaining argument tokens after `test-static-check` (i.e. [subcommand, ...]).
    @return Process exit code from the selected checker's `run()` method.
    @throws ReqError If subcommand is missing, unknown, or `command` subcommand is missing `cmd`.
    @details
      Expected argument format:
      - `dummy [FILES...]`
      - `pylance [FILES...]`
      - `ruff [FILES...]`
      - `command <cmd> [FILES...]`

      No custom `--recursive` flag is parsed; recursive traversal is expressed via `**` glob
      patterns in `[FILES]` (e.g., `src/**/*.py`).
      For `command`, the first token after `command` is treated as `<cmd>`.
      All remaining tokens (after subcommand and optional cmd) are treated as FILES.

      Dispatches to:
      - `dummy`   -> `StaticCheckBase`
      - `pylance` -> `StaticCheckPylance`
      - `ruff`    -> `StaticCheckRuff`
      - `command` -> `StaticCheckCommand`
    """
    tokens = list(argv)
    if not tokens:
        raise ReqError(
            "Error: test-static-check requires a subcommand: dummy, pylance, ruff, command.",
            1,
        )

    subcommand = tokens.pop(0)
    remaining = tokens

    if subcommand == "dummy":
        checker: StaticCheckBase = StaticCheckBase(
            inputs=remaining,
        )
    elif subcommand == "pylance":
        checker = StaticCheckPylance(
            inputs=remaining,
        )
    elif subcommand == "ruff":
        checker = StaticCheckRuff(
            inputs=remaining,
        )
    elif subcommand == "command":
        if not remaining:
            raise ReqError(
                "Error: test-static-check command requires a <cmd> argument.", 1
            )
        cmd = remaining[0]
        remaining = remaining[1:]
        checker = StaticCheckCommand(
            cmd=cmd,
            inputs=remaining,
        )
    else:
        raise ReqError(
            f"Error: unknown test-static-check subcommand '{subcommand}'. "
            "Valid subcommands: dummy, pylance, ruff, command.",
            1,
        )

    return checker.run()
