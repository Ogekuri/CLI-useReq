"""!
@file test_static_check.py
@brief Unit tests for the static_check module (SRS-247, SRS-262, SRS-670, SRS-676).
@details Covers:
  - StaticCheckBase abstract contract (SRS-669)
  - StaticCheckCommand availability check and OK/FAIL branches (mocked subprocess)
  - Command-report output mode for per-file, directory, and config-file dispatch
    (SRS-673, SRS-674)
  - Glob pattern resolution including ** recursive expansion (_resolve_files)
  - Direct-children-only directory resolution (_resolve_files)
  - Empty file-list warning behavior
  - CLI dispatcher (run_static_check)
  - parse_enable_static_check happy/error cases (SRS-262)
  - dispatch_static_check_for_file per module (SRS-262)
  - files-static-check CLI dispatch (SRS-262, SRS-408, SRS-410)
  - static-check project-scan dispatch (SRS-262, SRS-408, SRS-410)
  - scan-by-dir capability defaults, directory-scan dispatch, and SRS-590 exclusions
    (SRS-584..SRS-592)
  - Command `cargo` crate-level dispatch, working-directory anchoring, and Rust defaults
    (SRS-631..SRS-635)
  - Configured-but-unavailable checker skip semantics and SRS-643 project-local bin fallback
    in per-file and directory dispatch (SRS-427, SRS-428, SRS-429, SRS-645)
  - Config-file scan capability resolution via `scan-by-config`/`config-scan-args`,
    project-scoped dispatch, the batched `config-fallback-args` fallback,
    missing-config-file warning, and dispatch priority (SRS-619, SRS-649..SRS-656, SRS-786)
  - --enable-static-check config persistence (SRS-262)
  - Language name case-insensitivity (SRS-262)
  - fail_only mode suppressing output on pass (SRS-247)
  - Direct-argv quote-delimiter stripping and verbatim shell-mode tokens
    (SRS-748, SRS-749, SRS-750)
@author useReq
@version 0.0.72
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess  # nosec B404
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from usereq.cli import ReqError
from usereq.static_check import (
    STATIC_CHECK_EXT_TO_LANG,
    STATIC_CHECK_LANG_CANONICAL,
    StaticCheckBase,
    StaticCheckCommand,
    _arguments_require_shell,
    _render_shell_command_line,
    _resolve_files,
    dispatch_static_check_fallback_files,
    dispatch_static_check_for_crate,
    dispatch_static_check_for_file,
    filter_crate_evidence_lines,
    parse_enable_static_check,
    run_static_check,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TEMP_BASE = Path(__file__).resolve().parents[1] / "temp" / "test_static_check"


def _make_temp_file(
    directory: Path, name: str = "sample.py", content: str = "x = 1\n"
) -> Path:
    """Create a temporary file under directory and return its path."""
    directory.mkdir(parents=True, exist_ok=True)
    p = directory / name
    p.write_text(content, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# _resolve_files tests
# ---------------------------------------------------------------------------


class GlobalConfigIsolatedTestCase(unittest.TestCase):
    """!
    @brief Base class isolating the user HOME and the project-local configuration file.
    @details Patches `usereq.cli.home_dir` to a disposable directory so
    `~/.config/cli-usereq/config.json` never touches the developer environment, and
    resolves `config_path` as `<project>/.usereq.conf`, where `<project>` is the
    subclass-assigned `self.tmp` passed as `--prj-base` or, without one, a disposable
    default project directory (SRS-768).
    """

    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="usereq-sc-home-"))
        self.default_project = Path(tempfile.mkdtemp(prefix="usereq-sc-prj-"))
        patcher = patch("usereq.cli.home_dir", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.default_project, ignore_errors=True)
        super().setUp()

    @property
    def project(self) -> Path:
        """Return the active project base: the subclass `tmp` directory or the default one."""
        return getattr(self, "tmp", None) or self.default_project

    @property
    def config_path(self) -> Path:
        """Return the isolated project-local configuration path `<project>/.usereq.conf`."""
        return self.project / ".usereq.conf"

    def write_project_config(self, payload: dict) -> None:
        """Write the project-local configuration file `<project>/.usereq.conf`."""
        self.config_path.write_text(json.dumps(payload), encoding="utf-8")

    @staticmethod
    def _wrap_sc(sc_config: dict) -> dict:
        """!
        @brief Wrap lang -> entry-list maps into the SRS-781 language-object schema.
        @param sc_config {dict} Static-check mapping under construction; values that are
          already SRS-781 objects pass through unchanged.
        @return {dict} Mapping whose values are `{"enabled": "enable", "checkers":
          [entries]}` objects per SRS-781.
        """
        return {
            lang: (
                value
                if isinstance(value, dict) and "checkers" in value
                else {"enabled": "enable", "checkers": value}
            )
            for lang, value in sc_config.items()
        }


class TestResolveFiles(unittest.TestCase):
    """Tests for the _resolve_files helper."""

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "resolve"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_single_file(self) -> None:
        """Explicit file path resolves to a single entry."""
        f = _make_temp_file(self.tmp, "a.py")
        result = _resolve_files([str(f)])
        self.assertEqual(result, [str(f.resolve())])

    def test_glob_pattern(self) -> None:
        """Glob pattern expands to matching files."""
        _make_temp_file(self.tmp, "b1.py")
        _make_temp_file(self.tmp, "b2.py")
        _make_temp_file(self.tmp, "c.txt")
        pattern = str(self.tmp / "*.py")
        result = _resolve_files([pattern])
        basenames = sorted(Path(p).name for p in result)
        self.assertIn("b1.py", basenames)
        self.assertIn("b2.py", basenames)
        self.assertNotIn("c.txt", basenames)

    def test_glob_double_star_recursive(self) -> None:
        """** glob pattern recursively expands into subdirectories (SRS-245)."""
        subdir = self.tmp / "pkg"
        subdir.mkdir()
        _make_temp_file(self.tmp, "top.py")
        _make_temp_file(subdir, "nested.py")
        pattern = str(self.tmp / "**" / "*.py")
        result = _resolve_files([pattern])
        names = [Path(p).name for p in result]
        self.assertIn("top.py", names)
        self.assertIn("nested.py", names)

    def test_directory_direct_children_only(self) -> None:
        """Bare directory entry lists only direct children (SRS-245)."""
        subdir = self.tmp / "sub"
        subdir.mkdir()
        _make_temp_file(self.tmp, "top.py")
        _make_temp_file(subdir, "nested.py")
        result = _resolve_files([str(self.tmp)])
        names = [Path(p).name for p in result]
        self.assertIn("top.py", names)
        self.assertNotIn("nested.py", names)

    def test_nonexistent_path_warns_and_skips(self) -> None:
        """Non-existent path emits a warning to stderr and is skipped."""
        with patch("sys.stderr", new_callable=StringIO) as mock_err:
            result = _resolve_files(["/no/such/path/file.py"])
        self.assertEqual(result, [])
        self.assertIn("Warning", mock_err.getvalue())

    def test_deduplication(self) -> None:
        """Duplicate entries are resolved to a single occurrence."""
        f = _make_temp_file(self.tmp, "dup.py")
        result = _resolve_files([str(f), str(f)])
        self.assertEqual(len(result), 1)

    def test_empty_inputs(self) -> None:
        """Empty inputs list returns empty result."""
        result = _resolve_files([])
        self.assertEqual(result, [])


# ---------------------------------------------------------------------------
# StaticCheckBase (abstract base, SRS-669)
# ---------------------------------------------------------------------------


class TestStaticCheckBase(unittest.TestCase):
    """Tests for the abstract StaticCheckBase contract (SRS-669)."""

    def test_cannot_be_instantiated(self) -> None:
        """StaticCheckBase is abstract: direct instantiation raises TypeError."""
        with self.assertRaises(TypeError):
            StaticCheckBase(inputs=[])  # pyright: ignore[reportAbstractUsage]

    def test_declares_abstract_checker_interface(self) -> None:
        """Abstract methods are exactly is_available, _check_file, and _directory_command."""
        self.assertEqual(
            set(StaticCheckBase.__abstractmethods__),
            {"is_available", "_check_file", "_directory_command"},
        )

    def test_command_has_no_recursive_attribute(self) -> None:
        """StaticCheckCommand has no _recursive attribute (SRS-240)."""
        checker = StaticCheckCommand(cmd="mytool", inputs=[])
        self.assertFalse(hasattr(checker, "_recursive"))


# ---------------------------------------------------------------------------
# Command-report output mode (SRS-673, SRS-674, SRS-676)
# ---------------------------------------------------------------------------


class TestCommandReportMode(unittest.TestCase):
    """!
    @brief Level 1 tests for the SRS-673 command-report output mode of `StaticCheckCommand`.
    @details Isolates `shutil.which` and `subprocess.run`; asserts the exact block shape
      (SRS-673 markdown comment header, SRS-689 fence-wrapped checker output when
      non-empty, SRS-700 fence omission for empty output, SRS-688 `Result: OK`/`Result:
      ERROR` line, one trailing blank line per SRS-701) for per-file, directory, and
      config-file dispatch, the fail-only mutual exclusion, and the SRS-674 silent skip
      of unavailable checkers.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "report_mode"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    @staticmethod
    def _completed(rc: int, stdout: str = "", stderr: str = "") -> MagicMock:
        mock_result = MagicMock()
        mock_result.returncode = rc
        mock_result.stdout = stdout
        mock_result.stderr = stderr
        return mock_result

    @staticmethod
    def _run(checker: StaticCheckCommand) -> tuple[int, str]:
        out = StringIO()
        with patch("sys.stdout", out):
            rc = checker.run()
        return rc, out.getvalue()

    def test_per_file_pass_with_empty_output_prints_command_and_blank_line(self) -> None:
        """!
        @brief Passing per-file pass with empty output prints header, Result: OK, one blank line without fences (SRS-673, SRS-699, SRS-700).
        expected_output: rc 0 and stdout
          `# Static-Check(Command[mytool] (scan-by-file)): mytool --strict <abs file>\\nResult: OK\\n\\n`.
        """
        f = _make_temp_file(self.tmp, "ok_empty.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", return_value=self._completed(0)),
        ):
            rc, output = self._run(
                StaticCheckCommand(
                    cmd="mytool",
                    inputs=[str(f)],
                    extra_args=["--strict"],
                    report_commands=True,
                )
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            output,
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool --strict {f.resolve()}\n"
            "Result: OK\n\n",
        )

    def test_per_file_pass_with_output_prints_command_output_and_blank_line(
        self,
    ) -> None:
        """!
        @brief Passing per-file check prints header, fenced output, Result: OK, one blank line (SRS-673, SRS-689, SRS-699).
        expected_output: rc 0 and stdout
          `# Static-Check(Command[mytool] (scan-by-file)): mytool <abs file>\\n```\\nAll checks passed\\n```\\nResult: OK\\n\\n`.
        """
        f = _make_temp_file(self.tmp, "ok_output.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=self._completed(0, stdout="All checks passed\n"),
            ),
        ):
            rc, output = self._run(
                StaticCheckCommand(cmd="mytool", inputs=[str(f)], report_commands=True)
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            output,
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f.resolve()}\n"
            "```\nAll checks passed\n```\n"
            "Result: OK\n\n",
        )

    def test_per_file_fail_prints_command_evidence_and_blank_line(self) -> None:
        """!
        @brief Failing per-file check prints header, fenced evidence, Result: ERROR, one blank line (SRS-688, SRS-689, SRS-699).
        expected_output: rc 1 and stdout
          `# Static-Check(Command[mytool] (scan-by-file)): mytool <abs file>\\n```\\nfound issue in file\\n```\\nResult: ERROR\\n\\n`.
        """
        f = _make_temp_file(self.tmp, "fail.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=self._completed(1, stdout="found issue in file"),
            ),
        ):
            rc, output = self._run(
                StaticCheckCommand(cmd="mytool", inputs=[str(f)], report_commands=True)
            )
        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f.resolve()}\n"
            "```\nfound issue in file\n```\n"
            "Result: ERROR\n\n",
        )

    def test_multiple_files_print_one_block_per_file(self) -> None:
        """!
        @brief Each file yields its own command-report block; one failure sets rc 1 (SRS-673, SRS-688).
        expected_output: rc 1 and two blocks, each terminated by one blank line.
        """
        f1 = _make_temp_file(self.tmp, "first.py")
        f2 = _make_temp_file(self.tmp, "second.py")
        results = [self._completed(0), self._completed(1, stdout="err")]
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", side_effect=results),
        ):
            rc, output = self._run(
                StaticCheckCommand(
                    cmd="mytool", inputs=[str(f1), str(f2)], report_commands=True
                )
            )
        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f1.resolve()}\n"
            "Result: OK\n\n"
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f2.resolve()}\n"
            "```\nerr\n```\n"
            "Result: ERROR\n\n",
        )

    def test_stdout_and_stderr_are_concatenated(self) -> None:
        """!
        @brief Evidence is the concatenation of checker stdout and stderr, right-stripped and fence-wrapped (SRS-689).
        expected_output: the block carries a fenced `out\nerr` between the header and the `Result: ERROR` line.
        """
        f = _make_temp_file(self.tmp, "streams.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=self._completed(1, stdout="out\n", stderr="err\n"),
            ),
        ):
            rc, output = self._run(
                StaticCheckCommand(cmd="mytool", inputs=[str(f)], report_commands=True)
            )
        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f.resolve()}\n"
            "```\nout\nerr\n```\n"
            "Result: ERROR\n\n",
        )

    def test_missing_executable_at_runtime_prints_command_and_blank_line(self) -> None:
        """!
        @brief FileNotFoundError prints header, fenced diagnostic, Result: ERROR, one blank line (SRS-688, SRS-689).
        expected_output: rc 1 and stdout
          `# Static-Check(Command[gone] (scan-by-file)): gone <abs file>\\n```\\n  checker executable not available: gone\\n```\\nResult: ERROR\\n\\n`.
        """
        f = _make_temp_file(self.tmp, "runtime_fail.py")
        with (
            patch("shutil.which", return_value="/usr/bin/gone"),
            patch("subprocess.run", side_effect=FileNotFoundError),
        ):
            rc, output = self._run(
                StaticCheckCommand(cmd="gone", inputs=[str(f)], report_commands=True)
            )
        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            f"# Static-Check(Command[gone] (scan-by-file)): gone {f.resolve()}\n"
            "```\n  checker executable not available: gone\n```\n"
            "Result: ERROR\n\n",
        )

    def test_unavailable_checker_prints_nothing_and_exits_zero(self) -> None:
        """!
        @brief A configured-but-unavailable checker is skipped silently in command-report mode (SRS-674, SRS-428).
        expected_output: rc 0 and empty stdout.
        """
        f = _make_temp_file(self.tmp, "missing.py")
        with patch("shutil.which", return_value=None):
            rc, output = self._run(
                StaticCheckCommand(
                    cmd="no_such_binary_xyz", inputs=[str(f)], report_commands=True
                )
            )
        self.assertEqual(rc, 0)
        self.assertEqual(output, "")

    def test_directory_dispatch_prints_command_output_and_blank_line(self) -> None:
        """!
        @brief Directory-scan dispatch prints the command header with SRS-590 exclusion tokens and no fences for empty output (SRS-673, SRS-699, SRS-700).
        expected_output: argv `ruff check --exclude <fixtures> <root>`; stdout
          `# Static-Check(Command[ruff] (scan-by-dir)): ruff check --exclude <fixtures> <root>\\nResult: OK\\n\\n`.
        """
        target = str(self.tmp)
        fixtures = str(self.tmp / "fixtures")
        checker = StaticCheckCommand(
            cmd="ruff", inputs=[], extra_args=["check"], report_commands=True
        )
        with (
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch("subprocess.run", return_value=self._completed(0)) as mock_run,
        ):
            out = StringIO()
            with patch("sys.stdout", out):
                rc = checker.run_directory(target, exclude_dirs=[fixtures])
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0], ["ruff", "check", "--exclude", fixtures, target]
        )
        self.assertEqual(
            out.getvalue(),
            f"# Static-Check(Command[ruff] (scan-by-dir)): ruff check --exclude {fixtures} {target}\n"
            "Result: OK\n\n",
        )

    def test_config_file_dispatch_prints_command_output_and_blank_line(self) -> None:
        """!
        @brief Config-file dispatch prints header, fenced output, Result: OK, blank line (SRS-673, SRS-689, SRS-699, SRS-650).
        expected_output: argv `tsc --noEmit -p tsconfig.json`; stdout
          `# Static-Check(Command[tsc] (scan-by-config)): tsc --noEmit -p tsconfig.json\\n```\\nAll fine\\n```\\nResult: OK\\n\\n`;
          subprocess cwd equals the project base.
        """
        prj = self.tmp / "prj_cfg"
        prj.mkdir()
        checker = StaticCheckCommand(
            cmd="tsc",
            inputs=[],
            extra_args=["--noEmit"],
            project_base=prj,
            report_commands=True,
        )
        with (
            patch("shutil.which", return_value="/usr/bin/tsc"),
            patch(
                "subprocess.run",
                return_value=self._completed(0, stdout="All fine"),
            ) as mock_run,
        ):
            out = StringIO()
            with patch("sys.stdout", out):
                rc = checker.run_config_file(
                    str(prj / "tsconfig.json"), ["-p", "tsconfig.json"]
                )
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0], ["tsc", "--noEmit", "-p", "tsconfig.json"]
        )
        self.assertEqual(mock_run.call_args.kwargs["cwd"], str(prj.resolve()))
        self.assertEqual(
            out.getvalue(),
            "# Static-Check(Command[tsc] (scan-by-config)): tsc --noEmit -p tsconfig.json\n"
            "```\nAll fine\n```\n"
            "Result: OK\n\n",
        )

    def test_report_commands_and_fail_only_are_mutually_exclusive(self) -> None:
        """!
        @brief fail_only and report_commands cannot be combined (SRS-244, SRS-673).
        expected_exception: ValueError.
        """
        with self.assertRaises(ValueError):
            StaticCheckCommand(
                cmd="mytool", inputs=[], fail_only=True, report_commands=True
            )


# ---------------------------------------------------------------------------
# StaticCheckCommand
# ---------------------------------------------------------------------------


