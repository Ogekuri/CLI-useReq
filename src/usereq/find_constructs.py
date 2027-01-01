#!/usr/bin/env python3
"""!
@file find_constructs.py
@brief Find and extract specific constructs from source files.
@details Filters source code constructs (CLASS, FUNCTION, etc.) by type tag and name regex pattern, generating markdown output with complete code extracts.
@author GitHub Copilot
@version 0.0.70
"""

import os
import re
import sys
from pathlib import Path

from .compress import detect_language
from .doxygen_parser import format_doxygen_fields_as_markdown, parse_doxygen_comment
from .source_analyzer import SourceAnalyzer

# ── Language-specific TAG support map ────────────────────────────────────────
LANGUAGE_TAGS = {
    "python": {"CLASS", "FUNCTION", "DECORATOR", "IMPORT", "VARIABLE"},
    "c": {"STRUCT", "UNION", "ENUM", "TYPEDEF", "MACRO", "FUNCTION", "IMPORT", "VARIABLE"},
    "cpp": {"CLASS", "STRUCT", "ENUM", "NAMESPACE", "FUNCTION", "MACRO", "IMPORT", "TYPE_ALIAS"},
    "rust": {"FUNCTION", "STRUCT", "ENUM", "TRAIT", "IMPL", "MODULE", "MACRO", "CONSTANT", "TYPE_ALIAS", "IMPORT", "DECORATOR"},
    "javascript": {"CLASS", "FUNCTION", "COMPONENT", "CONSTANT", "IMPORT", "MODULE"},
    "typescript": {"INTERFACE", "TYPE_ALIAS", "ENUM", "CLASS", "FUNCTION", "NAMESPACE", "MODULE", "IMPORT", "DECORATOR"},
    "java": {"CLASS", "INTERFACE", "ENUM", "FUNCTION", "IMPORT", "MODULE", "DECORATOR", "CONSTANT"},
    "go": {"FUNCTION", "METHOD", "STRUCT", "INTERFACE", "TYPE_ALIAS", "CONSTANT", "IMPORT", "MODULE"},
    "ruby": {"CLASS", "MODULE", "FUNCTION", "CONSTANT", "IMPORT", "DECORATOR"},
    "php": {"CLASS", "INTERFACE", "TRAIT", "FUNCTION", "NAMESPACE", "IMPORT", "CONSTANT"},
    "swift": {"CLASS", "STRUCT", "ENUM", "PROTOCOL", "EXTENSION", "FUNCTION", "IMPORT", "CONSTANT", "VARIABLE"},
    "kotlin": {"CLASS", "INTERFACE", "ENUM", "FUNCTION", "CONSTANT", "VARIABLE", "MODULE", "IMPORT", "DECORATOR"},
    "scala": {"CLASS", "TRAIT", "MODULE", "FUNCTION", "CONSTANT", "VARIABLE", "TYPE_ALIAS", "IMPORT"},
    "lua": {"FUNCTION", "VARIABLE"},
    "shell": {"FUNCTION", "VARIABLE", "IMPORT"},
    "perl": {"FUNCTION", "MODULE", "IMPORT", "CONSTANT"},
    "haskell": {"MODULE", "TYPE_ALIAS", "STRUCT", "CLASS", "FUNCTION", "IMPORT"},
    "zig": {"FUNCTION", "STRUCT", "ENUM", "UNION", "CONSTANT", "VARIABLE", "IMPORT"},
    "elixir": {"MODULE", "FUNCTION", "PROTOCOL", "IMPL", "STRUCT", "IMPORT"},
    "csharp": {"CLASS", "INTERFACE", "STRUCT", "ENUM", "NAMESPACE", "FUNCTION", "PROPERTY", "IMPORT", "DECORATOR", "CONSTANT"},
    "verilog": {"MODULE", "FUNCTION", "TASK", "CONSTANT", "MACRO", "IMPORT"},
    "systemverilog": {"MODULE", "INTERFACE", "PACKAGE", "CLASS", "FUNCTION", "TASK", "TYPEDEF", "CONSTANT", "MACRO", "IMPORT"},
    "vhdl": {"MODULE", "IMPL", "NAMESPACE", "COMPONENT", "FUNCTION", "METHOD", "STRUCT", "ENUM", "TYPE_ALIAS", "CONSTANT", "SIGNAL", "IMPORT"},
}
"""! @brief Language-specific supported construct TAG identifiers.
@satisfies SRS-834, SRS-854
"""


