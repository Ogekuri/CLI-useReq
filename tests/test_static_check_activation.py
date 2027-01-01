"""!
@file test_static_check_activation.py
@brief Integration tests verifying real activation of external static-analysis commands.
@details Exercises the unmocked `static-check` (SRS-256) and `files-static-check`
  (SRS-253) dispatch pipelines against a fixture project that provides source files for
  all 22 canonical languages (SRS-249), using a static-check configuration that covers
  every canonical language (SRS-692), merging the SRS-424 default entries of C, C++,
  JavaScript, TypeScript, Python, Rust, Verilog, and SystemVerilog with one conventional
  per-file checker entry overriding each of the 14 remaining canonical languages. Every test is
  gated by the SRS-693 pre-flight: an `audit` execution (SRS-621..SRS-628) that MUST
  report the `Installed` cell `yes` for every configured entry; any not-installed
  configured checker MUST fail the gated test with an English diagnostic naming the
  missing checkers, and installing the missing static-analysis tools is the only
  recovery (SRS-698). Activation evidence is the SRS-673 command-report
  header `# Static-Check(Command[<cmd>] (<scan-type>)): <argv>` with `<scan-type>` per
  SRS-699, emitted by every executed external
  checker invocation on pass and on fail (SRS-689). Coverage model per SRS-655 priority:
  config-file entries execute once per run (SRS-650, SRS-651), multi-path-capable
  `scan-by-dir` entries execute once per run carrying every scan root (SRS-702, SRS-703),
  crate-level `scan-by-dir` entries execute once per run anchored at the first qualifying
  root (SRS-633, SRS-648), other `scan-by-dir` entries execute once per scan root
  (SRS-588, SRS-646), per-file
  entries execute once per
  selected file (SRS-587); `files-static-check` dispatches every configured entry of each
  input file's language exactly once per file, ignoring `scan-by-dir` (SRS-591, SRS-696).
  Exit-code consistency follows SRS-674: exit code 1 exactly when at least one emitted
  block reports `Result: ERROR` (SRS-688), 0 otherwise (SRS-697).
  HDT (Generator mode) classification:
  - UUT level 2: `usereq.cli.run_project_static_check_cmd`,
    `usereq.cli.run_files_static_check_cmd`.
  - UUT level 3: `usereq.cli.main` dispatching the `audit` subcommand.
  - External dependencies intentionally NOT mocked: the real checker executables, `git`,
    and the fixture filesystem, because the behavior under test IS the real external
    command activation; the SRS-693/SRS-698 pre-flight failure gate replaces mocking as
    the provisioning contract for partially provisioned environments: an incomplete
    environment fails the tests instead of skipping them.
  - Determinism: fixed fixture content, isolated user HOME, unique temporary project per
    test, no network, no clock or randomness dependence.
@author useReq
@version 0.76.3
@see tests/test_static_check.py (mocked unit-test layer, SRS-262, SRS-676)
@satisfies SRS-690, SRS-691, SRS-692, SRS-693, SRS-694, SRS-695, SRS-696, SRS-697, SRS-698
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import subprocess  # nosec B404
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

from usereq import cli
from usereq.config_schema import DEFAULT_STATIC_CHECK
from usereq.static_check import (
    STATIC_CHECK_EXT_TO_LANG,
    STATIC_CHECK_LANG_CANONICAL,
    audit_static_check_installation,
    entry_config_scan_allows,
    entry_config_scan_spec,
    entry_scan_by_crate,
    entry_scan_by_dir,
)

TEMP_BASE = Path(__file__).resolve().parents[1] / "temp" / "test_static_check_activation"
"""!
@brief Root directory holding the temporary activation fixture projects.
@details Created on demand; every test builds a unique child project and removes it on
  cleanup. The repository `.gitignore` excludes `temp/`, so fixture projects never
  pollute the repository working tree.
"""

FIXTURE_SOURCE = (
    Path(__file__).resolve().parent / "fixtures" / "static_check_activation"
)
"""!
@brief Committed fixture project template copied into `TEMP_BASE` for every test.
@details Holds `src/sample.<ext>` and `tests/sample.<ext>` for all 22 canonical language
  extensions plus the project-managed `Cargo.toml`, `tsconfig.json`, and
  `eslint.config.cjs` files (SRS-691).
"""

ACTIVATION_STATIC_CHECK_CONFIG: dict[str, list[dict[str, Any]]] = {
    **copy.deepcopy(DEFAULT_STATIC_CHECK),
    "C#": [{"module": "Command", "cmd": "mcs", "params": ["-t:library"]}],
    "Java": [
        {"module": "Command", "cmd": "javac", "params": ["-nowarn", "-d", "temp-classes"]}
    ],
    "Go": [{"module": "Command", "cmd": "gofmt", "params": ["-e"]}],
    "Ruby": [{"module": "Command", "cmd": "ruby", "params": ["-c"]}],
    "PHP": [{"module": "Command", "cmd": "php", "params": ["-l"]}],
    "Swift": [{"module": "Command", "cmd": "swiftc", "params": ["-typecheck"]}],
    "Kotlin": [
        {
            "module": "Command",
            "cmd": "kotlinc",
            "params": ["-nowarn", "-d", "temp-classes"],
        }
    ],
    "Scala": [
        {
            "module": "Command",
            "cmd": "scalac",
            "params": ["-nowarn", "-d", "temp-classes"],
        }
    ],
    "Lua": [{"module": "Command", "cmd": "luacheck"}],
    "Shell": [{"module": "Command", "cmd": "shellcheck"}],
    "Perl": [{"module": "Command", "cmd": "perl", "params": ["-c"]}],
    "Haskell": [{"module": "Command", "cmd": "hlint"}],
    "Zig": [{"module": "Command", "cmd": "zig", "params": ["ast-check"]}],
    "Elixir": [
        {"module": "Command", "cmd": "elixirc", "params": ["-o", "temp-classes"]}
    ],
    "VHDL": [
        {"module": "Command", "cmd": "ghdl", "params": ["-s", "--std=08", "-Wall", "-Werror"]}
    ],
}
"""!
@brief Activation static-check configuration covering all 22 canonical languages.
@details Merges every SRS-424 default entry (C, C++, JavaScript, TypeScript, Python,
  Rust, Verilog, SystemVerilog) with one conventional per-file checker entry for each
  remaining canonical language (SRS-692). Multi-entry languages (Python 3, C 4, C++ 4,
  JavaScript 2, TypeScript 2, Rust 2, Verilog 2, SystemVerilog 2) drive the SRS-695
  complete multi-entry external-command coverage assertions.