class TestStaticCheckCommand(unittest.TestCase):
    """Tests for StaticCheckCommand availability check and OK/FAIL branches."""

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "command"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _make_completed(
        self, returncode: int, stdout: str = "", stderr: str = ""
    ) -> MagicMock:
        m = MagicMock()
        m.returncode = returncode
        m.stdout = stdout
        m.stderr = stderr
        return m

    def test_cmd_not_found_skips_preflight_without_raise(self) -> None:
        """SRS-427/SRS-428: constructor must not raise; unavailable cmd skips with rc 0."""
        f = _make_temp_file(self.tmp, "missing_tool.py")
        with patch("shutil.which", return_value=None):
            checker = StaticCheckCommand(cmd="nonexistent_tool_xyz", inputs=[str(f)])
            with patch("builtins.print") as mock_print:
                rc = checker.run()
        self.assertEqual(rc, 0)
        mock_print.assert_not_called()

    def test_empty_file_list_warns(self) -> None:
        """!
        @brief Empty resolved file list emits a warning to stderr and returns 0 (SRS-245, SRS-670).
        expected_output: rc 0 and a `Warning` line on stderr; no subprocess executed.
        """
        with (
            patch("sys.stderr", new_callable=StringIO) as mock_err,
            patch("subprocess.run") as mock_run,
        ):
            checker = StaticCheckCommand(cmd="mytool", inputs=[])
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertIn("Warning", mock_err.getvalue())
        mock_run.assert_not_called()

    def test_label_includes_cmd_name(self) -> None:
        """LABEL is set to 'Command[<cmd>]' after successful init."""
        with patch("shutil.which", return_value="/usr/bin/mytool"):
            checker = StaticCheckCommand(cmd="mytool", inputs=[])
        self.assertEqual(checker.LABEL, "Command[mytool]")

    def test_ok_branch(self) -> None:
        """Command OK branch: prints header and Result: OK."""
        f = _make_temp_file(self.tmp, "ok.py")
        with patch("shutil.which", return_value="/usr/bin/mytool"), patch("subprocess.run", return_value=self._make_completed(0)), patch("builtins.print") as mock_print:
            checker = StaticCheckCommand(cmd="mytool", inputs=[str(f)])
            rc = checker.run()
        self.assertEqual(rc, 0)
        calls = [str(c.args[0]) for c in mock_print.call_args_list]
        self.assertTrue(any("Static-Check(Command[mytool])" in s for s in calls))
        self.assertIn("Result: OK", calls)

    def test_fail_branch(self) -> None:
        """Command FAIL branch: prints Result: FAIL and Evidence."""
        f = _make_temp_file(self.tmp, "fail.py")
        evidence = "found issue in file"
        with patch("shutil.which", return_value="/usr/bin/mytool"), patch(
            "subprocess.run", return_value=self._make_completed(1, stdout=evidence)
        ), patch("builtins.print") as mock_print:
            checker = StaticCheckCommand(cmd="mytool", inputs=[str(f)])
            rc = checker.run()
        self.assertEqual(rc, 1)
        calls = [str(c.args[0]) for c in mock_print.call_args_list]
        self.assertIn("Result: FAIL", calls)
        self.assertIn("Evidence:", calls)
        self.assertTrue(any(evidence in s for s in calls))

    def test_command_not_on_path_at_runtime(self) -> None:
        """FileNotFoundError at subprocess.run emits FAIL evidence."""
        f = _make_temp_file(self.tmp, "runtime_fail.py")
        with patch("shutil.which", return_value="/usr/bin/gone"), patch("subprocess.run", side_effect=FileNotFoundError), patch("builtins.print") as mock_print:
            checker = StaticCheckCommand(cmd="gone", inputs=[str(f)])
            rc = checker.run()
        self.assertEqual(rc, 1)
        calls = [str(c.args[0]) for c in mock_print.call_args_list]
        self.assertIn("Result: FAIL", calls)

    def test_invokes_cmd_with_filepath(self) -> None:
        """Subprocess call includes the cmd name and filepath."""
        f = _make_temp_file(self.tmp, "invoke_check.py")
        with patch("shutil.which", return_value="/usr/bin/mytool"), patch(
            "subprocess.run", return_value=self._make_completed(0)
        ) as mock_run:
            checker = StaticCheckCommand(cmd="mytool", inputs=[str(f)])
            with patch("builtins.print"):
                checker.run()
        cmd_used = mock_run.call_args[0][0]
        self.assertEqual(cmd_used[0], "mytool")
        self.assertIn(str(f.resolve()), cmd_used)

    def test_extra_args_forwarded(self) -> None:
        """extra_args are forwarded before filepath in subprocess call."""
        f = _make_temp_file(self.tmp, "extra.py")
        with patch("shutil.which", return_value="/usr/bin/mytool"), patch(
            "subprocess.run", return_value=self._make_completed(0)
        ) as mock_run:
            checker = StaticCheckCommand(
                cmd="mytool", inputs=[str(f)], extra_args=["--flag"]
            )
            with patch("builtins.print"):
                checker.run()
        cmd_used = mock_run.call_args[0][0]
        self.assertEqual(cmd_used, ["mytool", "--flag", str(f.resolve())])


# ---------------------------------------------------------------------------
# run_static_check dispatcher
# ---------------------------------------------------------------------------


class TestRunStaticCheck(unittest.TestCase):
    """Tests for the run_static_check CLI dispatcher."""

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "dispatcher"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_no_subcommand_raises_req_error(self) -> None:
        """Empty argv raises ReqError."""
        with self.assertRaises(ReqError):
            run_static_check([])

    def test_unknown_subcommand_raises_req_error(self) -> None:
        """Unknown subcommand raises ReqError."""
        with self.assertRaises(ReqError):
            run_static_check(["unknown_sub"])

    def test_removed_checker_tokens_raise_req_error(self) -> None:
        """!
        @brief SRS-668: removed `dummy`, `pylance`, and `ruff` checker tokens are rejected.
        expected_exception: ReqError with exit code 1 for every removed checker token.
        """
        f = _make_temp_file(self.tmp, "removed.py")
        for removed in ("dummy", "pylance", "ruff"):
            with self.subTest(removed=removed):
                with self.assertRaises(ReqError) as ctx:
                    run_static_check([removed, str(f)])
                self.assertEqual(ctx.exception.code, 1)
                self.assertIn("command", ctx.exception.message)

    def test_command_subcommand_missing_cmd_raises_req_error(self) -> None:
        """'command' without <cmd> raises ReqError."""
        with self.assertRaises(ReqError):
            run_static_check(["command"])

    def test_command_subcommand_dispatches_correctly(self) -> None:
        """'command <cmd>' with available tool dispatches StaticCheckCommand."""
        f = _make_temp_file(self.tmp, "c.py")
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        with patch("shutil.which", return_value="/usr/bin/mytool"), patch("subprocess.run", return_value=mock_result), patch("builtins.print"):
            rc = run_static_check(["command", "mytool", str(f)])
        self.assertEqual(rc, 0)

    def test_double_star_glob_resolves_recursively(self) -> None:
        """** glob pattern in FILES resolves nested files recursively (SRS-245)."""
        subdir = self.tmp / "pkg"
        subdir.mkdir()
        _make_temp_file(self.tmp, "top.py")
        _make_temp_file(subdir, "nested.py")
        pattern = str(self.tmp / "**" / "*.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ),
            patch("builtins.print") as mock_print,
        ):
            rc = run_static_check(["command", "mytool", pattern])
        self.assertEqual(rc, 0)
        calls = [str(c.args[0]) for c in mock_print.call_args_list]
        headers = [s for s in calls if "Static-Check(Command[mytool])" in s]
        # Header format: "# Static-Check(Command[mytool]): <filepath>"
        names_in_headers = [
            Path(h.split(": ", 1)[1].split(" ")[0]).name for h in headers
        ]
        self.assertIn("top.py", names_in_headers)
        self.assertIn("nested.py", names_in_headers)

    def test_empty_resolved_files_returns_zero(self) -> None:
        """When no files resolve, returns 0 (warning behavior is covered by TestStaticCheckCommand)."""
        # Empty file list: no FILES arg; the warning is printed to stderr but the exit code is 0.
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("builtins.print"),
        ):
            rc = run_static_check(["command", "mytool"])
        self.assertEqual(rc, 0)


# ---------------------------------------------------------------------------
# Integration: CLI main() wires test-static-check
# ---------------------------------------------------------------------------


class TestCLIIntegrationStaticCheck(unittest.TestCase):
    """Integration tests: ensure cli.main() dispatches test-static-check."""

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "cli_integration"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_main_dispatches_command(self) -> None:
        """!
        @brief cli.main(['test-static-check', 'command', <cmd>, <file>]) returns 0 (SRS-668).
        expected_output: rc 0 with the Command checker dispatched in verbose mode.
        """
        from usereq import cli

        f = _make_temp_file(self.tmp, "main_command.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ),
            patch("builtins.print"),
        ):
            rc = cli.main(["test-static-check", "command", "mytool", str(f)])
        self.assertEqual(rc, 0)

    def test_main_rejects_removed_checker_tokens(self) -> None:
        """!
        @brief SRS-668: removed checker tokens fail with a non-zero exit through cli.main.
        expected_output: non-zero rc for `dummy`, `pylance`, and `ruff`.
        """
        from usereq import cli

        f = _make_temp_file(self.tmp, "main_removed.py")
        for removed in ("dummy", "pylance", "ruff"):
            with self.subTest(removed=removed):
                with patch("sys.stderr", new_callable=StringIO):
                    rc = cli.main(["test-static-check", removed, str(f)])
                self.assertNotEqual(rc, 0)

    def test_main_dispatches_unknown_subcommand(self) -> None:
        """cli.main(['test-static-check', 'badcmd']) returns non-zero."""
        from usereq import cli

        with patch("builtins.print"), patch("sys.stderr", new_callable=StringIO):
            rc = cli.main(["test-static-check", "badcmd"])
        self.assertNotEqual(rc, 0)

    def test_main_static_check_is_standalone(self) -> None:
        """test-static-check does not require --base or --here."""
        from usereq import cli

        f = _make_temp_file(self.tmp, "standalone.py")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ),
            patch("builtins.print"),
        ):
            rc = cli.main(["test-static-check", "command", "mytool", str(f)])
        self.assertEqual(rc, 0)


# ---------------------------------------------------------------------------
# fail_only mode tests (SRS-244, SRS-247)
# ---------------------------------------------------------------------------


class TestFailOnlyMode(unittest.TestCase):
    """!
    @brief Tests for `fail_only` mode of `StaticCheckCommand` (SRS-247).
    @details Verifies that when `fail_only=True`, passing checks produce no stdout output,
      and failing checks still emit header, Result: FAIL, Evidence, and trailing blank line.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "fail_only"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _make_proc_result(
        self, rc: int, stdout: str = "", stderr: str = ""
    ) -> MagicMock:
        """!
        @brief Create a mock subprocess result.
        @param rc Return code.
        @param stdout Mocked stdout content.
        @param stderr Mocked stderr content.
        @return MagicMock with returncode, stdout, stderr attributes.
        """
        m = MagicMock()
        m.returncode = rc
        m.stdout = stdout
        m.stderr = stderr
        return m

    def test_command_fail_only_false_produces_output(self) -> None:
        """!
        @brief StaticCheckCommand with fail_only=False emits the SRS-244 header, `Result: OK`, and one blank line.
        expected_output: rc 0 and stdout `# Static-Check(Command[mytool]): <abs file>\nResult: OK\n\n`.
        """
        f = _make_temp_file(self.tmp, "ok.py")
        out = StringIO()
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", return_value=self._make_proc_result(0)),
            patch("sys.stdout", out),
        ):
            checker = StaticCheckCommand(cmd="mytool", inputs=[str(f)])
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(
            out.getvalue(),
            f"# Static-Check(Command[mytool]): {f.resolve()}\nResult: OK\n\n",
        )

    def test_command_fail_only_pass_no_output(self) -> None:
        """StaticCheckCommand with fail_only=True produces no output on pass (SRS-244)."""
        f = _make_temp_file(self.tmp, "ok.c", "int main(){return 0;}\n")
        out = StringIO()
        with patch("shutil.which", return_value="/usr/bin/cppcheck"), patch("subprocess.run", return_value=self._make_proc_result(0)), patch("sys.stdout", out):
            checker = StaticCheckCommand(
                cmd="cppcheck", inputs=[str(f)], fail_only=True
            )
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue(), "")

    def test_command_fail_only_fail_emits_output(self) -> None:
        """StaticCheckCommand with fail_only=True still emits header+FAIL on failure (SRS-244)."""
        f = _make_temp_file(self.tmp, "bad.c", "int main(){return 0;}\n")
        out = StringIO()
        with patch("shutil.which", return_value="/usr/bin/cppcheck"), patch(
            "subprocess.run", return_value=self._make_proc_result(1, "syntax error")
        ), patch("sys.stdout", out):
            checker = StaticCheckCommand(
                cmd="cppcheck", inputs=[str(f)], fail_only=True
            )
            rc = checker.run()
        self.assertEqual(rc, 1)
        output = out.getvalue()
        self.assertIn("Static-Check(Command[cppcheck])", output)
        self.assertIn("Result: FAIL", output)
        self.assertIn("Evidence:", output)
        self.assertIn("syntax error", output)

    def test_dispatch_fail_only_kwarg_forwarded(self) -> None:
        """!
        @brief dispatch_static_check_for_file forwards fail_only to the checker (SRS-261).
        expected_output: rc 0 and empty stdout for a passing Command check in fail_only mode.
        """
        f = _make_temp_file(self.tmp, "x.py")
        out = StringIO()
        cfg = {"module": "Command", "cmd": "mytool"}
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", return_value=self._make_proc_result(0)),
            patch("sys.stdout", out),
        ):
            rc = dispatch_static_check_for_file(str(f), cfg, fail_only=True)
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue(), "")

    def test_dispatch_fail_only_default_false(self) -> None:
        """!
        @brief dispatch_static_check_for_file defaults fail_only to False (SRS-261).
        expected_output: rc 0 with the `Result: OK` block on stdout.
        """
        f = _make_temp_file(self.tmp, "x.py")
        out = StringIO()
        cfg = {"module": "Command", "cmd": "mytool"}
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", return_value=self._make_proc_result(0)),
            patch("sys.stdout", out),
        ):
            rc = dispatch_static_check_for_file(str(f), cfg)
        self.assertEqual(rc, 0)
        self.assertIn("Result: OK", out.getvalue())


# ---------------------------------------------------------------------------
# parse_enable_static_check tests (SRS-260, SRS-262)
# ---------------------------------------------------------------------------


class TestParseEnableStaticCheck(unittest.TestCase):
    """!
    @brief Tests for parse_enable_static_check (SRS-260, SRS-262).
    @details Covers happy paths for the Command module, error cases (missing =,
      unknown lang, unknown module, missing cmd), and case-insensitivity.
    """

    def test_removed_module_names_raise_req_error(self) -> None:
        """!
        @brief SRS-250: removed module names Dummy, Pylance, and Ruff are rejected.
        expected_exception: ReqError with exit code 1 naming Command as the only valid module.
        """
        for removed in ("Dummy", "Pylance", "Ruff"):
            with self.subTest(removed=removed):
                with self.assertRaises(ReqError) as ctx:
                    parse_enable_static_check(f"Python={removed}")
                self.assertEqual(ctx.exception.code, 1)
                self.assertIn("Command", ctx.exception.message)

    def test_command_module_with_cmd_and_params(self) -> None:
        """C=Command,/usr/bin/cppcheck,--check-library produces cmd and params."""
        lang, cfg = parse_enable_static_check(
            "C=Command,/usr/bin/cppcheck,--check-library"
        )
        self.assertEqual(lang, "C")
        self.assertEqual(cfg["module"], "Command")
        self.assertEqual(cfg["cmd"], "/usr/bin/cppcheck")
        self.assertEqual(cfg["params"], ["--check-library"])

    def test_command_module_with_cmd_only(self) -> None:
        """c++=Command,cppcheck produces cmd without params key."""
        lang, cfg = parse_enable_static_check("c++=Command,cppcheck")
        self.assertEqual(lang, "C++")
        self.assertEqual(cfg["module"], "Command")
        self.assertEqual(cfg["cmd"], "cppcheck")
        self.assertNotIn("params", cfg)

    def test_command_module_multiple_params(self) -> None:
        """Multiple params after cmd are stored as list."""
        _lang, cfg = parse_enable_static_check("C=Command,cppcheck,--a,--b,--c flag")
        self.assertEqual(cfg["params"], ["--a", "--b", "--c flag"])

    def test_command_module_param_with_comma(self) -> None:
        """Quoted param containing commas is preserved and unquoted (SRS-250)."""
        lang, cfg = parse_enable_static_check(
            'Python=Command,ruff,--select=ALL,"--enable=warning,style,performance,portability"'
        )
        self.assertEqual(lang, "Python")
        self.assertEqual(cfg["module"], "Command")
        self.assertEqual(cfg["cmd"], "ruff")
        self.assertEqual(
            cfg["params"],
            ["--select=ALL", "--enable=warning,style,performance,portability"],
        )

    def test_command_module_param_with_comma_single_quotes(self) -> None:
        """Single-quoted param containing commas is preserved and unquoted (SRS-250)."""
        lang, cfg = parse_enable_static_check(
            "C=Command,cppcheck,--error-exitcode=1,'--enable=warning,style,performance,portability',--std=c11"
        )
        self.assertEqual(lang, "C")
        self.assertEqual(cfg["module"], "Command")
        self.assertEqual(cfg["cmd"], "cppcheck")
        self.assertEqual(
            cfg["params"],
            [
                "--error-exitcode=1",
                "--enable=warning,style,performance,portability",
                "--std=c11",
            ],
        )

    def test_lang_case_insensitive(self) -> None:
        """Language name matching is case-insensitive (SRS-249)."""
        for raw in ("python", "PYTHON", "Python", "PyThOn"):
            lang, _ = parse_enable_static_check(f"{raw}=Command,tool")
            self.assertEqual(lang, "Python")

    def test_module_case_insensitive(self) -> None:
        """Module name matching is case-insensitive (SRS-250)."""
        for raw in ("command", "COMMAND", "Command"):
            _, cfg = parse_enable_static_check(f"Python={raw},tool")
            self.assertEqual(cfg["module"], "Command")

    def test_lang_alias_cpp(self) -> None:
        """'cpp' alias resolves to canonical 'C++' (SRS-258)."""
        lang, _ = parse_enable_static_check("cpp=Command,tool")
        self.assertEqual(lang, "C++")

    def test_lang_alias_csharp(self) -> None:
        """'csharp' alias resolves to canonical 'C#' (SRS-258)."""
        lang, _ = parse_enable_static_check("csharp=Command,tool")
        self.assertEqual(lang, "C#")

    def test_lang_alias_js(self) -> None:
        """'js' alias resolves to canonical 'JavaScript' (SRS-258)."""
        lang, _ = parse_enable_static_check("js=Command,tool")
        self.assertEqual(lang, "JavaScript")

    def test_lang_alias_ts(self) -> None:
        """'ts' alias resolves to canonical 'TypeScript' (SRS-258)."""
        lang, _ = parse_enable_static_check("ts=Command,tool")
        self.assertEqual(lang, "TypeScript")

    def test_lang_alias_sh(self) -> None:
        """'sh' alias resolves to canonical 'Shell' (SRS-258)."""
        lang, _ = parse_enable_static_check("sh=Command,tool")
        self.assertEqual(lang, "Shell")

    def test_missing_equals_raises_req_error(self) -> None:
        """Missing '=' separator raises ReqError with code 1."""
        with self.assertRaises(ReqError) as ctx:
            parse_enable_static_check("PythonCommand")
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("=", ctx.exception.message)

    def test_unknown_language_raises_req_error(self) -> None:
        """Unknown language raises ReqError with code 1."""
        with self.assertRaises(ReqError) as ctx:
            parse_enable_static_check("UnknownLang=Command,tool")
        self.assertEqual(ctx.exception.code, 1)

    def test_unknown_module_raises_req_error(self) -> None:
        """Unknown module raises ReqError with code 1."""
        with self.assertRaises(ReqError) as ctx:
            parse_enable_static_check("Python=UnknownModule")
        self.assertEqual(ctx.exception.code, 1)

    def test_command_without_cmd_raises_req_error(self) -> None:
        """Command module without cmd argument raises ReqError."""
        with self.assertRaises(ReqError) as ctx:
            parse_enable_static_check("C=Command")
        self.assertEqual(ctx.exception.code, 1)

    def test_all_22_languages_recognized(self) -> None:
        """All 22 canonical languages from SRS-249 are recognized."""
        canonical_langs = {
            "Python",
            "C",
            "C++",
            "C#",
            "Rust",
            "JavaScript",
            "TypeScript",
            "Java",
            "Go",
            "Ruby",
            "PHP",
            "Swift",
            "Kotlin",
            "Scala",
            "Lua",
            "Shell",
            "Perl",
            "Haskell",
            "Zig",
            "Elixir",
            "Verilog",
            "SystemVerilog",
        }
        recognized = set(STATIC_CHECK_LANG_CANONICAL.values())
        self.assertEqual(recognized, canonical_langs)
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("verilog"), "Verilog")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("vlog"), "Verilog")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("systemverilog"), "SystemVerilog")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("sv"), "SystemVerilog")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("system-verilog"), "SystemVerilog")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL.get("system_verilog"), "SystemVerilog")


# ---------------------------------------------------------------------------
# STATIC_CHECK_EXT_TO_LANG tests (SRS-259, SRS-262)
# ---------------------------------------------------------------------------


class TestStaticCheckExtToLang(unittest.TestCase):
    """!
    @brief Tests for STATIC_CHECK_EXT_TO_LANG mapping (SRS-259, SRS-262).
    @details Verifies extension-to-language mapping for all 22 SRS-131 languages.
    """

    def test_py_maps_to_python(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".py"), "Python")

    def test_c_maps_to_c(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".c"), "C")

    def test_cpp_maps_to_cpp(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".cpp"), "C++")

    def test_cs_maps_to_csharp(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".cs"), "C#")

    def test_rs_maps_to_rust(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".rs"), "Rust")

    def test_js_maps_to_javascript(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".js"), "JavaScript")

    def test_mjs_maps_to_javascript(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".mjs"), "JavaScript")

    def test_ts_maps_to_typescript(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".ts"), "TypeScript")

    def test_java_maps_to_java(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".java"), "Java")

    def test_go_maps_to_go(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".go"), "Go")

    def test_rb_maps_to_ruby(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".rb"), "Ruby")

    def test_ex_maps_to_elixir(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".ex"), "Elixir")

    def test_sh_maps_to_shell(self) -> None:
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".sh"), "Shell")

    def test_hdl_extensions_map_correctly(self) -> None:
        """@satisfies SRS-259, SRS-831, SRS-832"""
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".v"), "Verilog")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".vh"), "Verilog")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".sv"), "SystemVerilog")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".svh"), "SystemVerilog")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG.get(".sva"), "SystemVerilog")

    def test_unknown_ext_returns_none(self) -> None:
        self.assertIsNone(STATIC_CHECK_EXT_TO_LANG.get(".xyz"))

    def test_covers_38_extensions(self) -> None:
        """All 38 canonical language extensions (including headers, TSX/JSX, CJS/MTS/CTS, EXS, PM, Verilog/SV) are mapped."""
        self.assertEqual(len(STATIC_CHECK_EXT_TO_LANG), 38)


# ---------------------------------------------------------------------------
# dispatch_static_check_for_file tests (SRS-261, SRS-262)
# ---------------------------------------------------------------------------


class TestDispatchStaticCheckForFile(unittest.TestCase):
    """!
    @brief Tests for dispatch_static_check_for_file (SRS-261, SRS-262).
    @details Covers dispatch to each module type with mocked subprocess/which,
      unknown module error, and Command missing-cmd error.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "dispatch_single"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _make_proc_result(self, rc: int, stdout: str = "") -> MagicMock:
        m = MagicMock()
        m.returncode = rc
        m.stdout = stdout
        m.stderr = ""
        return m

    def test_dispatch_removed_module_raises(self) -> None:
        """!
        @brief Removed module tokens are rejected by the dispatcher (SRS-250, SRS-261).
        expected_exception: ReqError with exit code 1.
        """
        f = _make_temp_file(self.tmp, "a.py")
        for removed in ("Dummy", "Pylance", "Ruff"):
            with self.subTest(removed=removed):
                with self.assertRaises(ReqError) as ctx:
                    dispatch_static_check_for_file(str(f), {"module": removed})
                self.assertEqual(ctx.exception.code, 1)

    def test_dispatch_pyright_command_forwards_runtime_context(self) -> None:
        """!
        @brief Command pyright dispatch forwards params and `project_base` without interpreter flags (SRS-261, SRS-427).
        expected_output: argv `pyright --outputjson <abs file>` with no `sys.executable` token.
        """
        f = _make_temp_file(self.tmp, "b_ctx.py")
        (self.tmp / "src").mkdir(exist_ok=True)
        cfg = {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch("subprocess.run", return_value=self._make_proc_result(0)) as mock_run,
            patch("builtins.print"),
        ):
            rc = dispatch_static_check_for_file(
                str(f),
                cfg,
                project_base=self.tmp,
            )
        self.assertEqual(rc, 0)
        cmd_used = mock_run.call_args.args[0]
        self.assertEqual(cmd_used, ["pyright", "--outputjson", str(f.resolve())])
        self.assertNotIn(sys.executable, cmd_used)

    def test_dispatch_pyright_command_fail(self) -> None:
        """!
        @brief Command pyright dispatch returns 1 when the checker exits non-zero (SRS-261).
        expected_output: rc 1.
        """
        f = _make_temp_file(self.tmp, "b2.py")
        cfg = {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch(
                "subprocess.run", return_value=self._make_proc_result(1, "type error")
            ),
            patch("builtins.print"),
        ):
            rc = dispatch_static_check_for_file(str(f), cfg)
        self.assertEqual(rc, 1)

    def test_dispatch_command_module_ok(self) -> None:
        """Command module dispatches to StaticCheckCommand; returns 0 on success."""
        f = _make_temp_file(self.tmp, "d.c")
        cfg = {"module": "Command", "cmd": "cppcheck"}
        with patch("shutil.which", return_value="/usr/bin/cppcheck"), patch("subprocess.run", return_value=self._make_proc_result(0)), patch("builtins.print"):
            rc = dispatch_static_check_for_file(str(f), cfg)
        self.assertEqual(rc, 0)

    def test_dispatch_command_with_params(self) -> None:
        """Command module forwards params to subprocess."""
        f = _make_temp_file(self.tmp, "e.c")
        cfg = {"module": "Command", "cmd": "cppcheck", "params": ["--enable=all"]}
        with patch("shutil.which", return_value="/usr/bin/cppcheck"), patch(
            "subprocess.run", return_value=self._make_proc_result(0)
        ) as mock_run, patch("builtins.print"):
            dispatch_static_check_for_file(str(f), cfg)
        cmd_args = mock_run.call_args[0][0]
        self.assertIn("--enable=all", cmd_args)

    def test_dispatch_command_missing_cmd_raises(self) -> None:
        """Command module without 'cmd' key raises ReqError."""
        f = _make_temp_file(self.tmp, "f.c")
        cfg = {"module": "Command"}
        with self.assertRaises(ReqError):
            dispatch_static_check_for_file(str(f), cfg)

    def test_dispatch_unknown_module_raises(self) -> None:
        """Unknown module name raises ReqError."""
        f = _make_temp_file(self.tmp, "g.py")
        cfg = {"module": "UnknownModule"}
        with self.assertRaises(ReqError):
            dispatch_static_check_for_file(str(f), cfg)

    def test_dispatch_module_case_insensitive(self) -> None:
        """!
        @brief Module dispatch is case-insensitive (`command` resolves to StaticCheckCommand) (SRS-261).
        expected_output: rc 0.
        """
        f = _make_temp_file(self.tmp, "h.py")
        cfg = {"module": "command", "cmd": "mytool"}
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch("subprocess.run", return_value=self._make_proc_result(0)),
            patch("builtins.print"),
        ):
            rc = dispatch_static_check_for_file(str(f), cfg)
        self.assertEqual(rc, 0)

    def test_dispatch_outputs_append_trailing_blank_separator_line(self) -> None:
        """Command outputs append one blank separator line per file block in verbose mode (SRS-244)."""
        py_file = _make_temp_file(self.tmp, "compact.py")
        c_file = _make_temp_file(self.tmp, "compact.c", "int main(){return 0;}\n")

        def _capture(cfg: dict, file_path: Path) -> tuple[int, str]:
            out = StringIO()
            with patch("subprocess.run", return_value=self._make_proc_result(0)), patch("shutil.which", return_value="/usr/bin/cppcheck"), patch("sys.stdout", out):
                rc_local = dispatch_static_check_for_file(str(file_path), cfg)
            return rc_local, out.getvalue()

        checks = [
            (
                {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]},
                py_file,
            ),
            ({"module": "Command", "cmd": "ruff", "params": ["check"]}, py_file),
            ({"module": "Command", "cmd": "cppcheck"}, c_file),
        ]
        for cfg, file_path in checks:
            rc, output = _capture(cfg, file_path)
            self.assertEqual(rc, 0)
            self.assertTrue(output.endswith("\n\n"))
            self.assertEqual(output.count("\n\n"), 1)

    def test_dispatch_report_commands_renders_command_line(self) -> None:
        """!
        @brief SRS-261/SRS-673/SRS-699/SRS-700: report_commands=True renders the command header without fences for empty output, Result line, one blank line.
        expected_output: rc 0 and stdout `# Static-Check(Command[ruff] (scan-by-file)): ruff check <abs file>\nResult: OK\n\n`.
        """
        f = _make_temp_file(self.tmp, "report.py")
        out = StringIO()
        cfg = {"module": "Command", "cmd": "ruff", "params": ["check"]}
        with (
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch("subprocess.run", return_value=self._make_proc_result(0)),
            patch("sys.stdout", out),
        ):
            rc = dispatch_static_check_for_file(str(f), cfg, report_commands=True)
        self.assertEqual(rc, 0)
        self.assertEqual(
            out.getvalue(),
            f"# Static-Check(Command[ruff] (scan-by-file)): ruff check {f.resolve()}\nResult: OK\n\n",
        )