def format_available_tags() -> str:
    """! @brief Generate formatted list of available TAGs per language.
    @return Multi-line string listing each language with its supported TAGs.
    @details Iterates LANGUAGE_TAGS dictionary, formats each entry as "- Language: TAG1, TAG2, ..." with language capitalized and tags alphabetically sorted and comma-separated.
    """
    lines = []
    for lang in sorted(LANGUAGE_TAGS.keys()):
        tags = sorted(LANGUAGE_TAGS[lang])
        lang_display = lang.capitalize()
        tags_str = ", ".join(tags)
        lines.append(f"- {lang_display}: {tags_str}")
    return "\n".join(lines)


def parse_tag_filter(tag_string: str) -> set[str]:
    """! @brief Parse pipe-separated tag filter into a normalized set.
    @param tag_string Raw tag filter string (e.g., "CLASS|FUNCTION").
    @return Set of uppercase tag identifiers.
    @details Splits the input string by pipe character `|` and strips whitespace from each component.
    """
    return {tag.strip().upper() for tag in tag_string.split("|") if tag.strip()}


def language_supports_tags(lang: str, tag_set: set[str]) -> bool:
    """! @brief Check if the language supports at least one of the requested tags.
    @param lang Normalized language identifier.
    @param tag_set Set of requested TAG identifiers.
    @return True if intersection is non-empty, False otherwise.
    @details Lookups the language in `LANGUAGE_TAGS` and checks if any of `tag_set` exists in the supported tags.
    """
    supported = LANGUAGE_TAGS.get(lang, set())
    return bool(supported & tag_set)


def construct_matches(element, tag_set: set[str], pattern: str) -> bool:
    """! @brief Check if a source element matches tag filter and regex pattern.
    @param element SourceElement instance from analyzer.
    @param tag_set Set of requested TAG identifiers.
    @param pattern Regex pattern string to test against element name.
    @return True if element type is in tag_set and name matches pattern.
    @details Validates the element type and then applies the regex search on the element name.
    """
    if element.type_label not in tag_set:
        return False
    if not element.name:
        return False
    try:
        return bool(re.search(pattern, element.name))
    except re.error:
        return False


def _merge_doxygen_fields(
    base_fields: dict[str, list[str]],
    extra_fields: dict[str, list[str]],
) -> dict[str, list[str]]:
    """! @brief Merge Doxygen fields preserving per-tag content order.
    @details Appends extra field values to base field lists for matching tags and initializes missing tags. Mutates and returns base_fields.
    @param base_fields Canonical field dictionary to update.
    @param extra_fields Additional parsed fields to append.
    @return Updated base_fields dictionary.
    """
    for tag, values in extra_fields.items():
        if tag not in base_fields:
            base_fields[tag] = []
        base_fields[tag].extend(values)
    return base_fields


def _extract_construct_doxygen_fields(element) -> dict[str, list[str]]:
    """! @brief Build aggregate Doxygen fields for one construct.
    @details Uses canonical `element.doxygen_fields` from `SourceAnalyzer.enrich()` and merges only body comments located at construct start (first 3 lines) to retain docstring-style Doxygen blocks while preventing internal-body duplication.
    @param element SourceElement instance potentially enriched with doxygen_fields and body_comments.
    @return Dictionary tag->list preserving tag content insertion order.
    """
    aggregate: dict[str, list[str]] = {}

    if hasattr(element, "doxygen_fields") and element.doxygen_fields:
        _merge_doxygen_fields(aggregate, element.doxygen_fields)

    first_line = getattr(element, "extract", "").split("\n")[0]
    has_multiline_sig = "(" in first_line and first_line.count("(") > first_line.count(")")
    max_offset = 30 if has_multiline_sig else 3
    for body_comment in getattr(element, "body_comments", []):
        if not isinstance(body_comment, tuple) or len(body_comment) < 3:
            continue
        comment_line_start = body_comment[0]
        if comment_line_start > element.line_start + max_offset:
            continue
        parsed_fields = parse_doxygen_comment(body_comment[2])
        if parsed_fields:
            _merge_doxygen_fields(aggregate, parsed_fields)
            if has_multiline_sig:
                break

    return aggregate