"""

_CANONICAL_LANGUAGES: frozenset[str] = frozenset(
    STATIC_CHECK_LANG_CANONICAL.values()
)
"""!
@brief The 22 canonical language names from SRS-249, derived from `STATIC_CHECK_LANG_CANONICAL`.
"""

PRE_FLIGHT_DIAGNOSTIC_PREFIX = (
    "SRS-693 pre-flight audit not satisfied: static-analysis checkers not installed: "
)
"""!
@brief Stable prefix of the SRS-693/SRS-698 pre-flight failure diagnostic.
@details Every gated activation test failing for missing checkers emits a message
  starting with this literal followed by the missing checker command labels and the
  SRS-698 recovery sentence, so CI output stays greppable and actionable.
"""


def missing_checker_labels() -> list[str]:
    """!
    @brief Resolve the audit command labels of configured checkers not installed on this system.
    @return {List[str]} Sorted command labels of configured entries whose installation
      resolution reports not installed.
    @details Executes the `audit` installation resolution (SRS-624, SRS-643) at call time
      through `audit_static_check_installation`, the exact pipeline `run_audit` executes
      for the `audit` subcommand, so the gate verdict always matches a real `audit` run
      (SRS-693). Complexity: O(E) over E configured entries. Side effects: none.
    @satisfies SRS-693, SRS-698
    """
    return sorted(
        {
            label
            for _lang, label, installed in audit_static_check_installation(
                ACTIVATION_STATIC_CHECK_CONFIG
            )
            if not installed
        }
    )


def pre_flight_failure_message() -> str | None:
    """!
    @brief Resolve the SRS-693/SRS-698 pre-flight failure diagnostic for this system.
    @return {Optional[str]} `None` when every configured checker is installed; otherwise
      the English failure diagnostic naming every missing checker and declaring the
      installation of the missing static-analysis tools as the only recovery (SRS-698).
    @details Composed from `missing_checker_labels()`; the message starts with
      `PRE_FLIGHT_DIAGNOSTIC_PREFIX` and ends with the fixed recovery sentence.
      Complexity: O(E). Side effects: none.
    @satisfies SRS-693, SRS-698
    """
    missing = missing_checker_labels()
    if not missing:
        return None
    return (
        PRE_FLIGHT_DIAGNOSTIC_PREFIX
        + ", ".join(missing)
        + ". Install the missing static-analysis tools to restore this activation test."
    )


class TestPreFlightFailureDiagnostic(unittest.TestCase):
    """!
    @brief SRS-698 diagnostic contract of the pre-flight failure resolution.
    @details Deterministic in every environment by patching the SRS-643 `shutil.which`
      probe: forces a not-installed verdict and a fully installed verdict without
      depending on the host provisioning state.
    """

    RECOVERY_SENTENCE = (
        "Install the missing static-analysis tools to restore this activation test."
    )
    """!
    @brief Fixed SRS-698 recovery sentence terminating every pre-flight failure diagnostic.
    """

    def test_missing_environment_resolves_failure_diagnostic(self) -> None:
        """!
        @brief SRS-698: a not-installed configured checker resolves the failure diagnostic.
        expected_output: non-`None` diagnostic starting with `PRE_FLIGHT_DIAGNOSTIC_PREFIX`,
        naming the missing checker label and demanding installation as the only recovery.
        """
        with patch("shutil.which", return_value=None):
            message = pre_flight_failure_message()
        self.assertIsNotNone(message)
        assert message is not None  # narrow for the type checker: unittest asserts do not narrow  # nosec B101
        self.assertTrue(message.startswith(PRE_FLIGHT_DIAGNOSTIC_PREFIX))
        self.assertIn("cppcheck", message)
        self.assertIn(self.RECOVERY_SENTENCE, message)

    def test_installed_environment_resolves_no_failure(self) -> None:
        """!
        @brief SRS-693: a fully installed configuration resolves no failure diagnostic.
        expected_output: `None` when every configured checker resolves installed.
        """
        with patch("shutil.which", return_value="/usr/bin/tool"):
            self.assertIsNone(pre_flight_failure_message())


class TestVerilatorRealExecution(unittest.TestCase):
    """!
    @brief Real unmocked `verilator` verification against committed HDL fixtures.
    @details Runs `static-check --json` on a temporary git project containing `sample.v`
      and `sample.sv` using the packaged default HDL entries (SRS-831, SRS-832) without
      weakening the SRS-693/SRS-698 pre-flight gate above. When `verilator` is absent
      the test fails honestly; when `verible-verilog-lint` is absent it MUST appear in
      `unavailable_checkers` rather than being masked.
    @satisfies SRS-831, SRS-832, SRS-836
    """

    def test_real_verilator_passes_and_reports_missing_verible_honestly(self) -> None:
        """@satisfies SRS-831, SRS-832, SRS-836"""
        self.assertIsNotNone(
            shutil.which("verilator"),
            "verilator is required for unmocked HDL static-check verification.",
        )
        with tempfile.TemporaryDirectory(prefix="usereq-hdl-sc-") as tmp:
            proj = Path(tmp)
            (proj / "src").mkdir()
            (proj / "tests").mkdir()
            (proj / "usereq" / "docs").mkdir(parents=True)
            (proj / ".usereq.conf").write_text("{}\n", encoding="utf-8")
            shutil.copy2(FIXTURE_SOURCE / "src" / "sample.v", proj / "src" / "sample.v")
            shutil.copy2(FIXTURE_SOURCE / "src" / "sample.sv", proj / "src" / "sample.sv")
            subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True)  # nosec B603 B607
            subprocess.run(["git", "-C", str(proj), "add", "."], check=True)  # nosec B603 B607
            with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
                buf = StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["static-check", "--prj-base", str(proj), "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["status"], "PASS")
            self.assertEqual(payload["selected_file_count"], 2)
            for lang, expected_cmd in (
                ("Verilog", "verilator --lint-only -Wall"),
                ("SystemVerilog", "verilator --lint-only -Wall --sv"),
            ):
                lang_data = payload["languages"][lang]
                self.assertIn(expected_cmd, lang_data["available_checkers"])
                self.assertTrue(
                    all(inv["passed"] for inv in lang_data["invocations"])
                )
                if shutil.which("verible-verilog-lint") is None:
                    self.assertIn(
                        "verible-verilog-lint --rules_config_search",
                        lang_data["unavailable_checkers"],
                    )


class TestGhdlRealExecution(unittest.TestCase):
    """!
    @brief Real unmocked `ghdl` verification against committed VHDL-2008 fixtures.
    @details Runs `static-check --json` on a temporary git project containing `sample.vhd`
      using the packaged default VHDL entries (SRS-852) without weakening the SRS-693/SRS-698
      pre-flight gate. Verifies `ghdl -s --std=08 -Wall -Werror` passes with zero `.cf`
      working-tree pollution and reports missing `vsg` honestly in `unavailable_checkers`.
    @satisfies SRS-852, SRS-856
    """

    def test_real_ghdl_passes_without_cf_pollution_and_reports_missing_vsg_honestly(self) -> None:
        """@satisfies SRS-852, SRS-856"""
        self.assertIsNotNone(
            shutil.which("ghdl"),
            "ghdl is required for unmocked VHDL static-check verification.",
        )
        with tempfile.TemporaryDirectory(prefix="usereq-vhdl-sc-") as tmp:
            proj = Path(tmp)
            (proj / "src").mkdir()
            (proj / "tests").mkdir()
            (proj / "usereq" / "docs").mkdir(parents=True)
            (proj / ".usereq.conf").write_text("{}\n", encoding="utf-8")
            shutil.copy2(FIXTURE_SOURCE / "src" / "sample.vhd", proj / "src" / "sample.vhd")
            subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True)  # nosec B603 B607
            subprocess.run(["git", "-C", str(proj), "add", "."], check=True)  # nosec B603 B607
            with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
                buf = StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["static-check", "--prj-base", str(proj), "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["status"], "PASS")
            self.assertEqual(payload["selected_file_count"], 1)
            lang_data = payload["languages"]["VHDL"]
            self.assertIn("ghdl -s --std=08 -Wall -Werror", lang_data["available_checkers"])
            self.assertTrue(all(inv["passed"] for inv in lang_data["invocations"]))
            self.assertEqual(list(proj.rglob("*.cf")), [])
            if shutil.which("vsg") is None:
                self.assertIn(
                    "vsg -of syntastic -f",
                    lang_data["unavailable_checkers"],
                )

_COMMAND_REPORT_HEADER_RE = re.compile(
    r"^# Static-Check\(Command\[(?P<cmd>[^\]]+)\]"
    r" \((?P<scan>scan-by-config|scan-by-dir|scan-by-crate|scan-by-file)\)\): (?P<argv>.*)$"
)
"""!
@brief Regex extracting the `cmd` token, the SRS-699 scan-type token, and the executed argv
  from one SRS-673 command-report header.
