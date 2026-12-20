"""!
@file srs_tools.py
@brief Deterministic SRS analysis, linting, traceability, diff/impact, renumbering, context, and project init tools.
@details Provides machine-reliable, zero-token-cost SRS engineering primitives for CLI-useReq:
  - `parse_srs_document` / `lint_srs_document`: structural & RFC 2119 validation of REQUIREMENTS.md.
  - `build_traceability_matrix`: bidirectional `REQ-ID <-> src/tests @satisfies` coverage and orphan detection.
  - `diff_srs_against_git` / `compute_impact`: requirement change detection and impacted symbol/file discovery.
  - `renumber_srs`: deterministic, swap-safe ID renumbering with optional `@satisfies` synchronization in code/tests.
  - `build_project_context`: dynamic per-project context JSON for global LLM skills.
  - `init_project`: one-command sparse `.usereq.conf` and SRS workspace bootstrap.
"""

from __future__ import annotations

import json
import os
import re
import subprocess  # nosec B404
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import __version__ as _PACKAGE_VERSION
from .config_schema import normalize_relative_dir
from .generate_markdown import (
    EXT_LANG_MAP,
    detect_language,
    extract_comment_spans,
    extract_satisfies_by_owner,
    find_satisfies_value_spans,
)
from .project_files import (
    collect_project_files,
    resolve_contained_path,
)
from .source_analyzer import SourceAnalyzer

_REQ_BULLET_RE = re.compile(
    r"^\s*[-*]\s+\*\*([A-Z]{2,10}(?:-[A-Z]{2,10})*)-(\d{1,6})\*\*\s*:\s*(.*)$"
)
_REQ_ID_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_-])([A-Z]{2,10}(?:-[A-Z]{2,10})*)-(\d{1,6})(?![A-Za-z0-9_-])"
)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_RFC2119_RE = re.compile(r"\b(MUST NOT|SHOULD NOT|MUST|SHOULD|MAY)\b")
_SHALL_RE = re.compile(r"\bshall\b", re.IGNORECASE)
_QUOTED_SHALL_RE = re.compile(r"""(['"])\s*shall\s*\1""", re.IGNORECASE)
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_PLACEHOLDER_RE = re.compile(
    r"\{\{[^{}]+\}\}"
    r"|<(?:"
    r"[a-z][a-z0-9_-]*(?:\s+[^>]+)+"
    r"|requirement-id|todo[^>]*|tbd|fill[^>]*|placeholder[^>]*|xxx"
    r")>"
    r"|Requirement description of ",
    re.IGNORECASE,
)
_FENCE_RE = re.compile(r"^(`{3,}|~{3,})")

_LANG_TO_GUIDELINE_FILE: dict[str, str] = {
    "c": "Google_C++_Style_Guide.md",
    "cpp": "Google_C++_Style_Guide.md",
    "python": "Google_Python_Style_Guide.md",
    "rust": "Google_Rust_Style_Guide.md",
    "typescript": "Google_TypeScript_Style_Guide.md",
    "javascript": "Google_TypeScript_Style_Guide.md",
}

