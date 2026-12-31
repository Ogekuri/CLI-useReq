"""!
@file release.py
@brief Stdlib-only GAlias-compatible release management, versioning, and changelog engine.
@details Implements `ver`, `chver`, internal `generate_changelog_document`, and `release`
  (`patch|minor|major`, optional `dev|develop|--dev|--develop`, `--include-patch`, and
  standalone `--resume`) plus `pre_release_check` and `build_script` hooks using Python
  standard library modules only with zero external dependencies and zero reliance on
  `.galias.conf`. All project release settings are loaded read-only from `.usereq.conf`
  via `usereq.config_cli` with in-memory defaults matching `PI-useReq`.
@satisfies SRS-838, SRS-839, SRS-840, SRS-841, SRS-842, SRS-843, SRS-844, SRS-845,
  SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851
"""

from __future__ import annotations

import re
import shlex
import subprocess  # nosec B404
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from . import config_cli
from .config_schema import (
    DEFAULT_DEVELOP_BRANCH,
    DEFAULT_MASTER_BRANCH,
    DEFAULT_WORK_BRANCH,
    PROJECT_CONFIG_FILENAME,
    PROJECT_CONFIG_KEYS,
    default_ver_rules,
)

VERSION_CLEANUP_REGEXES: tuple[str, ...] = (
    r"(^|/)\.git(/|$)",
    r"(^|/)\.vscode(/|$)",
    r"(^|/)tmp(/|$)",
    r"(^|/)temp(/|$)",
    r"(^|/)\.cache(/|$)",
    r"(^|/)\.pytest_cache(/|$)",
    r"(^|/)node_modules/\.cache(/|$)",
)
"""! @brief Hardcoded GAlias directory-exclusion regexes applied to `git ls-files` inventory (SRS-843)."""

VERSION_CLEANUP_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern) for pattern in VERSION_CLEANUP_REGEXES
)
"""! @brief Compiled cleanup exclusion patterns applied during version file discovery (SRS-843)."""

SEMVER_RE: re.Pattern[str] = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
"""! @brief Strict `<major>.<minor>.<patch>` semantic version pattern (SRS-844, SRS-845)."""

_SEMVER_TAG_RE: re.Pattern[str] = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_WIP_MESSAGE_RE: re.Pattern[str] = re.compile(r"^wip: work in progress\.$")
_CONVENTIONAL_RE: re.Pattern[str] = re.compile(
    r"^(?P<type>new|fix|change|implement|refactor|docs|style|revert|misc|cover)"
    r"(?:\((?P<scope>[^)\r\n]+)\))?(?P<breaking>!)?:\s+(?P<desc>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_RELEASE_MARKER_RE: re.Pattern[str] = re.compile(
    r"\s*(?:release version:\s+|release:\s+release version\s+)(\d+\.\d+\.\d+)\s*$",
    re.IGNORECASE,
)

_DELIM: str = "\x1f"
_RECORD: str = "\x1e"

SECTION_EMOJI: dict[str, str] = {
    "Features": "⛰️",
    "Implementations": "🏗️",
    "Bug Fixes": "🐛",
    "Changes": "🚜",
    "Refactor": "✨",
    "Documentation": "📚",
    "Styling": "🎨",
    "Miscellaneous Tasks": "⚙️",
    "Revert": "◀️",
    "Cover Requirements": "🎯",
}
"""! @brief Conventional-commit section emoji map matching GAlias changelog formatting (SRS-846)."""

_SECTION_ORDER: tuple[str, ...] = (
    "Features",
    "Implementations",
    "Bug Fixes",
    "Changes",
    "Cover Requirements",
    "Refactor",
    "Documentation",
    "Styling",
    "Miscellaneous Tasks",
    "Revert",
)

_CONVENTIONAL_TYPE_MAP: dict[str, str] = {
    "new": "Features",
    "implement": "Implementations",
    "fix": "Bug Fixes",
    "change": "Changes",
    "cover": "Cover Requirements",
    "refactor": "Refactor",
    "docs": "Documentation",
    "style": "Styling",
    "revert": "Revert",
    "misc": "Miscellaneous Tasks",
}

RELEASE_LEVELS: tuple[str, ...] = ("patch", "minor", "major")
"""! @brief Supported semantic release levels (SRS-847)."""


class ReleaseError(Exception):
    """!
    @brief Expected release, argument, hook, or repository-state failure with exit code.
    @details Carries an English diagnostic message and process exit code (default `1`)
      translated cleanly at the CLI boundary without stack traces.
    @satisfies SRS-841, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851
    """

    def __init__(self, message: str, code: int = 1) -> None:
        """!
        @brief Construct a `ReleaseError`.
        @param message {str} Human-readable English failure diagnostic.
        @param code {int} Non-zero exit code (default `1`).
        """
        super().__init__(message)
        self.message = message
        self.code = code


class VersionDetectionError(ReleaseError):
    """!
    @brief Deterministic failure while detecting or validating canonical project version.
    @details Raised when a `ver_rules` pattern matches zero tracked files, carries an
      invalid regular expression, yields zero matches, or detects cross-file mismatches.
    @satisfies SRS-843, SRS-844, SRS-845
    """


class CommandExecutionError(ReleaseError):
    """!
    @brief Subprocess failure carrying command argv, exit code, and captured stderr.
    @details Used internally to translate git and hook subprocess failures into deterministic
      `ReleaseError` diagnostics.
    @satisfies SRS-848, SRS-849, SRS-850
    """

    def __init__(
        self,
        cmd: Sequence[str],
        returncode: int,
        stderr: str = "",
        stdout: str = "",
    ) -> None:
        """!
        @brief Construct a `CommandExecutionError`.
        @param cmd {Sequence[str]} Executed argv sequence.
        @param returncode {int} Non-zero exit status.
        @param stderr {str} Optional captured stderr text.
        @param stdout {str} Optional captured stdout text.
        """
        detail = stderr.strip() or stdout.strip()
        if not detail:
            detail = f"Command '{' '.join(cmd)}' exited with status {returncode}."
        super().__init__(detail, code=returncode or 1)
        self.cmd = tuple(cmd)
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout


@dataclass(frozen=True)
class TagInfo:
    """!
    @brief Immutable semver tag metadata entry used for changelog assembly.
    @satisfies SRS-846
    """

    name: str
    iso_date: str
    object_name: str


@dataclass(frozen=True)
class VersionRuleContext:
    """!
    @brief Compiled per-rule matching context reused across version detect/update/verify phases.
    @satisfies SRS-843, SRS-844, SRS-845
    """

    pattern: str
    expression: str
    compiled_regex: re.Pattern[str]
    files: tuple[Path, ...]
    relative_map: Mapping[Path, str]


@dataclass(frozen=True)
class ReleaseOptions:
    """!
    @brief Parsed and validated operands for `cli-usereq release`.
    @satisfies SRS-847, SRS-851
    """

    level: str | None
    dev: bool = False
    include_patch: bool = False
    resume: bool = False