# ---------------------------------------------------------------------------
# files-static-check CLI dispatch tests (SRS-253, SRS-254, SRS-255, SRS-262)
# ---------------------------------------------------------------------------


class TestFilesStaticCheckCLI(GlobalConfigIsolatedTestCase):
    """!
    @brief Tests for files-static-check CLI subcommand (SRS-253, SRS-254, SRS-255, SRS-262).
    @details Covers: files with known/unknown extensions, missing project-local config file,
      dispatch per extension language, exit code propagation.
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "files_sc_cli"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=self.tmp, check=True, capture_output=True)  # nosec B603 B607

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _write_config(self, sc_config: dict) -> None:
        """Write the project-local config file with base fields and given static-check section."""
        payload = {
            "docs-dir": "docs",
            "tests-dir": "tests",
            "src-dir": ["src"],
            "static-check": self._wrap_sc(sc_config),
        }
        self.write_project_config(payload)

    def test_files_static_check_command_language(self) -> None:
        """!
        @brief files-static-check dispatches the configured Command entry for a .py file (SRS-253).
        expected_output: rc 0 with one PATH-resolved checker subprocess.
        """
        from usereq import cli

        f = _make_temp_file(self.tmp, "main.py")
        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ) as mock_run,
            patch("builtins.print"),
        ):
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 0)
        self.assertEqual(mock_run.call_args.args[0], ["mytool", str(f.resolve())])

    def test_files_static_check_unknown_extension_skipped(self) -> None:
        """files-static-check skips files with unrecognized extension."""
        from usereq import cli

        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        f = _make_temp_file(self.tmp, "file.unknown_ext")
        with patch("builtins.print"), patch("sys.stderr", new_callable=StringIO):
            rc = cli.main(
                ["files-static-check", "--prj-base", str(self.tmp), str(f)]
            )
        self.assertEqual(rc, 0)

    def test_files_static_check_no_config_silently_uses_defaults(self) -> None:
        """!
        @brief SRS-254/SRS-424/SRS-428/SRS-674/SRS-795: absent config applies defaults and
          warns once per unavailable checker on stderr while exiting 0 with no stdout.
        """
        from usereq import cli

        if self.config_path.exists():
            self.config_path.unlink()
        f = _make_temp_file(self.tmp, "main.py")
        with (
            patch("shutil.which", return_value=None),
            patch("sys.stderr", new_callable=StringIO) as mock_err,
            patch("sys.stdout", new_callable=StringIO) as mock_out,
        ):
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 0)
        self.assertEqual(mock_out.getvalue(), "")
        err_text = mock_err.getvalue()
        self.assertIn(
            "  Warning: skipping unavailable static checker 'pyright' for language 'Python'.",
            err_text,
        )
        self.assertIn(
            "  Warning: skipping unavailable static checker 'ruff' for language 'Python'.",
            err_text,
        )
        self.assertIn(
            "  Warning: skipping unavailable static checker 'bandit' for language 'Python'.",
            err_text,
        )

    def test_files_static_check_defaults_print_command_report_blocks(self) -> None:
        """!
        @brief SRS-620/SRS-673/SRS-699/SRS-700: the Python defaults run as PATH-resolved Command checkers with report blocks.
        expected_output: rc 0 and stdout blocks `# Static-Check(Command[pyright] (scan-by-file)): pyright --outputjson <file>`,
          `# Static-Check(Command[ruff] (scan-by-file)): ruff check --output-format concise --no-fix <file>`, and
          `# Static-Check(Command[bandit] (scan-by-file)): bandit -q -r -f custom --msg-template '{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}' <file>`, each
          fence-free (empty checker output) and followed by `Result: OK` and one blank line (SRS-700, SRS-701).
        """
        from usereq import cli

        if self.config_path.exists():
            self.config_path.unlink()
        f = _make_temp_file(self.tmp, "main.py")
        with (
            patch("shutil.which", return_value="/usr/bin/tool"),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ),
            patch("sys.stdout", new_callable=StringIO) as mock_out,
        ):
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 0)
        target = f.resolve()
        ruff_cmd = "ruff check --output-format concise --no-fix"
        self.assertEqual(
            mock_out.getvalue(),
            f"# Static-Check(Command[pyright] (scan-by-file)): pyright --outputjson {target}\n"
            "Result: OK\n\n"
            f"# Static-Check(Command[ruff] (scan-by-file)): {ruff_cmd} {target}\n"
            "Result: OK\n\n"
            f"# Static-Check(Command[bandit] (scan-by-file)): bandit -q -r -f custom --msg-template '{{abspath}}:{{line}}:{{col}}: {{severity}} [{{test_id}}] (confidence={{confidence}}) {{msg}}' {target}\n"
            "Result: OK\n\n",
        )

    def test_files_static_check_lang_not_in_config_skipped(self) -> None:
        """SRS-781/SRS-783: language explicitly disabled with empty checkers is skipped."""
        from usereq import cli

        self.write_project_config(
            {
                "docs-dir": "docs",
                "tests-dir": "tests",
                "src-dir": ["src"],
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "mytool"}],
                    },
                    "C": {"enabled": "disable", "checkers": []},
                },
            }
        )
        f = _make_temp_file(self.tmp, "prog.c", "int main(){return 0;}\n")
        with patch("builtins.print"):
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 0)

    def test_files_static_check_fail_propagates_exit_code(self) -> None:
        """!
        @brief files-static-check returns 1 and prints the fenced report block when the file fails (SRS-255, SRS-673, SRS-689, SRS-699).
        expected_output: rc 1 and stdout
          `# Static-Check(Command[pyright] (scan-by-file)): pyright --outputjson <abs file>\n```\ntype error\n```\nResult: ERROR\n\n`.
        """
        from usereq import cli

        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ]
            }
        )
        f = _make_temp_file(self.tmp, "bad.py")
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = "type error"
        mock_result.stderr = ""
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch("subprocess.run", return_value=mock_result),
            patch("sys.stdout", new_callable=StringIO) as mock_out,
        ):
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 1)
        self.assertEqual(
            mock_out.getvalue(),
            f"# Static-Check(Command[pyright] (scan-by-file)): pyright --outputjson {f.resolve()}\n"
            "```\ntype error\n```\n"
            "Result: ERROR\n\n",
        )

    def test_files_static_check_multiple_files_mixed(self) -> None:
        """Mixed pass/fail across files: overall exit code 1."""
        from usereq import cli

        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ]
            }
        )
        f1 = _make_temp_file(self.tmp, "ok.py")
        f2 = _make_temp_file(self.tmp, "fail.py")
        results = [
            MagicMock(returncode=0, stdout="", stderr=""),
            MagicMock(returncode=1, stdout="err", stderr=""),
        ]
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch("subprocess.run", side_effect=results),
            patch("builtins.print"),
        ):
            rc = cli.main(
                [
                    "files-static-check",
                    "--prj-base",
                    str(self.tmp),
                    str(f1),
                    str(f2),
                ]
            )
        self.assertEqual(rc, 1)

    def test_files_static_check_runs_all_entries_for_language_in_order(self) -> None:
        """One file runs all configured entries for language in insertion order."""
        from usereq import cli

        f = _make_temp_file(self.tmp, "multi.py")
        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "cppcheck"},
                    {
                        "module": "Command",
                        "cmd": "clang-format",
                        "params": ["--dry-run", "--Werror"],
                    },
                ]
            }
        )
        with patch(
            "usereq.static_check.dispatch_static_check_for_file", side_effect=[0, 0]
        ) as mock_dispatch:
            rc = cli.main(["files-static-check", "--prj-base", str(self.tmp), str(f)])
        self.assertEqual(rc, 0)
        self.assertEqual(mock_dispatch.call_count, 2)
        self.assertEqual(mock_dispatch.call_args_list[0].args[1]["cmd"], "cppcheck")
        self.assertEqual(mock_dispatch.call_args_list[1].args[1]["cmd"], "clang-format")
        self.assertEqual(
            mock_dispatch.call_args_list[0].kwargs["project_base"], self.tmp.resolve()
        )
        self.assertNotIn("src_dirs", mock_dispatch.call_args_list[0].kwargs)

    def test_files_static_check_command_invokes_params_before_filename(self) -> None:
        """Command entry runs as cmd + params + filepath for --files-static-check."""
        from usereq import cli

        f = _make_temp_file(self.tmp, "order.js", "const x = 1;\n")
        self._write_config(
            {
                "JavaScript": [
                    {"module": "Command", "cmd": "node", "params": ["--check"]}
                ]
            }
        )
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        with patch("shutil.which", return_value="/usr/bin/node"), patch("subprocess.run", return_value=mock_result) as mock_run, patch("builtins.print"):
            rc = cli.main(
                ["files-static-check", "--prj-base", str(self.tmp), str(f)]
            )
        self.assertEqual(rc, 0)
        cmd_used = mock_run.call_args[0][0]
        self.assertEqual(cmd_used, ["node", "--check", str(f.resolve())])


# ---------------------------------------------------------------------------
# static-check project-scan dispatch tests (SRS-256, SRS-257, SRS-262)
# ---------------------------------------------------------------------------


class TestStaticCheckProjectScan(GlobalConfigIsolatedTestCase):
    """!
    @brief Tests for static-check project-scan subcommand (SRS-256, SRS-257, SRS-262).
    @details Covers: file collection from src-dir, language dispatch, skip when not configured,
      exit code propagation, missing project-local config behavior.
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "project_sc"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=self.tmp, check=True, capture_output=True)  # nosec B603 B607
        (self.tmp / "src").mkdir()

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _write_config(self, sc_config: dict) -> None:
        payload = {
            "docs-dir": "docs",
            "tests-dir": "tests",
            "src-dir": ["src"],
        }
        if sc_config:
            payload["static-check"] = self._wrap_sc(sc_config)
        self.write_project_config(payload)

    @staticmethod
    def _checker_result_passthrough(result: MagicMock):
        """!
        @brief Build a `subprocess.run` side effect executing git commands and returning `result` otherwise.
        @param result Mocked checker result returned for every non-git invocation.
        @return Side-effect callable isolating the checker subprocess while keeping `git ls-files` real.
        """
        real_run = subprocess.run

        def _side_effect(*args, **kwargs):
            cmd = args[0]
            if isinstance(cmd, list) and cmd and cmd[0] == "git":
                return real_run(*args, **kwargs)
            return result

        return _side_effect

    def test_static_check_command_on_project_files(self) -> None:
        """!
        @brief static-check runs the configured PATH-resolved Command entry on src-dir Python files (SRS-256).
        expected_output: rc 0 with one checker subprocess per selected file.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.py")
        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch("shutil.which", return_value="/usr/bin/mytool"),
                patch(
                    "subprocess.run",
                    side_effect=self._checker_result_passthrough(
                        MagicMock(returncode=0, stdout="", stderr="")
                    ),
                ),
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)

    def test_static_check_prints_command_report_blocks(self) -> None:
        """!
        @brief SRS-673/SRS-796: static-check prints per-file blocks before scan-by-dir blocks.
        @details The per-file `mytool` entry prints one block per selected file during the
          per-file pass; the directory-scan-capable `ruff` entry prints one multi-root block
          during the SRS-588 root pass.
        """
        from usereq import cli

        f = _make_temp_file(self.tmp / "src", "report.py")
        self._write_config(
            {
                "Python": [
                    {
                        "module": "Command",
                        "cmd": "ruff",
                        "params": ["check"],
                        "scan-by-dir": True,
                    },
                    {"module": "Command", "cmd": "mytool"},
                ]
            }
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch(
                    "shutil.which",
                    side_effect=lambda cmd: f"/usr/bin/{cmd}"
                    if cmd in {"ruff", "mytool"}
                    else None,
                ),
                patch(
                    "subprocess.run",
                    side_effect=self._checker_result_passthrough(
                        MagicMock(returncode=0, stdout="0 errors\n", stderr="")
                    ),
                ),
                patch("sys.stdout", new_callable=StringIO) as mock_out,
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_out.getvalue(),
            f"# Static-Check(Command[mytool] (scan-by-file)): mytool {f.resolve()}\n"
            "```\n0 errors\n```\n"
            "Result: OK\n\n"
            f"# Static-Check(Command[ruff] (scan-by-dir)): ruff check {(self.tmp / 'src').resolve()}\n"
            "```\n0 errors\n```\n"
            "Result: OK\n\n",
        )

    def test_static_check_skips_unconfigured_language(self) -> None:
        """SRS-781/SRS-783: static-check skips files whose language is disabled."""
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.c", "int main(){return 0;}\n")
        self.write_project_config(
            {
                "docs-dir": "docs",
                "tests-dir": "tests",
                "src-dir": ["src"],
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "mytool"}],
                    },
                    "C": {"enabled": "disable", "checkers": []},
                },
            }
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with patch("builtins.print") as mock_print:
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        calls = [str(c.args[0]) for c in mock_print.call_args_list if c.args]
        self.assertFalse(any("Static-Check" in s for s in calls))

    def test_static_check_fail_propagates_exit_code(self) -> None:
        """!
        @brief static-check returns 1 when at least one file fails (SRS-257).
        @details `git ls-files` selection is pinned through `subprocess.check_output` so the
          `subprocess.run` checker mock (which also shadows the module-global `run` used by
          `check_output`) cannot empty the selection and route the run into the SRS-614
          zero-selection exit-0 path.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "bad.py")
        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ]
            }
        )
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = "type error"
        mock_result.stderr = ""
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch("shutil.which", return_value="/usr/bin/pyright"),
                patch(
                    "subprocess.run",
                    side_effect=self._checker_result_passthrough(mock_result),
                ),
                patch("builtins.print"),
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 1)

    def test_static_check_no_source_files_emits_empty_directive(self) -> None:
        """!
        @brief static-check prints the neutral empty-project payload without system-directive wrappers and exits 0.
        @satisfies SRS-614, SRS-615, SRS-616
        """
        from usereq import cli

        # src dir exists but is empty
        self._write_config({})
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        stdout_payload = mock_stdout.getvalue()
        self.assertIn("[STATUS]: SUCCESS", stdout_payload)
        self.assertIn("[STATIC_CHECK_RESULT]: NO_SOURCE_CODE_DETECTED", stdout_payload)
        self.assertIn(
            "No supported source files were detected in the configured project directories.",
            stdout_payload,
        )
        for forbidden in (
            "<system_directive>",
            "</system_directive>",
            "[CONTEXT_UPDATE]",
            "[AGENT_INSTRUCTIONS]",
        ):
            self.assertNotIn(forbidden, stdout_payload)

    def test_static_check_lang_filter_empty_does_not_emit_no_source_code_detected(
        self,
    ) -> None:
        """!
        @brief --lang filtering a non-empty project to zero files emits a neutral filter-empty line without NO_SOURCE_CODE_DETECTED.
        @satisfies SRS-614, SRS-616, SRS-617
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "app.py")
        self._write_config({})
        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            rc = cli.main(
                ["static-check", "--prj-base", str(self.tmp), "--lang", "rust"]
            )
        self.assertEqual(rc, 0)
        stdout_payload = mock_stdout.getvalue()
        self.assertEqual(
            stdout_payload.strip(),
            "No source files matched --lang filter (Rust).",
        )
        self.assertNotIn("NO_SOURCE_CODE_DETECTED", stdout_payload)
        self.assertNotIn("<system_directive>", stdout_payload)

    def test_static_check_fails_closed_on_git_ls_files_error_inside_git_repo(
        self,
    ) -> None:
        """!
        @brief Inside a Git repository, git ls-files failure raises a scan error instead of walking or emitting empty status.
        @satisfies SRS-181, SRS-814
        """
        import subprocess as _sp  # nosec B404

        from usereq import cli

        _make_temp_file(self.tmp / "src", "app.py")
        self._write_config({})
        real_run = _sp.run

        def _fail_ls_files(cmd, *args, **kwargs):
            if isinstance(cmd, list) and "ls-files" in cmd:
                failed = MagicMock()
                failed.returncode = 128
                failed.stdout = b""
                failed.stderr = b"fatal: index corrupted"
                return failed
            return real_run(cmd, *args, **kwargs)

        with (
            patch("subprocess.run", side_effect=_fail_ls_files),
            patch("sys.stdout", new_callable=StringIO) as mock_stdout,
            patch("sys.stderr", new_callable=StringIO) as mock_stderr,
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 1)
        self.assertNotIn("NO_SOURCE_CODE_DETECTED", mock_stdout.getvalue())
        self.assertIn("git ls-files failed", mock_stderr.getvalue())

    def test_static_check_requires_prj_base(self) -> None:
        """static-check requires the mandatory --prj-base argument (SRS-396, SRS-410)."""
        from usereq import cli

        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        with (
            patch("sys.stderr", new_callable=StringIO) as mock_stderr,
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc = cli.main(["static-check"])
        self.assertEqual(rc, 1)
        self.assertIn("--prj-base", mock_stderr.getvalue())

    def test_static_check_uses_prj_base(self) -> None:
        """static-check resolves project files from --prj-base."""
        from usereq import cli

        _make_temp_file(self.tmp / "src", "ok.py")
        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "subprocess.run",
                side_effect=self._checker_result_passthrough(
                    MagicMock(returncode=0, stdout="", stderr="")
                ),
            ),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)

    def test_static_check_runs_all_entries_for_language_in_order(self) -> None:
        """!
        @brief Project scan dispatches dir-capable entries per multi-path capability and per-file entries per file.
        @details SRS-584/SRS-585/SRS-702/SRS-703/SRS-784: `cppcheck` carries the explicit
          `"scan-by-dir": true` flag and is multi-path capable (one multi-root directory
          dispatch carrying the qualifying src root); `clang-format` resolves false
          (per-file dispatch). Entry order preserved.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "multi.py")
        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "cppcheck", "scan-by-dir": True},
                    {
                        "module": "Command",
                        "cmd": "clang-format",
                        "params": ["--dry-run", "--Werror"],
                    },
                ]
            }
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch(
                    "usereq.static_check.dispatch_static_check_for_directories",
                    return_value=0,
                ) as mock_dir,
                patch(
                    "usereq.static_check.dispatch_static_check_for_file", return_value=0
                ) as mock_file,
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        self.assertEqual(mock_dir.call_count, 1)
        self.assertEqual(
            mock_dir.call_args_list[0].args[0], [str((self.tmp / "src").resolve())]
        )
        self.assertEqual(mock_dir.call_args_list[0].args[1]["cmd"], "cppcheck")
        self.assertEqual(
            mock_dir.call_args_list[0].kwargs["project_base"], self.tmp.resolve()
        )
        self.assertEqual(mock_file.call_count, 1)
        self.assertEqual(mock_file.call_args_list[0].args[1]["cmd"], "clang-format")
        self.assertEqual(
            mock_file.call_args_list[0].kwargs["project_base"], self.tmp.resolve()
        )
        self.assertNotIn("src_dirs", mock_file.call_args_list[0].kwargs)

    def test_static_check_command_invokes_params_before_filename(self) -> None:
        """Project scan Command entry runs as cmd + params + filepath."""
        from usereq import cli

        f = _make_temp_file(self.tmp / "src", "order.js", "const y = 2;\n")
        self._write_config(
            {
                "JavaScript": [
                    {"module": "Command", "cmd": "node", "params": ["--check"]}
                ]
            }
        )
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        real_subprocess_run = subprocess.run

        def _run_side_effect(*args, **kwargs):
            cmd = args[0]
            if isinstance(cmd, list) and cmd and cmd[0] == "git":
                return real_subprocess_run(*args, **kwargs)
            return mock_result

        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with patch("shutil.which", return_value="/usr/bin/node"), patch("subprocess.run", side_effect=_run_side_effect) as mock_run, patch("builtins.print"):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        non_git_calls = [
            call.args[0]
            for call in mock_run.call_args_list
            if isinstance(call.args[0], list)
            and call.args[0]
            and call.args[0][0] != "git"
        ]
        self.assertEqual(len(non_git_calls), 1)
        cmd_used = non_git_calls[0]
        self.assertEqual(cmd_used, ["node", "--check", str(f.resolve())])

    def test_static_check_includes_tests_dir_files(self) -> None:
        """!
        @brief static-check includes files from both src-dir and tests-dir (SRS-256, SRS-336, SRS-337).
        """
        from usereq import cli

        (self.tmp / "tests").mkdir(exist_ok=True)
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch("shutil.which", return_value="/usr/bin/mytool"),
                patch(
                    "usereq.static_check.dispatch_static_check_for_file", return_value=0
                ) as mock_dispatch,
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        dispatched_files = [c.args[0] for c in mock_dispatch.call_args_list]
        dispatched_str = "\n".join(dispatched_files)
        self.assertIn("main.py", dispatched_str)
        self.assertIn("test_main.py", dispatched_str)

    def test_static_check_ignores_tests_fixtures_subtree(self) -> None:
        """!
        @brief static-check excludes files under tests-dir/fixtures from dispatch.
        """
        from usereq import cli

        fixtures_dir = self.tmp / "tests" / "fixtures"
        fixtures_dir.mkdir(parents=True, exist_ok=True)
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        fixture_file = _make_temp_file(
            fixtures_dir, "fixture_c.c", "int main(void){return 0;}\n"
        )
        self._write_config(
            {
                "Python": [{"module": "Command", "cmd": "mytool"}],
                "C": [{"module": "Command", "cmd": "mytool"}],
            }
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch("shutil.which", return_value="/usr/bin/mytool"),
                patch(
                    "usereq.static_check.dispatch_static_check_for_file", return_value=0
                ) as mock_dispatch,
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        dispatched_files = [c.args[0] for c in mock_dispatch.call_args_list]
        dispatched_str = "\n".join(dispatched_files)
        self.assertIn("main.py", dispatched_str)
        self.assertIn("test_main.py", dispatched_str)
        self.assertNotIn(str(fixture_file.resolve()), dispatched_files)

    def test_static_check_tests_dir_only(self) -> None:
        """!
        @brief static-check processes test files even when src-dir has no supported files (SRS-336).
        """
        from usereq import cli

        (self.tmp / "tests").mkdir(exist_ok=True)
        _make_temp_file(self.tmp / "src", "readme.txt", "not a source file\n")
        _make_temp_file(self.tmp / "tests", "test_core.py")
        self._write_config({"Python": [{"module": "Command", "cmd": "mytool"}]})
        old_cwd = os.getcwd()
        try:
            os.chdir(str(self.tmp))
            with (
                patch("shutil.which", return_value="/usr/bin/mytool"),
                patch(
                    "usereq.static_check.dispatch_static_check_for_file", return_value=0
                ) as mock_dispatch,
            ):
                rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        dispatched_files = [c.args[0] for c in mock_dispatch.call_args_list]
        dispatched_str = "\n".join(dispatched_files)
        self.assertIn("test_core.py", dispatched_str)


# ---------------------------------------------------------------------------
# scan-by-dir capability resolution tests (SRS-584, SRS-585)
# ---------------------------------------------------------------------------


class TestScanByDirResolution(unittest.TestCase):
    """!
    @brief Level 0 tests for scan-by-dir capability resolution (SRS-584, SRS-585, SRS-784).
    """

    def test_capability_matrix(self) -> None:
        """!
        @brief Capability defaults are true exactly for basename-normalized
          `{cppcheck, eslint, gosec, ruff}` (SRS-584).
        """
        from usereq.config_schema import static_check_dir_scan_default

        cases: list[tuple[object, object, bool]] = [
            ("Command", "cppcheck", True),
            ("Command", "eslint", True),
            ("Command", "gosec", True),
            ("Command", "ruff", True),
            ("Command", "/usr/local/bin/gosec", True),
            ("Command", "pyright", False),
            ("Command", "cargo", False),
            ("Command", "clang-format", False),
            ("Command", "node", False),
            ("command", "ruff", True),
            ("COMMAND", "node", False),
            ("Command", None, False),
            ("Legacy", None, False),
            (None, None, False),
        ]
        for module, cmd, expected in cases:
            with self.subTest(module=module, cmd=cmd):
                self.assertIs(static_check_dir_scan_default(module, cmd), expected)

    def test_entry_resolution_stored_overrides_default(self) -> None:
        """!
        @brief Omitted/non-boolean `scan-by-dir` defaults true for SRS-584 capable commands
          and false otherwise; explicit booleans override capability defaults (SRS-585, SRS-784).
        """
        from usereq.static_check import entry_scan_by_dir

        self.assertIs(entry_scan_by_dir({"module": "Command", "cmd": "cppcheck"}), True)
        self.assertIs(entry_scan_by_dir({"module": "Command", "cmd": "eslint"}), True)
        self.assertIs(entry_scan_by_dir({"module": "Command", "cmd": "gosec"}), True)
        self.assertIs(entry_scan_by_dir({"module": "Command", "cmd": "ruff"}), True)
        self.assertIs(
            entry_scan_by_dir({"module": "Command", "cmd": "ruff", "scan-by-dir": False}),
            False,
        )
        self.assertIs(
            entry_scan_by_dir({"module": "Command", "cmd": "ruff", "scan-by-dir": "yes"}),
            True,
        )
        self.assertIs(
            entry_scan_by_dir({"module": "Command", "cmd": "pyright", "scan-by-dir": True}),
            False,
        )
        self.assertIs(entry_scan_by_dir({"module": "Command", "cmd": "node"}), False)
        self.assertIs(
            entry_scan_by_dir({"module": "Command", "cmd": "node", "scan-by-dir": True}),
            False,
        )


# ---------------------------------------------------------------------------
# Directory-scan command composition tests (SRS-588..SRS-592)
# ---------------------------------------------------------------------------


class TestDirectoryScanCommand(unittest.TestCase):
    """!
    @brief Level 1 tests for recursive directory-scan invocation composition (SRS-588..SRS-592).
    @details Isolates `subprocess.run` inside `usereq.static_check`; asserts command shape,
      SRS-590 exclusion flags, SRS-592 output format, and fail_only suppression.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "dir_scan"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    @staticmethod
    def _passing_result() -> MagicMock:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        return mock_result

    def test_ruff_directory_command_with_exclude(self) -> None:
        """!
        @brief Command ruff directory scan appends --exclude tokens and targets the root (SRS-588, SRS-590).
        expected_output: argv `ruff check --exclude <fixtures> <root>` with rc 0.
        """
        target = str(self.tmp)
        fixtures = str(self.tmp / "fixtures")
        checker = StaticCheckCommand(
            cmd="ruff", inputs=[], extra_args=["check"], fail_only=True
        )
        with (
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = checker.run_directory(target, exclude_dirs=[fixtures])
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0],
            ["ruff", "check", "--exclude", fixtures, target],
        )

    def test_pyright_directory_command_form(self) -> None:
        """!
        @brief Command pyright directory scan keeps the stored params and targets the root (SRS-588).
        expected_output: argv `pyright --outputjson <root>` with rc 0.
        """
        target = str(self.tmp)
        checker = StaticCheckCommand(
            cmd="pyright", inputs=[], extra_args=["--outputjson"], fail_only=True
        )
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = checker.run_directory(target)
        self.assertEqual(rc, 0)
        self.assertEqual(mock_run.call_args.args[0], ["pyright", "--outputjson", target])

    def test_pyright_directory_scan_has_no_exclusion_tokens(self) -> None:
        """!
        @brief pyright exposes no command-line exclusion option, so fixture exclusion adds no tokens (SRS-590).
        expected_output: argv `pyright --outputjson <root>` even when a fixtures directory is excluded.
        """
        target = str(self.tmp)
        fixtures = str(self.tmp / "fixtures")
        checker = StaticCheckCommand(
            cmd="pyright", inputs=[], extra_args=["--outputjson"], fail_only=True
        )
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = checker.run_directory(target, exclude_dirs=[fixtures])
        self.assertEqual(rc, 0)
        self.assertNotIn("--exclude", mock_run.call_args.args[0])
        self.assertEqual(mock_run.call_args.args[0], ["pyright", "--outputjson", target])

    def test_command_cppcheck_directory_uses_dash_i(self) -> None:
        """!
        @brief cppcheck directory scan excludes fixtures via -i, sets cwd=project_base, and
          targets the root (SRS-588, SRS-589, SRS-590).
        """
        target = str(self.tmp)
        checker = StaticCheckCommand(
            cmd="cppcheck", inputs=[], fail_only=True, project_base=self.tmp
        )
        with (
            patch("shutil.which", return_value="/usr/bin/cppcheck"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = checker.run_directory(target, exclude_dirs=["tests/fixtures"])
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0], ["cppcheck", "-i", "tests/fixtures", target]
        )
        self.assertEqual(mock_run.call_args.kwargs.get("cwd"), str(self.tmp.resolve()))

    def test_command_eslint_and_gosec_directory_exclusion_flags(self) -> None:
        """!
        @brief SRS-590: eslint appends `--ignore-pattern <root>/**` and gosec appends
          `-exclude-dir <root>` with subprocess `cwd=project_base` (SRS-589, SRS-590).
        """
        target = str(self.tmp)
        eslint_checker = StaticCheckCommand(
            cmd="eslint", inputs=[], extra_args=["--no-color"], fail_only=True, project_base=self.tmp
        )
        gosec_checker = StaticCheckCommand(
            cmd="gosec", inputs=[], fail_only=True, project_base=self.tmp
        )
        with (
            patch("shutil.which", side_effect=lambda c: f"/usr/bin/{c}"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            self.assertEqual(
                eslint_checker.run_directory(target, exclude_dirs=["tests/fixtures"]), 0
            )
            eslint_argv = mock_run.call_args.args[0]
            eslint_cwd = mock_run.call_args.kwargs.get("cwd")
            self.assertEqual(
                gosec_checker.run_directory(target, exclude_dirs=["tests/fixtures"]), 0
            )
            gosec_argv = mock_run.call_args.args[0]
            gosec_cwd = mock_run.call_args.kwargs.get("cwd")
        self.assertEqual(
            eslint_argv,
            ["eslint", "--no-color", "--ignore-pattern", "tests/fixtures/**", target],
        )
        self.assertEqual(eslint_cwd, str(self.tmp.resolve()))
        self.assertEqual(
            gosec_argv, ["gosec", "-exclude-dir", "tests/fixtures", target]
        )
        self.assertEqual(gosec_cwd, str(self.tmp.resolve()))

    def test_directory_scan_output_format_fail_only_false(self) -> None:
        """!
        @brief Directory block renders header with directory path, Result: OK, trailing blank (SRS-592).
        """
        target = str(self.tmp)
        out = StringIO()
        checker = StaticCheckCommand(
            cmd="ruff", inputs=[], extra_args=["check"], fail_only=False
        )
        with (
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch(
                "usereq.static_check.subprocess.run", return_value=self._passing_result()
            ),
            patch("builtins.print", new=lambda *a, **k: out.write(str(a[0]) + "\n")),
        ):
            rc = checker.run_directory(target)
        self.assertEqual(rc, 0)
        self.assertEqual(
            out.getvalue(),
            f"# Static-Check(Command[ruff]): {target} [check]\nResult: OK\n\n",
        )

    def test_directory_scan_fail_only_pass_is_silent(self) -> None:
        """!
        @brief Passing directory scan produces no output in fail_only mode (SRS-592).
        """
        checker = StaticCheckCommand(
            cmd="ruff", inputs=[], extra_args=["check"], fail_only=True
        )
        with (
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch(
                "usereq.static_check.subprocess.run", return_value=self._passing_result()
            ),
            patch("builtins.print") as mock_print,
        ):
            rc = checker.run_directory(str(self.tmp))
        self.assertEqual(rc, 0)
        mock_print.assert_not_called()


# ---------------------------------------------------------------------------
# crate-level Command `cargo` dispatch tests (SRS-631..SRS-635)
# ---------------------------------------------------------------------------


class TestCargoCrateLevelDispatch(unittest.TestCase):
    """!
    @brief Level 1 tests for crate-level Command `cargo` dispatch (SRS-631..SRS-635).
    @details Isolates `subprocess.run` inside `usereq.static_check`; asserts the command
      shape without the input/target path, the subprocess working-directory anchoring,
      the SRS-634 exclusion-flag omission, and the SRS-631 Rust default entries.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "cargo_crate"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    @staticmethod
    def _passing_result() -> MagicMock:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        return mock_result

    def test_cargo_capability_default_is_true(self) -> None:
        """!
        @brief Command `cargo` and `dotnet` resolve scan-by-crate=true by default (omitted
          flag) and scan-by-dir=false (SRS-584, SRS-635, SRS-784, SRS-785).
        """
        from usereq.config_schema import (
            static_check_crate_scan_default,
            static_check_dir_scan_default,
        )
        from usereq.static_check import entry_scan_by_crate

        self.assertIs(static_check_crate_scan_default("Command", "cargo"), True)
        self.assertIs(static_check_crate_scan_default("Command", "/usr/bin/dotnet"), True)
        self.assertIs(static_check_dir_scan_default("Command", "cargo"), False)
        self.assertIs(entry_scan_by_crate({"module": "Command", "cmd": "cargo"}), True)
        self.assertIs(
            entry_scan_by_crate(
                {"module": "Command", "cmd": "cargo", "scan-by-crate": False}
            ),
            False,
        )

    def test_scan_by_crate_flag_dispatches_crate_level_from_project_base(self) -> None:
        """!
        @brief SRS-632/SRS-785: scan-by-crate entries dispatch `<cmd> [params...]` once
          with cwd at the project base and no input target.
        @details expected_output: rc 0; command `['cargo', 'clippy']`; kwargs cwd equals
          the project base; no filepath token in the command vector.
        """
        f = _make_temp_file(self.tmp, "main.rs", content="fn main() {}\n")
        entry = {
            "module": "Command",
            "cmd": "cargo",
            "params": ["clippy"],
            "scan-by-crate": True,
        }
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = dispatch_static_check_for_file(
                str(f), entry, fail_only=True, project_base=self.tmp
            )
        self.assertEqual(rc, 0)
        self.assertEqual(mock_run.call_args.args[0], ["cargo", "clippy"])
        self.assertEqual(mock_run.call_args.kwargs.get("cwd"), str(self.tmp))

    def test_crate_flag_on_non_crate_cmd_dispatches_per_file(self) -> None:
        """!
        @brief SRS-785: `"scan-by-crate": true` on a non-crate-level cmd keeps per-file
          dispatch with the input target appended.
        """
        f = _make_temp_file(self.tmp, "main.py", content="x = 1\n")
        with (
            patch("shutil.which", return_value="/usr/bin/mytool"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            checker = StaticCheckCommand(
                cmd="mytool", inputs=[str(f)], extra_args=["--all"], fail_only=True
            )
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(mock_run.call_args.args[0], ["mytool", "--all", str(f)])

    def test_cargo_crate_filters_fixture_evidence_lines(self) -> None:
        """!
        @brief SRS-792: crate-level output lines referencing excluded fixture roots (relative
          or absolute) are stripped before rendering evidence.
        """
        entry = {"module": "Command", "cmd": "cargo", "params": ["clippy"]}
        failing = MagicMock()
        failing.returncode = 1
        failing.stdout = (
            f"src/lib.rs:3: warning: real issue\n"
            f"tests/fixtures/bad.rs:1: warning: relative fixture noise\n"
            f"{(self.tmp / 'tests' / 'fixtures' / 'other.rs').as_posix()}:2: error: abs noise\n"
        )
        failing.stderr = ""
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch("usereq.static_check.subprocess.run", return_value=failing),
            patch("sys.stdout", new_callable=StringIO) as mock_out,
        ):
            rc = dispatch_static_check_for_crate(
                entry,
                project_base=self.tmp,
                exclude_dirs=["tests/fixtures"],
                report_commands=True,
            )
        self.assertEqual(rc, 1)
        out = mock_out.getvalue()
        self.assertIn("src/lib.rs:3: warning: real issue", out)
        self.assertNotIn("relative fixture noise", out)
        self.assertNotIn("abs noise", out)
        self.assertEqual(
            filter_crate_evidence_lines(
                "ok line\ntests/fixtures/a.rs:1\n", ["tests/fixtures"], self.tmp
            ),
            "ok line",
        )

    def test_filter_crate_evidence_preserves_sibling_fixture_prefix_paths(self) -> None:
        """!
        @brief SRS-257/SRS-792/SRS-812 fixture evidence filtering uses path-segment boundaries
          so sibling paths like `tests/fixtures_live/test.rs` are preserved and fail with rc=1.
        @satisfies SRS-257, SRS-792, SRS-812
        """
        sibling_line = "tests/fixtures_live/test.rs:10: error: real sibling failure"
        fixture_line = "tests/fixtures/bad.rs:1: error: excluded fixture noise"
        dot_rel_fixture = "./tests/fixtures/bad2.rs:2: warning: dot-relative noise"
        abs_sibling = (
            f"{(self.tmp / 'tests' / 'fixtures_live' / 'test.rs').as_posix()}:10: error"
        )
        abs_fixture = (
            f"{(self.tmp / 'tests' / 'fixtures' / 'bad.rs').as_posix()}:1: error"
        )

        filtered = filter_crate_evidence_lines(
            f"{sibling_line}\n{fixture_line}\n{dot_rel_fixture}\n{abs_sibling}\n{abs_fixture}",
            ["tests/fixtures"],
            self.tmp,
        )
        self.assertEqual(filtered, f"{sibling_line}\n{abs_sibling}")

        # Sibling-only crate failure MUST preserve evidence and keep rc=1
        sibling_proc = MagicMock()
        sibling_proc.returncode = 1
        sibling_proc.stdout = f"{sibling_line}\n"
        sibling_proc.stderr = ""
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch("usereq.static_check.subprocess.run", return_value=sibling_proc),
            patch("sys.stdout", new_callable=StringIO) as mock_out,
        ):
            checker = StaticCheckCommand(
                cmd="cargo",
                inputs=[],
                extra_args=["clippy"],
                project_base=self.tmp,
                report_commands=True,
            )
            rc_sibling = checker.run_crate(exclude_dirs=["tests/fixtures"])
        self.assertEqual(rc_sibling, 1)
        self.assertIn(sibling_line, mock_out.getvalue())

        # Fixture-only crate failure MUST strip evidence and normalize rc=0
        fixture_proc = MagicMock()
        fixture_proc.returncode = 1
        fixture_proc.stdout = f"{fixture_line}\n"
        fixture_proc.stderr = ""
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch("usereq.static_check.subprocess.run", return_value=fixture_proc),
            patch("sys.stdout", new_callable=StringIO) as mock_out_fix,
        ):
            checker_fix = StaticCheckCommand(
                cmd="cargo",
                inputs=[],
                extra_args=["clippy"],
                project_base=self.tmp,
                report_commands=True,
            )
            rc_fixture = checker_fix.run_crate(exclude_dirs=["tests/fixtures"])
        self.assertEqual(rc_fixture, 0)
        self.assertNotIn("excluded fixture noise", mock_out_fix.getvalue())

    def test_pipe_operator_argv_executes_through_os_shell(self) -> None:
        """!
        @brief SRS-713/SRS-785 pipe-operator argv of a scan-by-crate entry executes through
          the OS shell with cwd at the project base.
        @details expected_output: rc 0; subprocess.run receives the `/bin/sh -c` argument
          vector carrying the composed command line
          `cargo geiger --locked --quiet || true`, no `shell` keyword argument, and the
          project-base working directory; no filepath token is appended.
        """
        f = _make_temp_file(self.tmp, "main.rs", content="fn main() {}\n")
        entry = {
            "module": "Command",
            "cmd": "cargo",
            "params": ["geiger", "--locked", "--quiet", "||", "true"],
            "scan-by-crate": True,
        }
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            rc = dispatch_static_check_for_file(
                str(f), entry, fail_only=True, project_base=self.tmp
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0],
            ["/bin/sh", "-c", "cargo geiger --locked --quiet || true"],
        )
        self.assertNotIn("shell", mock_run.call_args.kwargs)
        self.assertEqual(mock_run.call_args.kwargs.get("cwd"), str(self.tmp))

    def test_redirection_pipeline_argv_executes_through_os_shell(self) -> None:
        """!
        @brief SRS-739/SRS-631/SRS-785 geiger redirection+pipe argv of a scan-by-crate
          entry executes through the OS shell with pipeline exit-code semantics (SRS-740).
        @details expected_output: subprocess.run receives the `/bin/sh -c` argument
          vector carrying the composed command line `cargo geiger --locked --quiet
          --output-format GitHubMarkdown --color never 2>&1 | awk '1; tolower($0) ~
          /error/ && tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END
          {exit e}'`; the shell pipeline exit code is consumed as the checker exit
          code; no `shell` keyword argument is used; the project-base working directory
          anchors the invocation and no filepath token is appended (SRS-632, SRS-785).
        """
        f = _make_temp_file(self.tmp, "main.rs", content="fn main() {}\n")
        pipeline = (
            "cargo geiger --locked --quiet --output-format GitHubMarkdown --color never"
            " 2>&1 | awk '1; tolower($0) ~ /error/ && tolower($0) !~"
            " /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'"
        )
        failing_result = MagicMock()
        failing_result.returncode = 1
        failing_result.stdout = ""
        failing_result.stderr = ""
        entry = {
            "module": "Command",
            "cmd": "cargo",
            "params": [
                "geiger",
                "--locked",
                "--quiet",
                "--output-format",
                "GitHubMarkdown",
                "--color",
                "never",
                "2>&1",
                "|",
                "awk",
                "'1; tolower($0) ~ /error/ && tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'",
            ],
            "scan-by-crate": True,
        }
        with (
            patch("shutil.which", return_value="/usr/bin/cargo"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=failing_result,
            ) as mock_run,
        ):
            rc = dispatch_static_check_for_file(
                str(f), entry, fail_only=True, project_base=self.tmp
            )
        self.assertEqual(rc, 1)
        self.assertEqual(mock_run.call_args.args[0], ["/bin/sh", "-c", pipeline])
        self.assertNotIn("shell", mock_run.call_args.kwargs)
        self.assertEqual(mock_run.call_args.kwargs.get("cwd"), str(self.tmp))

    def test_rust_default_entries_resolve_cargo_clippy_and_geiger(self) -> None:
        """!
        @brief SRS-424 default resolution includes the SRS-631 Rust cargo entries.
        @details expected_output: DEFAULT_STATIC_CHECK['Rust'] equals the clippy and geiger
          Command cargo entries in insertion order, with the clippy entry quieting Cargo
          progress output and ANSI colors, selecting the LLM-oriented `short` diagnostic
          format, then promoting warnings via `-- -D warnings`, and the geiger entry
          carrying the `--locked --quiet --output-format GitHubMarkdown --color never
          2>&1 | awk '1; tolower($0) ~ /error/ && tolower($0) !~ /^error: found
          [0-9]+ warnings?$/ {e=1} END {exit e}'` pipeline that fails the checker only
          when an output line contains a case-insensitive `error` other than the
          `error: found <n> warnings` summary line (SRS-631, SRS-740).
        """
        from usereq.cli import DEFAULT_STATIC_CHECK

        self.assertEqual(
            DEFAULT_STATIC_CHECK["Rust"],
            [
                {
                    "module": "Command",
                    "cmd": "cargo",
                    "params": [
                        "clippy",
                        "--quiet",
                        "--color",
                        "never",
                        "--message-format=short",
                        "--",
                        "-D",
                        "warnings",
                    ],
                    "scan-by-crate": True,
                },
                {
                    "module": "Command",
                    "cmd": "cargo",
                    "params": [
                        "geiger",
                        "--locked",
                        "--quiet",
                        "--output-format",
                        "GitHubMarkdown",
                        "--color",
                        "never",
                        "2>&1",
                        "|",
                        "awk",
                        "'1; tolower($0) ~ /error/ && tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'",
                    ],
                    "scan-by-crate": True,
                },
            ],
        )


