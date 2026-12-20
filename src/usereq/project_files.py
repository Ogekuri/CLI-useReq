"""!
@file project_files.py
@brief Shared strict project-path containment and Git-aware source file enumeration.
@details Centralizes project-root containment validation (`resolve_contained_path`) and
  canonical source/test file enumeration (`collect_project_files`) for CLI commands and
  deterministic SRS engineering tools. Enforces strict `--prj-base` containment against
  absolute paths, `..` traversal, sibling-prefix escapes, and external/write-target
  symlinks (SRS-392), and enforces strict Git vs non-Git scanning without silent fallback
  on `git ls-files` errors inside Git repositories (SRS-181, SRS-814).
@satisfies SRS-181, SRS-392, SRS-814
"""

from __future__ import annotations

import os
import subprocess  # nosec B404
from collections.abc import Collection, Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath

from .generate_markdown import EXT_LANG_MAP

DEFAULT_NON_GIT_EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "dist",
        "build",
        "target",
        ".tox",
        "temp",
        "tmp",
    }
)
"""! @brief Default directory names pruned during filtered non-Git filesystem walks."""

SUPPORTED_SOURCE_EXTENSIONS: frozenset[str] = frozenset(EXT_LANG_MAP.keys())
"""! @brief Canonical lowercased source file extensions recognized across project scanners."""


class ProjectScanError(ValueError):
    """!
    @brief Raised when project path containment or Git-indexed file enumeration fails.
    @details Distinguishes fail-closed containment violations and Git scanning errors from
      empty-project results so callers never silently fall back to uncontained paths or
      filesystem walks inside Git repositories. Complexity: O(1). Side effects: none.
    @satisfies SRS-181, SRS-392, SRS-814
    """


def _is_absolute_or_drive_path(raw: str) -> bool:
    """!
    @brief Detect POSIX absolute, Windows root/UNC, or drive-qualified path strings.
    @param raw {str} Trimmed raw path string.
    @return {bool} True when `raw` is absolute or drive-prefixed on POSIX or Windows.
    @satisfies SRS-392
    """
    if not raw:
        return False
    if raw.startswith(("/", "\\")):
        return True
    if len(raw) >= 2 and raw[0].isalpha() and raw[1] == ":":
        return True
    return (
        Path(raw).is_absolute()
        or PurePosixPath(raw).is_absolute()
        or PureWindowsPath(raw).is_absolute()
    )


