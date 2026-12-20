"""@file test_prompts_update.py
@brief Verify scripts/prompts-update.sh master-only cloning, release resolution, cleanliness gate, catalog-check, rollback, and commit format.
@details Level 1 isolated tests over `scripts/prompts-update.sh` using exclusively
ephemeral synthetic repositories under pytest `tmp_path` (never touching live repository
resources or network). Covers canonical commit message composition (SRS-601, SRS-602),
version comparison gate (SRS-599, SRS-600), `stderr` log isolation (SRS-826), strict
upstream `master` cloning and `releases/latest` JSON parsing with `master`-branch
reachability verification and zero `develop`/HEAD fallbacks (SRS-376, SRS-379),
target-only cleanliness gate preserving unrelated edits (SRS-380), pre-swap
`catalog-check` abort (SRS-826), and transactional `EXIT`-trap rollback restoring all
three targets and git index state on mid-swap or commit failure (SRS-604, SRS-827).
@satisfies SRS-375, SRS-376, SRS-377, SRS-378, SRS-379, SRS-380, SRS-496, SRS-599, SRS-600, SRS-601, SRS-602, SRS-604, SRS-826, SRS-827, SRS-830
"""

import json
import os
import re
import shlex
import shutil
import subprocess  # nosec B404
from pathlib import Path

import pytest

from usereq.archive_check import CANONICAL_PROMPT_FILES, CANONICAL_TEMPLATE_FILES

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPOSITORY_ROOT / "scripts" / "prompts-update.sh"

EXPECTED_COMMIT_SUBJECT = (
    "change(prompts): Update bundled prompts from"
    " ${previous_version} to ${new_version} [useReq]"
)
EXPECTED_VERSION_STATEMENT = (
    "from CLI-Prompts version ${previous_version} to ${new_version}"
)


def _extract_commit_update_body() -> str:
    """@brief Extract the `commit_update` function body from the updater script.
    @details Matches the `commit_update() {` opening line through the first closing
    `}` column through a deterministic non-greedy scan and fails with a diagnostic when
    the definition is absent. O(n) in script length; read-only filesystem access.
    @return {str} Full `commit_update` function body including the git commit
    composition lines.
    @throws {AssertionError} Raised when the function definition cannot be located.
    """
    script_text = SCRIPT_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"^commit_update\(\) \{\n(?P<body>.*?)^\}\n",
        script_text,
        re.DOTALL | re.MULTILINE,
    )
    assert match is not None, (  # nosec B101
        "commit_update function definition not found in scripts/prompts-update.sh"
    )
    return match.group("body")


def test_commit_update_subject_uses_canonical_repository_format():
    """@brief Verify the update commit subject matches the canonical repository format.
    @details Arrange the script text and extract the `commit_update` body; assert the
    exact canonical subject line `change(prompts): Update bundled prompts from
    ${previous_version} to ${new_version} [useReq]` is composed as a `-m` commit
    message argument.
    @return {None} Function return value.
    """
    body = _extract_commit_update_body()
    assert f'-m "{EXPECTED_COMMIT_SUBJECT}"' in body  # nosec B101


def test_commit_update_message_states_previous_and_new_versions():
    """@brief Verify the update commit message states the previous and new versions.
    @details Arrange the script text and extract the `commit_update` body; assert the
    commit message states that the bundled prompts were updated from the previous
    version to the new version including both version-number parameters (SRS-602).
    @return {None} Function return value.
    """
    body = _extract_commit_update_body()
    assert EXPECTED_VERSION_STATEMENT in body  # nosec B101


