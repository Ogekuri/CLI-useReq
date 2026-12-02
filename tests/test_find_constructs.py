#!/usr/bin/env python3
"""! @brief Unit tests for find_constructs module.
@details Tests construct extraction, tag filtering, pattern matching, and output formatting for the find_constructs module.
"""

import sys
from pathlib import Path

import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from usereq.find_constructs import (
    LANGUAGE_TAGS,
    construct_matches,
    find_constructs_in_files,
    format_available_tags,
    format_construct,
    language_supports_tags,
    parse_tag_filter,
)
from usereq.source_analyzer import ElementType, SourceElement


def test_parse_tag_filter():
    """! @brief Test tag filter parsing."""
    assert parse_tag_filter("CLASS") == {"CLASS"}  # nosec B101
    assert parse_tag_filter("CLASS|FUNCTION") == {"CLASS", "FUNCTION"}  # nosec B101
    assert parse_tag_filter("class|function") == {"CLASS", "FUNCTION"}  # nosec B101
    assert parse_tag_filter("  CLASS  |  FUNCTION  ") == {"CLASS", "FUNCTION"}  # nosec B101
    assert parse_tag_filter("") == set()  # nosec B101


def test_language_supports_tags():
    """! @brief Test language tag support checking."""
    assert language_supports_tags("python", {"CLASS", "FUNCTION"})  # nosec B101
    assert language_supports_tags("python", {"CLASS"})  # nosec B101
    assert not language_supports_tags("python", {"STRUCT"})  # nosec B101
    assert language_supports_tags("c", {"STRUCT", "FUNCTION"})  # nosec B101
    assert not language_supports_tags("python", {"NONEXISTENT"})  # nosec B101


def test_construct_matches():
    """! @brief Test construct matching logic."""
    elem = SourceElement(
        element_type=ElementType.FUNCTION,
        line_start=1,
        line_end=5,
        extract="def test_foo(): pass",
        name="test_foo",
    )

    assert construct_matches(elem, {"FUNCTION"}, "test_.*")  # nosec B101
    assert construct_matches(elem, {"FUNCTION", "CLASS"}, "test_.*")  # nosec B101
    assert not construct_matches(elem, {"CLASS"}, "test_.*")  # nosec B101
    assert not construct_matches(elem, {"FUNCTION"}, "^bar$")  # nosec B101

    # Test without name
    elem_no_name = SourceElement(
        element_type=ElementType.COMMENT_SINGLE,
        line_start=1,
        line_end=1,
        extract="# comment",
    )
    assert not construct_matches(elem_no_name, {"COMMENT"}, ".*")  # nosec B101


    def test_format_construct_with_line_numbers():
        """! @brief Test construct formatting with line numbers."""
    elem = SourceElement(
        element_type=ElementType.FUNCTION,
        line_start=10,
        line_end=12,
        extract="def foo():\n    return 42",
        name="foo",
        signature="def foo()",
    )

    # Mock source lines (lines 1-12, with function at lines 10-12)
    source_lines = [""] * 9 + ["def foo():\n", "    return 42\n", "\n"]

    output = format_construct(elem, source_lines)
    assert "### FUNCTION: `foo`" in output  # nosec B101
    assert "> Signature: `def foo()`" in output  # nosec B101
    assert "> Lines: 10-12" in output  # nosec B101
    assert "10: def foo():" in output  # nosec B101
    assert "11:     return 42" in output  # nosec B101


def test_format_construct_as_is_preserves_comments():
    """! @brief Test construct formatting without line numbers."""
    elem = SourceElement(
        element_type=ElementType.CLASS,
        line_start=1,
        line_end=3,
        extract="class Bar:\n    pass",
        name="Bar",
    )

    # Mock source lines (lines 1-3); line 2 is a comment preserved as-is
    source_lines = ["class Bar:\n", "    # comment line\n", "    pass\n"]

    output = format_construct(elem, source_lines)
    assert "### CLASS: `Bar`" in output  # nosec B101
    assert "> Lines: 1-3" in output  # nosec B101
    assert "1: class Bar:" in output  # nosec B101
    assert "2:     # comment line" in output  # nosec B101
    assert "3:     pass" in output  # nosec B101


