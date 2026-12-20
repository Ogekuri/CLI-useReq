"""@brief Tests for GitHub release workflow trigger, gating, and PyPI publication configuration.
@details Validates the release-pypi.yml workflow: manual dispatch and tag-push triggers,
optional pre-built `dist/` artifact consumption without any build stage, master-independent
attestation and release execution (SRS-432), optional artifact detection (SRS-130, SRS-572),
master-only OIDC trusted publishing to PyPI (SRS-433, SRS-434), Node24-or-later
runtime execution of every JavaScript action (SRS-455, SRS-456, SRS-457), and absence of
transitional Node20 opt-out overrides (SRS-458).
@satisfies SRS-268
@satisfies SRS-431
@satisfies SRS-432
@satisfies SRS-433
@satisfies SRS-434
@satisfies SRS-438
@satisfies SRS-455
@satisfies SRS-456
@satisfies SRS-457
@satisfies SRS-458
@satisfies SRS-459
@satisfies SRS-572
@satisfies SRS-573
"""

from __future__ import annotations

import os
import re
import subprocess  # nosec B404
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "release-pypi.yml"
LEGACY_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "release-uvx.yml"


def _load_workflow() -> dict:
    """@brief Parse the release workflow YAML into a deterministic dictionary.
    @details Reads release-pypi.yml with yaml.safe_load for structural assertions.
    @return {dict} Parsed workflow mapping.
    """

    return yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))


# @brief Minimum action major versions whose runtime is Node24 or later (SRS-455..SRS-457).
# @details Each entry maps an action slug referenced by `uses:` to the first major release
# that executes on the Node24 runtime, verified against the upstream action metadata
# (`runs.using: node24`). Composite `actions/attest-build-provenance` v3 delegates to the
# Node24-runtime `actions/attest` v3 action. Docker-based actions (e.g.
# `pypa/gh-action-pypi-publish`) do not execute on a Node runtime and are excluded.
NODE24_MINIMUM_ACTION_MAJORS: dict[str, int] = {
    "actions/checkout": 5,
    "actions/attest-build-provenance": 3,
    "softprops/action-gh-release": 3,
    "mikepenz/release-changelog-builder-action": 6,
}


