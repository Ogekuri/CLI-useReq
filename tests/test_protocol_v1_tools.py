"""!
@file test_protocol_v1_tools.py
@brief Unit and integration tests for SRS-815 through SRS-821 protocol v1 CLI tools.
@details Covers structured `static-check --json` and `files-static-check --json` 5-state
  contracts (`PASS`, `FAIL`, `INCOMPLETE`, `EMPTY_SELECTION`, `NO_SOURCE_CODE_DETECTED`),
  fixture-only crate normalization, repeated `cargo` checker disambiguation, unchanged
  text mode, read-only `workflow-state --json` (porcelain buckets, spaces, unborn/detached
  HEAD, Markdown-only repos, multi-project isolation, dirty `content_hash` sensitivity,
  non-Git fail-closed), `context --json` version/protocol metadata with unknown fallback,
  and offline zero-write `catalog-check` positive and negative test cases.
@satisfies SRS-815, SRS-816, SRS-817, SRS-818, SRS-819, SRS-820, SRS-821
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess  # nosec B404
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from usereq import cli
from usereq.catalog_check import (
    CANONICAL_PROMPT_FILES,
    CANONICAL_TEMPLATE_FILES,
    SUPPORTED_CATALOG_PROVIDERS,
    validate_catalog,
)
from usereq.srs_tools import (
    SUPPORTED_WORKFLOW_PROTOCOLS,
    build_project_context,
    load_prompts_version,
)
from usereq.workflow_state import collect_workflow_state

_BUNDLED_RESOURCES = Path(__file__).resolve().parents[1] / "src" / "usereq" / "resources"


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """! @brief Execute one deterministic git command in `cwd`."""
    return subprocess.run(  # nosec B603 B607
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=True,
    )


def _init_git_repo(repo_dir: Path, *, commit: bool = True) -> None:
    """! @brief Initialize a local git repository with optional initial commit."""
    _git(repo_dir, "init", "-b", "main")
    _git(repo_dir, "config", "user.email", "tester@example.com")
    _git(repo_dir, "config", "user.name", "Tester")
    if commit:
        _git(repo_dir, "add", "-A")
        _git(repo_dir, "commit", "-m", "initial")


def _make_executable_script(bin_dir: Path, name: str, body: str) -> Path:
    """! @brief Create an executable POSIX shell script under `bin_dir`."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    script = bin_dir / name
    script.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script


def _run_cli_capture(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    *,
    extra_path: Path | None = None,
) -> tuple[int, str, str]:
    """! @brief Run `cli.main(argv)` with update checks disabled and optional PATH override."""
    monkeypatch.setenv("USEREQ_NO_UPDATE_CHECK", "1")
    if extra_path is not None:
        monkeypatch.setenv("PATH", f"{extra_path}{os.pathsep}{os.environ.get('PATH', '')}")
    rc = cli.main(argv)
    captured = capsys.readouterr()
    return rc, captured.out, captured.err


def _copy_bundled_catalog(tmp_path: Path) -> Path:
    """! @brief Copy bundled prompts/ and templates/ into an isolated temporary directory."""
    dest = tmp_path / "catalog"
    shutil.copytree(_BUNDLED_RESOURCES / "prompts", dest / "prompts")
    shutil.copytree(_BUNDLED_RESOURCES / "protocols", dest / "protocols")
    shutil.copytree(_BUNDLED_RESOURCES / "templates", dest / "templates")
    return dest


# ---------------------------------------------------------------------------
# U-N3: Structured static-check / files-static-check --json (SRS-815, SRS-816)
# ---------------------------------------------------------------------------


