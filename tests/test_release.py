"""!
@file test_release.py
@brief Deterministic unit and integration tests for GAlias-compatible release management.
@details Covers native stdlib `gitignore(5)` matching, `.usereq.conf` release defaults and
  `.galias.conf` independence, dual-mode `--prj-base`/`--git-base`/`cwd` resolution,
  `ver`, `chver`, `generate_changelog_document`, `parse_release_args`, `pre_release_check`
  and `build_script` hook ordering and fail-closed behavior, full/develop/remote-less
  `release` pipelines, WIP-amend semantics, push failure recovery guidance, and `--resume`.
@satisfies SRS-780, SRS-838, SRS-839, SRS-840, SRS-841, SRS-842, SRS-843, SRS-844,
  SRS-845, SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851
"""

from __future__ import annotations

import json
import os
import stat
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any

import pytest

from usereq import cli, release
from usereq.config_schema import PROJECT_CONFIG_KEYS


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """!
    @brief Execute an isolated git command in `cwd` with deterministic author identity.
    @param cwd {Path} Repository working directory.
    @param args {str} Git arguments.
    @param check {bool} Raise on non-zero exit when True.
    @return {subprocess.CompletedProcess[str]} Completed process object.
    @satisfies SRS-841
    """
    env = dict(os.environ)
    env.update(
        {
            "GIT_AUTHOR_NAME": "Test Author",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test Author",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "USEREQ_NO_UPDATE_CHECK": "1",
        }
    )
    proc = subprocess.run(  # nosec B603, B607
        ["git", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed ({proc.returncode}): {proc.stderr or proc.stdout}"
        )
    return proc


def _init_sample_repo(
    tmp_path: Path,
    *,
    version: str = "0.1.0",
    with_origin: bool = True,
    with_usereq_conf: bool = True,
    extra_conf: dict[str, Any] | None = None,
) -> tuple[Path, Path | None]:
    """!
    @brief Create an isolated git repository with `master`, `develop`, `work` branches and version files.
    @param tmp_path {Path} Ephemeral test directory.
    @param version {str} Initial semantic version written to tracked files.
    @param with_origin {bool} Create a bare `origin` remote and push initial branches when True.
    @param with_usereq_conf {bool} Write `.usereq.conf` when True.
    @param extra_conf {dict[str, Any] | None} Optional extra `.usereq.conf` keys.
    @return {tuple[Path, Path | None]} `(repo_dir, bare_origin_dir)`.
    @satisfies SRS-842, SRS-850
    """
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "master")
    _git(repo, "config", "user.name", "Test Author")
    _git(repo, "config", "user.email", "test@example.com")

    (repo / "README.md").write_text(f"# Sample Project ({version})\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text(
        f'[project]\nname = "sample"\nversion = "{version}"\n', encoding="utf-8"
    )
    pkg = repo / "src" / "sample"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")

    if with_usereq_conf:
        conf_payload: dict[str, Any] = {}
        if extra_conf:
            conf_payload.update(extra_conf)
        (repo / ".usereq.conf").write_text(
            json.dumps(conf_payload, indent=2) + "\n", encoding="utf-8"
        )

    _git(repo, "add", "--all")
    _git(repo, "commit", "-m", "new(core): initial commit")
    _git(repo, "branch", "develop")
    _git(repo, "branch", "work")

    bare: Path | None = None
    if with_origin:
        bare = tmp_path / "origin.git"
        bare.mkdir()
        _git(bare, "init", "--bare")
        _git(repo, "remote", "add", "origin", str(bare))
        _git(repo, "push", "-u", "origin", "master")
        _git(repo, "push", "-u", "origin", "develop")

    _git(repo, "checkout", "work")
    return repo, bare


def _run_cli(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    *,
    cwd: Path | None = None,
) -> tuple[int, str, str]:
    """!
    @brief Execute `cli.main(argv)` with update check disabled and captured stdout/stderr.
    @param monkeypatch {pytest.MonkeyPatch} Pytest monkeypatch fixture.
    @param capsys {pytest.CaptureFixture[str]} Pytest output capture fixture.
    @param argv {list[str]} CLI argument list.
    @param cwd {Path | None} Optional working directory override.
    @return {tuple[int, str, str]} `(exit_code, stdout, stderr)`.
    @satisfies SRS-841, SRS-842
    """
    monkeypatch.setenv("USEREQ_NO_UPDATE_CHECK", "1")
    monkeypatch.setattr(cli, "maybe_notify_newer_version", lambda **_: None)
    if cwd is not None:
        monkeypatch.chdir(cwd)
    rc = cli.main(argv)
    captured = capsys.readouterr()
    return rc, captured.out, captured.err


