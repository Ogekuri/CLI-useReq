"""!
@file config_schema.py
@brief Canonical configuration schema for the user-global and project-local useReq configuration files.
@details Single source of truth for the persisted configuration parameter set: section and
parameter tokens, node kinds, defaults, constraints, canonical paths, and storage scope. The
path resolver, typed value parser, tree renderer, and help generator of `usereq.config_cli`
consume this schema, so `--print`, `--info`, `--get`, `--set`, and `--unset` never maintain
duplicated parameter lists (SRS-521, SRS-542, SRS-774). Storage scopes: `providers` and
`auto-install` are global-scoped and persist in `~/.config/cli-usereq/config.json`;
`static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, and
`pre_release_check` are project-scoped and persist in `<prj-base>/.usereq.conf`, saving
missing defaults on explicit write while preserving unknown third-party keys
(SRS-288, SRS-769, SRS-770, SRS-789, SRS-798, SRS-838, SRS-839, SRS-840). Project directories are hardcoded to
`DOCS_DIR = "usereq/docs"`, `TESTS_DIR = "tests"`, and `SRC_DIR = "src"`; removed keys
(`docs-dir`, `tests-dir`, `src-dir`) are rejected fail-closed (SRS-359, SRS-361, SRS-362,
SRS-788).
The default `static-check` map is not declared in code:
it is loaded once at application bootstrap from the packaged resource
`static-check-default-config.json` beside this module (SRS-728, SRS-729).
@author useReq
@version 0.75.3
"""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KIND_SECTION = "section"
"""! @brief Schema node kind for a named configuration section (SRS-523)."""

KIND_STRING = "string"
"""! @brief Schema node kind for a plain text value (SRS-521)."""

KIND_BOOLEAN = "boolean"
"""! @brief Schema node kind for a JSON boolean value (SRS-521)."""

KIND_ARRAY = "array"
"""! @brief Schema node kind for an ordered list value (SRS-533, SRS-534)."""

KIND_MAP = "map"
"""! @brief Schema node kind for a dynamic string-keyed dictionary value (SRS-521)."""

KIND_DICTIONARY = "dictionary"
"""! @brief Schema node kind for a fixed-field dictionary value (SRS-540)."""

SCOPE_GLOBAL = "global"
"""! @brief Storage scope of parameters persisted in `~/.config/cli-usereq/config.json` (SRS-774)."""

SCOPE_PROJECT = "project"
"""! @brief Storage scope of parameters persisted in `<prj-base>/.usereq.conf` (SRS-774)."""

PROJECT_CONFIG_FILENAME = ".usereq.conf"
"""! @brief Project-local configuration filename resolved directly under `--prj-base` (SRS-768)."""

NO_DEFAULT: Any = object()
"""! @brief Sentinel marking a schema node without a declared default value (SRS-536)."""

DOCS_DIR = "usereq/docs"
"""! @brief Hardcoded project-relative documentation directory (SRS-359)."""

TESTS_DIR = "tests"
"""! @brief Hardcoded project-relative unit-test directory (SRS-361)."""

SRC_DIR = "src"
"""! @brief Hardcoded single project-relative source directory (SRS-362)."""

REMOVED_PROJECT_CONFIG_KEYS: tuple[str, ...] = ("docs-dir", "tests-dir", "src-dir")
"""! @brief Removed project configuration keys rejected fail-closed in `.usereq.conf` and CLI (SRS-788)."""

DEFAULT_AUTO_INSTALL = True
"""! @brief Default auto-install state when the configuration stores no entry (SRS-420)."""

DEFAULT_MASTER_BRANCH = "master"
"""! @brief Default primary release branch name persisted in `.usereq.conf` (SRS-839)."""

DEFAULT_DEVELOP_BRANCH = "develop"
"""! @brief Default integration branch name persisted in `.usereq.conf` (SRS-839)."""

DEFAULT_WORK_BRANCH = "work"
"""! @brief Default working branch name persisted in `.usereq.conf` (SRS-839)."""

DEFAULT_BUILD_SCRIPT = ""
"""! @brief Default release build command persisted in `.usereq.conf`; empty skips the step (SRS-839)."""

DEFAULT_PRE_RELEASE_CHECK = ""
"""! @brief Default pre-release check command persisted in `.usereq.conf`; empty skips the step (SRS-839)."""