def test_static_check_json_no_source_code_detected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `static-check --json` emits NO_SOURCE_CODE_DETECTED with exit 0 on docs-only repo.
    @satisfies SRS-815, SRS-816
    """
    proj = tmp_path / "docs-only"
    (proj / "src").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    (proj / "README.md").write_text("# Docs Only\n", encoding="utf-8")
    (proj / ".usereq.conf").write_text(
        "{}\n",
        encoding="utf-8",
    )

    rc, out, _err = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(proj), "static-check", "--json"]
    )
    assert rc == 0  # nosec B101
    payload = json.loads(out)
    assert payload["schema_version"] == 1  # nosec B101
    assert payload["command"] == "static-check"  # nosec B101
    assert payload["status"] == "NO_SOURCE_CODE_DETECTED"  # nosec B101
    assert payload["candidate_file_count"] == 0  # nosec B101
    assert payload["selected_file_count"] == 0  # nosec B101
    assert payload["executed_checker_count"] == 0  # nosec B101
    assert payload["raw_exit_code"] == 0  # nosec B101
    assert payload["effective_exit_code"] == 0  # nosec B101
    assert payload["languages"] == {}  # nosec B101

    # Text mode remains unchanged.
    rc_txt, out_txt, _ = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(proj), "static-check"]
    )
    assert rc_txt == 0  # nosec B101
    assert "NO_SOURCE_CODE_DETECTED" in out_txt  # nosec B101


def test_static_check_json_empty_selection_filters(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify EMPTY_SELECTION (exit 0) for `--lang`, `--changed`, and non-source `files-static-check`.
    @satisfies SRS-815, SRS-816
    """
    proj = tmp_path / "py-proj"
    (proj / "src").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    (proj / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    readme = proj / "README.md"
    readme.write_text("# Readme\n", encoding="utf-8")
    (proj / ".usereq.conf").write_text(
        "{}\n",
        encoding="utf-8",
    )
    _init_git_repo(proj)

    # 1. --lang rust on Python-only repo -> EMPTY_SELECTION (exit 0)
    rc, out, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--lang", "rust", "--json"],
    )
    assert rc == 0  # nosec B101
    data = json.loads(out)
    assert data["status"] == "EMPTY_SELECTION"  # nosec B101
    assert data["candidate_file_count"] == 1  # nosec B101
    assert data["selected_file_count"] == 0  # nosec B101
    assert data["filters"]["lang"] == ["Rust"]  # nosec B101
    assert data["effective_exit_code"] == 0  # nosec B101

    # 2. --changed on clean repo -> EMPTY_SELECTION (exit 0)
    rc2, out2, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--changed", "--json"],
    )
    assert rc2 == 0  # nosec B101
    data2 = json.loads(out2)
    assert data2["status"] == "EMPTY_SELECTION"  # nosec B101
    assert data2["candidate_file_count"] == 1  # nosec B101
    assert data2["selected_file_count"] == 0  # nosec B101
    assert data2["filters"]["changed"] is True  # nosec B101

    # 3. files-static-check on non-source file -> EMPTY_SELECTION (exit 0)
    rc3, out3, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "files-static-check", "--json", str(readme)],
    )
    assert rc3 == 0  # nosec B101
    data3 = json.loads(out3)
    assert data3["command"] == "files-static-check"  # nosec B101
    assert data3["status"] == "EMPTY_SELECTION"  # nosec B101
    assert data3["candidate_file_count"] == 1  # nosec B101
    assert data3["selected_file_count"] == 0  # nosec B101
    assert data3["filters"]["explicit_files"] == [str(readme)]  # nosec B101