def _run_should_proceed_update(tmp_path: Path, latest_version: str, stored_version: str) -> int:
    """@brief Execute the extracted `should_proceed_update` function in a temporary shell.
    @details Extracts the `log` helper, the `PROMPTS_VERSION_REL` constant, and the
    `should_proceed_update` function from the tracked script text, composes them into one
    temporary Bash script that invokes the gate with the supplied arguments, and returns
    its exit status. O(n) in script length plus one subprocess; all writes stay under
    tmp_path and no repository or network state is touched.
    @param tmp_path {Path} Pytest-owned disposable filesystem root.
    @param latest_version {str} Resolved upstream release version argument.
    @param stored_version {str} Stored version marker argument.
    @return {int} Exit status: 0 when the update must proceed, 1 when it must abort.
    @throws {AssertionError} Raised when a required script block cannot be located.
    """
    script_text = SCRIPT_PATH.read_text(encoding="utf-8")
    log_match = re.search(r"^log\(\) \{\n.*?^\}\n", script_text, re.DOTALL | re.MULTILINE)
    constant_match = re.search(r"^PROMPTS_VERSION_REL=.*\n", script_text, re.MULTILINE)
    gate_match = re.search(
        r"^should_proceed_update\(\) \{\n.*?^\}\n", script_text, re.DOTALL | re.MULTILINE
    )
    assert log_match is not None, "log function definition not found"  # nosec B101
    assert constant_match is not None, "PROMPTS_VERSION_REL definition not found"  # nosec B101
    assert gate_match is not None, "should_proceed_update definition not found"  # nosec B101
    gate_script = tmp_path / "should-proceed-update.sh"
    gate_script.write_text(
        log_match.group(0)
        + constant_match.group(0)
        + gate_match.group(0)
        + 'should_proceed_update "$1" "$2"\n',
        encoding="utf-8",
    )
    completed = subprocess.run(  # nosec B603 B607
        ["bash", str(gate_script), latest_version, stored_version],
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode


def test_should_proceed_update_aborts_for_equal_or_lower_version(tmp_path):
    """@brief Verify the update gate aborts when the resolved version is not strictly greater.
    @details Arrange extracted gate function executions for an equal tuple, a `v`-prefixed
    equal tuple, and a lower resolved version; assert each aborts with exit status 1 so
    synchronization never runs for lower-than-or-equal comparisons (SRS-599).
    @return {None} Function return value.
    """
    assert _run_should_proceed_update(tmp_path, "1.2.3", "1.2.3") == 1  # nosec B101
    assert _run_should_proceed_update(tmp_path, "v1.2.3", "v1.2.3") == 1  # nosec B101
    assert _run_should_proceed_update(tmp_path, "1.2.2", "1.2.3") == 1  # nosec B101


def test_should_proceed_update_proceeds_for_strictly_greater_or_unknown(tmp_path):
    """@brief Verify the update gate proceeds for a strictly greater or unknown stored version.
    @details Arrange extracted gate function executions for a strictly greater tuple, a
    `v`-prefixed strictly greater tuple, and an `unknown` stored marker; assert each
    proceeds with exit status 0 (SRS-600).
    @return {None} Function return value.
    """
    assert _run_should_proceed_update(tmp_path, "1.2.4", "1.2.3") == 0  # nosec B101
    assert _run_should_proceed_update(tmp_path, "v1.2.4", "v1.2.3") == 0  # nosec B101
    assert _run_should_proceed_update(tmp_path, "1.2.4", "unknown") == 0  # nosec B101


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """@brief Run a git command inside an isolated temporary repository."""
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
    )
    return subprocess.run(  # nosec B603 B607
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


def _create_isolated_target_repo(
    tmp_path: Path, *, include_version_marker: bool = True, stored_version: str = "v0.40.0"
) -> Path:
    """@brief Create an isolated target Git repo with a copy of prompts-update.sh."""
    repo = tmp_path / "target-repo"
    (repo / "scripts").mkdir(parents=True)
    script_copy = repo / "scripts" / "prompts-update.sh"
    shutil.copyfile(SCRIPT_PATH, script_copy)
    script_copy.chmod(0o755)

    res = repo / "src" / "usereq" / "resources"
    (res / "prompts").mkdir(parents=True)
    (res / "templates").mkdir(parents=True)
    (res / "prompts" / "legacy.md").write_text("legacy prompt\n", encoding="utf-8")
    (res / "templates" / "legacy_tpl.md").write_text("legacy template\n", encoding="utf-8")
    if include_version_marker:
        (res / "prompts-version.txt").write_text(f"{stored_version}\n", encoding="utf-8")
    (repo / "README.md").write_text("initial readme\n", encoding="utf-8")

    _git(repo, "init", "--quiet", "-b", "work")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--quiet", "-m", "initial commit")
    return repo


def _create_isolated_upstream_repo(
    tmp_path: Path,
    *,
    tag: str = "v0.41.0",
    valid_catalog: bool = True,
    branch: str = "master",
) -> Path:
    """@brief Create an isolated local Git repo emulating Ogekuri/CLI-Prompts on the requested branch."""
    upstream = tmp_path / "upstream-prompts"
    prompts_dir = upstream / "src" / "prompts"
    templates_dir = upstream / "src" / "templates"
    prompts_dir.mkdir(parents=True)
    templates_dir.mkdir(parents=True)

    ver_plain = tag.lstrip("v")
    prompt_files = CANONICAL_PROMPT_FILES if valid_catalog else CANONICAL_PROMPT_FILES[:-1]
    for fname in prompt_files:
        stem = fname[:-3]
        (prompts_dir / fname).write_text(
            "---\n"
            f'description: "Synthetic prompt {stem}."\n'
            'compatibility: "cli-usereq %%CLIUSEREQVERSION%%"\n'
            "metadata:\n"
            f'  version: "{ver_plain}"\n'
            '  argument-hint: "Request details"\n'
            "---\n"
            f"# Prompt {stem}\n"
            "Template: %%TEMPLATE_PATH%%/Execution_Protocol_Common.md\n"
            "%%ARGS%%\n",
            encoding="utf-8",
        )
    for fname in CANONICAL_TEMPLATE_FILES:
        (templates_dir / fname).write_text(f"# Template {fname}\ncontent\n", encoding="utf-8")

    _git(upstream, "init", "--quiet", "-b", branch)
    _git(upstream, "add", "-A")
    _git(upstream, "commit", "--quiet", "-m", f"release {tag}")
    _git(upstream, "tag", tag)
    return upstream


def _install_fake_curl(
    bin_dir: Path,
    payload: str,
    *,
    exit_code: int = 0,
    args_log: Path | None = None,
    stdin_log: Path | None = None,
) -> Path:
    """@brief Install a deterministic curl stub returning a fixed payload."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    payload_file = bin_dir / "curl-payload.txt"
    payload_file.write_text(payload, encoding="utf-8")
    lines = ["#!/bin/sh"]
    if args_log is not None:
        lines.append(f"printf '%s\\n' \"$@\" > {shlex.quote(str(args_log))}")
    if stdin_log is not None:
        lines.append(f"cat > {shlex.quote(str(stdin_log))}")
    lines.append(f"cat {shlex.quote(str(payload_file))}")
    lines.append(f"exit {exit_code}")
    curl = bin_dir / "curl"
    curl.write_text("\n".join(lines) + "\n", encoding="utf-8")
    curl.chmod(0o755)
    return curl


def _install_fake_gh(
    bin_dir: Path,
    *,
    output_text: str = "",
    exit_code: int = 0,
    stderr_msg: str = "",
    env_log: Path | None = None,
) -> Path:
    """@brief Install a deterministic gh CLI stub for `gh auth token` tests."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    output_file = bin_dir / "gh-output.txt"
    output_file.write_text(output_text, encoding="utf-8")
    lines = ["#!/bin/sh"]
    if env_log is not None:
        lines.append(
            f"printf 'GH_PROMPT_DISABLED=%s\\nARGS=%s\\n' \"${{GH_PROMPT_DISABLED:-}}\" \"$*\" > {shlex.quote(str(env_log))}"
        )
    if stderr_msg:
        lines.append(f"printf '%s\\n' {shlex.quote(stderr_msg)} >&2")
    lines.append('if [ "$1" = "auth" ] && [ "$2" = "token" ]; then')
    lines.append(f"  cat {shlex.quote(str(output_file))}")
    lines.append(f"  exit {exit_code}")
    lines.append("fi")
    lines.append("exit 1")
    gh = bin_dir / "gh"
    gh.write_text("\n".join(lines) + "\n", encoding="utf-8")
    gh.chmod(0o755)
    return gh


def _create_isolated_git_credential_config(
    tmp_path: Path,
    *,
    cred_value: str = "",
    exit_code: int = 0,
    stderr_msg: str = "",
    request_log: Path | None = None,
) -> Path:
    """@brief Create an isolated git config with a non-interactive github.com credential helper."""
    helper = tmp_path / "git-cred-helper.sh"
    lines = ["#!/bin/sh"]
    if request_log is not None:
        lines.append(f"cat > {shlex.quote(str(request_log))}")
    else:
        lines.append("cat >/dev/null")
    if stderr_msg:
        lines.append(f"printf '%s\\n' {shlex.quote(stderr_msg)} >&2")
    if exit_code != 0:
        lines.append(f"exit {exit_code}")
    else:
        lines.append('if [ "$1" = "get" ]; then')
        lines.append("  printf 'protocol=https\\n'")
        lines.append("  printf 'host=github.com\\n'")
        lines.append("  printf 'username=x-access-token\\n'")
        if cred_value:
            lines.append(f"  printf 'password=%s\\n' {shlex.quote(cred_value)}")
        lines.append("fi")
        lines.append("exit 0")
    helper.write_text("\n".join(lines) + "\n", encoding="utf-8")
    helper.chmod(0o755)

    gitconfig = tmp_path / "isolated.gitconfig"
    gitconfig.write_text(
        '[credential "https://github.com"]\n'
        f"    helper = !{shlex.quote(str(helper))}\n",
        encoding="utf-8",
    )
    return gitconfig


def _isolated_env(
    tmp_path: Path,
    bin_dir: Path | None = None,
    *,
    extra_env: dict[str, str] | None = None,
) -> dict[str, str]:
    """@brief Build an isolated environment with repo src on PYTHONPATH and isolated credentials."""
    path_parts: list[str] = []
    if bin_dir is not None:
        path_parts.append(str(bin_dir))
    # Include current venv python/tools and standard PATH so python3+pyyaml are available.
    venv_bin = Path(shutil.which("python3") or "/usr/bin/python3").parent
    path_parts.append(str(venv_bin))
    path_parts.append(os.environ.get("PATH", os.defpath))
    env = dict(os.environ)
    for var in ("GITHUB_TOKEN", "GH_TOKEN"):
        env.pop(var, None)
    env.update(
        {
            "HOME": str(tmp_path),
            "TMPDIR": str(tmp_path),
            "GH_CONFIG_DIR": str(tmp_path / "gh-config"),
            "XDG_CONFIG_HOME": str(tmp_path / "xdg-config"),
            "BASH_ENV": os.devnull,
            "ENV": os.devnull,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "PYTHONPATH": str(REPOSITORY_ROOT / "src"),
            "PATH": os.pathsep.join(path_parts),
        }
    )
    if extra_env:
        env.update(extra_env)
    return env


def test_log_routes_exclusively_to_stderr(tmp_path: Path) -> None:
    """@brief Verify `log()` writes progress messages strictly to stderr, keeping stdout empty.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-826, SRS-830
    """
    proc = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && log 'hello diagnostic'",
        ],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0  # nosec B101
    assert proc.stdout == ""  # nosec B101
    assert "hello diagnostic" in proc.stderr  # nosec B101


