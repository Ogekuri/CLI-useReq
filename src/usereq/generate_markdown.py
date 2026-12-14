#!/usr/bin/env python3
"""!
@file generate_markdown.py
@brief Generate concatenated markdown from arbitrary source files.
@details Analyzes each input file with source_analyzer and produces a single markdown output concatenating all results. Prints pack summary to stderr.
@author GitHub Copilot
@version 0.0.70
"""

import os
import re
import sys
from pathlib import Path

from .source_analyzer import (
    ElementType,
    SourceAnalyzer,
    _collect_element_doxygen_fields,
    _collect_file_level_doxygen_fields,
    format_markdown,
)

# Map file extensions to languages
EXT_LANG_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".tsx": "typescript",
    ".rs": "rust",
    ".go": "go",
    ".c": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".java": "java",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".kt": "kotlin",
    ".scala": "scala",
    ".lua": "lua",
    ".sh": "shell",
    ".pl": "perl",
    ".pm": "perl",
    ".hs": "haskell",
    ".zig": "zig",
    ".ex": "elixir",
    ".exs": "elixir",
    ".cs": "csharp",
}
"""! @brief Extension-to-language normalization map for markdown generation."""


def detect_language(filepath: str) -> str | None:
    """! @brief Detect language from file extension.
    @param filepath Path to the source file.
    @return Language identifier string or None if unknown.
    @details Uses EXT_LANG_MAP for extension lookup (case-insensitive).
    """
    _, ext = os.path.splitext(filepath)
    return EXT_LANG_MAP.get(ext.lower())


def _format_output_path(filepath: str, output_base: Path | None) -> str:
    """!
    @brief Build the markdown-visible path for one source file.
        @param filepath Absolute or relative source file path.
        @param output_base Project-home base used to relativize output paths.
        @return Original filepath when output_base is None; otherwise POSIX relative path from output_base.
    @details Implements the _format_output_path function behavior with deterministic control flow.
    """
    if output_base is None:
        return filepath
    absolute_path = Path(filepath).resolve()
    return Path(os.path.relpath(absolute_path, output_base)).as_posix()


_REQ_ID_TOKEN_RE = re.compile(r"(?<![A-Z0-9-])([A-Z]{2,10}(?:-[A-Z]{2,10})*-\d{1,6})\b")
"""! @brief Pattern matching requirement ID tokens inside `@satisfies` values."""


def _format_compact_file_markdown(
    elements: list,
    display_path: str,
    spec_name: str,
    total_lines: int,
) -> str:
    """! @brief Format one analyzed file in token-efficient compact table layout.
    @details Emits a concise single-line header plus one Markdown table row per symbol containing symbol name, kind, line span, `@brief` summary (<=120 chars), and `@satisfies` IDs, cutting token footprint by ~75% compared to verbose per-tag Doxygen rendering.
    @param elements Enriched SourceElement list for one file.
    @param display_path Relative or display path for the file.
    @param spec_name Display language name.
    @param total_lines Total line count of the file.
    @return Compact Markdown section string.
    @satisfies SRS-813
    """
    skip_types = (
        ElementType.COMMENT_SINGLE,
        ElementType.COMMENT_MULTI,
        ElementType.IMPORT,
        ElementType.DECORATOR,
    )
    defs = sorted(
        [e for e in elements if e.element_type not in skip_types],
        key=lambda e: e.line_start,
    )
    out = [
        f"# {os.path.basename(display_path)} | {spec_name} | {total_lines}L | {len(defs)} symbols",
        f"> Path: `{display_path}`",
        "",
    ]
    if defs:
        out.append("| Symbol | Kind | Lines | Brief | Satisfies |")
        out.append("|---|---|---|---|---|")
        for elem in defs:
            dox = _collect_element_doxygen_fields(elem)
            brief = dox.get("brief", [""])[0].replace("|", "\\|").replace("\n", " ")
            if len(brief) > 120:
                brief = brief[:117] + "..."
            req_ids: list[str] = []
            for sat in dox.get("satisfies", []):
                for token in _REQ_ID_TOKEN_RE.findall(sat):
                    if token not in req_ids:
                        req_ids.append(token)
            satisfies_str = ", ".join(req_ids)
            name = (elem.name or "").replace("|", "\\|")
            loc = (
                f"L{elem.line_start}"
                if elem.line_start == elem.line_end
                else f"L{elem.line_start}-L{elem.line_end}"
            )
            out.append(f"| `{name}` | {elem.type_label.lower()} | {loc} | {brief} | {satisfies_str} |")
    return "\n".join(out)


