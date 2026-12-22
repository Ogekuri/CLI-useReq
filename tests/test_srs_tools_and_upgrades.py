"""!
@file test_srs_tools_and_upgrades.py
@brief Unit and integration tests for deterministic SRS tooling and Phase 1-3 CLI-useReq upgrades.
@details Verifies `context`, `init`, `srs-lint`, `trace`, `srs-diff`, `impact`, `srs-renumber`,
  skill frontmatter/pruning fixes, static-check shell-injection/cwd/incremental fixes,
  git-worktree fixes, Doxygen boundary/delimiter fixes, AST-accurate Python analysis,
  AST-valid Python compression, and compact/trace-indexed reference markdown.
"""

from __future__ import annotations

import ast
import io
import json
import os
import shlex
import subprocess  # nosec B404
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from usereq import cli
from usereq.compress import compress_source
from usereq.doxygen_parser import parse_doxygen_comment
from usereq.generate_markdown import generate_markdown
from usereq.source_analyzer import ElementType, SourceAnalyzer
from usereq.srs_tools import (
    build_traceability_matrix,
    compute_impact,
    diff_srs_against_git,
    init_project,
    lint_srs_document,
    parse_srs_text,
    renumber_srs,
)
from usereq.static_check import StaticCheckCommand


def _init_git_repo(repo_dir: Path) -> None:
    """! @brief Initialize a clean local git repository with an initial commit."""
    subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, capture_output=True)  # nosec B603 B607
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo_dir, check=True, capture_output=True)  # nosec B603 B607
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo_dir, check=True, capture_output=True)  # nosec B603 B607
    subprocess.run(["git", "add", "-A"], cwd=repo_dir, check=True, capture_output=True)  # nosec B603 B607
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo_dir, check=True, capture_output=True)  # nosec B603 B607