@pytest.mark.parametrize(
    ("label", "payload_str"),
    [
        ("non-object-json", json.dumps(["v0.41.0"])),
        ("draft-release", json.dumps({"tag_name": "v0.41.0", "draft": True, "prerelease": False})),
        ("prerelease", json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": True})),
        ("non-canonical-tag", json.dumps({"tag_name": "v0.41.0-rc1", "draft": False, "prerelease": False})),
        ("missing-tag", json.dumps({"draft": False, "prerelease": False})),
        ("tag-absent-in-clone", json.dumps({"tag_name": "v9.9.9", "draft": False, "prerelease": False})),
    ],
)
def test_resolve_release_ref_rejects_disallowed_payloads_with_zero_fallbacks(
    tmp_path: Path, label: str, payload_str: str
) -> None:
    """@brief Verify `resolve_release_ref()` rejects invalid/draft/prerelease/non-canonical/missing/absent tags without fallback.
    @param tmp_path {Path} Pytest disposable root.
    @param label {str} Scenario identifier.
    @param payload_str {str} Fake GitHub `releases/latest` JSON payload.
    @return {None} Function return value.
    @satisfies SRS-376, SRS-379, SRS-830
    """
    del label
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.41.0")
    bin_dir = tmp_path / "bin"
    _install_fake_curl(bin_dir, payload_str)
    proc = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_release_ref {shlex.quote(str(upstream))}",
        ],
        env=_isolated_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0  # nosec B101
    assert "refs/heads/master" not in proc.stdout  # nosec B101
    assert "refs/heads/develop" not in proc.stdout  # nosec B101
    assert "refs/tags/v0.41.0" not in proc.stdout  # nosec B101