# ---------------------------------------------------------------------------
# Level 0: Atomic matchers, parsers, and config isolation
# ---------------------------------------------------------------------------


def test_gitignore_matcher_semantics() -> None:
    """!
    @brief Verify native stdlib gitignore(5) normalization, globstars, anchoring, escapes, and directory rules.
    @satisfies SRS-841, SRS-843
    """
    assert release.normalize_version_rule_pattern("./src/**/*.py") == "/src/**/*.py"  # nosec B101
    assert release.normalize_version_rule_pattern("README.md") == "README.md"  # nosec B101
    assert release.split_negation_pattern("!tests/**") == (True, "tests/**")  # nosec B101
    assert release.split_negation_pattern(r"\!important.txt") == (False, r"\!important.txt")  # nosec B101

    assert release.match_gitignore_pattern("/src/**/*.py", "src/pkg/__init__.py")  # nosec B101
    assert release.match_gitignore_pattern("/src/**/*.py", "src/__init__.py")  # nosec B101
    assert not release.match_gitignore_pattern("/src/**/*.py", "other/src/a.py")  # nosec B101
    assert release.match_gitignore_pattern("README.md", "README.md")  # nosec B101
    assert release.match_gitignore_pattern("README.md", "sub/README.md")  # nosec B101
    assert release.match_gitignore_pattern("/README.md", "README.md")  # nosec B101
    assert not release.match_gitignore_pattern("/README.md", "sub/README.md")  # nosec B101
    assert release.match_gitignore_pattern(r"\!note.md", "!note.md")  # nosec B101
    assert release.match_gitignore_pattern("/dist/", "dist/pkg.whl")  # nosec B101
    assert not release.match_gitignore_pattern("/dist/", "dist")  # nosec B101
    assert release.match_gitignore_pattern("v?.txt", "v1.txt")  # nosec B101
    assert not release.match_gitignore_pattern("v?.txt", "v10.txt")  # nosec B101
    assert release.match_gitignore_pattern("file_[!0-9].py", "file_a.py")  # nosec B101
    assert not release.match_gitignore_pattern("file_[!0-9].py", "file_5.py")  # nosec B101


def test_parse_release_args_valid_and_fail_closed() -> None:
    """!
    @brief Verify release CLI operand parsing accepts GAlias forms and rejects removed/invalid flags.
    @satisfies SRS-847, SRS-851
    """
    assert release.parse_release_args(["patch"]) == release.ReleaseOptions(
        level="patch", dev=False, include_patch=False, resume=False
    )  # nosec B101
    assert release.parse_release_args(["minor", "dev", "--include-patch"]) == release.ReleaseOptions(
        level="minor", dev=True, include_patch=True, resume=False
    )  # nosec B101
    assert release.parse_release_args(["major", "--develop"]) == release.ReleaseOptions(
        level="major", dev=True, include_patch=False, resume=False
    )  # nosec B101
    assert release.parse_release_args(["--resume"]) == release.ReleaseOptions(
        level=None, dev=False, include_patch=False, resume=True
    )  # nosec B101
    assert release.parse_release_args(["--dev", "--resume"]) == release.ReleaseOptions(
        level=None, dev=True, include_patch=False, resume=True
    )  # nosec B101
    assert release.parse_release_args(["patch", "develop", "--resume"]) == release.ReleaseOptions(
        level="patch", dev=True, include_patch=False, resume=True
    )  # nosec B101

    for bad_tokens in (
        [],
        ["patch", "minor"],
        ["patch", "--exec", "echo hi"],
        ["patch", "--unknown"],
        ["--resume", "--include-patch"],
        ["--resume", "--resume"],
        ["--dev"],
    ):
        with pytest.raises(release.ReleaseError):
            release.parse_release_args(bad_tokens)