def test_find_constructs_as_is_extraction_with_line_numbers(repo_temp_dir):
    """! @brief SRS-605/SRS-609/SRS-613: extraction emits as-is code with original line numbers."""
    test_file = repo_temp_dir / "asis.py"
    test_file.write_text(
        "def compute(value):\n"
        "    # internal comment\n"
        "    return value * 2\n"
        "\n"
        "def other():\n"
        "    return 0\n"
    )

    output = find_constructs_in_files([str(test_file)], "FUNCTION", "compute")

    assert "> Lines: 1-" in output  # nosec B101
    assert "1: def compute(value):" in output  # nosec B101
    assert "2:     # internal comment" in output  # nosec B101
    assert "3:     return value * 2" in output  # nosec B101
    assert "def other" not in output  # nosec B101


def test_find_constructs_basic(repo_temp_dir):
    """! @brief Test basic construct finding functionality."""
    # Create a test Python file
    test_file = repo_temp_dir / "test.py"
    test_file.write_text(
        """def test_foo():
    return 1

def test_bar():
    return 2

def other_func():
    return 3

class TestClass:
    pass
"""
    )

    # Find all test_ functions
    output = find_constructs_in_files(
        [str(test_file)], "FUNCTION", "test_.*"
    )

    assert "test_foo" in output  # nosec B101
    assert "test_bar" in output  # nosec B101
    assert "other_func" not in output  # nosec B101
    assert "TestClass" not in output  # nosec B101


def test_find_constructs_multiple_tags(repo_temp_dir):
    """! @brief Test finding with multiple tags."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text(
        """class MyClass:
    pass

def my_function():
    pass

MY_CONSTANT = 42
"""
    )

    # Find classes and functions with "my" prefix
    output = find_constructs_in_files(
        [str(test_file)], "CLASS|FUNCTION", "(?i)my.*"
    )

    assert "MyClass" in output  # nosec B101
    assert "my_function" in output  # nosec B101
    assert "MY_CONSTANT" not in output  # nosec B101


def test_find_constructs_skip_unsupported_language(repo_temp_dir):
    """! @brief Test skipping files with unsupported language/tags."""
    # Create a Python file
    py_file = repo_temp_dir / "test.py"
    py_file.write_text("def foo(): pass")

    # Try to find STRUCT (not supported in Python)
    with pytest.raises(ValueError, match="No constructs found"):
        find_constructs_in_files([str(py_file)], "STRUCT", ".*")


def test_find_constructs_no_matches(repo_temp_dir):
    """! @brief Test error when no constructs match."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text("def foo(): pass")

    # Pattern that won't match
    with pytest.raises(ValueError, match="No constructs found"):
        find_constructs_in_files([str(test_file)], "FUNCTION", "^nonexistent$")


def test_find_constructs_skip_missing_file():
    """! @brief Test that missing files are skipped."""
    with pytest.raises(ValueError, match="No constructs found"):
        find_constructs_in_files(["/nonexistent/file.py"], "FUNCTION", ".*")


def test_find_constructs_always_line_numbers(repo_temp_dir):
    """! @brief SRS-607: line-number prefixes are unconditional."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text("def foo():\n    pass")

    output = find_constructs_in_files(
        [str(test_file)], "FUNCTION", "foo"
    )

    assert "1: def foo():" in output  # nosec B101


def test_find_constructs_no_progress_without_verbose(repo_temp_dir, capsys):
    """! @brief Test that progress messages are suppressed by default."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text("def foo():\n    pass")
    find_constructs_in_files([str(test_file)], "FUNCTION", "foo")
    captured = capsys.readouterr()
    assert captured.err == ""  # nosec B101