def _extract_file_level_doxygen_fields(elements: list) -> dict[str, list[str]]:
    """! @brief Extract file-level Doxygen fields from the first comment containing `@file`.
    @param elements SourceAnalyzer output for one source file.
    @return Parsed Doxygen fields from the file-level comment; empty dictionary if absent.
    @details Scans non-inline comment elements in source order and parses the first block containing `@file` or `\\file` markers.
    """
    file_tag_pattern = re.compile(r"(?<!\w)(?:@|\\)file\b")
    comment_elements = sorted(
        [
            element for element in elements
            if element.element_type.name.startswith("COMMENT")
            and getattr(element, "name", "") != "inline"
        ],
        key=lambda element: (element.line_start, element.line_end),
    )
    for idx, comment in enumerate(comment_elements):
        comment_text = comment.comment_source or comment.extract
        if not comment_text:
            continue
        if not file_tag_pattern.search(comment_text):
            continue
        if (
            comment.element_type.name == "COMMENT_SINGLE"
            and comment_text.lstrip().startswith("--!")
        ):
            merged = [comment_text]
            prev_end = comment.line_end
            for nxt in comment_elements[idx + 1:]:
                if (
                    nxt.element_type.name == "COMMENT_SINGLE"
                    and nxt.line_start == prev_end + 1
                    and (nxt.comment_source or nxt.extract).lstrip().startswith("--!")
                ):
                    merged.append(nxt.comment_source or nxt.extract)
                    prev_end = nxt.line_end
                else:
                    break
            comment_text = "\n".join(merged)
        return parse_doxygen_comment(comment_text)
    return {}


def format_construct(
    element,
    source_lines: list[str],
) -> str:
    """! @brief Format a single matched construct for markdown output with complete code extraction.
    @param element SourceElement instance containing line range indices.
    @param source_lines {List[str]} Complete source file content as list of lines.
    @return {str} Formatted markdown block reproducing source lines element.line_start..element.line_end as-is, each prefixed with its absolute `<n>:` line number (SRS-605, SRS-609).
    @details Copies matched source lines verbatim: comments, docstrings, indentation, and whitespace are preserved (SRS-609); only each line's terminating newline is dropped so one source line maps to exactly one prefixed output line. Inserts Doxygen metadata bullets before the code fence when available.
    """
    lines = []
    lines.append(f"### {element.type_label}: `{element.name}`")
    if element.signature:
        lines.append(f"> Signature: `{element.signature}`")
    lines.append(f"> Lines: {element.line_start}-{element.line_end}")

    # Insert Doxygen fields if present (DOX-010, DOX-011)
    doxygen_fields = _extract_construct_doxygen_fields(element)
    if doxygen_fields:
        dox_lines = format_doxygen_fields_as_markdown(doxygen_fields)
        lines.extend(dox_lines)

    # Extract COMPLETE code block from source file as-is (SRS-609: no comment stripping)
    code_lines = source_lines[element.line_start - 1:element.line_end]
    numbered_lines = []
    for offset, line in enumerate(code_lines):
        line = line.removesuffix("\n")
        numbered_lines.append(f"{element.line_start + offset}: {line}")
    formatted = "\n".join(numbered_lines)

    lines.append("```")
    lines.append(formatted)
    lines.append("```")

    return "\n".join(lines)