def test_static_check_json_pass_fail_incomplete_and_text_unchanged(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify PASS (0), FAIL (1), INCOMPLETE (2), incremental preservation, and unchanged text mode.
    @satisfies SRS-815, SRS-816
    """
    bin_dir = tmp_path / "fake-bin"
    _make_executable_script(bin_dir, "fake-pass", "echo ok-output; exit 0")
    _make_executable_script(bin_dir, "fake-fail", "echo bad-finding >&2; exit 1")

    proj = tmp_path / "app"
    (proj / "src").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    py_file = proj / "src" / "mod.py"
    py_file.write_text("def f() -> int:\n    return 1\n", encoding="utf-8")

    # PASS config
    (proj / ".usereq.conf").write_text(
        json.dumps(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "fake-pass", "params": []}],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    _init_git_repo(proj)

    rc_pass, out_pass, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--json"],
        extra_path=bin_dir,
    )
    assert rc_pass == 0  # nosec B101
    p_pass = json.loads(out_pass)
    assert p_pass["schema_version"] == 1  # nosec B101
    assert p_pass["status"] == "PASS"  # nosec B101
    assert p_pass["candidate_file_count"] == 1  # nosec B101
    assert p_pass["selected_file_count"] == 1  # nosec B101
    assert p_pass["executed_checker_count"] == 1  # nosec B101
    assert p_pass["raw_exit_code"] == 0  # nosec B101
    assert p_pass["effective_exit_code"] == 0  # nosec B101
    assert p_pass["languages"]["Python"]["invocations"][0]["passed"] is True  # nosec B101
    assert p_pass["languages"]["Python"]["invocations"][0]["evidence"] == "ok-output"  # nosec B101

    # Incremental --changed --json preserves outer command, candidate_file_count, filters
    py_file.write_text("def f() -> int:\n    return 2\n", encoding="utf-8")
    rc_chg, out_chg, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--changed", "--json"],
        extra_path=bin_dir,
    )
    assert rc_chg == 0  # nosec B101
    p_chg = json.loads(out_chg)
    assert p_chg["command"] == "static-check"  # nosec B101
    assert p_chg["status"] == "PASS"  # nosec B101
    assert p_chg["candidate_file_count"] == 1  # nosec B101
    assert p_chg["selected_file_count"] == 1  # nosec B101
    assert p_chg["filters"]["changed"] is True  # nosec B101

    # FAIL config
    (proj / ".usereq.conf").write_text(
        json.dumps(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "fake-fail", "params": []}],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    rc_fail, out_fail, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "files-static-check", "--json", str(py_file)],
        extra_path=bin_dir,
    )
    assert rc_fail == 1  # nosec B101
    p_fail = json.loads(out_fail)
    assert p_fail["command"] == "files-static-check"  # nosec B101
    assert p_fail["status"] == "FAIL"  # nosec B101
    assert p_fail["raw_exit_code"] == 1  # nosec B101
    assert p_fail["effective_exit_code"] == 1  # nosec B101
    assert p_fail["languages"]["Python"]["invocations"][0]["passed"] is False  # nosec B101

    # INCOMPLETE: all checkers unavailable -> exit 2 in --json, exit 0 in text mode!
    (proj / ".usereq.conf").write_text(
        json.dumps(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "nonexistent-checker-xyz-999", "params": []}
                        ],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    rc_inc, out_inc, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--json"],
        extra_path=bin_dir,
    )
    assert rc_inc == 2  # nosec B101
    p_inc = json.loads(out_inc)
    assert p_inc["status"] == "INCOMPLETE"  # nosec B101
    assert p_inc["selected_file_count"] == 1  # nosec B101
    assert p_inc["executed_checker_count"] == 0  # nosec B101
    assert p_inc["raw_exit_code"] == 0  # nosec B101
    assert p_inc["effective_exit_code"] == 2  # nosec B101
    assert p_inc["languages"]["Python"]["unavailable_checkers"] == ["nonexistent-checker-xyz-999"]  # nosec B101

    # Text mode keeps exit 0 when checkers are unavailable (SRS-428, SRS-815).
    rc_txt_unavail, out_txt_unavail, err_txt_unavail = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check"],
        extra_path=bin_dir,
    )
    assert rc_txt_unavail == 0  # nosec B101
    assert out_txt_unavail == ""  # nosec B101
    assert "nonexistent-checker-xyz-999" in err_txt_unavail  # nosec B101

    # Multi-language: Python passes, Rust disabled -> INCOMPLETE (exit 2), NEVER PASS!
    (proj / "src" / "lib.rs").write_text("pub fn ok() {}\n", encoding="utf-8")
    (proj / ".usereq.conf").write_text(
        json.dumps(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "fake-pass", "params": []}],
                    },
                    "Rust": {
                        "enabled": "disable",
                        "checkers": [{"module": "Command", "cmd": "cargo", "params": ["clippy"]}],
                    },
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    rc_mix, out_mix, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--json"],
        extra_path=bin_dir,
    )
    assert rc_mix == 2  # nosec B101
    p_mix = json.loads(out_mix)
    assert p_mix["status"] == "INCOMPLETE"  # nosec B101
    assert p_mix["effective_exit_code"] == 2  # nosec B101
    assert p_mix["languages"]["Python"]["executed_checker_count"] == 1  # nosec B101
    assert p_mix["languages"]["Rust"]["executed_checker_count"] == 0  # nosec B101
    assert any("Rust" in reason for reason in p_mix["reasons"])  # nosec B101


def test_static_check_json_crate_fixture_normalization_and_cargo_disambiguation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify fixture-only crate normalization and repeated `cargo` entry disambiguation in JSON.
    @satisfies SRS-815, SRS-816
    """
    bin_dir = tmp_path / "fake-bin"
    _make_executable_script(
        bin_dir,
        "cargo",
        (
            'if [ "$1" = "clippy" ]; then\n'
            '  echo "tests/fixtures/bad.rs:1:1: warning: unused variable"\n'
            "  exit 1\n"
            "fi\n"
            'if [ "$1" = "geiger" ]; then\n'
            '  echo "0 unsafe blocks"\n'
            "  exit 0\n"
            "fi\n"
            "exit 0\n"
        ),
    )

    proj = tmp_path / "rust-proj"
    (proj / "src").mkdir(parents=True)
    (proj / "tests" / "fixtures").mkdir(parents=True)
    (proj / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
    (proj / "tests" / "fixtures" / "bad.rs").write_text("fn f() {}\n", encoding="utf-8")
    (proj / ".usereq.conf").write_text(
        json.dumps(
            {
                "static-check": {
                    "Rust": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "cargo", "params": ["clippy"], "scan-by-crate": True},
                            {"module": "Command", "cmd": "cargo", "params": ["geiger"], "scan-by-crate": True},
                        ],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )

    rc, out, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["--prj-base", str(proj), "static-check", "--json"],
        extra_path=bin_dir,
    )
    assert rc == 0  # nosec B101
    payload = json.loads(out)
    assert payload["status"] == "PASS"  # nosec B101
    assert payload["raw_exit_code"] == 1  # nosec B101
    assert payload["effective_exit_code"] == 0  # nosec B101
    rust_info = payload["languages"]["Rust"]
    assert rust_info["configured_checkers"] == ["cargo clippy", "cargo geiger"]  # nosec B101
    assert rust_info["available_checkers"] == ["cargo clippy", "cargo geiger"]  # nosec B101
    assert rust_info["executed_checker_count"] == 2  # nosec B101
    by_checker = {inv["checker"]: inv for inv in rust_info["invocations"]}
    assert set(by_checker.keys()) == {"cargo clippy", "cargo geiger"}  # nosec B101
    assert by_checker["cargo clippy"]["normalized_fixture_only"] is True  # nosec B101
    assert by_checker["cargo clippy"]["raw_exit_code"] == 1  # nosec B101
    assert by_checker["cargo clippy"]["effective_exit_code"] == 0  # nosec B101
    assert by_checker["cargo clippy"]["passed"] is True  # nosec B101
    assert by_checker["cargo geiger"]["normalized_fixture_only"] is False  # nosec B101
    assert by_checker["cargo geiger"]["raw_exit_code"] == 0  # nosec B101
    assert by_checker["cargo geiger"]["effective_exit_code"] == 0  # nosec B101


# ---------------------------------------------------------------------------
# U-N2 lean: workflow-state --prj-base PRJ_BASE [--json] (SRS-817, SRS-818)
# ---------------------------------------------------------------------------


def test_workflow_state_clean_dirty_rename_spaces_and_content_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify clean/dirty porcelain buckets (including 2-token rename & spaces) and content_hash sensitivity.
    @satisfies SRS-817, SRS-818
    """
    repo = tmp_path / "ws-repo"
    repo.mkdir()
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    (repo / "keep me.md").write_text("alpha\n", encoding="utf-8")
    (repo / "old name.txt").write_text("move-me\n", encoding="utf-8")
    (repo / "delete me.txt").write_text("bye\n", encoding="utf-8")
    (repo / "edit unstaged.txt").write_text("v1\n", encoding="utf-8")
    _init_git_repo(repo)

    rc_clean, out_clean, _ = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(repo), "workflow-state", "--json"]
    )
    assert rc_clean == 0  # nosec B101
    clean = json.loads(out_clean)
    assert clean["schema_version"] == 1  # nosec B101
    assert clean["rel_prj_path"] == "."  # nosec B101
    assert clean["branch"] == "main"  # nosec B101
    assert clean["head_state"] == "branch"  # nosec B101
    assert isinstance(clean["head_commit"], str) and len(clean["head_commit"]) == 40  # nosec B101
    assert clean["is_clean"] is True  # nosec B101
    assert clean["staged"] == []  # nosec B101
    assert clean["unstaged"] == []  # nosec B101
    assert clean["untracked"] == []  # nosec B101
    assert clean["deleted"] == []  # nosec B101
    assert clean["renamed"] == []  # nosec B101
    hash_clean = clean["content_hash"]
    assert len(hash_clean) == 64  # nosec B101

    # Dirty Markdown edit without changing HEAD must change content_hash
    (repo / "README.md").write_text("# Demo modified\n", encoding="utf-8")
    dirty_md = collect_workflow_state(repo)
    assert dirty_md["head_commit"] == clean["head_commit"]  # nosec B101
    assert dirty_md["content_hash"] != hash_clean  # nosec B101
    assert dirty_md["unstaged"] == ["README.md"]  # nosec B101
    assert dirty_md["is_clean"] is False  # nosec B101

    # Restore README.md -> exact same content_hash!
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    assert collect_workflow_state(repo)["content_hash"] == hash_clean  # nosec B101

    # Now exercise staged, unstaged, untracked, deleted, renamed with spaces!
    (repo / "staged file.txt").write_text("staged\n", encoding="utf-8")
    _git(repo, "add", "staged file.txt")
    _git(repo, "mv", "old name.txt", "new name.txt")
    _git(repo, "rm", "delete me.txt")
    (repo / "edit unstaged.txt").write_text("v2\n", encoding="utf-8")
    (repo / "untracked file.md").write_text("new doc\n", encoding="utf-8")

    rc_dirty, out_dirty, _ = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(repo), "workflow-state", "--json"]
    )
    assert rc_dirty == 0  # nosec B101
    dirty = json.loads(out_dirty)
    assert dirty["is_clean"] is False  # nosec B101
    assert "staged file.txt" in dirty["staged"]  # nosec B101
    assert "new name.txt" in dirty["staged"]  # nosec B101
    assert "delete me.txt" in dirty["staged"]  # nosec B101
    assert dirty["unstaged"] == ["edit unstaged.txt"]  # nosec B101
    assert dirty["untracked"] == ["untracked file.md"]  # nosec B101
    assert dirty["deleted"] == ["delete me.txt"]  # nosec B101
    assert dirty["renamed"] == [{"from": "old name.txt", "to": "new name.txt"}]  # nosec B101

    # Text mode returns 0 cleanly
    rc_txt, out_txt, _ = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(repo), "workflow-state"]
    )
    assert rc_txt == 0  # nosec B101
    assert "content_hash:" in out_txt  # nosec B101
    assert "old name.txt -> new name.txt" in out_txt  # nosec B101


def test_workflow_state_unborn_detached_multiproject_and_non_git(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify unborn HEAD, detached HEAD, multi-project isolation, and non-Git fail-closed.
    @satisfies SRS-817, SRS-818
    """
    # 1. Unborn HEAD (fresh git init with 0 commits, Markdown-only)
    unborn = tmp_path / "unborn"
    unborn.mkdir()
    (unborn / "REQUIREMENTS.md").write_text("# Unborn SRS\n", encoding="utf-8")
    _init_git_repo(unborn, commit=False)
    st_unborn = collect_workflow_state(unborn)
    assert st_unborn["head_commit"] is None  # nosec B101
    assert st_unborn["head_state"] == "unborn"  # nosec B101
    assert st_unborn["branch"] == "main"  # nosec B101
    assert st_unborn["untracked"] == ["REQUIREMENTS.md"]  # nosec B101
    assert len(st_unborn["content_hash"]) == 64  # nosec B101

    # 2. Detached HEAD + multi-project subproject isolation
    mono = tmp_path / "monorepo"
    sub_a = mono / "packages" / "alpha"
    sub_b = mono / "packages" / "beta"
    sub_a.mkdir(parents=True)
    sub_b.mkdir(parents=True)
    (sub_a / "doc.md").write_text("alpha\n", encoding="utf-8")
    (sub_b / "doc.md").write_text("beta\n", encoding="utf-8")
    _init_git_repo(mono, commit=True)
    _git(mono, "checkout", "--detach", "HEAD")

    st_a_before = collect_workflow_state(sub_a)
    assert st_a_before["branch"] is None  # nosec B101
    assert st_a_before["head_state"] == "detached"  # nosec B101
    assert isinstance(st_a_before["head_commit"], str)  # nosec B101
    assert st_a_before["rel_prj_path"] == "packages/alpha"  # nosec B101
    assert st_a_before["is_clean"] is True  # nosec B101

    # Mutate sub_b only: sub_a MUST remain clean with identical content_hash!
    (sub_b / "doc.md").write_text("beta-dirty\n", encoding="utf-8")
    (sub_b / "extra.md").write_text("untracked\n", encoding="utf-8")
    st_a_after = collect_workflow_state(sub_a)
    st_b_after = collect_workflow_state(sub_b)
    assert st_a_after["is_clean"] is True  # nosec B101
    assert st_a_after["content_hash"] == st_a_before["content_hash"]  # nosec B101
    assert st_b_after["is_clean"] is False  # nosec B101
    assert st_b_after["rel_prj_path"] == "packages/beta"  # nosec B101
    assert st_b_after["unstaged"] == ["doc.md"]  # nosec B101
    assert st_b_after["untracked"] == ["extra.md"]  # nosec B101

    # 3. Non-Git directory fails closed with exit 1
    non_git = tmp_path / "plain-dir"
    non_git.mkdir()
    rc_ng, _out_ng, err_ng = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(non_git), "workflow-state", "--json"]
    )
    assert rc_ng == 1  # nosec B101
    assert "not inside a Git work tree" in err_ng  # nosec B101