def _has_symlink_component(resolved_base: Path, rel_parts: Sequence[str]) -> bool:
    """!
    @brief Return True if any path component below `resolved_base` is a symbolic link.
    @param resolved_base {Path} Resolved canonical project root directory.
    @param rel_parts {Sequence[str]} Normalized relative path components beneath `resolved_base`.
    @return {bool} True when any intermediate or leaf component under `resolved_base` is a symlink.
    @satisfies SRS-392
    """
    current = resolved_base
    for part in rel_parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def resolve_contained_path(
    project_base: Path,
    raw_path: str | Path,
    *,
    label: str = "path",
    allow_project_root: bool = True,
    reject_target_symlink: bool = False,
) -> Path:
    """!
    @brief Resolve a project-relative path while enforcing strict `project_base` containment.
    @details Rejects empty paths, NUL bytes, POSIX/Windows absolute or drive-letter paths,
      `..` traversal segments, sibling-prefix escapes (via `Path.is_relative_to`), symlinks
      resolving outside `project_base`, and any symlink component below `project_base` when
      `reject_target_symlink=True`. Resolves `project_base` first so host-level symlinks
      above the project root do not trigger false positives. Complexity: O(D) over path
      depth D. Side effects: read-only filesystem metadata (`lstat`/`resolve`).
    @param project_base {Path} Canonical or raw project base directory.
    @param raw_path {str | Path} Candidate project-relative path.
    @param label {str} Human-readable label included in error diagnostics.
    @param allow_project_root {bool} When False, rejects paths resolving to `project_base` itself.
    @param reject_target_symlink {bool} When True, rejects any symlink at the target or any
      ancestor component beneath `project_base` (mandatory for write targets).
    @return {Path} Resolved absolute path strictly contained inside `project_base.resolve()`.
    @throws {ProjectScanError} When `raw_path` is empty, absolute, traverses via `..`, escapes
      `project_base`, violates `allow_project_root`, or violates symlink policy.
    @satisfies SRS-392, SRS-396, SRS-803, SRS-804
    """
    resolved_base = project_base.resolve(strict=False)
    raw_str = str(raw_path).strip()
    if not raw_str:
        raise ProjectScanError(
            f"{label} must be a non-empty relative path under project base."
        )
    if "\x00" in raw_str:
        raise ProjectScanError(f"{label} contains an invalid NUL byte.")
    if _is_absolute_or_drive_path(raw_str):
        raise ProjectScanError(
            f"{label} '{raw_str}' must be a relative path under project base."
        )

    posix_raw = raw_str.replace("\\", "/")
    raw_segments = posix_raw.split("/")
    if any(segment == ".." for segment in raw_segments):
        raise ProjectScanError(
            f"{label} '{raw_str}' must not contain '..' path traversal."
        )

    rel_parts = [seg for seg in raw_segments if seg and seg != "."]
    candidate = resolved_base.joinpath(*rel_parts) if rel_parts else resolved_base

    current = resolved_base
    for part in rel_parts:
        current = current / part
        if current.is_symlink():
            if reject_target_symlink:
                raise ProjectScanError(
                    f"{label} '{raw_str}' must not target or traverse a symlink."
                )
            resolved_step = current.resolve(strict=False)
            if not resolved_step.is_relative_to(resolved_base):
                raise ProjectScanError(
                    f"{label} '{raw_str}' escapes project base via symlink."
                )

    resolved_candidate = candidate.resolve(strict=False)
    if not resolved_candidate.is_relative_to(resolved_base):
        raise ProjectScanError(
            f"{label} '{raw_str}' escapes project base '{resolved_base}'."
        )
    if not allow_project_root and resolved_candidate == resolved_base:
        raise ProjectScanError(
            f"{label} '{raw_str}' must refer to a path inside project base, not the root."
        )
    if reject_target_symlink and candidate.is_symlink():
        raise ProjectScanError(f"{label} '{raw_str}' must not be a symlink.")
    return resolved_candidate