"""

_AUDIT_ROW_RE = re.compile(
    r"^│\s*(?P<language>.+?)\s*│\s*(?P<command>.+?)\s*│\s*(?P<installed>yes|no)\s*│$"
)
"""!
@brief Regex extracting one `(Language, Static-Check, Installed)` audit-table row (SRS-625).
"""

_AUDIT_CONTINUATION_RE = re.compile(r"^│\s*│\s*(?P<fragment>.+?)\s*│\s*│$")
"""!
@brief Regex extracting one SRS-734 wrapped Static-Check continuation line (SRS-734).
@details Continuation lines carry an empty Language cell and an empty Installed cell;
  the wrapped Static-Check fragment continues the owning logical row's command label.
"""


def entry_command_label(entry: dict[str, Any]) -> str:
    """!
    @brief Render the complete audit command label of one static-check entry (SRS-627).
    @param entry {Dict[str, Any]} Entry mapping with `"cmd"` and optional `"params"`.
    @return {str} The `cmd` token followed by every `params` element in stored order,
      separated by single spaces.
    """
    parts = [str(entry["cmd"])]
    parts.extend(str(param) for param in entry.get("params", []))
    return " ".join(parts)


def parse_command_report_headers(output: str) -> list[list[str]]:
    """!
    @brief Extract the executed argv of every SRS-673 command-report header.
    @param output {str} Complete captured stdout of one dispatch run.
    @return {List[List[str]]} One tokenized argv list per emitted header, in emission order.
    @details Duplicate headers are preserved so invocation counts stay observable
      (SRS-694, SRS-696).
    """
    argvs: list[list[str]] = []
    for line in output.splitlines():
        match = _COMMAND_REPORT_HEADER_RE.match(line)
        if match:
            argvs.append(match.group("argv").split(" "))
    return argvs


def display_header_tokens(argv: list[str]) -> tuple[str, ...]:
    """!
    @brief Project one true argv through the lossy SRS-673 header display transformation.
    @param argv {List[str]} True checker argument vector.
    @return {Tuple[str, ...]} Token tuple obtained by space-joining the argv and
      re-splitting on single spaces, mirroring `parse_command_report_headers`.
    @details SRS-673 headers render the command line space-joined, so params containing
      spaces (e.g. the SRS-425 cppcheck `--template=` literal) lose token boundaries in
      the emitted report; expected multisets MUST apply the same transformation before
      comparison with executed headers.
    """
    return tuple(" ".join(argv).split(" "))


def parse_audit_rows(output: str) -> list[tuple[str, str, str]]:
    """!
    @brief Extract the audit-table logical data rows from captured `audit` stdout.
    @param output {str} Complete captured stdout of one `audit` execution.
    @return {List[Tuple[str, str, str]]} One `(language, command, installed)` tuple per
      logical table row (SRS-625), with SRS-734 wrapped Static-Check fragments merged
      back into the owning row.
    @details Continuation lines carry an empty Language cell and an empty Installed
      cell; fragments join with one space, or with no separator when the previous
      fragment fills the SRS-734 120-character wrap width (mid-word continuation).
    """
    rows: list[tuple[str, str, str]] = []
    fragment_lengths: list[int] = []
    for line in output.splitlines():
        match = _AUDIT_ROW_RE.match(line)
        if match:
            rows.append(
                (match.group("language"), match.group("command"), match.group("installed"))
            )
            fragment_lengths.append(len(match.group("command")))
            continue
        continuation = _AUDIT_CONTINUATION_RE.match(line)
        if continuation and rows:
            fragment = continuation.group("fragment")
            glue = "" if fragment_lengths[-1] >= 120 else " "
            language, command, installed = rows[-1]
            rows[-1] = (language, f"{command}{glue}{fragment}", installed)
            fragment_lengths[-1] = len(fragment)
    return rows


def language_sample_extension(language: str) -> str:
    """!
    @brief Resolve the fixture sample extension of one canonical language.
    @param language {str} Canonical language name (SRS-249).
    @return {str} The first file extension mapped to `language` by
      `STATIC_CHECK_EXT_TO_LANG` in stored order (SRS-259).
    @throws {StopIteration} When `language` has no extension mapping (never occurs for
      the 22 canonical languages).
    """
    return next(
        ext for ext, lang in STATIC_CHECK_EXT_TO_LANG.items() if lang == language
    )


def language_source_files(project: Path, language: str) -> list[str]:
    """!
    @brief List the fixture project source files of one canonical language.
    @param project {Path} Absolute fixture project base holding `src/` and `tests/` roots.
    @param language {str} Canonical language name (SRS-249).
    @return {List[str]} Absolute `sample.<ext>` paths under both roots, sorted, one per
      configured root (SRS-691).
    """
    files: list[str] = []
    for ext, lang in STATIC_CHECK_EXT_TO_LANG.items():
        if lang != language:
            continue
        for root in ("src", "tests"):
            candidate = project / root / f"sample{ext}"
            if candidate.is_file():
                files.append(str(candidate))
    return sorted(files)


def expected_per_file_argv(entry: dict[str, Any], filepath: str) -> list[str]:
    """!
    @brief Compose the expected per-file checker argv of one entry (SRS-673 evidence).
    @param entry {Dict[str, Any]} Entry mapping with `"cmd"` and optional `"params"`.
    @param filepath {str} Absolute input file path appended by per-file dispatch.
    @return {List[str]} Expected argv: entries with effective SRS-785 scan-by-crate mode
      dispatch `[cmd, *params]` without the input path (SRS-632, SRS-785); SRS-649
      config-file-scan-capable entries dispatch the SRS-654 batched fallback form
      `[cmd, *params, *config-fallback-args, filepath]` with the `tsc` `--ignoreConfig`
      pseudo-parameter stripped; every other entry dispatches
      `[cmd, *params, filepath]`.
    """
    cmd = str(entry["cmd"])
    params = [str(param) for param in entry.get("params", [])]
    if entry_scan_by_crate(entry):
        return [cmd, *params]
    spec = entry_config_scan_spec(entry)
    if spec is not None:
        args = [*params, *[str(arg) for arg in spec["config-fallback-args"]]]
        if cmd.strip().lower() == "tsc":
            args = [arg for arg in args if arg != "--ignoreConfig"]
        return [cmd, *args, filepath]
    return [cmd, *params, filepath]


class StaticCheckActivationIsolatedTestCase(unittest.TestCase):
    """!
    @brief Base class isolating the user HOME and building the activation fixture project.
    @details Patches `usereq.cli.home_dir` to a disposable directory so
      `~/.config/cli-usereq/config.json` never touches the developer environment, writes
      the activation static-check configuration into the project-local
      `<project>/.usereq.conf` (SRS-768, SRS-692), and materializes a unique temporary
      git repository from `FIXTURE_SOURCE` per test.
      Every inherited test fails in `setUp` with the SRS-698 diagnostic when the
      SRS-693 pre-flight audit reports a not-installed configured checker.
    """

    def setUp(self) -> None:
        """!
        @brief Isolate the user HOME, then enforce the SRS-693 pre-flight gate.
        @details Runs the `audit` installation resolution through
          `pre_flight_failure_message()`; a non-`None` diagnostic fails the test
          immediately with that message (SRS-698) instead of skipping it.
        @return {None} Function return value.
        @throws {self.failureException} When any configured checker is not installed
          (SRS-693, SRS-698).
        """
        self.home = Path(tempfile.mkdtemp(prefix="usereq-sc-activation-home-"))
        patcher = patch("usereq.cli.home_dir", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        failure_message = pre_flight_failure_message()
        if failure_message is not None:
            self.fail(failure_message)

    def write_activation_config(self, project: Path) -> None:
        """!
        @brief Persist the activation project-local configuration driving both dispatch commands.
        @param project {Path} Absolute project base receiving `.usereq.conf`.
        @details Writes the full `static-check` section (SRS-692) into
          `<project>/.usereq.conf` (SRS-768) for hardcoded `src` and `tests` roots
          (SRS-256, SRS-336, SRS-691).
        @return {None} Function return value.
        """
        project.mkdir(parents=True, exist_ok=True)
        (project / ".usereq.conf").write_text(
            json.dumps(
                {
                    "static-check": {
                        lang: {"enabled": "enable", "checkers": entries}
                        for lang, entries in ACTIVATION_STATIC_CHECK_CONFIG.items()
                    },
                }
            ),
            encoding="utf-8",
        )

    def build_activation_project(self) -> Path:
        """!
        @brief Materialize the activation fixture project as a temporary git repository.
        @return {Path} Absolute project base copied from `FIXTURE_SOURCE` with every file
          staged in the git index so `git ls-files --cached` selects it (SRS-256).
        @details Registers removal cleanup before any working-directory change so cleanup
          ordering restores the process cwd before deleting the project tree. A stale
          project from a previous subTest round is removed only after
          `_escape_directory` moved the process cwd out of it, because the per-test
          project name is stable across subTest rounds and a removed cwd breaks every
          subsequent `os.getcwd()` call with `FileNotFoundError`.
        """
        project = TEMP_BASE / f"activation-{self.id().replace('.', '-')}"
        if project.exists():
            self._escape_directory(project)
            shutil.rmtree(project)
        project.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(FIXTURE_SOURCE, project)
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        subprocess.run(  # nosec B603 B607
            ["git", "init"], cwd=project, check=True, capture_output=True
        )
        subprocess.run(  # nosec B603 B607
            ["git", "add", "-A"], cwd=project, check=True, capture_output=True
        )
        return project

    def _escape_directory(self, directory: Path) -> None:
        """!
        @brief Move the process cwd out of `directory` when it lives inside it.
        @param directory {Path} Directory about to be removed by the caller.
        @return {None} Function return value.
        @details Resolves the process cwd; when it equals `directory` or descends from
          it, the cwd moves to `TEMP_BASE` (the fixture root, always existing when this
          helper runs). A already-invalid cwd (`FileNotFoundError` from `os.getcwd()`)
          is restored to `TEMP_BASE` directly. Prevents `FileNotFoundError` from later
          `os.getcwd()` calls once the caller removes `directory`.
        """
        try:
            current = Path(os.getcwd())
        except FileNotFoundError:
            os.chdir(TEMP_BASE)
            return
        resolved_directory = directory.resolve()
        if current == resolved_directory or resolved_directory in current.parents:
            os.chdir(TEMP_BASE)

    def chdir_to(self, project: Path) -> None:
        """!
        @brief Move the process working directory into the fixture project base.
        @details Keeps compiler-emitted artifacts (`temp-classes/`) and eslint flat-config
          resolution anchored inside the disposable project tree; restores the previous
          cwd on cleanup before project removal.
        @param project {Path} Absolute fixture project base to enter.
        @return {None} Function return value.
        """
        previous: str
        try:
            previous = os.getcwd()
        except FileNotFoundError:
            previous = str(TEMP_BASE)
        os.chdir(project)
        self.addCleanup(os.chdir, previous)


class TestStaticCheckActivationPreFlight(StaticCheckActivationIsolatedTestCase):
    """!
    @brief SRS-693 pre-flight: `audit` MUST report every configured checker installed.
    @details Executes the real `audit` subcommand (SRS-621, SRS-628) against the
      activation configuration and asserts the SRS-625 table inventory, the SRS-626
      language coverage, and the SRS-640 `yes` verdict for every entry; a `no` cell
      fails these tests with the SRS-698 diagnostic naming the missing checkers.
    """

    def run_audit_command(self) -> tuple[int, str]:
        """!
        @brief Execute `cli.main(["--prj-base", project, "audit"])` with the activation configuration and capture stdout.
        @return {Tuple[int, str]} Tuple `(exit_code, captured_stdout)` of the audit run.
        """
        project = self.build_activation_project()
        self.write_activation_config(project)
        buffer = StringIO()
        with redirect_stdout(buffer):
            rc = cli.main(["--prj-base", str(project), "audit"])
        return rc, buffer.getvalue()

    def test_audit_reports_every_configured_checker_installed(self) -> None:
        """!
        @brief SRS-693/SRS-698: every audit row reports the `Installed` cell `yes` (SRS-640).
        expected_output: exit code 0 (SRS-628), no pre-flight failure diagnostic, and
        `len(ACTIVATION_STATIC_CHECK_CONFIG)` entries all audited `yes`; a `no` cell
        fails with the SRS-698 diagnostic naming the missing checkers.
        """
        failure_message = pre_flight_failure_message()
        self.assertIsNone(failure_message, msg=failure_message)
        rc, output = self.run_audit_command()
        rows = parse_audit_rows(output)
        self.assertEqual(rc, 0)
        expected_rows = sum(
            len(entries) for entries in ACTIVATION_STATIC_CHECK_CONFIG.values()
        )
        self.assertEqual(len(rows), expected_rows)
        for language, command, installed in rows:
            with self.subTest(language=language, command=command):
                self.assertEqual(installed, "yes")

    def test_audit_table_covers_all_twenty_canonical_languages(self) -> None:
        """!
        @brief SRS-692: the audit inventories entries for exactly the 22 canonical languages.
        expected_output: audit language set equals the SRS-249 canonical language set.
        """
        _rc, output = self.run_audit_command()
        audited_languages = {language for language, _cmd, _yes in parse_audit_rows(output)}
        self.assertEqual(audited_languages, set(_CANONICAL_LANGUAGES))

    def test_audit_cells_render_complete_configured_commands(self) -> None:
        """!
        @brief SRS-695 evidence: audit rows enumerate every configured entry command label.
        expected_output: the `(Language, Static-Check)` pair set equals the configured
        entry set rendered per SRS-627.
        """
        _rc, output = self.run_audit_command()
        audited = {
            (language, command) for language, command, _yes in parse_audit_rows(output)
        }
        expected = {
            (language, entry_command_label(entry))
            for language, entries in ACTIVATION_STATIC_CHECK_CONFIG.items()
            for entry in entries
        }
        self.assertEqual(audited, expected)


class TestStaticCheckProjectScanActivation(StaticCheckActivationIsolatedTestCase):
    """!
    @brief SRS-694/SRS-695/SRS-697: unmocked `static-check` project-scan activation coverage.
    @details Runs `run_project_static_check_cmd` against the fixture project and asserts
      the SRS-673 header evidence per SRS-655 dispatch priority: config-file entries once
      per run (SRS-650, SRS-651), SRS-785 crate entries once per run from the project
      base (SRS-632, SRS-785), multi-path-capable `scan-by-dir` entries once per run
      carrying every scan root (SRS-588, SRS-646, SRS-702, SRS-703), crate-level
      `scan-by-dir` entries once per run anchored at the first qualifying root (SRS-633,
      SRS-648), other `scan-by-dir` entries once per scan root (SRS-588, SRS-646), per-file
      entries once per selected file (SRS-587).
    """

    def run_project_scan(self) -> tuple[int, str, Path]:
        """!
        @brief Execute one real `static-check` project scan over the fixture project.
        @return {Tuple[int, str, Path]} Tuple `(exit_code, captured_stdout, project_base)`.
        """
        project = self.build_activation_project()
        self.write_activation_config(project)
        self.chdir_to(project)
        buffer = StringIO()
        with redirect_stdout(buffer):
            rc = cli.run_project_static_check_cmd(argparse.Namespace(prj_base=project))
        return rc, buffer.getvalue(), project

    def cmd_modes(self, project: Path) -> dict[str, str]:
        """!
        @brief Resolve the SRS-655 dispatch mode of every configured cmd token.
        @param project {Path} Project base for the SRS-650 config-file probe.
        @return {Dict[str, str]} Mapping `cmd` -> `"config-file"` | `"crate"` |
          `"directory"` | `"per-file"`; the mode is a property of the entry declarative
          flags and `cmd` capability tables (SRS-649, SRS-784, SRS-785), so all entries
          sharing one cmd share one mode.
        """
        modes: dict[str, str] = {}
        for entries in ACTIVATION_STATIC_CHECK_CONFIG.values():
            for entry in entries:
                cmd = str(entry["cmd"])
                if cmd in modes:
                    continue
                if entry_config_scan_allows(entry, project):
                    modes[cmd] = "config-file"
                elif entry_scan_by_crate(entry):
                    modes[cmd] = "crate"
                elif entry_scan_by_dir(entry):
                    modes[cmd] = "directory"
                else:
                    modes[cmd] = "per-file"
        return modes

    def expected_cmd_invocations(
        self, project: Path
    ) -> dict[str, dict[tuple[str, ...], int]]:
        """!
        @brief Build the expected per-cmd executed-argv multiset of one project scan.
        @param project {Path} Project base for the SRS-650 config-file probe.
        @return {Dict[str, Dict[Tuple[str, ...], int]]} Mapping `cmd` -> Counter of
          expected argv tuples aggregated over every entry sharing the cmd: config-file
          entries contribute one `[cmd, *params, *config-args]` invocation per entry
          (SRS-650); multi-path-capable directory entries contribute one
          `[cmd, *params, *roots...]` invocation carrying every scan root in configured
          root order (SRS-703); crate-level directory entries contribute one
          `[cmd, *params]` invocation per run anchored at the first qualifying root
          (SRS-633, SRS-648); other directory entries contribute one
          `[cmd, *params, *root]` invocation per scan root (SRS-588); per-file
          entries contribute one `[cmd, *params, *file-args, <file>]` invocation per
          language sample file (SRS-654, SRS-587).
        @note Every argv tuple is projected through `display_header_tokens`, mirroring
          the lossy SRS-673 header rendering applied to the executed side.
        """
        roots = [str(project / "src"), str(project / "tests")]
        modes = self.cmd_modes(project)
        expected: dict[str, dict[tuple[str, ...], int]] = {}
        for language, entries in ACTIVATION_STATIC_CHECK_CONFIG.items():
            for entry in entries:
                cmd = str(entry["cmd"])
                params = [str(param) for param in entry.get("params", [])]
                counter = expected.setdefault(cmd, {})
                mode = modes[cmd]
                if mode == "config-file":
                    spec = entry_config_scan_spec(entry)
                    assert spec is not None  # nosec B101
                    argv = display_header_tokens(
                        [cmd, *params, *[str(arg) for arg in spec["config-scan-args"]]]
                    )
                    counter[argv] = counter.get(argv, 0) + 1
                elif mode == "crate":
                    # SRS-785: crate entries dispatch exactly one [cmd, *params]
                    # invocation per run from the project base (SRS-632, SRS-785).
                    argv = display_header_tokens([cmd, *params])
                    counter[argv] = counter.get(argv, 0) + 1
                elif mode == "directory":
                    # SRS-588/SRS-702/SRS-703: every directory-scan entry executes one
                    # multi-root invocation carrying every scan root in configured order.
                    argv = display_header_tokens([cmd, *params, *roots])
                    counter[argv] = counter.get(argv, 0) + 1
                else:
                    for filepath in language_source_files(project, language):
                        argv = display_header_tokens(
                            expected_per_file_argv(entry, filepath)
                        )
                        counter[argv] = counter.get(argv, 0) + 1
        return expected

    def executed_cmd_counters(
        self, argvs: list[list[str]]
    ) -> dict[str, dict[tuple[str, ...], int]]:
        """!
        @brief Count the executed SRS-673 headers per cmd token.
        @param argvs {List[List[str]]} Tokenized argv lists from `parse_command_report_headers`.
        @return {Dict[str, Dict[Tuple[str, ...], int]]} Mapping `cmd` -> Counter of
          executed argv tuples (SRS-673 evidence, duplicates preserved).
        """
        executed: dict[str, dict[tuple[str, ...], int]] = {}
        for argv in argvs:
            counter = executed.setdefault(argv[0], {})
            argv_tuple = tuple(argv)
            counter[argv_tuple] = counter.get(argv_tuple, 0) + 1
        return executed

    def test_config_file_entry_dispatches_once_with_exact_argv(self) -> None:
        """!
        @brief SRS-694: config-file entries execute exactly once per run (SRS-650, SRS-651).
        expected_output: the executed argv multiset of each config-file cmd equals its
        expected `[cmd, *params, <config-args>]` invocations, with no per-file or
        directory headers for that cmd.
        """
        _rc, output, project = self.run_project_scan()
        executed = self.executed_cmd_counters(parse_command_report_headers(output))
        expected = self.expected_cmd_invocations(project)
        modes = self.cmd_modes(project)
        config_file_cmds = [cmd for cmd, mode in modes.items() if mode == "config-file"]
        self.assertTrue(config_file_cmds)
        for cmd in config_file_cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(executed.get(cmd, {}), expected[cmd])

    def test_directory_scan_entries_dispatch_per_capability(self) -> None:
        """!
        @brief SRS-694/SRS-704: multi-path-capable `scan-by-dir` entries execute once per
          run carrying every scan root (SRS-702, SRS-703); crate-level entries once per run
          anchored at the first qualifying root (SRS-633, SRS-648); other entries once per
          scan root (SRS-588, SRS-646).
        expected_output: for each directory cmd, the executed argv multiset equals one
        invocation per entry: multi-path-capable cmds carry both the `src` and `tests`
        roots as consecutive argv entries (SRS-703); crate-level cmds run once with the
        root omitted from argv (SRS-633); non-multi-path non-crate-level cmds carry one
        root per invocation (SRS-588).
        """
        _rc, output, project = self.run_project_scan()
        executed = self.executed_cmd_counters(parse_command_report_headers(output))
        expected = self.expected_cmd_invocations(project)
        modes = self.cmd_modes(project)
        directory_cmds = [cmd for cmd, mode in modes.items() if mode == "directory"]
        self.assertTrue(directory_cmds)
        for cmd in directory_cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(executed.get(cmd, {}), expected[cmd])

    def test_per_file_entries_dispatch_once_per_selected_file(self) -> None:
        """!
        @brief SRS-694: per-file entries execute once per selected file (SRS-587).
        expected_output: for each per-file cmd, the executed argv multiset equals one
        invocation per language sample file across the `src` and `tests` roots with
        argv `[cmd, *params, *file-args, <file>]`.
        """
        _rc, output, project = self.run_project_scan()
        executed = self.executed_cmd_counters(parse_command_report_headers(output))
        expected = self.expected_cmd_invocations(project)
        modes = self.cmd_modes(project)
        per_file_cmds = [cmd for cmd, mode in modes.items() if mode == "per-file"]
        self.assertTrue(per_file_cmds)
        for cmd in per_file_cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(executed.get(cmd, {}), expected[cmd])

    def test_every_configured_entry_executes_at_least_once(self) -> None:
        """!
        @brief SRS-695: complete multi-entry external-command coverage of `static-check`.
        expected_output: every configured entry of every configured language owns at
        least one executed SRS-673 header.
        """
        _rc, output, _project = self.run_project_scan()
        argvs = parse_command_report_headers(output)
        executed_cmds = {argv[0] for argv in argvs}
        for language, entries in ACTIVATION_STATIC_CHECK_CONFIG.items():
            for entry in entries:
                with self.subTest(language=language, cmd=entry["cmd"]):
                    self.assertIn(str(entry["cmd"]), executed_cmds)

    def test_exit_code_matches_emitted_result_blocks(self) -> None:
        """!
        @brief SRS-697: SRS-674 exit-code consistency for the project scan.
        expected_output: exit code 1 exactly when at least one block reports
        `Result: ERROR` (SRS-688), 0 otherwise.
        """
        rc, output, _project = self.run_project_scan()
        expected_rc = 1 if "Result: ERROR" in output else 0
        self.assertEqual(rc, expected_rc)


class TestFilesStaticCheckActivation(StaticCheckActivationIsolatedTestCase):
    """!
    @brief SRS-696/SRS-695/SRS-697: unmocked `files-static-check` activation coverage.
    @details Runs `run_files_static_check_cmd` on each fixture sample file and asserts
      that every configured entry of the file's language executes exactly once per file,
      ignoring `scan-by-dir` (SRS-591).
    """

    def run_files_static_check(self, ext: str) -> tuple[int, str, Path]:
        """!
        @brief Execute one real `files-static-check` dispatch on the `src` sample file.
        @param ext {str} Dot-prefixed sample extension selecting the file language.
        @return {Tuple[int, str, Path]} Tuple `(exit_code, captured_stdout, project_base)`.
        """
        project = self.build_activation_project()
        self.write_activation_config(project)
        self.chdir_to(project)
        sample = project / "src" / f"sample{ext}"
        buffer = StringIO()
        with redirect_stdout(buffer):
            rc = cli.run_files_static_check_cmd(
                [str(sample)], argparse.Namespace(prj_base=project)
            )
        return rc, buffer.getvalue(), project

    def test_every_language_entry_dispatches_exactly_once_per_file(self) -> None:
        """!
        @brief SRS-696/SRS-695: every configured entry runs once per explicit file.
        expected_output: per language, one SRS-673 header per configured entry with the
        exact expected argv (crate-level entries omit the input path, SRS-632).
        """
        for language, entries in ACTIVATION_STATIC_CHECK_CONFIG.items():
            ext = language_sample_extension(language)
            with self.subTest(language=language):
                _rc, output, project = self.run_files_static_check(ext)
                argvs = parse_command_report_headers(output)
                filepath = str(project / "src" / f"sample{ext}")
                # Every configured entry executes exactly once: match headers by the
                # exact expected argv so same-cmd entries (e.g. the two Rust cargo
                # entries) are individually evidenced.
                for entry in entries:
                    expected_argv = list(
                        display_header_tokens(expected_per_file_argv(entry, filepath))
                    )
                    matching = [argv for argv in argvs if argv == expected_argv]
                    self.assertEqual(
                        len(matching),
                        1,
                        msg=f"entry {entry_command_label(entry)} of {language} dispatched {len(matching)} times",
                    )
                self.assertEqual(len(argvs), len(entries))

    def test_scan_by_dir_entries_dispatch_per_explicit_file(self) -> None:
        """!
        @brief SRS-696: `files-static-check` ignores `scan-by-dir` (SRS-591).
        expected_output: every directory-scan-capable entry of a language receives one
        header whose argv terminates with the explicit sample file path.
        """
        dir_capable_by_language: dict[str, list[dict[str, Any]]] = {}
        for language, entries in ACTIVATION_STATIC_CHECK_CONFIG.items():
            for entry in entries:
                if entry_scan_by_dir(entry) and not entry_scan_by_crate(entry):
                    dir_capable_by_language.setdefault(language, []).append(entry)
        self.assertTrue(dir_capable_by_language)
        for language, entries in dir_capable_by_language.items():
            ext = language_sample_extension(language)
            with self.subTest(language=language):
                _rc, output, project = self.run_files_static_check(ext)
                argvs = parse_command_report_headers(output)
                filepath = str(project / "src" / f"sample{ext}")
                for entry in entries:
                    expected_argv = list(
                        display_header_tokens(expected_per_file_argv(entry, filepath))
                    )
                    matching = [argv for argv in argvs if argv == expected_argv]
                    self.assertEqual(
                        len(matching),
                        1,
                        msg=f"scan-by-dir entry {entry_command_label(entry)} not dispatched per file",
                    )

    def test_crate_level_entries_omit_file_path(self) -> None:
        """!
        @brief SRS-696/SRS-785: scan-by-crate entries keep the crate-level argv form
          (SRS-632, SRS-785).
        expected_output: each Rust entry header argv equals the SRS-673 lossy display
        projection of `[cmd, *params]` exactly once, with no sample path token.
        @details SRS-673 renders every command-report header as the executed argv
        joined by single spaces, so params containing spaces (e.g. the
        SRS-631/SRS-739 geiger `2>&1 | awk` pipeline token) lose token boundaries in
        the emitted report; expected argvs are therefore projected through
        `display_header_tokens` before comparison, mirroring every other
        executed-vs-expected comparison of this suite.
        """
        _rc, output, _project = self.run_files_static_check(".rs")
        argvs = parse_command_report_headers(output)
        rust_entries = ACTIVATION_STATIC_CHECK_CONFIG["Rust"]
        for entry in rust_entries:
            expected_argv = [str(entry["cmd"])] + [
                str(param) for param in entry.get("params", [])
            ]
            expected_display = display_header_tokens(expected_argv)
            matching = [argv for argv in argvs if tuple(argv) == expected_display]
            self.assertEqual(
                len(matching),
                1,
                msg=f"crate-level entry {entry_command_label(entry)} not dispatched exactly once",
            )

    def test_exit_code_matches_emitted_result_blocks(self) -> None:
        """!
        @brief SRS-697: SRS-674 exit-code consistency for `files-static-check`.
        expected_output: exit code 1 exactly when at least one block reports
        `Result: ERROR` (SRS-688), 0 otherwise.
        """
        rc, output, _project = self.run_files_static_check(".py")
        expected_rc = 1 if "Result: ERROR" in output else 0
        self.assertEqual(rc, expected_rc)


if __name__ == "__main__":
    unittest.main()