# ---------------------------------------------------------------------------
# U-N1 lean: context --json metadata & catalog-check (SRS-819, SRS-820, SRS-821)
# ---------------------------------------------------------------------------


def test_context_json_version_and_protocol_metadata_with_unknown_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `context --json` adds cli_version, normalized prompts_version, workflow_protocols, and fallback.
    @satisfies SRS-819
    """
    proj = tmp_path / "ctx-proj"
    (proj / "src").mkdir(parents=True)
    (proj / "usereq" / "docs").mkdir(parents=True)
    (proj / ".usereq.conf").write_text(
        "{}\n",
        encoding="utf-8",
    )

    rc, out, _ = _run_cli_capture(
        monkeypatch, capsys, ["--prj-base", str(proj), "context", "--json"]
    )
    assert rc == 0  # nosec B101
    payload = json.loads(out)
    assert payload["cli_version"] == cli.load_package_version()  # nosec B101
    assert payload["prompts_version"] == load_prompts_version()  # nosec B101
    assert not payload["prompts_version"].startswith("v")  # nosec B101
    assert payload["workflow_protocols"] == list(SUPPORTED_WORKFLOW_PROTOCOLS)  # nosec B101
    assert payload["workflow_protocols"] == ["1"]  # nosec B101

    # Direct unit test of load_prompts_version normalization & fallback
    missing_file = tmp_path / "missing-prompts-version.txt"
    assert load_prompts_version(missing_file) == "unknown"  # nosec B101
    empty_file = tmp_path / "empty-prompts-version.txt"
    empty_file.write_text("   \n", encoding="utf-8")
    assert load_prompts_version(empty_file) == "unknown"  # nosec B101
    tagged_file = tmp_path / "tagged-prompts-version.txt"
    tagged_file.write_text("v1.2.3\n", encoding="utf-8")
    assert load_prompts_version(tagged_file) == "1.2.3"  # nosec B101

    # Backward-compatible default call to build_project_context
    with patch("usereq.srs_tools.load_prompts_version", return_value="unknown"):
        direct = build_project_context(
            proj,
            None,
            {},
            _BUNDLED_RESOURCES / "templates",
            _BUNDLED_RESOURCES / "guidelines",
        )
    assert direct["prompts_version"] == "unknown"  # nosec B101
    assert direct["workflow_protocols"] == ["1"]  # nosec B101


def test_catalog_check_bundled_resources_pass_and_manifest_shape(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify bundled resources pass `catalog-check --source ... --tag <bundled> --json` with 23 SHA-256 entries.
    @satisfies SRS-820, SRS-821
    """
    expected_ver = load_prompts_version()
    expected_tag = f"v{expected_ver}"
    rc, out, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        [
            "catalog-check",
            "--source",
            str(_BUNDLED_RESOURCES),
            "--tag",
            expected_tag,
            "--json",
        ],
    )
    assert rc == 0  # nosec B101
    payload = json.loads(out)
    assert payload["schema_version"] == 1  # nosec B101
    assert payload["ok"] is True  # nosec B101
    assert payload["catalog_version"] == expected_ver  # nosec B101
    assert payload["normalized_tag"] == expected_ver  # nosec B101
    assert payload["prompt_count"] == len(CANONICAL_PROMPT_FILES) == 18  # nosec B101
    assert payload["template_count"] == len(CANONICAL_TEMPLATE_FILES) == 4  # nosec B101
    assert payload["protocol_count"] == 1  # nosec B101
    assert payload["providers_checked"] == list(SUPPORTED_CATALOG_PROVIDERS)  # nosec B101
    assert len(payload["providers_checked"]) == 8  # nosec B101
    assert "mistral-vibe" in payload["providers_checked"]  # nosec B101
    assert payload["errors"] == []  # nosec B101
    assert payload["warnings"] == []  # nosec B101
    manifest: dict[str, Any] = payload["manifest"]
    assert "protocols/Execution_Protocol_Common.md" in manifest  # nosec B101
    assert len(manifest) == 23  # nosec B101
    assert list(manifest.keys()) == sorted(manifest.keys())  # nosec B101
    assert all(isinstance(v, str) and len(v) == 64 for v in manifest.values())  # nosec B101

    # Text mode also exits 0
    rc_txt, out_txt, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["catalog-check", "--source", str(_BUNDLED_RESOURCES), "--tag", expected_tag],
    )
    assert rc_txt == 0  # nosec B101
    assert "Status: OK" in out_txt  # nosec B101


