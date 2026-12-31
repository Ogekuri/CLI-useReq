"""!
@file test_config_cli.py
@brief Unit tests for the configuration CLI, tree renderer, and schema operations.
@details Covers exact renderer output, structural tree invariants, rectangular table
alignment, and command behavior of `--print`, `--info`, `--print-raw`, `--write-config`,
`--get`, `--set`, and `--unset` (SRS-543, SRS-544, SRS-545, SRS-598), plus the
user-global/project-local storage-scope routing of the configuration commands
(SRS-770, SRS-772, SRS-775..SRS-779, SRS-780).
"""

from __future__ import annotations

import copy
import io
import json
import shutil
import stat
import tempfile
import unicodedata
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from usereq import cli, config_cli
from usereq.config_cli import (
    GLOBAL_CONFIG_KEYS,
    PROJECT_CONFIG_KEYS,
    RenderNode,
    format_table,
    render_text,
)

TREE_MARKERS = ("├── ", "└── ")
PREFIX_SEGMENTS = ("│   ", "    ")
TABLE_CHARS = "│┬┼┴┌┐├┤└┘╭╮╰╯╞╡╪"


def display_width(text: str) -> int:
    """! @brief Measure terminal display width independently of production code. """
    total = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        total += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return total


def split_prefix(line: str) -> tuple[list[str], str]:
    """! @brief Split leading four-character tree prefix segments from a line. """
    segments: list[str] = []
    rest = line
    while rest.startswith(("│   ", "    ")):
        segments.append(rest[:4])
        rest = rest[4:]
    return segments, rest


def validate_tree_structure(lines: list[str], root_details: bool = False) -> None:
    """!
    @brief Assert tree topology invariants over rendered output.
    @param lines {list[str]} Rendered output lines; the first line is the display root heading.
    @param root_details {bool} True when the display root carries attached details.
    @details Verifies ancestor segment encoding, sibling order, detail ownership, and the
    absence of structural markers on detail lines (SRS-544).
    """
    assert lines, "rendered output must not be empty"  # nosec B101
    last_flags: list[bool] = []
    previous_at_depth: dict[int, bool] = {}
    owner: tuple[int, bool] | None = None
    for line in lines[1:]:
        assert line.strip(), "empty output line"  # nosec B101
        segments, rest = split_prefix(line)
        if rest.startswith(TREE_MARKERS):
            is_last = rest.startswith("└── ")
            depth = len(segments)
            assert depth <= len(last_flags), f"depth jump on line: {line!r}"  # nosec B101
            for position in range(depth):
                expected = "    " if last_flags[position] else "│   "
                assert segments[position] == expected, f"bad ancestor prefix: {line!r}"  # nosec B101
            for position in [key for key in previous_at_depth if key > depth]:
                del previous_at_depth[position]
            assert previous_at_depth.get(depth) is not True, (  # nosec B101
                f"node after final sibling: {line!r}"
            )
            last_flags = last_flags[:depth] + [is_last]
            previous_at_depth[depth] = is_last
            owner = (depth, is_last)
        else:
            assert not rest.startswith(TREE_MARKERS), f"malformed marker: {line!r}"  # nosec B101
            if owner is None:
                assert root_details, f"detail before any node: {line!r}"  # nosec B101
                assert segments == ["    "], f"root detail prefix: {line!r}"  # nosec B101
                continue
            depth, is_last = owner
            assert len(segments) == depth + 1, f"detail depth mismatch: {line!r}"  # nosec B101
            for position in range(depth):
                expected = "    " if last_flags[position] else "│   "
                assert segments[position] == expected, f"bad detail ancestor: {line!r}"  # nosec B101
            expected_own = "    " if is_last else "│   "
            assert segments[-1] == expected_own, f"bad detail continuation: {line!r}"  # nosec B101


def validate_tables(lines: list[str]) -> int:
    """!
    @brief Assert every rendered table is rectangular and correctly anchored.
    @param lines {list[str]} Rendered output lines.
    @return {int} Number of validated tables.
    @details Checks equal display widths, aligned border columns, and identical owner
    prefixes for every table block (SRS-544).
    """
    tables = 0
    position = 0
    while position < len(lines):
        segments, rest = split_prefix(lines[position])
        if not rest.startswith("╭"):
            position += 1
            continue
        prefix = "".join(segments)
        block: list[str] = []
        while position < len(lines):
            current_segments, current_rest = split_prefix(lines[position])
            assert "".join(current_segments) == prefix, "table owner prefix mismatch"  # nosec B101
            block.append(current_rest)
            position += 1
            if current_rest.startswith("╰"):
                break
        assert block[0].startswith("╭"), "table must start with a rounded top border"  # nosec B101
        assert block[-1].startswith("╰"), "table must end with a rounded bottom border"  # nosec B101
        widths = {display_width(row) for row in block}
        assert len(widths) == 1, f"table rows differ in width: {sorted(widths)}"  # nosec B101
        border_columns = None
        for row in block:
            columns = []
            column = 0
            for char in row:
                if char in TABLE_CHARS:
                    columns.append(column)
                column += 2 if (
                    not unicodedata.combining(char)
                    and unicodedata.east_asian_width(char) in ("W", "F")
                ) else (0 if unicodedata.combining(char) else 1)
            if border_columns is None:
                border_columns = columns
            assert border_columns == columns, "misaligned table border columns"  # nosec B101
        tables += 1
    return tables