def test_find_constructs_progress_with_verbose(repo_temp_dir, capsys):
    """! @brief Test that progress messages are shown in verbose mode."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text("def foo():\n    pass")
    find_constructs_in_files([str(test_file)], "FUNCTION", "foo", verbose=True)
    captured = capsys.readouterr()
    assert "OK" in captured.err  # nosec B101
    assert "Found:" in captured.err  # nosec B101


def test_language_tags_completeness():
    """! @brief Test that all required languages have tag definitions."""
    required_languages = [
        "python",
        "c",
        "cpp",
        "rust",
        "javascript",
        "typescript",
        "java",
        "go",
        "ruby",
        "php",
        "swift",
        "kotlin",
        "scala",
        "lua",
        "shell",
        "perl",
        "haskell",
        "zig",
        "elixir",
        "csharp",
    ]

    for lang in required_languages:
        assert lang in LANGUAGE_TAGS, f"Missing tag definition for {lang}"  # nosec B101
        assert len(LANGUAGE_TAGS[lang]) > 0, f"Empty tag set for {lang}"  # nosec B101


def test_format_available_tags():
    """! @brief Test format_available_tags function generates correct output."""
    output = format_available_tags()

    # Check output is non-empty
    assert output, "format_available_tags should return non-empty string"  # nosec B101

    # Check it contains all required languages
    required_languages = [
        "C", "Cpp", "Csharp", "Elixir", "Go", "Haskell", "Java",
        "Javascript", "Kotlin", "Lua", "Perl", "Php", "Python",
        "Ruby", "Rust", "Scala", "Shell", "Swift", "Typescript", "Zig"
    ]
    for lang in required_languages:
        assert lang in output, f"format_available_tags should include {lang}"  # nosec B101

    # Check format: each line should start with "- " and contain ": "
    lines = output.split("\n")
    assert len(lines) == len(LANGUAGE_TAGS), "Should have one line per language"  # nosec B101
    for line in lines:
        assert line.startswith("- "), f"Line should start with '- ': {line}"  # nosec B101
        assert ": " in line, f"Line should contain ': ': {line}"  # nosec B101

    # Check tags are comma-separated
    for line in lines:
        if ":" in line:
            tags_part = line.split(": ", 1)[1]
            if "," in tags_part:
                assert ", " in tags_part, f"Tags should be comma-space separated: {line}"  # nosec B101


def test_find_constructs_error_shows_available_tags(repo_temp_dir):
    """! @brief Test that error messages include available tags listing."""
    test_file = repo_temp_dir / "test.py"
    test_file.write_text("def foo(): pass")

    # Test with invalid tag filter (empty)
    try:
        find_constructs_in_files([str(test_file)], "", ".*")
        assert False, "Should have raised ValueError"  # nosec B101
    except ValueError as e:
        error_msg = str(e)
        assert "Available tags by language:" in error_msg  # nosec B101
        assert "Python:" in error_msg or "- Python:" in error_msg  # nosec B101
        assert "CLASS" in error_msg or "FUNCTION" in error_msg  # nosec B101

    # Test with no matches
    try:
        find_constructs_in_files([str(test_file)], "FUNCTION", "^nonexistent_pattern$")
        assert False, "Should have raised ValueError"  # nosec B101
    except ValueError as e:
        error_msg = str(e)
        assert "Available tags by language:" in error_msg  # nosec B101


def test_find_constructs_parse_args_uses_only_local_doxygen_fields():
    """! @brief Ensure parse_args does not inherit Doxygen fields from build_parser."""
    cli_file = Path(__file__).resolve().parents[1] / "src" / "usereq" / "cli.py"
    output = find_constructs_in_files(
        [str(cli_file)],
        "FUNCTION",
        "^parse_args$",
    )
    assert "- @brief Parses command-line arguments into a namespace." in output  # nosec B101
    assert "- @brief Builds the CLI argument parser." not in output  # nosec B101


def test_format_construct_as_is_keeps_doxygen_fields():
    """! @brief SRS-609: extracted code is copied as-is; Doxygen bullets stay."""
    elem = SourceElement(
        element_type=ElementType.FUNCTION,
        line_start=2,
        line_end=7,
        extract="int inc(int value)",
        name="inc",
    )
    elem.doxygen_fields = {"brief": ["Increment value by one."]}
    source_lines = [
        "/** @brief Increment value by one. */\n",
        "int inc(int value) {\n",
        "    // single-line comment\n",
        "    int result = value + 1; /* inline block */\n",
        "    /* multi-line\n",
        "       comment */\n",
        "    return result;\n",
        "}\n",
    ]

    output = format_construct(elem, source_lines)

    assert "- @brief Increment value by one." in output  # nosec B101
    assert "3:     // single-line comment" in output  # nosec B101
    assert "4:     int result = value + 1; /* inline block */" in output  # nosec B101
    assert "5:     /* multi-line" in output  # nosec B101
    assert "7:     return result;" in output  # nosec B101


def test_format_construct_preserves_absolute_line_numbers_after_comment_strip():
    """! @brief Verify line-number prefixes map to original file lines after stripping comments."""
    elem = SourceElement(
        element_type=ElementType.FUNCTION,
        line_start=10,
        line_end=13,
        extract="def foo()",
        name="foo",
    )
    source_lines = ["\n"] * 9 + [
        "def foo():\n",
        "    # drop comment\n",
        "    value = 1  # inline\n",
        "    return value\n",
    ]

    output = format_construct(elem, source_lines)

    assert "10: def foo():" in output  # nosec B101
    assert "11:     # drop comment" in output  # nosec B101
    assert "12:     value = 1  # inline" in output  # nosec B101
    assert "13:     return value" in output  # nosec B101


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