class TestShellOperatorDetection(unittest.TestCase):
    """!
    @brief Level 0 tests for `_arguments_require_shell` (SRS-713, SRS-739).
    @details Pure helper with no internal dependencies and no external I/O; covers plain
      vectors, shell control operators (`|`, `&`, `;`, `<`, `>`), quotes (`'`, `"`), and
      whitespace-bearing tokens.
    """

    def test_empty_and_plain_argv_do_not_require_shell(self) -> None:
        """SRS-739: plain tokens without operators, quotes, or whitespace use direct argv."""
        self.assertFalse(_arguments_require_shell([]))
        self.assertFalse(
            _arguments_require_shell(["clippy", "--quiet", "--", "-D", "warnings"])
        )

    def test_shell_control_operators_request_shell_execution(self) -> None:
        """SRS-713: tokens carrying `|`, `&`, `;`, `<`, or `>` select `/bin/sh -c`."""
        for args in (
            ["geiger", "--locked", "||", "true"],
            ["geiger", "|", "jq", "."],
            ["geiger", "2>&1", "|", "awk", "'{print}'"],
            ["--flag=a;b"],
            ["--flag=a<b"],
        ):
            with self.subTest(args=args):
                self.assertTrue(_arguments_require_shell(args))

    def test_quotes_and_whitespace_request_shell_execution(self) -> None:
        """SRS-713: quote-bearing or whitespace-bearing tokens select `/bin/sh -c`."""
        self.assertTrue(_arguments_require_shell(["--checks='-*,cert-*'"]))
        self.assertTrue(_arguments_require_shell(['--msg="hello"']))
        self.assertTrue(_arguments_require_shell(["/workspace/my folder/sample.py"]))