def find_constructs_in_files(
    filepaths: list[str],
    tag_filter: str,
    pattern: str,
    verbose: bool = False,
    output_base: Path | None = None,
) -> str:
    """! @brief Find and extract constructs matching tag filter and regex pattern from multiple files, emitting as-is line-numbered code.
    @param filepaths {List[str]} List of source file paths.
    @param tag_filter {str} Pipe-separated TAG identifiers (e.g., "CLASS|FUNCTION").
    @param pattern {str} Regex pattern for construct name matching.
    @param verbose {bool} If True, emits progress status messages on stderr.
    @param output_base {Path | None} Optional base directory used to render relative file headers.
    @return {str} Concatenated markdown output string with `<n>:` line-numbered as-is construct extracts (SRS-605, SRS-609).
    @throws ValueError If no files could be processed or no constructs found.
    @details Analyzes each file with a single reused SourceAnalyzer instance, filters elements by tag and name pattern, formats results as markdown with file headers. No line-number toggle parameter exists (SRS-607); no comment stripping is performed (SRS-609).
    """
    tag_set = parse_tag_filter(tag_filter)
    if not tag_set:
        available = format_available_tags()
        raise ValueError(f"No valid tags specified in tag filter.\n\nAvailable tags by language:\n{available}")

    analyzer = SourceAnalyzer()
    resolved_base = output_base.resolve() if output_base is not None else None
    parts = []
    ok_count = 0
    skip_count = 0
    fail_count = 0
    total_matches = 0

    for fpath in filepaths:
        if not os.path.isfile(fpath):
            if verbose:
                print(f"  SKIP  {fpath} (not found)", file=sys.stderr)
            skip_count += 1
            continue

        lang = detect_language(fpath)
        if not lang:
            if verbose:
                print(f"  SKIP  {fpath} (unsupported extension)", file=sys.stderr)
            skip_count += 1
            continue

        # Check if language supports at least one requested tag
        if not language_supports_tags(lang, tag_set):
            if verbose:
                print(f"  SKIP  {fpath} (language {lang} does not support any requested tags)", file=sys.stderr)
            skip_count += 1
            continue

        try:
            # Read complete source file for full construct extraction
            with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
                source_lines = f.readlines()

            elements = analyzer.analyze(fpath, lang)
            analyzer.enrich(elements, lang, fpath)

            # Filter elements matching tag and pattern
            matches = [el for el in elements if construct_matches(el, tag_set, pattern)]

            if matches:
                display_path = (
                    Path(os.path.relpath(Path(fpath).resolve(), resolved_base)).as_posix()
                    if resolved_base is not None
                    else fpath
                )
                header = f"@@@ {display_path} | {lang}"
                file_level_doxygen_fields = _extract_file_level_doxygen_fields(elements)
                file_level_doxygen_lines = []
                if file_level_doxygen_fields:
                    file_level_doxygen_lines = format_doxygen_fields_as_markdown(
                        file_level_doxygen_fields
                    )
                constructs_md = "\n\n".join(
                    format_construct(el, source_lines) for el in matches
                )
                if file_level_doxygen_lines:
                    file_level_block = "\n".join(file_level_doxygen_lines)
                    parts.append(f"{header}\n{file_level_block}\n\n{constructs_md}")
                else:
                    parts.append(f"{header}\n\n{constructs_md}")
                total_matches += len(matches)
                ok_count += 1
                if verbose:
                    print(f"  OK    {fpath} ({len(matches)} matches)", file=sys.stderr)
            else:
                if verbose:
                    print(f"  SKIP  {fpath} (no matches)", file=sys.stderr)
                skip_count += 1

        except Exception as e:  # noqa: BLE001 -- per-file resilience guard
            if verbose:
                print(f"  FAIL  {fpath} ({e})", file=sys.stderr)
            fail_count += 1

    if not parts:
        available = format_available_tags()
        raise ValueError(f"No constructs found matching the specified criteria.\n\nAvailable tags by language:\n{available}")

    if verbose:
        print(
            f"\n  Found: {total_matches} constructs in {ok_count} files "
            f"({skip_count} skipped, {fail_count} failed)",
            file=sys.stderr,
        )

    return "\n\n".join(parts)


def main():
    """!
    @brief Execute the construct finding CLI command.
        @details Parses arguments and calls find_constructs_in_files. Handles exceptions by printing errors to stderr.
    @return {None} Function return value.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Find and extract specific constructs from source files."
    )
    parser.add_argument(
        "tag",
        help="Pipe-separated construct types (e.g., CLASS|FUNCTION).",
    )
    parser.add_argument(
        "pattern",
        help="Regex pattern for construct name matching.",
    )
    parser.add_argument("files", nargs="+", help="Source files to search.")
    args = parser.parse_args()

    try:
        output = find_constructs_in_files(
            args.files, args.tag, args.pattern
        )
        print(output)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
