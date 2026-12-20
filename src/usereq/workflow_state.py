"""!
@file workflow_state.py
@brief Read-only Git repository state and deterministic content-hash snapshot tool.
@details Implements `workflow-state --prj-base PRJ_BASE [--json]` using NUL-delimited
  Git porcelain (`status --porcelain=v1 -z --untracked-files=all`), HEAD probes
  supporting normal, detached, and unborn repositories, strict project-base scoping for
  multi-project repositories, and deterministic length/NUL-framed SHA-256 hashing over
  all non-ignored contained working-tree files under `--prj-base`. Never mutates disk.
@satisfies SRS-817, SRS-818
"""

from __future__ import annotations

import hashlib
import os
import subprocess  # nosec B404
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .project_files import ProjectScanError, resolve_contained_path

WORKFLOW_STATE_SCHEMA_VERSION: int = 1
"""! @brief Schema version emitted by `workflow-state --json` payloads."""


def _run_git_bytes(cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
    """!
    @brief Execute a read-only Git subprocess capturing raw stdout/stderr bytes.
    @param cwd {Path} Working directory passed to `git -C`.
    @param args {Sequence[str]} Git subcommand and option tokens.
    @return {subprocess.CompletedProcess[bytes]} Completed process result with raw bytes.
    @throws {ValueError} When `git` is missing, times out, or fails to spawn.
    @satisfies SRS-817, SRS-818
    """
    try:
        return subprocess.run(  # nosec B603 B607
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            check=False,
            timeout=30,
        )
    except FileNotFoundError as exc:
        raise ValueError("git executable not found on PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"git command timed out in '{cwd}'.") from exc
    except OSError as exc:
        raise ValueError(f"Failed to execute git in '{cwd}': {exc}") from exc


def _resolve_git_root(resolved_prj: Path) -> Path:
    """!
    @brief Resolve and validate the enclosing Git work-tree root for `resolved_prj`.
    @details Fails closed with `ValueError` whenever `resolved_prj` is outside a Git work
      tree or Git probes fail. Complexity: O(1) process spawns. Side effects: read-only
      Git probes.
    @param resolved_prj {Path} Resolved canonical project base directory.
    @return {Path} Resolved canonical Git repository top-level directory.
    @throws {ValueError} When `resolved_prj` is not inside a Git work tree.
    @satisfies SRS-817
    """
    inside_proc = _run_git_bytes(resolved_prj, ["rev-parse", "--is-inside-work-tree"])
    if (
        inside_proc.returncode != 0
        or inside_proc.stdout.decode("utf-8", errors="replace").strip().lower() != "true"
    ):
        raise ValueError(
            f"Project base '{resolved_prj}' is not inside a Git work tree."
        )
    top_proc = _run_git_bytes(resolved_prj, ["rev-parse", "--show-toplevel"])
    top_text = top_proc.stdout.decode("utf-8", errors="replace").strip()
    if top_proc.returncode != 0 or not top_text:
        raise ValueError(
            f"Unable to determine Git top-level directory for '{resolved_prj}'."
        )
    resolved_git = Path(top_text).resolve()
    if not resolved_prj.is_relative_to(resolved_git):
        raise ValueError(
            f"Project base '{resolved_prj}' is not contained within Git root '{resolved_git}'."
        )
    return resolved_git


def _probe_head_state(resolved_git: Path) -> tuple[str | None, str | None, str]:
    """!
    @brief Probe current branch, HEAD commit hash, and HEAD state (normal/detached/unborn).
    @details Uses `git rev-parse --verify --quiet HEAD` and
      `git symbolic-ref --quiet --short HEAD` so unborn repositories return
      `(branch_name, None, "unborn")`, detached HEADs return `(None, sha, "detached")`,
      and normal branches return `(branch_name, sha, "branch")`. Complexity: O(1).
    @param resolved_git {Path} Resolved Git work-tree root directory.
    @return {tuple[str | None, str | None, str]} Tuple `(branch, head_commit, head_state)`.
    @satisfies SRS-817
    """
    head_proc = _run_git_bytes(resolved_git, ["rev-parse", "--verify", "--quiet", "HEAD"])
    head_text = head_proc.stdout.decode("utf-8", errors="replace").strip()
    head_commit: str | None = head_text if (head_proc.returncode == 0 and head_text) else None

    sym_proc = _run_git_bytes(
        resolved_git, ["symbolic-ref", "--quiet", "--short", "HEAD"]
    )
    sym_text = sym_proc.stdout.decode("utf-8", errors="replace").strip()
    branch: str | None = sym_text if (sym_proc.returncode == 0 and sym_text) else None

    if head_commit is None:
        head_state = "unborn"
    elif branch is None:
        head_state = "detached"
    else:
        head_state = "branch"
    return branch, head_commit, head_state


def _to_project_relative(git_rel_path: str, rel_prj_path: str) -> str | None:
    """!
    @brief Filter a Git-root-relative path to `--prj-base` and strip `rel_prj_path/`.
    @param git_rel_path {str} POSIX path relative to `git_base`.
    @param rel_prj_path {str} Project-base path relative to `git_base` (`"."` at root).
    @return {str | None} Project-relative POSIX path, or None if outside `--prj-base`.
    @satisfies SRS-817
    """
    norm = git_rel_path.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        return None
    if rel_prj_path in {"", "."}:
        return norm
    prefix = f"{rel_prj_path}/"
    if norm.startswith(prefix):
        stripped = norm[len(prefix) :]
        return stripped if stripped else None
    return None


def _parse_porcelain_z(
    raw_bytes: bytes, rel_prj_path: str
) -> dict[str, Any]:
    """!
    @brief Parse NUL-delimited `git status --porcelain=v1 -z` output scoped to `--prj-base`.
    @details Accurately consumes two NUL-terminated tokens for rename/copy (`R`/`C`)
      entries (`XY new_path\\0orig_path\\0`), filters strictly to `rel_prj_path`, strips
      `rel_prj_path/`, and classifies project-relative paths into sorted `staged`,
      `unstaged`, `untracked`, `deleted`, and `renamed` lists. Complexity: O(N log N).
    @param raw_bytes {bytes} Raw stdout bytes from `git status --porcelain=v1 -z`.
    @param rel_prj_path {str} Project-base path relative to `git_base` (`"."` at root).
    @return {dict[str, Any]} Sorted status buckets (`staged`, `unstaged`, `untracked`,
      `deleted`, `renamed`).
    @satisfies SRS-817
    """
    tokens = raw_bytes.split(b"\x00")
    staged_set: set[str] = set()
    unstaged_set: set[str] = set()
    untracked_set: set[str] = set()
    deleted_set: set[str] = set()
    renamed_set: set[tuple[str, str]] = set()

    idx = 0
    total = len(tokens)
    while idx < total:
        raw_entry = tokens[idx]
        idx += 1
        if not raw_entry:
            continue
        entry = raw_entry.decode("utf-8", errors="replace")
        if len(entry) < 4 or entry[2] != " ":
            continue
        index_code = entry[0]
        worktree_code = entry[1]
        primary_path = entry[3:]

        if index_code == "?" and worktree_code == "?":
            rel = _to_project_relative(primary_path, rel_prj_path)
            if rel is not None:
                untracked_set.add(rel)
            continue

        if index_code == "!" and worktree_code == "!":
            continue

        if index_code in {"R", "C"} or worktree_code in {"R", "C"}:
            orig_path = ""
            if idx < total:
                orig_path = tokens[idx].decode("utf-8", errors="replace")
                idx += 1
            new_rel = _to_project_relative(primary_path, rel_prj_path)
            orig_rel = _to_project_relative(orig_path, rel_prj_path)
            if new_rel is not None and orig_rel is not None:
                renamed_set.add((orig_rel, new_rel))
                if index_code != " ":
                    staged_set.add(new_rel)
                if worktree_code != " ":
                    unstaged_set.add(new_rel)
                    if worktree_code == "D":
                        deleted_set.add(new_rel)
            elif new_rel is not None:
                if index_code != " ":
                    staged_set.add(new_rel)
                if worktree_code != " ":
                    unstaged_set.add(new_rel)
                    if worktree_code == "D":
                        deleted_set.add(new_rel)
            elif orig_rel is not None:
                deleted_set.add(orig_rel)
                if index_code != " ":
                    staged_set.add(orig_rel)
                if worktree_code != " ":
                    unstaged_set.add(orig_rel)
            continue

        rel = _to_project_relative(primary_path, rel_prj_path)
        if rel is None:
            continue
        if index_code not in {" ", "?"}:
            staged_set.add(rel)
        if worktree_code not in {" ", "?"}:
            unstaged_set.add(rel)
        if index_code == "D" or worktree_code == "D":
            deleted_set.add(rel)

    return {
        "staged": sorted(staged_set),
        "unstaged": sorted(unstaged_set),
        "untracked": sorted(untracked_set),
        "deleted": sorted(deleted_set),
        "renamed": [
            {"from": orig, "to": dest} for orig, dest in sorted(renamed_set)
        ],
    }


def _compute_content_hash(resolved_prj: Path) -> str:
    """!
    @brief Compute deterministic length/NUL-framed SHA-256 over contained working-tree files.
    @details Enumerates all non-ignored tracked and untracked files under `resolved_prj`
      via `git ls-files -z --cached --others --exclude-standard -- .`, validates strict
      containment, sorts project-relative POSIX paths lexicographically, and feeds
      length/NUL-framed path + working-tree byte records into SHA-256 so any file edit,
      addition, deletion, rename, or Markdown change alters the hash even without HEAD
      changes. Complexity: O(N log N + B) over N files and B total bytes.
      Side effects: read-only Git invocation and file reads.
    @param resolved_prj {Path} Resolved canonical project base directory.
    @return {str} Lowercase 64-character hexadecimal SHA-256 digest.
    @throws {ValueError} When `git ls-files` fails.
    @satisfies SRS-818
    """
    proc = _run_git_bytes(
        resolved_prj,
        ["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
    )
    if proc.returncode != 0:
        err_msg = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(
            f"git ls-files failed in '{resolved_prj}': {err_msg or f'exit code {proc.returncode}'}"
        )

    rel_paths: set[str] = set()
    for raw_item in proc.stdout.split(b"\x00"):
        if not raw_item:
            continue
        rel = raw_item.decode("utf-8", errors="replace").replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        if rel:
            rel_paths.add(rel)

    hasher = hashlib.sha256()
    for rel_posix in sorted(rel_paths):
        try:
            resolve_contained_path(
                resolved_prj,
                rel_posix,
                label="project file",
                allow_project_root=False,
                reject_target_symlink=False,
            )
        except ProjectScanError:
            continue
        candidate = resolved_prj / rel_posix
        if candidate.is_symlink():
            try:
                target_bytes = os.readlink(candidate).encode("utf-8", errors="replace")
            except OSError:
                continue
            path_bytes = rel_posix.encode("utf-8")
            hasher.update(f"L:{len(path_bytes)}:".encode("ascii"))
            hasher.update(path_bytes)
            hasher.update(b"\x00")
            hasher.update(f"{len(target_bytes)}:".encode("ascii"))
            hasher.update(target_bytes)
            hasher.update(b"\x00")
            continue
        if not candidate.is_file():
            continue
        try:
            data = candidate.read_bytes()
        except OSError:
            continue
        path_bytes = rel_posix.encode("utf-8")
        hasher.update(f"F:{len(path_bytes)}:".encode("ascii"))
        hasher.update(path_bytes)
        hasher.update(b"\x00")
        hasher.update(f"{len(data)}:".encode("ascii"))
        hasher.update(data)
        hasher.update(b"\x00")

    return hasher.hexdigest()


def collect_workflow_state(project_base: Path) -> dict[str, Any]:
    """!
    @brief Collect read-only Git workflow state and working-tree content hash for `--prj-base`.
    @details Resolves canonical `prj_base` and enclosing `git_base` (failing closed outside
      Git), probes branch and HEAD state (normal, detached, unborn), parses NUL-delimited
      Git porcelain filtered strictly to `prj_base`, and computes a deterministic
      length/NUL-framed SHA-256 `content_hash` over all non-ignored contained working-tree
      files under `prj_base`. Complexity: O(N log N + B) over N project files and B bytes.
      Side effects: none (strictly read-only Git probes and file reads).
    @param project_base {Path} Target project base directory.
    @return {dict[str, Any]} Schema-v1 workflow-state payload dictionary.
    @throws {ValueError} When `project_base` does not exist, is outside Git, or Git fails.
    @satisfies SRS-817, SRS-818
    """
    resolved_prj = project_base.resolve()
    if not resolved_prj.is_dir():
        raise ValueError(f"Project base directory does not exist: {resolved_prj}")

    resolved_git = _resolve_git_root(resolved_prj)
    rel_prj_path = resolved_prj.relative_to(resolved_git).as_posix()
    branch, head_commit, head_state = _probe_head_state(resolved_git)

    status_proc = _run_git_bytes(
        resolved_git,
        ["status", "--porcelain=v1", "-z", "--untracked-files=all"],
    )
    if status_proc.returncode != 0:
        err_msg = status_proc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(
            f"git status failed in '{resolved_git}': {err_msg or f'exit code {status_proc.returncode}'}"
        )

    buckets = _parse_porcelain_z(status_proc.stdout, rel_prj_path)
    is_clean = not any(
        buckets[key] for key in ("staged", "unstaged", "untracked", "deleted", "renamed")
    )
    content_hash = _compute_content_hash(resolved_prj)

    return {
        "schema_version": WORKFLOW_STATE_SCHEMA_VERSION,
        "prj_base": str(resolved_prj),
        "git_base": str(resolved_git),
        "rel_prj_path": rel_prj_path,
        "branch": branch,
        "head_state": head_state,
        "head_commit": head_commit,
        "is_clean": is_clean,
        "content_hash": content_hash,
        "staged": buckets["staged"],
        "unstaged": buckets["unstaged"],
        "untracked": buckets["untracked"],
        "deleted": buckets["deleted"],
        "renamed": buckets["renamed"],
    }


def format_workflow_state_text(report: dict[str, Any]) -> str:
    """!
    @brief Render a `workflow-state` payload as concise human-readable text.
    @details Formats project/git roots, branch, HEAD state/commit, cleanliness, content
      hash, and non-empty status buckets. Complexity: O(M) over M changed entries.
      Side effects: none.
    @param report {dict[str, Any]} Structured payload returned by `collect_workflow_state`.
    @return {str} Multi-line plain-text summary.
    @satisfies SRS-817, SRS-818
    """
    lines = [
        f"prj_base: {report['prj_base']}",
        f"git_base: {report['git_base']}",
        f"rel_prj_path: {report['rel_prj_path']}",
        f"branch: {report['branch'] if report['branch'] is not None else '(detached)'}",
        f"head_state: {report['head_state']}",
        f"head_commit: {report['head_commit'] if report['head_commit'] is not None else '(unborn)'}",
        f"is_clean: {report['is_clean']}",
        f"content_hash: {report['content_hash']}",
    ]
    for bucket in ("staged", "unstaged", "untracked", "deleted"):
        items = report.get(bucket, [])
        lines.append(f"{bucket} ({len(items)}): {', '.join(items) if items else '(none)'}")
    renamed_items = report.get("renamed", [])
    renamed_desc = ", ".join(
        f"{item['from']} -> {item['to']}" for item in renamed_items
    )
    lines.append(f"renamed ({len(renamed_items)}): {renamed_desc or '(none)'}")
    return "\n".join(lines)