class HomeTestCase(unittest.TestCase):
    """! @brief Base class isolating HOME and disabling the startup release-check. """

    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="usereq-config-home-"))
        self.project = Path(tempfile.mkdtemp(prefix="usereq-config-project-"))
        patcher = patch("usereq.cli.home_dir", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.project, ignore_errors=True)

    @property
    def config_path(self) -> Path:
        """! @brief Return the isolated user-global configuration file path. """
        return self.home / ".config" / "cli-usereq" / "config.json"

    @property
    def project_config_path(self) -> Path:
        """! @brief Return the isolated project-local configuration file path. """
        return self.project / ".usereq.conf"

    @property
    def prj_argv(self) -> list[str]:
        """! @brief Return the `--prj-base` argument pair selecting the isolated project. """
        return ["--prj-base", str(self.project)]

    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        """! @brief Run one CLI invocation with captured streams. """
        out = io.StringIO()
        err = io.StringIO()
        with (
            patch("usereq.cli.maybe_notify_newer_version", autospec=True),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def read_config(self) -> dict:
        """! @brief Read the isolated configuration JSON payload. """
        return json.loads(self.config_path.read_text(encoding="utf-8"))


class TestRendererGoldenOutput(unittest.TestCase):
    """! @brief SRS-543: exact renderer output for synthetic trees. """

    def test_single_root_child(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        root.children = [RenderNode("Only", "Only", "string", "Only = 1 (default)")]
        self.assertEqual(render_text(root), "Root - heading\n└── Only = 1 (default)")

    def test_two_root_siblings(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        root.children = [
            RenderNode("First", "First", "string", "First = 1 (default)"),
            RenderNode("Second", "Second", "string", "Second = 2 (custom)"),
        ]
        expected = (
            "Root - heading\n"
            "├── First = 1 (default)\n"
            "└── Second = 2 (custom)"
        )
        self.assertEqual(render_text(root), expected)

    def test_nested_first_middle_last_siblings(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        branch = RenderNode("Branch", "Branch", "section", "Branch - [Path: Branch]")
        branch.children = [
            RenderNode("One", "Branch:One", "string", "One = 1"),
            RenderNode("Two", "Branch:Two", "string", "Two = 2"),
            RenderNode("Three", "Branch:Three", "string", "Three = 3"),
        ]
        root.children = [branch]
        expected = (
            "Root - heading\n"
            "└── Branch - [Path: Branch]\n"
            "    ├── One = 1\n"
            "    ├── Two = 2\n"
            "    └── Three = 3"
        )
        self.assertEqual(render_text(root), expected)

    def test_non_last_leaf_with_details(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        leaf = RenderNode("Leaf", "Leaf", "array", "Leaf = (1 items)")
        leaf.details = [["Default : []"], ["Set cmd : --set Leaf:0 x"]]
        root.children = [leaf, RenderNode("Last", "Last", "string", "Last = 1")]
        expected = (
            "Root - heading\n"
            "├── Leaf = (1 items)\n"
            "│   Default : []\n"
            "│   Set cmd : --set Leaf:0 x\n"
            "└── Last = 1"
        )
        self.assertEqual(render_text(root), expected)

    def test_last_leaf_with_details(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        leaf = RenderNode("Leaf", "Leaf", "map", "Leaf = (0 entries)")
        leaf.details = [["Reset cmd : --unset Leaf"]]
        root.children = [leaf]
        expected = (
            "Root - heading\n"
            "└── Leaf = (0 entries)\n"
            "    Reset cmd : --unset Leaf"
        )
        self.assertEqual(render_text(root), expected)

    def test_branch_with_details_and_children(self) -> None:
        root = RenderNode("Root", "", "section", "Root - heading")
        branch = RenderNode("Block", "Block", "section", "Block - [Path: Block]")
        branch.details = [["Reset block : --unset Block"]]
        branch.children = [RenderNode("Child", "Block:Child", "string", "Child = 1")]
        root.children = [
            branch,
            RenderNode("Tail", "Tail", "string", "Tail = 2"),
        ]
        expected = (
            "Root - heading\n"
            "├── Block - [Path: Block]\n"
            "│   Reset block : --unset Block\n"
            "│   └── Child = 1\n"
            "└── Tail = 2"
        )
        self.assertEqual(render_text(root), expected)
        validate_tree_structure(render_text(root).split("\n"))

    def test_requested_subtree_root_details_indent(self) -> None:
        node = RenderNode("Leaf", "Leaf", "array", "Leaf = (2 items)")
        node.details = [format_table(["Idx", "Value"], [["0", '"a"']])]
        expected = (
            "Leaf = (2 items)\n"
            "    ╭─────┬───────╮\n"
            "    │ Idx │ Value │\n"
            "    ╞═════╪═══════╡\n"
            '    │ 0   │ "a"   │\n'
            "    ╰─────┴───────╯"
        )
        self.assertEqual(render_text(node), expected)
        validate_tables(render_text(node).split("\n"))


class TestTableLayout(unittest.TestCase):
    """! @brief SRS-543/SRS-544: measured table layout and escaping. """

    def test_rectangular_ascii_table(self) -> None:
        rows = format_table(["Key", "Value"], [["a", "1"], ["bb", "22"]])
        self.assertEqual(rows[0], "╭─────┬───────╮")
        self.assertEqual(rows[1], "│ Key │ Value │")
        self.assertEqual(rows[2], "╞═════╪═══════╡")
        self.assertEqual(rows[-1], "╰─────┴───────╯")
        validate_tables(rows)

    def test_unicode_and_escaped_newline_cells(self) -> None:
        rows = format_table(["Field", "Text"], [["wide", "日本語"], ["multi", "a\nb"]])
        joined = "\n".join(rows)
        self.assertNotIn("\n" + "a\nb", joined)
        self.assertIn("a\\nb", joined)
        validate_tables(rows)

    def test_empty_row_table_is_rectangular(self) -> None:
        rows = format_table(["Only"], [])
        validate_tables(rows)


class TestConfigurationCommands(HomeTestCase):
    """! @brief SRS-545: command behavior of the configuration CLI. """

    def write_payload(self, payload: dict) -> bytes:
        """! @brief Write a raw user-global payload and return its exact bytes. """
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(payload, indent=4).encode("utf-8")
        self.config_path.write_bytes(data)
        return data

    def write_project_payload(self, payload: dict) -> bytes:
        """! @brief Write a raw project-local payload and return its exact bytes. """
        data = json.dumps(payload, indent=4).encode("utf-8")
        self.project_config_path.write_bytes(data)
        return data

    def read_project_config(self) -> dict:
        """! @brief Read the isolated project-local JSON payload; empty when absent. """
        if not self.project_config_path.is_file():
            return {}
        return json.loads(self.project_config_path.read_text(encoding="utf-8"))

    def test_print_does_not_create_configuration_file(self) -> None:
        """!
        @brief SRS-529/SRS-798: read-only --print/--info/--get/--print-raw never create config.json.
        @satisfies SRS-529, SRS-798
        """
        self.assertFalse(self.config_path.exists())
        code, out, err = self.run_cli(["--print"])
        self.assertEqual(code, 0, err)
        self.assertFalse(self.config_path.exists())
        self.assertIn("Application_Configuration", out)
        self.assertIn("Configuration - [Path: Configuration]", out)
        validate_tree_structure(out.splitlines())

        code_info, _, err_info = self.run_cli(["--info"])
        self.assertEqual(code_info, 0, err_info)
        self.assertFalse(self.config_path.exists())

        code_get, out_get, err_get = self.run_cli(["--get", "Configuration:providers"])
        self.assertEqual(code_get, 0, err_get)
        self.assertEqual(json.loads(out_get), [])
        self.assertFalse(self.config_path.exists())

        code_raw, out_raw, err_raw = self.run_cli(["--print-raw"])
        self.assertEqual(code_raw, 0, err_raw)
        self.assertEqual(
            json.loads(out_raw),
            config_cli.default_config(GLOBAL_CONFIG_KEYS),
        )
        self.assertFalse(self.config_path.exists())

    def test_print_full_tree_is_structural(self) -> None:
        code, out, _ = self.run_cli(["--print"])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        validate_tree_structure(lines)
        self.assertGreaterEqual(validate_tables(lines), 1)
        self.assertNotIn("Application_Configuration:", out)

    def test_info_full_tree_is_structural(self) -> None:
        code, out, err = self.run_cli(["--info"])
        self.assertEqual(code, 0, err)
        validate_tree_structure(out.splitlines())
        self.assertGreaterEqual(validate_tables(out.splitlines()), 1)
        self.assertIn("[Array[String]: enum provider]", out)
        self.assertIn("--set Configuration:providers:+", out)
        self.assertNotIn("...", out)

    def test_info_regression_detail_prefixes(self) -> None:
        code, out, _ = self.run_cli(["--info"])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertIn(
            "└── Configuration - [Path: Configuration] User-global and project-local useReq configuration.",
            lines,
        )
        self.assertIn("    Reset block : --unset Configuration", lines)
        self.assertIn(
            "    ├── providers - [Array[String]: enum provider] Provider CLI names enabled for skill installation.",
            lines,
        )
        self.assertIn(
            "    ├── static-check - [Map[String, Dictionary]] Static-check tools keyed by canonical language name.",
            lines,
        )
        self.assertIn(
            "        Default : true (restored via: --unset Configuration:auto-install)",
            lines,
        )
        for line in lines:
            self.assertNotIn("│   ├── ", line)
            self.assertNotIn("│   └── ", line)

    def test_get_emits_json_only(self) -> None:
        code, out, err = self.run_cli(["--get", "Configuration:auto-install"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "true\n")
        self.assertIs(json.loads(out), True)

    def test_get_section_emits_json_object(self) -> None:
        code, out, _ = self.run_cli(["--get", "Configuration"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(
            sorted(payload),
            sorted(config_cli.CONFIG_KEYS),
        )

    def test_removed_directory_keys_rejected_in_cli_and_file(self) -> None:
        """! @brief SRS-788: removed docs-dir/tests-dir/src-dir keys fail closed in CLI paths and .usereq.conf. """
        for removed_key in ("docs-dir", "tests-dir", "src-dir"):
            for argv in (
                ["--get", f"Configuration:{removed_key}"],
                self.prj_argv + ["--get", f"Configuration:{removed_key}"],
                self.prj_argv + ["--set", f"Configuration:{removed_key}", "custom"],
                self.prj_argv + ["--unset", f"Configuration:{removed_key}"],
                ["--print", f"Configuration:{removed_key}"],
                ["--info", f"Configuration:{removed_key}"],
            ):
                code, out, err = self.run_cli(argv)
                self.assertEqual(code, 1, argv)
                self.assertEqual(out, "", argv)
                self.assertIn("removed project configuration key", err, argv)
                self.assertIn("usereq/docs", err, argv)
            before = self.write_project_payload({removed_key: "custom"})
            code, out, err = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Python:enabled"]
            )
            self.assertEqual(code, 1, removed_key)
            self.assertEqual(out, "", removed_key)
            self.assertIn(removed_key, err, removed_key)
            self.assertEqual(self.project_config_path.read_bytes(), before)
            self.project_config_path.unlink()

    def test_set_typed_values_persist(self) -> None:
        """! @brief SRS-770/SRS-776/SRS-798: --set persists target value plus all scope defaults. """
        self.assertEqual(
            self.run_cli(
                self.prj_argv
                + ["--set", "Configuration:static-check:Python:enabled", "disable"]
            )[0],
            0,
        )
        self.assertEqual(self.run_cli(["--set", "Configuration:auto-install", "false"])[0], 0)
        self.assertEqual(self.run_cli(["--set", "Configuration:providers:+", "pi"])[0], 0)
        project_payload = self.read_project_config()
        self.assertEqual(sorted(project_payload), sorted(PROJECT_CONFIG_KEYS))
        self.assertEqual(project_payload["static-check"]["Python"]["enabled"], "disable")
        payload = self.read_config()
        self.assertNotIn("static-check", payload)
        self.assertIs(payload["auto-install"], False)
        self.assertEqual(payload["providers"], ["pi"])

    def test_set_rejects_invalid_enum_without_mutation(self) -> None:
        before = self.write_payload({"providers": ["pi"]})
        code, out, err = self.run_cli(["--set", "Configuration:providers:+", "unknown"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Configuration:providers:+", err)
        self.assertEqual(self.config_path.read_bytes(), before)

    def test_set_rejects_out_of_range_index_without_mutation(self) -> None:
        before = self.write_payload({"providers": ["pi"]})
        code, _, err = self.run_cli(
            ["--set", "Configuration:providers:4", "claude"]
        )
        self.assertEqual(code, 1)
        self.assertIn("out of range", err)
        self.assertEqual(self.config_path.read_bytes(), before)

    def test_array_item_requires_single_item(self) -> None:
        self.write_payload({})
        code, _, err = self.run_cli(
            ["--set", "Configuration:providers:+", '["pi", "claude"]']
        )
        self.assertEqual(code, 1)
        self.assertIn("exactly one item", err)

    def test_whole_array_requires_json_array(self) -> None:
        self.write_payload({})
        code, _, err = self.run_cli(
            ["--set", "Configuration:providers", '{"a": 1}']
        )
        self.assertEqual(code, 1)
        self.assertIn("must be a JSON array", err)

    def test_unset_restores_default_and_removes_keys(self) -> None:
        """! @brief SRS-536/SRS-768/SRS-770: --unset restores defaults and persists them without deleting .usereq.conf. """
        self.write_project_payload(
            {"static-check": {"Python": {"enabled": "disable", "checkers": []}}}
        )
        self.write_payload({"providers": ["pi"]})
        self.assertEqual(
            self.run_cli(self.prj_argv + ["--unset", "Configuration:static-check"])[0], 0
        )
        self.assertTrue(self.project_config_path.is_file())
        self.assertEqual(
            self.read_project_config(),
            config_cli.default_config(PROJECT_CONFIG_KEYS),
        )
        self.assertEqual(self.run_cli(["--unset", "Configuration:providers:0"])[0], 0)
        payload = self.read_config()
        self.assertEqual(payload["providers"], [])

    def test_unset_required_field_fails_without_mutation(self) -> None:
        before = self.write_project_payload(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "ruff", "params": ["check"]}
                        ],
                    }
                }
            }
        )
        code, _, err = self.run_cli(
            self.prj_argv
            + ["--unset", "Configuration:static-check:Python:checkers:0:module"]
        )
        self.assertEqual(code, 1)
        self.assertIn("required", err)
        self.assertEqual(self.project_config_path.read_bytes(), before)

    def test_unset_optional_field_removes_key(self) -> None:
        self.write_project_payload(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "ruff", "params": ["check"]}
                        ],
                    }
                }
            }
        )
        code, _, err = self.run_cli(
            self.prj_argv
            + ["--unset", "Configuration:static-check:Python:checkers:0:params"]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(
            self.read_project_config()["static-check"]["Python"]["checkers"][0],
            {"module": "Command", "cmd": "ruff"},
        )

    def test_root_section_write_persists_only_addressed_scope(self) -> None:
        """! @brief SRS-770/SRS-777/SRS-788: root-section writes persist only addressed scope and reject removed keys. """
        self.write_payload({"auto-install": False})
        code, _, err = self.run_cli(
            ["--set", "Configuration", '{"providers": ["pi"], "static-check": {}}']
        )
        self.assertEqual(code, 0, err)
        payload = self.read_config()
        self.assertEqual(payload["providers"], ["pi"])
        self.assertNotIn("static-check", payload)
        code, _, err = self.run_cli(
            self.prj_argv + ["--set", "Configuration", '{"docs-dir": "handbook"}']
        )
        self.assertEqual(code, 1)
        self.assertIn("removed project configuration key", err)
        code, _, err = self.run_cli(
            self.prj_argv
            + [
                "--set",
                "Configuration",
                '{"static-check": {"Python": {"enabled": "disable", "checkers": []}}}',
            ]
        )
        self.assertEqual(code, 0, err)
        project_payload = self.read_project_config()
        self.assertEqual(sorted(project_payload), sorted(PROJECT_CONFIG_KEYS))
        self.assertEqual(project_payload["static-check"]["Python"], {"enabled": "disable", "checkers": []})

    def test_print_raw_preserves_bytes(self) -> None:
        raw = self.write_payload({"providers": ["pi"]})
        code, out, err = self.run_cli(["--print-raw"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out.encode("utf-8"), raw)

    def test_print_raw_does_not_tree_format(self) -> None:
        self.write_payload({"providers": ["pi"]})
        _, out, _ = self.run_cli(["--print-raw"])
        self.assertNotIn("Application_Configuration", out)
        self.assertNotIn("├──", out)

    def test_print_subtree_has_no_fake_ancestors(self) -> None:
        code, out, err = self.run_cli(["--print", "Configuration:providers"])
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("providers = "))
        validate_tree_structure(lines, root_details=True)
        self.assertNotIn("Configuration -", out)

    def test_info_subtree_section_badge(self) -> None:
        code, out, err = self.run_cli(["--info", "Configuration"])
        self.assertEqual(code, 0, err)
        first = out.splitlines()[0]
        self.assertEqual(
            first,
        "Configuration - [Path: Configuration] User-global and project-local useReq configuration.",
        )
        self.assertIn("    Reset block : --unset Configuration", out.splitlines())

    def test_error_paths_write_stderr_only(self) -> None:
        for argv in (
            ["--get", "Configuration:unknown"],
            ["--set", "Configuration:providers:+", "unknown"],
            ["--unset", "Configuration:static-check:Python:checkers:0:module"],
        ):
            code, out, err = self.run_cli(argv)
            self.assertEqual(code, 1, argv)
            self.assertEqual(out, "", argv)
            self.assertTrue(err.strip(), argv)

    def test_multiple_configuration_commands_are_rejected(self) -> None:
        code, out, err = self.run_cli(
            ["--print", "--get", "Configuration:auto-install"]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("exactly one", err)

    def test_write_config_adds_only_missing_defaults(self) -> None:
        """! @brief SRS-593/SRS-778: missing global-scoped parameters receive schema defaults. """
        self.write_payload({"providers": []})
        code, out, err = self.run_cli(["--write-config"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "", "no stdout payload on success")
        payload = self.read_config()
        self.assertEqual(sorted(payload), sorted(GLOBAL_CONFIG_KEYS))
        self.assertIs(payload["auto-install"], True)
        self.assertEqual(payload["providers"], [])
        self.assertFalse(self.project_config_path.exists())

    def test_write_config_preserves_every_stored_value(self) -> None:
        """! @brief SRS-594: stored parameter values are never altered. """
        stored = {
            "auto-install": False,
            "providers": ["pi"],
        }
        self.write_payload(stored)
        project_stored = {
            "static-check": {
                "Python": {
                    "enabled": "enable",
                    "checkers": [
                        {"module": "Command", "cmd": "pyright", "params": ["--outputjson"]}
                    ],
                }
            },
        }
        project_before = self.write_project_payload(project_stored)
        code, out, err = self.run_cli(self.prj_argv + ["--write-config"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "")
        payload = self.read_config()
        for key, value in stored.items():
            self.assertEqual(payload[key], value, key)
        self.assertEqual(self.project_config_path.read_bytes(), project_before)

    def test_write_config_bootstraps_absent_file(self) -> None:
        """! @brief SRS-596: absent file initializes from global-scoped schema defaults. """
        self.assertFalse(self.config_path.exists())
        code, out, err = self.run_cli(["--write-config"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "")
        self.assertEqual(
            self.read_config(), config_cli.default_config(GLOBAL_CONFIG_KEYS)
        )

    def test_write_config_without_missing_keys_is_byte_stable(self) -> None:
        """! @brief SRS-594: complete payloads are not rewritten. """
        self.write_payload({"auto-install": True, "providers": []})
        self.assertEqual(self.run_cli(["--write-config"])[0], 0)
        after_first = self.config_path.read_bytes()
        self.assertEqual(self.run_cli(["--write-config"])[0], 0)
        self.assertEqual(self.config_path.read_bytes(), after_first)

    def test_write_config_rejects_combined_commands(self) -> None:
        """! @brief SRS-519, SRS-597: exactly one configuration command per invocation. """
        code, out, err = self.run_cli(["--write-config", "--print"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("exactly one", err)

    def test_write_config_invalid_stored_value_fails_without_mutation(self) -> None:
        """! @brief SRS-595, SRS-597: validation failure reports stderr, no mutation. """
        before = self.write_payload({"providers": "pi"})
        code, out, err = self.run_cli(["--write-config"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertTrue(err.strip())
        self.assertEqual(self.config_path.read_bytes(), before)

    def test_invalid_configuration_file_reports_error(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text("{not json", encoding="utf-8")
        code, out, err = self.run_cli(["--print"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("not valid JSON", err)

    def test_atomic_write_failure_preserves_original(self) -> None:
        before = self.write_project_payload({"custom": "keep"})
        os_mode = config_cli.os
        with patch.object(os_mode, "replace", side_effect=OSError("boom")):
            code, out, err = self.run_cli(
                self.prj_argv
                + ["--set", "Configuration:static-check:Python:enabled", "disable"]
            )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("cannot write configuration file", err)
        self.assertEqual(self.project_config_path.read_bytes(), before)

    def test_set_preserves_file_mode(self) -> None:
        self.write_project_payload({"custom": "keep"})
        self.project_config_path.chmod(0o640)
        self.assertEqual(
            self.run_cli(
                self.prj_argv
                + ["--set", "Configuration:static-check:Python:enabled", "disable"]
            )[0],
            0,
        )
        self.assertEqual(
            stat.S_IMODE(self.project_config_path.stat().st_mode), 0o640
        )

    def test_set_static_check_map_key_and_field(self) -> None:
        self.write_project_payload({})
        code, _, err = self.run_cli(
            self.prj_argv
            + [
                "--set",
                "Configuration:static-check:Python",
                '{"enabled": "enable", "checkers": [{"module": "Command", "cmd": "pyright"}]}',
            ]
        )
        self.assertEqual(code, 0, err)
        code, _, err = self.run_cli(
            self.prj_argv
            + [
                "--set",
                "Configuration:static-check:Python:checkers:+",
                '{"module": "Command", "cmd": "ruff"}',
            ]
        )
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli(
            self.prj_argv + ["--get", "Configuration:static-check:Python:checkers:1:cmd"]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), "ruff")

    def test_empty_path_token_is_rejected(self) -> None:
        self.write_payload({})
        code, _, err = self.run_cli(["--get", "Configuration::providers"])
        self.assertEqual(code, 1)
        self.assertIn("empty token", err)

    def test_set_scan_by_dir_true_on_capable_entry(self) -> None:
        """!
        @brief SRS-585/SRS-586: `scan-by-dir` true persists on a directory-scan-capable entry.
        """
        self.write_project_payload(
            {
                "static-check": {
                    "Python": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "ruff", "params": ["check"]}
                        ],
                    }
                }
            }
        )
        code, _, err = self.run_cli(
            self.prj_argv
            + ["--set", "Configuration:static-check:Python:checkers:0:scan-by-dir", "true"]
        )
        self.assertEqual(code, 0, err)
        self.assertIs(
            self.read_project_config()["static-check"]["Python"]["checkers"][0][
                "scan-by-dir"
            ],
            True,
        )

    def test_set_scan_by_dir_true_on_incapable_entry_rejected(self) -> None:
        """!
        @brief SRS-584/SRS-586: `scan-by-dir` true on incapable entries (`node`, `pyright`,
          `cargo`) fails without mutation, while `gosec` is accepted.
        """
        self.write_project_payload(
            {
                "static-check": {
                    "Go": {
                        "enabled": "enable",
                        "checkers": [{"module": "Command", "cmd": "gosec"}],
                    }
                }
            }
        )
        code, _, err = self.run_cli(
            self.prj_argv
            + ["--set", "Configuration:static-check:Go:checkers:0:scan-by-dir", "true"]
        )
        self.assertEqual(code, 0, err)
        self.assertIs(
            self.read_project_config()["static-check"]["Go"]["checkers"][0][
                "scan-by-dir"
            ],
            True,
        )
        for incapable_cmd in ("node", "pyright", "cargo"):
            with self.subTest(cmd=incapable_cmd):
                before = self.write_project_payload(
                    {
                        "static-check": {
                            "Python": {
                                "enabled": "enable",
                                "checkers": [{"module": "Command", "cmd": incapable_cmd}],
                            }
                        }
                    }
                )
                code, out, err = self.run_cli(
                    self.prj_argv
                    + [
                        "--set",
                        "Configuration:static-check:Python:checkers:0:scan-by-dir",
                        "true",
                    ]
                )
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertIn("does not support directory scanning", err)
                self.assertEqual(self.project_config_path.read_bytes(), before)

    def test_project_scoped_write_requires_prj_base(self) -> None:
        """! @brief SRS-772/SRS-780: project-scoped --set/--unset exit 1 without --prj-base. """
        for argv in (
            ["--set", "Configuration:static-check:Python:enabled", "disable"],
            ["--unset", "Configuration:static-check"],
        ):
            code, out, err = self.run_cli(argv)
            self.assertEqual(code, 1, argv)
            self.assertEqual(out, "", argv)
            self.assertIn("--prj-base", err, argv)
        self.assertFalse(self.project_config_path.exists())

    def test_project_scoped_set_persists_default_equal_values(self) -> None:
        """!
        @brief SRS-768/SRS-770/SRS-780: default-equal project values are persisted and never deleted.
        """
        self.write_project_payload(
            {"static-check": {"Python": {"enabled": "disable", "checkers": []}}}
        )
        self.assertEqual(
            self.run_cli(
                self.prj_argv
                + ["--set", "Configuration:static-check:Python:enabled", "enable"]
            )[0],
            0,
        )
        stored_mid = self.read_project_config()
        self.assertEqual(sorted(stored_mid), sorted(PROJECT_CONFIG_KEYS))
        self.assertEqual(
            sorted(stored_mid["static-check"]),
            sorted(config_cli.default_static_check_map()),
        )
        self.assertEqual(
            self.run_cli(self.prj_argv + ["--unset", "Configuration:static-check"])[0],
            0,
        )
        self.assertTrue(self.project_config_path.is_file())
        self.assertEqual(
            self.read_project_config(),
            config_cli.default_config(PROJECT_CONFIG_KEYS),
        )

    def test_pi_usereq_interoperability_roundtrip(self) -> None:
        """!
        @brief SRS-797: round-trip `.usereq.conf` in-memory read defaults, removed-key rejection, and explicit-write persistence.
        @satisfies SRS-424, SRS-584, SRS-768, SRS-770, SRS-771, SRS-781, SRS-787, SRS-788, SRS-789, SRS-791, SRS-797, SRS-798, SRS-799
        """
        initial_bytes = self.write_project_payload(
            {
                "static-check": {
                    "Python": {"enabled": "disable", "checkers": []},
                    "Go": {
                        "enabled": "enable",
                        "checkers": [
                            {"module": "Command", "cmd": "gosec", "scan-by-dir": True}
                        ],
                    },
                },
                "custom-tool-key": {"keep": True},
            }
        )
        with patch.object(
            config_cli, "write_config", side_effect=AssertionError("unexpected read write")
        ):
            code_rust, out_rust, err_rust = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Rust:enabled"]
            )
            self.assertEqual(code_rust, 0, err_rust)
            self.assertEqual(json.loads(out_rust), "enable")

            code_py, out_py, err_py = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Python"]
            )
            self.assertEqual(code_py, 0, err_py)
            self.assertEqual(json.loads(out_py), {"enabled": "disable", "checkers": []})

        # Read-only commands MUST leave .usereq.conf bytes untouched (SRS-771, SRS-798).
        self.assertEqual(self.project_config_path.read_bytes(), initial_bytes)

        # Explicit write persists full defaults and preserves unknown third-party keys (SRS-770, SRS-789).
        code_set, _, err_set = self.run_cli(
            self.prj_argv
            + ["--set", "Configuration:static-check:Python:enabled", "enable"]
        )
        self.assertEqual(code_set, 0, err_set)
        raw_text = self.project_config_path.read_text(encoding="utf-8")
        self.assertTrue(raw_text.endswith("\n"))
        stored = json.loads(raw_text)
        self.assertEqual(sorted(k for k in stored if k != "custom-tool-key"), sorted(PROJECT_CONFIG_KEYS))
        self.assertEqual(stored["custom-tool-key"], {"keep": True})
        self.assertEqual(
            sorted(stored["static-check"]),
            sorted(config_cli.default_static_check_map()),
        )
        self.assertEqual(
            stored["static-check"]["Go"]["checkers"],
            [{"module": "Command", "cmd": "gosec", "scan-by-dir": True}],
        )

        partial_bytes = self.write_project_payload(
            {"static-check": {"Python": {"enabled": "disable"}}}
        )
        with patch.object(
            config_cli, "write_config", side_effect=AssertionError("unexpected read write")
        ):
            code_partial, out_partial, err_partial = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Python"]
            )
        self.assertEqual(code_partial, 0, err_partial)
        partial_val = json.loads(out_partial)
        self.assertEqual(partial_val["enabled"], "disable")
        self.assertEqual(len(partial_val["checkers"]), 3)
        self.assertEqual(self.project_config_path.read_bytes(), partial_bytes)

        code_unset, _, err_unset = self.run_cli(
            self.prj_argv + ["--unset", "Configuration:static-check:Python"]
        )
        self.assertEqual(code_unset, 0, err_unset)
        self.assertTrue(self.project_config_path.is_file())
        self.assertEqual(
            self.read_project_config(),
            config_cli.default_config(PROJECT_CONFIG_KEYS),
        )

    def test_reads_resolve_defaults_in_memory_without_mutating_files(self) -> None:
        """!
        @brief SRS-529/SRS-771/SRS-780/SRS-798/SRS-799: reads resolve defaults strictly in memory and reject invalid/non-object JSON.
        @satisfies SRS-529, SRS-771, SRS-780, SRS-798, SRS-799
        """
        self.assertFalse(self.project_config_path.exists())
        self.assertFalse(self.config_path.exists())
        with patch.object(
            config_cli, "write_config", side_effect=AssertionError("unexpected read write")
        ):
            code, out, err = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Python:enabled"]
            )
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out), "enable")
            code_p, _, err_p = self.run_cli(self.prj_argv + ["--print"])
            self.assertEqual(code_p, 0, err_p)
            code_i, _, err_i = self.run_cli(self.prj_argv + ["--info"])
            self.assertEqual(code_i, 0, err_i)
        self.assertFalse(self.project_config_path.exists())
        self.assertFalse(self.config_path.exists())

        raw_global = self.write_payload({})
        with patch.object(
            config_cli, "write_config", side_effect=AssertionError("unexpected read write")
        ):
            code, out, err = self.run_cli(["--get", "Configuration:providers"])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), [])
        self.assertEqual(self.config_path.read_bytes(), raw_global)

        for bad_bytes in (b'{"docs-dir": "x"}\n', b"[]\n", b'"str"\n', b"123\n", b"{bad\n"):
            self.project_config_path.write_bytes(bad_bytes)
            code, out, err = self.run_cli(
                self.prj_argv + ["--get", "Configuration:static-check:Python:enabled"]
            )
            self.assertEqual(code, 1, bad_bytes)
            self.assertEqual(out, "", bad_bytes)
            self.assertTrue(err.strip(), bad_bytes)
            self.assertEqual(self.project_config_path.read_bytes(), bad_bytes)

        self.project_config_path.unlink()
        for bad_global in (b"[]\n", b'"str"\n', b"123\n", b"{bad\n"):
            self.config_path.write_bytes(bad_global)
            code, out, err = self.run_cli(["--get", "Configuration:providers"])
            self.assertEqual(code, 1, bad_global)
            self.assertEqual(out, "", bad_global)
            self.assertTrue(err.strip(), bad_global)
            self.assertEqual(self.config_path.read_bytes(), bad_global)

    def test_level0_has_missing_defaults_and_sync_missing_defaults(self) -> None:
        """!
        @brief Level 0 (SRS-593..SRS-596/SRS-770): atomic missing-default detection and explicit sync.
        @satisfies SRS-593, SRS-594, SRS-595, SRS-596, SRS-770
        """
        full_project = config_cli.default_config(PROJECT_CONFIG_KEYS)
        self.assertFalse(
            config_cli._has_missing_defaults(full_project, PROJECT_CONFIG_KEYS)
        )
        self.assertTrue(
            config_cli._has_missing_defaults({}, PROJECT_CONFIG_KEYS)
        )
        partial_sc = copy.deepcopy(full_project)
        del partial_sc["static-check"]["Zig"]
        self.assertTrue(
            config_cli._has_missing_defaults(partial_sc, PROJECT_CONFIG_KEYS)
        )
        partial_lang = copy.deepcopy(full_project)
        del partial_lang["static-check"]["Python"]["checkers"]
        self.assertTrue(
            config_cli._has_missing_defaults(partial_lang, PROJECT_CONFIG_KEYS)
        )
        self.assertTrue(config_cli._has_missing_defaults({}, GLOBAL_CONFIG_KEYS))
        self.assertTrue(
            config_cli._has_missing_defaults({"providers": []}, GLOBAL_CONFIG_KEYS)
        )
        self.assertFalse(
            config_cli._has_missing_defaults(
                {"providers": [], "auto-install": True}, GLOBAL_CONFIG_KEYS
            )
        )

        self.write_project_payload({"custom": "keep"})
        effective = config_cli.sync_missing_defaults(
            self.project_config_path, PROJECT_CONFIG_KEYS, preserve_unknown=True
        )
        self.assertIn("static-check", effective)
        stored = self.read_project_config()
        self.assertEqual(stored["custom"], "keep")
        self.assertEqual(
            stored["static-check"], config_cli.default_static_check_map()
        )
        before_bytes = self.project_config_path.read_bytes()
        with patch.object(
            config_cli, "write_config", side_effect=AssertionError("unexpected rewrite")
        ):
            config_cli.sync_missing_defaults(
                self.project_config_path, PROJECT_CONFIG_KEYS, preserve_unknown=True
            )
        self.assertEqual(self.project_config_path.read_bytes(), before_bytes)

    def test_project_scoped_read_resolves_prj_base_or_defaults(self) -> None:
        """! @brief SRS-775/SRS-780: project-scoped reads use --prj-base or schema defaults. """
        self.write_project_payload(
            {"static-check": {"Python": {"enabled": "disable", "checkers": []}}}
        )
        code, out, err = self.run_cli(["--get", "Configuration:static-check:Python:enabled"])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), "enable")
        code, out, err = self.run_cli(
            self.prj_argv + ["--get", "Configuration:static-check:Python:enabled"]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), "disable")
        code, out, err = self.run_cli(
            self.prj_argv + ["--print", "Configuration:static-check"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("static-check", out)

    def test_project_scoped_examples_carry_prj_base(self) -> None:
        """! @brief SRS-779: project-scoped write examples carry `--prj-base <path>`. """
        code, out, err = self.run_cli(["--info", "Configuration:static-check"])
        self.assertEqual(code, 0, err)
        self.assertIn("--prj-base <path>", out)
        code, out, err = self.run_cli(["--info", "Configuration:auto-install"])
        self.assertEqual(code, 0, err)
        self.assertIn("Set cmd : --set Configuration:auto-install false", out)
        self.assertNotIn("--prj-base <path>", out)

    def test_print_raw_and_write_config_ignore_prj_base(self) -> None:
        """! @brief SRS-778: --print-raw and --write-config address only the user-global file. """
        self.write_project_payload({"custom": "keep"})
        self.write_payload({"providers": ["pi"]})
        code, out, err = self.run_cli(self.prj_argv + ["--print-raw"])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), {"providers": ["pi"]})
        code, _, _ = self.run_cli(self.prj_argv + ["--write-config"])
        self.assertEqual(code, 0)
        self.assertEqual(sorted(self.read_config()), sorted(GLOBAL_CONFIG_KEYS))
        self.assertEqual(self.read_project_config(), {"custom": "keep"})
        self.assertEqual(
            (GLOBAL_CONFIG_KEYS, PROJECT_CONFIG_KEYS),
            (
                ("providers", "auto-install"),
                (
                    "static-check",
                    "master",
                    "develop",
                    "work",
                    "ver_rules",
                    "build_script",
                    "pre_release_check",
                ),
            ),
        )

    def test_release_project_config_keys_validation_and_info(self) -> None:
        """! @brief SRS-769/SRS-774/SRS-838/SRS-839/SRS-840: validate release keys in .usereq.conf and CLI schema.
        @satisfies SRS-769, SRS-770, SRS-772, SRS-774, SRS-780, SRS-838, SRS-839, SRS-840
        """
        # Default values resolve in memory without mutating disk
        code, out, err = self.run_cli(["--get", "Configuration:master"])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), "master")
        self.assertFalse(self.project_config_path.exists())

        code, out, err = self.run_cli(["--info", "Configuration:ver_rules"])
        self.assertEqual(code, 0, err)
        self.assertIn('"pattern": "VERSION"', out)
        self.assertIn("--prj-base <path>", out)
        self.assertNotIn('"module": "Command"', out)

        # Writes require --prj-base
        code, _, err = self.run_cli(["--set", "Configuration:master", "main"])
        self.assertNotEqual(code, 0)
        self.assertIn("--prj-base", err)

        # Valid writes persist all 7 canonical project keys and strip script commands
        code, _, err = self.run_cli(
            self.prj_argv + ["--set", "Configuration:master", "main"]
        )
        self.assertEqual(code, 0, err)
        code, _, err = self.run_cli(
            self.prj_argv + ["--set", "Configuration:build_script", "  scripts/build.sh  "]
        )
        self.assertEqual(code, 0, err)
        code, _, err = self.run_cli(
            self.prj_argv
            + [
                "--set",
                "Configuration:ver_rules:+",
                '{"pattern": "!tests/**"}',
            ]
        )
        self.assertEqual(code, 0, err)
        stored = self.read_project_config()
        self.assertEqual(list(stored.keys()), list(PROJECT_CONFIG_KEYS))
        self.assertEqual(stored["master"], "main")
        self.assertEqual(stored["build_script"], "scripts/build.sh")
        self.assertEqual(stored["pre_release_check"], "")
        self.assertEqual(stored["ver_rules"][-1], {"pattern": "!tests/**"})

        # Fail-closed validation on invalid ver_rules and empty branch names
        for bad_args in (
            ["--set", "Configuration:master", "   "],
            ["--set", "Configuration:ver_rules:+", '{"pattern": "VERSION"}'],
            ["--set", "Configuration:ver_rules:+", '{"pattern": "VERSION", "regex": "["}'],
            ["--set", "Configuration:ver_rules:+", '{"pattern": "VERSION", "regex": "(\\\\d+)", "extra": 1}'],
        ):
            code, _, _ = self.run_cli(self.prj_argv + bad_args)
            self.assertNotEqual(code, 0, f"Expected failure for {bad_args}")


if __name__ == "__main__":
    unittest.main()