def test_prompts_branch_targets_master(tmp_path: Path) -> None:
    """@brief Verify `PROMPTS_BRANCH` in `scripts/prompts-update.sh` is pinned to `master`.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-379, SRS-830
    """
    proc = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && printf '%s\\n' \"${{PROMPTS_BRANCH}}\"",
        ],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr  # nosec B101
    assert proc.stdout.strip() == "master"  # nosec B101


def test_clone_upstream_accepts_master_only_and_rejects_develop_only(tmp_path: Path) -> None:
    """@brief Verify `clone_upstream()` clones a `master`-only repo and rejects a `develop`-only repo.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-379, SRS-830
    """
    master_root = tmp_path / "master-case"
    master_root.mkdir()
    master_upstream = _create_isolated_upstream_repo(master_root, tag="v0.41.0", branch="master")
    master_clone = tmp_path / "clone-master"
    master_driver = (
        f"source {shlex.quote(str(SCRIPT_PATH))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(master_upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(master_upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(master_upstream))}\n"
        f"clone_upstream {shlex.quote(str(master_clone))}\n"
    )
    ok_proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", master_driver],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok_proc.returncode == 0, ok_proc.stderr  # nosec B101
    assert ok_proc.stdout.strip() == str(master_upstream)  # nosec B101
    assert _git(master_clone, "rev-parse", "--verify", "refs/heads/master").returncode == 0  # nosec B101

    develop_root = tmp_path / "develop-case"
    develop_root.mkdir()
    develop_upstream = _create_isolated_upstream_repo(develop_root, tag="v0.41.0", branch="develop")
    develop_clone = tmp_path / "clone-develop"
    develop_driver = (
        f"source {shlex.quote(str(SCRIPT_PATH))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(develop_upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(develop_upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(develop_upstream))}\n"
        f"clone_upstream {shlex.quote(str(develop_clone))}\n"
    )
    fail_proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", develop_driver],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert fail_proc.returncode != 0  # nosec B101
    assert fail_proc.stdout == ""  # nosec B101
    assert "Unable to clone CLI-Prompts" in fail_proc.stderr  # nosec B101