def _run_checked(
    cmd: Sequence[str],
    *,
    cwd: Path,
    capture: bool = False,
    check: bool = True,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """!
    @brief Execute an external command without a shell (`shell=False`) in `cwd`.
    @param cmd {Sequence[str]} Non-empty executable argv vector.
    @param cwd {Path} Repository root working directory.
    @param capture {bool} True to capture UTF-8 stdout/stderr; False inherits stdio.
    @param check {bool} True to raise `CommandExecutionError` on non-zero exit.
    @param input_text {str | None} Optional UTF-8 stdin payload.
    @return {subprocess.CompletedProcess[str]} Completed subprocess record.
    @throws {CommandExecutionError} Raised when execution fails or exits non-zero.
    @satisfies SRS-841, SRS-848, SRS-849, SRS-850
    """
    argv = list(cmd)
    try:
        proc = subprocess.run(  # nosec B603
            argv,
            cwd=str(cwd),
            shell=False,
            text=True,
            input=input_text,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            check=False,
        )
    except OSError as exc:
        raise CommandExecutionError(
            argv,
            1,
            stderr=f"Unable to execute '{argv[0]}': {exc}",
        ) from exc
    if check and proc.returncode != 0:
        raise CommandExecutionError(
            argv,
            proc.returncode,
            stderr=proc.stderr or "",
            stdout=proc.stdout or "",
        )
    return proc


def _run_git_cmd(
    args: Sequence[str],
    *,
    cwd: Path,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """!
    @brief Execute a git command with inherited stdio so terminal output and SSH prompts work.
    @param args {Sequence[str]} Git subcommand arguments.
    @param cwd {Path} Repository working directory.
    @param input_text {str | None} Optional stdin text payload.
    @return {subprocess.CompletedProcess[str]} Completed git subprocess.
    @throws {CommandExecutionError} Raised on non-zero git exit status.
    @satisfies SRS-850, SRS-851
    """
    return _run_checked(
        ["git", *args],
        cwd=cwd,
        capture=False,
        check=True,
        input_text=input_text,
    )


def _run_git_text(
    args: Sequence[str],
    *,
    cwd: Path,
    check: bool = True,
) -> str:
    """!
    @brief Execute a git command and return stripped UTF-8 stdout text.
    @param args {Sequence[str]} Git subcommand arguments.
    @param cwd {Path} Repository working directory.
    @param check {bool} When True, raises `ReleaseError` on non-zero exit.
    @return {str} Trimmed stdout text.
    @throws {ReleaseError} Raised when `check` is True and git fails.
    @satisfies SRS-841, SRS-843, SRS-846, SRS-850
    """
    try:
        proc = _run_checked(["git", *args], cwd=cwd, capture=True, check=check)
    except CommandExecutionError as exc:
        raise ReleaseError(exc.message, code=exc.returncode or 1) from None
    return (proc.stdout or "").strip()


def resolve_release_context(
    prj_base: Path | None = None,
    git_base: Path | None = None,
    *,
    cwd: Path | None = None,
) -> tuple[Path, dict[str, Any]]:
    """!
    @brief Resolve the canonical git repository root and read-only `.usereq.conf` settings.
    @details Determines the git repository root via `git rev-parse --show-toplevel` starting
      from `--git-base` (when given), else `--prj-base`, else `cwd`. Resolves `.usereq.conf`
      from `--prj-base` (when given), else `cwd` if present, else the repository root.
      Loads project configuration strictly read-only via `config_cli.load_effective_config`
      with in-memory default fallback when `.usereq.conf` is absent; never reads `.galias.conf`
      and never mutates disk. Complexity: O(K + L + E) plus one git lookup. Side effects: none.
    @param prj_base {Path | None} Optional explicit `--prj-base` directory.
    @param git_base {Path | None} Optional explicit `--git-base` directory.
    @param cwd {Path | None} Optional working directory override (defaults to `Path.cwd()`).
    @return {tuple[Path, dict[str, Any]]} `(repo_root, project_config)` tuple.
    @throws {ReleaseError} Raised when base paths are invalid, not inside a git repository,
      or `.usereq.conf` fails validation.
    @satisfies SRS-838, SRS-839, SRS-840, SRS-841, SRS-842
    """
    active_cwd = (cwd if cwd is not None else Path.cwd()).resolve()

    if git_base is not None:
        resolved_git_base = git_base.expanduser().resolve()
        if not resolved_git_base.is_dir():
            raise ReleaseError(
                f"Error: --git-base directory does not exist: '{git_base}'."
            )
    else:
        resolved_git_base = None

    if prj_base is not None:
        resolved_prj_base = prj_base.expanduser().resolve()
        if not resolved_prj_base.is_dir():
            raise ReleaseError(
                f"Error: --prj-base directory does not exist: '{prj_base}'."
            )
    else:
        resolved_prj_base = None

    git_probe_dir = (
        resolved_git_base
        if resolved_git_base is not None
        else (resolved_prj_base if resolved_prj_base is not None else active_cwd)
    )
    try:
        toplevel = _run_git_text(
            ["rev-parse", "--show-toplevel"],
            cwd=git_probe_dir,
            check=True,
        )
    except ReleaseError as exc:
        raise ReleaseError(
            f"Error: unable to resolve Git repository root from '{git_probe_dir}': {exc.message}"
        ) from None
    if not toplevel:
        raise ReleaseError(
            f"Error: directory '{git_probe_dir}' is not inside a Git repository."
        )
    repo_root = Path(toplevel).resolve()

    if resolved_prj_base is not None:
        conf_path = resolved_prj_base / PROJECT_CONFIG_FILENAME
    else:
        cwd_conf = active_cwd / PROJECT_CONFIG_FILENAME
        conf_path = cwd_conf if cwd_conf.is_file() else (repo_root / PROJECT_CONFIG_FILENAME)

    try:
        project_config = config_cli.load_effective_config(
            conf_path,
            PROJECT_CONFIG_KEYS,
            persist_missing=False,
        )
    except config_cli.ConfigError as exc:
        raise ReleaseError(exc.message, code=exc.code) from None

    return repo_root, project_config


def normalize_version_rule_pattern(pattern: str) -> str:
    """!
    @brief Normalize a `ver_rules` pattern to GAlias gitignore(5) matching form.
    @details Trims surrounding blanks, strips a leading `./`, and anchors patterns containing
      `/` to repository root by prefixing `/` when absent. Backslash escapes remain intact.
      Complexity: O(n). Side effects: none.
    @param pattern {str} Raw pattern text from `.usereq.conf`.
    @return {str} Normalized gitignore(5) pattern, or empty string when blank.
    @satisfies SRS-843
    """
    trimmed = (pattern or "").strip()
    if not trimmed:
        return ""
    normalized = trimmed.removeprefix("./")
    if "/" in normalized and not normalized.startswith("/"):
        normalized = f"/{normalized}"
    return normalized


def split_negation_pattern(pattern: str) -> tuple[bool, str]:
    """!
    @brief Split a raw `ver_rules` pattern into negation flag and base pattern text.
    @details Recognizes an unescaped leading `!` as an exclusion pattern; `\\!` starts with
      `\\` and remains a positive pattern matching a literal leading `!`.
      Complexity: O(1). Side effects: none.
    @param pattern {str} Raw pattern text.
    @return {tuple[bool, str]} `(True, remainder)` for negation rules; `(False, pattern)` otherwise.
    @satisfies SRS-843
    """
    text = pattern or ""
    if text.startswith("!"):
        return True, text[1:]
    return False, text


def compile_gitignore_pattern(normalized_pattern: str) -> re.Pattern[str]:
    """!
    @brief Compile one normalized gitignore(5) pattern into a Python regular expression.
    @details Supports root-anchored patterns (leading `/`), unanchored arbitrary-depth patterns,
      directory-only patterns (trailing `/`), globstar `**` segments, `*`, `?`, `[...]`
      character classes (including `[!...]` negation), and backslash character escapes (`\\!`,
      `\\*`, etc.) without external libraries. Complexity: O(n). Side effects: none.
    @param normalized_pattern {str} Pattern normalized by `normalize_version_rule_pattern`.
    @return {re.Pattern[str]} Compiled POSIX-path regular expression.
    @satisfies SRS-841, SRS-843
    """
    pattern = normalized_pattern
    anchored = False
    if pattern.startswith("/"):
        anchored = True
        pattern = pattern[1:]

    directory_only = False
    if pattern.endswith("/") and not pattern.endswith(r"\/"):
        directory_only = True
        pattern = pattern[:-1]

    parts: list[str] = []
    idx = 0
    length = len(pattern)
    while idx < length:
        ch = pattern[idx]
        if ch == "\\":
            if idx + 1 < length:
                parts.append(re.escape(pattern[idx + 1]))
                idx += 2
            else:
                parts.append(r"\\")
                idx += 1
            continue
        if ch == "*":
            if idx + 1 < length and pattern[idx + 1] == "*":
                at_seg_start = idx == 0 or pattern[idx - 1] == "/"
                followed_by_slash = idx + 2 < length and pattern[idx + 2] == "/"
                at_end = idx + 2 == length
                if at_seg_start and followed_by_slash:
                    parts.append("(?:.*/)?")
                    idx += 3
                    continue
                if at_seg_start and at_end:
                    parts.append(".*")
                    idx += 2
                    continue
                parts.append(".*")
                idx += 2
                continue
            parts.append("[^/]*")
            idx += 1
            continue
        if ch == "?":
            parts.append("[^/]")
            idx += 1
            continue
        if ch == "[":
            end = idx + 1
            if end < length and pattern[end] in ("!", "^"):
                end += 1
            if end < length and pattern[end] == "]":
                end += 1
            while end < length and pattern[end] != "]":
                if pattern[end] == "\\" and end + 1 < length:
                    end += 2
                else:
                    end += 1
            if end >= length:
                parts.append(r"\[")
                idx += 1
                continue
            content = pattern[idx + 1 : end]
            if content.startswith("!"):
                content = "^" + content[1:]
            parts.append(f"[{content}]")
            idx = end + 1
            continue
        parts.append(re.escape(ch))
        idx += 1

    prefix = "^" if anchored else "(?:^|/)"
    suffix = "/.*$" if directory_only else "(?:/.*)?$"
    return re.compile(f"{prefix}{''.join(parts)}{suffix}")


def match_gitignore_pattern(normalized_pattern: str, relative_path: str) -> bool:
    """!
    @brief Test whether one repository-relative POSIX path matches a normalized gitignore(5) pattern.
    @param normalized_pattern {str} Pattern normalized by `normalize_version_rule_pattern`.
    @param relative_path {str} Repository-relative POSIX path.
    @return {bool} True when `relative_path` matches the pattern.
    @satisfies SRS-843
    """
    if not normalized_pattern:
        return False
    clean_rel = (
        relative_path.replace("\\", "/").removeprefix("./").lstrip("/")
    )
    return bool(compile_gitignore_pattern(normalized_pattern).search(clean_rel))


def _is_version_path_excluded(relative_path: str) -> bool:
    """!
    @brief Report whether a tracked relative path falls under GAlias hardcoded cleanup exclusions.
    @param relative_path {str} Normalized repository-relative POSIX path.
    @return {bool} True when excluded.
    @satisfies SRS-843
    """
    return any(regex.search(relative_path) for regex in VERSION_CLEANUP_PATTERNS)


def _load_version_rules(config: Mapping[str, Any]) -> list[tuple[str, str | None]]:
    """!
    @brief Extract normalized `(pattern, regex)` pairs from project configuration.
    @param config {Mapping[str, Any]} Effective project configuration mapping.
    @return {list[tuple[str, str | None]]} Parsed rule pairs (`None` regex for `!` negations).
    @satisfies SRS-838, SRS-839, SRS-840, SRS-843
    """
    raw_value = config.get("ver_rules", default_ver_rules())
    if not isinstance(raw_value, list):
        return []
    rules: list[tuple[str, str | None]] = []
    for entry in raw_value:
        if not isinstance(entry, Mapping):
            continue
        raw_pattern = entry.get("pattern")
        raw_regex = entry.get("regex")
        pattern = raw_pattern.strip() if isinstance(raw_pattern, str) else ""
        regex = raw_regex.strip() if isinstance(raw_regex, str) else ""
        if pattern and regex:
            rules.append((pattern, regex))
        elif pattern and pattern.startswith("!"):
            rules.append((pattern, None))
    return rules


def _build_version_file_inventory(repo_root: Path) -> list[tuple[Path, str]]:
    """!
    @brief Build a deduplicated tracked-file inventory from `git ls-files`.
    @details Filters out hardcoded cleanup directories and missing/non-regular entries,
      normalizing separators to POSIX form and deduplicating by resolved path.
      Complexity: O(F) over tracked files. Side effects: read-only git and stat queries.
    @param repo_root {Path} Absolute git repository root.
    @return {list[tuple[Path, str]]} Ordered `(absolute_path, relative_posix)` pairs.
    @throws {VersionDetectionError} Raised when `git ls-files` fails.
    @satisfies SRS-843
    """
    try:
        tracked_output = _run_git_text(["ls-files"], cwd=repo_root, check=True)
    except ReleaseError as exc:
        raise VersionDetectionError(
            f"Unable to list repository files with git ls-files: {exc.message}"
        ) from None
    inventory: list[tuple[Path, str]] = []
    seen: set[Path] = set()
    for raw_line in tracked_output.splitlines():
        normalized_rel = raw_line.replace("\\", "/").strip().removeprefix("./")
        if not normalized_rel or _is_version_path_excluded(normalized_rel):
            continue
        file_path = repo_root / Path(normalized_rel)
        if not file_path.is_file():
            continue
        resolved = file_path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        inventory.append((file_path, normalized_rel))
    return inventory


def _prepare_version_rule_contexts(
    repo_root: Path,
    rules: Sequence[tuple[str, str | None]],
    *,
    inventory: list[tuple[Path, str]] | None = None,
) -> list[VersionRuleContext]:
    """!
    @brief Compile negation matchers and resolve matched files plus regex per inclusion rule.
    @param repo_root {Path} Absolute repository root.
    @param rules {Sequence[tuple[str, str | None]]} Parsed `(pattern, regex)` pairs.
    @param inventory {list[tuple[Path, str]] | None} Optional precomputed file inventory.
    @return {list[VersionRuleContext]} Ordered inclusion rule contexts.
    @throws {VersionDetectionError} Raised on unmatched inclusion pattern or invalid regex.
    @satisfies SRS-843, SRS-844
    """
    candidates = (
        inventory if inventory is not None else _build_version_file_inventory(repo_root)
    )
    negation_matchers: list[re.Pattern[str]] = []
    for pattern, _expr in rules:
        negated, base_text = split_negation_pattern(pattern)
        if not negated:
            continue
        base_norm = normalize_version_rule_pattern(base_text)
        if base_norm:
            negation_matchers.append(compile_gitignore_pattern(base_norm))

    contexts: list[VersionRuleContext] = []
    for pattern, expression in rules:
        negated, _base_text = split_negation_pattern(pattern)
        if negated:
            continue
        normalized_pattern = normalize_version_rule_pattern(pattern)
        if not normalized_pattern:
            continue
        include_matcher = compile_gitignore_pattern(normalized_pattern)
        matched_files: list[Path] = []
        relative_map: dict[Path, str] = {}
        for file_path, rel_posix in candidates:
            if any(neg.search(rel_posix) for neg in negation_matchers):
                continue
            if include_matcher.search(rel_posix):
                matched_files.append(file_path)
                relative_map[file_path] = rel_posix
        if not matched_files:
            raise VersionDetectionError(
                f"No files matched the version rule pattern '{pattern}'. Only repository files "
                "reported by git ls-files can be configured in ver_rules.pattern."
            )
        if not expression:
            raise VersionDetectionError(
                f"Missing regex for version rule pattern '{pattern}'."
            )
        try:
            compiled = re.compile(expression)
        except re.error as exc:
            raise VersionDetectionError(
                f"Invalid regex '{expression}' for pattern '{pattern}': {exc}"
            ) from exc
        contexts.append(
            VersionRuleContext(
                pattern=pattern,
                expression=expression,
                compiled_regex=compiled,
                files=tuple(matched_files),
                relative_map=relative_map,
            )
        )
    return contexts


def _iter_versions_in_text(text: str, compiled_regex: re.Pattern[str]) -> list[str]:
    """!
    @brief Extract all captured version substrings matching `compiled_regex` in `text`.
    @param text {str} File text content.
    @param compiled_regex {re.Pattern[str]} Compiled rule regular expression.
    @return {list[str]} Ordered matched version strings.
    @satisfies SRS-844
    """
    found: list[str] = []
    for match in compiled_regex.finditer(text):
        if match.groups():
            for group in match.groups():
                if group:
                    found.append(group)
                    break
        else:
            found.append(match.group(0))
    return found


def _read_version_file_text(
    file_path: Path,
    text_cache: dict[Path, str] | None = None,
) -> str:
    """!
    @brief Read and optionally cache UTF-8 text of a tracked version file fail-closed on OS error.
    @param file_path {Path} Absolute path to read.
    @param text_cache {dict[Path, str] | None} Optional in-memory read cache.
    @return {str} Decoded file text.
    @throws {VersionDetectionError} Raised if the file cannot be read.
    @satisfies SRS-844, SRS-845
    """
    if text_cache is not None and file_path in text_cache:
        return text_cache[file_path]
    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError as exc:
            raise VersionDetectionError(f"Unable to read {file_path}: {exc}") from exc
    except OSError as exc:
        raise VersionDetectionError(f"Unable to read {file_path}: {exc}") from exc
    if text_cache is not None:
        text_cache[file_path] = text
    return text


def _determine_canonical_version(
    repo_root: Path,
    rules: Sequence[tuple[str, str | None]],
    *,
    verbose: bool = False,
    debug: bool = False,
    contexts: list[VersionRuleContext] | None = None,
    text_cache: dict[Path, str] | None = None,
) -> str:
    """!
    @brief Detect and verify one canonical semantic version across all configured `ver_rules`.
    @param repo_root {Path} Absolute repository root.
    @param rules {Sequence[tuple[str, str | None]]} Parsed rule pairs.
    @param verbose {bool} Emit per-file regex match diagnostics.
    @param debug {bool} Emit per-pattern matched file lists and verbose diagnostics.
    @param contexts {list[VersionRuleContext] | None} Optional precomputed rule contexts.
    @param text_cache {dict[Path, str] | None} Optional file text cache.
    @return {str} Canonical semantic version string.
    @throws {VersionDetectionError} Raised on unmatched pattern, invalid regex, zero matches,
      or cross-file version mismatch.
    @satisfies SRS-843, SRS-844
    """
    active_contexts = (
        contexts
        if contexts is not None
        else _prepare_version_rule_contexts(repo_root, rules)
    )
    canonical: str | None = None
    canonical_file: Path | None = None
    for context in active_contexts:
        if debug:
            print(f"Pattern '{context.pattern}' matched files:")
            if context.files:
                for file_path in context.files:
                    print(f"  {context.relative_map[file_path]}")
            else:
                print("  (none)")
        matched_in_rule = False
        for file_path in context.files:
            text = _read_version_file_text(file_path, text_cache=text_cache)
            versions = _iter_versions_in_text(text, context.compiled_regex)
            if verbose:
                match_state = "yes" if versions else "no"
                print(
                    f"Regex match for {context.relative_map[file_path]}: {match_state}."
                )
            if versions:
                matched_in_rule = True
            for version in versions:
                if canonical is None:
                    canonical = version
                    canonical_file = file_path
                elif version != canonical:
                    raise VersionDetectionError(
                        f"Version mismatch between {canonical_file} ({canonical}) and {file_path} ({version})"
                    )
        if not matched_in_rule:
            raise VersionDetectionError(
                f"No version matches found for rule pattern '{context.pattern}' with regex '{context.expression}'."
            )
    if canonical is None:
        raise VersionDetectionError(
            "No version string matched the configured rule list."
        )
    return canonical


def parse_semver_tuple(text: str) -> tuple[int, int, int] | None:
    """!
    @brief Parse a strict `<major>.<minor>.<patch>` semantic version string.
    @param text {str} Candidate semantic version text.
    @return {tuple[int, int, int] | None} Parsed `(major, minor, patch)` tuple or None.
    @satisfies SRS-844, SRS-845
    """
    match = SEMVER_RE.match((text or "").strip())
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def _replace_versions_in_text(
    text: str,
    compiled_regex: re.Pattern[str],
    replacement: str,
) -> tuple[str, int]:
    """!
    @brief Replace every captured version span matching `compiled_regex` with `replacement`.
    @param text {str} Original file text.
    @param compiled_regex {re.Pattern[str]} Compiled rule regular expression.
    @param replacement {str} Target semantic version text.
    @return {tuple[str, int]} `(updated_text, replacement_count)`.
    @satisfies SRS-845
    """
    last_index = 0
    pieces: list[str] = []
    count = 0
    for match in compiled_regex.finditer(text):
        span = match.span(1) if match.groups() else match.span(0)
        pieces.append(text[last_index : span[0]])
        pieces.append(replacement)
        last_index = span[1]
        count += 1
    if count == 0:
        return text, 0
    pieces.append(text[last_index:])
    return "".join(pieces), count


def run_ver(
    repo_root: Path,
    config: Mapping[str, Any],
    *,
    verbose: bool = False,
    debug: bool = False,
) -> str:
    """!
    @brief Detect and print the canonical semantic version across `.usereq.conf` `ver_rules`.
    @details Implements `cli-usereq ver [--verbose] [--debug]` with fail-closed validation
      on missing rules, unmatched patterns, invalid regexes, zero matches, or cross-file
      version mismatches. Complexity: O(R * F + B) over rules, files, and matched bytes.
      Side effects: writes canonical version (and optional diagnostics) to stdout.
    @param repo_root {Path} Absolute git repository root.
    @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
    @param verbose {bool} Print per-file regex match states.
    @param debug {bool} Print matched files per rule and enable verbose output.
    @return {str} Detected canonical semantic version string.
    @throws {VersionDetectionError} Raised on any detection or parity error.
    @satisfies SRS-841, SRS-842, SRS-843, SRS-844
    """
    effective_verbose = verbose or debug
    rules = _load_version_rules(config)
    if not rules:
        raise VersionDetectionError("No version rules configured.")
    inventory = _build_version_file_inventory(repo_root)
    contexts = _prepare_version_rule_contexts(repo_root, rules, inventory=inventory)
    canonical = _determine_canonical_version(
        repo_root,
        rules,
        verbose=effective_verbose,
        debug=debug,
        contexts=contexts,
    )
    print(canonical)
    return canonical


def run_chver(
    repo_root: Path,
    config: Mapping[str, Any],
    target_version: str,
) -> dict[str, Any]:
    """!
    @brief Update all version-managed repository files to `target_version` and verify parity.
    @details Implements `cli-usereq chver <major.minor.patch>` matching GAlias semantics:
      validates semver syntax, detects current canonical version, reports an unchanged
      no-op cleanly (`The project version is already <v>.`), rewrites matched spans,
      re-verifies canonical parity across all rules, and prints
      `Upgrade|Downgrade completed: version is now <v>.` followed by `Updated files:`.
      Complexity: O(R * F + B). Side effects: rewrites matched tracked files and prints summary.
    @param repo_root {Path} Absolute git repository root.
    @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
    @param target_version {str} Requested `<major>.<minor>.<patch>` semantic version.
    @return {dict[str, Any]} Summary dictionary with `previous_version`, `version`, `changed`,
      `action`, and `updated_files`.
    @throws {ReleaseError | VersionDetectionError} Raised on malformed target, detection error,
      write error, zero updates, or post-update verification mismatch.
    @satisfies SRS-841, SRS-842, SRS-843, SRS-845
    """
    requested = (target_version or "").strip()
    target_tuple = parse_semver_tuple(requested)
    if target_tuple is None:
        raise ReleaseError(
            "Please provide the version in the format <major>.<minor>.<patch> (e.g. 1.2.3)."
        )
    rules = _load_version_rules(config)
    if not rules:
        raise VersionDetectionError("No version rules configured.")
    text_cache: dict[Path, str] = {}
    inventory = _build_version_file_inventory(repo_root)
    contexts = _prepare_version_rule_contexts(repo_root, rules, inventory=inventory)
    try:
        current = _determine_canonical_version(
            repo_root,
            rules,
            contexts=contexts,
            text_cache=text_cache,
        )
    except VersionDetectionError as exc:
        raise VersionDetectionError(
            f"Unable to determine the current version: {exc.message}"
        ) from None
    current_tuple = parse_semver_tuple(current)
    if current_tuple is None:
        raise ReleaseError(
            f"The current version '{current}' is not a valid semantic version."
        )
    if requested == current:
        print(f"The project version is already {current}.")
        return {
            "previous_version": current,
            "version": current,
            "changed": False,
            "action": None,
            "updated_files": [],
        }

    action = "Upgrade" if target_tuple > current_tuple else "Downgrade"
    replacements = 0
    updated_paths: list[str] = []
    seen_updated: set[str] = set()
    for context in contexts:
        for file_path in context.files:
            text = _read_version_file_text(file_path, text_cache=text_cache)
            new_text, count = _replace_versions_in_text(
                text, context.compiled_regex, requested
            )
            if count:
                try:
                    file_path.write_text(new_text, encoding="utf-8")
                except OSError as exc:
                    raise ReleaseError(f"Unable to write {file_path}: {exc}") from exc
                text_cache[file_path] = new_text
                rel_path = context.relative_map.get(file_path, str(file_path))
                if rel_path not in seen_updated:
                    seen_updated.add(rel_path)
                    updated_paths.append(rel_path)
                replacements += count

    if replacements == 0:
        raise ReleaseError(
            "No version entries were updated. Ensure ver_rules match the desired files."
        )
    try:
        confirmed = _determine_canonical_version(
            repo_root,
            rules,
            contexts=contexts,
            text_cache=text_cache,
        )
    except VersionDetectionError as exc:
        raise VersionDetectionError(
            f"Fatal error after updating versions: {exc.message}"
        ) from None
    if confirmed != requested:
        raise ReleaseError(
            f"Fatal error: the updated files report version {confirmed} instead of {requested}."
        )
    print(f"{action} completed: version is now {confirmed}.")
    print("Updated files:")
    for relative_path in updated_paths:
        print(f"- {relative_path}")
    return {
        "previous_version": current,
        "version": confirmed,
        "changed": True,
        "action": action,
        "updated_files": updated_paths,
    }


def _is_minor_release_tag(tag_name: str) -> bool:
    """!
    @brief Return True when `tag_name` is a semver minor/major tag (`patch == 0`, `>= 0.1.0`).
    @param tag_name {str} Semver tag name with optional leading `v`.
    @return {bool} True for minor/major release tags, False otherwise.
    @satisfies SRS-846
    """
    parts = parse_semver_tuple(tag_name.lstrip("v"))
    if parts is None:
        return False
    major, minor, patch = parts
    return patch == 0 and (major >= 1 or minor >= 1)


def _latest_patch_tag_after(
    all_tags: Sequence[TagInfo],
    last_minor: TagInfo | None,
) -> TagInfo | None:
    """!
    @brief Locate the chronologically latest non-minor patch tag following `last_minor`.
    @param all_tags {Sequence[TagInfo]} Tags sorted ascending by creator date.
    @param last_minor {TagInfo | None} Last minor release tag or None.
    @return {TagInfo | None} Latest qualifying patch tag or None.
    @satisfies SRS-846
    """
    if last_minor is None:
        candidates = list(all_tags)
    else:
        idx = next(
            (i for i, tag in enumerate(all_tags) if tag.name == last_minor.name),
            None,
        )
        candidates = list(all_tags[idx + 1 :]) if idx is not None else []
    patch_tags = [tag for tag in candidates if not _is_minor_release_tag(tag.name)]
    return patch_tags[-1] if patch_tags else None


def _list_tags_sorted_by_date(repo_root: Path) -> list[TagInfo]:
    """!
    @brief List semantic-version tags (`v<major>.<minor>.<patch>`) sorted by creator date ascending.
    @param repo_root {Path} Absolute repository root.
    @return {list[TagInfo]} Chronologically ordered semver tags.
    @satisfies SRS-846
    """
    fmt = f"%(refname:strip=2){_DELIM}%(creatordate:short){_DELIM}%(objectname)"
    output = _run_git_text(
        ["for-each-ref", "--sort=creatordate", f"--format={fmt}", "refs/tags"],
        cwd=repo_root,
        check=False,
    )
    if not output:
        return []
    tags: list[TagInfo] = []
    for line in output.splitlines():
        parts = line.split(_DELIM)
        if len(parts) != 3:
            continue
        name, date_s, obj = parts
        if not _SEMVER_TAG_RE.match(name):
            continue
        tags.append(
            TagInfo(name=name, iso_date=date_s or "unknown-date", object_name=obj)
        )
    return tags


def _git_log_messages(repo_root: Path, rev_range: str) -> list[str]:
    """!
    @brief Read full non-merge commit messages across `rev_range`.
    @param repo_root {Path} Absolute repository root.
    @param rev_range {str} Git revision range expression.
    @return {list[str]} Stripped commit message texts.
    @satisfies SRS-846
    """
    out = _run_git_text(
        ["log", "--no-merges", f"--pretty=format:%B{_RECORD}", rev_range],
        cwd=repo_root,
        check=False,
    )
    if not out:
        return []
    return [entry.strip() for entry in out.split(_RECORD) if entry.strip()]


def _parse_conventional_commit(
    message: str,
) -> tuple[str, str | None, bool, str] | None:
    """!
    @brief Parse a GAlias conventional commit message into `(type, scope, breaking, description)`.
    @param message {str} Full commit message.
    @return {tuple[str, str | None, bool, str] | None} Parsed components or None.
    @satisfies SRS-846
    """
    match = _CONVENTIONAL_RE.match(message.strip())
    if not match:
        return None
    ctype = match.group("type").lower()
    scope = match.group("scope")
    breaking = bool(match.group("breaking"))
    desc = match.group("desc").strip()
    if not desc:
        return None
    return (ctype, scope, breaking, desc)


def _format_changelog_description(desc: str) -> list[str]:
    """!
    @brief Normalize multiline commit descriptions for changelog entries.
    @details Filters `Co-authored-by:` trailers and blank lines, preserves non-bullet lines,
      strips markdown bullet markers on continuation lines, and collapses consecutive bullet
      runs with `"; "`. Complexity: O(L). Side effects: none.
    @param desc {str} Parsed commit description text.
    @return {list[str]} Rendered non-empty description lines.
    @satisfies SRS-846
    """
    lines = [line.strip() for line in desc.strip().splitlines()]
    filtered = [
        line for line in lines if not re.match(r"^Co-authored-by:.*$", line)
    ]
    cleaned = [line for line in filtered if line]
    if not cleaned:
        return []
    rendered = [cleaned[0]]
    bullet_items: list[str] = []
    for line in cleaned[1:]:
        marker = re.match(r"^(?:[-*+]|\d+[.)])\s+", line)
        if marker:
            bullet_items.append(line[marker.end() :].strip())
            continue
        if bullet_items:
            rendered.append("; ".join(bullet_items))
            bullet_items = []
        rendered.append(line)
    if bullet_items:
        rendered.append("; ".join(bullet_items))
    return rendered


def _categorize_commit(subject: str) -> tuple[str | None, str]:
    """!
    @brief Map one conventional commit message to `(section_title, markdown_entry)`.
    @param subject {str} Raw commit message text.
    @return {tuple[str | None, str]} `(section, entry)` or `(None, "")` when ignored.
    @satisfies SRS-846
    """
    parsed = _parse_conventional_commit(subject)
    if parsed is None:
        return (None, "")
    ctype, scope, breaking, desc = parsed
    desc_lines = _format_changelog_description(desc)
    if not desc_lines:
        return (None, "")
    if breaking:
        desc_lines[0] = f"BREAKING CHANGE: {desc_lines[0]}"
    scope_text = f" *({scope})*" if scope else ""
    line = f"- {desc_lines[0]}{scope_text}"
    if len(desc_lines) > 1:
        line = "\n".join([line, *(f"  {detail}" for detail in desc_lines[1:])])
    section = _CONVENTIONAL_TYPE_MAP.get(ctype)
    return (section, line) if section else (None, "")


def _extract_release_version(subject: str) -> str | None:
    """!
    @brief Extract `<major>.<minor>.<patch>` from a GAlias release marker commit subject.
    @param subject {str} Commit subject line.
    @return {str | None} Extracted semver string or None.
    @satisfies SRS-846, SRS-851
    """
    match = _RELEASE_MARKER_RE.match(subject)
    return match.group(1) if match else None


def _generate_section_for_range(
    repo_root: Path,
    title: str,
    date_s: str,
    rev_range: str,
    expected_version: str | None = None,
) -> str | None:
    """!
    @brief Render one markdown release section for commits in `rev_range`.
    @param repo_root {Path} Absolute repository root.
    @param title {str} Section version heading label or link.
    @param date_s {str} ISO date string.
    @param rev_range {str} Git revision range.
    @param expected_version {str | None} Expected section version.
    @return {str | None} Rendered section text or None when no conventional commits matched.
    @satisfies SRS-846
    """
    messages = _git_log_messages(repo_root, rev_range)
    buckets: dict[str, list[str]] = defaultdict(list)
    for msg in messages:
        if _extract_release_version(msg) is not None:
            continue
        release_version = _extract_release_version(msg)
        if expected_version and release_version and release_version != expected_version:
            continue
        section, entry = _categorize_commit(msg)
        if section and entry:
            buckets[section].append(entry)
    if not any(buckets.values()):
        return None
    lines: list[str] = [f"## {title} - {date_s}"]
    for sec in _SECTION_ORDER:
        entries = buckets.get(sec, [])
        if entries:
            emoji = SECTION_EMOJI.get(sec, "")
            header = f"### {emoji}  {sec}".rstrip()
            lines.append(header)
            lines.extend(entries)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _extract_owner_repo(remote_url: str) -> tuple[str, str] | None:
    """!
    @brief Parse `<owner>/<repo>` from SSH or HTTP(S) git remote URLs.
    @param remote_url {str} Raw remote URL string.
    @return {tuple[str, str] | None} `(owner, repo)` tuple or None.
    @satisfies SRS-846
    """
    value = (remote_url or "").strip()
    if not value:
        return None
    if value.startswith("git@"):
        if ":" not in value:
            return None
        path_part = value.split(":", 1)[1]
    else:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https", "ssh", "git+ssh"} or not parsed.netloc:
            return None
        path_part = parsed.path.lstrip("/")
    path_part = path_part.rstrip("/").removesuffix(".git")
    segments = [seg for seg in path_part.split("/") if seg]
    if len(segments) != 2 or not segments[0] or not segments[1]:
        return None
    return segments[0], segments[1]


def _canonical_origin_base(repo_root: Path, master_branch: str) -> str | None:
    """!
    @brief Resolve normalized `https://github.com/<owner>/<repo>` base URL from `master` remote.
    @param repo_root {Path} Absolute repository root.
    @param master_branch {str} Configured `master` branch name.
    @return {str | None} Normalized HTTPS repository base URL or None.
    @satisfies SRS-846
    """
    remote = _run_git_text(
        ["config", "--get", f"branch.{master_branch}.remote"],
        cwd=repo_root,
        check=False,
    )
    remote_name = remote if remote else "origin"
    try:
        url = _run_git_text(
            ["remote", "get-url", remote_name],
            cwd=repo_root,
            check=True,
        )
    except ReleaseError:
        return None
    owner_repo = _extract_owner_repo(url)
    if owner_repo is None:
        return None
    owner, repo = owner_repo
    return f"https://github.com/{owner}/{repo}"


def _origin_compare_url(
    base_url: str | None,
    prev_tag: str | None,
    tag: str,
) -> str | None:
    """!
    @brief Build compare or tag release URL for changelog headings and `# History`.
    @param base_url {str | None} Canonical repository HTTPS base URL.
    @param prev_tag {str | None} Previous included tag name or None.
    @param tag {str} Target tag name.
    @return {str | None} URL string or None when `base_url` is absent.
    @satisfies SRS-846
    """
    if not base_url:
        return None
    if prev_tag:
        return f"{base_url}/compare/{prev_tag}..{tag}"
    return f"{base_url}/releases/tag/{tag}"


def _build_history_section(
    base_url: str | None,
    tags: Sequence[TagInfo],
) -> str | None:
    """!
    @brief Render the `# History` links footer for all changelog-included tags.
    @param base_url {str | None} Canonical repository HTTPS base URL.
    @param tags {Sequence[TagInfo]} Included release tags in chronological order.
    @return {str | None} Rendered `# History` section or None when `base_url` is absent.
    @satisfies SRS-846
    """
    if not base_url:
        return None
    lines = ["# History"]
    if tags:
        lines.append("")
        for tag in tags:
            lines.append(
                f"- \\[{tag.name.lstrip('v')}\\]: {base_url}/releases/tag/{tag.name}"
            )
        lines.append("")
    prev: str | None = None
    for tag in tags:
        compare = _origin_compare_url(base_url, prev, tag.name)
        if compare:
            lines.append(f"[{tag.name.lstrip('v')}]: {compare}")
        prev = tag.name
    return "\n".join(lines).rstrip() + "\n"


def generate_changelog_document(
    repo_root: Path,
    config: Mapping[str, Any] | None = None,
    *,
    include_patch: bool = False,
    disable_history: bool = False,
) -> str:
    """!
    @brief Generate the complete GAlias-compatible `CHANGELOG.md` document.
    @details Groups conventional commits by minor tags (`patch == 0` and `>= 0.1.0`),
      optionally prepending the latest patch release after the last minor tag when
      `include_patch=True`. Flattens multiline continuation bullets, strips `Co-authored-by:`
      trailers and release marker commits, and appends `# History` release/compare links
      derived from the configured `master` remote URL. Complexity: O(T + C) over tags and
      commits. Side effects: read-only git queries.
    @param repo_root {Path} Absolute git repository root.
    @param config {Mapping[str, Any] | None} Optional project config supplying `master` branch name.
    @param include_patch {bool} Prepend latest patch release after the last minor tag when True.
    @param disable_history {bool} Omit `# History` footer when True.
    @return {str} Complete newline-terminated `CHANGELOG.md` text.
    @satisfies SRS-846
    """
    master_branch = (
        str(config.get("master", DEFAULT_MASTER_BRANCH))
        if config is not None
        else DEFAULT_MASTER_BRANCH
    )
    all_tags = _list_tags_sorted_by_date(repo_root)
    origin_base = _canonical_origin_base(repo_root, master_branch)
    lines: list[str] = ["# Changelog", ""]
    release_sections: list[str] = []
    minor_tags = [tag for tag in all_tags if _is_minor_release_tag(tag.name)]
    last_minor: TagInfo | None = minor_tags[-1] if minor_tags else None
    latest_patch: TagInfo | None = None

    if include_patch:
        latest_patch = _latest_patch_tag_after(all_tags, last_minor)
        if latest_patch is not None:
            rev_range = (
                f"{last_minor.name}..{latest_patch.name}"
                if last_minor is not None
                else latest_patch.name
            )
            display = latest_patch.name.lstrip("v")
            compare_url = _origin_compare_url(
                origin_base,
                last_minor.name if last_minor is not None else None,
                latest_patch.name,
            )
            title = f"[{display}]({compare_url})" if compare_url else display
            section = _generate_section_for_range(
                repo_root,
                title,
                latest_patch.iso_date,
                rev_range,
                expected_version=display,
            )
            if section:
                lines.append(section)

    prev_included: str | None = None
    for tag in minor_tags:
        rev_range = (
            tag.name if prev_included is None else f"{prev_included}..{tag.name}"
        )
        display = tag.name.lstrip("v")
        compare_url = _origin_compare_url(origin_base, prev_included, tag.name)
        title = f"[{display}]({compare_url})" if compare_url else display
        section = _generate_section_for_range(
            repo_root,
            title,
            tag.iso_date,
            rev_range,
            expected_version=display,
        )
        if section:
            release_sections.append(section)
        prev_included = tag.name

    if release_sections:
        lines.extend(reversed(release_sections))

    if not disable_history:
        history_tags = list(minor_tags)
        if latest_patch is not None:
            history_tags.append(latest_patch)
        history = _build_history_section(origin_base, history_tags)
        if history:
            lines.append("")
            lines.append(history)

    return "\n".join(lines).rstrip() + "\n"


def parse_release_args(tokens: Sequence[str]) -> ReleaseOptions:
    """!
    @brief Parse and validate `cli-usereq release` operands fail-closed.
    @details Accepts `<patch|minor|major> [dev|develop|--dev|--develop] [--include-patch] [--resume]`
      and `[dev|develop|--dev|--develop] --resume`. Rejects empty operands, unknown options
      (including removed `--exec`), multiple release levels, duplicate `--resume`, and
      invalid `--resume` combinations (such as `--resume --include-patch`).
      Complexity: O(N) over operand tokens. Side effects: none.
    @param tokens {Sequence[str]} Raw release subcommand operand tokens.
    @return {ReleaseOptions} Validated release options.
    @throws {ReleaseError} Raised on any invalid or unsupported argument combination.
    @satisfies SRS-847, SRS-851
    """
    args = [token for token in tokens if token]
    if not args:
        raise ReleaseError(
            "usage: cli-usereq release <patch|minor|major> [dev|develop|--dev|--develop] "
            "[--include-patch] | cli-usereq release [patch|minor|major] [dev|develop|--dev|--develop] --resume"
        )

    level: str | None = None
    dev = False
    include_patch = False
    resume_count = 0
    unknown: list[str] = []

    for arg in args:
        if arg in RELEASE_LEVELS:
            if level is not None:
                raise ReleaseError(
                    f"Multiple release levels provided ('{level}' and '{arg}'); "
                    "specify at most one of patch, minor, or major."
                )
            level = arg
        elif arg in ("dev", "develop", "--dev", "--develop"):
            dev = True
        elif arg == "--include-patch":
            include_patch = True
        elif arg == "--resume":
            resume_count += 1
        else:
            unknown.append(arg)

    if unknown:
        joined = ", ".join(unknown)
        raise ReleaseError(
            "cli-usereq release accepts patch|minor|major, dev|develop|--dev|--develop, "
            f"--include-patch, or --resume (got {joined})."
        )
    if resume_count > 1:
        raise ReleaseError("cli-usereq release accepts --resume at most once.")
    if resume_count == 1:
        if include_patch:
            raise ReleaseError(
                "cli-usereq release accepts --resume only alone or with "
                "[patch|minor|major] and dev|develop (--dev/--develop)."
            )
        return ReleaseOptions(level=level, dev=dev, include_patch=False, resume=True)
    if level is None:
        raise ReleaseError(
            "cli-usereq release requires one of patch, minor, or major (or --resume)."
        )
    return ReleaseOptions(level=level, dev=dev, include_patch=include_patch, resume=False)


def _resolve_release_script_argv(
    config: Mapping[str, Any],
    config_key: str,
) -> list[str] | None:
    """!
    @brief Tokenize a configured release hook command line with `shlex.split` (`shell=False`).
    @param config {Mapping[str, Any]} Effective project configuration mapping.
    @param config_key {str} Key name (`pre_release_check` or `build_script`).
    @return {list[str] | None} Non-empty argv list, or None when configured value is empty.
    @throws {ReleaseError} Raised when quoting syntax is malformed.
    @satisfies SRS-848, SRS-849
    """
    raw = config.get(config_key, "")
    command_line = raw.strip() if isinstance(raw, str) else ""
    if not command_line:
        return None
    try:
        parts = shlex.split(command_line)
    except ValueError as exc:
        raise ReleaseError(
            f"Configured {config_key} command is invalid: {exc}"
        ) from None
    if not parts:
        return None
    return parts


def _git_status_lines(repo_root: Path) -> list[str]:
    """!
    @brief Read raw `git status --porcelain` lines.
    @param repo_root {Path} Absolute repository root.
    @return {list[str]} Porcelain status lines.
    @satisfies SRS-850, SRS-851
    """
    proc = _run_checked(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return (proc.stdout or "").splitlines()


def _has_unstaged_changes(status_lines: Sequence[str]) -> bool:
    """!
    @brief Return True when porcelain status lines indicate untracked or unstaged working-tree edits.
    @param status_lines {Sequence[str]} Output lines from `git status --porcelain`.
    @return {bool} True when working tree is dirty.
    @satisfies SRS-850
    """
    for line in status_lines:
        if not line:
            continue
        if line.startswith("??"):
            return True
        if len(line) > 1 and line[1] != " ":
            return True
    return False


def _has_staged_changes(status_lines: Sequence[str]) -> bool:
    """!
    @brief Return True when porcelain status lines indicate staged index entries.
    @param status_lines {Sequence[str]} Output lines from `git status --porcelain`.
    @return {bool} True when staging area is non-empty.
    @satisfies SRS-850
    """
    for line in status_lines:
        if not line or line.startswith("??"):
            continue
        if line[0] != " ":
            return True
    return False


def _ref_exists(repo_root: Path, ref_name: str) -> bool:
    """!
    @brief Verify whether a git reference exists locally.
    @param repo_root {Path} Absolute repository root.
    @param ref_name {str} Full git reference path.
    @return {bool} True when the reference exists.
    @satisfies SRS-850, SRS-851
    """
    proc = _run_checked(
        ["git", "show-ref", "--verify", "--quiet", ref_name],
        cwd=repo_root,
        capture=True,
        check=False,
    )
    return proc.returncode == 0


def _local_branch_exists(repo_root: Path, branch_name: str) -> bool:
    """! @brief Return True when local branch `refs/heads/<branch_name>` exists. """
    return _ref_exists(repo_root, f"refs/heads/{branch_name}")


def _remote_branch_exists(repo_root: Path, branch_name: str) -> bool:
    """! @brief Return True when remote-tracking branch `refs/remotes/origin/<branch_name>` exists. """
    return _ref_exists(repo_root, f"refs/remotes/origin/{branch_name}")


def _origin_configured(repo_root: Path) -> bool:
    """!
    @brief Return True when `origin` appears in `git remote` without network access.
    @param repo_root {Path} Absolute repository root.
    @return {bool} True if remote `origin` is configured.
    @satisfies SRS-850, SRS-851
    """
    return "origin" in _run_git_text(["remote"], cwd=repo_root, check=False).split()


def _origin_tracks_release_branches(
    repo_root: Path,
    branch_names: Iterable[str],
) -> bool:
    """!
    @brief Return True when `origin` is configured and tracks at least one release branch.
    @param repo_root {Path} Absolute repository root.
    @param branch_names {Iterable[str]} Configured release branch names (`master`, `develop`).
    @return {bool} True when remote verification and publication apply.
    @satisfies SRS-850, SRS-851
    """
    if not _origin_configured(repo_root):
        return False
    return any(_remote_branch_exists(repo_root, name) for name in branch_names)


def _current_branch_name(repo_root: Path) -> str:
    """!
    @brief Return active checked-out branch name or raise `ReleaseError` on detached HEAD.
    @param repo_root {Path} Absolute repository root.
    @return {str} Active local branch name.
    @throws {ReleaseError} Raised on detached HEAD or git error.
    @satisfies SRS-850, SRS-851
    """
    branch = _run_git_text(["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_root)
    if not branch or branch == "HEAD":
        raise ReleaseError("Release commands require an active branch head.")
    return branch


def _is_commit_ancestor(
    repo_root: Path,
    ancestor_commit: str,
    descendant_ref: str,
) -> bool:
    """!
    @brief Check whether `ancestor_commit` is an ancestor of `descendant_ref`.
    @param repo_root {Path} Absolute repository root.
    @param ancestor_commit {str} Candidate ancestor commit hash or ref.
    @param descendant_ref {str} Descendant ref name.
    @return {bool} True if `ancestor_commit` is reachable from `descendant_ref`.
    @satisfies SRS-850, SRS-851
    """
    if not ancestor_commit or not descendant_ref:
        return False
    proc = _run_checked(
        ["git", "merge-base", "--is-ancestor", ancestor_commit, descendant_ref],
        cwd=repo_root,
        capture=True,
        check=False,
    )
    return proc.returncode == 0


def _has_remote_branch_updates(
    repo_root: Path,
    branch_name: str,
    remote: str = "origin",
) -> bool:
    """!
    @brief Return True when `<remote>/<branch_name>` has commits ahead of local `<branch_name>`.
    @param repo_root {Path} Absolute repository root.
    @param branch_name {str} Local branch name.
    @param remote {str} Remote name (default `"origin"`).
    @return {bool} True when remote is ahead of local.
    @satisfies SRS-850
    """
    counts = _run_git_text(
        ["rev-list", "--left-right", "--count", f"{branch_name}...{remote}/{branch_name}"],
        cwd=repo_root,
        check=False,
    )
    parts = counts.split()
    if len(parts) < 2:
        return False
    try:
        remote_ahead = int(parts[1])
    except ValueError:
        return False
    return remote_ahead > 0


def _verify_release_remote_state(
    repo_root: Path,
    master_branch: str,
    develop_branch: str,
) -> bool:
    """!
    @brief Enforce GAlias fail-closed `origin` remote checks with remote-less skip support.
    @param repo_root {Path} Absolute repository root.
    @param master_branch {str} Configured `master` branch name.
    @param develop_branch {str} Configured `develop` branch name.
    @return {bool} True when remote checks ran and publication applies; False when skipped.
    @throws {ReleaseError} Raised on failed remote update, missing remote branch, or pending remote updates.
    @satisfies SRS-850
    """
    if not _origin_configured(repo_root):
        return False
    try:
        _run_git_cmd(["remote", "update", "origin"], cwd=repo_root)
    except CommandExecutionError:
        raise ReleaseError(
            "Unable to update remote references from origin. "
            "Resolve remote access and retry the release command."
        ) from None
    if not _origin_tracks_release_branches(repo_root, (master_branch, develop_branch)):
        return False
    missing_remote = [
        name
        for name in (master_branch, develop_branch)
        if not _remote_branch_exists(repo_root, name)
    ]
    if missing_remote:
        joined = ", ".join(missing_remote)
        raise ReleaseError(
            f"Unable to run release command: missing remote branches {joined}."
        )
    if _has_remote_branch_updates(repo_root, master_branch):
        raise ReleaseError(
            f"Remote branch {master_branch} has pending updates. Please pull them first."
        )
    if _has_remote_branch_updates(repo_root, develop_branch):
        raise ReleaseError(
            f"Remote branch {develop_branch} has pending updates. Please pull them first."
        )
    return True


def _ensure_release_prerequisites(
    repo_root: Path,
    config: Mapping[str, Any],
) -> tuple[dict[str, str], bool]:
    """!
    @brief Validate local branches, remote sync state, active `work` checkout, and clean tree/index.
    @param repo_root {Path} Absolute repository root.
    @param config {Mapping[str, Any]} Effective project configuration mapping.
    @return {tuple[dict[str, str], bool]} `(branches_map, should_publish)`.
    @throws {ReleaseError} Raised on any unmet prerequisite.
    @satisfies SRS-850
    """
    master_branch = str(config.get("master", DEFAULT_MASTER_BRANCH))
    develop_branch = str(config.get("develop", DEFAULT_DEVELOP_BRANCH))
    work_branch = str(config.get("work", DEFAULT_WORK_BRANCH))

    missing_local = [
        name
        for name in (master_branch, develop_branch, work_branch)
        if not _local_branch_exists(repo_root, name)
    ]
    if missing_local:
        joined = ", ".join(missing_local)
        raise ReleaseError(
            f"Unable to run release command: missing local branches {joined}."
        )
    publish = _verify_release_remote_state(repo_root, master_branch, develop_branch)
    current_branch = _current_branch_name(repo_root)
    if current_branch != work_branch:
        raise ReleaseError(
            f"Release commands must be executed from the {work_branch} branch (current: {current_branch})."
        )
    status = _git_status_lines(repo_root)
    if _has_unstaged_changes(status):
        raise ReleaseError(
            "Working tree changes detected. Clean or stage them before running a release."
        )
    if _has_staged_changes(status):
        raise ReleaseError(
            "Staging area is not empty. Complete or reset pending commits before running a release."
        )
    return (
        {
            "master": master_branch,
            "develop": develop_branch,
            "work": work_branch,
        },
        publish,
    )


def _bump_semver_version(current_version: str, level: str) -> str:
    """!
    @brief Compute next semantic version for `patch`, `minor`, or `major`.
    @param current_version {str} Current canonical `<major>.<minor>.<patch>` string.
    @param level {str} Bump level (`patch`, `minor`, `major`).
    @return {str} Next semantic version string.
    @throws {ReleaseError} Raised on invalid current version or unsupported level.
    @satisfies SRS-847, SRS-850
    """
    parts = parse_semver_tuple(current_version)
    if parts is None:
        raise ReleaseError(
            f"The current version '{current_version}' is not a valid semantic version."
        )
    major, minor, patch = parts
    if level == "major":
        major += 1
        minor = 0
        patch = 0
    elif level == "minor":
        minor += 1
        patch = 0
    elif level == "patch":
        patch += 1
    else:
        raise ReleaseError(f"Unsupported release level '{level}'.")
    return f"{major}.{minor}.{patch}"


def _run_release_step(level: str, step_name: str, action: Callable[[], Any]) -> Any:
    """!
    @brief Execute one labeled release pipeline step with uniform error translation.
    @param level {str} Release level label.
    @param step_name {str} Human-readable step name.
    @param action {Callable[[], Any]} Zero-argument callable executing the step.
    @return {Any} Return value of `action`.
    @throws {ReleaseError | VersionDetectionError} Propagated on step failure.
    @satisfies SRS-848, SRS-849, SRS-850
    """
    label = f"[release:{level}]"
    try:
        result = action()
        print(f"\n--- {label} Step '{step_name}' completed successfully. ---")
        return result
    except VersionDetectionError:
        raise
    except CommandExecutionError as exc:
        raise ReleaseError(
            f"\n--- {label} Step '{step_name}' failed: {exc.message} ---",
            code=exc.returncode or 1,
        ) from None
    except ReleaseError:
        raise


def _should_amend_wip_commit(
    repo_root: Path,
    develop_branch: str,
    master_branch: str,
) -> tuple[bool, str]:
    """!
    @brief Determine whether HEAD is an unmerged local WIP commit eligible for amend.
    @param repo_root {Path} Absolute repository root.
    @param develop_branch {str} Configured `develop` branch name.
    @param master_branch {str} Configured `master` branch name.
    @return {tuple[bool, str]} `(should_amend, reason)`.
    @satisfies SRS-850
    """
    subject = _run_git_text(
        ["log", "-1", "--pretty=%s"], cwd=repo_root, check=False
    )
    if not (subject and _WIP_MESSAGE_RE.match(subject)):
        return (False, "HEAD is not a WIP commit.")
    commit_hash = _run_git_text(["rev-parse", "HEAD"], cwd=repo_root, check=False)
    if not commit_hash:
        return (False, "Unable to determine the HEAD commit hash.")
    if _is_commit_ancestor(repo_root, commit_hash, develop_branch):
        return (
            False,
            f"The last WIP commit is already contained in {develop_branch}.",
        )
    if _is_commit_ancestor(repo_root, commit_hash, master_branch):
        return (
            False,
            f"The last WIP commit is already contained in {master_branch}.",
        )
    return (True, "HEAD WIP commit is still pending locally.")


def _create_release_commit(
    repo_root: Path,
    target_version: str,
    develop_branch: str,
    master_branch: str,
) -> None:
    """!
    @brief Create the initial release commit honoring GAlias WIP-amend semantics.
    @param repo_root {Path} Absolute repository root.
    @param target_version {str} Target semantic version string.
    @param develop_branch {str} Configured `develop` branch name.
    @param master_branch {str} Configured `master` branch name.
    @return {None} Function return value.
    @throws {ReleaseError} Raised if staging is empty or unstaged changes remain.
    @satisfies SRS-850
    """
    status_lines = _git_status_lines(repo_root)
    if _has_unstaged_changes(status_lines):
        raise ReleaseError("Unable to create release commit: unstaged changes are still present.")
    if not _has_staged_changes(status_lines):
        raise ReleaseError("Unable to create release commit: the staging area is empty.")
    amend, reason = _should_amend_wip_commit(repo_root, develop_branch, master_branch)
    if amend:
        print(f"Updating the existing WIP commit (--amend). Reason: {reason}")
    else:
        print(f"Creating a new commit. Reason: {reason}")
    args = ["commit"]
    if amend:
        args.append("--amend")
    args.extend(["-F", "-"])
    _run_git_cmd(
        args,
        cwd=repo_root,
        input_text=f"release: Release version {target_version}",
    )


def _push_release_refs(
    repo_root: Path,
    level: str,
    version: str,
    branch: str,
    *,
    include_branch: bool = True,
    include_tag: bool = False,
    dev_release: bool = False,
) -> None:
    """!
    @brief Publish selected release refs once without automatic retries and emit recovery guidance on failure.
    @details Uses `--no-follow-tags` (plus `--atomic` when publishing the tag) with inherited
      stdio. On push failure preserves all local commits/tags and raises `ReleaseError` naming
      the exact `cli-usereq release <level> [--dev] --resume` recovery command.
    @param repo_root {Path} Absolute repository root.
    @param level {str} Release level (`patch`, `minor`, `major`).
    @param version {str} Prepared semantic version string.
    @param branch {str} Configured destination branch name.
    @param include_branch {bool} Push branch refspec when True.
    @param include_tag {bool} Push exact release tag atomically when True.
    @param dev_release {bool} Develop-scoped release flag.
    @return {None} Function return value.
    @throws {ReleaseError} Raised when `git push` fails.
    @satisfies SRS-850, SRS-851
    """
    branch_ref = f"refs/heads/{branch}"
    tag_ref = f"refs/tags/v{version}"
    refspecs: list[str] = []
    if include_branch:
        refspecs.append(f"{branch_ref}:{branch_ref}")
    if include_tag:
        refspecs.append(f"{tag_ref}:{tag_ref}")
    if not refspecs:
        return
    command = ["push", "--no-follow-tags"]
    if include_tag:
        command.append("--atomic")
    scope_tips = "work/develop" if dev_release else "work/develop/master"
    resume_command = (
        f"cli-usereq release {level} --dev --resume"
        if dev_release
        else f"cli-usereq release {level} --resume"
    )
    try:
        _run_git_cmd([*command, "origin", *refspecs], cwd=repo_root)
    except CommandExecutionError:
        raise ReleaseError(
            f"Release {version} is already prepared locally. Push failed.\n"
            f"Verify local and origin refs: {branch_ref}, {tag_ref}; "
            f"configured {scope_tips} tips.\n"
            f"Resume safely after resolving the rejection: {resume_command}"
        ) from None


def _print_publication_skipped(
    level: str,
    develop_branch: str,
    master_branch: str,
) -> None:
    """!
    @brief Print the notice replacing skipped `origin` publication steps on remote-less repos.
    @param level {str} Release level label.
    @param develop_branch {str} Configured `develop` branch name.
    @param master_branch {str} Configured `master` branch name.
    @return {None} Function return value.
    @satisfies SRS-850, SRS-851
    """
    print(
        f"\n--- [release:{level}] Remote publication skipped: origin has no "
        f"{develop_branch} or {master_branch} remote-tracking branch ---"
    )


def resume_release_flow(
    repo_root: Path,
    config: Mapping[str, Any],
    *,
    level: str | None = None,
    dev_release: bool = False,
) -> dict[str, Any]:
    """!
    @brief Validate an immutable prepared local release and publish only missing remote refs.
    @details Verifies clean tree/index, active release branch checkout, matching release commit
      on `work` and integrated branch(es), canonical version file parity, and annotated tag
      `v<version>` peeling to the release commit. When `level` is omitted, infers the level
      from the prepared semver shape (`patch`/`minor`/`major`); when supplied, verifies exact
      equality. Inspects `origin` push URL and `ls-remote` state when `origin` tracks release
      branches, publishes only missing refs without retries, returns to `work`, and prints
      completion. Complexity: O(F) plus O(1) git queries. Side effects: remote pushes and
      checkout to `work`.
    @param repo_root {Path} Absolute git repository root.
    @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
    @param level {str | None} Optional expected release level (`patch`, `minor`, `major`).
    @param dev_release {bool} Develop-scoped resume excluding `master` when True.
    @return {dict[str, Any]} Result summary dict (`mode`, `level`, `version`, `dev`, `published`).
    @throws {ReleaseError | VersionDetectionError} Raised on any validation or push failure.
    @satisfies SRS-847, SRS-850, SRS-851
    """
    master_branch = str(config.get("master", DEFAULT_MASTER_BRANCH))
    develop_branch = str(config.get("develop", DEFAULT_DEVELOP_BRANCH))
    work_branch = str(config.get("work", DEFAULT_WORK_BRANCH))
    integrated = [develop_branch] if dev_release else [develop_branch, master_branch]

    if _git_status_lines(repo_root):
        raise ReleaseError("Cannot resume: working tree and index must be clean.")
    if _current_branch_name(repo_root) not in [work_branch, *integrated]:
        raise ReleaseError("Cannot resume: checkout a configured release branch first.")

    commit = _run_git_text(
        ["rev-parse", "--verify", f"refs/heads/{work_branch}^{{commit}}"],
        cwd=repo_root,
    )
    subject = _run_git_text(["show", "-s", "--format=%s", commit], cwd=repo_root)
    version = _extract_release_version(subject)
    parts = parse_semver_tuple(version or "")
    if version is None or parts is None or subject != f"release: Release version {version}":
        raise ReleaseError("Cannot resume: work tip is not a release commit.")
    if parts == (0, 0, 0):
        raise ReleaseError("Cannot resume: release version does not match requested level.")
    expected_level = "patch" if parts[2] else ("minor" if parts[1] else "major")
    if level is not None and level != expected_level:
        raise ReleaseError("Cannot resume: release version does not match requested level.")
    effective_level = level if level is not None else expected_level

    for branch in integrated:
        try:
            branch_commit = _run_git_text(
                ["rev-parse", "--verify", f"refs/heads/{branch}^{{commit}}"],
                cwd=repo_root,
            )
        except ReleaseError:
            branch_commit = ""
        if branch_commit != commit:
            raise ReleaseError(
                f"Cannot resume: refs/heads/{branch} differs from work release {commit}."
            )

    rules = _load_version_rules(config)
    if not rules:
        raise VersionDetectionError("No version rules configured.")
    if _determine_canonical_version(repo_root, rules) != version:
        raise ReleaseError("Cannot resume: version files differ from the release commit.")

    tag_ref = f"refs/tags/v{version}"
    try:
        tag_object = _run_git_text(["rev-parse", "--verify", tag_ref], cwd=repo_root)
        tag_type = _run_git_text(["cat-file", "-t", tag_object], cwd=repo_root)
        tag_commit = _run_git_text(
            ["rev-parse", "--verify", f"{tag_ref}^{{commit}}"], cwd=repo_root
        )
    except ReleaseError:
        raise ReleaseError(
            f"Cannot resume: {tag_ref} is not the prepared annotated release tag."
        ) from None
    if tag_type != "tag" or tag_commit != commit:
        raise ReleaseError(
            f"Cannot resume: {tag_ref} is not the prepared annotated release tag."
        )

    published = False
    if _origin_tracks_release_branches(repo_root, (master_branch, develop_branch)):
        urls = [
            line.strip()
            for line in _run_git_text(
                ["remote", "get-url", "--push", "--all", "origin"], cwd=repo_root
            ).splitlines()
            if line.strip()
        ]
        if len(urls) != 1:
            raise ReleaseError("Cannot resume: origin must have exactly one push URL.")
        refs = [f"refs/heads/{branch}" for branch in integrated]
        ls_out = _run_git_text(
            ["ls-remote", "--", urls[0], *refs, tag_ref, f"{tag_ref}^{{}}"],
            cwd=repo_root,
        )
        remote: dict[str, str] = {}
        for line in ls_out.splitlines():
            pieces = line.split()
            if len(pieces) >= 2:
                remote[pieces[1]] = pieces[0]
        if tag_ref in remote and (
            remote[tag_ref] != tag_object or remote.get(f"{tag_ref}^{{}}") != commit
        ):
            raise ReleaseError(
                f"Cannot resume: remote {tag_ref} conflicts with the local tag."
            )
        for ref in refs:
            if ref not in remote or not _is_commit_ancestor(repo_root, remote[ref], commit):
                raise ReleaseError(
                    f"Cannot resume: remote {ref} is missing or diverges from {commit}."
                )
        if not dev_release and remote[refs[0]] != commit:
            _run_release_step(
                effective_level,
                "push develop branch",
                lambda: _push_release_refs(
                    repo_root, effective_level, version, integrated[0]
                ),
            )
        if remote[refs[-1]] != commit or tag_ref not in remote:
            _run_release_step(
                effective_level,
                "push release atomically",
                lambda: _push_release_refs(
                    repo_root,
                    effective_level,
                    version,
                    integrated[-1],
                    include_branch=remote[refs[-1]] != commit,
                    include_tag=tag_ref not in remote,
                    dev_release=dev_release,
                ),
            )
        published = True
    else:
        _print_publication_skipped(effective_level, develop_branch, master_branch)

    _run_release_step(
        effective_level,
        "return to work",
        lambda: _run_git_cmd(["checkout", work_branch], cwd=repo_root),
    )
    print(f"Release {version} publication completed successfully.")
    return {
        "mode": "resume",
        "level": effective_level,
        "version": version,
        "dev": dev_release,
        "published": published,
    }


def run_release(
    repo_root: Path,
    config: Mapping[str, Any],
    options: ReleaseOptions,
) -> dict[str, Any]:
    """!
    @brief Execute the complete GAlias-compatible release pipeline or standalone `--resume`.
    @details Enforces strict GAlias execution order:
      1) Non-empty `pre_release_check` runs FIRST (`shlex.split`, `shell=False`, `cwd=repo_root`)
         before prerequisites and before any repository mutation; empty skips cleanly.
      2) Prerequisites gate (local branches, optional `origin` sync/tracking, `work` checkout,
         clean tree/index).
      3) Version bump, `chver`, `git add --all`, release commit (with WIP-amend semantics),
         temporary annotated tag, `CHANGELOG.md` regeneration, temporary tag deletion.
      4) Non-empty `build_script` runs AFTER changelog regeneration and temporary tag deletion
         and BEFORE staging (`git add --all` when hook ran; `git add CHANGELOG.md` otherwise)
         and `git commit --amend --no-edit`.
      5) Fast-forward integration (`work` -> `develop`, plus `develop` -> `master` unless `dev`),
         definitive annotated tag `v<version>`, atomic remote push (or remote-less skip notice),
         return to `work`, and `git describe`.
      Complexity: O(R * F + C) plus subprocess executions. Side effects: file updates, commits,
      tags, branch merges, and optional remote pushes.
    @param repo_root {Path} Absolute git repository root.
    @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
    @param options {ReleaseOptions} Validated release options from `parse_release_args`.
    @return {dict[str, Any]} Result summary dict (`mode`, `level`, `version`, `dev`, `published`).
    @throws {ReleaseError | VersionDetectionError} Raised fail-closed on any validation, hook,
      version, or git error.
    @satisfies SRS-841, SRS-842, SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851
    """
    if options.resume:
        return resume_release_flow(
            repo_root,
            config,
            level=options.level,
            dev_release=options.dev,
        )

    level = options.level
    if level not in RELEASE_LEVELS:
        raise ReleaseError(
            "cli-usereq release requires one of patch, minor, or major (or --resume)."
        )
    dev_release = options.dev
    include_patch = (level == "patch") or options.include_patch

    pre_release_check = _resolve_release_script_argv(config, "pre_release_check")
    build_script = _resolve_release_script_argv(config, "build_script")
    rules = _load_version_rules(config)
    if not rules:
        raise ReleaseError(
            "No version rules configured. Cannot compute the next version."
        )

    print()
    if pre_release_check:
        _run_release_step(
            level,
            "run pre-release check script",
            lambda: _run_checked(pre_release_check, cwd=repo_root, capture=False, check=True),
        )

    branches, publish = _ensure_release_prerequisites(repo_root, config)
    work_branch = branches["work"]
    develop_branch = branches["develop"]
    master_branch = branches["master"]

    current_version = _determine_canonical_version(repo_root, rules)
    target_version = _bump_semver_version(current_version, level)
    release_message = f"release: Release version {target_version}"
    release_tag = f"v{target_version}"

    _run_release_step(
        level,
        "update versions",
        lambda: run_chver(repo_root, config, target_version),
    )
    _run_release_step(
        level,
        "stage files",
        lambda: _run_git_cmd(["add", "--all"], cwd=repo_root),
    )
    _run_release_step(
        level,
        "create release commit",
        lambda: _create_release_commit(
            repo_root, target_version, develop_branch, master_branch
        ),
    )
    _run_release_step(
        level,
        "create temporary changelog tag",
        lambda: _run_git_cmd(["tag", "-a", "-m", release_message, release_tag], cwd=repo_root),
    )

    def _regenerate_changelog() -> None:
        content = generate_changelog_document(
            repo_root, config, include_patch=include_patch
        )
        destination = repo_root / "CHANGELOG.md"
        destination.write_text(content, encoding="utf-8")
        print(f"\nGenerated file: {destination}")

    _run_release_step(level, "regenerate changelog", _regenerate_changelog)
    _run_release_step(
        level,
        "delete temporary changelog tag",
        lambda: _run_git_cmd(["tag", "--delete", release_tag], cwd=repo_root),
    )

    if build_script:
        _run_release_step(
            level,
            "run build script",
            lambda: _run_checked(build_script, cwd=repo_root, capture=False, check=True),
        )
        _run_release_step(
            level,
            "stage changelog and build outputs",
            lambda: _run_git_cmd(["add", "--all"], cwd=repo_root),
        )
    else:
        _run_release_step(
            level,
            "stage changelog",
            lambda: _run_git_cmd(["add", "CHANGELOG.md"], cwd=repo_root),
        )

    _run_release_step(
        level,
        "amend release commit",
        lambda: _run_git_cmd(["commit", "--amend", "--no-edit"], cwd=repo_root),
    )

    _run_release_step(
        level,
        "checkout develop",
        lambda: _run_git_cmd(["checkout", develop_branch], cwd=repo_root),
    )
    _run_release_step(
        level,
        "merge work into develop",
        lambda: _run_git_cmd(["merge", "--ff-only", work_branch], cwd=repo_root),
    )

    if dev_release:
        _run_release_step(
            level,
            "tag release on develop",
            lambda: _run_git_cmd(
                ["tag", "-a", "-m", release_message, release_tag], cwd=repo_root
            ),
        )
        if publish:
            _run_release_step(
                level,
                "push develop with release tag atomically",
                lambda: _push_release_refs(
                    repo_root,
                    level,
                    target_version,
                    develop_branch,
                    include_tag=True,
                    dev_release=True,
                ),
            )
        else:
            _print_publication_skipped(level, develop_branch, master_branch)
    else:
        _run_release_step(
            level,
            "checkout master",
            lambda: _run_git_cmd(["checkout", master_branch], cwd=repo_root),
        )
        _run_release_step(
            level,
            "merge develop into master",
            lambda: _run_git_cmd(["merge", "--ff-only", develop_branch], cwd=repo_root),
        )
        _run_release_step(
            level,
            "tag release on master",
            lambda: _run_git_cmd(
                ["tag", "-a", "-m", release_message, release_tag], cwd=repo_root
            ),
        )
        if publish:
            _run_release_step(
                level,
                "push develop branch",
                lambda: _push_release_refs(
                    repo_root, level, target_version, develop_branch
                ),
            )
            _run_release_step(
                level,
                "push master with release tag atomically",
                lambda: _push_release_refs(
                    repo_root,
                    level,
                    target_version,
                    master_branch,
                    include_tag=True,
                ),
            )
        else:
            _print_publication_skipped(level, develop_branch, master_branch)

    _run_release_step(
        level,
        "return to work",
        lambda: _run_git_cmd(["checkout", work_branch], cwd=repo_root),
    )
    _run_release_step(
        level,
        "show release details",
        lambda: _run_git_cmd(["describe"], cwd=repo_root),
    )
    print(f"Release {target_version} completed successfully.")
    return {
        "mode": "release",
        "level": level,
        "version": target_version,
        "dev": dev_release,
        "published": publish,
    }