DEFAULT_VER_RULES: tuple[dict[str, str], ...] = (
    {"pattern": "README.md", "regex": r"\s*\((\d+\.\d+\.\d+)\)\n"},
    {
        "pattern": "src/**/*.py",
        "regex": r'__version__\s*=\s*["\']?(\d+\.\d+\.\d+)["\']?',
    },
    {"pattern": "pyproject.toml", "regex": r'\bversion\s*=\s*"(\d+\.\d+\.\d+)"'},
)
"""! @brief Default GAlias/PI-useReq-interoperable `ver_rules` entries persisted in `.usereq.conf` (SRS-838, SRS-839)."""


def default_ver_rules() -> list[dict[str, str]]:
    """!
    @brief Build a fresh copy of the default `ver_rules` array.
    @details Deep-copies `DEFAULT_VER_RULES` so callers never mutate module constants.
      Complexity: O(R) over default rules. Side effects: none.
    @return {list[dict[str, str]]} Fresh list of default `{pattern, regex}` rule objects.
    @satisfies SRS-838, SRS-839
    """
    return [dict(rule) for rule in DEFAULT_VER_RULES]


def find_removed_project_config_keys(payload: Mapping[str, Any]) -> list[str]:
    """!
    @brief Return any removed directory keys present in a `.usereq.conf` payload.
    @param payload {Mapping[str, Any]} Parsed JSON object from `<prj-base>/.usereq.conf`.
    @return {list[str]} Ordered list of removed keys found in `payload`.
    @satisfies SRS-359, SRS-361, SRS-362, SRS-788
    """
    return [key for key in REMOVED_PROJECT_CONFIG_KEYS if key in payload]


def format_removed_project_config_keys_error(
    keys: Sequence[str], config_path: Path | str | None = None
) -> str:
    """!
    @brief Build the canonical fail-closed error message for removed `.usereq.conf` directory keys.
    @param keys {Sequence[str]} Removed configuration keys detected.
    @param config_path {Path | str | None} Optional path to the offending `.usereq.conf`.
    @return {str} Explicit English error message naming hardcoded directory paths.
    @satisfies SRS-359, SRS-361, SRS-362, SRS-788
    """
    found = ", ".join(f"'{key}'" for key in keys)
    target = f" '{config_path}'" if config_path is not None else ""
    return (
        f"Error: removed project configuration key(s) {found} are not allowed in "
        f".usereq.conf{target}; project directories are hardcoded to "
        f"docs='{DOCS_DIR}', tests='{TESTS_DIR}', and src='{SRC_DIR}'. "
        "Remove these keys from .usereq.conf."
    )


def format_removed_project_config_key_path_error(token: str, path: str) -> str:
    """!
    @brief Build the canonical fail-closed error message for removed directory keys in CLI config paths.
    @param token {str} Removed key token (`docs-dir`, `tests-dir`, or `src-dir`).
    @param path {str} Full canonical CLI path supplied by the user.
    @return {str} Explicit English error message naming hardcoded directory paths.
    @satisfies SRS-359, SRS-361, SRS-362, SRS-788
    """
    return (
        f"Error: removed project configuration key '{token}' is not allowed in "
        f"path '{path}'; project directories are hardcoded to "
        f"docs='{DOCS_DIR}', tests='{TESTS_DIR}', and src='{SRC_DIR}'."
    )

VALID_PROVIDER_NAMES = (
    "antigravity",
    "claude",
    "codex",
    "copilot",
    "mistral-vibe",
    "openclaw",
    "opencode",
    "pi",
)
"""! @brief Canonical provider CLI names accepted by the providers schema entry (SRS-275, SRS-364)."""

PROVIDER_MEANINGS: dict[str, str] = {
    "antigravity": "Antigravity provider skills root.",
    "claude": "Claude Code provider skills root.",
    "codex": "Codex provider skills root.",
    "copilot": "GitHub Copilot provider skills root.",
    "mistral-vibe": "Mistral Vibe provider skills root.",
    "openclaw": "OpenClaw provider skills root.",
    "opencode": "OpenCode provider skills root.",
    "pi": "Pi provider skills root.",
}
"""! @brief Short English meaning rendered by the providers `Allowed Values` table (SRS-538)."""