def _workflow_uses_references(content: str) -> list[str]:
    """@brief Extract every `uses:` action reference from the workflow text.
    @details Matches YAML `uses:` keys regardless of indentation and strips trailing
    inline comments and surrounding whitespace from each value.
    @param {str} content Raw workflow file text.
    @return {list[str]} Ordered action references such as `actions/checkout@v5`.
    """

    references: list[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped.startswith("uses:"):
            continue
        value = stripped[len("uses:"):].split("#", 1)[0].strip()
        if value:
            references.append(value)
    return references


class TestReleaseWorkflowLocation(unittest.TestCase):
    """SRS-431: workflow file location and legacy file removal."""

    def test_release_workflow_is_defined_at_release_pypi_yml(self) -> None:
        """@brief Assert the release automation lives at release-pypi.yml.
        @details The PyPI trusted publisher is registered for workflow release-pypi.yml.
        @return {None} No return value.
        @satisfies SRS-431
        """

        self.assertTrue(
            WORKFLOW_PATH.is_file(),
            "Release workflow must be defined at .github/workflows/release-pypi.yml",
        )
        self.assertFalse(
            LEGACY_WORKFLOW_PATH.exists(),
            "Legacy .github/workflows/release-uvx.yml must be absent",
        )


class TestReleaseWorkflowTriggers(unittest.TestCase):
    """Validates release workflow trigger declarations (SRS-268)."""

    def test_release_workflow_supports_manual_dispatch(self) -> None:
        """@brief Release workflow must declare workflow_dispatch under on.
        @return {None} No return value.
        @satisfies SRS-268
        """

        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        on_block = re.search(
            r"^on:\n(?P<body>(?:^[ \t].*\n?)*)",
            content,
            flags=re.MULTILINE,
        )
        self.assertIsNotNone(on_block, "Workflow must define an 'on' block")
        assert on_block is not None  # nosec B101
        self.assertIn(
            "workflow_dispatch:",
            on_block.group("body"),
            "Release workflow must allow manual dispatch",
        )
        self.assertRegex(
            on_block.group("body"),
            r"push:\n[ \t]+tags:\n[ \t]+- 'v\[0-9\]\+\.\[0-9\]\+\.\[0-9\]\+'",
            "Release workflow must retain tag push trigger",
        )

    def test_release_workflow_detects_optional_pre_built_distributions(self) -> None:
        """@brief Release job must detect optional pre-built distributions without failing.
        @details The detection step must look for `.tar.gz` and `.whl` files in `dist/`,
        export `has_artifacts`, and never fail when no artifact exists; attestation and
        release assets stay conditional (SRS-130, SRS-432, SRS-572).
        @return {None} No return value.
        @satisfies SRS-130
        @satisfies SRS-432
        @satisfies SRS-572
        @satisfies SRS-573
        """

        workflow = _load_workflow()
        release_job = workflow["jobs"]["release"]
        detect_step = next(
            step
            for step in release_job["steps"]
            if step.get("name") == "Detect pre-built distributions"
        )
        run_body = detect_step["run"]
        self.assertIn("*.tar.gz", run_body)
        self.assertIn("*.whl", run_body)
        self.assertIn("has_artifacts", run_body)
        self.assertNotIn("exit 1", run_body)
        self.assertEqual(
            release_job["outputs"]["has_artifacts"],
            "${{ steps.detect_dist.outputs.has_artifacts }}",
        )
        attest_step = next(
            step
            for step in release_job["steps"]
            if step.get("name") == "Attest build provenance"
        )
        self.assertEqual(
            attest_step["if"],
            "steps.detect_dist.outputs.has_artifacts == 'true'",
        )
        release_step = next(
            step
            for step in release_job["steps"]
            if step.get("name") == "Create GitHub Release and upload assets"
        )
        self.assertFalse(release_step["with"]["fail_on_unmatched_files"])

    def test_release_workflow_never_builds_or_pre_checks(self) -> None:
        """@brief Workflow must source artifacts from dist/ without any build stage.
        @details No build command, build script, pre-release verification script, build
        toolchain setup, or artifact upload/download step may appear (SRS-572).
        @return {None} No return value.
        @satisfies SRS-572
        @satisfies SRS-573
        """

        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        forbidden_fragments = (
            "python -m build",
            "uv run",
            "scripts/build.sh",
            "scripts/pre-release-check.sh",
            "scripts/prompts-update.sh",
            "pytest",
            "astral-sh/setup-uv",
            "actions/setup-python",
            "actions/upload-artifact",
            "actions/download-artifact",
        )
        for fragment in forbidden_fragments:
            self.assertNotIn(
                fragment,
                content,
                f"Release workflow must not contain '{fragment}' (SRS-572)",
            )

    def test_release_workflow_verifies_prebuilt_archive_parity_before_attest_and_publish(
        self,
    ) -> None:
        """@brief Verify conditional stdlib archive_check.py step runs before attestation, release, and publish.
        @details Asserts step ordering, conditional guard on `has_artifacts == 'true'`,
          bare `python3 src/usereq/archive_check.py` invocation, and canonical tag
          `--version` forwarding (SRS-572, SRS-573, SRS-828, SRS-829, SRS-830).
        @return {None} No return value.
        @satisfies SRS-572, SRS-573, SRS-828, SRS-829, SRS-830
        """

        workflow = _load_workflow()
        release_steps = workflow["jobs"]["release"]["steps"]
        step_names = [step.get("name", "") for step in release_steps]
        self.assertIn("Verify pre-built distribution parity", step_names)

        detect_idx = step_names.index("Detect pre-built distributions")
        verify_idx = step_names.index("Verify pre-built distribution parity")
        attest_idx = step_names.index("Attest build provenance")
        gh_rel_idx = step_names.index("Create GitHub Release and upload assets")
        self.assertLess(detect_idx, verify_idx)
        self.assertLess(verify_idx, attest_idx)
        self.assertLess(attest_idx, gh_rel_idx)

        verify_step = release_steps[verify_idx]
        self.assertEqual(
            verify_step.get("if"),
            "steps.detect_dist.outputs.has_artifacts == 'true'",
        )
        run_body = verify_step["run"]
        self.assertIn("python3 src/usereq/archive_check.py", run_body)
        self.assertIn("--dist-dir dist --source-root .", run_body)
        self.assertIn('--version "${GITHUB_REF_NAME#v}"', run_body)
        self.assertIn("GITHUB_REF_TYPE", run_body)
        self.assertIn("^v[0-9]+\\.[0-9]+\\.[0-9]+$", run_body)


class TestReleaseWorkflowBranchGating(unittest.TestCase):
    """SRS-432/SRS-434: release independence and master-only publication."""

    def test_release_job_runs_independently_of_master_reachability(self) -> None:
        """@brief release must not gate on the is_master output.
        @details Develop-only tags must still produce attestation and GitHub Release
        steps from the pre-built dist/ artifacts (SRS-432).
        @return {None} No return value.
        @satisfies SRS-432
        """

        workflow = _load_workflow()
        release_job = workflow["jobs"]["release"]
        self.assertNotIn(
            "if",
            release_job,
            "release job must execute for master and develop tags",
        )
        release_steps = {step.get("name", "") for step in release_job["steps"]}
        self.assertIn("Detect pre-built distributions", release_steps)
        self.assertIn("Attest build provenance", release_steps)
        self.assertIn("Create GitHub Release and upload assets", release_steps)

    def test_check_branch_job_reports_is_master_output(self) -> None:
        """@brief check-branch must publish is_master via git merge-base --is-ancestor.
        @details Verifies exact ref checking against refs/remotes/origin/master with
          explicit handling for exit codes 0, 1, and unexpected git errors (SRS-434).
        @return {None} No return value.
        @satisfies SRS-434, SRS-438
        """

        workflow = _load_workflow()
        check_branch = workflow["jobs"]["check-branch"]
        self.assertIn("is_master", check_branch["outputs"])
        run_step = next(
            step for step in check_branch["steps"] if "run" in step
        )
        run_script = run_step["run"]
        self.assertIn(
            'git merge-base --is-ancestor "${GITHUB_SHA}" refs/remotes/origin/master',
            run_script,
        )
        self.assertNotIn("git branch -r --contains", run_script)

    def test_check_branch_script_rejects_master_backup_and_propagates_errors(
        self,
    ) -> None:
        """@brief Execute the check-branch shell script against local git repos to verify SRS-434 gating.
        @details Confirms:
          - commit on origin/master -> exit 0 and `is_master=true`
          - commit only on origin/master-backup (prefix collision) -> exit 0 and `is_master=false`
          - invalid GITHUB_SHA -> non-zero exit code propagated with stderr diagnostic
        @return {None} No return value.
        @satisfies SRS-434, SRS-438
        """

        workflow = _load_workflow()
        check_branch = workflow["jobs"]["check-branch"]
        run_step = next(
            step for step in check_branch["steps"] if "run" in step
        )
        # Replace GitHub expression interpolation with a shell-safe literal ref for bash execution
        script = run_step["run"].replace("${{ github.ref }}", "refs/tags/v1.0.0")

        with tempfile.TemporaryDirectory(prefix="usereq-wf-check-") as tmp:
            root = Path(tmp)
            origin = root / "origin.git"
            work = root / "work"
            subprocess.run(  # nosec B603 B607
                ["git", "init", "--bare", "-b", "master", str(origin)],
                check=True,
                capture_output=True,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "clone", str(origin), str(work)],
                check=True,
                capture_output=True,
            )
            for cfg in (
                ["git", "config", "user.email", "test@example.com"],
                ["git", "config", "user.name", "Test"],
            ):
                subprocess.run(cfg, cwd=work, check=True, capture_output=True)  # nosec B603 B607

            # Commit on master
            (work / "file.txt").write_text("master\n", encoding="utf-8")
            subprocess.run(["git", "add", "file.txt"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            subprocess.run(["git", "commit", "-m", "master commit"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            subprocess.run(["git", "push", "-u", "origin", "master"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            master_sha = subprocess.run(  # nosec B603 B607
                ["git", "rev-parse", "HEAD"],
                cwd=work,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            # Divergent commit on master-backup (must NOT match origin/master)
            subprocess.run(["git", "checkout", "-b", "master-backup"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            (work / "backup.txt").write_text("backup\n", encoding="utf-8")
            subprocess.run(["git", "add", "backup.txt"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            subprocess.run(["git", "commit", "-m", "backup commit"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            subprocess.run(["git", "push", "-u", "origin", "master-backup"], cwd=work, check=True, capture_output=True)  # nosec B603 B607
            backup_sha = subprocess.run(  # nosec B603 B607
                ["git", "rev-parse", "HEAD"],
                cwd=work,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            def _run_step(sha: str) -> tuple[subprocess.CompletedProcess[str], str]:
                gh_out = root / "gh_output.txt"
                gh_out.write_text("", encoding="utf-8")
                env = os.environ.copy()
                env["GITHUB_SHA"] = sha
                env["GITHUB_OUTPUT"] = str(gh_out)
                proc = subprocess.run(  # nosec B603 B607
                    ["bash", "-eo", "pipefail", "-c", script],
                    cwd=work,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                return proc, gh_out.read_text(encoding="utf-8")

            proc_master, out_master = _run_step(master_sha)
            self.assertEqual(proc_master.returncode, 0, proc_master.stderr)
            self.assertIn("is_master=true", out_master)

            proc_backup, out_backup = _run_step(backup_sha)
            self.assertEqual(proc_backup.returncode, 0, proc_backup.stderr)
            self.assertIn("is_master=false", out_backup)

            proc_bad, out_bad = _run_step("0000000000000000000000000000000000000000")
            self.assertNotEqual(proc_bad.returncode, 0)
            self.assertNotIn("is_master=", out_bad)
            self.assertTrue(proc_bad.stderr.strip())

    def test_publish_pypi_job_gated_on_master_output(self) -> None:
        """@brief publish-pypi must execute only when is_master is true.
        @details Tags reachable only from origin/develop must skip PyPI publication
        while the release workflow still runs (SRS-434).
        @return {None} No return value.
        @satisfies SRS-434
        """

        workflow = _load_workflow()
        publish_job = workflow["jobs"]["publish-pypi"]
        self.assertEqual(
            publish_job.get("if"),
            "needs.check-branch.outputs.is_master == 'true'"
            " && needs.release.outputs.has_artifacts == 'true'",
            "publish-pypi job must be gated on master reachability and artifact presence",
        )
        self.assertIn("check-branch", publish_job["needs"])
        self.assertIn("release", publish_job["needs"])

    def test_publish_job_checks_out_tagged_dist_for_publication(self) -> None:
        """@brief publish-pypi must publish the dist/ files of the tagged commit.
        @details No artifact upload/download hand-off may exist; the publish job checks
        out the tagged commit and passes its `dist/` directory to the PyPI action
        (SRS-433, SRS-572).
        @return {None} No return value.
        @satisfies SRS-433
        @satisfies SRS-572
        """

        workflow = _load_workflow()
        publish_steps = workflow["jobs"]["publish-pypi"]["steps"]
        checkout_step = next(
            step
            for step in publish_steps
            if step.get("uses", "").startswith("actions/checkout@")
        )
        self.assertEqual(checkout_step["uses"], "actions/checkout@v5")
        publish_step = next(
            step
            for step in publish_steps
            if step.get("uses") == "pypa/gh-action-pypi-publish@release/v1"
        )
        self.assertEqual(publish_step["with"]["packages-dir"], "dist")


class TestReleaseWorkflowPyPITrustedPublishing(unittest.TestCase):
    """SRS-433: OIDC trusted publishing via pypa/gh-action-pypi-publish."""

    def test_publish_job_uses_official_pypi_publish_action_with_oidc(self) -> None:
        """@brief publish-pypi must use pypa/gh-action-pypi-publish with id-token permission.
        @details OIDC trusted publishing requires the GitHub id-token write permission
        and the official publishing action (SRS-433).
        @return {None} No return value.
        @satisfies SRS-433
        """

        workflow = _load_workflow()
        publish_job = workflow["jobs"]["publish-pypi"]
        self.assertEqual(
            publish_job.get("permissions", {}).get("id-token"),
            "write",
            "publish-pypi job must grant id-token: write for OIDC trusted publishing",
        )
        uses = [
            step.get("uses", "")
            for step in publish_job["steps"]
        ]
        self.assertIn(
            "pypa/gh-action-pypi-publish@release/v1",
            uses,
            "publish-pypi job must publish via pypa/gh-action-pypi-publish",
        )

    def test_publish_action_uses_no_static_credentials(self) -> None:
        """@brief publish step must not declare API-token or password credentials.
        @details Trusted publishing relies exclusively on the OIDC token; no
        `password` or `api-token` input may be configured.
        @return {None} No return value.
        @satisfies SRS-433
        """

        workflow = _load_workflow()
        publish_step = next(
            step
            for step in workflow["jobs"]["publish-pypi"]["steps"]
            if step.get("uses") == "pypa/gh-action-pypi-publish@release/v1"
        )
        publish_inputs = publish_step.get("with", {})
        self.assertNotIn("password", publish_inputs)
        self.assertNotIn("api-token", publish_inputs)

    def test_workflow_level_permissions_enable_attestation_oidc(self) -> None:
        """@brief Workflow permissions must include id-token and attestations writes.
        @return {None} No return value.
        """

        workflow = _load_workflow()
        permissions = workflow.get("permissions", {})
        self.assertEqual(permissions.get("id-token"), "write")
        self.assertEqual(permissions.get("attestations"), "write")
        self.assertEqual(permissions.get("contents"), "write")


class TestReleaseWorkflowNode24Runtime(unittest.TestCase):
    """SRS-455/SRS-456/SRS-457/SRS-458: Node24-or-later action runtime constraints."""

    def test_all_javascript_actions_run_on_node24_or_later(self) -> None:
        """@brief Every JavaScript action major must satisfy the Node24 floor map.
        @details Resolves each `uses:` reference, extracts its `v<major>` tag, and
        asserts the major is greater than or equal to the first Node24-runtime major
        for that action (SRS-455, SRS-456, SRS-457). Docker-based actions are not
        executed on a Node runtime and are exempt (SRS-455).
        @return {None} No return value.
        @satisfies SRS-455
        @satisfies SRS-456
        @satisfies SRS-457
        @satisfies SRS-459
        """

        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        references = _workflow_uses_references(content)
        self.assertTrue(references, "Workflow must reference at least one action")
        referenced_slugs: set[str] = set()
        for reference in references:
            slug, _, ref = reference.partition("@")
            self.assertTrue(ref, f"Action reference must pin a version: {reference}")
            if slug not in NODE24_MINIMUM_ACTION_MAJORS:
                continue
            referenced_slugs.add(slug)
            major_match = re.match(r"v(\d+)", ref)
            self.assertIsNotNone(
                major_match,
                f"JavaScript action reference must use a v<major> tag: {reference}",
            )
            assert major_match is not None  # nosec B101
            major = int(major_match.group(1))
            minimum = NODE24_MINIMUM_ACTION_MAJORS[slug]
            self.assertGreaterEqual(
                major,
                minimum,
                f"{slug}@v{major} runs on Node20; Node24 floor is v{minimum} (SRS-455)",
            )
        self.assertEqual(
            referenced_slugs,
            set(NODE24_MINIMUM_ACTION_MAJORS),
            "Every Node24-constrained action must be referenced by the workflow",
        )

    def test_no_transitional_node_opt_out_env_overrides(self) -> None:
        """@brief Transitional Node20 opt-out and Node24 force overrides must be absent.
        @details The back-compatibility workarounds `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION`
        and `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24` MUST NOT appear anywhere in the workflow
        (SRS-458): actions are migrated natively to Node24-runtime majors.
        @return {None} No return value.
        @satisfies SRS-458
        @satisfies SRS-459
        """

        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertNotIn(
            "ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION",
            content,
            "Transitional Node20 opt-out override must be absent (SRS-458)",
        )
        self.assertNotIn(
            "FORCE_JAVASCRIPT_ACTIONS_TO_NODE24",
            content,
            "Transitional Node24 force override must be absent (SRS-458)",
        )