def _format_traceability_index(srs_map: dict[str, list[str]]) -> str:
    """! @brief Format a reverse SRS-ID to symbol/file traceability index table.
    @param srs_map Mapping from requirement ID to ordered unique symbol pointers.
    @return Markdown section string, or empty string when `srs_map` is empty.
    @satisfies SRS-813
    """
    if not srs_map:
        return ""
    lines = [
        "## Traceability Index (SRS -> Symbols)",
        "",
        "| Requirement ID | Symbols |",
        "|---|---|",
    ]
    for req_id in sorted(srs_map.keys()):
        pointers = ", ".join(f"`{ptr}`" for ptr in srs_map[req_id])
        lines.append(f"| **{req_id}** | {pointers} |")
    return "\n".join(lines)


def generate_markdown(
    filepaths: list[str],
    verbose: bool = False,
    output_base: Path | None = None,
    *,
    detail: str = "full",
    include_traceability_index: bool = False,
) -> str:
    """! @brief Analyze source files and return concatenated markdown.
    @param filepaths List of source file paths to analyze.
    @param verbose If True, emits progress status messages on stderr.
    @param output_base Project-home base used to render file paths in markdown as relative paths.
    @param detail Rendering density: `"full"` (default) or `"compact"` (~75% fewer tokens).
    @param include_traceability_index When True, appends a reverse `SRS-ID -> Symbols` index table.
    @return Concatenated markdown string with all file analyses.
    @throws ValueError If no valid source files are found or `detail` is invalid.
    @details Iterates through files, detecting language, analyzing constructs, and formatting output. Disables legacy comment/exit annotation traces in rendered markdown, emitting only construct references plus Doxygen field bullets when available.
    @satisfies SRS-813
    """
    if detail not in ("full", "compact"):
        raise ValueError(f"Unsupported detail mode: {detail!r} (expected 'full' or 'compact')")

    analyzer = SourceAnalyzer()
    md_parts = []
    srs_map: dict[str, list[str]] = {}
    ok_count = 0
    fail_count = 0
    resolved_output_base = output_base.resolve() if output_base is not None else None

    for fpath in filepaths:
        if not os.path.isfile(fpath):
            if verbose:
                print(f"  SKIP  {fpath} (file not found)", file=sys.stderr)
            continue

        lang = detect_language(fpath)
        if not lang:
            if verbose:
                print(f"  SKIP  {fpath} (unsupported extension)", file=sys.stderr)
            continue

        try:
            elements = analyzer.analyze(fpath, lang)
            lang_key = lang.lower().strip().lstrip(".")
            spec = analyzer.specs[lang_key]
            analyzer.enrich(elements, lang_key, filepath=fpath)

            with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                total_lines = sum(1 for _ in f)

            display_path = _format_output_path(fpath, resolved_output_base)

            if include_traceability_index:
                file_dox = _collect_file_level_doxygen_fields(elements)
                for sat in file_dox.get("satisfies", []):
                    for req_id in _REQ_ID_TOKEN_RE.findall(sat):
                        ptr = f"{display_path} (file)"
                        bucket = srs_map.setdefault(req_id, [])
                        if ptr not in bucket:
                            bucket.append(ptr)
                for elem in elements:
                    if elem.element_type in (
                        ElementType.COMMENT_SINGLE,
                        ElementType.COMMENT_MULTI,
                        ElementType.IMPORT,
                        ElementType.DECORATOR,
                    ):
                        continue
                    elem_dox = _collect_element_doxygen_fields(elem)
                    for sat in elem_dox.get("satisfies", []):
                        for req_id in _REQ_ID_TOKEN_RE.findall(sat):
                            ptr = f"{display_path}:{elem.name} (L{elem.line_start})"
                            bucket = srs_map.setdefault(req_id, [])
                            if ptr not in bucket:
                                bucket.append(ptr)

            if detail == "compact":
                md_output = _format_compact_file_markdown(
                    elements,
                    display_path,
                    spec.name,
                    total_lines,
                )
            else:
                md_output = format_markdown(
                    elements,
                    display_path,
                    lang_key,
                    spec.name,
                    total_lines,
                    include_legacy_annotations=False,
                )

            md_parts.append(md_output)
            ok_count += 1
            if verbose:
                print(f"  OK    {fpath}", file=sys.stderr)

        except Exception as e:  # noqa: BLE001 -- per-file resilience guard
            if verbose:
                print(f"  FAIL  {fpath} ({e})", file=sys.stderr)
            fail_count += 1

    if not md_parts:
        raise ValueError("No valid source files processed")

    if include_traceability_index and srs_map:
        trace_section = _format_traceability_index(srs_map)
        if trace_section:
            md_parts.append(trace_section)

    if verbose:
        print(f"\n  Processed: {ok_count} ok, {fail_count} failed",
              file=sys.stderr)

    return "\n\n---\n\n".join(md_parts)


def main():
    """!
    @brief Execute the standalone markdown generation CLI command.
        @details Expects file paths as command-line arguments. Prints generated markdown to stdout.
    @return {None} Function return value.
    """
    if len(sys.argv) < 2:
        print("Usage: python generate_markdown.py file1 [file2 ...]",
              file=sys.stderr)
        sys.exit(1)

    try:
        md = generate_markdown(sys.argv[1:])
        print(md)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