class TestRenderShellCommandLine(unittest.TestCase):
    """!
    @brief Level 0 tests for `_render_shell_command_line` (SRS-748, SRS-749).
    @details Verifies verbatim emission of quote-bearing and whitespace-free tokens and
      double-quoting of unquoted whitespace-bearing tokens.
    """

    def test_quote_bearing_tokens_stay_verbatim(self) -> None:
        """SRS-749: quote-bearing tokens are emitted verbatim without re-quoting."""
        self.assertEqual(
            _render_shell_command_line(
                "clang-tidy",
                ["--checks='-*,clang-analyzer-*,cert-*'", "--quiet", "sample.c"],
            ),
            "clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet sample.c",
        )

    def test_unquoted_whitespace_tokens_are_double_quoted(self) -> None:
        """SRS-748: unquoted whitespace-bearing tokens (e.g. paths with spaces) are double-quoted."""
        self.assertEqual(
            _render_shell_command_line(
                "cppcheck",
                [
                    "--template='{file}:{line}: {message}'",
                    "/workspace/my project/src/main.c",
                ],
            ),
            'cppcheck --template=\'{file}:{line}: {message}\' "/workspace/my project/src/main.c"',
        )

    def test_shell_operators_stay_unquoted_and_shell_interpreted(self) -> None:
        """SRS-748: whitespace-free operator tokens (`2>&1`, `|`) stay verbatim."""
        self.assertEqual(
            _render_shell_command_line(
                "cargo",
                ["geiger", "--color", "never", "2>&1", "|", "awk", "'{print}'"],
            ),
            "cargo geiger --color never 2>&1 | awk '{print}'",
        )


class TestQuoteDelimiterStrippingExecution(unittest.TestCase):
    """!
    @brief Level 1 tests for SRS-713/SRS-739/SRS-748/SRS-749 execution routing in `StaticCheckCommand`.
    @details Exercises per-file `run()` dispatch with mocked `subprocess.run`: plain argv
      runs directly without shell; quote-bearing, operator-bearing, or whitespace-bearing
      argv routes through `/bin/sh -c` with verbatim quoted tokens and double-quoted paths.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "quote_stripping"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    @staticmethod
    def _passing_result() -> MagicMock:
        """Build a mocked subprocess completed result with return code 0."""
        m = MagicMock()
        m.returncode = 0
        m.stdout = ""
        m.stderr = ""
        return m

    def test_plain_argv_executes_directly_without_shell(self) -> None:
        """SRS-739: plain tokens without operators, quotes, or spaces execute directly."""
        f = _make_temp_file(
            self.tmp, "sample.py", content="x = 1\n"
        )
        with (
            patch("shutil.which", return_value="/usr/bin/pyright"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            checker = StaticCheckCommand(
                cmd="pyright",
                inputs=[str(f)],
                extra_args=["--outputjson"],
                fail_only=True,
            )
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0],
            ["pyright", "--outputjson", str(f.resolve())],
        )

    def test_quote_bearing_argv_executes_through_shell_verbatim_and_quotes_spaces(self) -> None:
        """SRS-713/SRS-748/SRS-749: quote-bearing tokens stay verbatim and paths with spaces are double-quoted."""
        spaced_dir = self.tmp / "my dir"
        f = _make_temp_file(
            spaced_dir, "sample.c", content="int main(void) { return 0; }\n"
        )
        with (
            patch("sys.stdout", new_callable=StringIO) as mock_stdout,
            patch("shutil.which", return_value="/usr/bin/clang-tidy"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            checker = StaticCheckCommand(
                cmd="clang-tidy",
                inputs=[str(f)],
                extra_args=[
                    "--checks='-*,clang-analyzer-*,cert-*'",
                    "--quiet",
                    "--use-color=false",
                ],
                report_commands=True,
            )
            rc = checker.run()
        self.assertEqual(rc, 0)
        import shlex

        self.assertEqual(
            mock_run.call_args.args[0],
            [
                "/bin/sh",
                "-c",
                (
                    "clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet "
                    f"--use-color=false {shlex.quote(str(f.resolve()))}"
                ),
            ],
        )
        self.assertIn(
            "# Static-Check(Command[clang-tidy] (scan-by-file)): clang-tidy "
            "--checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false",
            mock_stdout.getvalue(),
        )

    def test_shell_mode_execution_keeps_tokens_verbatim(self) -> None:
        """SRS-713/SRS-749: shell-operator argv forwards quoted tokens verbatim to `/bin/sh -c`."""
        f = _make_temp_file(
            self.tmp, "sample.c", content="int main(void) { return 0; }\n"
        )
        with (
            patch("shutil.which", return_value="/usr/bin/clang-tidy"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=self._passing_result(),
            ) as mock_run,
        ):
            checker = StaticCheckCommand(
                cmd="clang-tidy",
                inputs=[str(f)],
                extra_args=[
                    "--checks='-*,clang-analyzer-*,cert-*'",
                    "|",
                    "true",
                ],
                fail_only=True,
            )
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0],
            [
                "/bin/sh",
                "-c",
                "clang-tidy --checks='-*,clang-analyzer-*,cert-*' | true "
                + str(f.resolve()),
            ],
        )
        self.assertNotIn("shell", mock_run.call_args.kwargs)


# ---------------------------------------------------------------------------
# scan-by-dir project-scan dispatch tests (SRS-587, SRS-588, SRS-590)
# ---------------------------------------------------------------------------


class TestScanByDirProjectDispatch(GlobalConfigIsolatedTestCase):
    """!
    @brief Level 2 tests for scan-by-dir dispatch in the project-scan command (SRS-587, SRS-588, SRS-590).
    @details Uses disposable git repositories and patches both dispatch entry points plus the
      startup release-check; no real checker subprocess is executed.
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "project_sc_dir"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=self.tmp, check=True, capture_output=True)  # nosec B603 B607
        (self.tmp / "src").mkdir()
        (self.tmp / "tests").mkdir()

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _write_config(self, sc_config: dict) -> None:
        payload = {
            "docs-dir": "docs",
            "tests-dir": "tests",
            "src-dir": ["src"],
            "static-check": self._wrap_sc(sc_config),
        }
        self.write_project_config(payload)

    def _run_static_check(
        self,
    ) -> tuple[int, MagicMock, MagicMock, MagicMock]:
        from usereq import cli

        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", side_effect=lambda cmd: f"/usr/bin/{cmd}"),
            patch(
                "usereq.static_check.dispatch_static_check_for_directories",
                return_value=0,
            ) as mock_dir_multi,
            patch(
                "usereq.static_check.dispatch_static_check_for_directory",
                return_value=0,
            ) as mock_dir_single,
            patch(
                "usereq.static_check.dispatch_static_check_for_file", return_value=0
            ) as mock_file,
            patch("builtins.print"),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        return rc, mock_dir_multi, mock_dir_single, mock_file

    def test_multi_path_entry_dispatches_once_with_all_roots(self) -> None:
        """!
        @brief Command ruff (even with omitted `scan-by-dir`) dispatches one multi-root
          directory invocation carrying every qualifying root (SRS-584, SRS-588, SRS-702, SRS-703).
        """
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        self._write_config(
            {
                "Python": [
                    {
                        "module": "Command",
                        "cmd": "ruff",
                        "params": ["check"],
                    }
                ]
            }
        )
        rc, mock_dir_multi, mock_dir_single, mock_file = self._run_static_check()
        self.assertEqual(rc, 0)
        self.assertEqual(mock_dir_multi.call_count, 1)
        self.assertEqual(
            mock_dir_multi.call_args_list[0].args[0],
            [str((self.tmp / "src").resolve()), str((self.tmp / "tests").resolve())],
        )
        self.assertEqual(mock_dir_multi.call_args_list[0].args[1]["cmd"], "ruff")
        self.assertEqual(
            mock_dir_multi.call_args_list[0].kwargs.get("project_base"),
            self.tmp.resolve(),
        )
        mock_dir_single.assert_not_called()
        mock_file.assert_not_called()

    def test_scan_by_dir_false_dispatches_per_file(self) -> None:
        """!
        @brief Explicit scan-by-dir false dispatches per selected file (SRS-587).
        """
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        self._write_config(
            {"Python": [{"module": "Command", "cmd": "ruff", "scan-by-dir": False}]}
        )
        rc, mock_dir_multi, mock_dir_single, mock_file = self._run_static_check()
        self.assertEqual(rc, 0)
        mock_dir_multi.assert_not_called()
        mock_dir_single.assert_not_called()
        dispatched = "\n".join(call.args[0] for call in mock_file.call_args_list)
        self.assertIn("main.py", dispatched)
        self.assertIn("test_main.py", dispatched)

    def test_non_capable_cmd_with_scan_by_dir_true_dispatches_per_file(self) -> None:
        """!
        @brief SRS-584/SRS-587: an incapable Command (`mypy`/`pyright`) falls back to
          per-file dispatch even if `scan-by-dir: true` was persisted.
        """
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        self._write_config(
            {"Python": [{"module": "Command", "cmd": "mypy", "scan-by-dir": True}]}
        )
        rc, mock_dir_multi, mock_dir_single, mock_file = self._run_static_check()
        self.assertEqual(rc, 0)
        mock_dir_multi.assert_not_called()
        mock_dir_single.assert_not_called()
        self.assertEqual(mock_file.call_count, 2)

    def test_multi_path_dispatch_excludes_tests_fixtures(self) -> None:
        """!
        @brief Existing tests/fixtures directory is passed in project-relative form as
          `exclude_dirs` of the single multi-root invocation (SRS-590, SRS-703).
        """
        fixtures_dir = self.tmp / "tests" / "fixtures"
        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "tests", "test_main.py")
        _make_temp_file(fixtures_dir, "fixture_python.py")
        self._write_config(
            {
                "Python": [
                    {
                        "module": "Command",
                        "cmd": "ruff",
                        "params": ["check"],
                        "scan-by-dir": True,
                    }
                ]
            }
        )
        rc, mock_dir_multi, mock_dir_single, mock_file = self._run_static_check()
        self.assertEqual(rc, 0)
        self.assertEqual(mock_dir_multi.call_count, 1)
        self.assertEqual(
            mock_dir_multi.call_args_list[0].kwargs.get("exclude_dirs"),
            ["tests/fixtures"],
        )
        mock_dir_single.assert_not_called()
        mock_file.assert_not_called()


