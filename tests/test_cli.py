"""
Test suite for the useReq CLI command.

This module implements unit tests to verify the correct operation
of the CLI under the user-level installation architecture: skills are
installed into user-level CLI configuration directories under the user
HOME; provider configuration is persisted in the user-global file
`~/.config/cli-usereq/config.json`, and directory/static-check configuration
is persisted in the project-local file `<prj-base>/.usereq.conf`.

Covers: SRS-026/027 (read-only prompts), SRS-034/035 (provider gating),
SRS-055/056 (uv runner), SRS-064 (update), SRS-249..252 (static-check
config), SRS-741..SRS-745 (static-check reset), SRS-263 (read-only packaged prompts), SRS-275..280 (provider
names), SRS-284..286/288 (test requirements), SRS-290/291 (install
table), SRS-342/352 (README), SRS-343/344 (upgrade/uninstall),
SRS-345..351 (release check helpers), SRS-359..363 (install defaults),
SRS-364..366 (provider grammar), SRS-368 (SKILL.md front matter),
SRS-371/374 (flowchart artifacts), SRS-381..390 (user-level install,
global config, model removal), SRS-391 (runtime git resolution),
SRS-462..SRS-494 (show providers table, installation status, alphabetical
order, skills path), SRS-495 (packaged templates directory), SRS-513..SRS-517
(compact post-installation resource report), SRS-621..SRS-630, SRS-643/SRS-644 (audit
static-check installation audit), SRS-685/SRS-687 (user-global `cli-usereq`
configuration path), SRS-768..SRS-772/SRS-780 (project-local `.usereq.conf`
storage, default transparency, and scope routing),
SRS-746/SRS-747 (packaged Google Rust Style Guide distribution),
SRS-752..SRS-767 (skill version metadata propagation and `check` subcommand).
"""

import argparse
import collections
import io
import json
import os
import re
import shutil
import subprocess  # nosec B404
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock, patch

# Imports the CLI module to test.
from usereq import cli
from usereq.static_check import audit_static_check_installation

ALL_PROVIDERS = [
    "--enable",
    "antigravity",
    "--enable",
    "claude",
    "--enable",
    "codex",
    "--enable",
    "copilot",
    "--enable",
    "mistral-vibe",
    "--enable",
    "openclaw",
    "--enable",
    "opencode",
    "--enable",
    "pi",
]
"""Repeatable --enable PROVIDER names that enable every supported provider."""

EXPECTED_SKILL_ROOTS = {
    "antigravity": (".gemini", "config", "skills"),
    "claude": (".claude", "skills"),
    "codex": (".codex", "skills"),
    "copilot": (".copilot", "skills"),
    "mistral-vibe": (".vibe", "skills"),
    "openclaw": (".openclaw", "workspace", "skills"),
    "opencode": (".config", "opencode", "skills"),
    "pi": (".pi", "agent", "skills"),
}
"""Provider skills roots (SRS-382..SRS-386, SRS-354, SRS-486, SRS-493, SRS-837)."""

EXPECTED_PROMPTS = sorted(
    path.stem for path in (cli.RESOURCE_ROOT / "prompts").glob("*.md")
)


def make_git_repo(path: Path) -> None:
    """Initialize a deterministic git repository for command-level tests."""
    subprocess.run(["git", "init"], cwd=str(path), capture_output=True, check=False)  # nosec B603 B607
    subprocess.run(  # nosec B603 B607
        ["git", "config", "user.email", "tests@example.com"],
        cwd=str(path),
        capture_output=True, check=False,
    )
    subprocess.run(  # nosec B603 B607
        ["git", "config", "user.name", "tests"],
        cwd=str(path),
        capture_output=True, check=False,
    )
    subprocess.run(  # nosec B603 B607
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=str(path),
        capture_output=True, check=False,
    )


def _which_resolves(*resolved: str):
    """Build a `shutil.which` side effect resolving the named commands and passing others through."""
    real_which = shutil.which

    def _side_effect(cmd: str, *args, **kwargs):
        if cmd in resolved:
            return f"/usr/bin/{cmd}"
        return real_which(cmd, *args, **kwargs)

    return _side_effect


class HomeIsolatedTestCase(unittest.TestCase):
    """Base class isolating the user HOME for user-level installation tests."""

    def setUp(self) -> None:
        self.HOME = Path(tempfile.mkdtemp(prefix="usereq-test-home-"))
        patcher = patch("usereq.cli.home_dir", return_value=self.HOME)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.HOME, ignore_errors=True)

    def run_cli(self, argv: list[str]) -> int:
        """Run cli.main with release-check disabled and isolated HOME."""
        with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
            return cli.main(argv)

    def seed_directory_config(
        self,
        project_base: Path,
        docs: str = "usereq/docs",
        tests: str = "tests",
        src: tuple[str, ...] = ("src",),
    ) -> None:
        """Create hardcoded project directory scaffold without writing removed keys."""
        del docs, tests, src
        (project_base / "usereq" / "docs").mkdir(parents=True, exist_ok=True)
        (project_base / "tests").mkdir(parents=True, exist_ok=True)
        (project_base / "src").mkdir(parents=True, exist_ok=True)


class TestUserLevelInstall(HomeIsolatedTestCase):
    """SRS-381..SRS-389: single user-level install run with every provider (skills only)."""

    @classmethod
    def setUpClass(cls) -> None:
        """Executes one installation for all assertion methods."""
        cls.CLASS_HOME = Path(tempfile.mkdtemp(prefix="usereq-install-home-"))
        cls.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-install-project-"))
        for sub in ("usereq/docs", "tests", "src"):
            (cls.TEST_DIR / sub).mkdir(parents=True, exist_ok=True)
        cls.prompts_snapshot_before = {
            p.name: p.read_text(encoding="utf-8")
            for p in sorted((cli.RESOURCE_ROOT / "prompts").iterdir())
            if p.is_file() and not p.name.startswith(".")
        }
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.home_dir", return_value=cls.CLASS_HOME),
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            cli.save_config(cls.TEST_DIR)
            cls.exit_code = cli.main(
                [
                    "--prj-base",
                    str(cls.TEST_DIR),
                ]
                + ALL_PROVIDERS
                + ["install"]
            )
            cls.install_output = mock_stdout.getvalue()
        cls.prompts_snapshot_after = {
            p.name: p.read_text(encoding="utf-8")
            for p in sorted((cli.RESOURCE_ROOT / "prompts").iterdir())
            if p.is_file() and not p.name.startswith(".")
        }

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.TEST_DIR, ignore_errors=True)
        shutil.rmtree(cls.CLASS_HOME, ignore_errors=True)

    def setUp(self) -> None:
        self.HOME = self.CLASS_HOME
        self.TEST_DIR = type(self).TEST_DIR
        self.install_output = type(self).install_output
        patcher = patch("usereq.cli.home_dir", return_value=self.HOME)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_exit_code_is_zero(self) -> None:
        """The installation must complete with exit code 0."""
        self.assertEqual(self.exit_code, 0)

    def test_packaged_prompt_templates_are_read_only(self) -> None:
        """SRS-263: packaged prompt templates are not modified by the CLI run."""
        self.assertEqual(self.prompts_snapshot_before, self.prompts_snapshot_after)

    def test_no_project_local_files_are_created(self) -> None:
        """SRS-381/SRS-388: no `.req` directory or provider dirs are created in the project."""
        self.assertFalse((self.TEST_DIR / ".req").exists())
        for hidden in (
            ".claude",
            ".codex",
            ".copilot",
            ".gemini",
            ".openclaw",
            ".pi",
            ".opencode",
            ".github",
            ".vibe",
        ):
            self.assertFalse(
                (self.TEST_DIR / hidden).exists(),
                f"The project must not contain {hidden}",
            )

    def test_skills_roots_created_for_every_provider(self) -> None:
        """!
        @brief Verify skills roots are created under HOME.
        @satisfies SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-486, SRS-493, SRS-837
        """
        for provider, parts in EXPECTED_SKILL_ROOTS.items():
            root = self.HOME.joinpath(*parts)
            self.assertTrue(root.is_dir(), f"Missing {provider} skills root {root}")

    def test_prompt_artifacts_are_not_created(self) -> None:
        """SRS-353/SRS-467..SRS-470: prompts and agents are no longer installed."""
        self.assertFalse((self.HOME / ".claude" / "commands").exists())
        self.assertFalse((self.HOME / ".claude" / "agents").exists())
        self.assertFalse((self.HOME / ".codex" / "prompts").exists())
        self.assertFalse((self.HOME / ".codex" / "agents").exists())
        self.assertFalse((self.HOME / ".gemini" / "config" / "workflows").exists())
        self.assertFalse((self.HOME / ".gemini" / "config" / "agents").exists())
        self.assertFalse((self.HOME / ".pi" / "agent" / "prompts").exists())
        self.assertFalse((self.HOME / ".config" / "opencode" / "commands").exists())
        self.assertFalse((self.HOME / ".config" / "opencode" / "agents").exists())

    def test_skill_arguments_substituted(self) -> None:
        """%%ARGS%% is substituted with $ARGUMENTS in generated skills."""
        with_args = [
            p
            for p in EXPECTED_PROMPTS
            if "%%ARGS%%"
            in (cli.RESOURCE_ROOT / "prompts" / f"{p}.md").read_text(encoding="utf-8")
        ]
        self.assertTrue(
            with_args, "bundled prompts must include argument-based prompts"
        )
        prompt = with_args[0]
        skill = self.HOME / ".claude" / "skills" / f"req-{prompt}" / "SKILL.md"
        content = skill.read_text(encoding="utf-8")
        self.assertIn("$ARGUMENTS", content)
        self.assertNotIn("%%ARGS%%", content)

    def test_skill_files_created_for_every_provider(self) -> None:
        """!
        @brief Verify req-<name>/SKILL.md creation for every enabled provider.
        @satisfies SRS-464, SRS-837
        """
        for provider, parts in EXPECTED_SKILL_ROOTS.items():
            root = self.HOME.joinpath(*parts)
            for prompt in EXPECTED_PROMPTS:
                skill = root / f"req-{prompt}" / "SKILL.md"
                self.assertTrue(skill.exists(), f"Missing {provider} skill {skill}")

    def test_all_installed_skills_embed_complete_protocol(self) -> None:
        """! @brief Inspect all 144 installed artifacts independently of the renderer.
        @satisfies SRS-095, SRS-498, SRS-821, PRM-006, PRM-030, PRM-032, PRM-053, PRM-109, PRM-155, PRM-160, PRM-166, PRM-169, PRM-397, PRM-412
        """
        common = cli.RESOURCE_ROOT / "protocols" / "Execution_Protocol_Common.md"
        text = common.read_text(encoding="utf-8")
        nested = re.sub(r"^(#+) ", r"##\1 ", text, flags=re.MULTILINE)
        self.assertEqual(len(EXPECTED_PROMPTS), 18)
        self.assertEqual(len(EXPECTED_SKILL_ROOTS), 8)
        pattern = re.compile(r"\{\{[^{}\r\n]+\}\}")
        for prompt in EXPECTED_PROMPTS:
            source = self.prompts_snapshot_before[f"{prompt}.md"]
            expected = collections.Counter(pattern.findall(source + text))
            for provider, parts in EXPECTED_SKILL_ROOTS.items():
                with self.subTest(provider=provider, prompt=prompt):
                    skill = self.HOME.joinpath(*parts, f"req-{prompt}", "SKILL.md")
                    saved = skill.read_text(encoding="utf-8")
                    self.assertIn(f"name: req-{prompt}\n", saved)
                    self.assertIn('  usereq-protocol: "1"', saved)
                    self.assertEqual(saved.count(nested), 1)
                    self.assertNotIn(common.name, saved)
                    self.assertNotIn("%%", saved)
                    self.assertEqual(collections.Counter(pattern.findall(saved)), expected)
                    self.assertEqual(saved.count("$ARGUMENTS"), 1)
                    self.assertTrue(saved.endswith("\n$ARGUMENTS\n"))
                    self.assertEqual(
                        re.findall("^## .+$", saved, re.MULTILINE),
                        re.findall("^## .+$", source, re.MULTILINE),
                    )
                    role = saved.split("\n## Role Invariants & Policies\n", 1)[1]
                    self.assertIn(nested, role.split("\n## ", 1)[0])
                    self.assertIn("without repeating pre-flight", role)
                    self.assertIn("Read-only roles", role)
                    self.assertIn("without a worktree", role)
                    self.assertIn("coordinates only", role)
                    payload = 'quoted "arg" $(whoami) {{NOT_A_VAR}}'
                    self.assertTrue(saved.replace("$ARGUMENTS", payload).endswith(payload + "\n"))

    def test_installed_skills_explain_empty_handoffs(self) -> None:
        """! @brief Check executive and aggregate empty report examples in every installed role.
        @satisfies PRM-106, PRM-115, PRM-119, PRM-120, PRM-123, PRM-124, PRM-127, PRM-137, PRM-403
        """
        executive_example = (
            "~~~~markdown\nNo further action is required.\n\n"
            "~~~NEXT_WORKFLOW\n~~~\n\nSTATUS_OK\n~~~~"
        )
        aggregate_example = (
            "~~~~markdown\nNo further action is required.\n\nSTATUS_OK\n~~~~"
        )
        for parts in EXPECTED_SKILL_ROOTS.values():
            for prompt in EXPECTED_PROMPTS:
                path = self.HOME.joinpath(*parts, f"req-{prompt}", "SKILL.md")
                saved = path.read_text(encoding="utf-8")
                self.assertEqual(saved.count(executive_example), 1, str(path))
                self.assertEqual(saved.count(aggregate_example), 1, str(path))
                if prompt == "orchestrate":
                    report = saved.split("**Present aggregate report**")[-1]
                    self.assertIn("§6", report)
                    self.assertIn("omit the `~~~NEXT_WORKFLOW` block", report)

    def test_skill_front_matter_structure(self) -> None:
        """SRS-368/SRS-389: SKILL.md has name and description, never model/tools."""
        skill = (
            self.HOME
            / ".claude"
            / "skills"
            / f"req-{EXPECTED_PROMPTS[0]}"
            / "SKILL.md"
        )
        content = skill.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---"))
        self.assertIn("name: req-", content)
        self.assertIn("description:", content)
        self.assertNotIn("model:", content)
        self.assertNotIn("tools:", content)
        self.assertNotIn("allowed-tools:", content)

    def test_skills_have_no_model_or_tools_fields(self) -> None:
        """SRS-389: generated skills contain no model/tools fields."""
        skill = (
            self.HOME
            / ".claude"
            / "skills"
            / f"req-{EXPECTED_PROMPTS[0]}"
            / "SKILL.md"
        )
        content = skill.read_text(encoding="utf-8")
        self.assertNotIn("model:", content)
        self.assertNotIn("tools:", content)
        self.assertNotIn("allowed-tools:", content)

    def test_install_reports_home_relative_path(self) -> None:
        """SRS-381/SRS-515: the completion message names the HOME path (~)."""
        self.assertIn("Installation completed successfully in ~", self.install_output)

    def test_configuration_split_by_storage_scope(self) -> None:
        """SRS-288/SRS-769/SRS-770: global keys stay user-global; project keys persist all defaults project-local."""
        config_path = self.HOME / ".config" / "cli-usereq" / "config.json"
        self.assertTrue(config_path.is_file())
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(sorted(data.keys()), ["auto-install", "providers"])
        self.assertIsInstance(data["providers"], list)
        self.assertIs(data["auto-install"], True)
        project_data = json.loads(
            (self.TEST_DIR / ".usereq.conf").read_text(encoding="utf-8")
        )
        self.assertEqual(
            sorted(project_data.keys()),
            sorted(cli.PROJECT_CONFIG_KEYS),
        )
        self.assertNotIn("docs-dir", project_data)
        self.assertNotIn("tests-dir", project_data)
        self.assertNotIn("src-dir", project_data)
        self.assertNotIn("providers", project_data)
        self.assertNotIn("auto-install", project_data)

    def test_prj_base_and_git_base_not_persisted(self) -> None:
        """SRS-394: --prj-base and --git-base are never written to any configuration file."""
        for config_path in (
            self.HOME / ".config" / "cli-usereq" / "config.json",
            self.TEST_DIR / ".usereq.conf",
        ):
            data = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertNotIn("prj-base", data)
            self.assertNotIn("git-base", data)

    def test_flowchart_resources_created(self) -> None:
        """SRS-371/SRS-374: req-flowchart skill artifacts are emitted when bundled."""
        if "flowchart" not in EXPECTED_PROMPTS:
            self.skipTest("flowchart.md template not bundled")
        self.assertTrue(
            (self.HOME / ".claude" / "skills" / "req-flowchart" / "SKILL.md").exists()
        )
        self.assertTrue(
            (self.HOME / ".pi" / "agent" / "skills" / "req-flowchart").is_dir()
        )
        self.assertTrue(
            (self.HOME / ".codex" / "skills" / "req-flowchart" / "SKILL.md").exists()
        )
        self.assertTrue(
            (
                self.HOME
                / ".openclaw"
                / "workspace"
                / "skills"
                / "req-flowchart"
                / "SKILL.md"
            ).exists()
        )

    def test_guidelines_tokens_replaced(self) -> None:
        """SRS-402/SRS-403/SRS-499: packaged-resource tokens are fully substituted."""
        skill = self.HOME / ".claude" / "skills" / "req-analyze" / "SKILL.md"
        content = skill.read_text(encoding="utf-8")
        self.assertNotIn("%%GUIDELINES_PATH%%", content)
        self.assertNotIn("%%GUIDELINES_FILES%%", content)
        self.assertNotIn("%%TEMPLATE_PATH%%", content)
        self.assertIn("src/usereq/resources/templates", content)
        self.assertNotIn("templates//", content)

    def test_directory_tokens_use_schema_defaults(self) -> None:
        """!
        @brief Packaged skills install with zero residual tokens while directory tokens are excluded.
        @satisfies SRS-095, SRS-503
        """
        replacements = cli._build_skill_replacements()
        self.assertNotIn("%%DOC_PATH%%", replacements)
        self.assertNotIn("%%SRC_PATHS%%", replacements)
        self.assertNotIn("%%TEST_PATH%%", replacements)
        skill = self.HOME / ".claude" / "skills" / "req-analyze" / "SKILL.md"
        content = skill.read_text(encoding="utf-8")
        self.assertNotIn("%%DOC_PATH%%", content)
        self.assertNotIn("%%SRC_PATHS%%", content)
        self.assertNotIn("%%TEST_PATH%%", content)
        self.assertNotIn("%%ARGS%%", content)
        self.assertNotIn("{{PRJ_BASE}}/`src/`", content)
        self.assertNotIn("templates//", content)


class TestProviderNameParsing(unittest.TestCase):
    """SRS-275/278/364: --enable/--disable PROVIDER name validation."""

    def test_valid_provider_name_accepted(self) -> None:
        self.assertEqual(cli.validate_provider_name("codex"), "codex")

    def test_provider_name_is_case_insensitive(self) -> None:
        self.assertEqual(cli.validate_provider_name("Codex"), "codex")
        self.assertEqual(cli.validate_provider_name(" PI "), "pi")

    def test_openclaw_provider_accepted(self) -> None:
        self.assertEqual(cli.validate_provider_name("openclaw"), "openclaw")

    def test_removed_providers_rejected(self) -> None:
        """SRS-364: gemini, github, and kiro are not valid providers."""
        for provider in ("gemini", "github", "kiro"):
            with self.assertRaises(cli.ReqError):
                cli.validate_provider_name(provider)

    def test_unknown_provider_rejected(self) -> None:
        with self.assertRaises(cli.ReqError):
            cli.validate_provider_name("unknown")

    def test_legacy_spec_tokens_rejected_as_providers(self) -> None:
        """SRS-275: the legacy PROVIDER:ARTIFACT SPEC grammar is no longer accepted."""
        for token in (
            "codex:prompts,skills",
            "pi:skills",
            "claude:prompts:prompts-use-agents",
        ):
            with self.assertRaises(cli.ReqError):
                cli.validate_provider_name(token)


class TestProviderMultiple(HomeIsolatedTestCase):
    """SRS-276/285: multiple --enable PROVIDER occurrences activate independently."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-multi-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def install(self, *providers: str) -> int:
        argv = [
            "--prj-base",
            str(self.TEST_DIR),
        ]
        for provider in providers:
            argv.extend(["--enable", provider])
        argv.append("install")
        return self.run_cli(argv)

    def test_exit_code_zero(self) -> None:
        self.assertEqual(self.install("codex", "claude", "pi"), 0)

    def test_codex_skills_created(self) -> None:
        """SRS-383: codex skills install under ~/.codex/skills."""
        self.install("codex")
        self.assertTrue(
            (self.HOME / ".codex" / "skills" / f"req-{EXPECTED_PROMPTS[0]}").is_dir()
        )
        self.assertFalse((self.HOME / ".agents").exists())
        self.assertFalse((self.TEST_DIR / ".codex").exists())

    def test_copilot_skills_created(self) -> None:
        """SRS-493/SRS-494: copilot skills install under ~/.copilot/skills."""
        self.install("copilot")
        self.assertTrue(
            (self.HOME / ".copilot" / "skills" / f"req-{EXPECTED_PROMPTS[0]}").is_dir()
        )
        self.assertFalse((self.TEST_DIR / ".github").exists())

    def test_claude_skills_created(self) -> None:
        self.install("claude")
        self.assertTrue(
            (self.HOME / ".claude" / "skills" / f"req-{EXPECTED_PROMPTS[0]}").is_dir()
        )
        self.assertFalse((self.HOME / ".claude" / "commands").exists())

    def test_openclaw_skills_created(self) -> None:
        self.install("openclaw")
        self.assertTrue(
            (
                self.HOME
                / ".openclaw"
                / "workspace"
                / "skills"
                / f"req-{EXPECTED_PROMPTS[0]}"
            ).is_dir()
        )

    def test_disabled_providers_absent(self) -> None:
        self.install("codex")
        for provider_dir in (".claude", ".gemini", ".openclaw", ".pi"):
            self.assertFalse((self.HOME / provider_dir).exists())

    def test_at_least_one_provider_required(self) -> None:
        """SRS-035: installation without enabled providers fails with exit code 4."""
        rc = self.run_cli(
            [
                "--prj-base",
                str(self.TEST_DIR),
            ]
        )
        self.assertEqual(rc, 4)


class TestProviderPersistence(HomeIsolatedTestCase):
    """SRS-279/SRS-280/SRS-286: provider name persistence round-trips."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-persist-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.base_argv = [
            "--prj-base",
            str(self.TEST_DIR),
        ]

    def test_providers_persisted_to_global_config(self) -> None:
        self.run_cli(self.base_argv + ["--enable", "pi", "install"])
        config_path = self.HOME / ".config" / "cli-usereq" / "config.json"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(data["providers"], ["pi"])

    def test_providers_restored_on_install(self) -> None:
        """SRS-280/SRS-064: install without --enable reuses persisted providers."""
        self.run_cli(self.base_argv + ["--enable", "codex", "install"])
        shutil.rmtree(self.HOME / ".codex")
        rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)
        self.assertTrue(
            (self.HOME / ".codex" / "skills" / f"req-{EXPECTED_PROMPTS[0]}").is_dir()
        )

    def test_cli_provider_replaces_persisted_on_update(self) -> None:
        """SRS-279: --enable replaces the named provider's entries, preserving others."""
        self.run_cli(self.base_argv + ["--enable", "codex", "install"])
        rc = self.run_cli(
            ["--prj-base", str(self.TEST_DIR), "--enable", "claude", "install"]
        )
        self.assertEqual(rc, 0)
        config_path = self.HOME / ".config" / "cli-usereq" / "config.json"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(data["providers"], ["codex", "claude"])