def test_galias_conf_ignored_and_readonly_defaults(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `.galias.conf` is never read and absent `.usereq.conf` resolves defaults strictly in memory.
    @satisfies SRS-780, SRS-838, SRS-839, SRS-841, SRS-842
    """
    repo, _ = _init_sample_repo(tmp_path, version="1.2.3", with_origin=False, with_usereq_conf=False)
    # Write a conflicting/invalid .galias.conf that would fail if ever read
    (repo / ".galias.conf").write_text("{broken json!!!", encoding="utf-8")

    rc, out, err = _run_cli(monkeypatch, capsys, ["ver"], cwd=repo)
    assert rc == 0, err  # nosec B101
    assert out.strip() == "1.2.3"  # nosec B101
    assert not (repo / ".usereq.conf").exists()  # nosec B101

    # Also verify CLI --ver still reports CLI version rather than repo version
    rc_cli_ver, out_cli_ver, _ = _run_cli(monkeypatch, capsys, ["--ver"], cwd=repo)
    assert rc_cli_ver == 0  # nosec B101
    assert "Current Installed" in out_cli_ver  # nosec B101


# ---------------------------------------------------------------------------
# Level 1: ver, chver, negation rules, cleanup exclusions, changelog
# ---------------------------------------------------------------------------


def test_ver_verbose_debug_negation_and_mismatch_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `ver` flags, `!` negation exclusions, cleanup path filtering, and fail-closed errors.
    @satisfies SRS-843, SRS-844
    """
    repo, _ = _init_sample_repo(
        tmp_path,
        version="2.0.0",
        with_origin=False,
        extra_conf={
            "ver_rules": [
                {"pattern": "README.md", "regex": r"\s*\((\d+\.\d+\.\d+)\)\n"},
                {
                    "pattern": "src/**/*.py",
                    "regex": r'__version__\s*=\s*["\']?(\d+\.\d+\.\d+)["\']?',
                },
                {"pattern": "!src/sample/ignored.py"},
                {"pattern": "pyproject.toml", "regex": r'\bversion\s*=\s*"(\d+\.\d+\.\d+)"'},
            ]
        },
    )
    # Negated file and hardcoded cleanup dir carry mismatched versions and must be excluded
    (repo / "src" / "sample" / "ignored.py").write_text('__version__ = "9.9.9"\n', encoding="utf-8")
    (repo / "tmp").mkdir()
    (repo / "tmp" / "ignored.py").write_text('__version__ = "8.8.8"\n', encoding="utf-8")
    _git(repo, "add", "--all")
    _git(repo, "commit", "-m", "misc: add excluded version files")

    rc, out, err = _run_cli(
        monkeypatch,
        capsys,
        ["--prj-base", str(repo), "--git-base", str(repo), "ver", "--debug"],
    )
    assert rc == 0, err  # nosec B101
    assert "Pattern 'src/**/*.py' matched files:" in out  # nosec B101
    assert "Regex match for src/sample/__init__.py: yes." in out  # nosec B101
    assert "ignored.py" not in out  # nosec B101
    assert out.strip().splitlines()[-1] == "2.0.0"  # nosec B101

    # Introduce cross-file version mismatch -> fail closed
    (repo / "pyproject.toml").write_text('[project]\nversion = "2.0.1"\n', encoding="utf-8")
    rc_bad, _, err_bad = _run_cli(
        monkeypatch,
        capsys,
        ["ver", "--prj-base", str(repo), "--git-base", str(repo)],
    )
    assert rc_bad == 1  # nosec B101
    assert "Version mismatch" in err_bad  # nosec B101


def test_chver_upgrade_downgrade_noop_and_invalid_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `chver` upgrade, downgrade, no-op reporting, updated files list, and invalid semver failure.
    @satisfies SRS-845
    """
    repo, _ = _init_sample_repo(tmp_path, version="0.2.0", with_origin=False)

    # No-op
    rc_noop, out_noop, err_noop = _run_cli(
        monkeypatch, capsys, ["chver", "0.2.0", "--prj-base", str(repo), "--git-base", str(repo)]
    )
    assert rc_noop == 0, err_noop  # nosec B101
    assert "The project version is already 0.2.0." in out_noop  # nosec B101

    # Upgrade
    rc_up, out_up, err_up = _run_cli(
        monkeypatch, capsys, ["--prj-base", str(repo), "--git-base", str(repo), "chver", "0.3.0"]
    )
    assert rc_up == 0, err_up  # nosec B101
    assert "Upgrade completed: version is now 0.3.0." in out_up  # nosec B101
    assert "Updated files:" in out_up  # nosec B101
    assert "- README.md" in out_up  # nosec B101
    assert "- src/sample/__init__.py" in out_up  # nosec B101
    assert "- pyproject.toml" in out_up  # nosec B101

    # Downgrade
    rc_down, out_down, err_down = _run_cli(
        monkeypatch, capsys, ["chver", "0.2.5"], cwd=repo
    )
    assert rc_down == 0, err_down  # nosec B101
    assert "Downgrade completed: version is now 0.2.5." in out_down  # nosec B101

    # Invalid semver
    rc_bad, _, err_bad = _run_cli(monkeypatch, capsys, ["chver", "v1.2"], cwd=repo)
    assert rc_bad == 1  # nosec B101
    assert "<major>.<minor>.<patch>" in err_bad  # nosec B101


def test_generate_changelog_document_formatting_and_history(tmp_path: Path) -> None:
    """!
    @brief Verify changelog grouping, `--include-patch`, bullet flattening, trailer filtering, and `# History`.
    @satisfies SRS-846
    """
    repo, _ = _init_sample_repo(tmp_path, version="0.1.0", with_origin=False)
    _git(repo, "remote", "add", "origin", "git@github.com:ExampleOrg/SampleRepo.git")
    _git(repo, "tag", "-a", "-m", "release: Release version 0.1.0", "v0.1.0")

    (repo / "a.txt").write_text("1\n", encoding="utf-8")
    _git(repo, "add", "a.txt")
    _git(
        repo,
        "commit",
        "-m",
        "fix(api)!: fix response parser\n\n- handle empty body\n- preserve status\nCo-authored-by: Bot <bot@example.com>",
    )
    _git(repo, "tag", "-a", "-m", "release: Release version 0.1.1", "v0.1.1")

    doc_minor = release.generate_changelog_document(repo, include_patch=False)
    assert "## [0.1.0](https://github.com/ExampleOrg/SampleRepo/releases/tag/v0.1.0)" in doc_minor  # nosec B101
    assert "0.1.1" not in doc_minor  # nosec B101
    assert "# History" in doc_minor  # nosec B101

    doc_patch = release.generate_changelog_document(repo, include_patch=True)
    assert "## [0.1.1](https://github.com/ExampleOrg/SampleRepo/compare/v0.1.0..v0.1.1)" in doc_patch  # nosec B101
    assert "BREAKING CHANGE: fix response parser *(api)*" in doc_patch  # nosec B101
    assert "  handle empty body; preserve status" in doc_patch  # nosec B101
    assert "Co-authored-by:" not in doc_patch  # nosec B101
    assert "[0.1.1]: https://github.com/ExampleOrg/SampleRepo/compare/v0.1.0..v0.1.1" in doc_patch  # nosec B101


# ---------------------------------------------------------------------------
# Level 2: End-to-end release pipelines, hooks, remote-less, resume
# ---------------------------------------------------------------------------


def test_release_full_hooks_ordering_and_wip_amend(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify full minor release with `pre_release_check` + `build_script` ordering, WIP amend, and pushes.
    @satisfies SRS-846, SRS-848, SRS-849, SRS-850
    """
    hook_log = tmp_path / "hooks.log"
    pre_script = tmp_path / "pre_check.py"
    pre_script.write_text(
        f"from pathlib import Path\nPath({str(hook_log)!r}).open('a').write('pre_release_check\\n')\n",
        encoding="utf-8",
    )
    build_script = tmp_path / "build_step.py"
    build_script.write_text(
        "import subprocess\n"
        "from pathlib import Path\n"
        "tags = subprocess.check_output(['git', 'tag', '--list', 'v0.2.0'], text=True).strip()\n"
        "assert tags == '', f'Temporary tag must be deleted before build_script, got {tags!r}'\n"
        "assert Path('CHANGELOG.md').is_file(), 'CHANGELOG.md must exist before build_script'\n"
        "Path('built.txt').write_text('artifact\\n', encoding='utf-8')\n"
        f"Path({str(hook_log)!r}).open('a').write('build_script\\n')\n",
        encoding="utf-8",
    )

    repo, bare = _init_sample_repo(
        tmp_path,
        version="0.1.0",
        with_origin=True,
        extra_conf={
            "pre_release_check": f"{sys.executable} {pre_script}",
            "build_script": f"{sys.executable} {build_script}",
        },
    )
    assert bare is not None  # nosec B101
    # Create an unmerged WIP commit on work to verify WIP-amend semantics
    (repo / "feature.txt").write_text("wip\n", encoding="utf-8")
    _git(repo, "add", "feature.txt")
    _git(repo, "commit", "-m", "wip: work in progress.")

    rc, out, err = _run_cli(
        monkeypatch,
        capsys,
        ["--prj-base", str(repo), "--git-base", str(repo), "release", "minor"],
    )
    assert rc == 0, err  # nosec B101
    assert "Release 0.2.0 completed successfully." in out  # nosec B101
    assert "Updating the existing WIP commit (--amend)." in out  # nosec B101
    assert hook_log.read_text(encoding="utf-8").splitlines() == [
        "pre_release_check",
        "build_script",
    ]  # nosec B101

    # Verify branch tips, tag, built artifact committed, and remote pushes
    work_sha = _git(repo, "rev-parse", "work").stdout.strip()
    dev_sha = _git(repo, "rev-parse", "develop").stdout.strip()
    master_sha = _git(repo, "rev-parse", "master").stdout.strip()
    tag_sha = _git(repo, "rev-parse", "v0.2.0^{commit}").stdout.strip()
    assert work_sha == dev_sha == master_sha == tag_sha  # nosec B101
    assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == "work"  # nosec B101
    assert _git(bare, "rev-parse", "refs/heads/master").stdout.strip() == master_sha  # nosec B101
    assert _git(bare, "rev-parse", "refs/heads/develop").stdout.strip() == dev_sha  # nosec B101
    assert _git(bare, "rev-parse", "refs/tags/v0.2.0^{commit}").stdout.strip() == master_sha  # nosec B101
    # built.txt was staged and amended into the release commit
    committed_files = _git(repo, "show", "--name-only", "--pretty=format:", master_sha).stdout.splitlines()
    assert "built.txt" in committed_files  # nosec B101
    assert "CHANGELOG.md" in committed_files  # nosec B101


def test_release_dev_scope_and_remoteless_skip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify `--dev` keeps `master` unchanged and remote-less repos skip publication cleanly.
    @satisfies SRS-847, SRS-850
    """
    repo, _ = _init_sample_repo(tmp_path, version="0.1.0", with_origin=False)
    master_before = _git(repo, "rev-parse", "master").stdout.strip()

    rc, out, err = _run_cli(
        monkeypatch,
        capsys,
        ["release", "patch", "--dev"],
        cwd=repo,
    )
    assert rc == 0, err  # nosec B101
    assert "Remote publication skipped" in out  # nosec B101
    assert "Release 0.1.1 completed successfully." in out  # nosec B101
    assert _git(repo, "rev-parse", "master").stdout.strip() == master_before  # nosec B101
    assert _git(repo, "rev-parse", "develop").stdout.strip() == _git(repo, "rev-parse", "work").stdout.strip()  # nosec B101
    assert _git(repo, "rev-parse", "v0.1.1^{commit}").stdout.strip() == _git(repo, "rev-parse", "develop").stdout.strip()  # nosec B101


def test_pre_release_check_failure_aborts_with_zero_mutations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify failing `pre_release_check` runs first and aborts before any version or git mutation.
    @satisfies SRS-848
    """
    fail_script = tmp_path / "fail_pre.py"
    fail_script.write_text("import sys; sys.stderr.write('precheck boom\\n'); sys.exit(3)\n", encoding="utf-8")
    repo, _ = _init_sample_repo(
        tmp_path,
        version="0.1.0",
        with_origin=False,
        extra_conf={"pre_release_check": f"{sys.executable} {fail_script}"},
    )
    head_before = _git(repo, "rev-parse", "HEAD").stdout.strip()

    rc, _, err = _run_cli(monkeypatch, capsys, ["release", "patch"], cwd=repo)
    assert rc != 0  # nosec B101
    assert "run pre-release check script" in err  # nosec B101
    assert _git(repo, "rev-parse", "HEAD").stdout.strip() == head_before  # nosec B101
    assert _git(repo, "status", "--porcelain").stdout.strip() == ""  # nosec B101
    assert _git(repo, "tag", "--list").stdout.strip() == ""  # nosec B101
    assert "0.1.0" in (repo / "pyproject.toml").read_text(encoding="utf-8")  # nosec B101


def test_build_script_failure_aborts_before_amend_merge_tag_push(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify failing `build_script` aborts before commit amend, branch integration, tag, or push.
    @satisfies SRS-849
    """
    fail_build = tmp_path / "fail_build.py"
    fail_build.write_text("import sys; sys.exit(2)\n", encoding="utf-8")
    repo, bare = _init_sample_repo(
        tmp_path,
        version="0.1.0",
        with_origin=True,
        extra_conf={"build_script": f"{sys.executable} {fail_build}"},
    )
    assert bare is not None  # nosec B101
    dev_before = _git(repo, "rev-parse", "develop").stdout.strip()
    master_before = _git(repo, "rev-parse", "master").stdout.strip()

    rc, _, err = _run_cli(monkeypatch, capsys, ["release", "patch"], cwd=repo)
    assert rc != 0  # nosec B101
    assert "run build script" in err  # nosec B101
    assert _git(repo, "rev-parse", "develop").stdout.strip() == dev_before  # nosec B101
    assert _git(repo, "rev-parse", "master").stdout.strip() == master_before  # nosec B101
    assert _git(repo, "tag", "--list", "v0.1.1").stdout.strip() == ""  # nosec B101
    assert _git(bare, "rev-parse", "refs/heads/master").stdout.strip() == master_before  # nosec B101


def test_push_failure_emits_resume_guidance_and_resume_recovers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """!
    @brief Verify push failure preserves local release, prints `cli-usereq release ... --resume`, and `--resume` finishes publication.
    @satisfies SRS-850, SRS-851
    """
    repo, bare = _init_sample_repo(tmp_path, version="0.1.0", with_origin=True)
    assert bare is not None  # nosec B101
    # Install a pre-receive hook on bare origin that rejects pushes once
    hook_path = bare / "hooks" / "pre-receive"
    hook_path.write_text("#!/bin/sh\necho 'rejected by test hook' >&2\nexit 1\n", encoding="utf-8")
    hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR)

    rc_fail, _, err_fail = _run_cli(
        monkeypatch,
        capsys,
        ["--prj-base", str(repo), "--git-base", str(repo), "release", "patch"],
    )
    assert rc_fail != 0  # nosec B101
    assert "Release 0.1.1 is already prepared locally. Push failed." in err_fail  # nosec B101
    assert "cli-usereq release patch --resume" in err_fail  # nosec B101

    # Remove rejecting hook and resume without explicit level (auto-inferred from work tip)
    hook_path.unlink()
    rc_res, out_res, err_res = _run_cli(
        monkeypatch,
        capsys,
        ["--prj-base", str(repo), "--git-base", str(repo), "release", "--resume"],
    )
    assert rc_res == 0, err_res  # nosec B101
    assert "Release 0.1.1 publication completed successfully." in out_res  # nosec B101

    work_sha = _git(repo, "rev-parse", "work").stdout.strip()
    assert _git(bare, "rev-parse", "refs/heads/develop").stdout.strip() == work_sha  # nosec B101
    assert _git(bare, "rev-parse", "refs/heads/master").stdout.strip() == work_sha  # nosec B101
    assert _git(bare, "rev-parse", "refs/tags/v0.1.1^{commit}").stdout.strip() == work_sha  # nosec B101
    assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == "work"  # nosec B101


def test_project_config_keys_order_interoperable_with_pi_usereq() -> None:
    """!
    @brief Verify exact `PROJECT_CONFIG_KEYS` canonical ordering matching `PI-useReq`.
    @satisfies SRS-769, SRS-774, SRS-838
    """
    assert PROJECT_CONFIG_KEYS == (
        "static-check",
        "master",
        "develop",
        "work",
        "ver_rules",
        "build_script",
        "pre_release_check",
    )  # nosec B101