class TestFilesStaticCheckIgnoresScanByDir(GlobalConfigIsolatedTestCase):
    """!
    @brief Level 2 tests for files-static-check ignoring scan-by-dir (SRS-591).
    @details Explicit file lists always dispatch per file; directory dispatch is never invoked.
    """

    def test_files_static_check_ignores_scan_by_dir(self) -> None:
        """!
        @brief scan-by-dir true still dispatches per explicit input file (SRS-591).
        """
        from usereq import cli

        self.tmp = TEMP_BASE / "files_sc_dir"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        target = _make_temp_file(self.tmp, "one.py")
        self.write_project_config(
            {
                "docs-dir": "docs",
                "tests-dir": "tests",
                "src-dir": ["src"],
                "static-check": self._wrap_sc(
                    {
                        "Python": [
                            {"module": "Command", "cmd": "ruff", "scan-by-dir": True}
                        ]
                    }
                ),
            }
        )
        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", return_value="/usr/bin/ruff"),
            patch(
                "usereq.static_check.dispatch_static_check_for_directory",
                return_value=0,
            ) as mock_dir,
            patch(
                "usereq.static_check.dispatch_static_check_for_file", return_value=0
            ) as mock_file,
            patch("builtins.print"),
        ):
            rc = cli.main(
                ["files-static-check", str(target), "--prj-base", str(self.tmp)]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(mock_file.call_count, 1)
        self.assertEqual(mock_file.call_args_list[0].args[0], str(target.resolve()))
        mock_dir.assert_not_called()


# ---------------------------------------------------------------------------
# config-file scan capability resolution tests (SRS-649)
# ---------------------------------------------------------------------------


class TestConfigFileScanResolution(unittest.TestCase):
    """!
    @brief Level 0 tests for config-file scan capability resolution (SRS-649, SRS-786).
    @details Pure-function tests over `entry_config_scan_spec`, `entry_config_scan_file`,
      and `entry_config_scan_allows`; no subprocess executes.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "cfg_scan_resolution"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_tsc_resolves_config_file_spec(self) -> None:
        """!
        @brief A scan-by-config-capable entry resolves its declared scan spec (SRS-649, SRS-786).
        expected_output: spec dict `{"config-file": "tsconfig.json", "config-scan-args":
          ["-p", "tsconfig.json"], "config-fallback-args": ["--ignoreConfig",
          "--skipLibCheck"]}`.
        """
        from usereq.static_check import entry_config_scan_spec

        cfg = {
            "module": "Command",
            "cmd": "tsc",
            "scan-by-config": True,
            "config-scan-args": ["-p", "tsconfig.json"],
            "config-fallback-args": ["--ignoreConfig", "--skipLibCheck"],
        }
        spec = entry_config_scan_spec(cfg)
        assert spec is not None  # nosec B101
        self.assertEqual(spec["config-file"], "tsconfig.json")
        self.assertEqual(spec["config-scan-args"], ["-p", "tsconfig.json"])
        self.assertEqual(spec["config-fallback-args"], ["--ignoreConfig", "--skipLibCheck"])

    def test_non_capable_entries_resolve_no_spec(self) -> None:
        """!
        @brief Non-Command modules and entries without the scan-by-config flag resolve no
          spec (SRS-649).
        expected_output: `None` for a non-Command module token, for Command entries
          without `"scan-by-config": true`, and for a flagged Command entry with no `cmd`.
        """
        from usereq.static_check import entry_config_scan_spec

        self.assertIsNone(entry_config_scan_spec({"module": "Legacy"}))
        self.assertIsNone(
            entry_config_scan_spec(
                {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
            )
        )
        self.assertIsNone(entry_config_scan_spec({"module": "Command", "cmd": "mytool"}))
        self.assertIsNone(
            entry_config_scan_spec(
                {
                    "module": "Command",
                    "cmd": "tsc",
                    "scan-by-config": False,
                    "config-scan-args": ["-p", "tsconfig.json"],
                }
            )
        )
        self.assertIsNone(
            entry_config_scan_spec({"module": "Command", "scan-by-config": True})
        )

    def test_target_file_discovery_and_contract_defaults(self) -> None:
        """!
        @brief SRS-649/SRS-786/SRS-793: `tsc` falls back to contract defaults when
          `config-scan-args`/`config-fallback-args` or `-p`/`--project` are omitted, while
          explicit `-p`/`--project` and custom entry arrays override the contract.
        """
        from usereq.static_check import entry_config_scan_file, entry_config_scan_spec

        # Omitted scan-by-config on tsc defaults to True and resolves contract defaults.
        default_spec = entry_config_scan_spec({"module": "Command", "cmd": "/usr/bin/tsc"})
        assert default_spec is not None  # nosec B101
        self.assertEqual(default_spec["config-file"], "tsconfig.json")
        self.assertEqual(default_spec["config-scan-args"], ["-p", "tsconfig.json"])
        self.assertIn("--ignoreConfig", default_spec["config-fallback-args"])

        # Explicit --project overrides contract config_file.
        self.assertEqual(
            entry_config_scan_file(
                {"cmd": "tsc", "config-scan-args": ["--project", "web/tsconfig.json"]}
            ),
            "web/tsconfig.json",
        )
        # Missing -p follower falls back to contract config_file for tsc, None for non-tsc.
        self.assertEqual(
            entry_config_scan_file({"cmd": "tsc", "config-scan-args": ["-p"]}),
            "tsconfig.json",
        )
        self.assertIsNone(entry_config_scan_file({"config-scan-args": ["-p"]}))
        self.assertIsNone(entry_config_scan_file({"config-scan-args": "not-an-array"}))

    def test_allows_true_only_when_config_file_exists(self) -> None:
        """!
        @brief Capability resolves allowed when target file exists under project base
          (SRS-650, SRS-653, SRS-793).
        """
        from usereq.static_check import entry_config_scan_allows

        cfg = {
            "module": "Command",
            "cmd": "tsc",
            "scan-by-config": True,
            "config-scan-args": ["-p", "tsconfig.json"],
        }
        self.assertIs(entry_config_scan_allows(cfg, self.tmp), False)
        (self.tmp / "tsconfig.json").write_text("{}", encoding="utf-8")
        self.assertIs(entry_config_scan_allows(cfg, self.tmp), True)
        self.assertIs(entry_config_scan_allows(cfg, None), False)
        # Omitted -p falls back to contract tsconfig.json, which exists here.
        self.assertIs(
            entry_config_scan_allows(
                {"module": "Command", "cmd": "tsc", "config-scan-args": ["--noEmit"]},
                self.tmp,
            ),
            True,
        )
        # Missing custom config file resolves False.
        self.assertIs(
            entry_config_scan_allows(
                {
                    "module": "Command",
                    "cmd": "tsc",
                    "config-scan-args": ["-p", "tsconfig.missing.json"],
                },
                self.tmp,
            ),
            False,
        )

    def test_per_file_tsc_strips_ignore_config_flag(self) -> None:
        """!
        @brief SRS-654: per-file StaticCheckCommand strips `--ignoreConfig` for
          basename-normalized `tsc` so it never reaches the executable.
        """
        f = _make_temp_file(self.tmp, "app.ts", "export const x = 1;\n")
        checker = StaticCheckCommand(
            cmd="/usr/local/bin/tsc",
            inputs=[str(f)],
            extra_args=["--noEmit", "--ignoreConfig", "--skipLibCheck"],
            fail_only=True,
        )
        with (
            patch("usereq.static_check._resolve_command_installation", return_value="/usr/local/bin/tsc"),
            patch("shutil.which", return_value="/usr/local/bin/tsc"),
            patch(
                "usereq.static_check.subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ) as mock_run,
        ):
            rc = checker.run()
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args.args[0],
            ["/usr/local/bin/tsc", "--noEmit", "--skipLibCheck", str(f.resolve())],
        )


# ---------------------------------------------------------------------------
# config-file scan dispatch tests (SRS-650, SRS-652, SRS-653, SRS-654)
# ---------------------------------------------------------------------------


class TestConfigFileScanCommand(unittest.TestCase):
    """!
    @brief Level 1 tests for config-file scan dispatch composition (SRS-650, SRS-652..SRS-654).
    @details Mocks `subprocess.run` and `shutil.which`; no real checker subprocess executes.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "cfg_scan_command"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        (self.tmp / "tsconfig.json").write_text("{}", encoding="utf-8")

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    @staticmethod
    def _make_proc_result(rc: int, stdout: str = "") -> MagicMock:
        m = MagicMock()
        m.returncode = rc
        m.stdout = stdout
        m.stderr = ""
        return m

    def test_run_config_file_composes_command_and_cwd(self) -> None:
        """!
        @brief Config-file scan runs once with params, config args, and prj-base cwd
          (SRS-650, SRS-652).
        expected_output: `tsc --noEmit -p tsconfig.json` argv with cwd equal to the project
          base, and a header block rendering the configuration file path.
        """
        from usereq.static_check import StaticCheckCommand

        checker = StaticCheckCommand(
            cmd="tsc",
            inputs=[],
            extra_args=["--noEmit"],
            project_base=self.tmp,
        )
        with patch("shutil.which", return_value="/usr/bin/tsc"), patch(
            "subprocess.run", return_value=self._make_proc_result(0)
        ) as mock_run, patch("builtins.print") as mock_print:
            rc = checker.run_config_file(
                str(self.tmp / "tsconfig.json"), ["-p", "tsconfig.json"]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args[0][0],
            ["tsc", "--noEmit", "-p", "tsconfig.json"],
        )
        self.assertEqual(mock_run.call_args[1].get("cwd"), str(self.tmp))
        lines = [call.args[0] for call in mock_print.call_args_list]
        self.assertEqual(
            lines,
            [
                f"# Static-Check(Command[tsc]): {self.tmp / 'tsconfig.json'} [--noEmit]",
                "Result: OK",
                "",
            ],
        )

    def test_run_config_file_fail_emits_evidence(self) -> None:
        """!
        @brief Failing config-file scan renders FAIL with evidence (SRS-652).
        expected_output: return code 1, header with the configuration file path,
          `Result: FAIL`, and the checker stdout as evidence.
        """
        from usereq.static_check import StaticCheckCommand

        checker = StaticCheckCommand(
            cmd="tsc", inputs=[], extra_args=["--noEmit"], project_base=self.tmp
        )
        with patch("shutil.which", return_value="/usr/bin/tsc"), patch(
            "subprocess.run",
            return_value=self._make_proc_result(1, "error TS18003: no inputs"),
        ), patch("builtins.print") as mock_print:
            rc = checker.run_config_file(
                str(self.tmp / "tsconfig.json"), ["-p", "tsconfig.json"]
            )
        self.assertEqual(rc, 1)
        lines = [call.args[0] for call in mock_print.call_args_list]
        self.assertEqual(lines[0], f"# Static-Check(Command[tsc]): {self.tmp / 'tsconfig.json'} [--noEmit]")
        self.assertEqual(lines[1], "Result: FAIL")
        self.assertIn("error TS18003", "\n".join(lines))

    def test_run_config_file_fail_only_pass_is_silent(self) -> None:
        """!
        @brief Passing config-file scan produces no output in fail_only mode (SRS-650).
        expected_output: return code 0 and no emitted lines.
        """
        from usereq.static_check import StaticCheckCommand

        checker = StaticCheckCommand(
            cmd="tsc",
            inputs=[],
            extra_args=["--noEmit"],
            fail_only=True,
            project_base=self.tmp,
        )
        with patch("shutil.which", return_value="/usr/bin/tsc"), patch("subprocess.run", return_value=self._make_proc_result(0)), patch("builtins.print") as mock_print:
            rc = checker.run_config_file(
                str(self.tmp / "tsconfig.json"), ["-p", "tsconfig.json"]
            )
        self.assertEqual(rc, 0)
        mock_print.assert_not_called()

    def test_run_config_file_unavailable_skips_silently(self) -> None:
        """!
        @brief Unavailable checker skips the config-file scan silently (SRS-427, SRS-428).
        expected_output: return code 0, no subprocess execution, no output.
        """
        from usereq.static_check import StaticCheckCommand

        checker = StaticCheckCommand(cmd="missing-tsc", inputs=[])
        with patch("shutil.which", return_value=None), patch("subprocess.run") as mock_run, patch("builtins.print") as mock_print:
            rc = checker.run_config_file(
                str(self.tmp / "tsconfig.json"), ["-p", "tsconfig.json"]
            )
        self.assertEqual(rc, 0)
        mock_run.assert_not_called()
        mock_print.assert_not_called()

    def test_batched_fallback_dispatch_appends_config_fallback_args(self) -> None:
        """!
        @brief SRS-653/SRS-654: the batched fallback dispatches one project-scoped invocation
          appending the entry-declared `"config-fallback-args"` and stripping the `tsc`
          `--ignoreConfig` pseudo-parameter.
        expected_output: argv `tsc --noEmit --types node --skipLibCheck <file1> <file2>`
          with cwd equal to the project base and the `scan-by-file` header token.
        """
        f1 = _make_temp_file(self.tmp, "app.ts", "export const x = 1;\n")
        f2 = _make_temp_file(self.tmp, "util.ts", "export const y = 2;\n")
        cfg = {
            "module": "Command",
            "cmd": "tsc",
            "params": ["--noEmit"],
            "scan-by-config": True,
            "config-scan-args": ["-p", "tsconfig.json"],
            "config-fallback-args": [
                "--ignoreConfig",
                "--types",
                "node",
                "--skipLibCheck",
            ],
        }
        with patch("shutil.which", return_value="/usr/bin/tsc"), patch(
            "subprocess.run", return_value=self._make_proc_result(0)
        ) as mock_run, patch("builtins.print") as mock_print:
            rc = dispatch_static_check_fallback_files(
                [str(f1), str(f2)], cfg, project_base=self.tmp, report_commands=True
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args[0][0],
            [
                "tsc",
                "--noEmit",
                "--types",
                "node",
                "--skipLibCheck",
                str(f1.resolve()),
                str(f2.resolve()),
            ],
        )
        self.assertEqual(mock_run.call_args[1].get("cwd"), str(self.tmp))
        lines = [call.args[0] for call in mock_print.call_args_list]
        self.assertIn(
            f"# Static-Check(Command[tsc] (scan-by-file)): tsc --noEmit --types node --skipLibCheck {f1.resolve()} {f2.resolve()}",
            lines,
        )

    def test_per_file_non_capable_cmd_keeps_params(self) -> None:
        """!
        @brief Per-file dispatch of a non-capable cmd keeps stored params unchanged (SRS-649).
        expected_output: argv `node --check <file>` without fallback parameters.
        """
        f = _make_temp_file(self.tmp, "app.js", "console.log(1);\n")
        cfg = {"module": "Command", "cmd": "node", "params": ["--check"]}
        with patch("shutil.which", return_value="/usr/bin/node"), patch(
            "subprocess.run", return_value=self._make_proc_result(0)
        ) as mock_run, patch("builtins.print"):
            rc = dispatch_static_check_for_file(str(f), cfg)
        self.assertEqual(rc, 0)
        self.assertEqual(
            mock_run.call_args[0][0], ["node", "--check", str(f.resolve())]
        )

    def test_dispatch_config_file_requires_capable_entry(self) -> None:
        """!
        @brief Config-file dispatch rejects a non-capable entry (SRS-649).
        expected_exception: ReqError.
        """
        from usereq.static_check import dispatch_static_check_config_file

        with self.assertRaises(ReqError):
            dispatch_static_check_config_file(
                {"module": "Command", "cmd": "eslint"}, project_base=self.tmp
            )


# ---------------------------------------------------------------------------
# config-file scan project-scan dispatch tests (SRS-650, SRS-651, SRS-653, SRS-655)
# ---------------------------------------------------------------------------


class TestConfigFileScanProjectDispatch(GlobalConfigIsolatedTestCase):
    """!
    @brief Level 2 tests for config-file scan priority in the project-scan command
      (SRS-650, SRS-651, SRS-653, SRS-655).
    @details Uses disposable git repositories and patches all dispatch entry points plus
      the startup release-check; no real checker subprocess is executed.
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "project_cfg_scan"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=self.tmp, check=True, capture_output=True)  # nosec B603 B607
        (self.tmp / "src").mkdir()
        (self.tmp / "tests").mkdir()

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def _write_config(self, sc_config: dict) -> None:
        payload = {
            "docs-dir": "docs",
            "tests-dir": "tests",
            "src-dir": ["src"],
            "static-check": self._wrap_sc(sc_config),
        }
        self.write_project_config(payload)

    def test_config_file_entry_dispatches_once_project_scoped(self) -> None:
        """!
        @brief A capable entry dispatches one config-file scan and no per-file/root dispatch
          (SRS-650, SRS-651).
        expected_output: exit 0, exactly one config-file dispatch carrying the entry, and no
          per-file or directory dispatch for that entry.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.ts", "export const x = 1;\n")
        _make_temp_file(self.tmp / "tests", "util.ts", "export const y = 2;\n")
        (self.tmp / "tsconfig.json").write_text("{}", encoding="utf-8")
        tsc_entry = {
            "module": "Command",
            "cmd": "tsc",
            "params": ["--noEmit"],
            "scan-by-config": True,
            "config-scan-args": ["-p", "tsconfig.json"],
            "config-fallback-args": ["--ignoreConfig", "--noEmit"],
        }
        self._write_config({"TypeScript": [tsc_entry]})
        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", return_value="/usr/bin/tsc"),
            patch(
                "usereq.static_check.dispatch_static_check_config_file",
                return_value=0,
            ) as mock_cfg,
            patch(
                "usereq.static_check.dispatch_static_check_for_directory",
                return_value=0,
            ) as mock_dir,
            patch(
                "usereq.static_check.dispatch_static_check_for_file",
                return_value=0,
            ) as mock_file,
            patch("builtins.print"),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)
        self.assertEqual(mock_cfg.call_count, 1)
        self.assertEqual(mock_cfg.call_args_list[0].args[0], tsc_entry)
        self.assertEqual(mock_cfg.call_args_list[0].kwargs.get("project_base"), self.tmp.resolve())
        mock_file.assert_not_called()
        mock_dir.assert_not_called()

    def test_missing_config_file_warns_and_falls_back_to_batched_dispatch(self) -> None:
        """!
        @brief Missing tsconfig.json warns on stderr and falls back to exactly one batched
          per-file fallback invocation (SRS-653, SRS-654).
        expected_output: exit 0, one English stderr warning naming tsconfig.json, one
          `dispatch_static_check_fallback_files` call carrying both selected .ts files,
          and no config-file, per-file, or directory dispatch.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.ts", "export const x = 1;\n")
        _make_temp_file(self.tmp / "tests", "util.ts", "export const y = 2;\n")
        self._write_config(
            {
                "TypeScript": [
                    {
                        "module": "Command",
                        "cmd": "tsc",
                        "params": ["--noEmit"],
                        "scan-by-config": True,
                        "config-scan-args": ["-p", "tsconfig.json"],
                        "config-fallback-args": ["--ignoreConfig", "--noEmit"],
                    }
                ]
            }
        )
        stderr_lines: list[str] = []

        def _capture_print(*args, **kwargs):
            if kwargs.get("file") is sys.stderr:
                stderr_lines.append(str(args[0]))

        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", return_value="/usr/bin/tsc"),
            patch(
                "usereq.static_check.dispatch_static_check_config_file",
                return_value=0,
            ) as mock_cfg,
            patch(
                "usereq.static_check.dispatch_static_check_for_directory",
                return_value=0,
            ) as mock_dir,
            patch(
                "usereq.static_check.dispatch_static_check_for_file",
                return_value=0,
            ) as mock_file,
            patch(
                "usereq.static_check.dispatch_static_check_fallback_files",
                return_value=0,
            ) as mock_fallback,
            patch("builtins.print", side_effect=_capture_print),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)
        mock_cfg.assert_not_called()
        mock_dir.assert_not_called()
        mock_file.assert_not_called()
        self.assertEqual(mock_fallback.call_count, 1)
        self.assertEqual(len(mock_fallback.call_args_list[0].args[0]), 2)
        self.assertEqual(
            mock_fallback.call_args_list[0].args[1]["cmd"],
            "tsc",
        )
        self.assertIn(
            "  Warning: static-check config file 'tsconfig.json' not found for checker "
            "'tsc' in language 'TypeScript'; falling back to per-file scan.",
            stderr_lines,
        )

    def test_missing_config_warning_suppressed_when_checker_unavailable(self) -> None:
        """!
        @brief SRS-428/SRS-794/SRS-795: unavailable `tsc` emits only the unavailable-checker
          warning and never emits the missing-config fallback warning.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.ts", "export const x = 1;\n")
        self._write_config(
            {
                "TypeScript": [
                    {"module": "Command", "cmd": "tsc", "params": ["--noEmit"]}
                ]
            }
        )
        stderr_lines: list[str] = []

        def _capture_print(*args, **kwargs):
            if kwargs.get("file") is sys.stderr:
                stderr_lines.append(str(args[0]))

        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", return_value=None),
            patch("builtins.print", side_effect=_capture_print),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)
        self.assertIn(
            "  Warning: skipping unavailable static checker 'tsc' for language 'TypeScript'.",
            stderr_lines,
        )
        self.assertFalse(
            any("static-check config file" in line for line in stderr_lines)
        )

    def test_project_dispatch_executes_in_canonical_pi_usereq_order(self) -> None:
        """!
        @brief SRS-655/SRS-796: execution order matches PI-useReq: per-file -> dir ->
          crate -> config -> fallback.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.py")
        _make_temp_file(self.tmp / "src", "app.ts", "export const x = 1;\n")
        _make_temp_file(self.tmp / "src", "lib.rs", "pub fn f() {}\n")
        (self.tmp / "tsconfig.json").write_text("{}", encoding="utf-8")
        self._write_config(
            {
                "Python": [
                    {"module": "Command", "cmd": "pyright"},
                    {"module": "Command", "cmd": "ruff", "params": ["check"]},
                ],
                "Rust": [{"module": "Command", "cmd": "cargo", "params": ["clippy"]}],
                "TypeScript": [
                    {
                        "module": "Command",
                        "cmd": "tsc",
                        "params": ["--noEmit"],
                        "scan-by-config": True,
                        "config-scan-args": ["-p", "tsconfig.json"],
                    }
                ],
            }
        )
        call_order: list[str] = []

        with (
            patch("usereq.cli.maybe_notify_newer_version", return_value=None),
            patch("shutil.which", side_effect=lambda cmd: f"/usr/bin/{cmd}"),
            patch(
                "usereq.static_check.dispatch_static_check_for_file",
                side_effect=lambda *a, **k: (call_order.append("file"), 0)[1],
            ),
            patch(
                "usereq.static_check.dispatch_static_check_for_directories",
                side_effect=lambda *a, **k: (call_order.append("dir"), 0)[1],
            ),
            patch(
                "usereq.static_check.dispatch_static_check_for_crate",
                side_effect=lambda *a, **k: (call_order.append("crate"), 0)[1],
            ),
            patch(
                "usereq.static_check.dispatch_static_check_config_file",
                side_effect=lambda *a, **k: (call_order.append("config"), 0)[1],
            ),
            patch("builtins.print"),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)
        self.assertEqual(call_order, ["file", "dir", "crate", "config"])


# ---------------------------------------------------------------------------
# --enable-static-check Command executable validation tests (SRS-250)
# ---------------------------------------------------------------------------


class TestEnableStaticCheckExecutableValidation(GlobalConfigIsolatedTestCase):
    """!
    @brief Tests executable validation for Command entries from --enable-static-check.
    @details Verifies non-update install flow rejects non-executable Command `cmd`
      before writing the project-local configuration file.
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "enable_sc_exec_validation"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs").mkdir(parents=True, exist_ok=True)
        (self.tmp / "tests").mkdir(parents=True, exist_ok=True)
        (self.tmp / "src").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_non_update_command_requires_executable_before_config_write(self) -> None:
        """Config command with Command spec fails when cmd is not executable (SRS-250)."""
        from usereq import cli

        argv = [
            "--prj-base",
            str(self.tmp),
            "--enable-static-check",
            "C=Command,nonexistent_tool_xyz_12345",
        ]
        with patch("usereq.cli.maybe_notify_newer_version", return_value=None), patch("sys.stderr", new_callable=StringIO) as mock_err:
            rc = cli.main(argv)
        self.assertEqual(rc, 1)
        self.assertIn("not an executable program", mock_err.getvalue())
        self.assertFalse(self.config_path.exists())


