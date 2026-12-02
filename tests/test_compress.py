"""Tests for the usereq.compress and usereq.compress_files modules.

Covers: CMP-001 through CMP-012.
"""

import os
import tempfile

import pytest

from usereq.compress import compress_file, compress_source, detect_language
from usereq.compress_files import compress_files


class TestDetectLanguage:
    """CMP-006: Language detection from file extension."""

    def test_python(self):
        assert detect_language("test.py") == "python"  # nosec B101

    def test_javascript(self):
        assert detect_language("test.js") == "javascript"  # nosec B101

    def test_javascript_module(self):
        assert detect_language("test.mjs") == "javascript"  # nosec B101

    def test_unknown(self):
        assert detect_language("test.txt") is None  # nosec B101


class TestCompressSource:
    """CMP-001 through CMP-005: compress_source tests."""

    def test_removes_comments(self):
        """CMP-001: Comments must be removed."""
        source = "x = 1  # comment\ny = 2\n"
        result = compress_source(source, "python")
        assert "# comment" not in result  # nosec B101
        assert "x = 1" in result  # nosec B101

    def test_removes_blank_lines(self):
        """CMP-001: Blank lines must be removed."""
        source = "x = 1\n\n\ny = 2\n"
        result = compress_source(source, "python")
        lines = result.strip().split("\n")
        assert all(line.strip() for line in lines)  # nosec B101

    def test_preserves_python_indentation(self):
        """CMP-002: Python indentation must be preserved."""
        source = "def f():\n    x = 1\n    return x\n"
        result = compress_source(source, "python")
        assert "    x = 1" in result or "    return x" in result  # nosec B101

    def test_line_number_prefix(self):
        """CMP-003: Line numbers must use <n>: format."""
        source = "x = 1\ny = 2\n"
        result = compress_source(source, "python")
        assert "1: x = 1" in result  # nosec B101

    def test_line_numbers_always_on(self):
        """CMP-003: Line numbers can be disabled."""
        source = "x = 1\n"
        result = compress_source(source, "python")
        assert "1: x = 1" in result  # nosec B101

    def test_preserves_shebang(self):
        """CMP-004: Shebang lines must be preserved."""
        source = "#!/usr/bin/env python3\nx = 1\n"
        result = compress_source(source, "python")
        assert "#!/usr/bin/env python3" in result  # nosec B101

    def test_comments_in_strings_preserved(self):
        """CMP-005: Comments inside strings must not be removed."""
        source = 'x = "has # inside"\n'
        result = compress_source(source, "python")
        assert "# inside" in result  # nosec B101

    def test_multiline_comment_removal(self):
        """CMP-012: Multi-line comments must be removed."""
        source = '/* block comment */\nint x = 1;\n'
        result = compress_source(source, "c")
        assert "block comment" not in result  # nosec B101
        assert "int x = 1;" in result  # nosec B101

    def test_python_docstring_removal(self):
        """CMP-012: Python docstrings must be removed."""
        source = '"""This is a docstring."""\nx = 1\n'
        result = compress_source(source, "python")
        assert "docstring" not in result  # nosec B101

    def test_unsupported_language_raises(self):
        """CMP-001: Unsupported language must raise ValueError."""
        with pytest.raises(ValueError, match="Unsupported language"):
            compress_source("x = 1", "brainfuck")

    def test_line_numbers_match_original_positions(self):
        """SRS-612: Prefixes must carry original source line numbers after removals."""
        source = "# header comment\nx = 1\n\ndef foo():\n    return 1\n"
        result = compress_source(source, "python")
        lines = result.split("\n")
        assert "2: x = 1" in lines  # nosec B101
        assert "4: def foo():" in lines  # nosec B101
        assert "5:     return 1" in lines  # nosec B101
        assert "1: # header comment" not in result  # nosec B101