STATIC_CHECK_LANGUAGES = (
    "Python",
    "C",
    "C++",
    "C#",
    "Rust",
    "JavaScript",
    "TypeScript",
    "Java",
    "Go",
    "Ruby",
    "PHP",
    "Swift",
    "Kotlin",
    "Scala",
    "Lua",
    "Shell",
    "Perl",
    "Haskell",
    "Zig",
    "Elixir",
    "Verilog",
    "SystemVerilog",
    "VHDL",
)
"""! @brief Canonical static-check language keys usable as `static-check` map keys (SRS-249, SRS-540, SRS-852).
@satisfies SRS-249, SRS-540, SRS-852
"""

STATIC_CHECK_MODULES = ("Command",)
"""! @brief Canonical static-check module names accepted by the entry schema; `Command` is the only module (SRS-244, SRS-250)."""

STATIC_CHECK_DIR_SCAN_COMMANDS: frozenset[str] = frozenset(
    {"cppcheck", "eslint", "gosec", "ruff"}
)
"""!
@brief Command `cmd` basenames supporting recursive directory-scan execution (SRS-584).
@details Members expose native fixture-exclusion CLI flags (`cppcheck -i`,
  `eslint --ignore-pattern`, `gosec -exclude-dir`, `ruff --exclude`); crate-level
  commands (`cargo`, `dotnet`) use `scan-by-crate` and `pyright` has no exclusion flag.
@satisfies SRS-584, SRS-590, SRS-702
"""

STATIC_CHECK_CRATE_SCAN_COMMANDS: frozenset[str] = frozenset({"cargo", "dotnet"})
"""!
@brief Command `cmd` basenames supporting crate/project-unit execution (SRS-785).
@details Members execute once per run from `--prj-base` without path targets.
@satisfies SRS-632, SRS-785
"""

STATIC_CHECK_CONFIG_SCAN_COMMANDS: frozenset[str] = frozenset({"tsc"})
"""!
@brief Command `cmd` basenames with a project config-file scan contract (SRS-649, SRS-786).
@details Members resolve omitted `scan-by-config` to `True` and supply contract default
  arguments when `config-scan-args`/`config-fallback-args` are omitted.
@satisfies SRS-649, SRS-786
"""


def normalize_relative_dir(value: str) -> str:
    """!
    @brief Normalize a project-relative directory string into trailing-slash-free POSIX form.
    @details Trims whitespace, rewrites backslashes to `/`, strips leading `./` segments,
      collapses consecutive `/`, and strips trailing `/` while preserving root `/` and `.`.
      Complexity: O(n) in path length. Side effects: none.
    @param value {str} Raw relative directory string.
    @return {str} Normalized trailing-slash-free POSIX relative directory string.
    @satisfies SRS-788
    """
    normalized = value.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    while "//" in normalized:
        normalized = normalized.replace("//", "/")
    if normalized in ("", ".", "/"):
        return normalized
    return normalized.rstrip("/")


def normalize_static_check_cmd_basename(cmd: Any) -> str:
    """!
    @brief Normalize a static-check Command `cmd` value to its lowercased executable basename.
    @details Rewrites backslashes to `/`, extracts the final path segment, and lowercases
      it so bare names and explicit paths compare identically. Complexity: O(n) in command
      length. Side effects: none.
    @param cmd {Any} Candidate Command executable name or path.
    @return {str} Lowercased executable basename, or empty string for non-string/blank input.
    @satisfies SRS-584, SRS-649, SRS-785
    """
    if not isinstance(cmd, str):
        return ""
    cleaned = cmd.strip().replace("\\", "/")
    if not cleaned:
        return ""
    return cleaned.rsplit("/", 1)[-1].lower()


def static_check_dir_scan_default(module: Any, cmd: Any = None) -> bool:
    """!
    @brief Resolve the default directory-scan mode of one static-check entry.
    @details Capability table: a `Command` entry is capable exactly when the lowercased
      basename of `cmd` is `cppcheck`, `eslint`, `gosec`, or `ruff`; every other module
      token and non-string tokens are never capable (SRS-584). Complexity: O(n) in `cmd`
      length. Side effects: none.
    @param module {Any} Raw module token; matched case-insensitively against `Command`.
    @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched
      against `STATIC_CHECK_DIR_SCAN_COMMANDS`.
    @return {bool} True exactly for SRS-584 directory-scan-capable entries, False otherwise.
    @satisfies SRS-584, SRS-585, SRS-784
    """
    if not isinstance(module, str) or module.strip().lower() != "command":
        return False
    return normalize_static_check_cmd_basename(cmd) in STATIC_CHECK_DIR_SCAN_COMMANDS