class TestInstallDefaultDirectories(HomeIsolatedTestCase):
    """SRS-448: install performs no project-side directory operations."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-defaults-"))
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def test_install_does_not_persist_default_directories(self) -> None:
        """SRS-448/SRS-769: install persists no docs-dir/tests-dir/src-dir key in any file."""
        rc = self.run_cli(["--enable", "codex", "install"])
        self.assertEqual(rc, 0)
        config_path = self.HOME / ".config" / "cli-usereq" / "config.json"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertNotIn("docs-dir", data)
        self.assertNotIn("tests-dir", data)
        self.assertNotIn("src-dir", data)
        self.assertFalse((self.TEST_DIR / ".usereq.conf").exists())

    def test_install_does_not_create_missing_directories(self) -> None:
        """SRS-448: installation creates no project directories."""
        rc = self.run_cli(["--enable", "codex", "install"])
        self.assertEqual(rc, 0)
        self.assertFalse((self.TEST_DIR / ".codex").exists())
        self.assertFalse((self.TEST_DIR / "usereq").is_dir())
        self.assertFalse((self.TEST_DIR / "tests").is_dir())
        self.assertFalse((self.TEST_DIR / "src").is_dir())

    def test_install_ignores_configured_directories(self) -> None:
        """SRS-448: seeded project-local directory configuration stays untouched by install."""
        self.seed_directory_config(self.TEST_DIR, docs="req/docs")
        rc = self.run_cli(["--enable", "codex", "install"])
        self.assertEqual(rc, 0)
        self.assertFalse((self.TEST_DIR / "req" / "docs").is_dir())

    def test_install_does_not_touch_persisted_configuration(self) -> None:
        """SRS-448: install persists no directory keys and rewrites nothing."""
        self.seed_directory_config(self.TEST_DIR)
        conf_path = self.TEST_DIR / ".usereq.conf"
        conf_path.write_text('{"custom-key": "keep"}\n', encoding="utf-8")
        before = conf_path.read_text(encoding="utf-8")
        self.run_cli(["--enable", "codex"])
        rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)
        self.assertEqual(conf_path.read_text(encoding="utf-8"), before)
        data = json.loads(
            (self.HOME / ".config" / "cli-usereq" / "config.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("docs-dir", data)


class TestGuidelinesDirectory(HomeIsolatedTestCase):
    """SRS-360/SRS-402/SRS-403/SRS-404/SRS-498: packaged resources of the running installation."""

    def setUp(self) -> None:
        super().setUp()
        self.resource_root = self.HOME / "resources"
        self.guidelines = self.resource_root / "guidelines"
        self.templates = self.resource_root / "templates"
        (self.resource_root / "prompts").mkdir(parents=True, exist_ok=True)
        self.original_resource_root = cli.RESOURCE_ROOT
        cli.RESOURCE_ROOT = self.resource_root
        self.addCleanup(setattr, cli, "RESOURCE_ROOT", self.original_resource_root)

    def test_guidelines_dir_is_fixed_home_relative_path(self) -> None:
        """SRS-360: GUIDELINES_DIR resolves to packaged resources and is not configurable."""
        self.assertEqual(cli.guidelines_dir(), self.guidelines)
        project = Path(tempfile.mkdtemp(prefix="usereq-guidelines-"))
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        self._copy_catalog(self.resource_root)
        rc = self.run_cli(["--prj-base", str(project), "--enable", "codex", "install"])
        self.assertEqual(rc, 0)
        self.assertNotIn(
            "guidelines-dir",
            (self.HOME / ".config" / "cli-usereq" / "config.json").read_text(
                encoding="utf-8"
            ),
        )

    def test_home_relative_path_rendering(self) -> None:
        """SRS-402/SRS-403: substitution values use the ~/ form."""
        self.assertEqual(cli.format_home_relative_path(self.HOME), "~")
        self.assertEqual(
            cli.format_home_relative_path(self.guidelines / "RFC2119.md"),
            "~/resources/guidelines/RFC2119.md",
        )

    def test_guidelines_file_list_uses_installed_directory(self) -> None:
        """SRS-403: %%GUIDELINES_FILES%% lists installed guideline files."""
        self.guidelines.mkdir(parents=True, exist_ok=True)
        (self.guidelines / "RFC2119.md").write_text("rfc\n", encoding="utf-8")
        self.assertEqual(
            cli.generate_guidelines_file_list(),
            "`~/resources/guidelines/RFC2119.md`",
        )
        self.assertEqual(
            cli.generate_guidelines_file_names(),
            ["RFC2119.md"],
        )

    def test_guidelines_file_list_falls_back_to_directory(self) -> None:
        """SRS-402: missing guidelines directory renders the directory with a trailing slash."""
        self.assertEqual(
            cli.generate_guidelines_file_list(),
            "`~/resources/guidelines/`",
        )

    def test_templates_dir_resolves_packaged_templates_directory(self) -> None:
        """SRS-498: %%TEMPLATE_PATH%% renders the packaged templates directory."""
        self.assertEqual(cli.templates_dir(), self.templates)
        self.assertEqual(cli.templates_dir(), self.resource_root / "templates")

    def test_guidelines_enumeration_excludes_symlinks(self) -> None:
        """SRS-504/SRS-507: %%GUIDELINES_FILES%% never follows symbolic links."""
        # Arrange
        self.guidelines.mkdir(parents=True, exist_ok=True)
        (self.guidelines / "RFC2119.md").write_text("rfc\n", encoding="utf-8")
        (self.guidelines / "Linked.md").symlink_to(self.guidelines / "RFC2119.md")
        (self.guidelines / "LinkedDir").symlink_to(self.resource_root)
        # Act
        file_list = cli.generate_guidelines_file_list()
        names = cli.generate_guidelines_file_names()
        # Assert
        self.assertEqual(file_list, "`~/resources/guidelines/RFC2119.md`")
        self.assertEqual(names, ["RFC2119.md"])

    def test_symlinked_guidelines_directory_falls_back_to_directory(self) -> None:
        """SRS-504/SRS-507: a symlinked guidelines directory is not followed."""
        # Arrange
        real_dir = self.HOME / "real-guidelines"
        real_dir.mkdir(parents=True)
        (real_dir / "RFC2119.md").write_text("rfc\n", encoding="utf-8")
        self.guidelines.symlink_to(real_dir)
        # Act
        file_list = cli.generate_guidelines_file_list()
        # Assert
        self.assertEqual(file_list, "`~/resources/guidelines/`")

    def test_packaged_paths_render_lexically_without_symlink_resolution(self) -> None:
        """SRS-505/SRS-507: packaged directory tokens never resolve symbolic links."""
        # Arrange
        shutil.rmtree(self.resource_root)
        real_root = self.HOME / "real-resources"
        (real_root / "guidelines").mkdir(parents=True)
        (real_root / "templates").mkdir(parents=True)
        self.resource_root.symlink_to(real_root)
        # Act
        rendered_guidelines = cli.format_home_relative_path(cli.guidelines_dir())
        rendered_templates = cli.format_home_relative_path(cli.templates_dir())
        # Assert
        self.assertEqual(rendered_guidelines, "~/resources/guidelines")
        self.assertEqual(rendered_templates, "~/resources/templates")

    def _copy_catalog(self, root: Path) -> None:
        """! @brief Supply all mandatory resources independently of guidelines.
        @satisfies SRS-824, SRS-857
        """
        for folder in ("prompts", "templates", "protocols"):
            shutil.copytree(
                self.original_resource_root / folder, root / folder, dirs_exist_ok=True,
            )

    def test_install_reports_guidelines_and_templates_compactly(self) -> None:
        """SRS-513/SRS-514/SRS-516/SRS-517: compact bare file-name resource report."""
        # Arrange
        self.guidelines.mkdir(parents=True, exist_ok=True)
        (self.guidelines / "RFC2119.md").write_text("rfc\n", encoding="utf-8")
        (self.guidelines / "Linked.md").symlink_to(self.guidelines / "RFC2119.md")
        self._copy_catalog(self.resource_root)
        expected_output = [
            "Installation completed successfully in ~",
            "Guidelines: ~/resources/guidelines/",
            "RFC2119.md",
            "Templates: ~/resources/templates/",
            (
                "Agentic_Text_Authoring_Guidance.md, Document_Source_Code_in_Doxygen_Style.md, "
                "HDT_Test_Authoring_Guide.md, Requirements_Template.md"
            ),
        ]
        # Act
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--enable", "codex", "install"])
        lines = mock_stdout.getvalue().splitlines()
        # Assert
        self.assertEqual(rc, 0)
        for expected_line in expected_output:
            self.assertIn(expected_line, lines)
        self.assertNotIn("Linked.md", mock_stdout.getvalue())
        self.assertNotIn("~/resources/guidelines/RFC2119.md", mock_stdout.getvalue())

    def test_install_report_keeps_symlinked_resource_root_lexical(self) -> None:
        """SRS-515/SRS-517: printed resource paths never resolve symbolic links."""
        # Arrange
        real_root = self.HOME / "real-resources"
        (real_root / "guidelines").mkdir(parents=True)
        (real_root / "templates").mkdir(parents=True)
        self._copy_catalog(real_root)
        shutil.rmtree(self.resource_root)
        self.resource_root.symlink_to(real_root)
        expected_output = [
            "Guidelines: ~/resources/guidelines/",
            "Templates: ~/resources/templates/",
        ]
        # Act
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--enable", "codex", "install"])
        lines = mock_stdout.getvalue().splitlines()
        # Assert
        self.assertEqual(rc, 0)
        for expected_line in expected_output:
            self.assertIn(expected_line, lines)
        self.assertNotIn(str(real_root), mock_stdout.getvalue())

    def test_install_does_not_copy_guidelines_into_project(self) -> None:
        """SRS-404: installation never writes guideline files into the project."""
        project = Path(tempfile.mkdtemp(prefix="usereq-guidelines-"))
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        self.guidelines.mkdir(parents=True, exist_ok=True)
        (self.guidelines / "RFC2119.md").write_text("rfc\n", encoding="utf-8")
        self._copy_catalog(self.resource_root)
        rc = self.run_cli(["--prj-base", str(project), "--enable", "codex", "install"])
        self.assertEqual(rc, 0)
        self.assertFalse((project / "guidelines").exists())
        self.assertFalse((project / "usereq" / "guidelines").exists())


class TestDirectoryTokenSubstitution(HomeIsolatedTestCase):
    """!
    @brief Verify removed directory token exclusion and preserved hardcoded config defaults.
    @satisfies SRS-095, SRS-359, SRS-361, SRS-362, SRS-503, SRS-507
    """

    def test_defaults_apply_without_persisted_directory_keys(self) -> None:
        """!
        @brief SRS-359/SRS-361/SRS-362: hardcoded directory constants are returned.
        @satisfies SRS-359, SRS-361, SRS-362
        """
        config = cli.load_config(None)
        self.assertEqual(config["docs-dir"], "usereq/docs")
        self.assertEqual(config["src-dir"], "src")
        self.assertEqual(config["tests-dir"], "tests")

    def _make_synthetic_resource_root(self) -> Path:
        """Build an isolated RESOURCE_ROOT containing a prompt using all directory/resource tokens."""
        root = Path(tempfile.mkdtemp(prefix="usereq-res-tokens-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        shutil.copytree(cli.RESOURCE_ROOT, root, dirs_exist_ok=True)
        prompts = root / "prompts"
        (prompts / "analyze.md").write_text(
            "---\n"
            'description: "Synthetic token test prompt."\n'
            f'compatibility: "cli-usereq {cli.load_package_version()}"\n'
            "metadata:\n"
            '  version: "0.41.0"\n'
            "---\n"
            "Guidelines: %%GUIDELINES_PATH%% (%%GUIDELINES_FILES%%)\n"
            "Templates: %%TEMPLATE_PATH%%/Requirements_Template.md\n"
            "Docs: %%DOC_PATH%%/REQUIREMENTS.md\n"
            "Src: {{PRJ_BASE}}/%%SRC_PATHS%%\n"
            "Tests: {{PRJ_BASE}}/%%TEST_PATH%%\n"
            "Args: %%ARGS%%\n",
            encoding="utf-8",
        )
        return root

    def test_install_substitutes_directory_tokens_with_defaults(self) -> None:
        """!
        @brief Removed directory tokens are excluded from replacement and debug logs while resource tokens substitute.
        @satisfies SRS-095, SRS-503
        """
        replacements = cli._build_skill_replacements()
        self.assertEqual(
            set(replacements.keys()),
            {
                "%%GUIDELINES_FILES%%",
                "%%GUIDELINES_PATH%%",
                "%%TEMPLATE_PATH%%",
                "%%ARGS%%",
            },
        )
        synthetic_root = self._make_synthetic_resource_root()
        stderr_buf = io.StringIO()
        with (
            patch.object(cli, "RESOURCE_ROOT", synthetic_root),
            patch("sys.stderr", stderr_buf),
        ):
            self.assertNotEqual(self.run_cli(["--debug", "--enable", "claude", "install"]), 0)
            content = cli.apply_replacements(
                (synthetic_root / "prompts" / "analyze.md").read_text(encoding="utf-8"),
                cli._build_skill_replacements(),
            )
        skill = cli.provider_skills_root("claude") / "req-analyze" / "SKILL.md"
        self.assertFalse(skill.exists())
        self.assertNotIn("%%GUIDELINES_PATH%%", content)
        self.assertNotIn("%%GUIDELINES_FILES%%", content)
        self.assertNotIn("%%TEMPLATE_PATH%%", content)
        self.assertNotIn("%%ARGS%%", content)
        self.assertIn("Docs: %%DOC_PATH%%/REQUIREMENTS.md", content)
        self.assertIn("Src: {{PRJ_BASE}}/%%SRC_PATHS%%", content)
        self.assertIn("Tests: {{PRJ_BASE}}/%%TEST_PATH%%", content)
        self.assertNotIn("templates//", content)
        debug_output = stderr_buf.getvalue()
        self.assertNotIn("DOC_PATH=", debug_output)
        self.assertNotIn("SRC_PATHS=", debug_output)
        self.assertNotIn("TEST_PATH=", debug_output)

    def test_directory_tokens_render_default_lexical_values(self) -> None:
        """!
        @brief Removed directory tokens remain unsubstituted and symlinked paths are not resolved.
        @satisfies SRS-503, SRS-507
        """
        # Arrange: a project-local configuration and a symlinked docs directory must
        # neither alter nor be resolved by the install-time substitution sources.
        project = Path(tempfile.mkdtemp(prefix="usereq-token-prj-"))
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        (self.HOME / "real-docs").mkdir()
        (self.HOME / "docs").symlink_to(self.HOME / "real-docs")
        synthetic_root = self._make_synthetic_resource_root()
        # Act
        with patch.object(cli, "RESOURCE_ROOT", synthetic_root):
            self.assertNotEqual(self.run_cli(["--enable", "claude", "install"]), 0)
            content = cli.apply_replacements(
                (synthetic_root / "prompts" / "analyze.md").read_text(encoding="utf-8"),
                cli._build_skill_replacements(),
            )
        # Assert
        self.assertIn("Docs: %%DOC_PATH%%/REQUIREMENTS.md", content)
        self.assertNotIn("real-docs", content)


class TestPackagedTemplatesDirectory(unittest.TestCase):
    """SRS-495: packaged document templates resolve under resources/templates."""

    def setUp(self) -> None:
        self.original_resource_root = cli.RESOURCE_ROOT

    def tearDown(self) -> None:
        cli.RESOURCE_ROOT = self.original_resource_root

    def test_list_docs_templates_reads_templates_directory(self) -> None:
        """SRS-495: non-hidden packaged templates are listed from resources/templates."""
        templates = cli.list_docs_templates()
        expected_template = (
            cli.RESOURCE_ROOT / "templates" / cli.REQUIREMENTS_TEMPLATE_NAME
        )
        self.assertIn(expected_template, templates)
        for template in templates:
            self.assertEqual(template.parent, cli.RESOURCE_ROOT / "templates")
            self.assertFalse(template.name.startswith("."))

    def test_find_requirements_template_locates_packaged_template(self) -> None:
        """SRS-495: Requirements_Template.md is resolved from resources/templates."""
        template = cli.find_requirements_template(cli.list_docs_templates())
        self.assertEqual(template.name, cli.REQUIREMENTS_TEMPLATE_NAME)

    def test_list_docs_templates_missing_directory_raises_req_error(self) -> None:
        """SRS-495: absent resources/templates raises ReqError with exit code 9."""
        empty_root = Path(tempfile.mkdtemp(prefix="usereq-templates-"))
        self.addCleanup(shutil.rmtree, empty_root, ignore_errors=True)
        cli.RESOURCE_ROOT = empty_root
        with self.assertRaises(cli.ReqError) as ctx:
            cli.list_docs_templates()
        self.assertEqual(ctx.exception.code, 9)


class TestPackagedGuidelinesDistribution(unittest.TestCase):
    """SRS-746/SRS-747: the packaged guidelines distribute the Rust style guide.

    @brief Level 0/1 tests for the packaged Google Rust Style Guide resource.
    @details UUT set: the packaged `guidelines` payload of `cli.RESOURCE_ROOT`
      (Level 0) and the distribution enumerators `cli.generate_guidelines_file_names()`
      plus `cli.generate_guidelines_file_list()` (Level 1, composed over
      `cli._non_symlink_regular_files`). Call graph: package data ->
      `guidelines_dir()` -> `_non_symlink_regular_files()` -> enumerators.
      External dependencies to isolate: none; every probe is a read-only
      filesystem access to git-tracked repository resources, so the suite
      stays deterministic and isolated without mocks.
    """

    RUST_STYLE_GUIDE_FILENAME = "Google_Rust_Style_Guide.md"
    """Bare file name of the packaged Google Rust Style Guide (SRS-746)."""

    VERILOG_STYLE_GUIDE_FILENAME = "lowRISC_Verilog_Coding_Style_Guide.md"
    """Bare file name of the packaged lowRISC Verilog & SystemVerilog Style Guide (SRS-835)."""

    SV_DV_STYLE_GUIDE_FILENAME = "lowRISC_SystemVerilog_DV_Coding_Style_Guide.md"
    """Bare file name of the packaged lowRISC SystemVerilog DV Style Guide (SRS-835)."""

    GO_STYLE_GUIDE_FILENAME = "Google_Go_Style_Guide.md"
    """Bare file name of the packaged Google Go Style Guide (SRS-835)."""

    VHDL_STYLE_GUIDE_FILENAME = "VHDL_Style_Guide.md"
    """Bare file name of the packaged VHDL Style Guide (SRS-855)."""

    def test_vhdl_style_guide_is_packaged(self) -> None:
        """@brief SRS-855/SRS-856: VHDL_Style_Guide.md ships as a packaged guideline.
        @satisfies SRS-855, SRS-856
        """
        guide = cli.RESOURCE_ROOT / "guidelines" / self.VHDL_STYLE_GUIDE_FILENAME
        self.assertTrue(guide.is_file())
        self.assertFalse(guide.name.startswith("."))
        self.assertGreater(guide.stat().st_size, 0)
        head = guide.read_text(encoding="utf-8")[:500]
        self.assertIn("vhdl-style-guide", head)

    def test_vhdl_style_guide_is_enumerated(self) -> None:
        """@brief SRS-855/SRS-856: the VHDL guide enters the %%GUIDELINES_FILES%% pipeline.
        @satisfies SRS-855, SRS-856
        """
        guide = cli.RESOURCE_ROOT / "guidelines" / self.VHDL_STYLE_GUIDE_FILENAME
        names = cli.generate_guidelines_file_names()
        file_list = cli.generate_guidelines_file_list()
        expected_entry = f"`{cli.format_home_relative_path(guide)}`"
        self.assertIn(self.VHDL_STYLE_GUIDE_FILENAME, names)
        self.assertIn(expected_entry, file_list)

    def test_verilog_style_guide_is_packaged(self) -> None:
        """! @brief SRS-835/SRS-836: Verilog, SystemVerilog DV, and Go style guides ship as packaged guidelines.
        @satisfies SRS-835, SRS-836
        """
        guide = cli.RESOURCE_ROOT / "guidelines" / self.VERILOG_STYLE_GUIDE_FILENAME
        self.assertTrue(guide.is_file())
        self.assertFalse(guide.name.startswith("."))
        self.assertGreater(guide.stat().st_size, 0)
        head = guide.read_text(encoding="utf-8")[:500]
        self.assertIn("# lowRISC Verilog & SystemVerilog Coding Style Guide", head)
        self.assertIn("lowRISC Verilog", head)
        self.assertIn("Apache-2.0", head)

        for extra_name in (self.SV_DV_STYLE_GUIDE_FILENAME, self.GO_STYLE_GUIDE_FILENAME):
            extra_guide = cli.RESOURCE_ROOT / "guidelines" / extra_name
            self.assertTrue(extra_guide.is_file(), f"Missing {extra_name}")
            self.assertGreater(extra_guide.stat().st_size, 0)

    def test_verilog_style_guide_is_enumerated(self) -> None:
        """! @brief SRS-835/SRS-836: Verilog, SV DV, and Go guides enter the %%GUIDELINES_FILES%% pipeline.
        @satisfies SRS-835, SRS-836
        """
        names = cli.generate_guidelines_file_names()
        file_list = cli.generate_guidelines_file_list()
        for fname in (
            self.VERILOG_STYLE_GUIDE_FILENAME,
            self.SV_DV_STYLE_GUIDE_FILENAME,
            self.GO_STYLE_GUIDE_FILENAME,
        ):
            guide = cli.RESOURCE_ROOT / "guidelines" / fname
            expected_entry = f"`{cli.format_home_relative_path(guide)}`"
            self.assertIn(fname, names)
            self.assertIn(expected_entry, file_list)

    def test_rust_style_guide_is_packaged(self) -> None:
        """SRS-746: Google_Rust_Style_Guide.md ships as a packaged guideline.

        @brief Verify the packaged guidelines directory holds the Rust guide.
        @details arrange: guide path resolved from the running installation
          root; act: probe entry kind, visibility, and content size; assert:
          the guide exists as a non-hidden regular file with non-empty
          content, proving SRS-274 package-data inclusion of SRS-746.
        """
        # Arrange
        guide = cli.RESOURCE_ROOT / "guidelines" / self.RUST_STYLE_GUIDE_FILENAME
        # Act
        exists_regular = guide.is_file()
        content_length = guide.stat().st_size if exists_regular else 0
        # Assert
        self.assertTrue(exists_regular)
        self.assertFalse(guide.name.startswith("."))
        self.assertGreater(content_length, 0)

    def test_rust_style_guide_is_enumerated(self) -> None:
        """SRS-747: the Rust guide enters the %%GUIDELINES_FILES%% pipeline.

        @brief Verify the distribution enumeration includes the Rust guide.
        @details arrange: packaged guide path; act: run
          `generate_guidelines_file_names()` and
          `generate_guidelines_file_list()`; assert: the bare name appears in
          the deterministic non-symlink file-name list and the backticked
          home-relative rendering computed through
          `format_home_relative_path()` appears in the substitution payload,
          keeping the assertion independent of the runner HOME location.
        """
        # Arrange
        guide = cli.RESOURCE_ROOT / "guidelines" / self.RUST_STYLE_GUIDE_FILENAME
        # Act
        names = cli.generate_guidelines_file_names()
        file_list = cli.generate_guidelines_file_list()
        expected_entry = f"`{cli.format_home_relative_path(guide)}`"
        # Assert
        self.assertIn(self.RUST_STYLE_GUIDE_FILENAME, names)
        self.assertIn(expected_entry, file_list)


class TestUninstallCommand(HomeIsolatedTestCase):
    """SRS-419: uninstall removes req-* skill artifacts from user-level directories."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-remove-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        rc = self.run_cli(
            [
                "--enable",
                "claude",
                "--enable",
                "codex",
            ]
        )
        self.assertEqual(rc, 0)
        rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)

    def test_uninstall_deletes_req_skill_artifacts(self) -> None:
        rc = self.run_cli(["uninstall"])
        self.assertEqual(rc, 0)
        self.assertFalse((self.HOME / ".claude" / "skills" / "req-write").exists())
        self.assertFalse((self.HOME / ".codex" / "skills" / "req-write").exists())

    def test_uninstall_preserves_unrelated_user_content(self) -> None:
        unrelated_skill = self.HOME / ".claude" / "skills" / "user-skill"
        unrelated_skill.mkdir(parents=True, exist_ok=True)
        (unrelated_skill / "SKILL.md").write_text("user\n", encoding="utf-8")
        rc = self.run_cli(["uninstall"])
        self.assertEqual(rc, 0)
        self.assertTrue((unrelated_skill / "SKILL.md").exists())

    def test_uninstall_without_global_config_fails(self) -> None:
        (self.HOME / ".config" / "cli-usereq" / "config.json").unlink()
        rc = self.run_cli(["uninstall"])
        self.assertNotEqual(rc, 0)


