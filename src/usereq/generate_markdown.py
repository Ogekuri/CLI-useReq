#!/usr/bin/env python3
"""!
@file generate_markdown.py
@brief Generate concatenated markdown from arbitrary source files.
@details Analyzes each input file with source_analyzer and produces a single markdown output concatenating all results. Prints pack summary to stderr.
@author GitHub Copilot
@version 0.0.70
"""

import ast
import io
import os
import re
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

from .source_analyzer import (
    ElementType,
    SourceAnalyzer,
    _collect_element_doxygen_fields,
    build_language_specs,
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
    ".v": "verilog",
    ".vh": "verilog",
    ".sv": "systemverilog",
    ".svh": "systemverilog",
    ".sva": "systemverilog",
    ".vhd": "vhdl",
    ".vhdl": "vhdl",
}
"""! @brief Extension-to-language normalization map for markdown generation.
@satisfies SRS-131, SRS-833, SRS-853
"""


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


_REQ_ID_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_-])([A-Z]{2,10}(?:-[A-Z]{2,10})*-\d{1,6})(?![A-Za-z0-9_-])"
)
"""! @brief Pattern matching whole requirement ID tokens inside `@satisfies` values."""

_INLINE_BACKTICK_RE = re.compile(r"`[^`\n]*`")
_DOXYGEN_TAG_SCAN_RE = re.compile(
    r"(?<![\w@\\`])(?:@|\\)([A-Za-z_][\w-]*)(?:\[[^\]]+\])?(?![\w-])"
)
_FILE_TAG_RE = re.compile(r"(?<![\w@\\`])(?:@|\\)file(?![\w-])", re.IGNORECASE)
_COMMENT_LEADER_RE = re.compile(r"^[ \t]*(?:///<?|//!<?|//|#|--!<?|--<?|--|\*)[ \t]*")
_RUST_CHAR_LITERAL_RE = re.compile(
    r"^'(?:\\(?:[nrt0'\"\\]|x[0-9a-fA-F]{2}|u\{[0-9a-fA-F_]{1,6}\})|[^'\\\r\n])'"
)
_RUST_RAW_STR_RE = re.compile(r'^(?:b?r)(#*)"')
_LANG_SPECS_CACHE: dict | None = None


@dataclass(frozen=True)
class CommentSpan:
    """!
    @brief Exact character and line span of a real source comment or Python docstring.
    @details Stores 0-based character offsets `[start_offset, end_offset)` into the original
      source text, 1-based inclusive line bounds, raw slice text, kind (`"comment"` or
      `"docstring"`), and optional Python AST owner metadata.
    """

    start_offset: int
    end_offset: int
    start_line: int
    end_line: int
    text: str
    kind: str
    owner_name: str | None = None
    owner_line: int | None = None


def _get_lang_specs() -> dict:
    """! @brief Lazily initialize and return language specifications."""
    global _LANG_SPECS_CACHE
    if _LANG_SPECS_CACHE is None:
        _LANG_SPECS_CACHE = build_language_specs()
    return _LANG_SPECS_CACHE


def _build_line_starts(source: str) -> tuple[list[str], list[int]]:
    """! @brief Build 1-indexed line list and starting character offsets preserving line endings."""
    raw_lines = source.splitlines(keepends=True)
    line_starts = [0]
    offset = 0
    for raw_line in raw_lines:
        line_starts.append(offset)
        offset += len(raw_line)
    return raw_lines, line_starts


def _byte_col_to_char_offset(
    raw_lines: list[str], line_starts: list[int], lineno: int, byte_col: int
) -> int:
    """! @brief Convert a Python AST (1-based line, UTF-8 byte column) pair to a 0-based char offset."""
    if lineno < 1 or lineno > len(raw_lines):
        return sum(len(line) for line in raw_lines)
    line_bytes = raw_lines[lineno - 1].encode("utf-8")
    char_col = len(line_bytes[:byte_col].decode("utf-8", errors="replace"))
    return line_starts[lineno] + char_col