_EXCLUDED_WALK_DIRS = frozenset(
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

SUPPORTED_WORKFLOW_PROTOCOLS: tuple[str, ...] = ("1",)
"""! @brief Supported workflow protocol version tokens advertised by `context --json` (SRS-819)."""


def load_prompts_version(prompts_version_file: Path | None = None) -> str:
    """!
    @brief Read and normalize the bundled prompts version from `prompts-version.txt`.
    @details Reads `prompts_version_file` (defaulting to packaged
      `resources/prompts-version.txt`) strictly read-only, strips surrounding whitespace
      and any optional leading `v`/`V` prefix (e.g. `v0.41.1` -> `0.41.1`), and falls
      back to `"unknown"` whenever the file is missing, unreadable, or empty.
      Complexity: O(1). Side effects: none (read-only file read).
    @param prompts_version_file {Path | None} Optional override path to `prompts-version.txt`.
    @return {str} Normalized prompts version string, or `"unknown"` on fallback.
    @satisfies SRS-819
    """
    target = (
        prompts_version_file
        if prompts_version_file is not None
        else Path(__file__).resolve().parent / "resources" / "prompts-version.txt"
    )
    try:
        raw = target.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return "unknown"
    if not raw:
        return "unknown"
    if raw[0] in {"v", "V"} and len(raw) > 1:
        raw = raw[1:].strip()
    return raw or "unknown"


@dataclass
class SrsRequirement:
    """!
    @brief Parsed single requirement bullet from REQUIREMENTS.md.
    """

    req_id: str
    prefix: str
    number: int
    width: int
    line_number: int
    section: str
    status: str  # "active" | "deprecated" | "removed"
    rfc_keyword: str | None
    text: str
    word_count: int
    cross_refs: list[str] = field(default_factory=list)


@dataclass
class SrsSection:
    """!
    @brief Parsed Markdown heading section in REQUIREMENTS.md.
    """

    level: int
    title: str
    line_start: int
    line_end: int
    requirement_ids: list[str] = field(default_factory=list)
    has_non_comment_body: bool = False
    has_children: bool = False


@dataclass
class SrsDocument:
    """!
    @brief Structured representation of a REQUIREMENTS.md SRS file.
    """

    path: Path
    title: str | None
    has_frontmatter: bool
    has_revision_history: bool
    sections: list[SrsSection]
    requirements: list[SrsRequirement]
    all_body_xrefs: list[tuple[int, str]]


def _classify_status(text: str) -> str:
    """!
    @brief Determine lifecycle status of a requirement bullet from its text.
    @details Strips inline backticked code spans before checking `[REMOVED]`,
      `[DEPRECATED]`, or legacy removal prose so requirements mentioning literal
      lifecycle tags in backticks remain active (SRS-805, SRS-806).
    @param text Requirement body text after `ID:`.
    @return One of `"removed"`, `"deprecated"`, or `"active"`.
    """
    stripped = _INLINE_CODE_RE.sub("", text)
    if (
        "[REMOVED]" in stripped.upper()
        or "removed legacy behavior and keep it unsupported" in stripped.lower()
    ):
        return "removed"
    if "[DEPRECATED]" in stripped.upper():
        return "deprecated"
    return "active"


def _update_fence_state(
    stripped: str, active_fence: tuple[str, int] | None
) -> tuple[bool, tuple[str, int] | None]:
    """!
    @brief Track Markdown backtick/tilde code fence opening and closing lines.
    @param stripped Whitespace-stripped current line.
    @param active_fence Active `(fence_char, fence_len)` tuple, or None when outside fences.
    @return Tuple `(is_fence_line, next_active_fence)`.
    """
    match = _FENCE_RE.match(stripped)
    if not match:
        return False, active_fence
    marker = match.group(1)
    char, length = marker[0], len(marker)
    if active_fence is None:
        return True, (char, length)
    if char == active_fence[0] and length >= active_fence[1] and stripped[length:].strip() == "":
        return True, None
    return False, active_fence


def parse_srs_text(text: str, path: Path | None = None) -> SrsDocument:
    """!
    @brief Parse REQUIREMENTS.md Markdown content into a structured SrsDocument.
    @details Scans headings, requirement bullets, inline cross-references, RFC 2119 keywords, word counts, frontmatter, and empty leaf sections while ignoring fenced code blocks and HTML comments.
    @param text Raw UTF-8 text of REQUIREMENTS.md.
    @param path Optional filesystem path for provenance.
    @return Parsed SrsDocument instance.
    """
    lines = text.splitlines()
    has_frontmatter = bool(lines and lines[0].strip() == "---")
    title: str | None = None
    has_revision_history = False
    sections: list[SrsSection] = []
    requirements: list[SrsRequirement] = []
    all_body_xrefs: list[tuple[int, str]] = []

    in_frontmatter = has_frontmatter
    active_fence: tuple[str, int] | None = None
    in_html_comment = False
    current_section = "(root)"
    active_section_idx: int | None = None

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()

        if in_frontmatter:
            if lineno > 1 and stripped == "---":
                in_frontmatter = False
            continue

        is_fence_line, active_fence = _update_fence_state(stripped, active_fence)
        if is_fence_line:
            if active_section_idx is not None:
                sections[active_section_idx].has_non_comment_body = True
            continue
        if active_fence is not None:
            continue

        if in_html_comment:
            if "-->" in stripped:
                in_html_comment = False
            continue
        if stripped.startswith("<!--"):
            if "-->" not in stripped:
                in_html_comment = True
            continue

        heading_match = _HEADING_RE.match(stripped)
        if heading_match:
            level = len(heading_match.group(1))
            heading_title = heading_match.group(2).strip()
            if level == 1 and title is None:
                title = heading_title
            if re.search(r"revision\s+history|change\s+history|document\s+history", heading_title, re.IGNORECASE):
                has_revision_history = True
            if active_section_idx is not None:
                sections[active_section_idx].line_end = lineno - 1
            # Mark any preceding higher-level parent as having children
            for prev in reversed(sections):
                if prev.level < level:
                    prev.has_children = True
                    break
            sections.append(
                SrsSection(
                    level=level,
                    title=heading_title,
                    line_start=lineno,
                    line_end=len(lines),
                )
            )
            active_section_idx = len(sections) - 1
            current_section = heading_title
            continue

        if not stripped:
            continue

        req_match = _REQ_BULLET_RE.match(raw_line)
        if req_match:
            prefix = req_match.group(1)
            num_str = req_match.group(2)
            body = req_match.group(3).strip()
            req_id = f"{prefix}-{num_str}"
            body_no_code = _INLINE_CODE_RE.sub("", body)
            rfc_match = _RFC2119_RE.search(body_no_code)
            status = _classify_status(body)
            xrefs: list[str] = []
            for xref_prefix, xref_num in _REQ_ID_TOKEN_RE.findall(body):
                token = f"{xref_prefix}-{xref_num}"
                if token != req_id and token not in xrefs:
                    xrefs.append(token)
                if token != req_id:
                    all_body_xrefs.append((lineno, token))
            word_count = len(body.split())
            requirements.append(
                SrsRequirement(
                    req_id=req_id,
                    prefix=prefix,
                    number=int(num_str),
                    width=len(num_str),
                    line_number=lineno,
                    section=current_section,
                    status=status,
                    rfc_keyword=rfc_match.group(1) if rfc_match else None,
                    text=body,
                    word_count=word_count,
                    cross_refs=xrefs,
                )
            )
            if active_section_idx is not None:
                sections[active_section_idx].requirement_ids.append(req_id)
                sections[active_section_idx].has_non_comment_body = True
        else:
            if active_section_idx is not None:
                sections[active_section_idx].has_non_comment_body = True
            # Collect cross-references from non-bullet prose only when they match
            # prefixes that actually appear in defined requirements (filtered later).
            for xref_prefix, xref_num in _REQ_ID_TOKEN_RE.findall(stripped):
                all_body_xrefs.append((lineno, f"{xref_prefix}-{xref_num}"))

    return SrsDocument(
        path=path or Path("REQUIREMENTS.md"),
        title=title,
        has_frontmatter=has_frontmatter,
        has_revision_history=has_revision_history,
        sections=sections,
        requirements=requirements,
        all_body_xrefs=all_body_xrefs,
    )


def parse_srs_document(srs_path: Path) -> SrsDocument:
    """!
    @brief Read and parse an SRS file from disk.
    @param srs_path Path to REQUIREMENTS.md.
    @return Parsed SrsDocument instance.
    @throws FileNotFoundError When srs_path does not exist.
    """
    text = srs_path.read_text(encoding="utf-8", errors="replace")
    return parse_srs_text(text, path=srs_path)


def lint_srs_document(srs_path: Path, *, max_words: int = 35) -> dict[str, Any]:
    """!
    @brief Deterministically validate an SRS REQUIREMENTS.md document.
    @details Checks H1 title, YAML frontmatter, revision history, duplicate IDs, broken internal cross-references, RFC 2119 compliance, banned `shall`, unfilled template placeholders, word-count threshold, ID monotonicity, and empty leaf sections.
    @param srs_path Path to REQUIREMENTS.md.
    @param max_words Maximum recommended word count per active requirement bullet.
    @return Structured lint report dict with `ok`, `errors`, `warnings`, and `stats`.
    @satisfies SRS-805
    """
    doc = parse_srs_document(srs_path)
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if doc.title is None:
        errors.append(
            {"code": "SRS_MISSING_H1", "line": 1, "message": "Missing top-level '# ' title heading."}
        )
    if doc.has_frontmatter:
        warnings.append(
            {"code": "SRS_FRONTMATTER", "line": 1, "message": "YAML front matter present; template prefers '# ' title on line 1."}
        )
    if doc.has_revision_history:
        warnings.append(
            {"code": "SRS_REVISION_HISTORY", "line": 1, "message": "In-document revision history section detected; prefer git/CHANGELOG.md."}
        )

    defined_ids: dict[str, int] = {}
    defined_prefixes: set[str] = set()
    prev_num_by_prefix: dict[str, tuple[int, str]] = {}
    inversions = 0
    over_word_limit = 0
    active_count = 0
    tombstone_count = 0

    for req in doc.requirements:
        defined_prefixes.add(req.prefix)
        if req.req_id in defined_ids:
            errors.append(
                {
                    "code": "SRS_DUPLICATE_ID",
                    "line": req.line_number,
                    "id": req.req_id,
                    "message": f"Duplicate requirement ID {req.req_id} (first defined at line {defined_ids[req.req_id]}).",
                }
            )
        else:
            defined_ids[req.req_id] = req.line_number

        if req.status != "active":
            tombstone_count += 1
        else:
            active_count += 1
            if req.rfc_keyword is None:
                errors.append(
                    {
                        "code": "SRS_MISSING_RFC2119",
                        "line": req.line_number,
                        "id": req.req_id,
                        "message": f"Requirement {req.req_id} lacks an RFC 2119 keyword (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY).",
                    }
                )
            text_no_code = _INLINE_CODE_RE.sub("", req.text)
            if _SHALL_RE.search(_QUOTED_SHALL_RE.sub("", text_no_code)):
                errors.append(
                    {
                        "code": "SRS_BANNED_SHALL",
                        "line": req.line_number,
                        "id": req.req_id,
                        "message": f"Requirement {req.req_id} uses banned keyword 'shall'; use RFC 2119 'MUST'.",
                    }
                )
            if _PLACEHOLDER_RE.search(text_no_code):
                errors.append(
                    {
                        "code": "SRS_UNFILLED_PLACEHOLDER",
                        "line": req.line_number,
                        "id": req.req_id,
                        "message": f"Requirement {req.req_id} contains an unfilled template placeholder.",
                    }
                )
            if req.word_count > max_words:
                over_word_limit += 1
                warnings.append(
                    {
                        "code": "SRS_WORD_COUNT",
                        "line": req.line_number,
                        "id": req.req_id,
                        "message": f"Requirement {req.req_id} has {req.word_count} words (target <= {max_words}).",
                    }
                )

        if req.prefix in prev_num_by_prefix:
            prev_num, prev_id = prev_num_by_prefix[req.prefix]
            if req.number < prev_num:
                inversions += 1
                warnings.append(
                    {
                        "code": "SRS_NON_MONOTONIC_ORDER",
                        "line": req.line_number,
                        "id": req.req_id,
                        "message": f"Out-of-order ID {req.req_id} appears after {prev_id}.",
                    }
                )
        prev_num_by_prefix[req.prefix] = (req.number, req.req_id)

    # Check broken internal cross-references for prefixes actually used in this SRS
    seen_broken: set[tuple[int, str]] = set()
    for lineno, token in doc.all_body_xrefs:
        prefix = token.rsplit("-", 1)[0]
        if prefix not in defined_prefixes:
            continue
        if token not in defined_ids and (lineno, token) not in seen_broken:
            seen_broken.add((lineno, token))
            errors.append(
                {
                    "code": "SRS_BROKEN_XREF",
                    "line": lineno,
                    "id": token,
                    "message": f"Broken internal cross-reference to undefined requirement {token}.",
                }
            )

    # Check empty leaf sections
    empty_sections = 0
    for sec in doc.sections:
        if sec.level >= 2 and not sec.has_children and not sec.has_non_comment_body:
            empty_sections += 1
            warnings.append(
                {
                    "code": "SRS_EMPTY_SECTION",
                    "line": sec.line_start,
                    "message": f"Empty leaf section '{sec.title}'.",
                }
            )

    return {
        "file": str(srs_path),
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "total_requirements": len(doc.requirements),
            "active_requirements": active_count,
            "deprecated_or_removed": tombstone_count,
            "unique_ids": len(defined_ids),
            "prefixes": sorted(defined_prefixes),
            "error_count": len(errors),
            "warning_count": len(warnings),
            "over_word_limit": over_word_limit,
            "order_inversions": inversions,
            "empty_sections": empty_sections,
        },
    }