class TestInstallationSummaryTable(HomeIsolatedTestCase):
    """SRS-036/SRS-049/SRS-290/SRS-291/SRS-294: installation summary table rendering."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-table-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def capture_install(self, *providers: str) -> str:
        argv = [
            "--prj-base",
            str(self.TEST_DIR),
        ]
        for provider in providers:
            argv.extend(["--enable", provider])
        argv.append("install")
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(argv)
        self.assertEqual(rc, 0)
        return mock_stdout.getvalue()

    @staticmethod
    def strip_ansi(text: str) -> str:
        """Remove the ANSI sequences emitted around table border glyphs."""
        return text.replace("\033[91m", "").replace("\033[0m", "")

    def test_table_renders_provider_and_skills_rows(self) -> None:
        output = self.capture_install("codex", "pi")
        self.assertIn("codex", output)
        self.assertIn("pi", output)
        self.assertIn("Skills Installed", output)
        # SRS-636/SRS-637: rounded borders and double-line header separator render.
        self.assertIn("╭", output)
        self.assertIn("╞", output)
        # SRS-636: square corner glyphs must never render on any table border.
        clean = self.strip_ansi(output)
        self.assertNotIn("\u250c", clean)
        self.assertNotIn("\u2514", clean)
        # SRS-637: the header separator carries the double-line column junction.
        self.assertIn("\u256a", clean)
        # SRS-638: inter-row separators stay single-line with a \u253c junction.
        self.assertIn("\u253c", clean)

    def test_table_contains_exactly_provider_and_skills_columns(self) -> None:
        """SRS-291/SRS-294: exactly the Provider and Skills Installed columns render."""
        output = self.capture_install("codex")
        self.assertIn("Provider", output)
        self.assertIn("Skills Installed", output)
        self.assertNotIn("Modules Installed", output)
        self.assertNotIn("Prompts Installed", output)

    def test_table_rows_are_alphabetical(self) -> None:
        """SRS-485: provider rows print in alphabetical order."""
        output = self.capture_install("pi", "codex", "openclaw")
        clean = self.strip_ansi(output)
        providers = []
        for line in clean.splitlines():
            if line.startswith("\u2502"):
                cell = line.split("\u2502")[1].strip()
                if cell and cell != "Provider":
                    providers.append(cell)
        self.assertEqual(providers, ["codex", "openclaw", "pi"])

    def test_table_wraps_skills_column(self) -> None:
        """SRS-290/SRS-293: Skills Installed wraps at a maximum width of 50 characters."""
        output = self.capture_install("codex")
        clean = self.strip_ansi(output)
        table_lines = [line for line in clean.splitlines() if line.startswith("\u2502")]
        self.assertTrue(table_lines, "Installation table must be rendered")
        for line in table_lines:
            cells = line.split("\u2502")
            self.assertLessEqual(len(cells[2].strip()), 50)
        continuation_rows = [
            line for line in table_lines if not line.split("\u2502")[1].strip()
        ]
        self.assertTrue(
            continuation_rows,
            "Skills Installed must wrap onto subsequent lines",
        )


class TestUserLevelPathHelpers(unittest.TestCase):
    """SRS-381..SRS-386/SRS-462/SRS-463/SRS-486/SRS-493: user-level skills path helpers."""

    def test_get_global_config_path_under_home(self) -> None:
        with patch("usereq.cli.home_dir", return_value=Path("/tmp/testhome")):  # nosec B108
            path = cli.get_global_config_path()
        self.assertEqual(path, Path("/tmp/testhome/.config/cli-usereq/config.json"))  # nosec B108

    def test_provider_skills_roots(self) -> None:
        with patch("usereq.cli.home_dir", return_value=Path("/tmp/testhome")):  # nosec B108
            self.assertEqual(
                cli.provider_skills_root("antigravity"),
                Path("/tmp/testhome/.gemini/config/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("claude"),
                Path("/tmp/testhome/.claude/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("codex"),
                Path("/tmp/testhome/.codex/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("copilot"),
                Path("/tmp/testhome/.copilot/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("openclaw"),
                Path("/tmp/testhome/.openclaw/workspace/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("opencode"),
                Path("/tmp/testhome/.config/opencode/skills"),  # nosec B108
            )
            self.assertEqual(
                cli.provider_skills_root("pi"),
                Path("/tmp/testhome/.pi/agent/skills"),  # nosec B108
            )

    def test_provider_skills_path_renders_home_relative(self) -> None:
        with patch("usereq.cli.home_dir", return_value=Path("/tmp/testhome")):  # nosec B108
            self.assertEqual(cli.provider_skills_path("pi"), "~/.pi/agent/skills")
            self.assertEqual(cli.provider_skills_path("codex"), "~/.codex/skills")
            self.assertEqual(cli.provider_skills_path("copilot"), "~/.copilot/skills")
            self.assertEqual(
                cli.provider_skills_path("openclaw"),
                "~/.openclaw/workspace/skills",
            )

    def test_provider_skills_path_keeps_symlinked_config_prefix(self) -> None:
        """SRS-385/SRS-463: symlinked HOME subpaths keep the hardcoded rendering.

        expected_output: `provider_skills_path("opencode")` renders the hardcoded
        home-relative skills root `~/.config/opencode/skills` even when
        `<HOME>/.config` is a symbolic link to a backup directory.
        """
        home = Path(tempfile.mkdtemp(prefix="usereq-symlink-home-"))
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        backup_config = home / "My-Backup" / "config"
        backup_config.mkdir(parents=True)
        (home / ".config").symlink_to(backup_config, target_is_directory=True)
        with patch("usereq.cli.home_dir", return_value=home):
            self.assertEqual(
                cli.provider_skills_path("opencode"),
                "~/.config/opencode/skills",
            )

    def test_unknown_provider_raises(self) -> None:
        with patch("usereq.cli.home_dir", return_value=Path("/tmp/testhome")), self.assertRaises(cli.ReqError):  # nosec B108
            cli.provider_skills_root("bogus")
        with patch("usereq.cli.home_dir", return_value=Path("/tmp/testhome")), self.assertRaises(cli.ReqError):  # nosec B108
            cli.provider_skills_path("bogus")


class TestGitCheckCommand(HomeIsolatedTestCase):
    """SRS-311/SRS-312/SRS-391: git-check executes git in --git-base."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-git-check-"))
        make_git_repo(self.TEST_DIR)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def test_git_check_on_clean_repo_succeeds(self) -> None:
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
                patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
            ):
                rc = cli.main(["git-check", "--git-base", str(self.TEST_DIR)])
            self.assertEqual(rc, 0)
            self.assertEqual(mock_stdout.getvalue(), "")
            self.assertEqual(mock_stderr.getvalue(), "")
        finally:
            os.chdir(prev_cwd)

    def test_git_check_on_dirty_repo_fails(self) -> None:
        """SRS-312: dirty repo prints the error to stdout and exits non-zero."""
        (self.TEST_DIR / "dirty.txt").write_text("dirty", encoding="utf-8")
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
                patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
            ):
                rc = cli.main(["git-check", "--git-base", str(self.TEST_DIR)])
            self.assertNotEqual(rc, 0)
            self.assertIn("ERROR: Git status unclear!", mock_stdout.getvalue())
            self.assertEqual(
                mock_stderr.getvalue().strip(), "ERROR: Git status unclear!"
            )
        finally:
            os.chdir(prev_cwd)

    def test_git_check_requires_git_base(self) -> None:
        """SRS-397/SRS-405: git-check without --git-base exits with code 1."""
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = cli.main(["git-check"])
        self.assertEqual(rc, 1)
        self.assertIn("--git-base", mock_stderr.getvalue())

    def test_git_check_outside_git_repo_fails(self) -> None:
        non_git = Path(tempfile.mkdtemp(prefix="usereq-nongit-"))
        self.addCleanup(shutil.rmtree, non_git, ignore_errors=True)
        prev_cwd = Path.cwd()
        try:
            os.chdir(non_git)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(["git-check", "--git-base", str(non_git)])
            self.assertNotEqual(rc, 0)
        finally:
            os.chdir(prev_cwd)


class TestDocsCheckCommand(HomeIsolatedTestCase):
    """SRS-313..SRS-317: docs-check uses hardcoded usereq/docs."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-docs-check-"))
        (self.TEST_DIR / "usereq" / "docs").mkdir(parents=True, exist_ok=True)
        (self.TEST_DIR / "tests").mkdir(exist_ok=True)
        (self.TEST_DIR / "src").mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.run_cli(
            [
                "--prj-base",
                str(self.TEST_DIR),
                "--enable",
                "codex",
            ]
        )

    def test_docs_check_all_present_succeeds(self) -> None:
        for name in ("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"):
            (self.TEST_DIR / "usereq" / "docs" / name).write_text("doc\n", encoding="utf-8")
        with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
            rc = cli.main(["docs-check", "--prj-base", str(self.TEST_DIR)])
        self.assertEqual(rc, 0)

    def test_docs_check_missing_requirements(self) -> None:
        (self.TEST_DIR / "usereq" / "docs" / "WORKFLOW.md").write_text("doc\n", encoding="utf-8")
        (self.TEST_DIR / "usereq" / "docs" / "REFERENCES.md").write_text("doc\n", encoding="utf-8")
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            rc = cli.main(["docs-check", "--prj-base", str(self.TEST_DIR)])
        self.assertNotEqual(rc, 0)
        self.assertIn("REQUIREMENTS.md", mock_stdout.getvalue())

    def test_docs_check_requires_prj_base(self) -> None:
        """SRS-396/SRS-405: docs-check without --prj-base exits with code 1."""
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = cli.main(["docs-check"])
        self.assertEqual(rc, 1)
        self.assertIn("--prj-base", mock_stderr.getvalue())


class TestGitWtNameCommand(HomeIsolatedTestCase):
    """SRS-318/SRS-319/SRS-391: git-wt-name uses --git-base."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-wt-name-"))
        make_git_repo(self.TEST_DIR)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def test_git_wt_name_format(self) -> None:
        """! @brief Verify git-wt-name emits YYYYMMDDHHmmss-<6hex> format.
        @satisfies SRS-318, SRS-319
        """
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
            ):
                rc = cli.main(["git-wt-name", "--git-base", str(self.TEST_DIR)])
            self.assertEqual(rc, 0)
            value = mock_stdout.getvalue().strip()
        finally:
            os.chdir(prev_cwd)
        self.assertRegex(
            value,
            rf"^useReq-{re.escape(self.TEST_DIR.name)}-master-\d{{14}}-[0-9a-f]{{6}}$",
        )

    def test_git_wt_name_same_second_uniqueness_and_collision_probing(self) -> None:
        """! @brief Verify git-wt-name produces unique names within the same second and probes around existing branches/paths.
        @satisfies SRS-319
        """
        fixed_now = datetime(2026, 12, 20, 12, 34, 56)
        colliding_branch = f"useReq-{self.TEST_DIR.name}-master-20261220123456-aaaaaa"
        colliding_dir = self.TEST_DIR.parent / f"useReq-{self.TEST_DIR.name}-master-20261220123456-bbbbbb"
        colliding_dir.mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, colliding_dir, ignore_errors=True)
        subprocess.run(  # nosec B603 B607
            ["git", "branch", colliding_branch],
            cwd=str(self.TEST_DIR),
            check=True,
            capture_output=True,
        )
        self.addCleanup(
            subprocess.run,
            ["git", "branch", "-D", colliding_branch],
            cwd=str(self.TEST_DIR),
            capture_output=True,
            check=False,
        )
        fake_dt = MagicMock()
        fake_dt.now.return_value = fixed_now
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.datetime", fake_dt),
            patch("usereq.cli.secrets.token_hex", side_effect=["aaaaaa", "bbbbbb", "cccccc", "dddddd"]),
            patch("sys.stdout", new_callable=io.StringIO) as out1,
        ):
            rc1 = cli.main(["git-wt-name", "--git-base", str(self.TEST_DIR)])
        self.assertEqual(rc1, 0)
        name1 = out1.getvalue().strip()
        self.assertEqual(
            name1,
            f"useReq-{self.TEST_DIR.name}-master-20261220123456-cccccc",
        )
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.datetime", fake_dt),
            patch("usereq.cli.secrets.token_hex", side_effect=["dddddd"]),
            patch("sys.stdout", new_callable=io.StringIO) as out2,
        ):
            rc2 = cli.main(["git-wt-name", "--git-base", str(self.TEST_DIR)])
        self.assertEqual(rc2, 0)
        name2 = out2.getvalue().strip()
        self.assertNotEqual(name1, name2)

    def test_git_wt_name_outside_git_repo_fails(self) -> None:
        non_git = Path(tempfile.mkdtemp(prefix="usereq-nongit-"))
        self.addCleanup(shutil.rmtree, non_git, ignore_errors=True)
        prev_cwd = Path.cwd()
        try:
            os.chdir(non_git)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(["git-wt-name", "--git-base", str(non_git)])
            self.assertNotEqual(rc, 0)
        finally:
            os.chdir(prev_cwd)