def test_resolve_release_ref_rejects_develop_only_tag_not_reachable_from_master(
    tmp_path: Path,
) -> None:
    """@brief Verify `resolve_release_ref()` rejects a canonical tag committed only on `develop`.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-376, SRS-379, SRS-830
    """
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.40.0", branch="master")
    # Create a diverged develop branch with a newer canonical release tag not on master.
    _git(upstream, "checkout", "--quiet", "-b", "develop")
    (upstream / "src" / "templates" / "develop_only.md").write_text(
        "# Develop only\n", encoding="utf-8"
    )
    _git(upstream, "add", "-A")
    _git(upstream, "commit", "--quiet", "-m", "develop-only release v0.41.0")
    _git(upstream, "tag", "v0.41.0")
    _git(upstream, "checkout", "--quiet", "master")

    clone_dir = tmp_path / "cloned-upstream"
    bin_dir = tmp_path / "bin"
    _install_fake_curl(
        bin_dir, json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False})
    )
    driver = (
        f"source {shlex.quote(str(SCRIPT_PATH))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(upstream))}\n"
        f"clone_upstream {shlex.quote(str(clone_dir))} >/dev/null\n"
        f"resolve_release_ref {shlex.quote(str(clone_dir))}\n"
    )
    proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0  # nosec B101
    assert proc.stdout == ""  # nosec B101
    assert "not reachable from upstream branch 'master'" in proc.stderr  # nosec B101
    assert "refs/heads/master" not in proc.stdout  # nosec B101
    assert "refs/heads/develop" not in proc.stdout  # nosec B101
    assert "refs/tags/v0.41.0" not in proc.stdout  # nosec B101


def test_verify_targets_clean_scopes_strictly_to_three_targets(tmp_path: Path) -> None:
    """@brief Verify dirty target paths abort while unrelated working-tree/index edits are accepted.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-380, SRS-830
    """
    repo = _create_isolated_target_repo(tmp_path)
    script_copy = repo / "scripts" / "prompts-update.sh"

    # Unrelated staged, unstaged, and untracked changes must be accepted.
    (repo / "README.md").write_text("edited readme\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    (repo / "README.md").write_text("edited again\n", encoding="utf-8")
    (repo / "notes.tmp").write_text("untracked\n", encoding="utf-8")

    ok_proc = subprocess.run(  # nosec B603 B607
        ["bash", "-c", f"source {shlex.quote(str(script_copy))} && verify_targets_clean"],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok_proc.returncode == 0, ok_proc.stderr  # nosec B101

    # Dirty file under prompts target must fail.
    (repo / "src" / "usereq" / "resources" / "prompts" / "dirty.md").write_text(
        "dirty\n", encoding="utf-8"
    )
    fail_proc = subprocess.run(  # nosec B603 B607
        ["bash", "-c", f"source {shlex.quote(str(script_copy))} && verify_targets_clean"],
        env=_isolated_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert fail_proc.returncode == 1  # nosec B101
    assert "Target paths are not clean" in fail_proc.stderr  # nosec B101


def test_catalog_check_failure_aborts_before_modifying_targets(tmp_path: Path) -> None:
    """@brief Verify pre-swap catalog-check failure aborts without touching any repository target.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-826, SRS-830
    """
    repo = _create_isolated_target_repo(tmp_path, stored_version="v0.40.0")
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.41.0", valid_catalog=False)
    bin_dir = tmp_path / "bin"
    _install_fake_curl(
        bin_dir, json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False})
    )
    script_copy = repo / "scripts" / "prompts-update.sh"

    driver = (
        f"source {shlex.quote(str(script_copy))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(upstream))}\n"
        "trap cleanup EXIT\n"
        "main\n"
    )
    proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1  # nosec B101
    assert "catalog validation failed" in proc.stderr.lower()  # nosec B101
    # Original targets must be completely untouched.
    assert (repo / "src/usereq/resources/prompts/legacy.md").read_text(encoding="utf-8") == "legacy prompt\n"  # nosec B101
    assert (repo / "src/usereq/resources/prompts-version.txt").read_text(encoding="utf-8") == "v0.40.0\n"  # nosec B101
    assert _git(repo, "status", "--porcelain").stdout == ""  # nosec B101


def test_transactional_rollback_restores_targets_and_index_on_commit_failure(
    tmp_path: Path,
) -> None:
    """@brief Verify EXIT-trap rollback restores exact files, absence, and index state on commit failure.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-380, SRS-604, SRS-827, SRS-830
    """
    repo = _create_isolated_target_repo(tmp_path, include_version_marker=False)
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.41.0", valid_catalog=True)
    bin_dir = tmp_path / "bin"
    _install_fake_curl(
        bin_dir, json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False})
    )
    # Keep an unrelated staged edit to verify rollback never touches unrelated index state.
    (repo / "README.md").write_text("unrelated staged edit\n", encoding="utf-8")
    _git(repo, "add", "README.md")

    # Inject a failing pre-commit hook so commit_update stages the 3 targets and then fails on git commit.
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)

    script_copy = repo / "scripts" / "prompts-update.sh"
    driver = (
        f"source {shlex.quote(str(script_copy))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(upstream))}\n"
        "trap cleanup EXIT\n"
        "main\n"
    )
    proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1  # nosec B101
    assert "Rolling back bundled prompts targets" in proc.stderr  # nosec B101
    # Exact pre-run targets restored (including absence of prompts-version.txt).
    assert (repo / "src/usereq/resources/prompts/legacy.md").read_text(encoding="utf-8") == "legacy prompt\n"  # nosec B101
    assert not (repo / "src/usereq/resources/prompts/analyze.md").exists()  # nosec B101
    assert (repo / "src/usereq/resources/templates/legacy_tpl.md").read_text(encoding="utf-8") == "legacy template\n"  # nosec B101
    assert not (repo / "src/usereq/resources/prompts-version.txt").exists()  # nosec B101
    # Target paths have zero staged/unstaged changes, while unrelated README.md stays staged.
    target_status = _git(
        repo,
        "status",
        "--porcelain",
        "--",
        "src/usereq/resources/prompts",
        "src/usereq/resources/templates",
        "src/usereq/resources/prompts-version.txt",
    ).stdout
    assert target_status == ""  # nosec B101
    readme_status = _git(repo, "status", "--porcelain", "--", "README.md").stdout
    assert readme_status.startswith("M  README.md")  # nosec B101