def _is_str_expr_stmt(stmt: ast.stmt) -> bool:
    """! @brief Return True when an AST statement is a standalone string constant expression."""
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def _extract_assign_owner(
    stmt: ast.stmt, *, attributes_only: bool = False
) -> tuple[str, int] | None:
    """! @brief Extract `(name, lineno)` from an Assign or AnnAssign statement for PEP-258 docstrings."""
    if isinstance(stmt, ast.AnnAssign):
        target = stmt.target
        if isinstance(target, ast.Attribute):
            return (target.attr, stmt.lineno)
        if not attributes_only and isinstance(target, ast.Name):
            return (target.id, stmt.lineno)
    elif isinstance(stmt, ast.Assign) and stmt.targets:
        target = stmt.targets[0]
        if isinstance(target, ast.Attribute):
            return (target.attr, stmt.lineno)
        if not attributes_only and isinstance(target, ast.Name):
            return (target.id, stmt.lineno)
    return None


def _merge_adjacent_line_comments(
    source: str, spans: list[CommentSpan]
) -> list[CommentSpan]:
    """! @brief Merge consecutive standalone single-line comments separated only by whitespace/newline."""
    if not spans:
        return []
    merged: list[CommentSpan] = [spans[0]]
    for curr in spans[1:]:
        prev = merged[-1]
        if (
            prev.kind == "comment"
            and curr.kind == "comment"
            and curr.start_line == prev.end_line + 1
            and source[prev.end_offset : curr.start_offset].strip() == ""
        ):
            merged[-1] = CommentSpan(
                start_offset=prev.start_offset,
                end_offset=curr.end_offset,
                start_line=prev.start_line,
                end_line=curr.end_line,
                text=source[prev.start_offset : curr.end_offset],
                kind="comment",
            )
        else:
            merged.append(curr)
    return merged