def _probe_git_work_tree(resolved_base: Path) -> bool | None:
    """!
    @brief Probe whether `resolved_base` is inside a Git work tree.
    @details Executes `git -C <resolved_base> rev-parse --is-inside-work-tree`. Returns
      `True` when Git confirms a work tree, `False` when Git reports the directory is
      outside a work tree, and `None` when the `git` binary is unavailable. Raises
      `ProjectScanError` on subprocess timeout. Complexity: O(1) process spawn.
      Side effects: spawns `git`.
    @param resolved_base {Path} Resolved project base directory.
    @return {bool | None} True inside Git work tree, False outside, None if `git` missing.
    @throws {ProjectScanError} When the Git probe times out.
    @satisfies SRS-181, SRS-814
    """
    try:
        proc = subprocess.run(  # nosec B603 B607
            ["git", "-C", str(resolved_base), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except FileNotFoundError:
        return None
    except subprocess.TimeoutExpired as exc:
        raise ProjectScanError(
            f"Git work-tree check timed out in '{resolved_base}'."
        ) from exc
    except OSError as exc:
        raise ProjectScanError(
            f"Failed to probe Git work-tree state in '{resolved_base}': {exc}"
        ) from exc

    if proc.returncode == 0 and proc.stdout.strip().lower() == "true":
        return True
    return False


def _matches_fixture_roots(
    rel_posix: str, fixture_roots: Sequence[str]
) -> bool:
    """!
    @brief Return True if `rel_posix` equals or lies beneath any configured fixture root.
    @param rel_posix {str} Project-relative POSIX file or directory path.
    @param fixture_roots {Sequence[str]} Normalized project-relative POSIX fixture roots.
    @return {bool} True when `rel_posix` is inside a fixture root.
    @satisfies SRS-336, SRS-590
    """
    for fixture_root in fixture_roots:
        if rel_posix == fixture_root or rel_posix.startswith(f"{fixture_root}/"):
            return True
    return False


def collect_project_files(
    project_base: Path,
    rel_dirs: Sequence[str],
    *,
    extensions: Collection[str] = SUPPORTED_SOURCE_EXTENSIONS,
    excluded_dirs: Collection[str] = frozenset(),
    non_git_excluded_dirs: Collection[str] = DEFAULT_NON_GIT_EXCLUDED_DIRS,
    exclude_fixtures: bool = False,
    fixture_roots: Sequence[str] = (),
    languages: Collection[str] | None = None,
) -> list[Path]:
    """!
    @brief Enumerate strictly contained project source/test files using Git or non-Git walk.
    @details Validates every configured root in `rel_dirs` via `resolve_contained_path`
      (rejecting absolute paths, `..`, sibling-prefix escapes, and external symlinks).
      Probes `git rev-parse --is-inside-work-tree`: inside a Git work tree, enumerates via
      `git ls-files -z --cached --others --exclude-standard` and raises `ProjectScanError`
      on any `git ls-files` error instead of falling back to walking or returning empty
      (SRS-181, SRS-814); outside a Git work tree or when `git` is unavailable, performs a
      filtered `os.walk(..., followlinks=False)` pruning `excluded_dirs | non_git_excluded_dirs`.
      In both modes, symlinks and any path escaping `project_base` are skipped (SRS-392).
      Complexity: O(N) over N repository files. Side effects: spawns `git` when available.
    @param project_base {Path} Project base directory.
    @param rel_dirs {Sequence[str]} Project-relative directory roots to scan.
    @param extensions {Collection[str]} Lowercased file suffixes to retain.
    @param excluded_dirs {Collection[str]} Directory names excluded in both Git and non-Git modes.
    @param non_git_excluded_dirs {Collection[str]} Additional directory names excluded only
      during non-Git filesystem walking.
    @param exclude_fixtures {bool} When True, skips any entry with a `fixtures` parent segment.
    @param fixture_roots {Sequence[str]} Project-relative fixture directory prefixes to skip.
    @param languages {Collection[str] | None} Optional lowercased language identifiers to retain
      (matched through `EXT_LANG_MAP`).
    @return {list[Path]} Sorted deduplicated list of resolved absolute file `Path` objects.
    @throws {ProjectScanError} When a root escapes `project_base` or `git ls-files` fails
      inside a Git repository.
    @satisfies SRS-180, SRS-181, SRS-392, SRS-814
    """
    resolved_base = project_base.resolve(strict=False)
    allowed_exts = {ext.lower() for ext in extensions}
    allowed_langs = {lang.lower() for lang in languages} if languages is not None else None
    excluded_set = set(excluded_dirs)
    walk_excluded_set = excluded_set | set(non_git_excluded_dirs)
    norm_fixture_roots = [
        root.strip().replace("\\", "/").strip("/")
        for root in fixture_roots
        if root and root.strip().replace("\\", "/").strip("/")
    ]

    validated_roots: list[tuple[str, Path]] = []
    seen_roots: set[str] = set()
    for raw_dir in rel_dirs:
        if not raw_dir or not str(raw_dir).strip():
            raise ProjectScanError(
                "Configured project directory must be a non-empty relative path."
            )
        resolved_dir = resolve_contained_path(
            resolved_base,
            raw_dir,
            label="project directory",
            allow_project_root=True,
            reject_target_symlink=False,
        )
        rel_posix = resolved_dir.relative_to(resolved_base).as_posix()
        if rel_posix not in seen_roots:
            seen_roots.add(rel_posix)
            validated_roots.append((rel_posix, resolved_dir))

    if not validated_roots:
        return []

    norm_dirs = [rel_posix for rel_posix, _ in validated_roots]
    collected: set[Path] = set()
    in_git = _probe_git_work_tree(resolved_base)

    if in_git is True:
        try:
            proc = subprocess.run(  # nosec B603 B607
                [
                    "git",
                    "-C",
                    str(resolved_base),
                    "ls-files",
                    "-z",
                    "--cached",
                    "--others",
                    "--exclude-standard",
                ],
                capture_output=True,
                check=False,
                timeout=30,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            raise ProjectScanError(
                f"git ls-files failed inside repository '{resolved_base}': {exc}"
            ) from exc

        if proc.returncode != 0:
            stderr_text = proc.stderr.decode("utf-8", errors="replace").strip()
            detail = f": {stderr_text}" if stderr_text else ""
            raise ProjectScanError(
                f"git ls-files failed with exit code {proc.returncode} in "
                f"'{resolved_base}'{detail}"
            )

        for raw_entry in proc.stdout.split(b"\x00"):
            if not raw_entry:
                continue
            rel_entry = (
                raw_entry.decode("utf-8", errors="surrogateescape")
                .strip()
                .replace("\\", "/")
                .removeprefix("./")
            )
            if not rel_entry or _is_absolute_or_drive_path(rel_entry):
                continue
            rel_parts = [part for part in rel_entry.split("/") if part and part != "."]
            if not rel_parts or any(part == ".." for part in rel_parts):
                continue
            rel_posix = "/".join(rel_parts)
            if not any(
                root_dir in {"", "."}
                or rel_posix == root_dir
                or rel_posix.startswith(f"{root_dir}/")
                for root_dir in norm_dirs
            ):
                continue
            if any(part in excluded_set for part in rel_parts[:-1]):
                continue
            if exclude_fixtures and "fixtures" in rel_parts[:-1]:
                continue
            if norm_fixture_roots and _matches_fixture_roots(
                rel_posix, norm_fixture_roots
            ):
                continue

            suffix = Path(rel_parts[-1]).suffix.lower()
            if suffix not in allowed_exts:
                continue
            if allowed_langs is not None and EXT_LANG_MAP.get(suffix) not in allowed_langs:
                continue

            if _has_symlink_component(resolved_base, rel_parts):
                continue
            candidate = resolved_base.joinpath(*rel_parts)
            resolved_candidate = candidate.resolve(strict=False)
            if not resolved_candidate.is_relative_to(resolved_base):
                continue
            if resolved_candidate.is_file():
                collected.add(resolved_candidate)
        return sorted(collected)

    for _rel_dir, root_path in validated_roots:
        if root_path.is_symlink() or not root_path.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root_path, followlinks=False):
            current_dir = Path(dirpath)
            pruned_dirs: list[str] = []
            for dn in sorted(dirnames):
                if dn in walk_excluded_set:
                    continue
                if exclude_fixtures and dn == "fixtures":
                    continue
                child_dir = current_dir / dn
                if child_dir.is_symlink():
                    continue
                resolved_child = child_dir.resolve(strict=False)
                if not resolved_child.is_relative_to(resolved_base):
                    continue
                child_rel = resolved_child.relative_to(resolved_base).as_posix()
                if norm_fixture_roots and _matches_fixture_roots(
                    child_rel, norm_fixture_roots
                ):
                    continue
                pruned_dirs.append(dn)
            dirnames[:] = pruned_dirs

            for fname in filenames:
                candidate = current_dir / fname
                if candidate.is_symlink():
                    continue
                suffix = candidate.suffix.lower()
                if suffix not in allowed_exts:
                    continue
                if allowed_langs is not None and EXT_LANG_MAP.get(suffix) not in allowed_langs:
                    continue
                resolved_candidate = candidate.resolve(strict=False)
                if not resolved_candidate.is_relative_to(resolved_base):
                    continue
                rel_posix = resolved_candidate.relative_to(resolved_base).as_posix()
                if norm_fixture_roots and _matches_fixture_roots(
                    rel_posix, norm_fixture_roots
                ):
                    continue
                if resolved_candidate.is_file():
                    collected.add(resolved_candidate)

    return sorted(collected)