# ---------------------------------------------------------------------------
# --enable-static-check config persistence tests (SRS-248, SRS-252, SRS-262)
# ---------------------------------------------------------------------------


class TestEnableStaticCheckConfigPersistence(GlobalConfigIsolatedTestCase):
    """!
    @brief Tests for --enable-static-check config persistence (SRS-248, SRS-251, SRS-252, SRS-262, SRS-301).
    @details Verifies that static-check config is correctly written to the project-local
      `<prj-base>/.usereq.conf` file via `save_config()`, that identical entries are deduplicated within
      a single invocation (SRS-251), and that update merges preserve pre-existing entries
      while discarding identical duplicates (SRS-301).
      Uses direct API calls to `save_config` and `load_static_check_from_config` to avoid
      invoking the full installation flow (which requires provider flags and resource files).
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "enable_sc_config"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_enable_static_check_saved_to_config_json(self) -> None:
        """save_config with static_check_config persists the Command pyright config for Python."""
        from usereq.cli import load_static_check_from_config, save_config

        sc = {
            "Python": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=sc)
        result = load_static_check_from_config(self.tmp)
        self.assertIn("Python", result)
        self.assertEqual(result["Python"]["checkers"][0]["module"], "Command")
        self.assertEqual(result["Python"]["checkers"][0]["cmd"], "pyright")

    def test_enable_static_check_command_saves_cmd_and_params(self) -> None:
        """save_config persists Command module with cmd and params for C."""
        from usereq.cli import load_static_check_from_config, save_config

        sc = {
            "C": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "cppcheck", "params": ["--check-library"]}
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=sc)
        result = load_static_check_from_config(self.tmp)
        self.assertIn("C", result)
        self.assertEqual(result["C"]["checkers"][0]["module"], "Command")
        self.assertEqual(result["C"]["checkers"][0]["cmd"], "cppcheck")
        self.assertEqual(result["C"]["checkers"][0]["params"], ["--check-library"])

    def test_enable_static_check_multiple_langs(self) -> None:
        """save_config with multiple languages persists all entries."""
        from usereq.cli import load_static_check_from_config, save_config

        sc = {
            "Python": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ],
            },
            "C": {"enabled": "enable", "checkers": [{"module": "Command", "cmd": "mytool"}]},
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=sc)
        result = load_static_check_from_config(self.tmp)
        self.assertIn("Python", result)
        self.assertIn("C", result)

    def test_enable_static_check_preserves_multiple_entries_same_lang(self) -> None:
        """Collecting multiple specs with same language preserves insertion order (SRS-251)."""
        from usereq.cli import load_static_check_from_config, save_config
        from usereq.static_check import parse_enable_static_check

        # Simulate collecting multiple --enable-static-check specs for the same language.
        specs = ["Python=Command,pyright,--outputjson", "Python=Command,ruff,check"]
        merged: dict = {}
        for spec in specs:
            lang, cfg = parse_enable_static_check(spec)
            merged.setdefault(lang, []).append(cfg)
        sc = {
            lang: {"enabled": "enable", "checkers": entries}
            for lang, entries in merged.items()
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=sc)
        result = load_static_check_from_config(self.tmp)
        self.assertEqual(
            [entry["cmd"] for entry in result["Python"]["checkers"]],
            ["pyright", "ruff"],
        )

    def test_enable_static_check_unknown_lang_raises_req_error(self) -> None:
        """parse_enable_static_check with unknown language raises ReqError (SRS-249)."""
        from usereq.static_check import parse_enable_static_check

        with self.assertRaises(ReqError) as ctx:
            parse_enable_static_check("CobolLanguage=Command,tool")
        self.assertEqual(ctx.exception.code, 1)

    def test_save_config_persists_default_static_check_when_omitted(self) -> None:
        """SRS-770/SRS-798: save_config without static_check_config persists packaged defaults."""
        import json

        from usereq.cli import default_static_check_map, save_config

        save_config(self.tmp, "docs", "tests", ["src"])
        payload = json.loads(self.config_path.read_text())
        self.assertEqual(payload["docs-dir"], "docs")
        self.assertEqual(payload["tests-dir"], "tests")
        self.assertEqual(payload["src-dir"], ["src"])
        self.assertEqual(payload["static-check"], default_static_check_map())

    def test_load_static_check_returns_defaults_when_key_absent(self) -> None:
        """SRS-424: absent 'static-check' key resolves to the default configuration."""
        from usereq.cli import (
            DEFAULT_STATIC_CHECK,
            load_static_check_from_config,
            save_config,
        )

        expected = {
            lang: {"enabled": "enable", "checkers": entries}
            for lang, entries in DEFAULT_STATIC_CHECK.items()
        }
        save_config(self.tmp, "docs", "tests", ["src"])
        result = load_static_check_from_config(self.tmp)
        self.assertEqual(result, expected)

    def test_load_static_check_returns_defaults_when_no_config_file(self) -> None:
        """!
        @brief SRS-424/SRS-771/SRS-797/SRS-798: missing .usereq.conf resolves defaults strictly in memory.
        @satisfies SRS-424, SRS-771, SRS-797, SRS-798
        """
        from usereq.cli import DEFAULT_STATIC_CHECK, load_static_check_from_config

        expected = {
            lang: {"enabled": "enable", "checkers": entries}
            for lang, entries in DEFAULT_STATIC_CHECK.items()
        }
        # No .usereq.conf written in setUp for this test
        result = load_static_check_from_config(self.tmp)
        self.assertEqual(result, expected)
        self.assertFalse(self.config_path.exists())

    def test_enable_static_check_deduplicates_identical_entries_same_invocation(
        self,
    ) -> None:
        """Identical specs in one invocation are deduplicated to first occurrence (SRS-251)."""
        from usereq.cli import _static_check_entry_identity
        from usereq.static_check import parse_enable_static_check

        specs = ["Python=Command,ruff,check", "Python=Command,ruff,check"]
        new_static_check: dict = {}
        for spec in specs:
            lang, cfg = parse_enable_static_check(spec)
            identity = _static_check_entry_identity(lang, cfg)
            if all(
                _static_check_entry_identity(lang, existing) != identity
                for existing in new_static_check.get(lang, [])
            ):
                new_static_check.setdefault(lang, []).append(cfg)
        self.assertEqual(len(new_static_check["Python"]), 1)
        self.assertEqual(new_static_check["Python"][0]["cmd"], "ruff")

    def test_enable_static_check_preserves_different_params_same_module(self) -> None:
        """Two Command entries for same language with different params are both preserved (SRS-251)."""
        from usereq.cli import _static_check_entry_identity
        from usereq.static_check import parse_enable_static_check

        specs = [
            "C=Command,cppcheck,--check-library",
            "C=Command,cppcheck,--enable=all",
        ]
        new_static_check: dict = {}
        for spec in specs:
            lang, cfg = parse_enable_static_check(spec)
            identity = _static_check_entry_identity(lang, cfg)
            if all(
                _static_check_entry_identity(lang, existing) != identity
                for existing in new_static_check.get(lang, [])
            ):
                new_static_check.setdefault(lang, []).append(cfg)
        self.assertEqual(len(new_static_check["C"]), 2)
        self.assertEqual(new_static_check["C"][0]["params"], ["--check-library"])
        self.assertEqual(new_static_check["C"][1]["params"], ["--enable=all"])

    def test_enable_static_check_update_does_not_duplicate_existing_identical_entry(
        self,
    ) -> None:
        """Merging new entry identical to existing config entry is discarded (SRS-301)."""
        from usereq.cli import (
            _static_check_entry_identity,
            load_static_check_from_config,
            save_config,
        )

        existing_sc = {
            "Python": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=existing_sc)
        # Simulate merge logic: load existing then add identical new entry.
        loaded = load_static_check_from_config(self.tmp)
        merged: dict = {k: list(v["checkers"]) for k, v in loaded.items()}
        new_entry = {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
        existing_identities = {
            _static_check_entry_identity("Python", entry)
            for entry in merged.get("Python", [])
        }
        if _static_check_entry_identity("Python", new_entry) not in existing_identities:
            merged.setdefault("Python", []).append(new_entry)
        self.assertEqual(len(merged["Python"]), 1)

    def test_enable_static_check_update_preserves_existing_tools_when_adding_new(
        self,
    ) -> None:
        """Existing static-check entries are not removed when a new non-duplicate entry is added (SRS-301)."""
        from usereq.cli import (
            _static_check_entry_identity,
            load_static_check_from_config,
            save_config,
        )

        existing_sc = {
            "Python": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=existing_sc)
        loaded = load_static_check_from_config(self.tmp)
        merged: dict = {k: list(v["checkers"]) for k, v in loaded.items()}
        new_entry = {"module": "Command", "cmd": "ruff", "params": ["check"]}
        existing_identities = {
            _static_check_entry_identity("Python", entry)
            for entry in merged.get("Python", [])
        }
        if _static_check_entry_identity("Python", new_entry) not in existing_identities:
            merged.setdefault("Python", []).append(new_entry)
        self.assertEqual(len(merged["Python"]), 2)
        self.assertEqual(merged["Python"][0]["cmd"], "pyright")
        self.assertEqual(merged["Python"][1]["cmd"], "ruff")

    def test_enable_static_check_update_adds_same_module_different_params(self) -> None:
        """New Command entry with different params is appended even if same module exists (SRS-301)."""
        from usereq.cli import (
            _static_check_entry_identity,
            load_static_check_from_config,
            save_config,
        )

        existing_sc = {
            "C": {
                "enabled": "enable",
                "checkers": [
                    {"module": "Command", "cmd": "cppcheck", "params": ["--check-library"]}
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=existing_sc)
        loaded = load_static_check_from_config(self.tmp)
        merged: dict = {k: list(v["checkers"]) for k, v in loaded.items()}
        new_entry = {"module": "Command", "cmd": "cppcheck", "params": ["--enable=all"]}
        existing_identities = {
            _static_check_entry_identity("C", entry) for entry in merged.get("C", [])
        }
        if _static_check_entry_identity("C", new_entry) not in existing_identities:
            merged.setdefault("C", []).append(new_entry)
        self.assertEqual(len(merged["C"]), 2)
        self.assertEqual(merged["C"][0]["params"], ["--check-library"])
        self.assertEqual(merged["C"][1]["params"], ["--enable=all"])

    def test_enable_static_check_update_ignores_non_identity_fields_for_duplicate_check(
        self,
    ) -> None:
        """Existing entry with extra metadata still blocks identical identity tuple (SRS-301)."""
        from usereq.cli import (
            _static_check_entry_identity,
            load_static_check_from_config,
            save_config,
        )

        existing_sc = {
            "Python": {
                "enabled": "enable",
                "checkers": [
                    {
                        "module": "Command",
                        "cmd": "pyright",
                        "params": ["--outputjson"],
                        "meta": "legacy-note",
                    }
                ],
            }
        }
        save_config(self.tmp, "docs", "tests", ["src"], static_check_config=existing_sc)
        loaded = load_static_check_from_config(self.tmp)
        merged: dict = {k: list(v["checkers"]) for k, v in loaded.items()}
        new_entry = {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
        existing_identities = {
            _static_check_entry_identity("Python", entry)
            for entry in merged.get("Python", [])
        }
        if _static_check_entry_identity("Python", new_entry) not in existing_identities:
            merged.setdefault("Python", []).append(new_entry)
        self.assertEqual(len(merged["Python"]), 1)

    def test_non_update_enable_static_check_preserves_existing_entries(self) -> None:
        """Non-update init appends non-duplicate entry and preserves existing ones (SRS-301 behavior)."""
        import json

        from usereq import cli

        existing_payload = {
            "docs-dir": "docs",
            "tests-dir": "tests",
            "src-dir": ["src"],
            "providers": ["claude:prompts"],
            "base-path": str(self.tmp),
            "git-path": str(self.tmp),
            "static-check": {
                "JavaScript": {
                    "enabled": "enable",
                    "checkers": [
                        {"module": "Command", "cmd": "scripts/check-js-syntax.sh"}
                    ],
                }
            },
        }
        (self.tmp / "docs").mkdir(parents=True, exist_ok=True)
        (self.tmp / "tests").mkdir(parents=True, exist_ok=True)
        (self.tmp / "src").mkdir(parents=True, exist_ok=True)
        subprocess.run(  # nosec B603 B607
            ["git", "init"], cwd=self.tmp, check=True, stdout=subprocess.DEVNULL
        )
        self.write_project_config(existing_payload)

        argv = [
            "--prj-base",
            str(self.tmp),
            "--enable-static-check",
            "JavaScript=Command,node,--check",
        ]
        with patch("usereq.cli.maybe_notify_newer_version", return_value=None):
            rc = cli.main(argv)
        self.assertEqual(rc, 0)

        payload = json.loads(self.config_path.read_text(encoding="utf-8"))
        entries = payload["static-check"]["JavaScript"]["checkers"]
        self.assertEqual(
            entries,
            [
                {"module": "Command", "cmd": "scripts/check-js-syntax.sh"},
                {"module": "Command", "cmd": "node", "params": ["--check"]},
            ],
        )


# ---------------------------------------------------------------------------
# Default static-check configuration tests (SRS-424, SRS-425, SRS-426, SRS-429)
# ---------------------------------------------------------------------------


class TestDefaultStaticCheckResolution(GlobalConfigIsolatedTestCase):
    """!
    @brief Tests for the default static-check configuration resolution (SRS-424..SRS-426, SRS-618..SRS-620, SRS-631, SRS-831, SRS-832, SRS-429).
    @details Verifies the trace-derived defaults for the 22 canonical languages (C, C++,
    C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua,
    Shell, Perl, Haskell, Zig, Elixir, Python, Verilog, SystemVerilog) and that a present
    `"static-check"` entry, including an empty object, suppresses the defaults.
    """

    def test_defaults_when_no_entry(self) -> None:
        """SRS-424..SRS-426, SRS-618..SRS-620, SRS-631, SRS-831, SRS-832: missing file or key resolves to the default set."""
        from usereq import cli

        sc = cli.load_static_check_from_config(self.default_project)
        self.assertEqual(
            set(sc),
            {
                "C", "C++", "C#", "Rust", "JavaScript", "TypeScript",
                "Java", "Go", "Ruby", "PHP", "Swift", "Kotlin", "Scala",
                "Lua", "Shell", "Perl", "Haskell", "Zig", "Elixir", "Python",
                "Verilog", "SystemVerilog",
            },
        )
        self.assertEqual(
            sc["Verilog"]["checkers"],
            [
                {"module": "Command", "cmd": "verilator", "params": ["--lint-only", "-Wall"]},
                {"module": "Command", "cmd": "verible-verilog-lint", "params": ["--rules_config_search"]},
            ],
        )
        self.assertEqual(
            sc["SystemVerilog"]["checkers"],
            [
                {"module": "Command", "cmd": "verilator", "params": ["--lint-only", "-Wall", "--sv"]},
                {"module": "Command", "cmd": "verible-verilog-lint", "params": ["--rules_config_search"]},
            ],
        )
        self.assertEqual(
            sc["C"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "cppcheck",
                    "params": [
                        "--error-exitcode=1",
                        "--enable=warning,style,performance,portability",
                        "--std=c11",
                        "--quiet",
                        "--template='{file}:{line}:{column}: {severity}: {message} [{id}]'",
                        "--template-location='{file}:{line}:{column}: note: {info}'",
                    ],
                    "scan-by-dir": True,
                },
                {
                    "module": "Command",
                    "cmd": "clang-format",
                    "params": [
                        "--dry-run",
                        "--Werror",
                        "--fno-color-diagnostics",
                        "--ferror-limit=0",
                        "--fail-on-incomplete-format",
                    ],
                },
                {
                    "module": "Command",
                    "cmd": "clang-tidy",
                    "params": [
                        "--checks='-*,clang-analyzer-*,cert-*'",
                        "--quiet",
                        "--use-color=false",
                    ],
                },
                {
                    "module": "Command",
                    "cmd": "flawfinder",
                    "params": [
                        "--minlevel=3",
                        "--error-level=3",
                        "--singleline",
                        "--columns",
                        "--quiet",
                        "--dataonly",
                        "--omittime",
                    ],
                },
            ],
        )
        self.assertIn(
            "--std=c++20",
            sc["C++"]["checkers"][0]["params"],
        )
        self.assertIn(
            {
                "module": "Command",
                "cmd": "clang-tidy",
                "params": [
                    "--checks='-*,clang-analyzer-*,cert-*'",
                    "--quiet",
                    "--use-color=false",
                ],
            },
            sc["C++"]["checkers"],
        )
        self.assertEqual(
            sc["JavaScript"]["checkers"],
            [
                {"module": "Command", "cmd": "node", "params": ["--check"]},
                {
                    "module": "Command",
                    "cmd": "eslint",
                    "params": ["--format", "stylish", "--no-color"],
                    "scan-by-dir": True,
                },
            ],
        )
        self.assertEqual(
            sc["Python"]["checkers"],
            [
                {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]},
                {
                    "module": "Command",
                    "cmd": "ruff",
                    "params": ["check", "--output-format", "concise", "--no-fix"],
                    "scan-by-dir": True,
                },
                {
                    "module": "Command",
                    "cmd": "bandit",
                    "params": [
                        "-q",
                        "-r",
                        "-f",
                        "custom",
                        "--msg-template",
                        "'{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'",
                    ],
                },
            ],
        )
        self.assertEqual(
            sc["TypeScript"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "eslint",
                    "params": ["--format", "stylish", "--no-color"],
                    "scan-by-dir": True,
                },
                {
                    "module": "Command",
                    "cmd": "tsc",
                    "params": ["--noEmit", "--pretty", "false"],
                    "scan-by-config": True,
                    "config-scan-args": ["-p", "tsconfig.json"],
                    "config-fallback-args": [
                        "--ignoreConfig",
                        "--types",
                        "node",
                        "--module",
                        "nodenext",
                        "--moduleResolution",
                        "nodenext",
                        "--target",
                        "es2022",
                        "--skipLibCheck",
                    ],
                },
            ],
        )
        self.assertEqual(
            sc["C#"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "dotnet",
                    "params": [
                        "build",
                        "--no-restore",
                        "--nologo",
                        "--verbosity",
                        "quiet",
                        "--tl:off",
                        "-p:RunAnalyzers=true",
                        "-p:GenerateFullPaths=true",
                        "-clp:NoSummary",
                    ],
                    "scan-by-crate": True,
                },
            ],
        )
        self.assertEqual(
            sc["Java"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "pmd",
                    "params": [
                        "check",
                        "--format",
                        "text",
                        "--no-progress",
                        "--rulesets",
                        "rulesets/java/quickstart.xml",
                        "--dir",
                    ],
                },
            ],
        )
        self.assertEqual(
            sc["Go"]["checkers"],
            [{"module": "Command", "cmd": "staticcheck", "params": ["-f", "text"]}],
        )
        self.assertEqual(
            sc["Ruby"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "rubocop",
                    "params": ["--format", "simple", "--no-color"],
                },
            ],
        )
        self.assertEqual(
            sc["PHP"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "phpstan",
                    "params": [
                        "analyse",
                        "--level=5",
                        "--error-format=raw",
                        "--no-progress",
                        "--no-ansi",
                    ],
                },
            ],
        )
        self.assertEqual(
            sc["Swift"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "swiftlint",
                    "params": ["lint", "--quiet", "--reporter", "xcode"],
                },
            ],
        )
        self.assertEqual(
            sc["Kotlin"]["checkers"],
            [{"module": "Command", "cmd": "detekt", "params": ["--input"]}],
        )
        self.assertEqual(
            sc["Scala"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "scala-cli",
                    "params": [
                        "compile",
                        "--server=false",
                        "-O",
                        "-deprecation",
                        "-O",
                        "-unchecked",
                        "-O",
                        "-color",
                        "-O",
                        "never",
                    ],
                },
            ],
        )
        self.assertEqual(
            sc["Lua"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "luacheck",
                    "params": ["--formatter", "plain", "--no-color", "--codes", "--no-cache"],
                },
            ],
        )
        self.assertEqual(
            sc["Shell"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "shellcheck",
                    "params": ["--format=gcc", "--color=never"],
                },
            ],
        )
        self.assertEqual(
            sc["Perl"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "perlcritic",
                    "params": ["--verbose", "'%f:%l:%c: severity=%s [%p] %m\\n'"],
                },
            ],
        )
        self.assertEqual(
            sc["Haskell"]["checkers"],
            [{"module": "Command", "cmd": "hlint", "params": ["--no-summary"]}],
        )
        self.assertEqual(
            sc["Zig"]["checkers"],
            [{"module": "Command", "cmd": "zig", "params": ["ast-check"]}],
        )
        self.assertEqual(
            sc["Elixir"]["checkers"],
            [
                {
                    "module": "Command",
                    "cmd": "mix",
                    "params": ["credo", "suggest", "--strict", "--format", "flycheck"],
                },
            ],
        )

    def test_default_entries_are_command_only(self) -> None:
        """!
        @brief SRS-244/SRS-675: every default entry is a Command entry resolved on the user PATH.
        expected_output: each default entry module equals `Command` and carries a `cmd` token.
        """
        from usereq import cli

        sc = cli.load_static_check_from_config(self.default_project)
        self.assertEqual(
            sum(len(obj["checkers"]) for obj in sc.values()),
            4 + 4 + 2 + 3 + 2 + 2 + 2 + 2 + 14,
        )
        for lang, obj in sc.items():
            for entry in obj["checkers"]:
                with self.subTest(lang=lang, entry=entry):
                    self.assertEqual(entry["module"], "Command")
                    self.assertTrue(entry["cmd"])

    def test_defaults_are_returned_as_copy(self) -> None:
        """SRS-424: resolved defaults must not alias the module constant."""
        from usereq import cli

        sc = cli.load_static_check_from_config(self.default_project)
        sc["Python"]["checkers"].append({"module": "Command", "cmd": "mytool"})
        self.assertEqual(
            cli.load_static_check_from_config(self.default_project)["Python"]["checkers"],
            [
                {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]},
                {
                    "module": "Command",
                    "cmd": "ruff",
                    "params": ["check", "--output-format", "concise", "--no-fix"],
                    "scan-by-dir": True,
                },
                {
                    "module": "Command",
                    "cmd": "bandit",
                    "params": [
                        "-q",
                        "-r",
                        "-f",
                        "custom",
                        "--msg-template",
                        "'{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'",
                    ],
                },
            ],
        )

    def test_present_entry_merges_sparse_override_over_defaults(self) -> None:
        """SRS-424/SRS-790/SRS-791: stored overrides merge per language over packaged defaults."""
        from usereq import cli

        self.write_project_config({"static-check": {}})
        merged_empty = cli.load_static_check_from_config(self.default_project)
        self.assertEqual(set(merged_empty), set(cli.DEFAULT_STATIC_CHECK))

        self.write_project_config(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "mytool"}],
                    }
                }
            }
        )
        merged = cli.load_static_check_from_config(self.default_project)
        self.assertEqual(
            merged["Python"],
            {
                "enabled": "enable",
                "checkers": [{"module": "Command", "cmd": "mytool"}],
            },
        )
        self.assertEqual(merged["Rust"]["checkers"], cli.DEFAULT_STATIC_CHECK["Rust"])

        # SRS-790: malformed JSON raises ReqError with exit code 11.
        self.config_path.write_text("{broken json", encoding="utf-8")
        with self.assertRaises(ReqError) as ctx:
            cli.load_static_check_from_config(self.default_project)
        self.assertEqual(ctx.exception.code, 11)

    def test_disable_language_persists_disabled_empty_object(self) -> None:
        """SRS-414/SRS-424/SRS-770/SRS-781: bare LANG disable persists disabled Python alongside all 22 languages."""
        from usereq import cli

        self.write_project_config(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "mytool"}],
                    }
                }
            }
        )
        rc = cli.main(
            ["--prj-base", str(self.default_project), "--disable-static-check", "Python"]
        )
        self.assertEqual(rc, 0)
        payload = json.loads(self.config_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["docs-dir"], "usereq/docs")
        self.assertEqual(payload["tests-dir"], "tests")
        self.assertEqual(payload["src-dir"], ["src"])
        self.assertEqual(
            sorted(payload["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK)
        )
        self.assertEqual(
            payload["static-check"]["Python"],
            {"enabled": "disable", "checkers": []},
        )
        self.assertEqual(
            payload["static-check"]["Rust"],
            {"enabled": "enable", "checkers": cli.DEFAULT_STATIC_CHECK["Rust"]},
        )


# ---------------------------------------------------------------------------
# Pre-flight availability tests (SRS-427, SRS-428, SRS-429)
# ---------------------------------------------------------------------------


class TestDisabledLanguageSkip(GlobalConfigIsolatedTestCase):
    """!
    @brief SRS-783: `"enabled": "disable"` languages skip every checker silently (RF-01).
    @details Level 2 tests over `files-static-check` and `static-check` with one disabled
      language; no checker subprocess executes (dispatch entry points are mocked) and the
      commands exit 0 without errors (acceptance criterion 2).
    """

    def setUp(self) -> None:
        super().setUp()
        self.tmp = TEMP_BASE / "disabled_lang_skip"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=self.tmp, check=True, capture_output=True)  # nosec B603 B607
        (self.tmp / "src").mkdir()
        self.write_project_config(
            {
                "docs-dir": "docs",
                "tests-dir": "tests",
                "src-dir": ["src"],
                "static-check": {
                    "Python": {
                        "enabled": "disable",
                        "checkers": [{"module": "Command", "cmd": "pyright"}],
                    }
                },
            }
        )

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_files_static_check_skips_disabled_language(self) -> None:
        """!
        @brief SRS-783: files-static-check skips every checker of a disabled language.
        expected_output: exit 0 with no per-file dispatch and no error output.
        """
        from usereq import cli

        f = _make_temp_file(self.tmp, "main.py")
        with (
            patch(
                "usereq.static_check.dispatch_static_check_for_file", return_value=0
            ) as mock_file,
            patch("builtins.print"),
        ):
            rc = cli.main(
                ["files-static-check", "--prj-base", str(self.tmp), str(f)]
            )
        self.assertEqual(rc, 0)
        mock_file.assert_not_called()

    def test_static_check_skips_disabled_language(self) -> None:
        """!
        @brief SRS-783: static-check skips every checker of a disabled language.
        expected_output: exit 0 with no per-file, directory, crate, config-file, or
          batched fallback dispatch.
        """
        from usereq import cli

        _make_temp_file(self.tmp / "src", "main.py")
        with (
            patch(
                "usereq.static_check.dispatch_static_check_for_file", return_value=0
            ) as mock_file,
            patch(
                "usereq.static_check.dispatch_static_check_for_directory",
                return_value=0,
            ) as mock_dir,
            patch(
                "usereq.static_check.dispatch_static_check_for_directories",
                return_value=0,
            ) as mock_dirs,
            patch(
                "usereq.static_check.dispatch_static_check_config_file",
                return_value=0,
            ) as mock_cfg,
            patch(
                "usereq.static_check.dispatch_static_check_for_crate",
                return_value=0,
            ) as mock_crate,
            patch(
                "usereq.static_check.dispatch_static_check_fallback_files",
                return_value=0,
            ) as mock_fallback,
            patch("builtins.print"),
        ):
            rc = cli.main(["static-check", "--prj-base", str(self.tmp)])
        self.assertEqual(rc, 0)
        mock_file.assert_not_called()
        mock_dir.assert_not_called()
        mock_dirs.assert_not_called()
        mock_cfg.assert_not_called()
        mock_crate.assert_not_called()
        mock_fallback.assert_not_called()


class TestPreflightAvailability(unittest.TestCase):
    """!
    @brief Tests for the pre-flight checker availability probe (SRS-427..SRS-429, SRS-645).
    @details Verifies that configured-but-unavailable checkers are skipped silently with exit
    code 0 and no output, that execution continues with the remaining configured entries
    without raising, and that the SRS-643 project-local bin fallback resolves availability
    and drives execution of the resolved binary path.
    """

    def setUp(self) -> None:
        self.tmp = TEMP_BASE / "preflight"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_command_resolved_on_path_is_available(self) -> None:
        """!
        @brief SRS-427: a Command checker whose cmd resolves on PATH reports itself available.
        expected_output: `(True, "")` from `is_available()`.
        """
        with patch("shutil.which", return_value="/usr/bin/mytool"):
            checker = StaticCheckCommand(cmd="mytool", inputs=[])
            self.assertEqual(checker.is_available(), (True, ""))

    def test_command_missing_binary_skips_without_output(self) -> None:
        """SRS-427/SRS-428: unavailable cmd skips silently with exit code 0."""
        f = _make_temp_file(self.tmp, "missing_cmd.py")
        with patch("shutil.which", return_value=None):
            checker = StaticCheckCommand(cmd="no_such_binary_xyz", inputs=[str(f)])
            with patch("builtins.print") as mock_print:
                rc = checker.run()
        self.assertEqual(rc, 0)
        mock_print.assert_not_called()

    def test_command_missing_binary_fail_only_emits_nothing(self) -> None:
        """SRS-428: a skip emits no output also in fail_only mode."""
        f = _make_temp_file(self.tmp, "missing_cmd_fail_only.py")
        with patch("shutil.which", return_value=None), patch("builtins.print") as mock_print:
            rc = dispatch_static_check_for_file(
                str(f),
                {"module": "Command", "cmd": "no_such_binary_xyz"},
                fail_only=True,
            )
        self.assertEqual(rc, 0)
        mock_print.assert_not_called()

    def test_default_python_commands_missing_on_path_skip(self) -> None:
        """!
        @brief SRS-427/SRS-428/SRS-674: default pyright and ruff missing from PATH skip silently with exit code 0.
        expected_output: rc 0 and no stdout for each default Python entry when `shutil.which`
          resolves nothing.
        """
        f = _make_temp_file(self.tmp, "no_path_tools.py")
        entries = [
            {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]},
            {"module": "Command", "cmd": "ruff", "params": ["check"]},
        ]
        with (
            patch("shutil.which", return_value=None),
            patch("builtins.print") as mock_print,
        ):
            codes = [
                dispatch_static_check_for_file(str(f), entry) for entry in entries
            ]
        self.assertEqual(codes, [0, 0])
        mock_print.assert_not_called()

    def test_unavailable_checker_does_not_stop_remaining_checks(self) -> None:
        """!
        @brief SRS-428: after a skipped unavailable Command entry, the next entry still executes.
        expected_output: both dispatches return 0 and the available checker runs exactly once.
        """
        f = _make_temp_file(self.tmp, "continue.py")
        results = []
        with (
            patch(
                "shutil.which",
                side_effect=lambda cmd: (
                    "/usr/bin/present_tool" if cmd == "present_tool" else None
                ),
            ),
            patch(
                "subprocess.run",
                return_value=MagicMock(returncode=0, stdout="", stderr=""),
            ) as mock_run,
            patch("builtins.print"),
        ):
            results.append(
                dispatch_static_check_for_file(
                    str(f),
                    {"module": "Command", "cmd": "no_such_binary_xyz"},
                    fail_only=True,
                )
            )
            results.append(
                dispatch_static_check_for_file(
                    str(f),
                    {"module": "Command", "cmd": "present_tool"},
                    fail_only=True,
                )
            )
        self.assertEqual(results, [0, 0])
        self.assertEqual(mock_run.call_count, 1)

    def _make_executable(self, directory: Path, relative: tuple[str, ...]) -> str:
        """Create an executable stub file under directory and return its absolute path."""
        path = directory
        for part in relative:
            path = path / part
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        path.chmod(0o755)
        return str(path)

    def test_command_is_available_through_prj_base_fallback(self) -> None:
        """SRS-645: availability resolves through the SRS-643 project-local bin fallback."""
        prj = self.tmp / "prj_probe"
        self._make_executable(prj, ("node_modules", ".bin", "local_tool_probe"))
        with patch("shutil.which", return_value=None):
            checker = StaticCheckCommand(
                cmd="local_tool_probe", inputs=[], project_base=prj
            )
            self.assertEqual(checker.is_available(), (True, ""))

    def test_command_executes_prj_base_resolved_binary(self) -> None:
        """SRS-645: per-file Command dispatch executes the SRS-643-resolved binary path."""
        f = _make_temp_file(self.tmp, "fallback_run.py")
        prj = self.tmp / "prj_run"
        resolved = self._make_executable(prj, ("node_modules", ".bin", "local_tool_run"))
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = ""
        completed.stderr = ""
        with patch("shutil.which", return_value=None), patch("subprocess.run", return_value=completed) as mock_run:
            rc = dispatch_static_check_for_file(
                str(f),
                {"module": "Command", "cmd": "local_tool_run"},
                fail_only=True,
                project_base=prj,
            )
        self.assertEqual(rc, 0)
        argv = mock_run.call_args.args[0]
        self.assertEqual(argv[0], resolved)

    def test_command_directory_dispatch_uses_prj_base_fallback(self) -> None:
        """SRS-645: directory Command dispatch resolves availability via the SRS-643 fallback."""
        from usereq.static_check import dispatch_static_check_for_directory

        prj = self.tmp / "prj_dir"
        resolved = self._make_executable(prj, ("node_modules", ".bin", "local_tool_dir"))
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = ""
        completed.stderr = ""
        with patch("shutil.which", return_value=None), patch("subprocess.run", return_value=completed) as mock_run:
            rc = dispatch_static_check_for_directory(
                str(self.tmp),
                {"module": "Command", "cmd": "local_tool_dir", "scan-by-dir": True},
                fail_only=True,
                project_base=prj,
            )
        self.assertEqual(rc, 0)
        argv = mock_run.call_args.args[0]
        self.assertEqual(argv[0], resolved)

    def test_command_without_project_base_stays_unavailable(self) -> None:
        """SRS-645: without project base, a PATH miss keeps the checker unavailable (skip)."""
        f = _make_temp_file(self.tmp, "no_fallback.py")
        completed = MagicMock()
        completed.returncode = 0
        with patch("shutil.which", return_value=None), patch("subprocess.run", return_value=completed) as mock_run, patch("builtins.print") as mock_print:
            rc = dispatch_static_check_for_file(
                str(f),
                {"module": "Command", "cmd": "no_such_local_xyz"},
                fail_only=True,
            )
        self.assertEqual(rc, 0)
        mock_run.assert_not_called()
        mock_print.assert_not_called()


if __name__ == "__main__":
    unittest.main()