def _extract_python_comment_spans(source: str) -> list[CommentSpan]:
    """! @brief Extract real Python `#` comments and AST module/class/function/PEP-258 docstrings.
    @param source Raw Python source text (preserving original line endings).
    @return Ordered list of CommentSpan objects.
    @satisfies SRS-806, SRS-808, SRS-813
    """
    raw_lines, line_starts = _build_line_starts(source)
    comment_spans: list[CommentSpan] = []

    try:
        for tok in tokenize.generate_tokens(io.StringIO(source, newline="").readline):
            if tok.type == tokenize.COMMENT:
                s_ln, s_col = tok.start
                e_ln, e_col = tok.end
                if 1 <= s_ln < len(line_starts) and 1 <= e_ln < len(line_starts):
                    s_off = line_starts[s_ln] + s_col
                    e_off = line_starts[e_ln] + e_col
                    comment_spans.append(
                        CommentSpan(
                            start_offset=s_off,
                            end_offset=e_off,
                            start_line=s_ln,
                            end_line=e_ln,
                            text=source[s_off:e_off],
                            kind="comment",
                        )
                    )
    except (tokenize.TokenError, IndentationError):
        pass

    merged_comments = _merge_adjacent_line_comments(source, comment_spans)
    doc_spans: list[CommentSpan] = []

    try:
        tree = ast.parse(source)
    except SyntaxError:
        tree = None

    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(
                node,
                (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
            ):
                continue
            body = node.body
            for idx, stmt in enumerate(body):
                if not _is_str_expr_stmt(stmt):
                    continue
                if stmt.end_lineno is None or stmt.end_col_offset is None:
                    continue
                owner_name: str | None = None
                owner_line: int | None = None
                if idx == 0:
                    if isinstance(
                        node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                    ):
                        owner_name = node.name
                        owner_line = node.lineno
                else:
                    is_fn = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    owner = _extract_assign_owner(
                        body[idx - 1], attributes_only=is_fn
                    )
                    if owner is None:
                        continue
                    owner_name, owner_line = owner

                s_off = _byte_col_to_char_offset(
                    raw_lines, line_starts, stmt.lineno, stmt.col_offset
                )
                e_off = _byte_col_to_char_offset(
                    raw_lines, line_starts, stmt.end_lineno, stmt.end_col_offset
                )
                doc_spans.append(
                    CommentSpan(
                        start_offset=s_off,
                        end_offset=e_off,
                        start_line=stmt.lineno,
                        end_line=stmt.end_lineno,
                        text=source[s_off:e_off],
                        kind="docstring",
                        owner_name=owner_name,
                        owner_line=owner_line,
                    )
                )

    return sorted(merged_comments + doc_spans, key=lambda sp: sp.start_offset)


def _extract_non_python_comment_spans(source: str, lang: str) -> list[CommentSpan]:
    """! @brief Lex real single-line and multi-line comments in non-Python languages while skipping string literals.
    @param source Raw source text (preserving original line endings).
    @param lang Normalized language identifier.
    @return Ordered list of CommentSpan objects.
    @satisfies SRS-806, SRS-808, SRS-813
    """
    specs = _get_lang_specs()
    spec = specs.get(lang.lower().strip().lstrip("."))
    if spec is None:
        return []

    single_c = spec.single_comment
    multi_s = spec.multi_comment_start
    multi_e = spec.multi_comment_end
    string_delims = tuple(sorted(spec.string_delimiters, key=len, reverse=True))
    lang_key = lang.lower().strip().lstrip(".")
    line_anchored_multi = lang_key in ("ruby", "rb", "perl", "pl")
    nested_multi = lang_key in ("rust", "rs", "haskell", "hs")

    n = len(source)
    i = 0
    line = 1
    at_line_start = True
    single_spans: list[CommentSpan] = []
    block_spans: list[CommentSpan] = []

    while i < n:
        ch = source[i]
        if ch == "\n":
            line += 1
            at_line_start = True
            i += 1
            continue

        # Multi-line comment check BEFORE single-line comment (handles Lua `--[[` vs `--`)
        if (
            multi_s
            and multi_e
            and source.startswith(multi_s, i)
            and (not line_anchored_multi or at_line_start)
        ):
            start_off = i
            start_ln = line
            i += len(multi_s)
            depth = 1
            while i < n and depth > 0:
                if source[i] == "\n":
                    line += 1
                    at_line_start = True
                    i += 1
                    continue
                if nested_multi and source.startswith(multi_s, i):
                    depth += 1
                    i += len(multi_s)
                    at_line_start = False
                    continue
                if source.startswith(multi_e, i) and (
                    not line_anchored_multi or at_line_start
                ):
                    depth -= 1
                    i += len(multi_e)
                    at_line_start = False
                    continue
                at_line_start = False
                i += 1
            block_spans.append(
                CommentSpan(
                    start_offset=start_off,
                    end_offset=i,
                    start_line=start_ln,
                    end_line=line,
                    text=source[start_off:i],
                    kind="comment",
                )
            )
            continue

        # Single-line comment
        if single_c and source.startswith(single_c, i):
            start_off = i
            start_ln = line
            i += len(single_c)
            while i < n and source[i] not in ("\n", "\r"):
                i += 1
            single_spans.append(
                CommentSpan(
                    start_offset=start_off,
                    end_offset=i,
                    start_line=start_ln,
                    end_line=start_ln,
                    text=source[start_off:i],
                    kind="comment",
                )
            )
            at_line_start = False
            continue

        # Rust raw strings: r#"..."# / br#"..."#
        if lang_key in ("rust", "rs") and ch in ("r", "b"):
            raw_m = _RUST_RAW_STR_RE.match(source[i : i + 32])
            if raw_m and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_")):
                hashes = raw_m.group(1)
                close_seq = '"' + hashes
                i += raw_m.end()
                while i < n:
                    if source[i] == "\n":
                        line += 1
                        i += 1
                        continue
                    if source.startswith(close_seq, i):
                        i += len(close_seq)
                        break
                    i += 1
                at_line_start = False
                continue

        # Rust char literal vs lifetime ('a / 'static)
        if lang_key in ("rust", "rs") and ch == "'":
            char_m = _RUST_CHAR_LITERAL_RE.match(source[i : i + 16])
            if char_m:
                i += char_m.end()
            else:
                i += 1
            at_line_start = False
            continue

        # C/C++ digit separator like 1'000
        if (
            lang_key in ("c", "cpp", "cc", "cxx", "h", "hpp", "hh")
            and ch == "'"
            and i > 0
            and source[i - 1].isalnum()
        ):
            i += 1
            at_line_start = False
            continue

        # VHDL extended identifiers: \...\ (may contain -- or /* without starting comments)
        if lang_key in ("vhdl", "vhd") and ch == "\\":
            i += 1
            while i < n and source[i] != "\n":
                if source[i] == "\\":
                    if i + 1 < n and source[i + 1] == "\\":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            at_line_start = False
            continue

        # String literals
        matched_delim = None
        for delim in string_delims:
            if source.startswith(delim, i):
                matched_delim = delim
                break
        if matched_delim is not None:
            i += len(matched_delim)
            is_vhdl = lang_key in ("vhdl", "vhd")
            no_backslash_escape = is_vhdl or (matched_delim == "`" and lang_key == "go")
            allow_multiline = matched_delim == "`" or len(matched_delim) > 1 or lang_key in (
                "shell",
                "bash",
                "sh",
                "zsh",
                "php",
                "perl",
                "pl",
                "ruby",
                "rb",
            )
            while i < n:
                if source[i] == "\n":
                    if not allow_multiline:
                        break
                    line += 1
                    i += 1
                    continue
                if is_vhdl and matched_delim == '"' and source[i] == '"':
                    if i + 1 < n and source[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    break
                if not no_backslash_escape and source[i] == "\\" and i + 1 < n:
                    if source[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if source.startswith(matched_delim, i):
                    i += len(matched_delim)
                    break
                i += 1
            at_line_start = False
            continue

        if ch not in (" ", "\t", "\r"):
            at_line_start = False
        i += 1

    merged_singles = _merge_adjacent_line_comments(source, single_spans)
    return sorted(merged_singles + block_spans, key=lambda sp: sp.start_offset)


def extract_comment_spans(source: str, lang: str) -> list[CommentSpan]:
    """! @brief Extract real comment and docstring spans for any supported language.
    @param source Raw UTF-8 source text (preserving original line endings).
    @param lang Normalized language key.
    @return Ordered list of CommentSpan objects.
    @satisfies SRS-806, SRS-808, SRS-813
    """
    lang_key = lang.lower().strip().lstrip(".")
    if lang_key in ("python", "py"):
        return _extract_python_comment_spans(source)
    return _extract_non_python_comment_spans(source, lang_key)


def _comment_body_end(span: CommentSpan) -> int:
    """! @brief Return end offset within `span.text` excluding trailing closing delimiter."""
    text = span.text
    if span.kind == "docstring":
        for quote in ('"""', "'''", '"', "'"):
            if text.endswith(quote) and len(text) >= 2 * len(quote):
                return len(text) - len(quote)
        return len(text)
    for closer in ("*/", "]]", "-}", "=end", "=cut"):
        if text.endswith(closer):
            return len(text) - len(closer)
    return len(text)


def _strip_inline_code_intervals(text: str) -> list[tuple[int, int]]:
    """! @brief Return `(start, end)` intervals of inline backtick spans in `text`."""
    return [(m.start(), m.end()) for m in _INLINE_BACKTICK_RE.finditer(text)]


def _in_intervals(pos: int, intervals: list[tuple[int, int]]) -> bool:
    """! @brief Return True if `pos` falls inside any `[start, end)` interval."""
    return any(start <= pos < end for start, end in intervals)


def find_satisfies_value_spans(span: CommentSpan) -> list[tuple[int, int]]:
    """! @brief Locate absolute character offset ranges `(abs_start, abs_end)` for every `@satisfies` / `\\satisfies` tag value inside a real comment or docstring span.
    @details Stops each tag value at the next Doxygen tag, a blank comment line, or the closing comment/docstring delimiter, while ignoring backticked mentions such as `` `@satisfies` ``.
    @param span Real CommentSpan extracted from source text.
    @return Ordered list of `(abs_start, abs_end)` character offset tuples in the source text.
    @satisfies SRS-806, SRS-808, SRS-813
    """
    body_end = _comment_body_end(span)
    body = span.text[:body_end]
    backtick_ranges = _strip_inline_code_intervals(body)

    tags = [
        m
        for m in _DOXYGEN_TAG_SCAN_RE.finditer(body)
        if not _in_intervals(m.start(), backtick_ranges)
    ]
    if not tags:
        return []

    spans_out: list[tuple[int, int]] = []
    for idx, match in enumerate(tags):
        if match.group(1).lower() != "satisfies":
            continue
        val_start = match.end()
        val_end = tags[idx + 1].start() if idx + 1 < len(tags) else body_end

        # Truncate at the first blank line after the `@satisfies` header line
        slice_text = body[val_start:val_end]
        cursor = val_start
        for line_idx, raw_line in enumerate(slice_text.splitlines(keepends=True)):
            if line_idx > 0:
                stripped = _COMMENT_LEADER_RE.sub("", raw_line).strip()
                if not stripped:
                    val_end = cursor
                    break
            cursor += len(raw_line)

        if val_end > val_start:
            spans_out.append((span.start_offset + val_start, span.start_offset + val_end))
    return spans_out


def extract_satisfies_by_owner(
    source: str,
    lang: str,
    elements: list,
) -> tuple[list[tuple[int, list[str]]], dict[tuple[str, int], list[str]]]:
    """! @brief Extract real `@satisfies` requirement IDs grouped by file-level vs symbol-level owners.
    @details Uses `extract_comment_spans` and `find_satisfies_value_spans` so string literals
      never produce false-positive traceability links and whole-ID boundaries are enforced.
    @param source Raw source text.
    @param lang Normalized language key.
    @param elements Analyzed SourceElement list for symbol association.
    @return Tuple `(file_entries, symbol_entries)` where `file_entries` is a list of
      `(line_no, req_ids)` and `symbol_entries` maps `(symbol_name, symbol_line)` to
      ordered unique requirement IDs.
    @satisfies SRS-806, SRS-813
    """
    skip_types = (
        ElementType.COMMENT_SINGLE,
        ElementType.COMMENT_MULTI,
        ElementType.IMPORT,
        ElementType.DECORATOR,
    )
    defs = sorted(
        [e for e in elements if e.element_type not in skip_types and e.name],
        key=lambda e: (e.line_start, e.line_end),
    )
    raw_lines = source.splitlines()
    file_entries: list[tuple[int, list[str]]] = []
    symbol_entries: dict[tuple[str, int], list[str]] = {}

    def _add_symbol(sym_name: str, sym_line: int, req_ids: list[str]) -> None:
        bucket = symbol_entries.setdefault((sym_name, sym_line), [])
        for rid in req_ids:
            if rid not in bucket:
                bucket.append(rid)

    for span in extract_comment_spans(source, lang):
        value_spans = find_satisfies_value_spans(span)
        if not value_spans:
            continue
        req_ids: list[str] = []
        for v_start, v_end in value_spans:
            for token in _REQ_ID_TOKEN_RE.findall(source[v_start:v_end]):
                if token not in req_ids:
                    req_ids.append(token)
        if not req_ids:
            continue

        if span.kind == "docstring":
            if span.owner_name is not None and span.owner_line is not None:
                _add_symbol(span.owner_name, span.owner_line, req_ids)
            else:
                file_entries.append((span.start_line, req_ids))
            continue

        # Real comment span: explicit @file / \file tag stays file-level
        backtick_ranges = _strip_inline_code_intervals(span.text)
        has_file_tag = any(
            not _in_intervals(m.start(), backtick_ranges)
            for m in _FILE_TAG_RE.finditer(span.text)
        )
        if has_file_tag:
            file_entries.append((span.start_line, req_ids))
            continue

        # Try inline/postfix association on the same line
        matched_elem = None
        for elem in defs:
            if elem.line_start == span.start_line:
                matched_elem = elem
                break

        # Try immediately preceding association (allowing only decorators/attributes, no blank lines)
        if matched_elem is None:
            for elem in defs:
                if elem.line_start <= span.end_line:
                    continue
                gap = elem.line_start - span.end_line
                if gap == 1:
                    matched_elem = elem
                elif gap <= 10:
                    between = raw_lines[span.end_line : elem.line_start - 1]
                    if all(
                        ln.strip().startswith(("@", "#[", "["))
                        for ln in between
                        if ln.strip()
                    ) and all(ln.strip() for ln in between):
                        matched_elem = elem
                break

        # Try leading body comment inside a non-Python construct
        if matched_elem is None and lang.lower().strip().lstrip(".") not in ("python", "py"):
            enclosing = [
                elem
                for elem in defs
                if elem.line_start < span.start_line <= elem.line_start + 3
                and span.end_line <= elem.line_end
            ]
            if enclosing:
                matched_elem = enclosing[-1]

        if matched_elem is not None and matched_elem.name:
            _add_symbol(matched_elem.name, matched_elem.line_start, req_ids)
        else:
            file_entries.append((span.start_line, req_ids))

    return file_entries, symbol_entries


def _format_compact_file_markdown(
    elements: list,
    display_path: str,
    spec_name: str,
    total_lines: int,
    *,
    satisfies_by_symbol: dict[tuple[str, int], list[str]] | None = None,
) -> str:
    """! @brief Format one analyzed file in token-efficient compact table layout.
    @details Emits a concise single-line header plus one Markdown table row per symbol containing symbol name, kind, line span, `@brief` summary (<=120 chars), and `@satisfies` IDs, cutting token footprint by ~75% compared to verbose per-tag Doxygen rendering.
    @param elements Enriched SourceElement list for one file.
    @param display_path Relative or display path for the file.
    @param spec_name Display language name.
    @param total_lines Total line count of the file.
    @param satisfies_by_symbol Optional pre-extracted mapping `(symbol_name, line_start) -> req_ids` from real comments/docstrings.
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
            if satisfies_by_symbol is not None:
                req_ids = list(satisfies_by_symbol.get((elem.name or "", elem.line_start), []))
            else:
                req_ids = []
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
    @throws ValueError If no valid source files are found, `detail` is invalid, or any supported
      existing source file fails read/analysis (fail-closed per SRS-709).
    @details Iterates through files, detecting language, analyzing constructs, and formatting output. Disables legacy comment/exit annotation traces in rendered markdown, emitting only construct references plus Doxygen field bullets when available. Always reports per-file read/analysis failures on stderr and raises ValueError when any failure occurs.
    @satisfies SRS-709, SRS-813
    """
    if detail not in ("full", "compact"):
        raise ValueError(f"Unsupported detail mode: {detail!r} (expected 'full' or 'compact')")

    analyzer = SourceAnalyzer()
    md_parts = []
    srs_map: dict[str, list[str]] = {}
    failed_files: list[tuple[str, str]] = []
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

            with open(fpath, "r", encoding="utf-8", errors="replace", newline="") as f:
                raw_text = f.read()
            total_lines = len(raw_text.splitlines())

            display_path = _format_output_path(fpath, resolved_output_base)

            file_sat_entries: list[tuple[int, list[str]]] = []
            symbol_sat_entries: dict[tuple[str, int], list[str]] = {}
            if include_traceability_index or detail == "compact":
                file_sat_entries, symbol_sat_entries = extract_satisfies_by_owner(
                    raw_text, lang_key, elements
                )

            if include_traceability_index:
                for _lineno, req_ids in file_sat_entries:
                    ptr = f"{display_path} (file)"
                    for req_id in req_ids:
                        bucket = srs_map.setdefault(req_id, [])
                        if ptr not in bucket:
                            bucket.append(ptr)
                for (sym_name, sym_line), req_ids in symbol_sat_entries.items():
                    ptr = f"{display_path}:{sym_name} (L{sym_line})"
                    for req_id in req_ids:
                        bucket = srs_map.setdefault(req_id, [])
                        if ptr not in bucket:
                            bucket.append(ptr)

            if detail == "compact":
                md_output = _format_compact_file_markdown(
                    elements,
                    display_path,
                    spec.name,
                    total_lines,
                    satisfies_by_symbol=symbol_sat_entries,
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

        except Exception as e:  # noqa: BLE001 -- per-file fail-closed collector
            print(f"  FAIL  {fpath} ({e})", file=sys.stderr)
            failed_files.append((fpath, str(e)))
            fail_count += 1

    if failed_files:
        if verbose:
            print(
                f"\n  Processed: {ok_count} ok, {fail_count} failed",
                file=sys.stderr,
            )
        details = "; ".join(f"{path}: {err}" for path, err in failed_files)
        raise ValueError(
            f"Failed to analyze {len(failed_files)} source file(s): {details}"
        )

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