def test_catalog_check_negative_cases_and_valid_protocol_field(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify all catalog-check failure conditions plus valid mandatory `metadata.usereq-protocol: "1"`.
    @satisfies SRS-820, SRS-821
    """
    expected_ver = load_prompts_version()
    expected_tag = f"v{expected_ver}"

    # 1. Valid mandatory `metadata.usereq-protocol: "1"` and `name: req-new` passes
    good = _copy_bundled_catalog(tmp_path / "c_good_proto")
    new_md = good / "prompts" / "new.md"
    txt = new_md.read_text(encoding="utf-8")
    if '  usereq-protocol: "1"\n' not in txt:
        txt = txt.replace(
            f'  version: "{expected_ver}"\n',
            f'  version: "{expected_ver}"\n  usereq-protocol: "1"\n',
        )
    if "\nname: req-new\n" not in txt:
        txt = txt.replace("---\n", "---\nname: req-new\n", 1)
    new_md.write_text(txt, encoding="utf-8")
    rep_good = validate_catalog(good, tag=expected_tag)
    assert rep_good["ok"] is True  # nosec B101

    skew = good / "templates" / "Requirements_Template.md"
    skew.write_text(
        skew.read_text(encoding="utf-8").replace(expected_ver, "0.0.0"), encoding="utf-8",
    )
    rep_skew = validate_catalog(good)
    assert not rep_skew["ok"]  # nosec B101
    assert any(e["file"] == "templates/Requirements_Template.md" for e in rep_skew["errors"])  # nosec B101

    # 2. Missing canonical prompt + extra prompt
    c_miss = _copy_bundled_catalog(tmp_path / "c_miss")
    (c_miss / "prompts" / "write.md").unlink()
    (c_miss / "prompts" / "extra.md").write_text("# stray\n", encoding="utf-8")
    rep_miss = validate_catalog(c_miss)
    codes_miss = {e["code"] for e in rep_miss["errors"]}
    assert rep_miss["ok"] is False  # nosec B101
    assert "CATALOG_MISSING_PROMPT" in codes_miss  # nosec B101
    assert "CATALOG_EXTRA_PROMPT" in codes_miss  # nosec B101

    # 3. Symlink in prompts/ or templates/
    c_sym = _copy_bundled_catalog(tmp_path / "c_sym")
    outside = tmp_path / "outside.md"
    outside.write_text("external\n", encoding="utf-8")
    target_tpl = c_sym / "templates" / "Requirements_Template.md"
    target_tpl.unlink()
    target_tpl.symlink_to(outside)
    rep_sym = validate_catalog(c_sym)
    assert rep_sym["ok"] is False  # nosec B101
    assert any(e["code"] == "CATALOG_SYMLINK_FORBIDDEN" for e in rep_sym["errors"])  # nosec B101

    # 4. Bad YAML frontmatter
    c_yaml = _copy_bundled_catalog(tmp_path / "c_yaml")
    (c_yaml / "prompts" / "check.md").write_text(
        "---\ndescription: [unterminated\n---\n\n%%ARGS%%\n", encoding="utf-8"
    )
    rep_yaml = validate_catalog(c_yaml)
    assert rep_yaml["ok"] is False  # nosec B101
    assert any(e["code"] == "CATALOG_INVALID_YAML" for e in rep_yaml["errors"])  # nosec B101

    # 5. Version mismatch + --tag mismatch
    c_ver = _copy_bundled_catalog(tmp_path / "c_ver")
    fix_md = c_ver / "prompts" / "fix.md"
    mismatched_ver = "9.9.9" if expected_ver != "9.9.9" else "9.9.8"
    fix_md.write_text(
        fix_md.read_text(encoding="utf-8").replace(
            f'version: "{expected_ver}"', f'version: "{mismatched_ver}"'
        ),
        encoding="utf-8",
    )
    rep_ver = validate_catalog(c_ver, tag=expected_tag)
    codes_ver = {e["code"] for e in rep_ver["errors"]}
    assert rep_ver["ok"] is False  # nosec B101
    assert "CATALOG_VERSION_MISMATCH" in codes_ver  # nosec B101
    assert "CATALOG_TAG_MISMATCH" in codes_ver  # nosec B101

    # 6. Invalid metadata.usereq-protocol
    c_proto = _copy_bundled_catalog(tmp_path / "c_proto")
    an_md = c_proto / "prompts" / "analyze.md"
    an_txt = an_md.read_text(encoding="utf-8")
    if '  usereq-protocol: "1"\n' in an_txt:
        an_txt = an_txt.replace(
            '  usereq-protocol: "1"\n',
            '  usereq-protocol: "99"\n',
        )
    else:
        an_txt = an_txt.replace(
            f'  version: "{expected_ver}"\n',
            f'  version: "{expected_ver}"\n  usereq-protocol: "99"\n',
        )
    an_md.write_text(an_txt, encoding="utf-8")
    rep_proto = validate_catalog(c_proto)
    assert rep_proto["ok"] is False  # nosec B101
    assert any(e["code"] == "CATALOG_INVALID_PROTOCOL" for e in rep_proto["errors"])  # nosec B101

    # 7. Duplicate %%ARGS%% and missing trailing %%ARGS%%
    c_dup = _copy_bundled_catalog(tmp_path / "c_dup")
    cov_md = c_dup / "prompts" / "cover.md"
    cov_md.write_text(cov_md.read_text(encoding="utf-8") + "\n%%ARGS%%\n", encoding="utf-8")
    rep_dup = validate_catalog(c_dup)
    assert any(e["code"] == "CATALOG_DUPLICATE_ARGS" for e in rep_dup["errors"])  # nosec B101

    c_noargs = _copy_bundled_catalog(tmp_path / "c_noargs")
    ref_md = c_noargs / "prompts" / "references.md"
    ref_md.write_text(ref_md.read_text(encoding="utf-8").replace("%%ARGS%%", ""), encoding="utf-8")
    rep_noargs = validate_catalog(c_noargs)
    assert any(e["code"] == "CATALOG_MISSING_ARGS" for e in rep_noargs["errors"])  # nosec B101

    # 8. Unknown %%TOKEN%% in prompt + %%TOKEN%% in template
    c_tok = _copy_bundled_catalog(tmp_path / "c_tok")
    rd_md = c_tok / "prompts" / "readme.md"
    rd_md.write_text(
        rd_md.read_text(encoding="utf-8").replace(
            "## Steps", "## Steps\nUse %%UNKNOWN_TOKEN%% here"
        ),
        encoding="utf-8",
    )
    tpl_md = c_tok / "templates" / "Requirements_Template.md"
    tpl_md.write_text(
        tpl_md.read_text(encoding="utf-8") + "\n%%TEMPLATE_PATH%%\n", encoding="utf-8"
    )
    rc_tok, out_tok, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["catalog-check", "--source", str(c_tok), "--json"],
    )
    assert rc_tok == 1  # nosec B101
    rep_tok = json.loads(out_tok)
    codes_tok = {e["code"] for e in rep_tok["errors"]}
    assert rep_tok["ok"] is False  # nosec B101
    assert "CATALOG_UNKNOWN_TOKEN" in codes_tok  # nosec B101
    assert "CATALOG_TEMPLATE_INSTALL_TOKEN" in codes_tok  # nosec B101

    # 9. Removed legacy %%CLIUSEREQVERSION%% token in prompt fails with CATALOG_UNKNOWN_TOKEN (exit 1)
    c_legacy_ver = _copy_bundled_catalog(tmp_path / "c_legacy_ver")
    an_legacy = c_legacy_ver / "prompts" / "analyze.md"
    an_legacy.write_text(
        an_legacy.read_text(encoding="utf-8").replace(
            f'compatibility: "cli-usereq {expected_ver}"',
            'compatibility: "cli-usereq %%CLIUSEREQVERSION%%"',
        ),
        encoding="utf-8",
    )
    rc_leg, out_leg, _ = _run_cli_capture(
        monkeypatch,
        capsys,
        ["catalog-check", "--source", str(c_legacy_ver), "--json"],
    )
    assert rc_leg == 1  # nosec B101
    rep_leg = json.loads(out_leg)
    assert rep_leg["ok"] is False  # nosec B101
    assert any(
        e["code"] == "CATALOG_UNKNOWN_TOKEN" and "%%CLIUSEREQVERSION%%" in e["message"]
        for e in rep_leg["errors"]
    )  # nosec B101