def static_check_crate_scan_default(module: Any, cmd: Any = None) -> bool:
    """!
    @brief Resolve the default crate-scan mode of one static-check entry.
    @details Capability table: a `Command` entry is capable exactly when the lowercased
      basename of `cmd` is `cargo` or `dotnet`. Complexity: O(n) in `cmd` length. Side
      effects: none.
    @param module {Any} Raw module token; matched case-insensitively against `Command`.
    @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched
      against `STATIC_CHECK_CRATE_SCAN_COMMANDS`.
    @return {bool} True exactly for SRS-785 crate-scan-capable entries, False otherwise.
    @satisfies SRS-784, SRS-785
    """
    if not isinstance(module, str) or module.strip().lower() != "command":
        return False
    return normalize_static_check_cmd_basename(cmd) in STATIC_CHECK_CRATE_SCAN_COMMANDS


def static_check_config_scan_default(module: Any, cmd: Any = None) -> bool:
    """!
    @brief Resolve the default config-file-scan mode of one static-check entry.
    @details Capability table: a `Command` entry is capable exactly when the lowercased
      basename of `cmd` belongs to `STATIC_CHECK_CONFIG_SCAN_COMMANDS` (`tsc`). Complexity:
      O(n) in `cmd` length. Side effects: none.
    @param module {Any} Raw module token; matched case-insensitively against `Command`.
    @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched
      against `STATIC_CHECK_CONFIG_SCAN_COMMANDS`.
    @return {bool} True exactly for SRS-649 config-scan-capable entries, False otherwise.
    @satisfies SRS-649, SRS-784
    """
    if not isinstance(module, str) or module.strip().lower() != "command":
        return False
    return normalize_static_check_cmd_basename(cmd) in STATIC_CHECK_CONFIG_SCAN_COMMANDS

DEFAULT_STATIC_CHECK_CONFIG_FILENAME = "static-check-default-config.json"
"""!
@brief File name of the packaged JSON resource holding the default static-check configuration.
@details Distributed under `src/usereq/resources/` and shipped as package data (SRS-272,
  SRS-274). `load_default_static_check_config` resolves the file lexically beside this
  module and parses it once at application bootstrap to initialize `DEFAULT_STATIC_CHECK`
  (SRS-728, SRS-729).
@satisfies SRS-728, SRS-729
"""