def _resolve_contained_srs_path(
    project_base: Path,
    docs_dir: str,
    *,
    reject_target_symlink: bool = False,
) -> Path:
    """!
    @brief Resolve and validate `docs-dir` and `REQUIREMENTS.md` inside `project_base`.
    @param project_base {Path} Project root directory.
    @param docs_dir {str} Project-relative documentation directory.
    @param reject_target_symlink {bool} When True, reject symlink targets/ancestors.
    @return {Path} Strictly contained resolved path to `REQUIREMENTS.md`.
    @throws {ProjectScanError} When `docs_dir` or `REQUIREMENTS.md` escapes `project_base` or violates symlink policy.
    @satisfies SRS-392, SRS-806, SRS-807, SRS-808
    """
    resolve_contained_path(
        project_base,
        docs_dir,
        label="docs-dir",
        allow_project_root=True,
        reject_target_symlink=reject_target_symlink,
    )
    docs_prefix = normalize_relative_dir(docs_dir)
    srs_rel = "REQUIREMENTS.md" if docs_prefix in {"", "."} else f"{docs_prefix}/REQUIREMENTS.md"
    return resolve_contained_path(
        project_base,
        srs_rel,
        label="REQUIREMENTS.md",
        allow_project_root=False,
        reject_target_symlink=reject_target_symlink,
    )


def _walk_supported_files(
    project_base: Path,
    rel_dirs: list[str],
    *,
    exclude_fixtures: bool = False,
) -> list[Path]:
    """!
    @brief Collect supported source/test files under strictly contained project-relative directories.
    @details Delegates to `project_files.collect_project_files`, enforcing SRS-392 containment
      and SRS-181/SRS-814 strict Git versus non-Git enumeration without silent fallback on
      `git ls-files` errors inside Git repositories.
    @param project_base {Path} Project root directory.
    @param rel_dirs {list[str]} Project-relative directory entries.
    @param exclude_fixtures {bool} When True, skip paths containing a `fixtures` directory segment.
    @return {list[Path]} Sorted list of resolved absolute Path objects.
    @throws {ProjectScanError} When a directory escapes `project_base` or `git ls-files` fails.
    @satisfies SRS-181, SRS-392, SRS-814
    """
    return collect_project_files(
        project_base,
        rel_dirs,
        extensions=frozenset(EXT_LANG_MAP.keys()),
        excluded_dirs=_EXCLUDED_WALK_DIRS,
        non_git_excluded_dirs=_EXCLUDED_WALK_DIRS,
        exclude_fixtures=exclude_fixtures,
    )