class TestGitWtCreateDeleteCommands(HomeIsolatedTestCase):
    """SRS-320..SRS-332/SRS-335/SRS-391/SRS-664: worktree create/delete with --git-base."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-wt-cd-"))
        make_git_repo(self.TEST_DIR)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        parent = self.TEST_DIR.parent
        self.addCleanup(
            subprocess.run,
            ["git", "worktree", "remove", "--force", str(parent / "wt-test-wt")]
            if (parent / "wt-test-wt").exists()
            else ["true"],
            capture_output=True,
        )

    def test_wt_create_invalid_name_fails(self) -> None:
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    ["git-wt-create", "bad/name", "--git-base", str(self.TEST_DIR)]
                )
            self.assertNotEqual(rc, 0)
        finally:
            os.chdir(prev_cwd)

    def test_wt_create_failure_does_not_change_cwd(self) -> None:
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                cli.main(
                    ["git-wt-create", "in valid", "--git-base", str(self.TEST_DIR)]
                )
            self.assertEqual(Path.cwd(), self.TEST_DIR)
        finally:
            os.chdir(prev_cwd)

    def test_wt_create_and_delete_roundtrip(self) -> None:
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-roundtrip-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-roundtrip-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertTrue(wt_path.is_dir())
            self.assertEqual(Path.cwd(), self.TEST_DIR)
            rc = cli.main(
                [
                    "git-wt-delete",
                    "usereq-roundtrip-wt",
                    "--git-base",
                    str(self.TEST_DIR),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertFalse(wt_path.exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-roundtrip-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_delete_rejects_partial_name_matches(self) -> None:
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-partial-full",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertEqual(rc, 0)
            rc = cli.main(
                ["git-wt-delete", "usereq-partial", "--git-base", str(self.TEST_DIR)]
            )
            self.assertNotEqual(rc, 0)
        finally:
            subprocess.run(  # nosec B603 B607
                [
                    "git",
                    "worktree",
                    "remove",
                    "--force",
                    str(self.TEST_DIR.parent / "usereq-partial-full"),
                ],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-partial-full"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_delete_nonexistent_fails(self) -> None:
        prev_cwd = Path.cwd()
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-delete",
                        "does-not-exist",
                        "--git-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertNotEqual(rc, 0)
        finally:
            os.chdir(prev_cwd)

    def test_wt_create_requires_prj_base(self) -> None:
        """SRS-320/SRS-395/SRS-461: git-wt-create without --prj-base exits non-zero."""
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-noprj-wt"
        try:
            os.chdir(self.TEST_DIR)
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
            ):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-noprj-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertNotEqual(rc, 0)
            self.assertIn("--prj-base", mock_stderr.getvalue())
            self.assertFalse(wt_path.exists())
        finally:
            os.chdir(prev_cwd)

    def test_wt_create_copies_venv_from_prj_base(self) -> None:
        """! @brief Verify contained --prj-base/.venv is copied preserving relative path.
        @satisfies SRS-330, SRS-335
        """
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        venv = prj_dir / ".venv"
        venv.mkdir()
        (venv / "pyvenv.cfg").write_text("cfg\n", encoding="utf-8")
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-venv-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-venv-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertTrue((wt_path / "subproject" / ".venv" / "pyvenv.cfg").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-venv-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_create_skips_copy_when_prj_venv_absent(self) -> None:
        """! @brief Verify absent --prj-base/.venv skips copy without error.
        @satisfies SRS-335
        """
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-noven-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-noven-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertFalse((wt_path / "subproject" / ".venv").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-noven-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_create_never_copies_git_base_venv(self) -> None:
        """! @brief Verify --git-base/.venv is never used as the .venv copy source.
        @satisfies SRS-335
        """
        git_venv = self.TEST_DIR / ".venv"
        git_venv.mkdir(exist_ok=True)
        (git_venv / "pyvenv.cfg").write_text("cfg\n", encoding="utf-8")
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-nofb-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-nofb-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertFalse((wt_path / ".venv").exists())
            self.assertFalse((wt_path / "subproject" / ".venv").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-nofb-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_create_copies_node_modules_from_prj_base(self) -> None:
        """! @brief Verify contained --prj-base/node_modules is copied preserving relative path.
        @satisfies SRS-664, SRS-665
        """
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        nm = prj_dir / "node_modules"
        nm.mkdir()
        (nm / "probe.js").write_text("export {};\n", encoding="utf-8")
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-nm-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-nm-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertTrue((wt_path / "subproject" / "node_modules" / "probe.js").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-nm-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_create_skips_copy_when_prj_node_modules_absent(self) -> None:
        """! @brief Verify absent --prj-base/node_modules skips copy without error.
        @satisfies SRS-664
        """
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-nonm-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-nonm-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertFalse((wt_path / "subproject" / "node_modules").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-nonm-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_wt_create_never_copies_git_base_node_modules(self) -> None:
        """! @brief Verify --git-base/node_modules is never used as copy source.
        @satisfies SRS-664, SRS-665
        """
        git_nm = self.TEST_DIR / "node_modules"
        git_nm.mkdir(exist_ok=True)
        (git_nm / "probe.js").write_text("export {};\n", encoding="utf-8")
        prj_dir = self.TEST_DIR / "subproject"
        prj_dir.mkdir(exist_ok=True)
        prev_cwd = Path.cwd()
        wt_path = self.TEST_DIR.parent / "usereq-nonmgit-wt"
        try:
            os.chdir(self.TEST_DIR)
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc = cli.main(
                    [
                        "git-wt-create",
                        "usereq-nonmgit-wt",
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertFalse((wt_path / "node_modules").exists())
            self.assertFalse((wt_path / "subproject" / "node_modules").exists())
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", "usereq-nonmgit-wt"],
                cwd=str(self.TEST_DIR),
                capture_output=True, check=False,
            )
            os.chdir(prev_cwd)

    def test_validate_wt_name_hardened_rules(self) -> None:
        """! @brief Verify validate_wt_name rejects leading '-', internal '..', and trailing '.'.
        @satisfies SRS-321, SRS-326
        """
        for bad in ("", ".", "..", "-leading", "--force", "foo..bar", "../sibling", "trail."):
            self.assertFalse(cli.validate_wt_name(bad), f"Expected invalid: {bad!r}")
        for good in ("useReq-proj-main-20261220120000-a1b2c3", "wt_1.0", "feature-a"):
            self.assertTrue(cli.validate_wt_name(good), f"Expected valid: {good!r}")

    def test_wt_create_rejects_out_of_repo_prj_base_before_worktree_add(self) -> None:
        """! @brief Reject --prj-base outside --git-base before creating worktree or branch.
        @satisfies SRS-320, SRS-335, SRS-664
        """
        outside_prj = Path(tempfile.mkdtemp(prefix="usereq-outside-prj-"))
        self.addCleanup(shutil.rmtree, outside_prj, ignore_errors=True)
        wt_name = "usereq-outside-wt"
        wt_path = self.TEST_DIR.parent / wt_name
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = cli.main(
                [
                    "git-wt-create",
                    wt_name,
                    "--git-base",
                    str(self.TEST_DIR),
                    "--prj-base",
                    str(outside_prj),
                ]
            )
        self.assertNotEqual(rc, 0)
        self.assertIn("--prj-base", mock_stderr.getvalue())
        self.assertFalse(wt_path.exists())
        self.assertFalse(cli._git_branch_exists(self.TEST_DIR, wt_name))

    def test_wt_create_rejects_existing_branch_without_destroying_it(self) -> None:
        """! @brief Pre-existing local branch is rejected without reusing or deleting it.
        @satisfies SRS-322, SRS-331
        """
        wt_name = "usereq-existing-branch"
        subprocess.run(  # nosec B603 B607
            ["git", "branch", wt_name],
            cwd=str(self.TEST_DIR),
            check=True,
            capture_output=True,
        )
        self.addCleanup(
            subprocess.run,
            ["git", "branch", "-D", wt_name],
            cwd=str(self.TEST_DIR),
            capture_output=True,
            check=False,
        )
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stdout", new_callable=io.StringIO),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = cli.main(
                [
                    "git-wt-create",
                    wt_name,
                    "--git-base",
                    str(self.TEST_DIR),
                    "--prj-base",
                    str(self.TEST_DIR),
                ]
            )
        self.assertNotEqual(rc, 0)
        self.assertTrue(cli._git_branch_exists(self.TEST_DIR, wt_name))
        self.assertFalse((self.TEST_DIR.parent / wt_name).exists())

    def test_wt_create_json_emits_schema_v1_metadata(self) -> None:
        """! @brief Verify git-wt-create --json emits schema_version 1 metadata with resolved paths and base_commit.
        @satisfies SRS-320, SRS-322
        """
        prj_dir = self.TEST_DIR / "subapp"
        prj_dir.mkdir(exist_ok=True)
        wt_name = "usereq-json-wt"
        wt_path = self.TEST_DIR.parent / wt_name
        try:
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
            ):
                rc = cli.main(
                    [
                        "git-wt-create",
                        wt_name,
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(prj_dir),
                        "--json",
                    ]
                )
            self.assertEqual(rc, 0)
            payload = json.loads(mock_stdout.getvalue())
            self.assertEqual(payload["schema_version"], 1)
            self.assertEqual(payload["wt_name"], wt_name)
            self.assertEqual(payload["git_base"], str(self.TEST_DIR.resolve()))
            self.assertEqual(payload["prj_base"], str(prj_dir.resolve()))
            self.assertEqual(payload["wt_git_base"], str(wt_path.resolve()))
            self.assertEqual(payload["wt_prj_base"], str((wt_path / "subapp").resolve()))
            self.assertEqual(payload["rel_prj_path"], "subapp")
            self.assertEqual(payload["branch"], wt_name)
            self.assertRegex(payload["base_commit"], r"^[0-9a-f]{40}$")
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True,
                check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", wt_name],
                cwd=str(self.TEST_DIR),
                capture_output=True,
                check=False,
            )

    def test_wt_create_partial_creation_rollback_and_remove_failure_guard(self) -> None:
        """! @brief Verify post-create seeding failure rolls back worktree/branch, and rollback never runs branch -D if worktree remove fails.
        @satisfies SRS-331
        """
        prj_dir = self.TEST_DIR / "subapp"
        prj_dir.mkdir(exist_ok=True)
        (prj_dir / ".venv").mkdir()
        wt_name = "usereq-rollback-wt"
        wt_path = self.TEST_DIR.parent / wt_name
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.shutil.copytree", side_effect=OSError("disk full")),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = cli.main(
                [
                    "git-wt-create",
                    wt_name,
                    "--git-base",
                    str(self.TEST_DIR),
                    "--prj-base",
                    str(prj_dir),
                ]
            )
        self.assertNotEqual(rc, 0)
        self.assertFalse(wt_path.exists())
        self.assertFalse(cli._git_branch_exists(self.TEST_DIR, wt_name))

        # Direct unit check: _rollback_worktree_create MUST NOT call `git branch -D` when `git worktree remove` fails
        calls: list[list[str]] = []

        def _fake_run(cmd: list[str], *args: Any, **kwargs: Any) -> MagicMock:
            calls.append(list(cmd))
            return MagicMock(returncode=1, stdout="", stderr="remove failed")

        with (
            patch("usereq.cli.subprocess.run", side_effect=_fake_run),
            self.assertRaises(cli.ReqError),
        ):
            cli._rollback_worktree_create(self.TEST_DIR, wt_path, wt_name)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:3], ["git", "worktree", "remove"])

    def test_wt_delete_rejects_traversal_and_invalid_names(self) -> None:
        """! @brief Verify git-wt-delete rejects traversal and option-like names before any git worktree inspection.
        @satisfies SRS-326
        """
        for bad_name in ("../sibling", "foo..bar", "trail."):
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("usereq.cli._list_git_worktrees") as mock_list,
                patch("sys.stdout", new_callable=io.StringIO),
                patch("sys.stderr", new_callable=io.StringIO),
            ):
                rc = cli.main(
                    ["git-wt-delete", bad_name, "--git-base", str(self.TEST_DIR)]
                )
            self.assertNotEqual(rc, 0)
            mock_list.assert_not_called()

    def test_wt_delete_refuses_main_worktree_and_branch_mismatch(self) -> None:
        """! @brief Verify git-wt-delete refuses main worktree deletion and checked-out branch mismatch.
        @satisfies SRS-327, SRS-814
        """
        # Attempt to delete the main worktree by its own directory name
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stdout", new_callable=io.StringIO) as mock_out,
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc_main = cli.main(
                ["git-wt-delete", self.TEST_DIR.name, "--git-base", str(self.TEST_DIR)]
            )
        self.assertNotEqual(rc_main, 0)
        self.assertIn("main worktree", mock_out.getvalue())
        self.assertTrue(self.TEST_DIR.is_dir())

        # Create a worktree, then switch its checked-out branch to a different branch
        wt_name = "usereq-mismatch-wt"
        other_branch = "usereq-other-branch"
        wt_path = self.TEST_DIR.parent / wt_name
        try:
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc_create = cli.main(
                    [
                        "git-wt-create",
                        wt_name,
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertEqual(rc_create, 0)
            subprocess.run(  # nosec B603 B607
                ["git", "checkout", "-b", other_branch],
                cwd=str(wt_path),
                check=True,
                capture_output=True,
            )
            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("sys.stdout", new_callable=io.StringIO) as mock_out2,
                patch("sys.stderr", new_callable=io.StringIO),
            ):
                rc_del = cli.main(
                    ["git-wt-delete", wt_name, "--git-base", str(self.TEST_DIR)]
                )
            self.assertNotEqual(rc_del, 0)
            self.assertIn("expected", mock_out2.getvalue())
            self.assertTrue(wt_path.is_dir())
            self.assertTrue(cli._git_branch_exists(self.TEST_DIR, wt_name))
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True,
                check=False,
            )
            for br in (wt_name, other_branch):
                subprocess.run(  # nosec B603 B607
                    ["git", "branch", "-D", br],
                    cwd=str(self.TEST_DIR),
                    capture_output=True,
                    check=False,
                )

    def test_wt_delete_propagates_req_error_on_worktree_list_failure(self) -> None:
        """! @brief Verify git-wt-delete fails closed with exit 3 when git worktree list fails.
        @satisfies SRS-327, SRS-814
        """
        real_run = subprocess.run

        def _fail_list(cmd: list[str], *args: Any, **kwargs: Any) -> Any:
            if isinstance(cmd, list) and cmd[:3] == ["git", "worktree", "list"]:
                return MagicMock(returncode=128, stdout="", stderr="fatal: list failed")
            return real_run(cmd, *args, **kwargs)

        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.subprocess.run", side_effect=_fail_list),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = cli.main(
                ["git-wt-delete", "any-valid-wt", "--git-base", str(self.TEST_DIR)]
            )
        self.assertEqual(rc, 3)

    def test_wt_delete_worktree_remove_failure_prevents_branch_delete(self) -> None:
        """! @brief Verify git-wt-delete never calls `git branch -D` if `git worktree remove` fails.
        @satisfies SRS-328, SRS-332
        """
        wt_name = "usereq-rmfail-wt"
        wt_path = self.TEST_DIR.parent / wt_name
        try:
            with patch("usereq.cli.maybe_notify_newer_version", autospec=True):
                rc_create = cli.main(
                    [
                        "git-wt-create",
                        wt_name,
                        "--git-base",
                        str(self.TEST_DIR),
                        "--prj-base",
                        str(self.TEST_DIR),
                    ]
                )
            self.assertEqual(rc_create, 0)
            real_run = subprocess.run
            branch_delete_called = False

            def _fail_remove(cmd: list[str], *args: Any, **kwargs: Any) -> Any:
                nonlocal branch_delete_called
                if isinstance(cmd, list) and cmd[:3] == ["git", "worktree", "remove"]:
                    return MagicMock(returncode=1, stdout="", stderr="locked worktree")
                if isinstance(cmd, list) and cmd[:3] == ["git", "branch", "-D"]:
                    branch_delete_called = True
                return real_run(cmd, *args, **kwargs)

            with (
                patch("usereq.cli.maybe_notify_newer_version", autospec=True),
                patch("usereq.cli.subprocess.run", side_effect=_fail_remove),
                patch("sys.stdout", new_callable=io.StringIO),
                patch("sys.stderr", new_callable=io.StringIO),
            ):
                rc_del = cli.main(
                    ["git-wt-delete", wt_name, "--git-base", str(self.TEST_DIR)]
                )
            self.assertNotEqual(rc_del, 0)
            self.assertFalse(branch_delete_called)
            self.assertTrue(cli._git_branch_exists(self.TEST_DIR, wt_name))
        finally:
            subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", "--force", str(wt_path)],
                cwd=str(self.TEST_DIR),
                capture_output=True,
                check=False,
            )
            subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", wt_name],
                cwd=str(self.TEST_DIR),
                capture_output=True,
                check=False,
            )


class TestGitPathRemovedCommand(HomeIsolatedTestCase):
    """SRS-333/SRS-334/SRS-347: --git-path is removed legacy behavior and is not parsed."""

    def test_git_path_flag_is_not_parsed(self) -> None:
        """SRS-333/SRS-334: --git-path must be rejected by the parser."""
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO),self.assertRaises(SystemExit)
        ):
            cli.main(["--git-path", "--git-base", str(tempfile.gettempdir())])

    def test_git_path_get_base_path_is_not_parsed(self) -> None:
        """SRS-347: --get-base-path is no longer parsed."""
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO),self.assertRaises(SystemExit)
        ):
            cli.main(["--get-base-path"])


class TestStaticCheckConfig(HomeIsolatedTestCase):
    """SRS-248..SRS-252: static-check configuration persistence."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-scfg-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.seed_directory_config(self.TEST_DIR)
        self.base_argv = [
            "--prj-base",
            str(self.TEST_DIR),
        ]

    def test_enable_static_check_saved_to_project_config(self) -> None:
        with patch("shutil.which", side_effect=_which_resolves("mypy")):
            rc = self.run_cli(
                self.base_argv
                + [
                    "--enable",
                    "codex",
                    "--enable-static-check",
                    "Python=Command,mypy,--strict",
                ]
            )
        self.assertEqual(rc, 0)
        config_path = self.TEST_DIR / ".usereq.conf"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(sorted(data["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(data["static-check"]["Python"]["enabled"], "enable")
        self.assertEqual(
            data["static-check"]["Python"]["checkers"][-1],
            {"module": "Command", "cmd": "mypy", "params": ["--strict"]},
        )
        self.assertEqual(
            data["static-check"]["Python"]["checkers"][:-1],
            cli.DEFAULT_STATIC_CHECK["Python"],
        )

    def test_install_preserves_existing_static_check_entries(self) -> None:
        with patch("shutil.which", side_effect=_which_resolves("mypy", "flake8")):
            self.run_cli(
                self.base_argv
                + [
                    "--enable",
                    "codex",
                    "--enable-static-check",
                    "Python=Command,mypy,--strict",
                ]
            )
            rc = self.run_cli(
                self.base_argv
                + [
                    "--enable-static-check",
                    "Python=Command,flake8,--max-line-length=100",
                    "install",
                ]
            )
        self.assertEqual(rc, 0)
        config_path = self.TEST_DIR / ".usereq.conf"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        cmds = [e["cmd"] for e in data["static-check"]["Python"]["checkers"]]
        self.assertEqual(cmds, ["pyright", "ruff", "bandit", "mypy", "flake8"])

    def test_identity_duplicate_entries_discarded(self) -> None:
        with patch("shutil.which", side_effect=_which_resolves("mypy")):
            rc = self.run_cli(
                self.base_argv
                + [
                    "--enable",
                    "codex",
                    "--enable-static-check",
                    "Python=Command,mypy,--strict",
                    "--enable-static-check",
                    "Python=Command,mypy,--strict",
                ]
            )
        self.assertEqual(rc, 0)
        config_path = self.TEST_DIR / ".usereq.conf"
        data = json.loads(config_path.read_text(encoding="utf-8"))
        mypy_entries = [
            e
            for e in data["static-check"]["Python"]["checkers"]
            if e.get("cmd") == "mypy"
        ]
        self.assertEqual(len(mypy_entries), 1)


class TestSetDirectoryCommands(HomeIsolatedTestCase):
    """SRS-396..SRS-401/SRS-406: directory configuration commands."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-setdirs-"))
        for sub in ("docs", "tests", "src", "app"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def read_config(self) -> dict:
        """Read `<prj-base>/.usereq.conf`; an absent file is an empty payload."""
        config_path = self.TEST_DIR / ".usereq.conf"
        if not config_path.is_file():
            return {}
        return json.loads(config_path.read_text(encoding="utf-8"))

    def test_removed_set_directory_subcommands_are_rejected(self) -> None:
        """SRS-398..SRS-400/SRS-406/SRS-658: set-docs-dir, set-src-dir, set-tests-dir are rejected."""
        for argv in (
            ["--prj-base", str(self.TEST_DIR), "set-docs-dir", "docs"],
            ["--prj-base", str(self.TEST_DIR), "set-src-dir", "src", "app"],
            ["--prj-base", str(self.TEST_DIR), "set-tests-dir", "tests"],
            ["set-docs-dir", "docs"],
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                self.run_cli(argv)
        self.assertFalse((self.TEST_DIR / ".usereq.conf").exists())


class TestProjectLocalConfigStorage(HomeIsolatedTestCase):
    """SRS-768..SRS-772/SRS-780: project-local `<prj-base>/.usereq.conf` storage."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-localcfg-"))
        for sub in ("usereq/docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.project_config = self.TEST_DIR / ".usereq.conf"
        self.global_config = self.HOME / ".config" / "cli-usereq" / "config.json"
        self.base_argv = ["--prj-base", str(self.TEST_DIR)]

    def read_project_config(self) -> dict:
        """Read `<prj-base>/.usereq.conf`; an absent file is an empty payload."""
        if not self.project_config.is_file():
            return {}
        return json.loads(self.project_config.read_text(encoding="utf-8"))

    def write_project_config(self, payload: dict) -> None:
        """Persist a raw payload as `<prj-base>/.usereq.conf`."""
        self.project_config.write_text(json.dumps(payload), encoding="utf-8")

    def test_project_config_path_resolves_under_prj_base(self) -> None:
        """SRS-768: the project-local configuration file resolves as `<prj-base>/.usereq.conf`."""
        self.assertEqual(cli.get_project_config_path(self.TEST_DIR), self.project_config)

    def test_default_values_are_persisted(self) -> None:
        """SRS-768/SRS-770/SRS-780: explicit write persists static-check defaults only."""
        rc = self.run_cli(self.base_argv + ["--reset-static-check"])
        self.assertEqual(rc, 0)
        self.assertTrue(self.project_config.is_file())
        stored = self.read_project_config()
        self.assertEqual(sorted(stored), sorted(cli.PROJECT_CONFIG_KEYS))
        self.assertEqual(sorted(stored["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(
            cli.load_config(self.TEST_DIR),
            {"docs-dir": "usereq/docs", "tests-dir": "tests", "src-dir": "src"},
        )

    def test_stored_default_equal_value_is_retained_on_write(self) -> None:
        """SRS-768/SRS-770/SRS-780: unknown third-party keys survive explicit writes."""
        self.write_project_config({"custom-meta": {"owner": "team"}})
        rc = self.run_cli(self.base_argv + ["--reset-static-check"])
        self.assertEqual(rc, 0)
        self.assertTrue(self.project_config.is_file())
        stored = self.read_project_config()
        self.assertEqual(stored["custom-meta"], {"owner": "team"})
        self.assertEqual(sorted(stored["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK))

    def test_directory_and_static_check_keys_never_persist_globally(self) -> None:
        """SRS-769/SRS-770: static-check persists only in `<prj-base>/.usereq.conf`."""
        with patch("shutil.which", side_effect=_which_resolves("pylint")):
            rc = self.run_cli(
                self.base_argv
                + ["--enable", "codex", "--enable-static-check", "Python=Command,pylint"]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(sorted(self.read_project_config()), sorted(cli.PROJECT_CONFIG_KEYS))
        global_data = json.loads(self.global_config.read_text(encoding="utf-8"))
        self.assertEqual(sorted(global_data), ["auto-install", "providers"])

    def test_static_check_flags_require_prj_base(self) -> None:
        """SRS-415/SRS-741/SRS-772: static-check configuration commands exit with code 1 without --prj-base."""
        with patch("shutil.which", side_effect=_which_resolves("pylint")):
            for argv in (
                ["--enable-static-check", "Python=Command,pylint"],
                ["--disable-static-check", "Python"],
                ["--reset-static-check"],
            ):
                with self.subTest(argv=argv):
                    with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
                        rc = self.run_cli(argv)
                    self.assertEqual(rc, 1)
                    self.assertIn("--prj-base", mock_stderr.getvalue())
        self.assertFalse(self.global_config.exists())
        self.assertFalse(self.project_config.exists())

    def test_config_schema_commands_route_by_scope(self) -> None:
        """SRS-770/SRS-775..SRS-777: configuration schema commands route reads and writes by scope."""
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(["--set", "Configuration:static-check:Python:enabled", "disable"])
        self.assertEqual(rc, 1)
        self.assertIn("--prj-base", mock_stderr.getvalue())
        self.assertEqual(
            self.run_cli(
                self.base_argv
                + ["--set", "Configuration:static-check:Python:enabled", "disable"]
            ),
            0,
        )
        stored_project = self.read_project_config()
        self.assertEqual(sorted(stored_project), sorted(cli.PROJECT_CONFIG_KEYS))
        self.assertEqual(stored_project["static-check"]["Python"]["enabled"], "disable")
        self.assertEqual(
            self.run_cli(self.base_argv + ["--set", "Configuration:auto-install", "false"]),
            0,
        )
        self.assertIs(
            json.loads(self.global_config.read_text(encoding="utf-8"))["auto-install"],
            False,
        )
        self.assertNotIn("auto-install", self.read_project_config())
        for argv, expected in (
            (["--get", "Configuration:static-check:Python:enabled"], "enable"),
            (
                self.base_argv + ["--get", "Configuration:static-check:Python:enabled"],
                "disable",
            ),
        ):
            with self.subTest(argv=argv):
                with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
                    self.assertEqual(self.run_cli(argv), 0)
                self.assertEqual(json.loads(mock_stdout.getvalue()), expected)

    def test_root_section_write_addresses_scope_by_prj_base_presence(self) -> None:
        """SRS-770/SRS-777: root-section --set persists all keys of the addressed scope only."""
        self.assertEqual(
            self.run_cli(
                self.base_argv
                + [
                    "--set",
                    "Configuration",
                    '{"static-check": {"Python": {"enabled": "disable", "checkers": []}}, "providers": ["pi"]}',
                ]
            ),
            0,
        )
        stored_project = self.read_project_config()
        self.assertEqual(sorted(stored_project), sorted(cli.PROJECT_CONFIG_KEYS))
        self.assertEqual(stored_project["static-check"]["Python"]["enabled"], "disable")
        self.assertFalse(self.global_config.exists())
        self.assertEqual(
            self.run_cli(["--set", "Configuration", '{"providers": ["pi"]}']),
            0,
        )
        global_data = json.loads(self.global_config.read_text(encoding="utf-8"))
        self.assertEqual(global_data["providers"], ["pi"])
        self.assertNotIn("static-check", global_data)

    def test_reads_resolve_defaults_in_memory_without_writing_config(self) -> None:
        """!
        @brief SRS-529/SRS-771/SRS-780/SRS-788/SRS-797/SRS-798/SRS-799: config loaders resolve defaults in memory and reject removed keys.
        @satisfies SRS-529, SRS-771, SRS-780, SRS-788, SRS-797, SRS-798, SRS-799
        """
        self.write_project_config({"extra": 42})
        raw_before = self.project_config.read_bytes()
        with patch.object(
            cli.config_cli,
            "write_config",
            side_effect=AssertionError("unexpected config write on read"),
        ):
            loaded = cli.load_config(self.TEST_DIR)
            full_loaded = cli.load_full_config(self.TEST_DIR)
            sc_loaded = cli.load_static_check_from_config(self.TEST_DIR)
        self.assertEqual(
            loaded,
            {"docs-dir": "usereq/docs", "tests-dir": "tests", "src-dir": "src"},
        )
        self.assertEqual(full_loaded["extra"], 42)
        self.assertEqual(sorted(full_loaded["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(sorted(sc_loaded), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(self.project_config.read_bytes(), raw_before)

        self.project_config.unlink()
        with patch.object(
            cli.config_cli,
            "write_config",
            side_effect=AssertionError("unexpected config write on absent project read"),
        ):
            self.assertEqual(
                cli.load_config(self.TEST_DIR),
                {"docs-dir": "usereq/docs", "tests-dir": "tests", "src-dir": "src"},
            )
            self.assertEqual(
                sorted(cli.load_static_check_from_config(self.TEST_DIR)),
                sorted(cli.DEFAULT_STATIC_CHECK),
            )
        self.assertFalse(self.project_config.exists())

        self.assertFalse(self.global_config.exists())
        with patch.object(
            cli.config_cli,
            "write_config",
            side_effect=AssertionError("unexpected config write on global read"),
        ):
            self.assertEqual(cli.load_persisted_providers(), [])
            self.assertTrue(cli.load_auto_install_enabled())
        self.assertFalse(self.global_config.exists())

        self.global_config.parent.mkdir(parents=True, exist_ok=True)
        raw_global = b'{"providers": ["pi"]}'
        self.global_config.write_bytes(raw_global)
        with patch.object(
            cli.config_cli,
            "write_config",
            side_effect=AssertionError("unexpected config write on partial global read"),
        ):
            self.assertEqual(cli.load_persisted_providers(), ["pi"])
            self.assertTrue(cli.load_auto_install_enabled())
        self.assertEqual(self.global_config.read_bytes(), raw_global)

        for bad_global in (b"[]\n", b'"str"\n', b"123\n"):
            self.global_config.write_bytes(bad_global)
            with self.assertRaises(cli.ReqError) as ctx:
                cli._read_config_payload()
            self.assertEqual(ctx.exception.code, 11)
            self.assertEqual(self.global_config.read_bytes(), bad_global)

        for bad_project in (
            b'{"docs-dir": "docs"}\n',
            b'{"tests-dir": "tests"}\n',
            b'{"src-dir": ["src"]}\n',
            b"[]\n",
            b'"str"\n',
            b"123\n",
        ):
            self.project_config.write_bytes(bad_project)
            for fn in (
                cli.load_config,
                cli.load_full_config,
                cli.load_static_check_from_config,
                cli._load_project_config_readonly,
            ):
                with self.assertRaises(cli.ReqError) as ctx:
                    fn(self.TEST_DIR)
                self.assertEqual(ctx.exception.code, 11)
            self.assertEqual(self.project_config.read_bytes(), bad_project)

    def test_readonly_cli_commands_never_write_config_files(self) -> None:
        """!
        @brief SRS-529/SRS-770/SRS-771/SRS-780/SRS-797/SRS-798/SRS-799/SRS-803: end-to-end zero-write audit across read-only CLI commands.
        @satisfies SRS-529, SRS-770, SRS-771, SRS-780, SRS-797, SRS-798, SRS-799, SRS-803
        """
        docs_dir = self.TEST_DIR / "usereq" / "docs"
        docs_dir.mkdir(parents=True, exist_ok=True)
        (docs_dir / "REQUIREMENTS.md").write_text(
            "# Demo Requirements\n\n## 1. Core\n- **REQ-001**: MUST return one.\n",
            encoding="utf-8",
        )
        (docs_dir / "WORKFLOW.md").write_text("## Execution Units Index\n", encoding="utf-8")
        (docs_dir / "REFERENCES.md").write_text("# References\n", encoding="utf-8")
        sample_src = self.TEST_DIR / "src" / "sample.py"
        sample_src.write_text(
            'def demo() -> int:\n    """! @brief Return one.\n    @satisfies REQ-001\n    """\n    return 1\n',
            encoding="utf-8",
        )
        (self.TEST_DIR / "tests" / "test_sample.py").write_text(
            'def test_demo():\n    """! @satisfies REQ-001 """\n    assert True\n',
            encoding="utf-8",
        )
        minimal_payload = {"custom-key": "keep-me"}
        minimal_bytes = (json.dumps(minimal_payload, indent=2) + "\n").encode("utf-8")
        self.project_config.write_bytes(minimal_bytes)
        mtime_before = self.project_config.stat().st_mtime_ns
        self.assertFalse(self.global_config.exists())

        readonly_invocations: list[list[str]] = [
            ["docs-check"] + self.base_argv,
            ["show"],
            ["show"] + self.base_argv,
            ["audit"],
            ["audit"] + self.base_argv,
            ["summarize"] + self.base_argv,
            ["compress"] + self.base_argv,
            ["tokens"] + self.base_argv,
            ["find"] + self.base_argv + ["FUNCTION", "demo"],
            ["context"] + self.base_argv + ["--json"],
            ["catalog-check", "--source", str(cli.RESOURCE_ROOT), "--json"],
            ["srs-lint"] + self.base_argv + ["--json"],
            ["trace"] + self.base_argv + ["--summary", "--json"],
            ["impact"] + self.base_argv + ["REQ-001", "--json"],
            ["srs-renumber"] + self.base_argv + ["--json"],
            ["--print"],
            ["--print"] + self.base_argv,
            ["--info"],
            ["--info"] + self.base_argv,
            ["--get", "Configuration:static-check:Python:enabled"] + self.base_argv,
            ["--print-raw"],
            ["references"] + self.base_argv,
        ]
        with (
            patch.object(
                cli.config_cli,
                "write_config",
                side_effect=AssertionError("unexpected write_config during read-only command"),
            ),
            patch.object(
                cli.config_cli,
                "write_project_config",
                side_effect=AssertionError("unexpected write_project_config during read-only command"),
            ),
            patch("sys.stdout", new_callable=io.StringIO),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            for argv in readonly_invocations:
                rc = self.run_cli(argv)
                self.assertEqual(rc, 0, f"Read-only command failed: {argv}")
                self.assertEqual(self.project_config.read_bytes(), minimal_bytes, argv)
                self.assertEqual(self.project_config.stat().st_mtime_ns, mtime_before, argv)
                self.assertFalse(self.global_config.exists(), argv)

            with patch(
                "usereq.static_check.is_static_check_entry_available",
                return_value=False,
            ):
                self.assertEqual(self.run_cli(["static-check"] + self.base_argv), 0)
                self.assertEqual(
                    self.run_cli(["files-static-check"] + self.base_argv + [str(sample_src)]),
                    0,
                )
            self.assertEqual(self.project_config.read_bytes(), minimal_bytes)
            self.assertEqual(self.project_config.stat().st_mtime_ns, mtime_before)
            self.assertFalse(self.global_config.exists())

        self.project_config.unlink()
        with (
            patch.object(
                cli.config_cli,
                "write_config",
                side_effect=AssertionError("unexpected write_config on missing config"),
            ),
            patch("sys.stdout", new_callable=io.StringIO),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            for argv in (
                ["docs-check"] + self.base_argv,
                ["show"] + self.base_argv,
                ["audit"] + self.base_argv,
                ["context"] + self.base_argv + ["--json"],
                ["catalog-check", "--source", str(cli.RESOURCE_ROOT), "--json"],
                ["srs-lint"] + self.base_argv + ["--json"],
                ["--get", "Configuration:static-check:Python:enabled"] + self.base_argv,
            ):
                self.assertEqual(self.run_cli(argv), 0, argv)
                self.assertFalse(self.project_config.exists(), argv)
                self.assertFalse(self.global_config.exists(), argv)

        self.project_config.write_bytes(minimal_bytes)
        self.assertEqual(self.run_cli(["--reset-static-check"] + self.base_argv), 0)
        persisted_project = self.read_project_config()
        self.assertEqual(persisted_project["custom-key"], "keep-me")
        self.assertEqual(
            sorted(persisted_project["static-check"]), sorted(cli.DEFAULT_STATIC_CHECK)
        )
        self.assertEqual(self.run_cli(["--enable", "pi"]), 0)
        self.assertEqual(
            json.loads(self.global_config.read_text(encoding="utf-8")),
            {"providers": ["pi"], "auto-install": True},
        )

    def test_workflow_state_and_catalog_check_zero_write(self) -> None:
        """!
        @brief Verify `workflow-state` and `catalog-check` perform zero config or repository writes.
        @satisfies SRS-817, SRS-818, SRS-820, SRS-821
        """
        git_proj = Path(tempfile.mkdtemp(prefix="usereq-ws-ro-"))
        self.addCleanup(shutil.rmtree, git_proj, ignore_errors=True)
        (git_proj / "README.md").write_text("# Zero Write\n", encoding="utf-8")
        subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_proj), "init", "-b", "main"],
            check=True,
            capture_output=True,
        )
        subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_proj), "config", "user.email", "ro@example.com"],
            check=True,
            capture_output=True,
        )
        subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_proj), "config", "user.name", "RO"],
            check=True,
            capture_output=True,
        )
        subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_proj), "add", "-A"],
            check=True,
            capture_output=True,
        )
        subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_proj), "commit", "-m", "init"],
            check=True,
            capture_output=True,
        )

        with (
            patch.object(
                cli.config_cli,
                "write_config",
                side_effect=AssertionError("unexpected write_config"),
            ),
            patch.object(
                cli.config_cli,
                "write_project_config",
                side_effect=AssertionError("unexpected write_project_config"),
            ),
            patch("sys.stdout", new_callable=io.StringIO) as out_ws,
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc_ws = self.run_cli(["workflow-state", "--prj-base", str(git_proj), "--json"])
            self.assertEqual(rc_ws, 0)
            ws_data = json.loads(out_ws.getvalue())
            self.assertTrue(ws_data["is_clean"])

        with (
            patch.object(
                cli.config_cli,
                "write_config",
                side_effect=AssertionError("unexpected write_config"),
            ),
            patch("sys.stdout", new_callable=io.StringIO) as out_cat,
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc_cat = self.run_cli(
                ["catalog-check", "--source", str(cli.RESOURCE_ROOT), "--json"]
            )
            self.assertEqual(rc_cat, 0)
            cat_data = json.loads(out_cat.getvalue())
            self.assertTrue(cat_data["ok"])

        self.assertFalse((git_proj / ".usereq.conf").exists())
        self.assertFalse(self.global_config.exists())

    def test_install_renders_default_directory_tokens(self) -> None:
        """!
        @brief Install consumes no --prj-base, leaves removed directory tokens unsubstituted, and installs packaged prompts cleanly.
        @satisfies SRS-095, SRS-503
        """
        synthetic_root = Path(tempfile.mkdtemp(prefix="usereq-res-local-"))
        self.addCleanup(shutil.rmtree, synthetic_root, ignore_errors=True)
        shutil.copytree(cli.RESOURCE_ROOT, synthetic_root, dirs_exist_ok=True)
        prompts = synthetic_root / "prompts"
        (prompts / "analyze.md").write_text(
            "---\n"
            'description: "Synthetic token test prompt."\n'
            f'compatibility: "cli-usereq {cli.load_package_version()}"\n'
            "metadata:\n"
            '  version: "0.41.0"\n'
            "---\n"
            "Docs: %%DOC_PATH%%/REQUIREMENTS.md\n"
            "Src: {{PRJ_BASE}}/%%SRC_PATHS%%\n"
            "Tests: {{PRJ_BASE}}/%%TEST_PATH%%\n",
            encoding="utf-8",
        )
        self.run_cli(["--enable", "claude"])
        stderr_buf = io.StringIO()
        with (
            patch.object(cli, "RESOURCE_ROOT", synthetic_root),
            patch("sys.stderr", stderr_buf),
        ):
            self.assertNotEqual(self.run_cli(["--debug", "install"]), 0)
            content = cli.apply_replacements(
                (synthetic_root / "prompts" / "analyze.md").read_text(encoding="utf-8"),
                cli._build_skill_replacements(),
            )
        skill = cli.provider_skills_root("claude") / "req-analyze" / "SKILL.md"
        self.assertFalse(skill.exists())
        self.assertIn("Docs: %%DOC_PATH%%/REQUIREMENTS.md", content)
        self.assertIn("Src: {{PRJ_BASE}}/%%SRC_PATHS%%", content)
        self.assertIn("Tests: {{PRJ_BASE}}/%%TEST_PATH%%", content)
        self.assertNotIn("usereq/docs/REQUIREMENTS.md", content)
        self.assertNotIn("unit-tests", content)
        debug_output = stderr_buf.getvalue()
        self.assertNotIn("DOC_PATH=", debug_output)
        self.assertNotIn("SRC_PATHS=", debug_output)
        self.assertNotIn("TEST_PATH=", debug_output)

        # Packaged prompts install cleanly with zero leftover tokens
        self.assertEqual(self.run_cli(["install"]), 0)
        packaged_skill = (self.HOME / ".claude" / "skills" / "req-analyze" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("%%DOC_PATH%%", packaged_skill)
        self.assertNotIn("%%SRC_PATHS%%", packaged_skill)
        self.assertNotIn("%%TEST_PATH%%", packaged_skill)
        self.assertNotIn("%%TEMPLATE_PATH%%", packaged_skill)
        self.assertNotIn("%%ARGS%%", packaged_skill)


class TestPrjBaseRequirements(HomeIsolatedTestCase):
    """SRS-396/SRS-405: project commands require --prj-base."""

    def test_install_is_independent_of_prj_base(self) -> None:
        """SRS-447/SRS-448/SRS-461: install neither accepts nor consumes --prj-base."""
        project_dir = Path(tempfile.mkdtemp(prefix="usereq-install-prj-"))
        self.addCleanup(shutil.rmtree, project_dir, ignore_errors=True)
        self.run_cli(["--enable", "codex"])
        with (
            patch("sys.stdout", new_callable=io.StringIO),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)
        self.assertTrue((self.HOME / ".codex" / "skills").is_dir())
        self.assertFalse((project_dir / ".codex").exists())
        with patch("sys.stderr", new_callable=io.StringIO), self.assertRaises(SystemExit):
            self.run_cli(["install", "--prj-base", str(project_dir)])

    def test_summarize_requires_prj_base(self) -> None:
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(["summarize"])
        self.assertEqual(rc, 1)
        self.assertIn("--prj-base", mock_stderr.getvalue())

    def test_files_tokens_requires_no_bases(self) -> None:
        """SRS-396/SRS-410: files-tokens runs without --prj-base or --git-base.

        expected_output: exit code 0 with neither base argument supplied.
        """
        project = Path(tempfile.mkdtemp(prefix="usereq-prj-"))
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        target = project / "sample.py"
        target.write_text("x = 1\n", encoding="utf-8")
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = cli.main(["files-tokens", str(target)])
        self.assertEqual(rc, 0)

    def test_legacy_analysis_flags_are_not_parsed(self) -> None:
        """SRS-409/SRS-412: legacy --prefixed analysis command forms are rejected."""
        for legacy in (
            ["--files-tokens", "f.py"],
            ["--files-summarize", "f.py"],
            ["--files-compress", "f.py"],
            ["--files-find", "FUNCTION", "x", "f.py"],
            ["--files-static-check", "f.py"],
            ["--tokens"],
            ["--summarize"],
            ["--compress"],
            ["--find", "FUNCTION", "x"],
            ["--static-check"],
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                cli.main(legacy)

    def test_legacy_command_flags_are_not_parsed(self) -> None:
        """SRS-658/SRS-663: legacy --prefixed command forms are rejected."""
        for legacy in (
            ["--set-docs-dir", "docs"],
            ["--set-src-dir", "src"],
            ["--set-tests-dir", "tests"],
            ["--test-static-check", "command", "tool"],
            ["--git-check"],
            ["--docs-check"],
            ["--git-wt-name"],
            ["--git-wt-create", "wt"],
            ["--git-wt-delete", "wt"],
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                cli.main(legacy)

    def test_removed_directory_flags_are_not_parsed(self) -> None:
        """SRS-034: removed directory flags are rejected by the parser."""
        for flag in (
            "--docs-dir",
            "--src-dir",
            "--tests-dir",
            "--guidelines-dir",
            "--add-guidelines",
            "--upgrade-guidelines",
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                cli.main([flag, "value"])

    def test_help_usage_line_is_accurate_and_concise(self) -> None:
        """Help accuracy defect: valid complete usage synopsis without superfluous content.

        expected_output: --help text whose usage line starts with 'usage: req [-h]',
        lists the parsed [--develop] [--dev] options, embeds no version marker,
        no duplicated per-language tag catalog, and no internal SRS identifiers.
        """
        # Arrange
        parser = cli.build_parser()
        version = cli.load_package_version()
        # Act
        with (
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
            self.assertRaises(SystemExit),
        ):
            parser.parse_args(["--help"])
        help_text = mock_stdout.getvalue()
        usage_line = help_text.splitlines()[0]
        # Assert: usage synopsis is valid and complete
        self.assertTrue(usage_line.startswith("usage: req [-h]"), usage_line)
        self.assertIn("[--develop]", usage_line)
        self.assertIn("[--dev]", usage_line)
        self.assertNotIn(f"({version})", usage_line)
        # Assert: no superfluous inline-help content
        self.assertNotIn("Available tags:", help_text)
        self.assertNotIn("SRS-", help_text)


class TestUpgradeUninstall(unittest.TestCase):
    """SRS-343/SRS-344: uv upgrade and uninstall command composition."""

    def test_upgrade_on_non_linux_prints_manual_command(self) -> None:
        """! @brief Non-Linux --upgrade prints manual command and returns False without executing uv.
        @satisfies SRS-343, SRS-423
        """
        with (
            patch("usereq.cli._installed_tool_uses_registry_source", return_value=True),
            patch("usereq.cli.platform.system", return_value="Windows"),
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            upgraded = cli.run_upgrade()
        self.assertFalse(upgraded)
        self.assertIn("uv tool install", mock_stdout.getvalue())

    def test_uninstall_on_non_linux_prints_manual_command(self) -> None:
        with (
            patch("usereq.cli.platform.system", return_value="Windows"),
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            cli.run_uninstall()
        self.assertIn("uv tool uninstall", mock_stdout.getvalue())

    def test_upgrade_on_linux_executes_uv_install(self) -> None:
        """! @brief Linux --upgrade executes uv tool install and returns True.
        @satisfies SRS-343, SRS-423
        """
        with (
            patch("usereq.cli._installed_tool_uses_registry_source", return_value=True),
            patch("usereq.cli.platform.system", return_value="Linux"),
            patch("usereq.cli.subprocess.run") as mock_run,
        ):
            mock_run.return_value.returncode = 0
            upgraded = cli.run_upgrade()
        self.assertTrue(upgraded)
        mock_run.assert_called_once()
        command = mock_run.call_args[0][0]
        self.assertEqual(
            command,
            ["uv", "tool", "install", "cli-usereq", "--upgrade", "--refresh"],
        )

    def test_upgrade_with_github_on_linux_executes_uv_install_from_git(self) -> None:
        """SRS-440/SRS-452: GitHub upgrade pins the latest release tag on the git source."""
        with (
            patch("usereq.cli.platform.system", return_value="Linux"),
            patch("usereq.cli.fetch_github_latest_version", return_value="v9.9.9"),
            patch("usereq.cli.subprocess.run") as mock_run,
        ):
            mock_run.return_value.returncode = 0
            upgraded = cli.run_upgrade(use_github=True)
        self.assertTrue(upgraded)
        mock_run.assert_called_once()
        command = mock_run.call_args[0][0]
        self.assertEqual(
            command,
            [
                "uv",
                "tool",
                "install",
                "cli-usereq",
                "--from",
                "git+https://github.com/Ogekuri/CLI-useReq.git@v9.9.9",
            ],
        )

    def test_uninstall_on_linux_executes_uv_uninstall(self) -> None:
        with (
            patch("usereq.cli.platform.system", return_value="Linux"),
            patch("usereq.cli.subprocess.run") as mock_run,
            patch("usereq.cli.cleanup_release_check_idle_state_cache", autospec=True),
        ):
            mock_run.return_value.returncode = 0
            cli.run_uninstall()
        command = mock_run.call_args[0][0]
        self.assertEqual(command[:3], ["uv", "tool", "uninstall"])


class TestProviderLifecycleCommands(HomeIsolatedTestCase):
    """SRS-275/SRS-276/SRS-279/SRS-413/SRS-422: provider configuration commands."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-lifecycle-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def _read_config(self) -> dict:
        return json.loads(
            (self.HOME / ".config" / "cli-usereq" / "config.json").read_text(
                encoding="utf-8"
            )
        )

    def test_enable_provider_is_config_only(self) -> None:
        """SRS-276: --enable persists config and installs nothing."""
        rc = self.run_cli(["--enable", "pi"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config()["providers"], ["pi"])
        self.assertFalse((self.TEST_DIR / ".pi" / "skills").exists())
        self.assertFalse((self.HOME / ".pi").exists())

    def test_mistral_vibe_provider_lifecycle(self) -> None:
        """!
        @brief Configure Mistral Vibe and manage its user-level skills.
        @satisfies SRS-364, SRS-837
        """
        skills_root = self.HOME / ".vibe" / "skills"
        skill_file = skills_root / "req-orchestrate" / "SKILL.md"

        self.assertEqual(self.run_cli(["--enable", "mistral-vibe"]), 0)
        self.assertEqual(self._read_config()["providers"], ["mistral-vibe"])
        self.assertFalse(skills_root.exists())

        self.assertEqual(self.run_cli(["install"]), 0)
        self.assertTrue(skill_file.is_file())
        self.assertEqual(self.run_cli(["check"]), 0)
        self.assertEqual(self.run_cli(["uninstall"]), 0)
        self.assertFalse(skill_file.exists())

        self.assertEqual(self.run_cli(["--disable", "mistral-vibe"]), 0)
        self.assertEqual(self._read_config()["providers"], [])

    def test_enable_provider_replaces_named_provider_only(self) -> None:
        """SRS-279: re-enabling replaces the named provider, preserving others."""
        self.run_cli(["--enable", "codex"])
        self.run_cli(["--enable", "pi", "--enable", "pi"])
        self.assertEqual(
            self._read_config()["providers"],
            ["codex", "pi"],
        )

    def test_disable_provider_removes_entries(self) -> None:
        """SRS-413/SRS-798: --disable removes the provider and persists [] when emptied."""
        self.run_cli(["--enable", "codex", "--enable", "pi"])
        rc = self.run_cli(["--disable", "pi"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config()["providers"], ["codex"])
        rc = self.run_cli(["--disable", "codex"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config(), {"providers": [], "auto-install": True})

    def test_disable_provider_absent_entries_keeps_config(self) -> None:
        """SRS-413: disabling a provider without entries leaves the config unchanged."""
        self.run_cli(["--enable", "codex"])
        rc = self.run_cli(["--disable", "pi"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config()["providers"], ["codex"])

    def test_disable_provider_unknown_token_fails(self) -> None:
        """SRS-422: unknown provider token exits with code 1."""
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(["--disable", "nope"])
        self.assertEqual(rc, 1)
        self.assertIn("unknown provider", mock_stderr.getvalue())

    def test_enable_provider_invalid_token_fails(self) -> None:
        """SRS-278: invalid provider token, including legacy SPEC forms, exits with code 1."""
        for token in ("pi:bogus", "pi:prompts,skills"):
            with patch("sys.stderr", new_callable=io.StringIO):
                rc = self.run_cli(["--enable", token])
            self.assertEqual(rc, 1)

    def test_legacy_provider_flag_is_not_parsed(self) -> None:
        """SRS-034: --provider, --enable-provider, and --disable-provider are removed legacy flags."""
        for legacy in (
            ["--provider", "pi"],
            ["--enable-provider", "pi"],
            ["--disable-provider", "pi"],
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                cli.main(legacy)

    def test_install_requires_enabled_provider(self) -> None:
        """SRS-035: install without enabled providers exits with code 4."""
        with (
            patch("sys.stderr", new_callable=io.StringIO),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 4)


class TestStaticCheckLifecycleCommands(HomeIsolatedTestCase):
    """SRS-414/SRS-415/SRS-422: static-check configuration commands."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-sc-lifecycle-"))
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.config_path = self.TEST_DIR / ".usereq.conf"
        self.global_config = self.HOME / ".config" / "cli-usereq" / "config.json"
        self.base_argv = ["--prj-base", str(self.TEST_DIR)]

    def _read_config(self) -> dict:
        return json.loads(self.config_path.read_text(encoding="utf-8"))

    def _seed_static_check(self, static_check: dict, extra: dict | None = None) -> None:
        """Persist a raw static-check section in the isolated project-local configuration."""
        payload: dict = dict(extra or {})
        payload["static-check"] = static_check
        self.config_path.write_text(json.dumps(payload), encoding="utf-8")

    def test_enable_static_check_config_only(self) -> None:
        """SRS-248/SRS-415/SRS-770: enable merges onto defaults, persists all 22 languages and project defaults, and installs nothing."""
        with patch("shutil.which", side_effect=_which_resolves("mypy")):
            rc = self.run_cli(
                self.base_argv + ["--enable-static-check", "Python=Command,mypy,--strict"]
            )
        self.assertEqual(rc, 0)
        self.assertFalse(self.global_config.exists())
        self.assertFalse((self.HOME / ".pi" / "agent" / "skills").exists())
        stored = self._read_config()
        self.assertEqual(sorted(stored), sorted(cli.PROJECT_CONFIG_KEYS))
        stored_sc = stored["static-check"]
        self.assertEqual(sorted(stored_sc), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(stored_sc["Python"]["enabled"], "enable")
        self.assertEqual(
            stored_sc["Python"]["checkers"],
            [
                *cli.DEFAULT_STATIC_CHECK["Python"],
                {"module": "Command", "cmd": "mypy", "params": ["--strict"]},
            ],
        )

    def test_enable_static_check_removed_module_fails(self) -> None:
        """SRS-250: removed module names exit with code 1 without persisting configuration."""
        for removed in ("Pylance", "Ruff", "Dummy"):
            with self.subTest(removed=removed):
                with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
                    rc = self.run_cli(self.base_argv + ["--enable-static-check", f"Python={removed}"])
                self.assertEqual(rc, 1)
                self.assertIn("unknown module", mock_stderr.getvalue())
        self.assertFalse(self.config_path.exists())
        self.assertFalse(self.global_config.exists())

    def test_enable_static_check_requires_prj_base(self) -> None:
        """SRS-415/SRS-772: enable without --prj-base exits with code 1 and persists nothing."""
        with (
            patch("shutil.which", side_effect=_which_resolves("pyright")),
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = self.run_cli(["--enable-static-check", "Python=Command,pyright"])
        self.assertEqual(rc, 1)
        self.assertIn("--prj-base", mock_stderr.getvalue())
        self.assertFalse(self.config_path.exists())
        self.assertFalse(self.global_config.exists())

    def test_disable_static_check_exact_entry(self) -> None:
        """SRS-414/SRS-770: SPEC form removes only the identity-matching entry and persists all 22 languages."""
        rc = self.run_cli(
            self.base_argv
            + ["--disable-static-check", "Python=Command,pyright,--outputjson"]
        )
        self.assertEqual(rc, 0)
        stored_sc = self._read_config()["static-check"]
        self.assertEqual(sorted(stored_sc), sorted(cli.DEFAULT_STATIC_CHECK))
        self.assertEqual(stored_sc["Python"]["enabled"], "enable")
        self.assertEqual(
            [e["cmd"] for e in stored_sc["Python"]["checkers"]],
            ["ruff", "bandit"],
        )

    def test_disable_static_check_whole_language(self) -> None:
        """SRS-414: bare LANG persists `{enabled: disable, checkers: []}` per PI-useReq contract."""
        with patch("shutil.which", side_effect=_which_resolves("my-c-lint")):
            self.run_cli(
                self.base_argv
                + ["--enable-static-check", "C=Command,my-c-lint,--strict"]
            )
        rc = self.run_cli(self.base_argv + ["--disable-static-check", "Python"])
        self.assertEqual(rc, 0)
        stored_sc = self._read_config()["static-check"]
        self.assertEqual(
            stored_sc["Python"],
            {"enabled": "disable", "checkers": []},
        )
        self.assertEqual(stored_sc["C"]["checkers"][-1]["cmd"], "my-c-lint")

    def test_disable_static_check_unknown_language_fails(self) -> None:
        """SRS-422: unknown language token exits with code 1."""
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(self.base_argv + ["--disable-static-check", "Klingon"])
        self.assertEqual(rc, 1)
        self.assertIn("unknown static-check language", mock_stderr.getvalue())

    def test_reset_static_check_resets_all_languages_and_preserves_other_keys(self) -> None:
        """SRS-741..SRS-745: --reset-static-check resets all 22 languages to defaults and preserves unrelated/unknown keys."""
        custom_python = [{"module": "Command", "cmd": "custom-lint"}]
        custom_java = [{"module": "Command", "cmd": "custom-java-lint"}]
        self._seed_static_check(
            {
                "Python": {"enabled": "enable", "checkers": custom_python},
                "Java": {"enabled": "disable", "checkers": custom_java},
            },
            extra={"custom-meta": {"owner": "team"}},
        )
        rc = self.run_cli(self.base_argv + ["--reset-static-check"])
        self.assertEqual(rc, 0)
        raw_text = self.config_path.read_text(encoding="utf-8")
        self.assertTrue(raw_text.endswith("\n"))
        config = json.loads(raw_text)
        self.assertEqual(sorted(k for k in config if k != "custom-meta"), sorted(cli.PROJECT_CONFIG_KEYS))
        self.assertEqual(config["custom-meta"], {"owner": "team"})
        self.assertEqual(config["static-check"], cli.default_static_check_map())

    def test_reset_static_check_creates_config_when_absent(self) -> None:
        """SRS-742/SRS-744/SRS-745/SRS-768: --reset-static-check creates .usereq.conf with all defaults when absent."""
        self.assertFalse(self.config_path.exists())
        rc = self.run_cli(self.base_argv + ["--reset-static-check"])
        self.assertEqual(rc, 0)
        self.assertTrue(self.config_path.is_file())
        config = self._read_config()
        self.assertEqual(sorted(config), sorted(cli.PROJECT_CONFIG_KEYS))
        self.assertEqual(config["static-check"], cli.default_static_check_map())

    def test_reset_static_check_replaces_empty_object_with_defaults(self) -> None:
        """SRS-742/SRS-744/SRS-745: resetting an empty static-check object persists all 22 default languages."""
        self._seed_static_check({})
        rc = self.run_cli(self.base_argv + ["--reset-static-check"])
        self.assertEqual(rc, 0)
        self.assertTrue(self.config_path.is_file())
        self.assertEqual(
            self._read_config()["static-check"], cli.default_static_check_map()
        )

    def test_reset_static_check_rejects_positional_language_argument(self) -> None:
        """SRS-741/SRS-745: --reset-static-check accepts no language arguments and leaves stored config unchanged."""
        self._seed_static_check(
            {
                "Python": {
                    "enabled": "enable",
                    "checkers": [{"module": "Command", "cmd": "custom-lint"}],
                }
            }
        )
        before = self.config_path.read_text(encoding="utf-8")
        with (
            patch("sys.stderr", new_callable=io.StringIO),
            self.assertRaises(SystemExit) as ctx,
        ):
            self.run_cli(self.base_argv + ["--reset-static-check", "Python"])
        self.assertNotEqual(ctx.exception.code, 0)
        self.assertEqual(self.config_path.read_text(encoding="utf-8"), before)


class TestAutoInstallLifecycle(HomeIsolatedTestCase):
    """SRS-420/SRS-421/SRS-450: auto-install configuration and post-upgrade behavior."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-autoinstall-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def _read_config(self) -> dict:
        return json.loads(
            (self.HOME / ".config" / "cli-usereq" / "config.json").read_text(
                encoding="utf-8"
            )
        )

    def test_auto_install_defaults_enabled(self) -> None:
        """SRS-420: auto-install is enabled when the config stores no entry."""
        self.assertTrue(cli.load_auto_install_enabled())

    def test_disable_and_enable_auto_install_persist(self) -> None:
        """SRS-420/SRS-798: flags persist the auto-install boolean alongside global defaults."""
        rc = self.run_cli(["--disable-auto-install"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config(), {"providers": [], "auto-install": False})
        rc = self.run_cli(["--enable-auto-install"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._read_config(), {"providers": [], "auto-install": True})

    def test_enable_provider_preserves_disabled_auto_install(self) -> None:
        """SRS-420/SRS-798: updating providers never overwrites stored auto-install=false."""
        self.assertEqual(self.run_cli(["--disable-auto-install"]), 0)
        self.assertEqual(self.run_cli(["--enable", "pi"]), 0)
        self.assertEqual(
            self._read_config(), {"providers": ["pi"], "auto-install": False}
        )

    def test_upgrade_auto_install_runs_install(self) -> None:
        """! @brief SRS-421/SRS-423: successful Linux --upgrade with auto-install spawns upgraded cli-usereq install subprocess.
        @satisfies SRS-421, SRS-423
        """
        self.run_cli(["--enable", "pi"])
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.shutil.which", return_value="/usr/local/bin/cli-usereq"),
            patch("usereq.cli.subprocess.run") as mock_subproc,
        ):
            mock_subproc.return_value.returncode = 0
            rc = cli.main(["--upgrade", "--prj-base", str(self.TEST_DIR)])
        self.assertEqual(rc, 0)
        mock_subproc.assert_called_once()
        self.assertEqual(mock_subproc.call_args[0][0], ["/usr/local/bin/cli-usereq", "install"])
        self.assertEqual(
            mock_subproc.call_args.kwargs["env"].get("USEREQ_NO_UPDATE_CHECK"), "1"
        )

    def test_upgrade_auto_install_runs_without_prj_base(self) -> None:
        """! @brief SRS-421/SRS-423: successful --upgrade spawns auto-install subprocess without --prj-base and forwards verbosity flags.
        @satisfies SRS-421, SRS-423
        """
        self.run_cli(["--enable", "pi"])
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.shutil.which", side_effect=[None, "/usr/local/bin/req"]),
            patch("usereq.cli.subprocess.run") as mock_subproc,
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            mock_subproc.return_value.returncode = 0
            rc = cli.main(["--upgrade", "--verbose", "--debug"])
        self.assertEqual(rc, 0)
        mock_subproc.assert_called_once()
        self.assertEqual(
            mock_subproc.call_args[0][0],
            ["/usr/local/bin/req", "--verbose", "--debug", "install"],
        )
        self.assertEqual(
            mock_subproc.call_args.kwargs["env"].get("USEREQ_NO_UPDATE_CHECK"), "1"
        )

    def test_upgrade_non_linux_skips_auto_install(self) -> None:
        """! @brief SRS-343/SRS-421/SRS-423: non-Linux --upgrade returns False and skips post-upgrade auto-install.
        @satisfies SRS-343, SRS-421, SRS-423
        """
        self.run_cli(["--enable", "pi"])
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli._installed_tool_uses_registry_source", return_value=True),
            patch("usereq.cli.platform.system", return_value="Darwin"),
            patch("usereq.cli.subprocess.run") as mock_subproc,
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            rc = cli.main(["--upgrade"])
        self.assertEqual(rc, 0)
        self.assertIn("Run manually:", mock_stdout.getvalue())
        mock_subproc.assert_not_called()

    def test_upgrade_auto_install_disabled_skips_install(self) -> None:
        """! @brief SRS-420/SRS-421/SRS-423: disabled auto-install skips the install subprocess.
        @satisfies SRS-420, SRS-421, SRS-423
        """
        self.run_cli(["--enable", "pi", "--disable-auto-install"])
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.subprocess.run") as mock_subproc,
        ):
            rc = cli.main(["--upgrade", "--prj-base", str(self.TEST_DIR)])
        self.assertEqual(rc, 0)
        mock_subproc.assert_not_called()

    def test_upgrade_auto_install_warns_and_skips_without_providers(self) -> None:
        """! @brief SRS-450/SRS-423: auto-install after --upgrade warns on stderr and skips when no provider is enabled.
        @satisfies SRS-423, SRS-450
        """
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.subprocess.run") as mock_subproc,
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = cli.main(["--upgrade"])
        self.assertEqual(rc, 0)
        mock_subproc.assert_not_called()
        self.assertIn("skipping auto-install after upgrade", mock_stderr.getvalue())

    def test_upgrade_auto_install_errors_when_executable_missing_or_nonzero(
        self,
    ) -> None:
        """! @brief SRS-421/SRS-423: missing CLI executable or non-zero install exit raises ReqError.
        @satisfies SRS-421, SRS-423
        """
        self.run_cli(["--enable", "pi"])
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.shutil.which", return_value=None),
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc_missing = cli.main(["--upgrade"])
        self.assertEqual(rc_missing, 12)
        self.assertIn("not found in PATH", mock_stderr.getvalue())

        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            patch("usereq.cli.run_upgrade", return_value=True),
            patch("usereq.cli.shutil.which", return_value="/usr/local/bin/cli-usereq"),
            patch("usereq.cli.subprocess.run") as mock_subproc,
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr_fail,
        ):
            mock_subproc.return_value.returncode = 7
            rc_fail = cli.main(["--upgrade"])
        self.assertEqual(rc_fail, 7)
        self.assertIn("post-upgrade auto-install failed", mock_stderr_fail.getvalue())


class TestShowInstallUninstallCommands(HomeIsolatedTestCase):
    """SRS-280/SRS-416/SRS-417/SRS-418/SRS-419/SRS-462/SRS-487/SRS-492/SRS-773: lifecycle subcommands."""

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-show-"))
        for sub in ("docs", "tests", "src"):
            (self.TEST_DIR / sub).mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)
        self.seed_directory_config(self.TEST_DIR)
        self.prj_argv = ["--prj-base", str(self.TEST_DIR)]

    def test_install_and_uninstall_roundtrip(self) -> None:
        """SRS-418/SRS-419: install creates user-level skill artifacts, uninstall removes them."""
        self.run_cli(["--enable", "pi"])
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)
        self.assertIn("Skills Installed", mock_stdout.getvalue())
        skills_root = self.HOME / ".pi" / "agent" / "skills"
        self.assertTrue(skills_root.is_dir())
        self.assertFalse((self.TEST_DIR / ".pi").exists())
        rc = self.run_cli(["uninstall"])
        self.assertEqual(rc, 0)
        self.assertFalse(skills_root.exists())

    def test_uninstall_without_config_fails(self) -> None:
        """SRS-419: uninstall requires the global configuration file."""
        (self.HOME / ".config" / "cli-usereq" / "config.json").unlink(missing_ok=True)
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(["uninstall"])
        self.assertEqual(rc, 11)
        self.assertIn("not found", mock_stderr.getvalue())

    def test_show_prints_configuration_and_status_tables(self) -> None:
        """SRS-416/SRS-417: show prints configuration, Providers, and Installation Status tables."""
        with patch("shutil.which", side_effect=_which_resolves("ruff")):
            self.run_cli(
                [
                    "--prj-base",
                    str(self.TEST_DIR),
                    "--enable",
                    "pi",
                    "--enable-static-check",
                    "Python=Command,ruff,check",
                ]
            )
        self.run_cli(["install"])
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["show", "--prj-base", str(self.TEST_DIR)])
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        for token in (
            "Active Configuration",
            "docs-dir",
            "tests-dir",
            "src-dir",
            "auto-install",
            "enabled",
            "Providers",
            "CLI",
            "Enabled",
            "Skills Path",
            "~/.pi/agent/skills",
            "Installation Status",
            "Type",
            "Name",
            "Installed",
            "OK",
            "Static Checks",
            "ruff",
        ):
            self.assertIn(token, output)

    def test_show_tables_render_rounded_borders_and_double_separator(self) -> None:
        """SRS-639/SRS-636/SRS-637: every show table renders the canonical style.

        expected_output: exit code 0 with the four show tables (Active
        Configuration, Providers, Installation Status, Static Checks); each
        table opens with one rounded top border `\u256d`, closes with one
        rounded bottom border `\u2570`, and separates header from content with
        exactly one double-line `\u255e...\u256a...\u2561` separator; no
        square-corner glyph renders anywhere (SRS-416, SRS-417, SRS-462,
        SRS-636, SRS-637, SRS-639).
        """
        # Arrange: one enabled provider plus one static-check entry render all
        # four show tables with at least one content row.
        with patch("shutil.which", side_effect=_which_resolves("pylint")):
            self.run_cli(
                [
                    "--prj-base",
                    str(self.TEST_DIR),
                    "--enable",
                    "pi",
                    "--enable-static-check",
                    "Python=Command,pylint",
                ]
            )
        # Act: capture the complete show output.
        with patch(
            "sys.stdout", new_callable=io.StringIO
        ) as mock_stdout:
            rc = self.run_cli(["show", "--prj-base", str(self.TEST_DIR)])
        # Assert: all four section tables exist and follow the canonical style;
        # the project-local static-check entry renders only with --prj-base (SRS-773).
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        for token in (
            "Active Configuration",
            "Providers",
            "Installation Status",
            "Static Checks",
            "pylint",
        ):
            self.assertIn(token, output)
        # SRS-636/SRS-637: one rounded top border, one rounded bottom border,
        # and one double-line header separator per rendered table.
        self.assertEqual(output.count("\u256d"), 4)
        self.assertEqual(output.count("\u2570"), 4)
        header_separators = [
            line for line in output.splitlines() if line.startswith("\u255e")
        ]
        self.assertEqual(len(header_separators), 4)
        for line in header_separators:
            # SRS-637: every header separator is the double-line
            # `\u255e ... \u256a ... \u2561` form joining all columns.
            self.assertIn("\u256a", line)
            self.assertIn("\u2561", line)
        # SRS-636: square corner glyphs must never render on any table border.
        for square_corner in ("\u250c", "\u2510", "\u2514", "\u2518"):
            self.assertNotIn(square_corner, output)

    def test_show_providers_table_is_alphabetical_with_skills_path(self) -> None:
        """!
        @brief Verify the table includes every configurable provider.
        @satisfies SRS-462, SRS-463, SRS-485, SRS-487, SRS-488
        """
        self.run_cli(["--enable", "pi", "--enable", "openclaw", "--enable", "codex"])
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["show"])
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        self.assertIn("Providers", output)
        self.assertNotIn("Prompts", output)
        self.assertNotIn("Agents", output)
        for skills_path in (
            "~/.gemini/config/skills",
            "~/.claude/skills",
            "~/.codex/skills",
            "~/.copilot/skills",
            "~/.vibe/skills",
            "~/.openclaw/workspace/skills",
            "~/.config/opencode/skills",
            "~/.pi/agent/skills",
        ):
            self.assertIn(skills_path, output)
        providers_table = output.split("Providers", 1)[1].split(
            "Installation Status", 1
        )[0]
        rows = [
            line for line in providers_table.splitlines() if line.startswith("\u2502 ")
        ]
        # Header row plus exactly every configurable provider (SRS-462).
        self.assertEqual(len(rows), 1 + len(EXPECTED_SKILL_ROOTS))
        header_cells = [cell.strip() for cell in rows[0].split("\u2502")[1:-1]]
        self.assertEqual(header_cells, ["CLI", "Enabled", "Skills Path"])
        expected_enabled = {
            "antigravity": "no",
            "claude": "no",
            "codex": "yes",
            "copilot": "no",
            "mistral-vibe": "no",
            "openclaw": "yes",
            "opencode": "no",
            "pi": "yes",
        }
        provider_rows = [row.split("\u2502")[1:-1] for row in rows[1:]]
        self.assertEqual(
            [cells[0].strip() for cells in provider_rows],
            sorted(EXPECTED_SKILL_ROOTS),
        )
        for cells in provider_rows:
            name = cells[0].strip()
            self.assertEqual(cells[1].strip(), expected_enabled[name])
            self.assertEqual(
                cells[2].strip(),
                "~/" + "/".join(EXPECTED_SKILL_ROOTS[name]),
            )

    def test_show_installation_status_single_table(self) -> None:
        """SRS-417/SRS-489/SRS-490/SRS-491/SRS-492: enabled-only Installation Status table."""
        self.run_cli(["--enable", "pi"])
        self.run_cli(["install"])
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["show"])
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        self.assertEqual(output.count("Installation Status"), 1)
        status_section = output.split("Installation Status", 1)[1].split(
            "Static Checks", 1
        )[0]
        rows = [
            line for line in status_section.splitlines() if line.startswith("\u2502 ")
        ]
        self.assertEqual(
            [cell.strip() for cell in rows[0].split("\u2502")[1:-1]],
            ["Type", "Name", "CLI", "Enabled", "Installed"],
        )
        # Rows cover only the enabled provider `pi` (SRS-489).
        expected_pairs = {(prompt, "pi") for prompt in EXPECTED_PROMPTS}
        seen_pairs: set[tuple[str, str]] = set()
        row_order: list[tuple[str, str]] = []
        for row in rows[1:]:
            cells = [cell.strip() for cell in row.split("\u2502")[1:-1]]
            self.assertEqual(cells[0], "Skill")
            self.assertEqual(cells[2], "pi")
            self.assertEqual(cells[3], "yes")
            self.assertEqual(cells[4], "OK")
            pair = (cells[1][len("req-") :], cells[2])
            seen_pairs.add(pair)
            row_order.append(pair)
        self.assertEqual(seen_pairs, expected_pairs)
        self.assertEqual(row_order, sorted(row_order))
        for provider in sorted(set(EXPECTED_SKILL_ROOTS) - {"pi"}):
            self.assertNotIn(f"\u2502 {provider} ", status_section)

    def test_show_reports_not_installed_skills(self) -> None:
        """SRS-417/SRS-490: skills without artifacts are reported as MISSING."""
        self.run_cli(["--enable", "codex"])
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["show"])
        self.assertEqual(rc, 0)
        self.assertIn("MISSING", mock_stdout.getvalue())

    def test_show_tolerates_legacy_persisted_provider_entries(self) -> None:
        """Defect: legacy persisted SPEC entries must not crash provider commands.

        expected_output: exit code 0 with the Providers table listing every
        configurable provider and only `pi` enabled, the legacy
        `antigravity:skills` entry ignored with an English stderr warning, and
        uninstall completing with exit code 0 (SRS-416, SRS-417, SRS-419,
        SRS-462, SRS-488, SRS-064).
        """
        # Arrange: seed a legacy SPEC entry persisted by the pre-1.20 CLI grammar.
        config_path = self.HOME / ".config" / "cli-usereq" / "config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            json.dumps({"providers": ["antigravity:skills", "pi"]}), encoding="utf-8"
        )
        # Act: show must complete and render the Providers table.
        with (
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
            patch("sys.stderr", new_callable=io.StringIO) as mock_stderr,
        ):
            rc = self.run_cli(["show"])
        # Assert: no crash; every provider renders and only `pi` is enabled.
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        self.assertIn("Skills Path", output)
        self.assertIn("~/.pi/agent/skills", output)
        antigravity_rows = [
            line
            for line in output.splitlines()
            if line.startswith("\u2502 antigravity ")
        ]
        self.assertTrue(antigravity_rows)
        self.assertIn("\u2502 no ", antigravity_rows[0])
        self.assertIn(
            "ignoring invalid persisted provider entry 'antigravity:skills'",
            mock_stderr.getvalue(),
        )
        # Act/Assert: uninstall shares the persisted-providers read path (SRS-419).
        self.run_cli(["install"])
        rc = self.run_cli(["uninstall"])
        self.assertEqual(rc, 0)
        self.assertFalse((self.HOME / ".pi" / "agent" / "skills").exists())


class TestAuditCommand(HomeIsolatedTestCase):
    """SRS-621..SRS-630, SRS-734, SRS-735: audit subcommand auditing static-check tool installation."""

    AUDIT_HEADING = "Static Checks Installation Audit"
    AUDIT_WRAP_WIDTH = 120

    def setUp(self) -> None:
        super().setUp()
        self.TEST_DIR = Path(tempfile.mkdtemp(prefix="usereq-audit-"))
        self.addCleanup(shutil.rmtree, self.TEST_DIR, ignore_errors=True)

    def seed_static_check_config(self, static_check: dict) -> None:
        """Persist a raw static-check section in the isolated project-local configuration.

        Entry-list values are wrapped into the SRS-781 language-object schema; objects
        pass through unchanged.
        """
        config_path = cli.get_project_config_path(self.TEST_DIR)
        payload: dict = {}
        if config_path.is_file():
            payload = json.loads(config_path.read_text(encoding="utf-8"))
        payload["static-check"] = {
            lang: (
                value
                if isinstance(value, dict) and "checkers" in value
                else {"enabled": "enable", "checkers": value}
            )
            for lang, value in static_check.items()
        }
        config_path.write_text(json.dumps(payload), encoding="utf-8")

    def audit_table_rows(self, output: str) -> list[list[str]]:
        """Extract the audit-table logical rows (header first) from captured stdout.

        SRS-734 continuation lines carry an empty Language cell and an empty Installed
        cell; their Static-Check fragments merge back into the owning logical row,
        concatenating without a separator when the previous fragment fills the wrap
        width (mid-word continuation) and joining with one space otherwise.
        """
        section = output.split(self.AUDIT_HEADING, 1)[1]
        rows: list[list[str]] = []
        fragment_lengths: list[int] = []
        for line in section.splitlines():
            if not line.startswith("\u2502 "):
                continue
            cells = [cell.strip() for cell in line.split("\u2502")[1:-1]]
            if rows and not cells[0] and not cells[-1]:
                glue = "" if fragment_lengths[-1] >= self.AUDIT_WRAP_WIDTH else " "
                rows[-1][1] = f"{rows[-1][1]}{glue}{cells[1]}"
                fragment_lengths[-1] = len(cells[1])
            else:
                rows.append(cells)
                fragment_lengths.append(len(cells[1]))
        return rows

    def make_executable(self, name: str) -> Path:
        """Create one deterministic passing executable stub in a private bin directory."""
        bin_dir = self.TEST_DIR / "bin"
        bin_dir.mkdir(exist_ok=True)
        executable = bin_dir / name
        executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        executable.chmod(0o755)
        return executable

    def test_audit_static_check_installation_resolves_modules(self) -> None:
        """Level 0 (SRS-624/SRS-626/SRS-627): Command-only resolution and grouping.

        expected_output: one (language, cmd, installed) tuple per configured Command
        entry, languages sorted alphabetically, entries in persisted insertion order,
        and every non-Command or unknown module token excluded from the rows.
        """
        rows = audit_static_check_installation(
            {
                "Rust": [{"module": "Legacy"}],
                "Python": [
                    {"module": "Command", "cmd": "usereq-audit-alpha-cmd"},
                    {"module": "Mystery"},
                ],
            }
        )
        self.assertEqual(rows, [("Python", "usereq-audit-alpha-cmd", False)])

    def test_audit_renders_complete_command_with_params(self) -> None:
        """Level 0/1 (SRS-627/SRS-630): Static-Check cells render the full command.

        expected_output: audit_static_check_installation returns the complete
        `cmd`-with-`params` label preserving stored param order, and the CLI audit
        table renders the same complete command in the Static-Check cell while the
        Installed cell stays no for a binary absent from PATH.
        """
        # Level 0: complete command label resolved from cmd plus params in order.
        rows = audit_static_check_installation(
            {
                "C": [
                    {
                        "module": "Command",
                        "cmd": "usereq-audit-full-cmd",
                        "params": ["--error-exitcode=1", "--std=c11"],
                    }
                ]
            }
        )
        self.assertEqual(
            rows,
            [("C", "usereq-audit-full-cmd --error-exitcode=1 --std=c11", False)],
        )
        # Level 1: the CLI audit table renders the complete command cell.
        self.seed_static_check_config(
            {
                "C": [
                    {
                        "module": "Command",
                        "cmd": "usereq-audit-full-cmd",
                        "params": ["--error-exitcode=1", "--std=c11"],
                    }
                ]
            }
        )
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn(
            ["C", "usereq-audit-full-cmd --error-exitcode=1 --std=c11", "no"],
            self.audit_table_rows(mock_stdout.getvalue()),
        )

    def test_audit_runs_without_prj_base(self) -> None:
        """SRS-621/SRS-623/SRS-625/SRS-627/SRS-628: bare audit prints one audit table.

        expected_output: exit code 0 and exactly one table with the Language,
        Static-Check, and Installed columns reporting the SRS-424 default entries;
        the project-local entry renders only when --prj-base selects the project.
        """
        # Arrange: persist one Command entry in the project-local configuration.
        self.seed_static_check_config(
            {"Python": [{"module": "Command", "cmd": "usereq-audit-basic-cmd"}]}
        )
        # Act: run the audit without --prj-base.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["audit"])
        # Assert: exit 0, one table, header row, default rows only (SRS-623).
        self.assertEqual(rc, 0)
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertEqual(rows[0], ["Language", "Static-Check", "Installed"])
        self.assertTrue(rows[1:])
        self.assertEqual(
            {row[0] for row in rows[1:]}, set(cli.DEFAULT_STATIC_CHECK)
        )
        self.assertNotIn(["Python", "usereq-audit-basic-cmd", "no"], rows)
        # Act/Assert: --prj-base selects the project-local entry (SRS-623).
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn(
            ["Python", "usereq-audit-basic-cmd", "no"],
            self.audit_table_rows(mock_stdout.getvalue()),
        )

    def test_audit_loads_defaults_when_key_absent(self) -> None:
        """SRS-623/SRS-675: absent "static-check" key resolves the SRS-424 default entries.

        expected_output: the audit table contains the 35 default Command rows for all 22
        canonical languages regardless of local binary availability, each rendered as the
        complete `cmd`-with-`params` command per the updated SRS-627 rendering, including
        the Python `pyright --outputjson` and `ruff check --output-format concise
        --no-fix` rows.
        """
        # Act: run the audit on an isolated HOME without a configuration file.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: exit 0 and the expected default Command rows are present.
        self.assertEqual(rc, 0)
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertEqual(len(rows) - 1, 37)
        pairs = [row[:2] for row in rows]
        self.assertIn(["Verilog", "verilator --lint-only -Wall"], pairs)
        self.assertIn(["Verilog", "verible-verilog-lint --rules_config_search"], pairs)
        self.assertIn(["SystemVerilog", "verilator --lint-only -Wall --sv"], pairs)
        self.assertIn(["SystemVerilog", "verible-verilog-lint --rules_config_search"], pairs)
        self.assertIn(["VHDL", "ghdl -s --std=08 -Wall -Werror"], pairs)
        self.assertIn(["VHDL", "vsg -of syntastic -f"], pairs)
        for expected_pair in (
            [
                "C",
                (
                    "cppcheck --error-exitcode=1 --enable=warning,style,performance,portability"
                    " --std=c11 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]'"
                    " --template-location='{file}:{line}:{column}: note: {info}'"
                ),
            ],
            [
                "C",
                (
                    "clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0"
                    " --fail-on-incomplete-format"
                ),
            ],
            [
                "C",
                (
                    "flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet"
                    " --dataonly --omittime"
                ),
            ],
            ["C", "clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false"],
            [
                "C++",
                (
                    "cppcheck --error-exitcode=1 --enable=warning,style,performance,portability"
                    " --std=c++20 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]'"
                    " --template-location='{file}:{line}:{column}: note: {info}'"
                ),
            ],
            [
                "C++",
                (
                    "clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0"
                    " --fail-on-incomplete-format"
                ),
            ],
            [
                "C++",
                (
                    "flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet"
                    " --dataonly --omittime"
                ),
            ],
            ["C++", "clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false"],
            [
                "C#",
                (
                    "dotnet build --no-restore --nologo --verbosity quiet --tl:off"
                    " -p:RunAnalyzers=true -p:GenerateFullPaths=true -clp:NoSummary"
                ),
            ],
            ["Elixir", "mix credo suggest --strict --format flycheck"],
            ["Go", "staticcheck -f text"],
            ["Haskell", "hlint --no-summary"],
            ["Java", "pmd check --format text --no-progress --rulesets rulesets/java/quickstart.xml --dir"],
            ["JavaScript", "node --check"],
            ["JavaScript", "eslint --format stylish --no-color"],
            ["Kotlin", "detekt --input"],
            ["Lua", "luacheck --formatter plain --no-color --codes --no-cache"],
            ["PHP", "phpstan analyse --level=5 --error-format=raw --no-progress --no-ansi"],
            ["Perl", "perlcritic --verbose '%f:%l:%c: severity=%s [%p] %m\\n'"],
            ["Python", "pyright --outputjson"],
            ["Python", "ruff check --output-format concise --no-fix"],
            [
                "Python",
                "bandit -q -r -f custom --msg-template '{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'",
            ],
            ["Ruby", "rubocop --format simple --no-color"],
            ["Rust", "cargo clippy --quiet --color never --message-format=short -- -D warnings"],
            [
                "Rust",
                (
                    "cargo geiger --locked --quiet --output-format GitHubMarkdown"
                    " --color never 2>&1 | awk '1; tolower($0) ~ /error/ &&"
                    " tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'"
                ),
            ],
            [
                "Scala",
                "scala-cli compile --server=false -O -deprecation -O -unchecked -O -color -O never",
            ],
            ["Shell", "shellcheck --format=gcc --color=never"],
            ["Swift", "swiftlint lint --quiet --reporter xcode"],
            ["TypeScript", "eslint --format stylish --no-color"],
            ["TypeScript", "tsc --noEmit --pretty false"],
            ["Zig", "zig ast-check"],
        ):
            self.assertIn(expected_pair, pairs)

    def test_audit_wraps_static_check_column_at_120(self) -> None:
        """SRS-734/SRS-735: long Static-Check commands wrap onto aligned continuation lines.

        expected_output: a configured Command entry whose complete command exceeds 120
        display characters renders as one logical row spanning multiple physical lines,
        every physical Static-Check cell stays within the 120-character width limit, the
        joined fragments reproduce the complete command, and continuation lines carry
        empty Language and Installed cells.
        """
        # Arrange: disable all non-Python languages and seed one overflowing Python command.
        long_params = [f"--param-{index:02d}-{'v' * 14}" for index in range(12)]
        expected_command = "usereq-audit-wrap-cmd " + " ".join(long_params)
        self.assertGreater(len(expected_command), 120)
        seeded = {lang: [] for lang in cli.DEFAULT_STATIC_CHECK}
        seeded["Python"] = [
            {
                "module": "Command",
                "cmd": "usereq-audit-wrap-cmd",
                "params": long_params,
            }
        ]
        self.seed_static_check_config(seeded)
        # Act: run the audit and capture the physical table lines.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: exit 0, multi-line row, width limit, lossless reconstruction.
        self.assertEqual(rc, 0)
        section = mock_stdout.getvalue().split(self.AUDIT_HEADING, 1)[1]
        data_rows = [
            [cell.strip() for cell in line.split("\u2502")[1:-1]]
            for line in section.splitlines()
            if line.startswith("\u2502 ")
        ][1:]
        self.assertGreater(len(data_rows), 1)
        self.assertEqual(data_rows[0][0], "Python")
        self.assertEqual(data_rows[0][2], "no")
        for continuation in data_rows[1:]:
            self.assertEqual(continuation[0], "")
            self.assertEqual(continuation[2], "")
        for row in data_rows:
            self.assertLessEqual(len(row[1]), self.AUDIT_WRAP_WIDTH)
        self.assertEqual(" ".join(row[1] for row in data_rows), expected_command)
        # The logical-row view merges continuation fragments into one row.
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertEqual(rows[1], ["Python", expected_command, "no"])

    def test_audit_resolves_default_python_commands_through_path(self) -> None:
        """SRS-624/SRS-675/SRS-677: default pyright and ruff rows resolve through PATH.

        expected_output: with stub `pyright` and `ruff` executables prepended to PATH and
        no persisted configuration, the default Python rows `pyright --outputjson` and
        `ruff check --output-format concise --no-fix` report `yes` while the exit code stays 0.
        """
        # Arrange: stub executables named like the default Python checkers.
        pyright = self.make_executable("pyright")
        self.make_executable("ruff")
        path_env = os.environ.get("PATH", "")
        # Act: run the audit with the stub bin directory prepended to PATH.
        with (
            patch.dict(
                os.environ, {"PATH": f"{pyright.parent}{os.pathsep}{path_env}"}
            ),
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
        ):
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: both default Python Command rows resolve as installed.
        self.assertEqual(rc, 0)
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertIn(["Python", "pyright --outputjson", "yes"], rows)
        self.assertIn(["Python", "ruff check --output-format concise --no-fix", "yes"], rows)

    def test_audit_reports_command_binary_presence(self) -> None:
        """SRS-624/SRS-627/SRS-628: Command entries resolve through PATH; exit 0 kept.

        expected_output: the configured present binary reports yes and the persisted
        missing binary reports no, both under their bare cmd labels, with the exit
        code remaining 0.
        """
        # Arrange: one resolvable binary on PATH and one persisted missing binary.
        executable = self.make_executable("usereq-audit-present-cmd")
        self.seed_static_check_config(
            {
                "Python": [{"module": "Command", "cmd": "usereq-audit-present-cmd"}],
                "Shell": [{"module": "Command", "cmd": "usereq-audit-missing-cmd"}],
            }
        )
        path_env = os.environ.get("PATH", "")
        # Act: run the audit with the stub bin directory prepended to PATH.
        with patch.dict(
            os.environ, {"PATH": f"{executable.parent}{os.pathsep}{path_env}"}
        ), patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: yes for the present binary, no for the missing one, exit code 0.
        self.assertEqual(rc, 0)
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertIn(["Python", "usereq-audit-present-cmd", "yes"], rows)
        self.assertIn(["Shell", "usereq-audit-missing-cmd", "no"], rows)

    def test_audit_resolves_prj_base_local_bin(self) -> None:
        """SRS-643/SRS-644: --prj-base local node_modules/.bin fallback reports yes.

        expected_output: a Command binary absent from PATH but present as an executable
        <prj-base>/node_modules/.bin/<cmd> regular file reports yes through both the
        resolver API and the CLI table when --prj-base is provided, and stays no when
        neither PATH nor the local bin resolves; the exit code remains 0 in every case.
        """
        # Arrange: local executable under <prj-base>/node_modules/.bin, PATH untouched.
        local_bin = self.TEST_DIR / "node_modules" / ".bin"
        local_bin.mkdir(parents=True)
        executable = local_bin / "usereq-audit-local-cmd"
        executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        executable.chmod(0o755)
        entry = {"Python": [{"module": "Command", "cmd": "usereq-audit-local-cmd"}]}
        # Level 0: the resolver reports the local bin through prj_base only.
        self.assertEqual(
            audit_static_check_installation(entry, prj_base=str(self.TEST_DIR)),
            [("Python", "usereq-audit-local-cmd", True)],
        )
        self.assertEqual(
            audit_static_check_installation(entry),
            [("Python", "usereq-audit-local-cmd", False)],
        )
        # Level 1: a project holding the same entry but no local bin reports no.
        self.seed_static_check_config(entry)
        sibling_project = Path(tempfile.mkdtemp(prefix="usereq-audit-sibling-"))
        self.addCleanup(shutil.rmtree, sibling_project, ignore_errors=True)
        (sibling_project / ".usereq.conf").write_text(
            json.dumps(
                {
                    "static-check": {
                        "Python": {
                            "enabled": "enable",
                            "checkers": entry["Python"],
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(sibling_project), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn(
            ["Python", "usereq-audit-local-cmd", "no"],
            self.audit_table_rows(mock_stdout.getvalue()),
        )
        # Level 1: with --prj-base the SRS-643 fallback reports yes.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn(
            ["Python", "usereq-audit-local-cmd", "yes"],
            self.audit_table_rows(mock_stdout.getvalue()),
        )

    def test_audit_local_bin_requires_executable_file(self) -> None:
        """SRS-643/SRS-644: non-executable and non-file local candidates stay no.

        expected_output: a non-executable local regular file and a directory named
        like the command both report no when --prj-base points at their parent
        project; the exit code remains 0.
        """
        # Arrange: one 0o644 local file and one directory sharing command names.
        local_bin = self.TEST_DIR / "node_modules" / ".bin"
        local_bin.mkdir(parents=True)
        non_executable = local_bin / "usereq-audit-noexec-cmd"
        non_executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        non_executable.chmod(0o644)
        (local_bin / "usereq-audit-dircmd").mkdir()
        self.seed_static_check_config(
            {
                "Python": [{"module": "Command", "cmd": "usereq-audit-noexec-cmd"}],
                "Shell": [{"module": "Command", "cmd": "usereq-audit-dircmd"}],
            }
        )
        # Act: run the audit with --prj-base at the project root.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: both entries stay no and the exit code stays 0.
        self.assertEqual(rc, 0)
        rows = self.audit_table_rows(mock_stdout.getvalue())
        self.assertIn(["Python", "usereq-audit-noexec-cmd", "no"], rows)
        self.assertIn(["Shell", "usereq-audit-dircmd", "no"], rows)

    def test_audit_groups_rows_by_language(self) -> None:
        """SRS-626: rows group by canonical language alphabetically; insertion kept.

        expected_output: Python Command rows precede any later-language rows although
        the persisted configuration lists Rust first, the within-language order is
        preserved, and the non-Command Rust language yields no rows.
        """
        # Arrange: clear other defaults and set Rust before Python in insertion order.
        seeded: dict[str, list[dict[str, str]]] = {
            lang: [] for lang in cli.DEFAULT_STATIC_CHECK
        }
        seeded["Rust"] = [{"module": "Legacy"}]
        seeded["Python"] = [
            {"module": "Command", "cmd": "usereq-audit-alpha-cmd"},
            {"module": "Command", "cmd": "usereq-audit-beta-cmd"},
        ]
        self.seed_static_check_config(seeded)
        # Act: run the audit.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: grouped and ordered rows; non-Command languages are excluded.
        self.assertEqual(rc, 0)
        data_rows = self.audit_table_rows(mock_stdout.getvalue())[1:]
        self.assertEqual(
            [row[:2] for row in data_rows],
            [
                ["Python", "usereq-audit-alpha-cmd"],
                ["Python", "usereq-audit-beta-cmd"],
            ],
        )

    def test_audit_accepts_optional_prj_base(self) -> None:
        """SRS-622: provided --prj-base is accepted and the audit still exits 0.

        expected_output: exit code 0 with the audit table when --prj-base points
        to an existing directory placed before the subcommand token.
        """
        # Arrange: one configured Command entry and an existing project directory.
        self.seed_static_check_config(
            {"Python": [{"module": "Command", "cmd": "usereq-audit-ctx-cmd"}]}
        )
        # Act: run the audit with --prj-base before the subcommand token.
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        # Assert: exit 0 with the configured row.
        self.assertEqual(rc, 0)
        self.assertIn(
            ["Python", "usereq-audit-ctx-cmd", "no"],
            self.audit_table_rows(mock_stdout.getvalue()),
        )

    def test_audit_rejects_absent_prj_base_path(self) -> None:
        """SRS-622/SRS-395: a provided --prj-base that does not exist fails validation.

        expected_output: exit code 2 with an English stderr diagnostic naming the
        missing path (SRS-395 semantics of _require_prj_base).
        """
        # Act: run the audit with a non-existent --prj-base path.
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(
                ["audit", "--prj-base", str(self.TEST_DIR / "absent")]
            )
        # Assert: non-zero exit with a diagnostic mentioning the missing path.
        self.assertEqual(rc, 2)
        self.assertIn("does not exist", mock_stderr.getvalue())

    def test_audit_reports_empty_configuration(self) -> None:
        """SRS-624/SRS-625/SRS-781: configurations without Command entries yield no rows.

        expected_output: exit code 0 with the audit heading and the (none) marker
        when all languages hold empty `checkers: []` arrays or only non-Command tokens.
        """
        # Arrange/Act/Assert: all languages emptied via PI-useReq `checkers: []` format.
        self.seed_static_check_config({lang: [] for lang in cli.DEFAULT_STATIC_CHECK})
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn(self.AUDIT_HEADING, mock_stdout.getvalue())
        self.assertIn("(none)", mock_stdout.getvalue())
        # Arrange/Act/Assert: non-Command module tokens are excluded (SRS-624).
        seeded = {lang: [] for lang in cli.DEFAULT_STATIC_CHECK}
        seeded["Python"] = [
            {"module": "Legacy"},
            {"module": "Unknown"},
        ]
        self.seed_static_check_config(seeded)
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["--prj-base", str(self.TEST_DIR), "audit"])
        self.assertEqual(rc, 0)
        self.assertIn("(none)", mock_stdout.getvalue())


class TestFrontmatterEntryExtraction(unittest.TestCase):
    """!
    @brief Pure front matter entry and version helper tests.
    @satisfies SRS-752, SRS-753, SRS-754, SRS-759, SRS-761
    """

    def test_extract_frontmatter_entry_returns_scalar_and_nested_block(self) -> None:
        """expected_output: the top-level version line and compatibility block return verbatim."""
        # Arrange
        frontmatter = (
            'description: "d"\n'
            'version: "1.2.3"\n'
            "compatibility:\n"
            '  cli-usereq: "0.85.0"\n'
            "usage: >\n"
            "  text\n"
        )
        # Act / Assert
        self.assertEqual(
            cli.extract_frontmatter_entry(frontmatter, "version"),
            'version: "1.2.3"',
        )
        self.assertEqual(
            cli.extract_frontmatter_entry(frontmatter, "compatibility"),
            'compatibility:\n  cli-usereq: "0.85.0"',
        )

    def test_extract_frontmatter_entry_ignores_nested_and_absent_keys(self) -> None:
        """expected_output: a nested key and an absent key yield an empty string (SRS-754)."""
        # Arrange
        frontmatter = (
            "outer:\n  version: \"9.9.9\"\ncompatibility:\n  cli-usereq: \"1.0.0\"\n"
        )
        # Act / Assert
        self.assertEqual(cli.extract_frontmatter_entry(frontmatter, "version"), "")
        self.assertEqual(cli.extract_frontmatter_entry(frontmatter, "absent"), "")
        self.assertEqual(cli.extract_frontmatter_entry("", "version"), "")

    def test_extract_frontmatter_entry_stops_at_next_top_level_key(self) -> None:
        """expected_output: the block ends before the next top-level key without trailing blank lines."""
        # Arrange
        frontmatter = "compatibility:\n  cli-usereq: \"1.0.0\"\n\n\nusage: x\n"
        # Act / Assert
        self.assertEqual(
            cli.extract_frontmatter_entry(frontmatter, "compatibility"),
            'compatibility:\n  cli-usereq: "1.0.0"',
        )

    def test_read_skill_version_pair_parses_values(self) -> None:
        """expected_output: version and compatibility.cli-usereq resolve as stripped strings."""
        self.assertEqual(
            cli.read_skill_version_pair(
                'version: "0.39.0"\ncompatibility:\n  cli-usereq: "0.76.12"\n'
            ),
            ("0.39.0", "0.76.12"),
        )

    def test_read_skill_version_pair_degrades_to_empty_values(self) -> None:
        """expected_output: absent keys, non-mapping payloads, non-mapping compatibility, and YAML errors yield empty elements."""
        self.assertEqual(cli.read_skill_version_pair("description: d\n"), ("", ""))
        self.assertEqual(cli.read_skill_version_pair("- a\n- b\n"), ("", ""))
        self.assertEqual(
            cli.read_skill_version_pair("version: 1\ncompatibility: cli-usereq\n"),
            ("1", ""),
        )
        self.assertEqual(cli.read_skill_version_pair("version: [unclosed\n"), ("", ""))

    def test_format_skill_version_pair_renders_dash_for_absent_values(self) -> None:
        """expected_output: `<version> (cli-usereq <version>)` with `-` for absent values (SRS-761)."""
        self.assertEqual(
            cli.format_skill_version_pair("0.39.0", "0.76.12"),
            "0.39.0 (cli-usereq 0.76.12)",
        )
        self.assertEqual(cli.format_skill_version_pair("", ""), "- (cli-usereq -)")


class TestSkillVersionMetadata(HomeIsolatedTestCase):
    """!
    @brief Verify verbatim version and literal compatibility propagation into `SKILL.md` without removed version-token substitution.
    @satisfies SRS-095, SRS-752, SRS-753, SRS-754, SRS-765, SRS-809
    """

    def test_installed_skills_carry_version_and_running_cli_version(self) -> None:
        """!
        @brief Every installed `SKILL.md` copies prompt `version` and literal `compatibility` verbatim with zero residual `%%CLIUSEREQVERSION%%` tokens.
        @satisfies SRS-752, SRS-753, SRS-765, SRS-809
        """
        # Arrange: one enabled provider and one installation run.
        cli_version = cli.load_package_version()
        self.run_cli(["--enable", "pi"])
        # Act
        rc = self.run_cli(["install"])
        # Assert
        self.assertEqual(rc, 0)
        for prompt in EXPECTED_PROMPTS:
            prompt_front = cli.extract_frontmatter(
                (cli.RESOURCE_ROOT / "prompts" / f"{prompt}.md").read_text(
                    encoding="utf-8"
                )
            )[0]
            expected_prompt_ver = cli.read_skill_version_pair(prompt_front)[0]
            self.assertTrue(expected_prompt_ver, "bundled prompts must declare version")
            expected_tail: list[str] = []
            for key in ("version", "compatibility", "metadata"):
                block = cli.extract_frontmatter_entry(prompt_front, key)
                if block:
                    expected_tail.extend(block.splitlines())
            self.assertTrue(
                expected_tail, "bundled prompts must declare compatibility/metadata"
            )
            skill = self.HOME / ".pi" / "agent" / "skills" / f"req-{prompt}" / "SKILL.md"
            content = skill.read_text(encoding="utf-8")
            self.assertNotIn("%%CLIUSEREQVERSION%%", content)
            installed_front = cli.extract_frontmatter(content)[0]
            lines = installed_front.splitlines()
            # SRS-368: name and description stay first; SRS-752/SRS-753/SRS-809:
            # version, compatibility, and metadata follow verbatim without substitution.
            self.assertEqual(lines[0], f"name: req-{prompt}")
            self.assertTrue(lines[1].startswith('description: "'))
            self.assertEqual(lines[2:], expected_tail)
            self.assertEqual(
                cli.read_skill_version_pair(installed_front),
                (expected_prompt_ver, cli_version),
            )

    def test_cli_version_token_is_not_substituted_in_synthetic_prompt(self) -> None:
        """!
        @brief Removed legacy `%%CLIUSEREQVERSION%%` token is left unsubstituted in frontmatter and body and omitted from debug logs.
        @satisfies SRS-095, SRS-765
        """
        synthetic_root = Path(tempfile.mkdtemp(prefix="usereq-res-no-cliver-"))
        self.addCleanup(shutil.rmtree, synthetic_root, ignore_errors=True)
        shutil.copytree(cli.RESOURCE_ROOT, synthetic_root, dirs_exist_ok=True)
        prompts = synthetic_root / "prompts"
        (prompts / "analyze.md").write_text(
            "---\n"
            'description: "Synthetic legacy token check."\n'
            'compatibility: "cli-usereq %%CLIUSEREQVERSION%%"\n'
            "metadata:\n"
            '  version: "0.85.0"\n'
            "---\n"
            "Body token: %%CLIUSEREQVERSION%%\n"
            "Args: %%ARGS%%\n",
            encoding="utf-8",
        )
        self.run_cli(["--enable", "pi"])
        stderr_buf = io.StringIO()
        with (
            patch.object(cli, "RESOURCE_ROOT", synthetic_root),
            patch("sys.stderr", stderr_buf),
        ):
            self.assertNotEqual(self.run_cli(["--debug", "install"]), 0)
            content = cli.apply_replacements(
                (synthetic_root / "prompts" / "analyze.md").read_text(encoding="utf-8"),
                cli._build_skill_replacements(),
            )
        skill = cli.provider_skills_root("pi") / "req-analyze" / "SKILL.md"
        self.assertFalse(skill.exists())
        self.assertIn('compatibility: "cli-usereq %%CLIUSEREQVERSION%%"', content)
        self.assertIn("Body token: %%CLIUSEREQVERSION%%", content)
        self.assertNotIn("CLIUSEREQVERSION=", stderr_buf.getvalue())


class TestSkillCheckAnomalies(HomeIsolatedTestCase):
    """SRS-757..SRS-759, SRS-761: anomaly collection over user-level installed skills."""

    def setUp(self) -> None:
        super().setUp()
        self.cli_version = cli.load_package_version()
        self.run_cli(["--enable", "claude", "--enable", "pi"])
        rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)

    def prompt_version(self, prompt_name: str) -> str:
        """Resolve the packaged prompt version used as the expected value."""
        frontmatter = cli.extract_frontmatter(
            (cli.RESOURCE_ROOT / "prompts" / f"{prompt_name}.md").read_text(
                encoding="utf-8"
            )
        )[0]
        return cli.read_skill_version_pair(frontmatter)[0]

    def test_conforming_skills_yield_no_row(self) -> None:
        """expected_output: an empty row list when every skill is present and conforming."""
        rows = cli.collect_skill_check_anomalies(
            ["fix", "flowchart"], ["claude", "pi"], self.cli_version
        )
        self.assertEqual(rows, [])

    def test_missing_and_version_mismatch_rows_are_reported_in_order(self) -> None:
        """expected_output: one MISSING row then one VERSION MISMATCH row in prompt then provider order."""
        # Arrange: remove req-fix for pi; rewrite the req-flowchart version for claude.
        shutil.rmtree(self.HOME / ".pi" / "agent" / "skills" / "req-fix")
        skill = self.HOME / ".claude" / "skills" / "req-flowchart" / "SKILL.md"
        current_version = self.prompt_version("flowchart")
        skill.write_text(
            skill.read_text(encoding="utf-8").replace(
                f'version: "{current_version}"', 'version: "0.0.1"', 1
            ),
            encoding="utf-8",
        )
        # Act
        rows = cli.collect_skill_check_anomalies(
            ["fix", "flowchart"], ["claude", "pi"], self.cli_version
        )
        # Assert
        self.assertEqual(
            rows,
            [
                [
                    "Skill",
                    "req-fix",
                    "pi",
                    "MISSING",
                    "-",
                    f"{self.prompt_version('fix')} (cli-usereq {self.cli_version})",
                ],
                [
                    "Skill",
                    "req-flowchart",
                    "claude",
                    "VERSION MISMATCH",
                    f"0.0.1 (cli-usereq {self.cli_version})",
                    f"{current_version} (cli-usereq {self.cli_version})",
                ],
            ],
        )

    def test_cli_version_mismatch_is_reported(self) -> None:
        """expected_output: a differing running cli-usereq version yields one VERSION MISMATCH row (SRS-759)."""
        fix_version = self.prompt_version("fix")
        rows = cli.collect_skill_check_anomalies(["fix"], ["pi"], "0.0.0")
        self.assertEqual(
            rows,
            [
                [
                    "Skill",
                    "req-fix",
                    "pi",
                    "VERSION MISMATCH",
                    f"{fix_version} (cli-usereq {self.cli_version})",
                    f"{fix_version} (cli-usereq 0.0.0)",
                ]
            ],
        )


class TestCheckCommand(HomeIsolatedTestCase):
    """SRS-755..SRS-762, SRS-766, SRS-767: check subcommand."""

    HEADING = "Skills Check"

    def check_rows(self, output: str) -> list[list[str]]:
        """Extract the Skills Check table rows (header first) from captured stdout."""
        section = output.split(self.HEADING, 1)[1]
        return [
            [cell.strip() for cell in line.split("│")[1:-1]]
            for line in section.splitlines()
            if line.startswith("│ ")
        ]

    def test_check_prints_none_with_exit_zero_when_conforming(self) -> None:
        """expected_output: exit code 0, one Skills Check heading, the (none) marker, and no table (SRS-766)."""
        # Arrange
        self.run_cli(["--enable", "pi"])
        self.run_cli(["install"])
        # Act
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["check"])
        # Assert
        self.assertEqual(rc, 0)
        output = mock_stdout.getvalue()
        self.assertEqual(output.count(self.HEADING), 1)
        self.assertIn("(none)", output)
        self.assertNotIn("╭", output)

    def test_check_reports_missing_and_mismatch_with_exit_code_one(self) -> None:
        """expected_output: exit code 1 with one canonical table listing a MISSING row and a VERSION MISMATCH row (SRS-767)."""
        # Arrange: remove req-fix and rewrite the req-flowchart version for pi.
        self.run_cli(["--enable", "pi"])
        self.run_cli(["install"])
        shutil.rmtree(self.HOME / ".pi" / "agent" / "skills" / "req-fix")
        skill = self.HOME / ".pi" / "agent" / "skills" / "req-flowchart" / "SKILL.md"
        frontmatter, body = cli.extract_frontmatter(skill.read_text(encoding="utf-8"))
        prompt_front = cli.extract_frontmatter(
            (cli.RESOURCE_ROOT / "prompts" / "flowchart.md").read_text(encoding="utf-8")
        )[0]
        flowchart_version = cli.read_skill_version_pair(prompt_front)[0]
        rewritten_frontmatter = frontmatter.replace(
            f'version: "{flowchart_version}"', 'version: "0.0.1"', 1
        )
        skill.write_text(
            f"---\n{rewritten_frontmatter}\n---\n{body}",
            encoding="utf-8",
        )
        cli_version = cli.load_package_version()
        # Act
        with patch("sys.stdout", new_callable=io.StringIO) as mock_stdout:
            rc = self.run_cli(["check"])
        # Assert
        self.assertEqual(rc, 1)
        output = mock_stdout.getvalue()
        self.assertNotIn("(none)", output)
        rows = self.check_rows(output)
        self.assertEqual(
            rows,
            [
                ["Type", "Name", "CLI", "Status", "Installed", "Expected"],
                [
                    "Skill",
                    "req-fix",
                    "pi",
                    "MISSING",
                    "-",
                    f"{self.prompt_version('fix')} (cli-usereq {cli_version})",
                ],
                [
                    "Skill",
                    "req-flowchart",
                    "pi",
                    "VERSION MISMATCH",
                    f"0.0.1 (cli-usereq {cli_version})",
                    f"{flowchart_version} (cli-usereq {cli_version})",
                ],
            ],
        )
        # SRS-636/SRS-637: one rounded top border, one rounded bottom border, and
        # one double-line header separator.
        self.assertEqual(output.count("╭"), 1)
        self.assertEqual(output.count("╰"), 1)
        self.assertEqual(output.count("╞"), 1)
        self.assertEqual(output.count("╡"), 1)
        for square_corner in ("┌", "┐", "└", "┘"):
            self.assertNotIn(square_corner, output)

    def prompt_version(self, prompt_name: str) -> str:
        """Resolve the packaged prompt version used as the expected value."""
        frontmatter = cli.extract_frontmatter(
            (cli.RESOURCE_ROOT / "prompts" / f"{prompt_name}.md").read_text(
                encoding="utf-8"
            )
        )[0]
        return cli.read_skill_version_pair(frontmatter)[0]

    def test_check_without_enabled_provider_exits_four(self) -> None:
        """expected_output: English stderr diagnostic and exit code 4 (SRS-756)."""
        # Arrange: an emptied providers array.
        config_path = cli.get_global_config_path()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps({"providers": []}), encoding="utf-8")
        # Act
        with patch("sys.stderr", new_callable=io.StringIO) as mock_stderr:
            rc = self.run_cli(["check"])
        # Assert
        self.assertEqual(rc, 4)
        self.assertIn("at least one enabled provider", mock_stderr.getvalue())

    def test_check_subparser_defines_no_base_arguments(self) -> None:
        """expected_output: `check` parses without --prj-base/--git-base and `--check` is rejected (SRS-755)."""
        args = cli.parse_args(["check"])
        self.assertEqual(args.command, "check")
        # The check subparser itself defines no base argument (SRS-755); the main
        # parser keeps its global optional --prj-base/--git-base flags.
        parser = cli.build_parser()
        subparsers = next(
            action
            for action in parser._actions
            if action.dest == "command"
            and "check" in (getattr(action, "choices", None) or {})
        )
        choices = cast(
            "dict[str, argparse.ArgumentParser]", subparsers.choices
        )
        option_strings = {
            option
            for action in choices["check"]._actions
            for option in action.option_strings
        }
        self.assertNotIn("--prj-base", option_strings)
        self.assertNotIn("--git-base", option_strings)
        with (
            patch("sys.stderr", new_callable=io.StringIO),
            self.assertRaises(SystemExit) as context,
        ):
            cli.parse_args(["--check"])
        self.assertEqual(context.exception.code, 2)

    def test_check_is_documented_in_inline_help(self) -> None:
        """expected_output: the main help documents check in usage, metavar, and help with columns, statuses, and exit code (SRS-763)."""
        with (
            patch("sys.stdout", new_callable=io.StringIO) as mock_stdout,
            self.assertRaises(SystemExit),
        ):
            cli.build_parser().parse_args(["--help"])
        help_text = mock_stdout.getvalue()
        self.assertIn(",show,check}", help_text)
        lines = help_text.splitlines()
        start = next(
            index
            for index, line in enumerate(lines)
            if line.startswith("    check ")
        )
        block: list[str] = []
        for line in lines[start:]:
            if block and not line.startswith("        "):
                break
            block.append(line)
        check_help = " ".join(block)
        for token in (
            "Installed",
            "Expected",
            "MISSING",
            "VERSION",
            "MISMATCH",
            "exits",
        ):
            self.assertIn(token, check_help)


class TestProjectContainmentSecurity(HomeIsolatedTestCase):
    """! @brief Tests enforcing strict project_base containment across CLI commands.
    @satisfies SRS-392, SRS-396
    """

    def setUp(self) -> None:
        super().setUp()
        self.parent = Path(tempfile.mkdtemp(prefix="usereq-contain-"))
        self.proj = self.parent / "proj"
        self.sibling = self.parent / "proj_evil"
        self.proj.mkdir()
        self.sibling.mkdir()
        self.addCleanup(shutil.rmtree, self.parent, ignore_errors=True)

    def test_make_relative_if_contains_project_rejects_sibling_prefix_trimming(
        self,
    ) -> None:
        """! @brief Sibling-prefix absolute paths are never trimmed into relative paths.
        @satisfies SRS-392
        """
        evil_path = str(self.sibling / "docs")
        result = cli.make_relative_if_contains_project(evil_path, self.proj)
        self.assertEqual(result, evil_path)

    def test_set_directories_reject_removed_subcommands(self) -> None:
        """! @brief set-docs-dir/set-src-dir/set-tests-dir are removed and rejected by parser.
        @satisfies SRS-398, SRS-399, SRS-400, SRS-658
        """
        for argv in (
            ["--prj-base", str(self.proj), "set-docs-dir", "../proj_evil"],
            ["--prj-base", str(self.proj), "set-docs-dir", str(self.sibling)],
            ["--prj-base", str(self.proj), "set-src-dir", "/etc"],
            ["--prj-base", str(self.proj), "set-tests-dir", "../outside"],
        ):
            with (
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                cli.main(argv)

    def test_config_set_rejects_removed_project_dir_keys_without_mutation(
        self,
    ) -> None:
        """! @brief --set on removed project dir keys fails closed and leaves .usereq.conf untouched.
        @satisfies SRS-392, SRS-788
        """
        conf_path = self.proj / ".usereq.conf"
        original = "{}\n"
        conf_path.write_text(original, encoding="utf-8")

        for argv in (
            ["--prj-base", str(self.proj), "--set", "Configuration:docs-dir", "../proj_evil"],
            ["--prj-base", str(self.proj), "--set", "Configuration:src-dir", '["/etc"]'],
            ["--prj-base", str(self.proj), "--set", "Configuration:tests-dir", ".."],
        ):
            with patch("sys.stderr", new_callable=io.StringIO) as err_buf:
                rc = cli.main(argv)
            self.assertEqual(rc, 1)
            self.assertIn("removed project configuration key", err_buf.getvalue())
            self.assertEqual(conf_path.read_text(encoding="utf-8"), original)

    def test_docs_check_and_tokens_reject_external_symlinks(
        self,
    ) -> None:
        """! @brief docs-check and tokens reject external canonical doc symlinks under usereq/docs.
        @satisfies SRS-392, SRS-396
        """
        docs = self.proj / "usereq" / "docs"
        docs.mkdir(parents=True)
        outside_req = self.sibling / "REQUIREMENTS.md"
        outside_req.write_text("# Outside\n", encoding="utf-8")
        (docs / "REQUIREMENTS.md").symlink_to(outside_req)
        (docs / "WORKFLOW.md").write_text("# Workflow\n", encoding="utf-8")
        (docs / "REFERENCES.md").write_text("# Refs\n", encoding="utf-8")
        (self.proj / ".usereq.conf").write_text("{}\n", encoding="utf-8")

        with patch("sys.stderr", new_callable=io.StringIO):
            rc_dc = cli.main(["docs-check", "--prj-base", str(self.proj)])
        self.assertEqual(rc_dc, 1)

        with patch("sys.stderr", new_callable=io.StringIO):
            rc_tok = cli.main(["tokens", "--prj-base", str(self.proj)])
        self.assertEqual(rc_tok, 1)


class TestHardenedSkillInstallerAndCheck(HomeIsolatedTestCase):
    """!
    @brief Verify atomic pre-render skill installation, manifest ownership, managed-only pruning/uninstall, and extended `check`.
    @satisfies SRS-418, SRS-419, SRS-464, SRS-759, SRS-760, SRS-761, SRS-763, SRS-767, SRS-809, SRS-810, SRS-822, SRS-823, SRS-824, SRS-825, SRS-830
    """

    def _copy_resources(self) -> Path:
        """! @brief Use a complete isolated installation catalog.
        @satisfies SRS-824, SRS-825, SRS-857
        """
        root = Path(tempfile.mkdtemp(prefix="usereq-uc7-res-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        return shutil.copytree(cli.RESOURCE_ROOT, root, dirs_exist_ok=True)

    def _assert_invalid_composition(self, root: Path) -> None:
        """! @brief All three commands must reject corruption before writing skills.
        @satisfies SRS-820, SRS-821, SRS-824, SRS-825, SRS-857
        """
        with (
            patch.object(cli, "RESOURCE_ROOT", root),
            patch("sys.stderr", new_callable=io.StringIO),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            self.assertNotEqual(self.run_cli(["install"]), 0)
            self.assertNotEqual(self.run_cli(["check"]), 0)
            self.assertEqual(self.run_cli(["catalog-check", "--source", str(root)]), 1)
            self.assertFalse(cli.provider_skills_root("pi").exists())
            self.assertFalse(cli.get_installed_skills_manifest_path().exists())

    def test_invalid_protocols_and_prompts_fail_without_writes(self) -> None:
        """! @brief Detect invalid rules, malformed composition and stale metadata.
        @satisfies SRS-820, SRS-821, SRS-824, SRS-825, SRS-857, PRM-160, PRM-397
        """
        self.assertEqual(self.run_cli(["--enable", "pi"]), 0)
        root = self._copy_resources()
        common = root / "protocols" / "Execution_Protocol_Common.md"
        text = common.read_text(encoding="utf-8")
        common.unlink()
        self._assert_invalid_composition(root)
        common.symlink_to(cli.RESOURCE_ROOT / "protocols" / common.name)
        self._assert_invalid_composition(root)
        common.unlink()
        for case, bad in {
            "empty": "",
            "truncated": text[:-40],
            "duplicate": text + text,
            "token": text.replace("§1–§7", "%%ARGS%%"),
            "version": text.replace('Protocol:** "1"', 'Protocol:** "2"'),
            "section": text.replace("## 2.", "## 1."),
            "guards": text[:text.index("### Four Elementary")] + text[text.index("### Golden Cleanup"):],
        }.items():
            with self.subTest(case=case):
                self.assertNotEqual(bad, text)
                common.write_text(bad, encoding="utf-8")
                self._assert_invalid_composition(root)
        common.write_bytes(b"\xff")
        self._assert_invalid_composition(root)
        common.write_text(text, encoding="utf-8")
        extra = common.with_name("duplicate.md")
        extra.write_text(text, encoding="utf-8")
        self._assert_invalid_composition(root)
        extra.unlink()
        prompt = root / "prompts" / "write.md"
        source = prompt.read_text(encoding="utf-8")
        prompt.unlink()
        self._assert_invalid_composition(root)
        for case, bad in {
            "missing role": source.replace("## Role Invariants & Policies", ""),
            "duplicate steps": source.replace("\n## Steps\n", "\n## Steps\n## Steps\n"),
            "empty steps": source.partition("\n## Steps\n")[0] + "\n## Steps\n" + source[source.index("<h2"):],
            "external": source.replace("\n## Steps\n", f"\n{common.name}\n## Steps\n"),
            "argument": source.replace("\n## Steps\n", "\n$ARGUMENTS\n## Steps\n"),
            "token": source.replace("\n## Steps\n", "\n%%BAD%%\n## Steps\n"),
            "schema": source.replace('usereq-protocol: "1"', 'usereq-protocol: "2"'),
            "duplicate YAML": source.replace("metadata:", "metadata: {}\nmetadata:"),
            "duplicate nested": source.replace("metadata:", "metadata:\n  usereq-protocol: '0'"),
            "incompatible": source.replace("cli-usereq " + cli.load_package_version(), "cli-usereq 0.0.0"),
        }.items():
            with self.subTest(case=case):
                self.assertNotEqual(bad, source)
                prompt.write_text(bad, encoding="utf-8")
                self._assert_invalid_composition(root)

    def test_check_detects_protocol_drift_and_missing_runtime_template(self) -> None:
        """! @brief Compare installed bytes and validate dynamically referenced files.
        @satisfies SRS-824, SRS-825, PRM-109
        """
        self.assertEqual(self.run_cli(["--enable", "pi"]), 0)
        root = self._copy_resources()
        with patch.object(cli, "RESOURCE_ROOT", root):
            self.assertEqual(self.run_cli(["install"]), 0)
            common = root / "protocols" / "Execution_Protocol_Common.md"
            common.write_text(
                common.read_text(encoding="utf-8").replace("before acting", "before acting on instructions"),
                encoding="utf-8",
            )
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(self.run_cli(["check"]), 1)
                self.assertEqual(out.getvalue().count("CONTENT MISMATCH"), 18)
            template = root / "templates" / "HDT_Test_Authoring_Guide.md"
            template.unlink()
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(self.run_cli(["check"]), 1)
                self.assertIn("MISSING TEMPLATE", out.getvalue())
                self.assertIn(template.name, out.getvalue())
            self.assertNotEqual(self.run_cli(["install"]), 0)

    def test_install_pre_render_abort_leaves_zero_files_written(self) -> None:
        """! @brief Malformed prompt or missing template aborts pre-render with zero files written.
        @satisfies SRS-464, SRS-824, SRS-830
        """
        self.run_cli(["--enable", "claude"])
        # Case 1: second prompt lacks valid YAML frontmatter
        bad_yaml_root = self._copy_resources()
        (bad_yaml_root / "prompts" / "write.md").write_text(
            "no frontmatter delimiters at all\n", encoding="utf-8",
        )
        with (
            patch.object(cli, "RESOURCE_ROOT", bad_yaml_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertNotEqual(rc, 0)
        self.assertFalse((self.HOME / ".claude" / "skills" / "req-analyze").exists())
        self.assertFalse(cli.get_installed_skills_manifest_path().exists())

        # Case 2: prompt references a missing template under %%TEMPLATE_PATH%%
        missing_tpl_root = self._copy_resources()
        prompt = missing_tpl_root / "prompts" / "analyze.md"
        prompt.write_text(
            prompt.read_text(encoding="utf-8").replace(
                "\n## Steps\n", "\nSee %%TEMPLATE_PATH%%/Does_Not_Exist.md\n\n## Steps\n",
            ), encoding="utf-8",
        )
        with (
            patch.object(cli, "RESOURCE_ROOT", missing_tpl_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc2 = self.run_cli(["install"])
        self.assertNotEqual(rc2, 0)
        self.assertFalse((self.HOME / ".claude" / "skills" / "req-analyze").exists())
        self.assertFalse(cli.get_installed_skills_manifest_path().exists())

    def test_install_refuses_symlink_targets_and_unmanaged_collisions(self) -> None:
        """! @brief Symlink destinations and pre-existing unmanaged colliding dirs fail before any write.
        @satisfies SRS-464, SRS-822, SRS-823, SRS-824, SRS-830
        """
        self.run_cli(["--enable", "claude"])
        valid_root = self._copy_resources()

        # 1. Symlinked skill_dir
        skills_root = self.HOME / ".claude" / "skills"
        skills_root.mkdir(parents=True, exist_ok=True)
        outside = self.HOME / "outside-dir"
        outside.mkdir()
        (skills_root / "req-fix").symlink_to(outside)
        with (
            patch.object(cli, "RESOURCE_ROOT", valid_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 1)
        self.assertFalse((skills_root / "req-analyze").exists())
        (skills_root / "req-fix").unlink()

        # 2. Symlinked SKILL.md inside existing dir
        (skills_root / "req-fix").mkdir()
        outside_file = self.HOME / "outside.md"
        outside_file.write_text("do not overwrite\n", encoding="utf-8")
        (skills_root / "req-fix" / "SKILL.md").symlink_to(outside_file)
        with (
            patch.object(cli, "RESOURCE_ROOT", valid_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 1)
        self.assertEqual(outside_file.read_text(encoding="utf-8"), "do not overwrite\n")
        self.assertFalse((skills_root / "req-analyze").exists())
        shutil.rmtree(skills_root / "req-fix")

        # 3. Pre-existing unmanaged colliding directory (user-authored req-fix without cli-usereq compatibility)
        unmanaged = skills_root / "req-fix"
        unmanaged.mkdir()
        (unmanaged / "SKILL.md").write_text(
            "---\nname: req-fix\ndescription: user custom\n---\ncustom body\n",
            encoding="utf-8",
        )
        with (
            patch.object(cli, "RESOURCE_ROOT", valid_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 1)
        self.assertIn("custom body", (unmanaged / "SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse((skills_root / "req-analyze").exists())
        shutil.rmtree(unmanaged)

        # 4. Symlinked installed-skills.json manifest
        manifest_path = cli.get_installed_skills_manifest_path()
        outside_manifest = self.HOME / "outside-manifest.json"
        outside_manifest.write_text("{}\n", encoding="utf-8")
        manifest_path.symlink_to(outside_manifest)
        with (
            patch.object(cli, "RESOURCE_ROOT", valid_root),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            rc = self.run_cli(["install"])
        self.assertEqual(rc, 1)
        self.assertFalse((skills_root / "req-analyze").exists())
        manifest_path.unlink()

    def test_install_writes_manifest_and_preserves_config_isolation(self) -> None:
        """! @brief `install` records ownership in installed-skills.json without mutating config.json or .usereq.conf.
        @satisfies SRS-418, SRS-822, SRS-830
        """
        proj = Path(tempfile.mkdtemp(prefix="usereq-uc7-iso-"))
        self.addCleanup(shutil.rmtree, proj, ignore_errors=True)
        proj_conf = proj / ".usereq.conf"
        proj_conf_text = '{"custom": true}\n'
        proj_conf.write_text(proj_conf_text, encoding="utf-8")

        self.run_cli(["--enable", "claude", "--enable", "pi"])
        config_path = cli.get_global_config_path()
        config_before = config_path.read_text(encoding="utf-8")

        rc = self.run_cli(["install"])
        self.assertEqual(rc, 0)

        # config.json and .usereq.conf must remain byte-for-byte unchanged
        self.assertEqual(config_path.read_text(encoding="utf-8"), config_before)
        self.assertEqual(proj_conf.read_text(encoding="utf-8"), proj_conf_text)

        manifest_path = cli.get_installed_skills_manifest_path()
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(sorted(manifest["providers"].keys()), ["claude", "pi"])
        self.assertEqual(len(manifest["providers"]["claude"]), 18)
        self.assertIn("req-analyze", manifest["providers"]["claude"])
        self.assertIn("req-release", manifest["providers"]["claude"])

    def test_install_uninstall_and_uninstall_all_preserve_req_local_and_prune_managed(
        self,
    ) -> None:
        """! @brief install, uninstall, and uninstall --all preserve user-owned req-local while removing manifest and legacy managed skills.
        @satisfies SRS-418, SRS-419, SRS-809, SRS-810, SRS-822, SRS-823, SRS-830
        """
        self.run_cli(["--enable", "claude", "--enable", "pi"])
        self.assertEqual(self.run_cli(["install"]), 0)

        claude_root = self.HOME / ".claude" / "skills"
        pi_root = self.HOME / ".pi" / "agent" / "skills"
        codex_root = self.HOME / ".codex" / "skills"

        # Create user-owned req-local across providers
        for root in (claude_root, pi_root, codex_root):
            local_dir = root / "req-local"
            local_dir.mkdir(parents=True, exist_ok=True)
            (local_dir / "SKILL.md").write_text(
                "---\nname: req-local\ndescription: user local skill\n---\nuser content\n",
                encoding="utf-8",
            )

        # Create a legacy canonical cli-usereq skill under disabled provider codex (no manifest entry)
        legacy_codex = codex_root / "req-write"
        legacy_codex.mkdir(parents=True, exist_ok=True)
        (legacy_codex / "SKILL.md").write_text(
            "---\n"
            "name: req-write\n"
            'description: "Legacy managed skill"\n'
            'compatibility: "cli-usereq 0.80.0"\n'
            "---\n"
            "legacy body\n",
            encoding="utf-8",
        )

        # Simulate obsolete manifest-tracked skill under claude and attempt a partial catalog
        obsolete_dir = claude_root / "req-obsolete"
        obsolete_dir.mkdir(parents=True, exist_ok=True)
        (obsolete_dir / "SKILL.md").write_text("obsolete\n", encoding="utf-8")
        manifest_path = cli.get_installed_skills_manifest_path()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["providers"]["claude"].append("req-obsolete")
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        single_root = self._copy_resources()
        (single_root / "prompts" / "write.md").unlink()
        with patch.object(cli, "RESOURCE_ROOT", single_root):
            self.assertNotEqual(self.run_cli(["install"]), 0)
            self.assertTrue(obsolete_dir.exists())
            self.assertTrue((claude_root / "req-write").exists())
        self.assertEqual(self.run_cli(["install"]), 0)

        # Obsolete managed skills pruned; req-local preserved!
        self.assertTrue((claude_root / "req-analyze" / "SKILL.md").is_file())
        self.assertFalse(obsolete_dir.exists())
        self.assertTrue((claude_root / "req-write").exists())
        self.assertTrue((claude_root / "req-local" / "SKILL.md").is_file())
        self.assertTrue((pi_root / "req-local" / "SKILL.md").is_file())
        self.assertTrue(legacy_codex.is_dir())

        # `uninstall` removes enabled providers' managed skills only; preserves req-local and disabled codex
        self.assertEqual(self.run_cli(["uninstall"]), 0)
        self.assertFalse((claude_root / "req-analyze").exists())
        self.assertFalse((pi_root / "req-analyze").exists())
        self.assertTrue((claude_root / "req-local" / "SKILL.md").is_file())
        self.assertTrue((pi_root / "req-local" / "SKILL.md").is_file())
        self.assertTrue(legacy_codex.is_dir())

        # `uninstall --all` removes legacy managed skill on disabled codex while preserving req-local everywhere
        self.assertEqual(self.run_cli(["uninstall", "--all"]), 0)
        self.assertFalse(legacy_codex.exists())
        self.assertTrue((codex_root / "req-local" / "SKILL.md").is_file())
        self.assertTrue((claude_root / "req-local" / "SKILL.md").is_file())
        updated_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(updated_manifest["providers"], {})

    def test_check_reports_missing_template_and_content_mismatch_and_help(self) -> None:
        """! @brief `check` detects MISSING TEMPLATE and CONTENT MISMATCH with strict precedence and documents statuses.
        @satisfies SRS-759, SRS-760, SRS-761, SRS-763, SRS-767, SRS-825, SRS-830
        """
        self.run_cli(["--enable", "pi"])
        synth_root = self._copy_resources()
        prompt = synth_root / "prompts" / "analyze.md"
        prompt.write_text(
            prompt.read_text(encoding="utf-8").replace(
                "\n## Steps\n", "\nSee %%TEMPLATE_PATH%%/Requirements_Template.md\n\n## Steps\n",
            ), encoding="utf-8",
        )
        with patch.object(cli, "RESOURCE_ROOT", synth_root):
            self.assertEqual(self.run_cli(["install"]), 0)
            # Clean check exits 0
            with patch("sys.stdout", new_callable=io.StringIO) as out_clean:
                self.assertEqual(self.run_cli(["check"]), 0)
            self.assertIn("(none)", out_clean.getvalue())

            # Tamper req-fix body while keeping version/compatibility intact -> CONTENT MISMATCH
            fix_skill = self.HOME / ".pi" / "agent" / "skills" / "req-fix" / "SKILL.md"
            fix_skill.write_text(
                fix_skill.read_text(encoding="utf-8") + "\ntampered line\n",
                encoding="utf-8",
            )
            # Remove referenced template -> MISSING TEMPLATE on req-analyze
            (synth_root / "templates" / "Requirements_Template.md").unlink()

            with patch("sys.stdout", new_callable=io.StringIO) as out_fail:
                rc = self.run_cli(["check"])
            self.assertEqual(rc, 1)
            output = out_fail.getvalue()
            self.assertIn("MISSING TEMPLATE", output)
            self.assertIn("Requirements_Template.md", output)
            self.assertIn("CONTENT MISMATCH", output)
            self.assertIn("sha256:", output)

            # Precedence check: if req-analyze also has VERSION MISMATCH, VERSION MISMATCH wins over MISSING TEMPLATE
            analyze_skill = self.HOME / ".pi" / "agent" / "skills" / "req-analyze" / "SKILL.md"
            analyze_skill.write_text(
                analyze_skill.read_text(encoding="utf-8").replace(f'version: "{cli.load_package_version()}"', 'version: "0.0.1"', 1),
                encoding="utf-8",
            )
            rows = cli.collect_skill_check_anomalies(
                ["analyze", "fix"], ["pi"], cli.load_package_version()
            )
            self.assertEqual(rows[0][1], "req-analyze")
            self.assertEqual(rows[0][3], "VERSION MISMATCH")
            self.assertEqual(rows[1][1], "req-fix")
            self.assertEqual(rows[1][3], "CONTENT MISMATCH")

        # Verify `check` inline help documents all four statuses (SRS-763)
        parser = cli.build_parser()
        help_text = parser.format_help()
        for status_token in ("MISSING", "VERSION MISMATCH", "MISSING TEMPLATE", "CONTENT MISMATCH"):
            self.assertIn(status_token, help_text)


if __name__ == "__main__":
    unittest.main()