def load_default_static_check_config(
    config_path: Path | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """!
    @brief Load the default static-check configuration from the packaged JSON resource.
    @details Resolves `<package-dir>/resources/static-check-default-config.json`, parses the
      UTF-8 payload with `json.loads`, and enforces the SRS-730 structure contract: a
      top-level JSON object holding a canonical `"languages"` array equal to the canonical
      language inventory and a `"checkers"` object whose keys are canonical language names
      (SRS-249) and whose values are non-empty arrays of checker objects. Invoked exactly
      once at module import (application bootstrap) to initialize `DEFAULT_STATIC_CHECK`
      from the `"checkers"` section; retains no cache or module state beyond the returned
      mapping. Complexity: O(K * E) over K language keys and E total entries. Side effects:
      none (read-only file access).
    @param config_path {Optional[Path]} Explicit resource-file override used by unit tests
      to isolate the filesystem; `None` resolves the packaged
      `resources/static-check-default-config.json` beside this module (bootstrap path).
    @return {dict[str, list[dict[str, Any]]]} Default static-check configuration mapping
      each canonical language name to its ordered list of `Command` checker objects,
      deep-copied from the resource payload `"checkers"` section.
    @exception {RuntimeError} English diagnostic when the resource file is missing or
      unreadable, contains invalid JSON, omits or deviates the `"languages"` array from
      the canonical language inventory, uses a `"checkers"` key outside
      `STATIC_CHECK_LANGUAGES`, or maps a language to a value that is not a non-empty
      array of checker objects (SRS-730).
    @exception {TypeError} English diagnostic when the parsed payload is not a JSON object
      (SRS-730).
    @satisfies SRS-728, SRS-729, SRS-730
    """
    if config_path is None:
        config_path = (
            Path(__file__).resolve().parent
            / "resources"
            / DEFAULT_STATIC_CHECK_CONFIG_FILENAME
        )
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise RuntimeError(
            f"Error: cannot read static-check default configuration file "
            f"{config_path}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Error: invalid JSON in static-check default configuration file "
            f"{config_path}: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise TypeError(
            f"Error: static-check default configuration file {config_path} must contain "
            "a JSON object with 'languages' and 'checkers' sections"
        )
    languages = payload.get("languages")
    if (
        not isinstance(languages, list)
        or len(set(languages)) != len(languages)
        or sorted(languages) != sorted(STATIC_CHECK_LANGUAGES)
    ):
        raise RuntimeError(
            f"Error: static-check default configuration file {config_path} must declare "
            "a 'languages' array holding exactly the canonical static-check language "
            "names"
        )
    checkers = payload.get("checkers")
    if not isinstance(checkers, dict):
        raise TypeError(
            f"Error: static-check default configuration file {config_path} must contain "
            "a 'checkers' object keyed by canonical language name"
        )
    for language, entries in checkers.items():
        if not isinstance(language, str) or language not in STATIC_CHECK_LANGUAGES:
            raise RuntimeError(
                f"Error: static-check default configuration file {config_path} uses "
                f"non-canonical static-check language key {language!r}"
            )
        if (
            not isinstance(entries, list)
            or not entries
            or not all(isinstance(entry, dict) for entry in entries)
        ):
            raise RuntimeError(
                f"Error: static-check default configuration file {config_path} must map "
                f"static-check language {language!r} to a non-empty array of checker "
                "objects"
            )
    return copy.deepcopy(checkers)


DEFAULT_STATIC_CHECK: dict[str, list[dict[str, Any]]] = load_default_static_check_config()
"""!
@brief Default static-check checker arrays loaded at bootstrap from the packaged
`static-check-default-config.json` resource (SRS-728, SRS-729).
@details Seeds the effective per-language `static-check` overlay merged with project-local
overrides stored in `<prj-base>/.usereq.conf` (SRS-424). Every default entry is a
`Command` entry resolved on the user `PATH` (SRS-244, SRS-338, SRS-675).
@satisfies SRS-424, SRS-728, SRS-729, SRS-730
"""


def default_static_check_map() -> dict[str, dict[str, Any]]:
    """!
    @brief Build a fresh copy of the packaged default per-language static-check mapping.
    @details Wraps every canonical language in `DEFAULT_STATIC_CHECK` into its SRS-781
      enabled object (`{"enabled": "enable", "checkers": [...]}`) using deep copies so
      callers never mutate module bootstrap data. Complexity: O(L * E) over L languages and
      E total entries. Side effects: none.
    @return {dict[str, dict[str, Any]]} Fresh per-language default static-check map.
    @satisfies SRS-424, SRS-770, SRS-781
    """
    return {
        lang: {"enabled": "enable", "checkers": copy.deepcopy(entries)}
        for lang, entries in DEFAULT_STATIC_CHECK.items()
    }


@dataclass(frozen=True)
class SchemaNode:
    """!
    @brief Typed schema node describing one configuration token or collection element.
    @details Nodes form an ordered tree rooted at `CONFIG_SECTION`. A node carries the exact
    canonical token, the node kind, a concise English description, the textual type label and
    constraints used by `--info`, the typed default (or `NO_DEFAULT`), enumeration metadata,
    and the child collection definitions used by validation and rendering
    (SRS-521, SRS-522, SRS-538). Top-level parameters carry the storage scope selecting
    their persisted file (SRS-774).
    """

    token: str
    kind: str
    description: str
    type_label: str = "String"
    constraints: str = ""
    default: Any = NO_DEFAULT
    non_empty: bool = False
    strip: bool = False
    optional: bool = False
    enum: tuple[str, ...] | None = None
    enum_meanings: dict[str, str] | None = None
    example: str | None = None
    key_enum: tuple[str, ...] | None = None
    item: SchemaNode | None = None
    fields: tuple[SchemaNode, ...] = ()
    children: tuple[SchemaNode, ...] = ()
    scope: str = SCOPE_GLOBAL

    @property
    def has_default(self) -> bool:
        """! @brief Return True when the node declares a typed default value (SRS-536)."""
        return self.default is not NO_DEFAULT


def _entry_fields() -> tuple[SchemaNode, ...]:
    """!
    @brief Build the fixed field set of one static-check checker entry (SRS-540).
    @details The three boolean flags declare the SRS-784 scan modes (omitted flags default
      to `true` for capable commands and `false` otherwise); `config-scan-args` overrides
      the command contract's default config-file invocation tokens (SRS-650, SRS-786), and
      `config-fallback-args` overrides the SRS-653/SRS-654 batched per-file fallback tokens.
      The legacy `config-file`/`config-args`/`file-args` fields are removed and rejected
      (SRS-782). Complexity: O(1). Side effects: none.
    @return {tuple[SchemaNode, ...]} Ordered `module`, `cmd`, `params`, `scan-by-dir`,
      `scan-by-crate`, `scan-by-config`, `config-scan-args`, and `config-fallback-args`
      field nodes.
    @satisfies SRS-540, SRS-584, SRS-585, SRS-649, SRS-782, SRS-784, SRS-785, SRS-786
    """
    return (
        SchemaNode(
            token="module",  # nosec B106
            kind=KIND_STRING,
            description="Static checker module name.",
            constraints="enum: " + ", ".join(STATIC_CHECK_MODULES),
            non_empty=True,
            enum=STATIC_CHECK_MODULES,
            example="Command",
        ),
        SchemaNode(
            token="cmd",  # nosec B106
            kind=KIND_STRING,
            description="Checker executable required when module is Command.",
            constraints="non-empty; required for Command",
            non_empty=True,
            optional=True,
            example="cppcheck",
        ),
        SchemaNode(
            token="params",  # nosec B106
            kind=KIND_ARRAY,
            description="Checker argument vector.",
            type_label="Array[String]",
            constraints="",
            optional=True,
            example='["--check"]',
            item=SchemaNode(
                token="",  # nosec B106
                kind=KIND_STRING,
                description="One checker argument.",
                non_empty=False,
            ),
        ),
        SchemaNode(
            token="scan-by-dir",  # nosec B106
            kind=KIND_BOOLEAN,
            description="Recursive directory-scan execution mode (SRS-584, SRS-585).",
            constraints="true only for cppcheck, eslint, gosec, ruff; defaults true when capable",
            optional=True,
            example="true",
        ),
        SchemaNode(
            token="scan-by-crate",  # nosec B106
            kind=KIND_BOOLEAN,
            description="Crate-level project-unit scan execution mode (SRS-785).",
            constraints="effective for cargo, dotnet; defaults true when capable",
            optional=True,
            example="true",
        ),
        SchemaNode(
            token="scan-by-config",  # nosec B106
            kind=KIND_BOOLEAN,
            description="Project configuration-file scan execution mode (SRS-649).",
            constraints="effective for tsc; defaults true when capable",
            optional=True,
            example="true",
        ),
        SchemaNode(
            token="config-scan-args",  # nosec B106
            kind=KIND_ARRAY,
            description="Tokens appended after params in the SRS-650 project-scoped config-file invocation.",
            type_label="Array[String]",
            constraints="",
            optional=True,
            example='["-p", "tsconfig.json"]',
            item=SchemaNode(
                token="",  # nosec B106
                kind=KIND_STRING,
                description="One config-file scan argument.",
                non_empty=False,
            ),
        ),
        SchemaNode(
            token="config-fallback-args",  # nosec B106
            kind=KIND_ARRAY,
            description="Batched per-file fallback tokens appended when the configuration file is missing (SRS-654).",
            type_label="Array[String]",
            constraints="",
            optional=True,
            example='["--noEmit"]',
            item=SchemaNode(
                token="",  # nosec B106
                kind=KIND_STRING,
                description="One batched per-file fallback argument.",
                non_empty=False,
            ),
        ),
    )


_STATIC_CHECK_ENTRY = SchemaNode(
    token="",  # nosec B106
    kind=KIND_DICTIONARY,
    description="One static-check checker entry.",
    type_label="Dictionary",
    constraints="fields: module, cmd, params, scan-by-dir, scan-by-crate, scan-by-config, config-scan-args, config-fallback-args",
    fields=_entry_fields(),
)
"""! @brief Fixed-schema dictionary describing one static-check checker entry (SRS-540)."""

_STATIC_CHECK_LANGUAGE = SchemaNode(
    token="",  # nosec B106
    kind=KIND_DICTIONARY,
    description="One canonical language static-check configuration (SRS-781).",
    type_label="Dictionary",
    constraints="fields: enabled, checkers",
    fields=(
        SchemaNode(
            token="enabled",  # nosec B106
            kind=KIND_STRING,
            description="Language enablement flag; disable skips every language checker.",
            constraints="enum: enable, disable",
            non_empty=True,
            optional=True,
            enum=("enable", "disable"),
            example="enable",
        ),
        SchemaNode(
            token="checkers",  # nosec B106
            kind=KIND_ARRAY,
            description="Ordered static-check checker entries for the language (may be empty).",
            type_label="Array[Dictionary]",
            constraints="",
            optional=True,
            item=_STATIC_CHECK_ENTRY,
        ),
    ),
)
"""! @brief Fixed-schema dictionary describing one static-check language object (SRS-781, SRS-791)."""


def _ver_rule_fields() -> tuple[SchemaNode, ...]:
    """!
    @brief Build the fixed field set of one `ver_rules` entry (SRS-838, SRS-840).
    @details Enforces `pattern` (required non-empty string) and `regex` (optional for `!`
      negation patterns; required valid Python regular expression for inclusion patterns).
      Complexity: O(1). Side effects: none.
    @return {tuple[SchemaNode, ...]} Ordered `pattern` and `regex` field schema nodes.
    @satisfies SRS-838, SRS-840
    """
    return (
        SchemaNode(
            token="pattern",  # nosec B106
            kind=KIND_STRING,
            description="Gitignore-style file pattern (prefix '!' excludes matched files).",
            constraints="non-empty",
            non_empty=True,
            optional=False,
            example="VERSION",
        ),
        SchemaNode(
            token="regex",  # nosec B106
            kind=KIND_STRING,
            description="Python regular expression capturing the semantic version (required for non-negation rules).",
            constraints="valid Python regex; required unless pattern starts with '!'",
            non_empty=True,
            optional=True,
            example=r"(\d+\.\d+\.\d+)",
        ),
    )


_VER_RULE_ENTRY = SchemaNode(
    token="",  # nosec B106
    kind=KIND_DICTIONARY,
    description="One version-rule entry mapping a gitignore pattern to a version regex.",
    type_label="Dictionary",
    constraints="fields: pattern, regex",
    fields=_ver_rule_fields(),
)
"""! @brief Fixed-schema dictionary describing one `ver_rules` entry (SRS-838, SRS-840)."""

CONFIG_SECTION = SchemaNode(
    token="Configuration",  # nosec B106
    kind=KIND_SECTION,
    description="User-global and project-local useReq configuration.",
    type_label="Section",
    constraints="",
    children=(
        SchemaNode(
            token="providers",  # nosec B106
            kind=KIND_ARRAY,
            description="Provider CLI names enabled for skill installation.",
            type_label="Array[String]",
            constraints="enum provider",
            default=[],
            item=SchemaNode(
                token="",  # nosec B106
                kind=KIND_STRING,
                description="One provider CLI name.",
                non_empty=True,
                enum=VALID_PROVIDER_NAMES,
                enum_meanings=PROVIDER_MEANINGS,
            ),
        ),
        SchemaNode(
            token="static-check",  # nosec B106
            kind=KIND_MAP,
            description="Static-check tools keyed by canonical language name.",
            type_label="Map[String, Dictionary]",
            constraints="",
            default=default_static_check_map(),
            key_enum=STATIC_CHECK_LANGUAGES,
            item=_STATIC_CHECK_LANGUAGE,
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="master",  # nosec B106
            kind=KIND_STRING,
            description="Primary release branch.",
            type_label="String",
            constraints="non-empty",
            default=DEFAULT_MASTER_BRANCH,
            non_empty=True,
            example="main",
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="develop",  # nosec B106
            kind=KIND_STRING,
            description="Integration branch.",
            type_label="String",
            constraints="non-empty",
            default=DEFAULT_DEVELOP_BRANCH,
            non_empty=True,
            example="devel",
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="work",  # nosec B106
            kind=KIND_STRING,
            description="Working branch.",
            type_label="String",
            constraints="non-empty",
            default=DEFAULT_WORK_BRANCH,
            non_empty=True,
            example="topic",
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="ver_rules",  # nosec B106
            kind=KIND_ARRAY,
            description="Version rules selecting tracked files and version extractors.",
            type_label="Array[Dictionary]",
            constraints="fields: pattern, regex",
            default=default_ver_rules(),
            item=_VER_RULE_ENTRY,
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="build_script",  # nosec B106
            kind=KIND_STRING,
            description="Release build command executed after changelog regeneration and before release-commit amend; empty skips.",
            type_label="String",
            constraints="empty skips",
            default=DEFAULT_BUILD_SCRIPT,
            non_empty=False,
            strip=True,
            example="scripts/build.sh",
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="pre_release_check",  # nosec B106
            kind=KIND_STRING,
            description="Release readiness command executed first before prerequisites and mutations; empty skips.",
            type_label="String",
            constraints="empty skips",
            default=DEFAULT_PRE_RELEASE_CHECK,
            non_empty=False,
            strip=True,
            example="scripts/pre-release-check.sh",
            scope=SCOPE_PROJECT,
        ),
        SchemaNode(
            token="auto-install",  # nosec B106
            kind=KIND_BOOLEAN,
            description="Reinstall configured providers after a successful upgrade.",
            type_label="Boolean",
            constraints="",
            default=DEFAULT_AUTO_INSTALL,
        ),
    ),
)
"""! @brief Root schema section holding every persisted configuration parameter (SRS-521)."""

ROOT_LABEL = "Application_Configuration"
"""! @brief Virtual display label of the configuration tree root; never a CLI path token (SRS-520)."""

CONFIG_KEYS: tuple[str, ...] = tuple(child.token for child in CONFIG_SECTION.children)
"""! @brief Canonical persisted configuration keys in schema order (SRS-288, SRS-521)."""

GLOBAL_CONFIG_KEYS: tuple[str, ...] = tuple(
    child.token for child in CONFIG_SECTION.children if child.scope == SCOPE_GLOBAL
)
"""! @brief Canonical keys persisted in `~/.config/cli-usereq/config.json` (SRS-288, SRS-774)."""

PROJECT_CONFIG_KEYS: tuple[str, ...] = tuple(
    child.token for child in CONFIG_SECTION.children if child.scope == SCOPE_PROJECT
)
"""! @brief Canonical keys persisted in `<prj-base>/.usereq.conf` (SRS-288, SRS-769, SRS-774)."""


def schema_parameter(token: str) -> SchemaNode | None:
    """
    @brief Resolve one canonical top-level parameter node by its exact token.
    @param token {str} Exact canonical top-level parameter token.
    @return {Optional[SchemaNode]} Matching top-level parameter node, or None for an unknown token.
    @details Matching is case-sensitive and byte-exact against `CONFIG_SECTION.children`; the
      returned node carries the `scope` selecting the persisted file (SRS-774). Complexity:
      O(K) over K canonical parameters. No side effects.
    """
    return find_field(CONFIG_SECTION, token)


def parameter_scope(token: str) -> str | None:
    """
    @brief Resolve the storage scope of one canonical top-level parameter token.
    @param token {str} Exact canonical top-level parameter token.
    @return {Optional[str]} `SCOPE_GLOBAL` or `SCOPE_PROJECT`; None for an unknown token.
    @details Scope selects the persisted file: global-scoped tokens persist in
      `~/.config/cli-usereq/config.json` and project-scoped tokens in
      `<prj-base>/.usereq.conf` (SRS-774, SRS-776). Complexity: O(K). No side effects.
    """
    node = schema_parameter(token)
    return None if node is None else node.scope



def find_field(node: SchemaNode, token: str) -> SchemaNode | None:
    """!
    @brief Look up one ordered child field of a section or dictionary node.
    @param node {SchemaNode} Section or dictionary node providing the candidate fields.
    @param token {str} Exact canonical field token to resolve.
    @return {Optional[SchemaNode]} Matching field node, or None when the token is unknown.
    @details Matching is case-sensitive and byte-exact so path resolution never depends on
    displayed labels or decorative text (SRS-520, SRS-522).
    """
    for child in node.children or node.fields:
        if child.token == token:
            return child
    return None


def canonical_path(tokens: tuple[str, ...]) -> str:
    """!
    @brief Join canonical path tokens with the colon separator.
    @param tokens {tuple[str, ...]} Ordered canonical path tokens without the virtual root.
    @return {str} Canonical colon-separated configuration path.
    @details Empty tokens are rejected by the resolver, so joining never produces an
    ambiguous empty path segment (SRS-520).
    """
    return ":".join(tokens)
