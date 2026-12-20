"""Tests for the usereq.generate_markdown module.

Covers: MKD-001 through MKD-007.
"""

import os
import tempfile

import pytest

from usereq.generate_markdown import detect_language, generate_markdown


class TestDetectLanguage:
    """MKD-002: Language detection from file extension."""

    def test_python_extension(self):
        assert detect_language("test.py") == "python"  # nosec B101

    def test_javascript_extension(self):
        assert detect_language("test.js") == "javascript"  # nosec B101

    def test_javascript_module_extension(self):
        assert detect_language("test.mjs") == "javascript"  # nosec B101

    def test_unknown_extension(self):
        assert detect_language("test.txt") is None  # nosec B101

    def test_case_insensitive(self):
        assert detect_language("test.PY") == "python"  # nosec B101


class TestGenerateMarkdown:
    """MKD-001, MKD-003 through MKD-007: generate_markdown tests."""

    def test_generates_markdown_from_python(self):
        """MKD-001: Must produce markdown from a Python file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("def hello():\n    return 'world'\n")
            path = f.name
        try:
            md = generate_markdown([path])
            assert isinstance(md, str)  # nosec B101
            assert len(md) > 0  # nosec B101
        finally:
            os.unlink(path)

    def test_skip_nonexistent_file(self, capsys):
        """MKD-003: Non-existent files must be skipped."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("x = 1\n")
            valid_path = f.name
        try:
            md = generate_markdown(["/nonexistent/file.py", valid_path])
            assert isinstance(md, str)  # nosec B101
            captured = capsys.readouterr()
            assert "SKIP" not in captured.err  # nosec B101
        finally:
            os.unlink(valid_path)

    def test_skip_unsupported_extension(self, capsys):
        """MKD-004: Unsupported extensions must be skipped."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("x = 1\n")
            valid_path = f.name
        with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz",
                                         delete=False) as unsup:
            unsup.write("data")
        try:
            _ = generate_markdown([unsup.name, valid_path])
            captured = capsys.readouterr()
            assert "SKIP" not in captured.err  # nosec B101
        finally:
            os.unlink(valid_path)
            os.unlink(unsup.name)

    def test_skip_messages_with_verbose(self, capsys):
        """MKD-003, MKD-004, MKD-007: Progress messages must require verbose."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                         delete=False) as f:
            f.write("x = 1\n")
            valid_path = f.name
        with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz",
                                         delete=False) as unsup:
            unsup.write("data")
        try:
            generate_markdown(
                ["/nonexistent/file.py", unsup.name, valid_path], verbose=True
            )
            captured = capsys.readouterr()
            assert "SKIP" in captured.err  # nosec B101
            assert "OK" in captured.err  # nosec B101
            assert "Processed:" in captured.err  # nosec B101
        finally:
            os.unlink(valid_path)
            os.unlink(unsup.name)

    def test_no_valid_files_raises(self):
        """MKD-005: No valid files must raise ValueError."""
        with pytest.raises(ValueError, match="No valid source files"):
            generate_markdown(["/nonexistent/file.py"])

    def test_separator_between_files(self):
        """MKD-006: Multiple files separated by ---."""
        files = []
        try:
            for i in range(2):
                with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                                 delete=False) as f:
                    f.write(f"def func{i}():\n    pass\n")
                    files.append(f.name)
            md = generate_markdown(files)
            assert "---" in md  # nosec B101
        finally:
            for path in files:
                os.unlink(path)

    def test_fail_closed_on_unreadable_or_failing_file_even_without_verbose(
        self, tmp_path, capsys, monkeypatch
    ):
        """! @brief Fail closed with stderr diagnostic when any supported existing file fails read/analysis.
        @satisfies SRS-709
        """
        from usereq.source_analyzer import SourceAnalyzer

        good = tmp_path / "good.py"
        bad = tmp_path / "bad.py"
        good.write_text("def ok():\n    return 1\n", encoding="utf-8")
        bad.write_text("def broken():\n    return 2\n", encoding="utf-8")

        real_analyze = SourceAnalyzer.analyze

        def _failing_analyze(self_analyzer, filepath: str, language: str):
            if os.path.basename(filepath) == "bad.py":
                raise PermissionError("cannot read bad.py")
            return real_analyze(self_analyzer, filepath, language)

        monkeypatch.setattr(SourceAnalyzer, "analyze", _failing_analyze)

        with pytest.raises(ValueError, match="Failed to analyze 1 source file"):
            generate_markdown([str(good), str(bad)], verbose=False)

        captured = capsys.readouterr()
        assert "FAIL" in captured.err  # nosec B101
        assert "bad.py" in captured.err  # nosec B101