def _extract_satisfies_from_files(
    files: list[Path],
    project_base: Path,
    *,
    allowed_prefixes: set[str] | None = None,
) -> dict[str, list[str]]:
    """!
    @brief Extract requirement-ID -> symbol/file location pointers from source or test files.
    @details Extracts `@satisfies` / `\\satisfies` references exclusively from real comments
      and Python docstrings (module/class/function/PEP-258 attribute docstrings) via
      `extract_satisfies_by_owner`, skipping string literals and enforcing whole-ID token
      boundaries (SRS-806, SRS-813).
    @param files Absolute paths to scan.
    @param project_base Project root for relative pointer formatting.
    @param allowed_prefixes Optional prefix whitelist (default None: keep all prefixes so unknown-prefix orphans surface in dangling_satisfies).
    @return Mapping `REQ-ID -> ordered unique list of "<rel_path>:<symbol> (L<line>)" pointers`.
    @satisfies SRS-806, SRS-813
    """
    analyzer = SourceAnalyzer()
    resolved_base = project_base.resolve()
    mapping: dict[str, list[str]] = {}

    def _record(req_id: str, pointer: str) -> None:
        prefix = req_id.rsplit("-", 1)[0]
        if allowed_prefixes and prefix not in allowed_prefixes:
            return
        bucket = mapping.setdefault(req_id, [])
        if pointer not in bucket:
            bucket.append(pointer)

    for fpath in files:
        lang = detect_language(str(fpath))
        if not lang:
            continue
        rel_path = Path(os.path.relpath(fpath, resolved_base)).as_posix()
        try:
            with fpath.open("r", encoding="utf-8", errors="replace", newline="") as fh:
                raw_text = fh.read()
        except OSError:
            continue
        try:
            elements = analyzer.analyze(str(fpath), lang)
        except Exception:  # noqa: BLE001
            elements = []

        file_entries, symbol_entries = extract_satisfies_by_owner(
            raw_text, lang, elements
        )
        symbol_ids_in_file: set[str] = set()
        for (sym_name, sym_line), req_ids in symbol_entries.items():
            pointer = f"{rel_path}:{sym_name} (L{sym_line})"
            for req_id in req_ids:
                symbol_ids_in_file.add(req_id)
                _record(req_id, pointer)

        for lineno, req_ids in file_entries:
            pointer = f"{rel_path}:L{lineno}"
            for req_id in req_ids:
                if req_id not in symbol_ids_in_file:
                    _record(req_id, pointer)

    return mapping


def build_traceability_matrix(
    project_base: Path,
    docs_dir: str,
    src_dirs: list[str],
    tests_dir: str | None = None,
) -> dict[str, Any]:
    """!
    @brief Build a deterministic bidirectional traceability matrix between REQUIREMENTS.md, src-dir, and tests-dir.
    @param project_base Project root directory.
    @param docs_dir Project-relative documentation directory.
    @param src_dirs Project-relative source directories.
    @param tests_dir Optional project-relative tests directory.
    @return Structured traceability report dictionary.
    @satisfies SRS-806
    """
    srs_path = _resolve_contained_srs_path(project_base, docs_dir)
    doc = parse_srs_document(srs_path)
    defined_map = {req.req_id: req for req in doc.requirements}

    src_files = _walk_supported_files(project_base, src_dirs, exclude_fixtures=True)
    test_files = (
        _walk_supported_files(project_base, [tests_dir], exclude_fixtures=True)
        if tests_dir
        else []
    )

    src_map = _extract_satisfies_from_files(src_files, project_base)
    test_map = _extract_satisfies_from_files(test_files, project_base)

    rows: list[dict[str, Any]] = []
    uncovered_in_src: list[str] = []
    uncovered_in_tests: list[str] = []
    tombstoned_in_code: list[dict[str, Any]] = []
    active_count = 0
    covered_src = 0
    covered_tests = 0

    for req in doc.requirements:
        src_locs = src_map.get(req.req_id, [])
        test_locs = test_map.get(req.req_id, [])
        rows.append(
            {
                "id": req.req_id,
                "status": req.status,
                "line": req.line_number,
                "section": req.section,
                "src_symbols": src_locs,
                "test_symbols": test_locs,
            }
        )
        if req.status == "active":
            active_count += 1
            if src_locs:
                covered_src += 1
            else:
                uncovered_in_src.append(req.req_id)
            if test_locs:
                covered_tests += 1
            else:
                uncovered_in_tests.append(req.req_id)
        else:
            if src_locs:
                tombstoned_in_code.append({"id": req.req_id, "locations": src_locs})

    all_referenced = sorted(set(src_map.keys()) | set(test_map.keys()))
    dangling_satisfies: list[dict[str, Any]] = []
    for ref_id in all_referenced:
        if ref_id not in defined_map:
            dangling_satisfies.append(
                {
                    "id": ref_id,
                    "src_locations": src_map.get(ref_id, []),
                    "test_locations": test_map.get(ref_id, []),
                }
            )

    src_cov = round((covered_src / active_count) * 100.0, 1) if active_count else 100.0
    test_cov = round((covered_tests / active_count) * 100.0, 1) if active_count else 100.0

    return {
        "srs_file": str(srs_path),
        "stats": {
            "total_requirements": len(doc.requirements),
            "active_requirements": active_count,
            "deprecated_or_removed": len(doc.requirements) - active_count,
            "covered_in_src": covered_src,
            "covered_in_tests": covered_tests,
            "src_coverage_pct": src_cov,
            "test_coverage_pct": test_cov,
            "uncovered_in_src_count": len(uncovered_in_src),
            "uncovered_in_tests_count": len(uncovered_in_tests),
            "dangling_satisfies_count": len(dangling_satisfies),
            "tombstoned_in_code_count": len(tombstoned_in_code),
            "scanned_src_files": len(src_files),
            "scanned_test_files": len(test_files),
        },
        "uncovered_in_src": uncovered_in_src,
        "uncovered_in_tests": uncovered_in_tests,
        "dangling_satisfies": dangling_satisfies,
        "tombstoned_in_code": tombstoned_in_code,
        "requirements": rows,
    }


def compute_impact(
    project_base: Path,
    docs_dir: str,
    src_dirs: list[str],
    tests_dir: str | None,
    req_ids: list[str],
) -> dict[str, Any]:
    """!
    @brief Compute impacted source files, symbols, and test locations for given requirement IDs.
    @param project_base Project root directory.
    @param docs_dir Project-relative documentation directory.
    @param src_dirs Project-relative source directories.
    @param tests_dir Optional project-relative tests directory.
    @param req_ids Requirement IDs to inspect (case-normalized to uppercase).
    @return Impact analysis dictionary.
    @satisfies SRS-807
    """
    srs_path = _resolve_contained_srs_path(project_base, docs_dir)
    doc = parse_srs_document(srs_path)
    req_by_id = {r.req_id: r for r in doc.requirements}
    trace = build_traceability_matrix(project_base, docs_dir, src_dirs, tests_dir)
    trace_by_id = {row["id"]: row for row in trace["requirements"]}

    items: list[dict[str, Any]] = []
    unknown_ids: list[str] = []
    impacted_src_files: set[str] = set()
    impacted_test_files: set[str] = set()

    for raw_id in req_ids:
        rid = raw_id.strip().upper()
        req = req_by_id.get(rid)
        if req is None:
            unknown_ids.append(rid)
            continue
        trow = trace_by_id.get(rid, {})
        src_syms = trow.get("src_symbols", [])
        test_syms = trow.get("test_symbols", [])
        for ptr in src_syms:
            impacted_src_files.add(ptr.split(":", 1)[0])
        for ptr in test_syms:
            impacted_test_files.add(ptr.split(":", 1)[0])
        items.append(
            {
                "id": rid,
                "status": req.status,
                "line": req.line_number,
                "section": req.section,
                "text": req.text,
                "cross_refs": req.cross_refs,
                "src_symbols": src_syms,
                "test_symbols": test_syms,
            }
        )

    return {
        "requested_ids": [r.strip().upper() for r in req_ids],
        "unknown_ids": unknown_ids,
        "impacted_src_files": sorted(impacted_src_files),
        "impacted_test_files": sorted(impacted_test_files),
        "items": items,
    }