def _make_sample_srs_project(tmp_path: Path) -> Path:
    """! @brief Create a synthetic git-backed Python project with SRS, source, and tests."""
    proj = tmp_path / "sample-proj"
    (proj / "custom-docs").mkdir(parents=True)
    (proj / "app").mkdir(parents=True)
    (proj / "spec").mkdir(parents=True)
    (proj / ".usereq.conf").write_text(
        json.dumps({"docs-dir": "custom-docs", "src-dir": ["app"], "tests-dir": "spec"}) + "\n",
        encoding="utf-8",
    )
    (proj / "custom-docs" / "REQUIREMENTS.md").write_text(
        "# Sample Requirements\n\n"
        "## 1. Functions\n"
        "- **REQ-010**: MUST compute a deterministic sum of two integers.\n"
        "- **REQ-002**: MUST validate inputs before invoking REQ-010.\n"
        "- **REQ-030**: [REMOVED] MUST treat legacy mode as unsupported.\n"
        "- **REQ-040**: MUST return zero for empty input lists.\n",
        encoding="utf-8",
    )
    (proj / "app" / "calc.py").write_text(
        '"""!\n@file calc.py\n@brief Calculator helpers.\n"""\n\n'
        "def add(\n"
        "    a: int,\n"
        "    b: int,\n"
        ") -> int:\n"
        '    """!\n'
        "    @brief Add two integers.\n"
        "    @satisfies REQ-010, REQ-002, REQ-999, REQ-030\n"
        '    """\n'
        "    return a + b\n",
        encoding="utf-8",
    )
    (proj / "spec" / "test_calc.py").write_text(
        '"""!\n@brief Calculator tests.\n@satisfies REQ-010\n"""\n\n'
        "def test_add() -> None:\n"
        '    """! @brief Test add. @satisfies REQ-002 """\n'
        "    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    _init_git_repo(proj)
    return proj


class TestSrsDeterministicTools:
    """! @brief Tests for `context`, `init`, `srs-lint`, `trace`, `srs-diff`, `impact`, `srs-renumber`."""

    def test_context_cli_reads_custom_usereq_conf_without_mutating(self, tmp_path: Path, capsys) -> None:
        proj = _make_sample_srs_project(tmp_path)
        conf_before = (proj / ".usereq.conf").read_text(encoding="utf-8")
        with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
            rc = cli.main(["context", "--prj-base", str(proj), "--json"])
        assert rc == 0  # nosec B101
        payload = json.loads(capsys.readouterr().out)
        assert payload["docs_dir"] == "custom-docs"  # nosec B101
        assert payload["src_dirs"] == ["app"]  # nosec B101
        assert payload["tests_dir"] == "spec"  # nosec B101
        assert payload["languages"] == ["python"]  # nosec B101
        assert any(p.endswith("Google_Python_Style_Guide.md") for p in payload["guidelines_files"])  # nosec B101
        assert not any(p.endswith("Google_C++_Style_Guide.md") for p in payload["guidelines_files"])  # nosec B101
        assert (proj / ".usereq.conf").read_text(encoding="utf-8") == conf_before  # nosec B101

    def test_context_maps_verilog_and_systemverilog_guideline(self, tmp_path: Path, capsys) -> None:
        """! @brief SRS-835/SRS-836: context --json maps both verilog and systemverilog to Google_Verilog_Style_Guide.md."""
        for ext, expected_lang in ((".v", "verilog"), (".sv", "systemverilog")):
            proj = tmp_path / f"hdl_{expected_lang}"
            (proj / "src").mkdir(parents=True)
            (proj / "tests").mkdir(parents=True)
            (proj / "usereq" / "docs").mkdir(parents=True)
            (proj / ".usereq.conf").write_text(
                json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
                encoding="utf-8",
            )
            (proj / "src" / f"top{ext}").write_text("module top; endmodule\n", encoding="utf-8")
            with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
                rc = cli.main(["context", "--prj-base", str(proj), "--json"])
            assert rc == 0  # nosec B101
            payload = json.loads(capsys.readouterr().out)
            assert expected_lang in payload["languages"]  # nosec B101
            assert any(
                p.endswith("Google_Verilog_Style_Guide.md") for p in payload["guidelines_files"]
            )  # nosec B101

    def test_init_project_bootstraps_sparse_config_and_template(self, tmp_path: Path) -> None:
        """!
        @brief SRS-804: init creates minimal .usereq.conf and seeds REQUIREMENTS.md when absent.
        @satisfies SRS-804
        """
        proj = tmp_path / "new-proj"
        (proj / "lib").mkdir(parents=True)
        (proj / "spec").mkdir(parents=True)
        res = init_project(proj, cli.templates_dir())
        assert res["src_dirs"] == ["lib"]  # nosec B101
        assert res["tests_dir"] == "spec"  # nosec B101
        conf_data = json.loads((proj / ".usereq.conf").read_text(encoding="utf-8"))
        assert conf_data == {"docs-dir": "usereq/docs", "src-dir": ["lib"], "tests-dir": "spec"}  # nosec B101
        srs_text = (proj / "usereq" / "docs" / "REQUIREMENTS.md").read_text(encoding="utf-8")
        assert srs_text.startswith("# new-proj Requirements")  # nosec B101

    def test_init_project_respects_existing_docs_dir_without_force(self, tmp_path: Path) -> None:
        """!
        @brief SRS-804: init without --force respects existing configured docs-dir and preserves .usereq.conf.
        @satisfies SRS-799, SRS-804
        """
        proj = tmp_path / "existing-proj"
        proj.mkdir()
        existing_conf = {
            "docs-dir": "spec/requirements",
            "src-dir": ["app"],
            "tests-dir": "unit",
            "custom-meta": {"keep": True},
        }
        conf_path = proj / ".usereq.conf"
        original_bytes = (json.dumps(existing_conf, indent=2) + "\n").encode("utf-8")
        conf_path.write_bytes(original_bytes)

        # First init without --force: keeps .usereq.conf, seeds spec/requirements/REQUIREMENTS.md
        res = init_project(proj, cli.templates_dir(), force=False)
        assert conf_path.read_bytes() == original_bytes  # nosec B101
        assert res["docs_dir"] == "spec/requirements"  # nosec B101
        assert res["src_dirs"] == ["app"]  # nosec B101
        assert res["tests_dir"] == "unit"  # nosec B101
        assert str(conf_path) in res["skipped"]  # nosec B101
        seeded_srs = proj / "spec" / "requirements" / "REQUIREMENTS.md"
        assert seeded_srs.is_file()  # nosec B101
        assert str(seeded_srs) in res["created"]  # nosec B101
        assert not (proj / "usereq" / "docs" / "REQUIREMENTS.md").exists()  # nosec B101

        # Second init without --force skips both .usereq.conf and existing REQUIREMENTS.md
        res2 = init_project(proj, cli.templates_dir(), force=False)
        assert str(conf_path) in res2["skipped"]  # nosec B101
        assert str(seeded_srs) in res2["skipped"]  # nosec B101
        assert res2["created"] == []  # nosec B101

        # Non-object or invalid JSON .usereq.conf fails cleanly without mutation when force=False
        for bad_payload in (b"[]\n", b'"str"\n', b"123\n", b"{invalid\n"):
            conf_path.write_bytes(bad_payload)
            with pytest.raises(ValueError):
                init_project(proj, cli.templates_dir(), force=False)
            assert conf_path.read_bytes() == bad_payload  # nosec B101

    def test_readonly_loader_and_context_reject_non_object_json(self, tmp_path: Path) -> None:
        """!
        @brief SRS-799/SRS-803: _load_project_config_readonly and context reject non-object JSON cleanly.
        @satisfies SRS-799, SRS-803
        """
        proj = tmp_path / "bad-json-proj"
        proj.mkdir()
        conf_path = proj / ".usereq.conf"
        for bad_payload in (b"[]\n", b'"str"\n', b"123\n", b"{invalid\n"):
            conf_path.write_bytes(bad_payload)
            with pytest.raises(cli.ReqError) as exc_info:
                cli._load_project_config_readonly(proj)
            assert exc_info.value.code == 11  # nosec B101
            assert conf_path.read_bytes() == bad_payload  # nosec B101

            rc = cli.main(["context", "--prj-base", str(proj), "--json"])
            assert rc == 11  # nosec B101
            assert conf_path.read_bytes() == bad_payload  # nosec B101

    def test_srs_lint_detects_errors_and_warnings(self, tmp_path: Path) -> None:
        srs = tmp_path / "REQUIREMENTS.md"
        srs.write_text(
            "# Demo\n\n"
            "## 1. Core\n"
            "- **REQ-002**: MUST reference REQ-999 cleanly.\n"
            "- **REQ-002**: shall fail banned keyword and duplicate.\n"
            "- **REQ-001**: Missing keyword and <single-sentence placeholder>.\n\n"
            "## 2. Empty Leaf\n",
            encoding="utf-8",
        )
        report = lint_srs_document(srs)
        assert report["ok"] is False  # nosec B101
        err_codes = {e["code"] for e in report["errors"]}
        warn_codes = {w["code"] for w in report["warnings"]}
        assert {"SRS_DUPLICATE_ID", "SRS_BROKEN_XREF", "SRS_BANNED_SHALL", "SRS_MISSING_RFC2119", "SRS_UNFILLED_PLACEHOLDER"} <= err_codes  # nosec B101
        assert {"SRS_NON_MONOTONIC_ORDER", "SRS_EMPTY_SECTION"} <= warn_codes  # nosec B101

    def test_trace_and_impact_report_coverage_dangling_and_tombstoned(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        trace = build_traceability_matrix(proj, "custom-docs", ["app"], "spec")
        assert trace["stats"]["active_requirements"] == 3  # nosec B101
        assert trace["stats"]["covered_in_src"] == 2  # nosec B101
        assert trace["uncovered_in_src"] == ["REQ-040"]  # nosec B101
        assert [d["id"] for d in trace["dangling_satisfies"]] == ["REQ-999"]  # nosec B101
        assert [t["id"] for t in trace["tombstoned_in_code"]] == ["REQ-030"]  # nosec B101

        impact = compute_impact(proj, "custom-docs", ["app"], "spec", ["REQ-010", "REQ-404"])
        assert impact["unknown_ids"] == ["REQ-404"]  # nosec B101
        assert impact["impacted_src_files"] == ["app/calc.py"]  # nosec B101
        assert impact["impacted_test_files"] == ["spec/test_calc.py"]  # nosec B101

    def test_srs_diff_detects_added_modified_removed(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        (proj / "custom-docs" / "REQUIREMENTS.md").write_text(
            "# Sample Requirements\n\n"
            "## 1. Functions\n"
            "- **REQ-010**: MUST compute a deterministic sum of two signed integers.\n"
            "- **REQ-002**: MUST validate inputs before invoking REQ-010.\n"
            "- **REQ-050**: MUST multiply two integers.\n",
            encoding="utf-8",
        )
        diff = diff_srs_against_git(proj, "custom-docs", ["app"], "spec", base_ref="HEAD")
        assert diff["added"] == ["REQ-050"]  # nosec B101
        assert diff["modified"] == ["REQ-010"]  # nosec B101
        assert sorted(diff["removed"]) == ["REQ-030", "REQ-040"]  # nosec B101
        assert diff["impacted_src_files"] == ["app/calc.py"]  # nosec B101

    def test_srs_renumber_swap_safe_and_updates_code_satisfies(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        dry = renumber_srs(proj, "custom-docs", ["app"], "spec", apply=False)
        assert dry["mapping"] == {  # nosec B101
            "REQ-010": "REQ-001",
            "REQ-002": "REQ-002",
            "REQ-030": "REQ-003",
            "REQ-040": "REQ-004",
        }
        assert dry["applied"] is False  # nosec B101

        applied = renumber_srs(proj, "custom-docs", ["app"], "spec", apply=True, update_code=True)
        assert applied["applied"] is True  # nosec B101
        assert applied["code_updated"] is True  # nosec B101
        new_srs = (proj / "custom-docs" / "REQUIREMENTS.md").read_text(encoding="utf-8")
        assert "- **REQ-001**: MUST compute a deterministic sum of two integers." in new_srs  # nosec B101
        assert "before invoking REQ-001." in new_srs  # nosec B101
        new_code = (proj / "app" / "calc.py").read_text(encoding="utf-8")
        assert "@satisfies REQ-001, REQ-002, REQ-999, REQ-003" in new_code  # nosec B101


class TestPhase1SecurityAndInstallerUpgrades:
    """! @brief Tests for installer frontmatter, flag-hijacking, worktrees, and static-check security."""

    def test_extract_skill_description_prefers_description_with_guard(self) -> None:
        fm = (
            'description: "Main skill. Activate only when .usereq.conf exists."\n'
            'usage: "Usage without guard."\n'
        )
        assert ".usereq.conf" in cli.extract_skill_description(fm)  # nosec B101
        assert cli.extract_skill_description('usage: "Fallback usage."\n') == "Fallback usage."  # nosec B101

    def test_read_skill_version_pair_supports_both_legacy_and_agent_skills_spec(self) -> None:
        legacy = 'version: "0.39.1"\ncompatibility:\n  cli-usereq: "0.80.0"\n'
        modern = 'compatibility: "cli-usereq 0.80.0"\nmetadata:\n  version: "0.40.0"\n'
        assert cli.read_skill_version_pair(legacy) == ("0.39.1", "0.80.0")  # nosec B101
        assert cli.read_skill_version_pair(modern) == ("0.40.0", "0.80.0")  # nosec B101

    def test_top_level_flag_hijacking_prevented_after_subcommand(self) -> None:
        assert "--version" not in cli._top_level_flags_before_subcommand(
            ["test-static-check", "command", "echo", "--version"]
        )  # nosec B101
        assert "--upgrade" not in cli._top_level_flags_before_subcommand(
            ["find", "--prj-base", ".", "FUNCTION", "--upgrade"]
        )  # nosec B101
        assert "--uninstall" not in cli._top_level_flags_before_subcommand(
            ["--set", "Configuration:docs-dir", "--uninstall"]
        )  # nosec B101
        assert "--version" in cli._top_level_flags_before_subcommand(["--version"])  # nosec B101

    def test_static_check_escapes_hostile_filenames_and_sets_cwd(self, tmp_path: Path) -> None:
        evil_dir = tmp_path / "user's $HOME"
        evil_dir.mkdir(parents=True)
        evil_file = evil_dir / "a;touch_pwn.c"
        evil_file.write_text("int main(void) { return 0; }\n", encoding="utf-8")

        fake_proc = MagicMock(returncode=0, stdout="", stderr="")
        with (
            patch("shutil.which", return_value="/usr/bin/clang-tidy"),
            patch("usereq.static_check.subprocess.run", return_value=fake_proc) as mock_run,
        ):
            checker = StaticCheckCommand(
                cmd="clang-tidy",
                inputs=[str(evil_file)],
                extra_args=["--checks='-*,cert-*'"],
                project_base=tmp_path,
                report_commands=True,
            )
            rc = checker.run()
        assert rc == 0  # nosec B101
        assert mock_run.call_args.kwargs["cwd"] == str(tmp_path.resolve())  # nosec B101
        shell_cmd = mock_run.call_args.args[0][2]
        assert shlex.quote(str(evil_file.resolve())) in shell_cmd  # nosec B101

    def test_git_wt_delete_works_from_inside_isolated_worktree(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        wt_name = "useReq-sample-main-20261213000001"
        with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
            rc_create = cli.main(["git-wt-create", wt_name, "--git-base", str(proj), "--prj-base", str(proj)])
            assert rc_create == 0  # nosec B101
            wt_dir = proj.parent / wt_name
            assert wt_dir.is_dir()  # nosec B101
            # Delete passing the worktree path itself as --git-base
            rc_delete = cli.main(["git-wt-delete", wt_name, "--git-base", str(wt_dir)])
            assert rc_delete == 0  # nosec B101
            assert not wt_dir.exists()  # nosec B101


class TestPhase3AnalyzerDoxygenCompressUpgrades:
    """! @brief Tests for Doxygen parser boundaries, AST analysis, AST-safe compression, and compact markdown."""

    def test_doxygen_word_boundaries_delimiters_and_unknown_tag_termination(self) -> None:
        comment = (
            '"""!\n'
            "@brief Handles @returning values and user@see.com.\n"
            "@details Core algorithm.\n"
            "@author Someone\n"
            "@version 1.0\n"
            "@throws ValueError on bad input.\n"
            "@complexity O(N)\n"
            '"""'
        )
        parsed = parse_doxygen_comment(comment)
        assert parsed["brief"] == ["Handles @returning values and user@see.com."]  # nosec B101
        assert "return" not in parsed  # nosec B101
        assert "see" not in parsed  # nosec B101
        assert parsed["details"] == ["Core algorithm."]  # nosec B101
        assert parsed["throws"] == ["ValueError on bad input."]  # nosec B101
        assert '"""' not in str(parsed)  # nosec B101

    def test_compress_python_preserves_ast_validity_and_multiline_strings(self) -> None:
        src = (
            'MSG = """\n'
            "# not a comment\n"
            'hello"""\n\n'
            "def abstract_stub():\n"
            '    """Only a docstring body."""\n\n'
            "def real_fn(x):\n"
            "    return x + 1\n"
        )
        compressed = compress_source(src, "python")
        code_only = "\n".join(line.split(": ", 1)[1] for line in compressed.splitlines())
        ast.parse(code_only)
        assert "# not a comment" in code_only  # nosec B101
        assert "..." in code_only  # nosec B101
        assert "Only a docstring body." not in code_only  # nosec B101

    def test_generate_markdown_compact_and_traceability_index(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        full_md = generate_markdown([str(proj / "app" / "calc.py")], output_base=proj, detail="full")
        compact_md = generate_markdown(
            [str(proj / "app" / "calc.py")],
            output_base=proj,
            detail="compact",
            include_traceability_index=True,
        )
        assert len(compact_md) < len(full_md) or "| Symbol | Kind | Lines | Brief | Satisfies |" in compact_md  # nosec B101
        assert "## Traceability Index (SRS -> Symbols)" in compact_md  # nosec B101
        assert "**REQ-010**" in compact_md  # nosec B101

    def test_source_analyzer_shell_perl_go_ts_cpp_c_fixes(self, tmp_path: Path) -> None:
        sa = SourceAnalyzer()
        sh = tmp_path / "run.sh"
        sh.write_text("deploy() {\n  echo hi\n}\n", encoding="utf-8")
        sh_els = [e for e in sa.analyze(str(sh), "shell") if e.element_type == ElementType.FUNCTION]
        assert len(sh_els) == 1 and sh_els[0].line_start == 1 and sh_els[0].line_end == 3  # nosec B101

        c_file = tmp_path / "node.c"
        c_file.write_text("struct Node *create_node(int v) {\n  return 0;\n}\n", encoding="utf-8")
        c_els = sa.analyze(str(c_file), "c")
        sa.enrich(c_els, "c", str(c_file))
        assert any(e.element_type == ElementType.FUNCTION and e.name == "create_node" for e in c_els)  # nosec B101
        assert not any(e.element_type == ElementType.STRUCT for e in c_els)  # nosec B101

    def test_srs_renumber_preserve_prefixes_cli_flags(self, tmp_path: Path) -> None:
        proj = _make_sample_srs_project(tmp_path)
        args_pos = cli.parse_args(
            [
                f"--prj-base={proj}",
                "srs-renumber",
                "--apply",
                "--update-code",
                "--preserve-prefixes",
                "--json",
            ]
        )
        assert args_pos.preserve_prefixes is True  # nosec B101
        args_neg = cli.parse_args(
            [f"--prj-base={proj}", "srs-renumber", "--no-preserve-prefixes", "--json"]
        )
        assert args_neg.preserve_prefixes is False  # nosec B101
        args_default = cli.parse_args([f"--prj-base={proj}", "srs-renumber", "--json"])
        assert args_default.preserve_prefixes is True  # nosec B101

    def test_bundled_prompts_install_and_check_clean(self, tmp_path: Path, monkeypatch: Any) -> None:
        import re

        import yaml

        monkeypatch.setenv("HOME", str(tmp_path))
        monkeypatch.setenv("USEREQ_NO_UPDATE_CHECK", "1")
        assert cli.main(["--enable", "pi", "--enable", "claude", "install"]) == 0  # nosec B101
        assert cli.main(["check"]) == 0  # nosec B101
        prompts_dir = cli.RESOURCE_ROOT / "prompts"
        expected_stems = sorted(p.stem for p in prompts_dir.glob("*.md"))
        assert len(expected_stems) == 17  # nosec B101
        cli_ver = cli.load_package_version()
        for stem in expected_stems:
            skill_file = tmp_path / ".pi" / "agent" / "skills" / f"req-{stem}" / "SKILL.md"
            text = skill_file.read_text(encoding="utf-8")
            assert not re.search(r"%%[A-Z0-9_]+%%", text), f"Unresolved token in {stem}"  # nosec B101
            assert "templates//" not in text, f"Double slash in {stem}"  # nosec B101
            fm_raw, _ = cli.extract_frontmatter(text)
            parsed = yaml.safe_load(fm_raw)
            assert parsed["name"] == f"req-{stem}"  # nosec B101
            assert ".usereq.conf" in parsed["description"]  # nosec B101
            assert len(parsed["description"]) <= 1024  # nosec B101
            assert cli.read_skill_version_pair(fm_raw)[1] == cli_ver  # nosec B101

    def test_multi_segment_ids_supported_across_srs_tools_and_markdown(self, tmp_path: Path) -> None:
        """! @brief Verify multi-segment IDs (e.g. ANZ-CTX-001) in lint, trace, impact, renumber, and trace-index.
        @satisfies SRS-805, SRS-806, SRS-807, SRS-808, SRS-813
        """
        proj = tmp_path / "compound-ids"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        (proj / "usereq" / "docs" / "REQUIREMENTS.md").write_text(
            "# Compound IDs\n\n"
            "## 1. Prompts\n"
            "- **ANZ-CTX-005**: MUST reference ANZ-STP-002 cleanly.\n"
            "- **ANZ-STP-002**: MUST ban `shall` and \"shall\" without false positives.\n",
            encoding="utf-8",
        )
        (proj / "src" / "mod.py").write_text(
            'def check() -> None:\n    """!\n    @brief Check.\n    @satisfies ANZ-CTX-005, ANZ-STP-002\n    """\n    return None\n',
            encoding="utf-8",
        )
        (proj / "tests" / "test_mod.py").write_text(
            'def test_check() -> None:\n    """! @brief Test. @satisfies ANZ-CTX-005 """\n    assert True\n',
            encoding="utf-8",
        )
        _init_git_repo(proj)

        lint = lint_srs_document(proj / "usereq" / "docs" / "REQUIREMENTS.md")
        assert lint["ok"] is True  # nosec B101
        assert lint["stats"]["total_requirements"] == 2  # nosec B101
        assert lint["stats"]["prefixes"] == ["ANZ-CTX", "ANZ-STP"]  # nosec B101

        trace = build_traceability_matrix(proj, "usereq/docs", ["src"], "tests")
        assert trace["stats"]["active_requirements"] == 2  # nosec B101
        assert trace["stats"]["covered_in_src"] == 2  # nosec B101
        assert trace["dangling_satisfies"] == []  # nosec B101

        impact = compute_impact(proj, "usereq/docs", ["src"], "tests", ["ANZ-CTX-005"])
        assert impact["unknown_ids"] == []  # nosec B101
        assert impact["impacted_src_files"] == ["src/mod.py"]  # nosec B101

        md = generate_markdown([str(proj / "src" / "mod.py")], output_base=proj, include_traceability_index=True)
        assert "**ANZ-CTX-005**" in md  # nosec B101
        assert "**ANZ-STP-002**" in md  # nosec B101

        renum = renumber_srs(proj, "usereq/docs", ["src"], "tests", apply=True, update_code=True, preserve_prefixes=True)
        assert renum["mapping"] == {"ANZ-CTX-005": "ANZ-CTX-001", "ANZ-STP-002": "ANZ-STP-001"}  # nosec B101
        srs_after = (proj / "usereq" / "docs" / "REQUIREMENTS.md").read_text(encoding="utf-8")
        assert "- **ANZ-CTX-001**: MUST reference ANZ-STP-001 cleanly." in srs_after  # nosec B101
        code_after = (proj / "src" / "mod.py").read_text(encoding="utf-8")
        assert "@satisfies ANZ-CTX-001, ANZ-STP-001" in code_after  # nosec B101

    def test_srs_lint_ignores_backticked_or_quoted_shall_but_flags_real_shall(self, tmp_path: Path) -> None:
        """! @brief Verify SRS_BANNED_SHALL ignores literal mentions in backticks or quotes.
        @satisfies SRS-805
        """
        srs = tmp_path / "REQUIREMENTS.md"
        srs.write_text(
            "# Rules\n\n"
            "## 1. Core\n"
            "- **REQ-001**: MUST forbid `shall`, \"shall\", and 'shall' in requirements.\n"
            "- **REQ-002**: MUST flag real shall usage.\n",
            encoding="utf-8",
        )
        report = lint_srs_document(srs)
        shall_errors = [e for e in report["errors"] if e["code"] == "SRS_BANNED_SHALL"]
        assert [e["id"] for e in shall_errors] == ["REQ-002"]  # nosec B101

    def test_static_check_changed_emits_no_source_directive_on_docs_only_repo(
        self, tmp_path: Path, capsys: Any
    ) -> None:
        """! @brief Verify static-check --changed emits NO_SOURCE_CODE_DETECTED when project has zero source files.
        @satisfies SRS-614, SRS-812
        """
        proj = tmp_path / "docs-only"
        (proj / "src").mkdir(parents=True)
        (proj / "src" / "README.md").write_text("# Docs only\n", encoding="utf-8")
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        _init_git_repo(proj)
        with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
            rc = cli.main(["--prj-base", str(proj), "static-check", "--changed"])
        assert rc == 0  # nosec B101
        out = capsys.readouterr().out
        assert "NO_SOURCE_CODE_DETECTED" in out  # nosec B101

    def test_static_check_changed_passes_fixture_excludes_to_crate_dispatch(self, tmp_path: Path) -> None:
        """! @brief Verify static-check --changed forwards existing fixture roots to crate-level checkers.
        @satisfies SRS-792, SRS-812
        """
        proj = tmp_path / "rust-proj"
        (proj / "src").mkdir(parents=True)
        (proj / "tests" / "fixtures").mkdir(parents=True)
        rs_file = proj / "src" / "lib.rs"
        rs_file.write_text("pub fn ok() {}\n", encoding="utf-8")
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        _init_git_repo(proj)
        rs_file.write_text("pub fn ok() -> i32 { 1 }\n", encoding="utf-8")
        with (
            patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
            patch("usereq.static_check.is_static_check_entry_available", return_value=True),
            patch("usereq.static_check.dispatch_static_check_for_crate", return_value=0) as mock_crate,
        ):
            rc = cli.main(["--prj-base", str(proj), "static-check", "--changed"])
        assert rc == 0  # nosec B101
        assert mock_crate.called  # nosec B101
        assert mock_crate.call_args.kwargs.get("exclude_dirs") == ["tests/fixtures"]  # nosec B101

    def test_build_parser_help_lists_all_deterministic_srs_subcommands(self) -> None:
        """! @brief Verify top-level usage and help include all 7 deterministic SRS subcommands.
        @satisfies SRS-803, SRS-804, SRS-805, SRS-806, SRS-807, SRS-808
        """
        help_text = cli.build_parser().format_help()
        for subcmd in ("context", "init", "srs-lint", "trace", "srs-diff", "impact", "srs-renumber"):
            assert subcmd in help_text  # nosec B101

    def test_srs_lint_strips_inline_code_for_status_and_rfc2119(self, tmp_path: Path) -> None:
        """! @brief Verify inline code spans do not trigger tombstone status or satisfy RFC 2119.
        @satisfies SRS-805, SRS-806
        """
        srs = tmp_path / "REQUIREMENTS.md"
        srs.write_text(
            "# Rules\n\n"
            "## 1. Core\n"
            "- **REQ-158**: MUST document `[REMOVED]` and `[DEPRECATED]` lifecycle tags.\n"
            "- **REQ-159**: Mentions `MUST` only inside backticks without a real keyword.\n",
            encoding="utf-8",
        )
        report = lint_srs_document(srs)
        assert report["stats"]["active_requirements"] == 2  # nosec B101
        assert report["stats"]["deprecated_or_removed"] == 0  # nosec B101
        rfc_errors = [e for e in report["errors"] if e["code"] == "SRS_MISSING_RFC2119"]
        assert [e["id"] for e in rfc_errors] == ["REQ-159"]  # nosec B101

    def test_srs_lint_flags_all_requirements_template_placeholders(self, tmp_path: Path) -> None:
        """! @brief Verify all 16 Requirements_Template.md placeholders and {{...}} are flagged while backticked `<path>` passes.
        @satisfies SRS-805
        """
        tpl_path = cli.templates_dir() / "Requirements_Template.md"
        tpl_report = lint_srs_document(tpl_path)
        placeholder_errors = [
            e for e in tpl_report["errors"] if e["code"] == "SRS_UNFILLED_PLACEHOLDER"
        ]
        assert len(placeholder_errors) == 16  # nosec B101

        custom = tmp_path / "REQUIREMENTS.md"
        custom.write_text(
            "# Demo\n\n"
            "## 1. Core\n"
            "- **REQ-001**: MUST accept `--prj-base <path>` in backticks cleanly.\n"
            "- **REQ-002**: MUST replace {{project name}} before release.\n",
            encoding="utf-8",
        )
        custom_report = lint_srs_document(custom)
        custom_placeholders = [
            e["id"] for e in custom_report["errors"] if e["code"] == "SRS_UNFILLED_PLACEHOLDER"
        ]
        assert custom_placeholders == ["REQ-002"]  # nosec B101

    def test_trace_and_generate_markdown_ignore_string_literals_and_flag_unknown_prefixes(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify comment/docstring-only `@satisfies` extraction, PEP-258 docstrings, whole-ID boundaries, and unknown-prefix orphans.
        @satisfies SRS-806, SRS-813
        """
        proj = tmp_path / "trace-clean"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        (proj / "usereq" / "docs" / "REQUIREMENTS.md").write_text(
            "# Trace Test\n\n"
            "## 1. Core\n"
            "- **REQ-001**: MUST provide primary behavior.\n"
            "- **REQ-002**: MUST provide secondary behavior.\n"
            "- **REQ-003**: MUST provide Rust behavior.\n",
            encoding="utf-8",
        )
        (proj / "src" / "mod.py").write_text(
            'CONST_VAL: str = "x"\n'
            '"""! @brief Constant. @satisfies REQ-001 """\n\n'
            "def real_fn() -> str:\n"
            '    """! @brief Real fn. @satisfies REQ-002, XYZ-043 """\n'
            '    sample = """\n'
            "    @satisfies REQ-777\n"
            '    """\n'
            "    return sample\n",
            encoding="utf-8",
        )
        (proj / "src" / "lib.rs").write_text(
            'pub const FAKE: &str = "// @satisfies REQ-888";\n'
            "/// @brief Rust fn.\n"
            "/// @satisfies REQ-003\n"
            "pub fn run() {}\n",
            encoding="utf-8",
        )
        (proj / "tests" / "test_mod.py").write_text(
            "def test_parser() -> None:\n"
            '    """! @brief No real satisfies here. """\n'
            '    comment = """\n'
            "    @satisfies REQ-001\n"
            "    @satisfies BAD-999\n"
            '    """\n'
            "    assert comment\n",
            encoding="utf-8",
        )
        _init_git_repo(proj)

        trace = build_traceability_matrix(proj, "usereq/docs", ["src"], "tests")
        assert trace["stats"]["covered_in_src"] == 3  # nosec B101
        assert trace["stats"]["covered_in_tests"] == 0  # nosec B101
        assert [d["id"] for d in trace["dangling_satisfies"]] == ["XYZ-043"]  # nosec B101

        md = generate_markdown(
            [str(proj / "src" / "mod.py"), str(proj / "src" / "lib.rs"), str(proj / "tests" / "test_mod.py")],
            output_base=proj,
            detail="compact",
            include_traceability_index=True,
        )
        assert "REQ-777" not in md  # nosec B101
        assert "REQ-888" not in md  # nosec B101
        assert "BAD-999" not in md  # nosec B101
        assert "**REQ-001**" in md  # nosec B101
        assert "**REQ-002**" in md  # nosec B101
        assert "**REQ-003**" in md  # nosec B101

    def test_srs_diff_rejects_nonexistent_base_ref_and_tracks_removed_symbols(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify srs-diff rejects invalid base_ref and maps removed IDs to dangling code/test symbols.
        @satisfies SRS-807
        """
        proj = _make_sample_srs_project(tmp_path)
        with pytest.raises(ValueError, match="base ref|git"):
            diff_srs_against_git(
                proj, "custom-docs", ["app"], "spec", base_ref="nonexistent-ref-xyz"
            )

        # Remove REQ-010 (which is referenced by both app/calc.py and spec/test_calc.py)
        (proj / "custom-docs" / "REQUIREMENTS.md").write_text(
            "# Sample Requirements\n\n"
            "## 1. Functions\n"
            "- **REQ-002**: MUST validate inputs.\n"
            "- **REQ-040**: MUST return zero for empty input lists.\n",
            encoding="utf-8",
        )
        diff = diff_srs_against_git(proj, "custom-docs", ["app"], "spec", base_ref="HEAD")
        assert "REQ-010" in diff["removed"]  # nosec B101
        assert "app/calc.py" in diff["impacted_src_files"]  # nosec B101
        assert "spec/test_calc.py" in diff["impacted_test_files"]  # nosec B101
        removed_entry = next(c for c in diff["changes"] if c["id"] == "REQ-010")
        assert any("app/calc.py" in s for s in removed_entry["src_symbols"])  # nosec B101
        assert any("spec/test_calc.py" in s for s in removed_entry["test_symbols"])  # nosec B101

    def test_srs_renumber_whole_id_boundaries_fences_comments_and_crlf(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify srs-renumber preserves fences, whole-ID boundaries, string literals, non-satisfies comments, and CRLF.
        @satisfies SRS-808
        """
        proj = tmp_path / "renum-edge"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        srs_path = proj / "usereq" / "docs" / "REQUIREMENTS.md"
        srs_crlf = (
            "# Renum Test\r\n\r\n"
            "## 1. Core\r\n"
            "- **REQ-010**: MUST keep AKA-REQ-010 and REQ-010-EXT untouched.\r\n"
            "- **REQ-002**: MUST reference REQ-010.\r\n\r\n"
            "```markdown\r\n"
            "Example REQ-010 inside backtick fence.\r\n"
            "```\r\n\r\n"
            "~~~\r\n"
            "Example REQ-010 inside tilde fence.\r\n"
            "~~~\r\n"
        )
        with srs_path.open("w", encoding="utf-8", newline="") as fh:
            fh.write(srs_crlf)

        src_path = proj / "src" / "mod.py"
        src_crlf = (
            "def work() -> str:\r\n"
            '    """!\r\n'
            "    @brief Mentions REQ-010 in brief.\r\n"
            "    @satisfies REQ-010,\r\n"
            "        REQ-002, AKA-REQ-010, REQ-010-EXT\r\n"
            "    @return REQ-010 string.\r\n"
            '    """\r\n'
            '    literal = "@satisfies REQ-010"\r\n'
            "    return literal\r\n"
        )
        with src_path.open("w", encoding="utf-8", newline="") as fh:
            fh.write(src_crlf)

        _init_git_repo(proj)
        res = renumber_srs(proj, "usereq/docs", ["src"], "tests", apply=True, update_code=True)
        assert res["mapping"] == {"REQ-010": "REQ-001", "REQ-002": "REQ-002"}  # nosec B101

        with srs_path.open("r", encoding="utf-8", newline="") as fh:
            srs_after = fh.read()
        assert "\r\n" in srs_after and "\r\n" == srs_after.splitlines(keepends=True)[0][-2:]  # nosec B101
        assert "- **REQ-001**: MUST keep AKA-REQ-010 and REQ-010-EXT untouched." in srs_after  # nosec B101
        assert "- **REQ-002**: MUST reference REQ-001." in srs_after  # nosec B101
        assert "Example REQ-010 inside backtick fence." in srs_after  # nosec B101
        assert "Example REQ-010 inside tilde fence." in srs_after  # nosec B101

        with src_path.open("r", encoding="utf-8", newline="") as fh:
            src_after = fh.read()
        assert "\r\n" in src_after  # nosec B101
        assert "@brief Mentions REQ-010 in brief." in src_after  # nosec B101
        assert "@satisfies REQ-001,\r\n        REQ-002, AKA-REQ-010, REQ-010-EXT" in src_after  # nosec B101
        assert "@return REQ-010 string." in src_after  # nosec B101
        assert 'literal = "@satisfies REQ-010"' in src_after  # nosec B101


class TestProjectFilesContainmentAndStrictGitScan:
    """! @brief Unit tests for shared project_files containment and strict Git vs non-Git scanning.
    @satisfies SRS-181, SRS-392, SRS-396, SRS-803, SRS-804, SRS-814
    """

    @pytest.mark.parametrize(
        "bad_path",
        [
            "",
            "   ",
            "/etc/passwd",
            "\\windows\\system32",
            "C:\\secret\\file.py",
            "C:/secret/file.py",
            "../outside",
            "src/../../outside",
            "bad\x00path",
        ],
    )
    def test_resolve_contained_path_rejects_invalid_and_escaping_inputs(
        self, tmp_path: Path, bad_path: str
    ) -> None:
        """! @brief Reject empty, absolute POSIX/Windows, NUL-byte, and '..' traversal paths.
        @satisfies SRS-392
        """
        from usereq.project_files import ProjectScanError, resolve_contained_path

        proj = tmp_path / "proj"
        proj.mkdir()
        with pytest.raises(ProjectScanError):
            resolve_contained_path(proj, bad_path, label="test-path")

    def test_resolve_contained_path_rejects_sibling_prefix_and_symlinks(
        self, tmp_path: Path
    ) -> None:
        """! @brief Reject sibling-prefix external symlink escapes and write-target/ancestor symlinks.
        @satisfies SRS-392
        """
        from usereq.project_files import ProjectScanError, resolve_contained_path

        proj = tmp_path / "proj"
        sibling = tmp_path / "proj_evil"
        proj.mkdir()
        sibling.mkdir()
        (sibling / "secret.txt").write_text("nope\n", encoding="utf-8")

        ext_link = proj / "ext_link"
        ext_link.symlink_to(sibling)
        with pytest.raises(ProjectScanError):
            resolve_contained_path(proj, "ext_link/secret.txt", label="ext-link")

        internal_dir = proj / "real_docs"
        internal_dir.mkdir()
        internal_link = proj / "docs_link"
        internal_link.symlink_to(internal_dir)
        # Read-only internal symlink stays contained, write target rejects symlink
        resolved_ro = resolve_contained_path(
            proj, "docs_link", label="docs-dir", reject_target_symlink=False
        )
        assert resolved_ro == internal_dir.resolve()  # nosec B101
        with pytest.raises(ProjectScanError):
            resolve_contained_path(
                proj, "docs_link", label="docs-dir", reject_target_symlink=True
            )
        with pytest.raises(ProjectScanError):
            resolve_contained_path(
                proj,
                "docs_link/REFERENCES.md",
                label="REFERENCES.md",
                allow_project_root=False,
                reject_target_symlink=True,
            )

    def test_collect_project_files_strict_git_vs_non_git_and_symlink_skip(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """! @brief Fail closed on git ls-files errors inside Git; walk outside Git or without git; skip symlinks.
        @satisfies SRS-181, SRS-392, SRS-814
        """
        from unittest.mock import MagicMock

        from usereq.project_files import ProjectScanError, collect_project_files

        # Non-Git directory: filtered walk works and skips symlinks + excluded build dirs
        nongit = tmp_path / "nongit"
        (nongit / "src").mkdir(parents=True)
        (nongit / "src" / "build").mkdir()
        (nongit / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")
        (nongit / "src" / "build" / "gen.py").write_text("y = 2\n", encoding="utf-8")
        outside = tmp_path / "outside.py"
        outside.write_text("z = 3\n", encoding="utf-8")
        (nongit / "src" / "linked.py").symlink_to(outside)

        found_nongit = collect_project_files(nongit, ["src"])
        assert found_nongit == [(nongit / "src" / "main.py").resolve()]  # nosec B101

        # Git repo: git ls-files works and skips symlinks
        gitproj = tmp_path / "gitproj"
        (gitproj / "src").mkdir(parents=True)
        (gitproj / "src" / "app.py").write_text("a = 1\n", encoding="utf-8")
        (gitproj / "src" / "linked.py").symlink_to(outside)
        _init_git_repo(gitproj)

        found_git = collect_project_files(gitproj, ["src"])
        assert found_git == [(gitproj / "src" / "app.py").resolve()]  # nosec B101

        # Inside Git repo: git ls-files non-zero MUST raise ProjectScanError (no walk fallback)
        real_run = subprocess.run

        def _fail_ls_files(cmd, *args, **kwargs):
            if isinstance(cmd, list) and "ls-files" in cmd:
                res = MagicMock()
                res.returncode = 128
                res.stdout = b""
                res.stderr = b"fatal: simulated ls-files failure"
                return res
            return real_run(cmd, *args, **kwargs)

        monkeypatch.setattr(subprocess, "run", _fail_ls_files)
        with pytest.raises(ProjectScanError, match="git ls-files failed"):
            collect_project_files(gitproj, ["src"])

        # When git binary is unavailable (FileNotFoundError), fall back to walk
        def _missing_git(cmd, *args, **kwargs):
            raise FileNotFoundError("git not found")

        monkeypatch.setattr(subprocess, "run", _missing_git)
        found_no_git = collect_project_files(gitproj, ["src"])
        assert found_no_git == [(gitproj / "src" / "app.py").resolve()]  # nosec B101

    def test_context_and_init_enforce_containment_while_allowing_installed_resources(
        self, tmp_path: Path
    ) -> None:
        """! @brief build_project_context and init_project reject escaping roots while allowing external templates/guidelines.
        @satisfies SRS-392, SRS-396, SRS-803, SRS-804
        """
        from usereq.project_files import ProjectScanError
        from usereq.srs_tools import build_project_context

        proj = tmp_path / "contained-proj"
        proj.mkdir()

        with pytest.raises(ProjectScanError):
            init_project(proj, cli.templates_dir(), docs_dir="../escape")
        with pytest.raises(ProjectScanError):
            init_project(proj, cli.templates_dir(), src_dirs=["/etc"])
        assert not (proj / ".usereq.conf").exists()  # nosec B101

        # Installed templates_dir and guidelines_dir are outside proj and MUST remain valid
        init_res = init_project(proj, cli.templates_dir())
        assert init_res["docs_dir"] == "usereq/docs"  # nosec B101
        ctx = build_project_context(
            proj,
            None,
            {"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"},
            cli.templates_dir(),
            cli.guidelines_dir(),
        )
        assert ctx["templates_dir"] == str(cli.templates_dir())  # nosec B101
        assert ctx["guidelines_dir"] == str(cli.guidelines_dir())  # nosec B101

        with pytest.raises(ProjectScanError):
            build_project_context(
                proj,
                None,
                {"docs-dir": "../outside", "src-dir": ["src"], "tests-dir": "tests"},
                cli.templates_dir(),
                cli.guidelines_dir(),
            )


class TestUC6TablesLintIncludeFileAndTransactionalRollback:
    """! @brief Unit tests for U-C6: parent-attached SRS tables, {{TODO}} & empty-SRS lint, --include-file, and transactional rollback.
    @satisfies SRS-392, SRS-805, SRS-806, SRS-807, SRS-808, SRS-813
    """

    def test_parent_attached_tables_parse_xref_diff_and_lint(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify attached pipe-table parsing, xref extraction (ignoring inline code), word-count isolation, table placeholder lint, and srs-diff detection.
        @satisfies SRS-805, SRS-807, SRS-813
        """
        proj = tmp_path / "table-proj"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        (proj / "src" / "codes.py").write_text(
            'def exit_code() -> int:\n    """! @brief Exit code. @satisfies REQ-001 """\n    return 0\n',
            encoding="utf-8",
        )
        srs_path = proj / "usereq" / "docs" / "REQUIREMENTS.md"
        srs_path.write_text(
            "# Table SRS\n\n"
            "## 1. Exit Codes\n"
            "- **REQ-001**: MUST return documented exit codes.\n\n"
            "| Code | Meaning | Ref |\n"
            "|------|---------|-----|\n"
            "| 0 | Success | REQ-002 |\n"
            "| 1 | Failure | `REQ-999` |\n"
            "\n"
            "- **REQ-002**: MUST emit structured diagnostics.\n",
            encoding="utf-8",
        )
        _init_git_repo(proj)

        doc = parse_srs_text(srs_path.read_text(encoding="utf-8"), path=srs_path)
        req1 = doc.requirements[0]
        assert len(req1.table_lines) == 4  # nosec B101
        assert req1.word_count == 5  # nosec B101
        assert req1.rfc_keyword == "MUST"  # nosec B101
        assert req1.status == "active"  # nosec B101
        # Table xref extracts REQ-002 outside backticks and ignores backticked `REQ-999`
        assert req1.cross_refs == ["REQ-002"]  # nosec B101
        assert "| 0 | Success | REQ-002 |" in req1.full_text  # nosec B101

        # Clean lint (no broken xref for backticked REQ-999)
        clean_lint = lint_srs_document(srs_path)
        assert clean_lint["ok"] is True  # nosec B101

        # Edit a table cell only -> srs-diff MUST surface REQ-001 as modified
        srs_path.write_text(
            "# Table SRS\n\n"
            "## 1. Exit Codes\n"
            "- **REQ-001**: MUST return documented exit codes.\n\n"
            "| Code | Meaning | Ref |\n"
            "|------|---------|-----|\n"
            "| 0 | Clean exit | REQ-002 |\n"
            "| 1 | Failure | `REQ-999` |\n"
            "\n"
            "- **REQ-002**: MUST emit structured diagnostics.\n",
            encoding="utf-8",
        )
        diff = diff_srs_against_git(proj, "usereq/docs", ["src"], "tests", base_ref="HEAD")
        assert diff["modified"] == ["REQ-001"]  # nosec B101
        assert "src/codes.py" in diff["impacted_src_files"]  # nosec B101

        # Unfilled placeholder inside an attached table cell -> SRS_UNFILLED_PLACEHOLDER
        srs_path.write_text(
            "# Table SRS\n\n"
            "## 1. Exit Codes\n"
            "- **REQ-001**: MUST return documented exit codes.\n"
            "| Code | Meaning |\n"
            "|------|---------|\n"
            "| 2 | {{TODO: describe exit 2}} |\n",
            encoding="utf-8",
        )
        bad_lint = lint_srs_document(srs_path)
        ph_errors = [e for e in bad_lint["errors"] if e["code"] == "SRS_UNFILLED_PLACEHOLDER"]
        assert len(ph_errors) == 1  # nosec B101
        assert ph_errors[0]["id"] == "REQ-001"  # nosec B101

    def test_srs_lint_flags_todo_placeholders_empty_srs_and_keeps_unimplemented_active(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify {{TODO:...}} detection outside code/fences/comments, SRS_NO_ACTIVE_REQUIREMENTS on empty/heading-only SRS, and [UNIMPLEMENTED] active status.
        @satisfies SRS-805
        """
        # 1. {{TODO: ...}} in prose is flagged; inline code, fenced block, and HTML comment are ignored
        todo_srs = tmp_path / "TODO_SRS.md"
        todo_srs.write_text(
            "# Todo Test\n\n"
            "## 1. Scope\n"
            "Pending editorial note {{TODO: clarify scope}}.\n"
            "Allowed inline `{{TODO: ignored}}` and <!-- {{TODO: comment}} -->.\n"
            "```markdown\n"
            "{{TODO: fenced}}\n"
            "```\n"
            "- **REQ-001**: [UNIMPLEMENTED] MUST keep unimplemented requirements active.\n",
            encoding="utf-8",
        )
        report = lint_srs_document(todo_srs)
        assert report["stats"]["active_requirements"] == 1  # nosec B101
        assert report["stats"]["deprecated_or_removed"] == 0  # nosec B101
        ph_errors = [e for e in report["errors"] if e["code"] == "SRS_UNFILLED_PLACEHOLDER"]
        assert len(ph_errors) == 1  # nosec B101
        assert ph_errors[0]["line"] == 4  # nosec B101

        # 2. Empty / heading-only SRS emits SRS_NO_ACTIVE_REQUIREMENTS
        empty_srs = tmp_path / "EMPTY_SRS.md"
        empty_srs.write_text("# Empty SRS\n\n## 1. Overview\nJust prose.\n", encoding="utf-8")
        empty_report = lint_srs_document(empty_srs)
        assert empty_report["ok"] is False  # nosec B101
        assert any(
            e["code"] == "SRS_NO_ACTIVE_REQUIREMENTS" for e in empty_report["errors"]
        )  # nosec B101

        # 3. Template yields exact 16 SRS_UNFILLED_PLACEHOLDER errors
        tpl_report = lint_srs_document(cli.templates_dir() / "Requirements_Template.md")
        tpl_ph = [e for e in tpl_report["errors"] if e["code"] == "SRS_UNFILLED_PLACEHOLDER"]
        assert len(tpl_ph) == 16  # nosec B101

    def test_include_file_across_trace_impact_diff_renumber_containment_and_no_sibling_scan(
        self, tmp_path: Path
    ) -> None:
        """! @brief Verify repeatable --include-file across trace/impact/srs-diff/srs-renumber, containment rejection, and no sibling auto-scan.
        @satisfies SRS-392, SRS-806, SRS-807, SRS-808
        """
        proj = tmp_path / "inc-proj"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / "scripts").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        (proj / "usereq" / "docs" / "REQUIREMENTS.md").write_text(
            "# Include Test\n\n"
            "## 1. Core\n"
            "- **REQ-010**: MUST run shell bootstrap script.\n"
            "- **REQ-002**: MUST run Python core.\n"
            "- **REQ-099**: [REMOVED] MUST remain retired.\n",
            encoding="utf-8",
        )
        (proj / "src" / "core.py").write_text(
            'def core() -> int:\n    """! @brief Core. @satisfies REQ-002 """\n    return 1\n',
            encoding="utf-8",
        )
        (proj / "scripts" / "deploy.sh").write_text(
            "#!/usr/bin/env bash\n"
            "# @brief Deploy helper.\n"
            "# @satisfies REQ-010, REQ-099, REQ-777\n"
            "deploy_run() {\n"
            "  echo ok\n"
            "}\n",
            encoding="utf-8",
        )
        # Sibling file MUST NOT be auto-scanned when only scripts/deploy.sh is included
        (proj / "scripts" / "sibling.sh").write_text(
            "#!/usr/bin/env bash\n"
            "# @satisfies REQ-888\n"
            "sibling_run() { echo sibling; }\n",
            encoding="utf-8",
        )
        _init_git_repo(proj)

        # Trace via CLI with --include-file --json
        with (
            patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
            patch("sys.stdout", new_callable=io.StringIO) as out_trace,
        ):
            rc_trace = cli.main(
                [
                    "trace",
                    "--prj-base",
                    str(proj),
                    "--include-file",
                    "scripts/deploy.sh",
                    "--json",
                ]
            )
        assert rc_trace == 0  # nosec B101
        trace_data = json.loads(out_trace.getvalue())
        assert trace_data["included_files"] == ["scripts/deploy.sh"]  # nosec B101
        assert trace_data["stats"]["scanned_included_files"] == 1  # nosec B101
        assert trace_data["stats"]["covered_in_src"] == 2  # nosec B101
        req10_row = next(r for r in trace_data["requirements"] if r["id"] == "REQ-010")
        assert any("scripts/deploy.sh" in s for s in req10_row["included_symbols"])  # nosec B101
        assert [t["id"] for t in trace_data["tombstoned_in_code"]] == ["REQ-099"]  # nosec B101
        dangling_ids = [d["id"] for d in trace_data["dangling_satisfies"]]
        assert "REQ-777" in dangling_ids  # nosec B101
        # Sibling file must not be auto-scanned
        assert "REQ-888" not in dangling_ids  # nosec B101

        # Impact via CLI with --include-file --json
        with (
            patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
            patch("sys.stdout", new_callable=io.StringIO) as out_impact,
        ):
            rc_impact = cli.main(
                [
                    "impact",
                    "REQ-010",
                    "--prj-base",
                    str(proj),
                    "--include-file",
                    "scripts/deploy.sh",
                    "--json",
                ]
            )
        assert rc_impact == 0  # nosec B101
        impact_data = json.loads(out_impact.getvalue())
        assert impact_data["impacted_included_files"] == ["scripts/deploy.sh"]  # nosec B101
        assert any(
            "scripts/deploy.sh" in s for s in impact_data["items"][0]["included_symbols"]
        )  # nosec B101

        # srs-diff via CLI after editing REQ-010
        (proj / "usereq" / "docs" / "REQUIREMENTS.md").write_text(
            "# Include Test\n\n"
            "## 1. Core\n"
            "- **REQ-010**: MUST run hardened shell bootstrap script.\n"
            "- **REQ-002**: MUST run Python core.\n"
            "- **REQ-099**: [REMOVED] MUST remain retired.\n",
            encoding="utf-8",
        )
        with (
            patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
            patch("sys.stdout", new_callable=io.StringIO) as out_diff,
        ):
            rc_diff = cli.main(
                [
                    "srs-diff",
                    "--prj-base",
                    str(proj),
                    "--include-file",
                    "scripts/deploy.sh",
                    "--json",
                ]
            )
        assert rc_diff == 0  # nosec B101
        diff_data = json.loads(out_diff.getvalue())
        assert diff_data["impacted_included_files"] == ["scripts/deploy.sh"]  # nosec B101

        # Containment rejection on all 4 CLI commands
        for cmd_args in (
            ["trace", "--prj-base", str(proj), "--include-file", "../escape.sh"],
            ["impact", "REQ-010", "--prj-base", str(proj), "--include-file", "../escape.sh"],
            ["srs-diff", "--prj-base", str(proj), "--include-file", "../escape.sh"],
            ["srs-renumber", "--prj-base", str(proj), "--include-file", "../escape.sh"],
        ):
            with (
                patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
                patch("sys.stderr", new_callable=io.StringIO),
            ):
                rc_bad = cli.main(cmd_args)
            assert rc_bad != 0  # nosec B101

        # srs-renumber --apply --update-code --include-file updates scripts/deploy.sh distinctly
        with (
            patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}),
            patch("sys.stdout", new_callable=io.StringIO) as out_renum,
        ):
            rc_renum = cli.main(
                [
                    "srs-renumber",
                    "--prj-base",
                    str(proj),
                    "--apply",
                    "--update-code",
                    "--include-file",
                    "scripts/deploy.sh",
                    "--json",
                ]
            )
        assert rc_renum == 0  # nosec B101
        renum_data = json.loads(out_renum.getvalue())
        assert renum_data["updated_included_files"] == ["scripts/deploy.sh"]  # nosec B101
        assert "# @satisfies REQ-001, REQ-003, REQ-777" in (
            proj / "scripts" / "deploy.sh"
        ).read_text(encoding="utf-8")  # nosec B101
        # Sibling remained completely untouched
        assert "REQ-888" in (proj / "scripts" / "sibling.sh").read_text(encoding="utf-8")  # nosec B101

    def test_srs_renumber_transactional_rollback_preserves_bytes_crlf_and_mode(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """! @brief Verify mid-write failure in srs-renumber --apply rolls back all touched files preserving exact bytes, CRLF, and executable mode.
        @satisfies SRS-808
        """
        import stat as stat_mod

        import usereq.srs_tools as srs_tools_mod

        proj = tmp_path / "rb-proj"
        (proj / "usereq" / "docs").mkdir(parents=True)
        (proj / "src").mkdir(parents=True)
        (proj / "tests").mkdir(parents=True)
        (proj / "scripts").mkdir(parents=True)
        (proj / ".usereq.conf").write_text(
            json.dumps({"docs-dir": "usereq/docs", "src-dir": ["src"], "tests-dir": "tests"}) + "\n",
            encoding="utf-8",
        )
        srs_path = proj / "usereq" / "docs" / "REQUIREMENTS.md"
        srs_bytes = (
            b"# Rollback Test\r\n\r\n"
            b"## 1. Core\r\n"
            b"- **REQ-010**: MUST preserve bytes on failure.\r\n"
            b"- **REQ-002**: MUST preserve mode on failure.\r\n"
        )
        srs_path.write_bytes(srs_bytes)

        src_path = proj / "src" / "app.py"
        src_bytes = (
            b"def run() -> None:\r\n"
            b'    """! @brief Run. @satisfies REQ-010 """\r\n'
            b"    return None\r\n"
        )
        src_path.write_bytes(src_bytes)

        script_path = proj / "scripts" / "tool.sh"
        script_bytes = (
            b"#!/usr/bin/env bash\r\n"
            b"# @satisfies REQ-010\r\n"
            b"echo ok\r\n"
        )
        script_path.write_bytes(script_bytes)
        os.chmod(script_path, 0o700)
        orig_script_mode = stat_mod.S_IMODE(script_path.stat().st_mode)
        orig_srs_mode = stat_mod.S_IMODE(srs_path.stat().st_mode)
        orig_src_mode = stat_mod.S_IMODE(src_path.stat().st_mode)
        _init_git_repo(proj)

        real_writer = srs_tools_mod._write_bytes_with_mode
        write_calls = 0

        def _fail_on_third_write(path: Path, data: bytes, mode: int) -> None:
            nonlocal write_calls
            write_calls += 1
            if write_calls == 3:
                # Simulate partial corrupt write before crashing
                with path.open("wb") as fh:
                    fh.write(b"PARTIAL")
                raise OSError("simulated mid-write disk error")
            real_writer(path, data, mode)

        monkeypatch.setattr(srs_tools_mod, "_write_bytes_with_mode", _fail_on_third_write)

        with pytest.raises(OSError, match="rolled back"):
            renumber_srs(
                proj,
                "usereq/docs",
                ["src"],
                "tests",
                apply=True,
                update_code=True,
                include_files=["scripts/tool.sh"],
            )

        assert write_calls == 3  # nosec B101
        assert srs_path.read_bytes() == srs_bytes  # nosec B101
        assert src_path.read_bytes() == src_bytes  # nosec B101
        assert script_path.read_bytes() == script_bytes  # nosec B101
        assert stat_mod.S_IMODE(srs_path.stat().st_mode) == orig_srs_mode  # nosec B101
        assert stat_mod.S_IMODE(src_path.stat().st_mode) == orig_src_mode  # nosec B101
        assert stat_mod.S_IMODE(script_path.stat().st_mode) == orig_script_mode  # nosec B101