def test_prompts_update_end_to_end_isolated_repo_succeeds(tmp_path: Path) -> None:
    """@brief Verify full isolated prompts-update run succeeds on `master` with a `master`-reachable tag.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-375, SRS-376, SRS-378, SRS-379, SRS-380, SRS-496, SRS-601, SRS-602, SRS-826, SRS-827, SRS-830
    """
    repo = _create_isolated_target_repo(tmp_path, stored_version="v0.40.0")
    upstream = _create_isolated_upstream_repo(
        tmp_path, tag="v0.41.0", valid_catalog=True, branch="master"
    )
    bin_dir = tmp_path / "bin"
    _install_fake_curl(
        bin_dir, json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False})
    )
    # Keep an unrelated staged edit to verify it is excluded from the prompts commit.
    (repo / "README.md").write_text("keep staged outside prompts commit\n", encoding="utf-8")
    _git(repo, "add", "README.md")

    script_copy = repo / "scripts" / "prompts-update.sh"
    driver = (
        f"source {shlex.quote(str(script_copy))}\n"
        f"PROMPTS_REPO_URL_PRIMARY={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_FALLBACK={shlex.quote(str(upstream))}\n"
        f"PROMPTS_REPO_URL_SSH={shlex.quote(str(upstream))}\n"
        "trap cleanup EXIT\n"
        "main\n"
    )
    proc = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(tmp_path, bin_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr  # nosec B101
    assert "Pre-swap catalog-check passed for tag v0.41.0." in proc.stderr  # nosec B101
    assert "Bundled prompts and document templates updated to v0.41.0." in proc.stderr  # nosec B101
    assert "Pre-swap catalog-check passed" not in proc.stdout  # nosec B101
    assert (repo / "src/usereq/resources/prompts-version.txt").read_text(encoding="utf-8") == "v0.41.0\n"  # nosec B101
    assert not (repo / "src/usereq/resources/prompts/legacy.md").exists()  # nosec B101
    assert sorted(p.name for p in (repo / "src/usereq/resources/prompts").glob("*.md")) == list(CANONICAL_PROMPT_FILES)  # nosec B101
    assert sorted(p.name for p in (repo / "src/usereq/resources/templates").glob("*.md")) == list(CANONICAL_TEMPLATE_FILES)  # nosec B101

    subject = _git(repo, "log", "-1", "--format=%s").stdout.strip()
    assert subject == "change(prompts): Update bundled prompts from v0.40.0 to v0.41.0 [useReq]"  # nosec B101
    committed_files = _git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").stdout.splitlines()
    assert "README.md" not in committed_files  # nosec B101
    assert "src/usereq/resources/prompts-version.txt" in committed_files  # nosec B101
    # Unrelated README.md remains staged.
    assert _git(repo, "status", "--porcelain", "--", "README.md").stdout.startswith("M  README.md")  # nosec B101


def test_resolve_github_token_precedence_and_sanitization(tmp_path: Path) -> None:
    """@brief Verify `resolve_github_token()` precedence (`GITHUB_TOKEN` -> `GH_TOKEN` -> `gh` -> git credential -> empty) and CR/LF sanitization.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-376, SRS-379, SRS-830
    """
    driver = f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_github_token"

    # 1. GITHUB_TOKEN wins over GH_TOKEN, fake gh, and git credential helper; strips trailing CR/LF.
    case1 = tmp_path / "case1"
    case1.mkdir()
    bin1 = case1 / "bin"
    _install_fake_gh(bin1, output_text="gh-cli-token\n", exit_code=0)
    gc1 = _create_isolated_git_credential_config(case1, cred_value="git-cred-token")
    env_github = "tok-from-github-env\r\n"
    env_gh = "tok-from-gh-env"
    env_gh_crlf = "tok-from-gh-env\r\n"
    proc1 = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(
            case1,
            bin1,
            extra_env={
                "GITHUB_TOKEN": env_github,
                "GH_TOKEN": env_gh,
                "GIT_CONFIG_GLOBAL": str(gc1),
            },
        ),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc1.returncode == 0, proc1.stderr  # nosec B101
    assert proc1.stdout == "tok-from-github-env"  # nosec B101
    assert proc1.stderr == ""  # nosec B101

    # 2. GH_TOKEN wins over fake gh and git credential helper when GITHUB_TOKEN is unset.
    proc2 = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(
            case1,
            bin1,
            extra_env={
                "GH_TOKEN": env_gh_crlf,
                "GIT_CONFIG_GLOBAL": str(gc1),
            },
        ),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc2.returncode == 0, proc2.stderr  # nosec B101
    assert proc2.stdout == "tok-from-gh-env"  # nosec B101
    assert proc2.stderr == ""  # nosec B101

    # 3. Authenticated fake gh wins over git credential helper; passes GH_PROMPT_DISABLED=1 and suppresses stderr.
    case3 = tmp_path / "case3"
    case3.mkdir()
    bin3 = case3 / "bin"
    gh_env_log = case3 / "gh-env.log"
    _install_fake_gh(
        bin3,
        output_text="tok-from-gh-cli\r\n",
        exit_code=0,
        stderr_msg="gh diagnostic noise",
        env_log=gh_env_log,
    )
    gc3 = _create_isolated_git_credential_config(case3, cred_value="git-cred-token")
    proc3 = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(case3, bin3, extra_env={"GIT_CONFIG_GLOBAL": str(gc3)}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc3.returncode == 0, proc3.stderr  # nosec B101
    assert proc3.stdout == "tok-from-gh-cli"  # nosec B101
    assert proc3.stderr == ""  # nosec B101
    gh_logged = gh_env_log.read_text(encoding="utf-8")
    assert "GH_PROMPT_DISABLED=1" in gh_logged  # nosec B101
    assert "ARGS=auth token" in gh_logged  # nosec B101

    # 4. Isolated git credential fill is used when gh fails non-zero (must not abort under set -euo pipefail).
    case4 = tmp_path / "case4"
    case4.mkdir()
    bin4 = case4 / "bin"
    _install_fake_gh(bin4, output_text="", exit_code=1, stderr_msg="not logged in")
    cred_req_log = case4 / "cred-req.log"
    gc4 = _create_isolated_git_credential_config(
        case4,
        cred_value="tok-from-git-cred\r",
        exit_code=0,
        stderr_msg="credential helper stderr",
        request_log=cred_req_log,
    )
    proc4 = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(case4, bin4, extra_env={"GIT_CONFIG_GLOBAL": str(gc4)}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc4.returncode == 0, proc4.stderr  # nosec B101
    assert proc4.stdout == "tok-from-git-cred"  # nosec B101
    assert proc4.stderr == ""  # nosec B101
    cred_req = cred_req_log.read_text(encoding="utf-8")
    assert "protocol=https" in cred_req  # nosec B101
    assert "host=github.com" in cred_req  # nosec B101

    # 5. Returns empty string with exit 0 and empty stderr when no credential source succeeds.
    case5 = tmp_path / "case5"
    case5.mkdir()
    bin5 = case5 / "bin"
    _install_fake_gh(bin5, output_text="", exit_code=1, stderr_msg="no gh auth")
    gc5 = _create_isolated_git_credential_config(
        case5, cred_value="", exit_code=1, stderr_msg="no git creds"
    )
    proc5 = subprocess.run(  # nosec B603 B607
        ["bash", "-euo", "pipefail", "-c", driver],
        env=_isolated_env(case5, bin5, extra_env={"GIT_CONFIG_GLOBAL": str(gc5)}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc5.returncode == 0, proc5.stderr  # nosec B101
    assert proc5.stdout == ""  # nosec B101
    assert proc5.stderr == ""  # nosec B101


def test_resolve_release_ref_passes_headers_via_curl_config_stdin_without_argv_leakage(
    tmp_path: Path,
) -> None:
    """@brief Verify `resolve_release_ref()` delivers Bearer and GitHub API headers via `curl -K -` stdin without exposing secrets in argv or stderr.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-376, SRS-379, SRS-830
    """
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.41.0", branch="master")

    # Authenticated via git credential helper with special characters requiring curl config escaping.
    auth_case = tmp_path / "auth-case"
    auth_case.mkdir()
    bin_auth = auth_case / "bin"
    args_log = auth_case / "curl-args.log"
    stdin_log = auth_case / "curl-stdin.log"
    fixture_bearer = 'gho_fixture\\"value123'
    _install_fake_gh(bin_auth, output_text="", exit_code=1)
    _install_fake_curl(
        bin_auth,
        json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False}),
        args_log=args_log,
        stdin_log=stdin_log,
    )
    gc = _create_isolated_git_credential_config(auth_case, cred_value=fixture_bearer)

    proc_auth = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_release_ref {shlex.quote(str(upstream))}",
        ],
        env=_isolated_env(auth_case, bin_auth, extra_env={"GIT_CONFIG_GLOBAL": str(gc)}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_auth.returncode == 0, proc_auth.stderr  # nosec B101
    assert proc_auth.stdout.strip() == "refs/tags/v0.41.0"  # nosec B101
    assert fixture_bearer not in proc_auth.stderr  # nosec B101

    argv_lines = args_log.read_text(encoding="utf-8").splitlines()
    assert "-K" in argv_lines  # nosec B101
    k_idx = argv_lines.index("-K")
    assert argv_lines[k_idx + 1] == "-"  # nosec B101
    assert all(fixture_bearer not in arg for arg in argv_lines)  # nosec B101
    assert all("Authorization" not in arg for arg in argv_lines)  # nosec B101

    stdin_cfg = stdin_log.read_text(encoding="utf-8")
    assert 'header = "Accept: application/vnd.github+json"' in stdin_cfg  # nosec B101
    assert 'header = "X-GitHub-Api-Version: 2022-11-28"' in stdin_cfg  # nosec B101
    expected_escaped = fixture_bearer.replace("\\", "\\\\").replace('"', '\\"')
    assert f'header = "Authorization: Bearer {expected_escaped}"' in stdin_cfg  # nosec B101

    # Unauthenticated request omits Authorization header while sending GitHub API headers.
    unauth_case = tmp_path / "unauth-case"
    unauth_case.mkdir()
    bin_unauth = unauth_case / "bin"
    unauth_stdin_log = unauth_case / "curl-stdin.log"
    _install_fake_gh(bin_unauth, output_text="", exit_code=1)
    _install_fake_curl(
        bin_unauth,
        json.dumps({"tag_name": "v0.41.0", "draft": False, "prerelease": False}),
        stdin_log=unauth_stdin_log,
    )
    proc_unauth = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_release_ref {shlex.quote(str(upstream))}",
        ],
        env=_isolated_env(unauth_case, bin_unauth),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_unauth.returncode == 0, proc_unauth.stderr  # nosec B101
    assert proc_unauth.stdout.strip() == "refs/tags/v0.41.0"  # nosec B101
    unauth_cfg = unauth_stdin_log.read_text(encoding="utf-8")
    assert 'header = "Accept: application/vnd.github+json"' in unauth_cfg  # nosec B101
    assert 'header = "X-GitHub-Api-Version: 2022-11-28"' in unauth_cfg  # nosec B101
    assert "Authorization:" not in unauth_cfg  # nosec B101


def test_resolve_release_ref_fails_closed_on_http_error_with_zero_fallback(
    tmp_path: Path,
) -> None:
    """@brief Verify `resolve_release_ref()` fails closed on curl HTTP error with clear stderr diagnostics and zero fallback or secret leakage.
    @param tmp_path {Path} Pytest disposable root.
    @return {None} Function return value.
    @satisfies SRS-376, SRS-379, SRS-830
    """
    upstream = _create_isolated_upstream_repo(tmp_path, tag="v0.41.0", branch="master")

    # Case A: HTTP failure with no token available mentions authentication requirements.
    no_auth = tmp_path / "http-err-no-auth"
    no_auth.mkdir()
    bin_no_auth = no_auth / "bin"
    _install_fake_gh(bin_no_auth, output_text="", exit_code=1)
    _install_fake_curl(bin_no_auth, "", exit_code=22)

    proc_no_auth = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_release_ref {shlex.quote(str(upstream))}",
        ],
        env=_isolated_env(no_auth, bin_no_auth),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_no_auth.returncode != 0  # nosec B101
    assert proc_no_auth.stdout == ""  # nosec B101
    assert "Unable to fetch latest release metadata" in proc_no_auth.stderr  # nosec B101
    assert "GITHUB_TOKEN" in proc_no_auth.stderr  # nosec B101
    assert "refs/tags/v0.41.0" not in proc_no_auth.stdout  # nosec B101
    assert "refs/heads/master" not in proc_no_auth.stdout  # nosec B101

    # Case B: HTTP failure with a token fails closed and never leaks the token to stderr/stdout.
    with_auth = tmp_path / "http-err-with-auth"
    with_auth.mkdir()
    bin_with_auth = with_auth / "bin"
    _install_fake_curl(bin_with_auth, "", exit_code=22)
    fixture_bearer = "ghp_synthetic_must_not_leak"

    proc_with_auth = subprocess.run(  # nosec B603 B607
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            f"source {shlex.quote(str(SCRIPT_PATH))} && resolve_release_ref {shlex.quote(str(upstream))}",
        ],
        env=_isolated_env(
            with_auth, bin_with_auth, extra_env={"GH_TOKEN": fixture_bearer}
        ),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_with_auth.returncode != 0  # nosec B101
    assert proc_with_auth.stdout == ""  # nosec B101
    assert "Unable to fetch latest release metadata" in proc_with_auth.stderr  # nosec B101
    assert fixture_bearer not in proc_with_auth.stderr  # nosec B101
    assert fixture_bearer not in proc_with_auth.stdout  # nosec B101