def diff_srs_against_git(
    project_base: Path,
    docs_dir: str,
    src_dirs: list[str],
    tests_dir: str | None = None,
    *,
    base_ref: str = "HEAD",
) -> dict[str, Any]:
    """!
    @brief Diff current REQUIREMENTS.md against a git ref and map changed IDs to impacted code/tests.
    @param project_base Project root directory.
    @param docs_dir Project-relative documentation directory.
    @param src_dirs Project-relative source directories.
    @param tests_dir Optional project-relative tests directory.
    @param base_ref Git ref to compare against (default `HEAD`).
    @return Diff and impact report dictionary.
    @satisfies SRS-807
    """
    srs_path = _resolve_contained_srs_path(project_base, docs_dir)
    current_doc = parse_srs_document(srs_path)

    # Resolve git root & path of REQUIREMENTS.md relative to git root
    git_root_proc = subprocess.run(  # nosec B603 B607
        ["git", "-C", str(project_base), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    if git_root_proc.returncode != 0:
        raise ValueError(f"Directory {project_base} is not inside a git repository.")
    git_root = Path(git_root_proc.stdout.strip()).resolve()
    rel_srs = srs_path.relative_to(git_root).as_posix()

    verify_proc = subprocess.run(  # nosec B603 B607
        [
            "git",
            "-C",
            str(git_root),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{base_ref}^{{commit}}",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    if verify_proc.returncode != 0:
        raise ValueError(f"Invalid or nonexistent git base ref: {base_ref!r}")

    show_proc = subprocess.run(  # nosec B603 B607
        ["git", "-C", str(git_root), "show", f"{base_ref}:{rel_srs}"],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if show_proc.returncode != 0:
        base_doc = parse_srs_text("", path=srs_path)
    else:
        base_doc = parse_srs_text(show_proc.stdout, path=srs_path)

    base_map = {r.req_id: r for r in base_doc.requirements}
    curr_map = {r.req_id: r for r in current_doc.requirements}

    added = [rid for rid in curr_map if rid not in base_map]
    removed = [rid for rid in base_map if rid not in curr_map]
    modified = [
        rid
        for rid in curr_map
        if rid in base_map and curr_map[rid].text != base_map[rid].text
    ]

    trace = build_traceability_matrix(project_base, docs_dir, src_dirs, tests_dir)
    trace_by_id = {row["id"]: row for row in trace["requirements"]}
    dangling_by_id = {row["id"]: row for row in trace["dangling_satisfies"]}

    impacted_src_files: set[str] = set()
    impacted_test_files: set[str] = set()
    changed_details: list[dict[str, Any]] = []
    for kind, id_list in (("added", added), ("modified", modified), ("removed", removed)):
        for rid in id_list:
            if rid in trace_by_id:
                trow = trace_by_id[rid]
                src_syms = trow.get("src_symbols", [])
                test_syms = trow.get("test_symbols", [])
            elif rid in dangling_by_id:
                drow = dangling_by_id[rid]
                src_syms = drow.get("src_locations", [])
                test_syms = drow.get("test_locations", [])
            else:
                src_syms = []
                test_syms = []
            for ptr in src_syms:
                impacted_src_files.add(ptr.split(":", 1)[0])
            for ptr in test_syms:
                impacted_test_files.add(ptr.split(":", 1)[0])
            changed_details.append(
                {
                    "change": kind,
                    "id": rid,
                    "before": base_map[rid].text if rid in base_map else None,
                    "after": curr_map[rid].text if rid in curr_map else None,
                    "src_symbols": src_syms,
                    "test_symbols": test_syms,
                }
            )

    return {
        "base_ref": base_ref,
        "srs_file": str(srs_path),
        "added": added,
        "modified": modified,
        "removed": removed,
        "impacted_src_files": sorted(impacted_src_files),
        "impacted_test_files": sorted(impacted_test_files),
        "changes": changed_details,
    }


def renumber_srs(
    project_base: Path,
    docs_dir: str,
    src_dirs: list[str],
    tests_dir: str | None = None,
    *,
    apply: bool = False,
    update_code: bool = False,
    preserve_prefixes: bool = True,
) -> dict[str, Any]:
    """!
    @brief Deterministically renumber requirement IDs in REQUIREMENTS.md and optionally synchronize code/test `@satisfies` tags.
    @details Validates uniqueness and cross-reference integrity before building a simultaneous swap-safe old->new mapping. Preserves all text outside requirement IDs and cross-references byte-for-byte.
    @param project_base Project root directory.
    @param docs_dir Project-relative documentation directory.
    @param src_dirs Project-relative source directories.
    @param tests_dir Optional project-relative tests directory.
    @param apply When True, writes updated REQUIREMENTS.md to disk (otherwise dry-run).
    @param update_code When True (with `apply=True`), updates matching requirement IDs inside `@satisfies` lines across src_dirs and tests_dir.
    @param preserve_prefixes When True, renumbers each prefix sequence independently; when False, normalizes to the dominant prefix.
    @return Renumbering report dictionary with `mapping`, `changed_count`, `applied`, and `updated_files`.
    @throws ValueError When duplicate IDs or broken internal cross-references exist in REQUIREMENTS.md.
    @satisfies SRS-808
    """
    srs_path = _resolve_contained_srs_path(
        project_base, docs_dir, reject_target_symlink=apply
    )
    with srs_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        raw_text = fh.read()
    doc = parse_srs_text(raw_text, path=srs_path)

    seen_ids: set[str] = set()
    duplicates: list[str] = []
    for req in doc.requirements:
        if req.req_id in seen_ids:
            duplicates.append(req.req_id)
        seen_ids.add(req.req_id)
    if duplicates:
        raise ValueError(
            f"Cannot renumber REQUIREMENTS.md with duplicate IDs: {', '.join(sorted(set(duplicates)))}"
        )

    defined_prefixes = {req.prefix for req in doc.requirements}
    broken_xrefs = sorted(
        {
            token
            for _, token in doc.all_body_xrefs
            if token.rsplit("-", 1)[0] in defined_prefixes and token not in seen_ids
        }
    )
    if broken_xrefs:
        raise ValueError(
            f"Cannot renumber REQUIREMENTS.md with broken cross-references: {', '.join(broken_xrefs)}"
        )

    mapping: dict[str, str] = {}
    if preserve_prefixes:
        counters: dict[str, int] = {}
        widths: dict[str, int] = {}
        for req in doc.requirements:
            widths[req.prefix] = max(widths.get(req.prefix, 3), req.width)
        for req in doc.requirements:
            counters[req.prefix] = counters.get(req.prefix, 0) + 1
            new_id = f"{req.prefix}-{counters[req.prefix]:0{widths[req.prefix]}d}"
            mapping[req.req_id] = new_id
    else:
        prefix_counts: dict[str, int] = {}
        max_width = 3
        for req in doc.requirements:
            prefix_counts[req.prefix] = prefix_counts.get(req.prefix, 0) + 1
            max_width = max(max_width, req.width)
        dominant_prefix = (
            max(prefix_counts.items(), key=lambda item: (item[1], item[0]))[0]
            if prefix_counts
            else "REQ"
        )
        width = max(max_width, len(str(len(doc.requirements))))
        for idx, req in enumerate(doc.requirements, start=1):
            mapping[req.req_id] = f"{dominant_prefix}-{idx:0{width}d}"

    changed_mapping = {old: new for old, new in mapping.items() if old != new}
    updated_files: list[str] = []

    if apply and changed_mapping:
        # Simultaneous replacement with whole-ID token boundaries prevents swap collisions
        # and avoids matching IDs embedded inside longer hyphenated/underscored identifiers.
        pattern = re.compile(
            r"(?<![A-Za-z0-9_-])("
            + "|".join(re.escape(k) for k in sorted(changed_mapping, key=len, reverse=True))
            + r")(?![A-Za-z0-9_-])"
        )
        srs_lines_out: list[str] = []
        active_fence: tuple[str, int] | None = None
        for raw_line in raw_text.splitlines(keepends=True):
            is_fence_line, active_fence = _update_fence_state(
                raw_line.strip(), active_fence
            )
            if is_fence_line or active_fence is not None:
                srs_lines_out.append(raw_line)
            else:
                srs_lines_out.append(
                    pattern.sub(lambda m: changed_mapping[m.group(1)], raw_line)
                )
        new_srs_text = "".join(srs_lines_out)
        if new_srs_text != raw_text:
            with srs_path.open("w", encoding="utf-8", newline="") as fh:
                fh.write(new_srs_text)
            updated_files.append(Path(os.path.relpath(srs_path, project_base.resolve())).as_posix())

        if update_code:
            targets = _walk_supported_files(project_base, src_dirs, exclude_fixtures=True)
            if tests_dir:
                targets.extend(_walk_supported_files(project_base, [tests_dir], exclude_fixtures=True))
            for fpath in sorted(set(targets)):
                lang = detect_language(str(fpath))
                if not lang:
                    continue
                try:
                    with fpath.open("r", encoding="utf-8", newline="") as fh:
                        content = fh.read()
                except (OSError, UnicodeDecodeError):
                    continue
                if "@satisfies" not in content and "\\satisfies" not in content:
                    continue
                replace_spans: list[tuple[int, int]] = []
                for comment_span in extract_comment_spans(content, lang):
                    replace_spans.extend(find_satisfies_value_spans(comment_span))
                if not replace_spans:
                    continue
                replace_spans.sort()
                chunks: list[str] = []
                cursor = 0
                file_changed = False
                for v_start, v_end in replace_spans:
                    if v_start < cursor:
                        continue
                    chunks.append(content[cursor:v_start])
                    original_slice = content[v_start:v_end]
                    replaced_slice = pattern.sub(
                        lambda m: changed_mapping[m.group(1)], original_slice
                    )
                    if replaced_slice != original_slice:
                        file_changed = True
                    chunks.append(replaced_slice)
                    cursor = v_end
                chunks.append(content[cursor:])
                if file_changed:
                    rel_target = Path(
                        os.path.relpath(fpath, project_base.resolve())
                    ).as_posix()
                    safe_target = resolve_contained_path(
                        project_base,
                        rel_target,
                        label="source file",
                        allow_project_root=False,
                        reject_target_symlink=True,
                    )
                    with safe_target.open("w", encoding="utf-8", newline="") as fh:
                        fh.write("".join(chunks))
                    updated_files.append(rel_target)

    return {
        "srs_file": str(srs_path),
        "total_requirements": len(doc.requirements),
        "changed_count": len(changed_mapping),
        "applied": apply,
        "code_updated": apply and update_code,
        "preserve_prefixes": preserve_prefixes,
        "updated_files": updated_files,
        "mapping": mapping,
    }


def build_project_context(
    project_base: Path,
    git_base: Path | None,
    config: dict[str, Any],
    templates_path: Path,
    guidelines_path: Path,
    *,
    cli_version: str | None = None,
    prompts_version: str | None = None,
    workflow_protocols: Sequence[str] | None = None,
) -> dict[str, Any]:
    """!
    @brief Build dynamic resolved project context payload for global LLM skills.
    @details Resolves git root (auto-detected if omitted), configured docs/src/tests paths,
      detected project programming languages, language-filtered guideline paths, canonical
      documentation presence/line counts, CLI version, normalized bundled prompts version,
      and supported workflow protocol versions without mutating disk or bundled resources.
      Complexity: O(N) over N source files. Side effects: none (read-only).
    @param project_base {Path} Resolved project base directory.
    @param git_base {Path | None} Optional explicit git base directory.
    @param config {dict[str, Any]} Effective project configuration mapping (`docs-dir`, `src-dir`, `tests-dir`).
    @param templates_path {Path} Packaged templates directory path.
    @param guidelines_path {Path} Packaged guidelines directory path.
    @param cli_version {str | None} Optional CLI version override; defaults to package `__version__`.
    @param prompts_version {str | None} Optional prompts version override; defaults to `load_prompts_version()`.
    @param workflow_protocols {Sequence[str] | None} Optional supported protocol list; defaults to `SUPPORTED_WORKFLOW_PROTOCOLS`.
    @return {dict[str, Any]} JSON-serializable context dictionary.
    @satisfies SRS-803, SRS-819
    """
    resolved_prj = project_base.resolve()
    resolved_git: str | None = str(git_base.resolve()) if git_base is not None else None
    if resolved_git is None:
        try:
            proc = subprocess.run(  # nosec B603 B607
                ["git", "-C", str(resolved_prj), "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                check=False,
                timeout=10,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                resolved_git = str(Path(proc.stdout.strip()).resolve())
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            resolved_git = None

    docs_dir_raw = str(config.get("docs-dir", "usereq/docs"))
    raw_src = config.get("src-dir", ["src"])
    src_dirs_raw = [str(s) for s in (raw_src if isinstance(raw_src, list) else [raw_src])]
    tests_dir_raw = str(config.get("tests-dir", "tests"))

    conf_path = resolve_contained_path(
        resolved_prj,
        ".usereq.conf",
        label=".usereq.conf",
        allow_project_root=False,
        reject_target_symlink=False,
    )
    docs_root = resolve_contained_path(
        resolved_prj,
        docs_dir_raw,
        label="docs-dir",
        allow_project_root=True,
        reject_target_symlink=False,
    )
    docs_dir = docs_root.relative_to(resolved_prj).as_posix()
    src_dirs: list[str] = []
    for raw_s in src_dirs_raw:
        resolved_s = resolve_contained_path(
            resolved_prj,
            raw_s,
            label="src-dir",
            allow_project_root=True,
            reject_target_symlink=False,
        )
        src_dirs.append(resolved_s.relative_to(resolved_prj).as_posix())
    tests_root = resolve_contained_path(
        resolved_prj,
        tests_dir_raw,
        label="tests-dir",
        allow_project_root=True,
        reject_target_symlink=False,
    )
    tests_dir = tests_root.relative_to(resolved_prj).as_posix()

    src_files = _walk_supported_files(resolved_prj, src_dirs, exclude_fixtures=True)
    detected_langs: set[str] = set()
    for fpath in src_files:
        lang = detect_language(str(fpath))
        if lang:
            detected_langs.add(lang)

    # Filter guidelines to RFC2119 + only style guides matching detected project languages
    relevant_guidelines: list[str] = []
    rfc_file = guidelines_path / "RFC2119.md"
    if rfc_file.is_file():
        relevant_guidelines.append(str(rfc_file))
    for lang in sorted(detected_langs):
        gname = _LANG_TO_GUIDELINE_FILE.get(lang)
        if gname:
            gpath = guidelines_path / gname
            if gpath.is_file() and str(gpath) not in relevant_guidelines:
                relevant_guidelines.append(str(gpath))

    docs_files: dict[str, dict[str, Any]] = {}
    for fname in ("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md", "FLOWCHART.md"):
        rel_doc = fname if docs_dir in {"", "."} else f"{docs_dir}/{fname}"
        fpath = resolve_contained_path(
            resolved_prj,
            rel_doc,
            label=fname,
            allow_project_root=False,
            reject_target_symlink=False,
        )
        if fpath.is_file():
            try:
                line_count = sum(1 for _ in fpath.open("r", encoding="utf-8", errors="replace"))
            except OSError:
                line_count = 0
            docs_files[fname] = {"exists": True, "path": str(fpath), "lines": line_count}
        else:
            docs_files[fname] = {"exists": False, "path": str(fpath), "lines": 0}

    resolved_cli_version = cli_version if cli_version is not None else (_PACKAGE_VERSION or "unknown")
    resolved_prompts_version = (
        prompts_version if prompts_version is not None else load_prompts_version()
    )
    resolved_protocols = (
        list(workflow_protocols)
        if workflow_protocols is not None
        else list(SUPPORTED_WORKFLOW_PROTOCOLS)
    )

    return {
        "prj_base": str(resolved_prj),
        "git_base": resolved_git,
        "config_file": str(conf_path),
        "config_exists": conf_path.is_file(),
        "docs_dir": docs_dir,
        "src_dirs": src_dirs,
        "tests_dir": tests_dir,
        "templates_dir": str(templates_path),
        "guidelines_dir": str(guidelines_path),
        "languages": sorted(detected_langs),
        "guidelines_files": relevant_guidelines,
        "docs_files": docs_files,
        "source_file_count": len(src_files),
        "cli_version": resolved_cli_version,
        "prompts_version": resolved_prompts_version,
        "workflow_protocols": resolved_protocols,
    }


def init_project(
    project_base: Path,
    templates_path: Path,
    *,
    docs_dir: str | None = None,
    src_dirs: list[str] | None = None,
    tests_dir: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """!
    @brief Bootstrap a project for SRS-driven development with sparse `.usereq.conf` and SRS template.
    @details Auto-detects existing source/test/docs directories when not explicitly specified,
      writes a clean minimal `.usereq.conf` containing only project directory overrides when
      absent or `force=True`, respects an already-configured `docs-dir` (and `src-dir` /
      `tests-dir`) from an existing `.usereq.conf` when `force=False`, creates `docs_dir`,
      and seeds `REQUIREMENTS.md` from `Requirements_Template.md` if absent (or when
      `force=True`). Rejects invalid JSON or non-object `.usereq.conf` when `force=False`
      without mutating disk (SRS-799, SRS-804).
    @param project_base {Path} Project root directory.
    @param templates_path {Path} Packaged templates directory path.
    @param docs_dir {Optional[str]} Optional explicit docs directory override.
    @param src_dirs {Optional[list[str]]} Optional explicit source directories override.
    @param tests_dir {Optional[str]} Optional explicit tests directory override.
    @param force {bool} When True, overwrite existing `.usereq.conf` and `REQUIREMENTS.md`.
    @return {dict[str, Any]} Summary dict of created/existing artifacts.
    @throws {ValueError} When `project_base` is missing or existing `.usereq.conf` is invalid/non-object.
    @satisfies SRS-788, SRS-799, SRS-804
    """
    resolved_prj = project_base.resolve()
    if not resolved_prj.is_dir():
        raise ValueError(f"Project base directory does not exist: {resolved_prj}")

    conf_path = resolve_contained_path(
        resolved_prj,
        ".usereq.conf",
        label=".usereq.conf",
        allow_project_root=False,
        reject_target_symlink=True,
    )
    existing_cfg: dict[str, Any] = {}
    if conf_path.exists() and not force:
        if not conf_path.is_file():
            raise ValueError(f"Project configuration path is not a file: {conf_path}")
        try:
            parsed = json.loads(conf_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"Invalid project configuration file {conf_path}: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ValueError(
                f"Project configuration file {conf_path} must contain a JSON object"
            )
        existing_cfg = parsed

    # Resolve directories: explicit override > existing .usereq.conf (when not force) > auto-detect
    if docs_dir is not None:
        raw_chosen_docs = docs_dir
    else:
        raw_existing_docs = existing_cfg.get("docs-dir")
        if isinstance(raw_existing_docs, str) and raw_existing_docs.strip():
            raw_chosen_docs = raw_existing_docs
        elif (resolved_prj / "docs" / "REQUIREMENTS.md").is_file():
            raw_chosen_docs = "docs"
        else:
            raw_chosen_docs = "usereq/docs"
    docs_root = resolve_contained_path(
        resolved_prj,
        raw_chosen_docs,
        label="docs-dir",
        allow_project_root=True,
        reject_target_symlink=True,
    )
    chosen_docs = docs_root.relative_to(resolved_prj).as_posix()

    raw_chosen_src: list[str]
    if src_dirs is not None:
        raw_chosen_src = list(src_dirs)
    else:
        raw_existing_src = existing_cfg.get("src-dir")
        if isinstance(raw_existing_src, list) and raw_existing_src:
            raw_chosen_src = [str(s) for s in raw_existing_src]
        elif isinstance(raw_existing_src, str) and raw_existing_src.strip():
            raw_chosen_src = [raw_existing_src]
        else:
            detected_src = [
                d for d in ("src", "lib", "app", "pkg") if (resolved_prj / d).is_dir()
            ]
            raw_chosen_src = detected_src or ["src"]
    if not raw_chosen_src:
        raise ValueError("src-dir must contain at least one relative directory path.")
    chosen_src = []
    for raw_s in raw_chosen_src:
        resolved_s = resolve_contained_path(
            resolved_prj,
            raw_s,
            label="src-dir",
            allow_project_root=True,
            reject_target_symlink=True,
        )
        chosen_src.append(resolved_s.relative_to(resolved_prj).as_posix())

    if tests_dir is not None:
        raw_chosen_tests = tests_dir
    else:
        raw_existing_tests = existing_cfg.get("tests-dir")
        if isinstance(raw_existing_tests, str) and raw_existing_tests.strip():
            raw_chosen_tests = raw_existing_tests
        else:
            raw_chosen_tests = next(
                (d for d in ("tests", "test", "spec") if (resolved_prj / d).is_dir()),
                "tests",
            )
    tests_root = resolve_contained_path(
        resolved_prj,
        raw_chosen_tests,
        label="tests-dir",
        allow_project_root=True,
        reject_target_symlink=True,
    )
    chosen_tests = tests_root.relative_to(resolved_prj).as_posix()

    srs_rel = (
        "REQUIREMENTS.md"
        if chosen_docs in {"", "."}
        else f"{chosen_docs}/REQUIREMENTS.md"
    )
    srs_path = resolve_contained_path(
        resolved_prj,
        srs_rel,
        label="REQUIREMENTS.md",
        allow_project_root=False,
        reject_target_symlink=True,
    )

    created: list[str] = []
    skipped: list[str] = []

    if not conf_path.exists() or force:
        payload = {
            "docs-dir": chosen_docs,
            "src-dir": chosen_src,
            "tests-dir": chosen_tests,
        }
        conf_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        created.append(str(conf_path))
    else:
        skipped.append(str(conf_path))

    docs_root.mkdir(parents=True, exist_ok=True)
    if not srs_path.exists() or force:
        template_file = templates_path / "Requirements_Template.md"
        if template_file.is_file():
            tpl_text = template_file.read_text(encoding="utf-8")
            tpl_text = tpl_text.replace("{{project name}}", resolved_prj.name)
        else:
            tpl_text = f"# {resolved_prj.name} Requirements\n\n## 1. Introduction\n"
        srs_path.write_text(tpl_text, encoding="utf-8")
        created.append(str(srs_path))
    else:
        skipped.append(str(srs_path))

    return {
        "prj_base": str(resolved_prj),
        "docs_dir": chosen_docs,
        "src_dirs": chosen_src,
        "tests_dir": chosen_tests,
        "created": created,
        "skipped": skipped,
    }


def format_lint_text(report: dict[str, Any]) -> str:
    """!
    @brief Render an `srs-lint` report as concise human/LLM-readable text.
    @details Formats file path, pass/fail status with requirement and finding counts,
      all error diagnostics, and up to 50 warning diagnostics with overflow notice.
      Complexity: O(E + min(W, 50)). Side effects: none.
    @param report {dict[str, Any]} Structured lint report produced by `lint_srs_document`.
    @return {str} Multi-line plain-text summary of the lint report.
    @satisfies SRS-805
    """
    stats = report["stats"]
    lines = [
        f"SRS Lint: {report['file']}",
        (
            f"Status: {'OK' if report['ok'] else 'FAIL'} "
            f"(requirements={stats['total_requirements']}, active={stats['active_requirements']}, "
            f"errors={stats['error_count']}, warnings={stats['warning_count']})"
        ),
    ]
    if report["errors"]:
        lines.append("\nErrors:")
        for err in report["errors"]:
            lines.append(f"  - L{err['line']} [{err['code']}] {err['message']}")
    if report["warnings"]:
        lines.append("\nWarnings:")
        for warn in report["warnings"][:50]:
            lines.append(f"  - L{warn['line']} [{warn['code']}] {warn['message']}")
        if len(report["warnings"]) > 50:
            lines.append(f"  ... ({len(report['warnings']) - 50} more warnings; use --json for full list)")
    return "\n".join(lines)


def format_trace_text(report: dict[str, Any], *, summary_only: bool = False) -> str:
    """!
    @brief Render a `trace` report as concise text or full traceability table.
    """
    st = report["stats"]
    lines = [
        f"SRS Traceability: {report['srs_file']}",
        f"Active requirements: {st['active_requirements']} (total={st['total_requirements']}, removed/deprecated={st['deprecated_or_removed']})",
        f"Source coverage: {st['covered_in_src']}/{st['active_requirements']} ({st['src_coverage_pct']}%) across {st['scanned_src_files']} src files",
        f"Test coverage:   {st['covered_in_tests']}/{st['active_requirements']} ({st['test_coverage_pct']}%) across {st['scanned_test_files']} test files",
        f"Dangling @satisfies: {st['dangling_satisfies_count']} | Tombstoned in code: {st['tombstoned_in_code_count']}",
    ]
    if report["dangling_satisfies"]:
        lines.append("\nDangling @satisfies (not in REQUIREMENTS.md):")
        for item in report["dangling_satisfies"]:
            locs = ", ".join(item["src_locations"] + item["test_locations"])
            lines.append(f"  - {item['id']}: {locs}")
    if report["tombstoned_in_code"]:
        lines.append("\nTombstoned/removed requirements still referenced in code:")
        for item in report["tombstoned_in_code"]:
            lines.append(f"  - {item['id']}: {', '.join(item['locations'])}")
    if summary_only:
        if report["uncovered_in_src"]:
            preview = ", ".join(report["uncovered_in_src"][:20])
            suffix = f" ... (+{len(report['uncovered_in_src']) - 20} more)" if len(report["uncovered_in_src"]) > 20 else ""
            lines.append(f"\nUncovered in src ({len(report['uncovered_in_src'])}): {preview}{suffix}")
        return "\n".join(lines)

    lines.append("\n| Requirement ID | Status | Source Symbols | Test Symbols |")
    lines.append("|---|---|---|---|")
    for row in report["requirements"]:
        src_str = ", ".join(f"`{s}`" for s in row["src_symbols"]) or "-"
        tst_str = ", ".join(f"`{t}`" for t in row["test_symbols"]) or "-"
        lines.append(f"| **{row['id']}** | {row['status']} | {src_str} | {tst_str} |")
    return "\n".join(lines)