class TestCompressFile:
    """CMP-006: compress_file tests."""

    def test_compress_python_file(self):
        """Must compress a Python file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("# comment\nx = 1\n")
            path = f.name
        try:
            result = compress_file(path)
            assert "x = 1" in result  # nosec B101
        finally:
            os.unlink(path)

    def test_auto_detect_language(self):
        """Must auto-detect language from extension."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js",
                                         delete=False) as f:
            f.write("// comment\nvar x = 1;\n")
            path = f.name
        try:
            result = compress_file(path)
            assert "var x = 1;" in result  # nosec B101
        finally:
            os.unlink(path)

    def test_auto_detect_language_mjs(self):
        """Must auto-detect JavaScript module language from .mjs extension."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".mjs",
                                         delete=False) as f:
            f.write("// comment\nvar x = 1;\n")
            path = f.name
        try:
            result = compress_file(path)
            assert "var x = 1;" in result  # nosec B101
        finally:
            os.unlink(path)

    def test_unknown_extension_raises(self):
        """Must raise ValueError for unknown extension."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz",
                                         delete=False) as f:
            f.write("data")
            path = f.name
        try:
            with pytest.raises(ValueError, match="Cannot detect language"):
                compress_file(path)
        finally:
            os.unlink(path)


class TestCompressFiles:
    """CMP-007 through CMP-011: compress_files tests."""

    def test_header_format(self):
        """CMP-007: Each file must have @@@ header."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("x = 1\n")
            path = f.name
        try:
            result = compress_files([path])
            assert f"@@@ {path} | python" in result  # nosec B101
            assert "> Lines: 1-1" in result  # nosec B101
            assert "```\n1: x = 1\n```" in result  # nosec B101
        finally:
            os.unlink(path)

    def test_skip_nonexistent(self, capsys):
        """CMP-008: Non-existent files must be skipped."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("x = 1\n")
            valid_path = f.name
        try:
            _ = compress_files(["/nonexistent.py", valid_path])
            captured = capsys.readouterr()
            assert "SKIP" not in captured.err  # nosec B101
        finally:
            os.unlink(valid_path)

    def test_skip_unsupported(self, capsys):
        """CMP-009: Unsupported extensions must be skipped."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as py_file:
            py_file.write("x = 1\n")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz",
                                         delete=False) as txt_file:
            txt_file.write("data")
        try:
            _ = compress_files([txt_file.name, py_file.name])
            captured = capsys.readouterr()
            assert "SKIP" not in captured.err  # nosec B101
        finally:
            os.unlink(py_file.name)
            os.unlink(txt_file.name)

    def test_progress_messages_with_verbose(self, capsys):
        """CMP-008, CMP-009, CMP-011: Progress messages must require verbose."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as py_file:
            py_file.write("x = 1\n")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz",
                                         delete=False) as txt_file:
            txt_file.write("data")
        try:
            compress_files(["/nonexistent.py", txt_file.name, py_file.name], verbose=True)
            captured = capsys.readouterr()
            assert "SKIP" in captured.err  # nosec B101
            assert "OK" in captured.err  # nosec B101
            assert "Compressed:" in captured.err  # nosec B101
        finally:
            os.unlink(py_file.name)
            os.unlink(txt_file.name)

    def test_no_valid_files_raises(self):
        """CMP-010: No valid files must raise ValueError."""
        with pytest.raises(ValueError, match="No valid source files"):
            compress_files(["/nonexistent.py"])

    def test_multiple_files(self):
        """CMP-007: Multiple files must be concatenated."""
        files = []
        try:
            for i in range(2):
                with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                                 delete=False) as f:
                    f.write(f"x{i} = {i}\n")
                    files.append(f.name)
            result = compress_files(files)
            assert result.count("@@@") == 2  # nosec B101
            assert result.count("> Lines:") == 2  # nosec B101
            assert result.count("```") == 4  # nosec B101
        finally:
            for path in files:
                os.unlink(path)
