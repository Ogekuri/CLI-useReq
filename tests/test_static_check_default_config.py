"""!
@file test_static_check_default_config.py
@brief Unit tests for the packaged default static-check configuration resource.
@details Verifies the `static-check-default-config.json` distribution contract (SRS-728),
  the bootstrap-load exclusivity of `usereq.config_schema.DEFAULT_STATIC_CHECK` (SRS-729),
  the fail-fast English bootstrap errors of `load_default_static_check_config` (SRS-730),
  and the `pyproject.toml` package-data enumeration of the resource (SRS-272). All error
  paths run against isolated `tmp_path` fixture files; the happy path reads the packaged
  resource, which is itself the behavioral contract under test.
@author useReq
@version 0.76.5
"""

from __future__ import annotations

import json
import tomllib
import unittest
from pathlib import Path
from typing import Any

from usereq import config_schema as _config_schema
from usereq.config_schema import (
    DEFAULT_STATIC_CHECK,
    DEFAULT_STATIC_CHECK_CONFIG_FILENAME,
    STATIC_CHECK_LANGUAGES,
    load_default_static_check_config,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
"""!
@brief Absolute repository root used to resolve `pyproject.toml`.
@details Derived from this test file location; never mutates repository content.
"""

PACKAGED_RESOURCE_PATH = (
    Path(_config_schema.__file__).resolve().parent
    / "resources"
    / DEFAULT_STATIC_CHECK_CONFIG_FILENAME
)
"""!
@brief Absolute path of the packaged `static-check-default-config.json` resource.
@details Resolved lexically beside `usereq.config_schema`; read-only input of the
  bootstrap-load happy-path test (SRS-728).
"""


class TestLoadDefaultStaticCheckConfig(unittest.TestCase):
    """!
    @brief Level 0 test suite for `load_default_static_check_config`.
    @details UUT: `usereq.config_schema.load_default_static_check_config`; call graph:
      leaf unit reading one JSON file. External dependency isolated through `tmp_path`
      fixture files for every error scenario (SRS-730).
    """

    def _write_payload(self, directory: Path, raw: str) -> Path:
        """!
        @brief Write one raw payload as the fixture resource file inside a temp directory.
        @param directory {Path} Empty per-test temporary directory.
        @param raw {str} Raw file content to persist as the fake resource.
        @return {Path} Path of the written fixture file.
        """
        fixture = directory / DEFAULT_STATIC_CHECK_CONFIG_FILENAME
        fixture.write_text(raw, encoding="utf-8")
        return fixture

    def test_valid_object_payload_resolves_entry_map(self) -> None:
        """!
        @brief SRS-729: a structurally valid payload resolves to its entry mapping.
        @details arrange: temp JSON object keyed by a canonical language with one entry
          object; act: `load_default_static_check_config(fixture)`; expected_output: the
          returned mapping deep-equals the parsed payload.
        """
        import tempfile

        payload: dict[str, list[dict[str, Any]]] = {
            "Python": [{"module": "Command", "cmd": "ruff", "params": ["check"]}]
        }
        with tempfile.TemporaryDirectory() as tmp:
            fixture = self._write_payload(Path(tmp), json.dumps(payload))
            result = load_default_static_check_config(fixture)
        self.assertEqual(result, payload)

    def test_missing_file_raises_english_error(self) -> None:
        """!
        @brief SRS-730: a missing resource file fails the bootstrap with an English error.
        @details arrange: non-existent path inside a temp directory; act: loader call;
          expected_exception: `RuntimeError` whose message starts with `Error:`.
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "absent" / DEFAULT_STATIC_CHECK_CONFIG_FILENAME
            with self.assertRaises(RuntimeError) as ctx:
                load_default_static_check_config(missing)
        self.assertTrue(str(ctx.exception).startswith("Error:"), str(ctx.exception))

    def test_invalid_json_raises_english_error(self) -> None:
        """!
        @brief SRS-730: invalid JSON fails the bootstrap with an English error.
        @details arrange: temp resource holding truncated JSON; act: loader call;
          expected_exception: `RuntimeError` whose message starts with `Error:`.
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            fixture = self._write_payload(Path(tmp), '{"Python": [')
            with self.assertRaises(RuntimeError) as ctx:
                load_default_static_check_config(fixture)
        self.assertTrue(str(ctx.exception).startswith("Error:"), str(ctx.exception))

    def test_non_object_payload_raises_english_error(self) -> None:
        """!
        @brief SRS-730: a non-object top-level payload fails the bootstrap.
        @details arrange: temp resource holding a JSON array; act: loader call;
          expected_exception: `TypeError` whose message starts with `Error:`.
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            fixture = self._write_payload(Path(tmp), '["Python"]')
            with self.assertRaises(TypeError) as ctx:
                load_default_static_check_config(fixture)
        self.assertTrue(str(ctx.exception).startswith("Error:"), str(ctx.exception))

    def test_invalid_language_key_or_value_raises_english_error(self) -> None:
        """!
        @brief SRS-730: non-canonical keys and invalid per-language values fail the bootstrap.
        @details arrange: temp resources covering an unknown language key, an empty entry
          array, a non-array value, and a non-object entry item; act: loader call per case;
          expected_exception: `RuntimeError` whose message starts with `Error:` in every
          case.
        """
        import tempfile

        invalid_payloads = [
            {"Klingon": [{"module": "Command", "cmd": "x"}]},
            {"Python": []},
            {"Python": {"module": "Command"}},
            {"Python": ["not-an-entry"]},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with tempfile.TemporaryDirectory() as tmp:
                    fixture = self._write_payload(Path(tmp), json.dumps(payload))
                    with self.assertRaises(RuntimeError) as ctx:
                        load_default_static_check_config(fixture)
                self.assertTrue(str(ctx.exception).startswith("Error:"), str(ctx.exception))


class TestPackagedDefaultConfigResource(unittest.TestCase):
    """!
    @brief Level 1 test suite for the packaged resource and the bootstrap-loaded constant.
    @details UUT: `usereq.config_schema.DEFAULT_STATIC_CHECK` (bootstrap product of the
      Level 0 loader) and the packaged `static-check-default-config.json` file; call graph:
      module import -> `load_default_static_check_config`. External dependency: the real
      packaged resource file, which is the behavioral contract under test (SRS-728,
      SRS-729, SRS-731).
    """

    def test_packaged_resource_file_exists(self) -> None:
        """!
        @brief SRS-728: the default static-check configuration resource exists.
        @details arrange: lexical package resources path; act: existence probe;
          expected_output: `static-check-default-config.json` is an existing regular file.
        """
        self.assertTrue(PACKAGED_RESOURCE_PATH.is_file(), str(PACKAGED_RESOURCE_PATH))

    def test_bootstrap_default_map_equals_packaged_payload(self) -> None:
        """!
        @brief SRS-729/SRS-731: `DEFAULT_STATIC_CHECK` deep-equals the packaged JSON payload.
        @details arrange: packaged resource bytes and the imported bootstrap constant; act:
          JSON parse of the resource; expected_output: mapping equality with
          `DEFAULT_STATIC_CHECK` (bootstrap loaded exactly the distributed file, SRS-729).
        """
        payload = json.loads(PACKAGED_RESOURCE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(DEFAULT_STATIC_CHECK, payload)

    def test_default_map_covers_every_canonical_language(self) -> None:
        """!
        @brief SRS-729: the bootstrap-loaded map keys cover all canonical languages.
        @details arrange: imported `DEFAULT_STATIC_CHECK` and `STATIC_CHECK_LANGUAGES`; act:
          key-set comparison; expected_output: exact set equality with the 20 canonical
          language names (SRS-249), preserving SRS-692 default-entry coverage.
        """
        self.assertEqual(set(DEFAULT_STATIC_CHECK), set(STATIC_CHECK_LANGUAGES))

    def test_tsc_default_entry_declares_config_file_scan(self) -> None:
        """!
        @brief SRS-732/SRS-733: the default TypeScript `tsc` entry declares the config-file scan fields.
        @details arrange: imported `DEFAULT_STATIC_CHECK`; act: `TypeScript` entry lookup
          by `cmd == "tsc"`; expected_output: `config-file == "tsconfig.json"`,
          `config-args == ["-p", "tsconfig.json"]`, and `file-args == ["--ignoreConfig",
          "--types", "node", "--module", "nodenext", "--moduleResolution", "nodenext",
          "--target", "es2022", "--skipLibCheck"]`.
        """
        tsc_entries = [
            entry
            for entry in DEFAULT_STATIC_CHECK["TypeScript"]
            if entry.get("cmd") == "tsc"
        ]
        self.assertEqual(len(tsc_entries), 1)
        entry = tsc_entries[0]
        self.assertEqual(entry["config-file"], "tsconfig.json")
        self.assertEqual(entry["config-args"], ["-p", "tsconfig.json"])
        self.assertEqual(
            entry["file-args"],
            [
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
        )

    def test_pyproject_package_data_enumerates_default_config_resource(self) -> None:
        """!
        @brief SRS-272: package-data enumerates `static-check-default-config.json`.
        @details arrange: parsed repository `pyproject.toml`; act: pattern-list inspection;
          expected_output: `[tool.setuptools.package-data].usereq` declares
          `resources/static-check-default-config.json` so the file ships per SRS-274.
        """
        pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        patterns = pyproject["tool"]["setuptools"]["package-data"]["usereq"]
        self.assertIn("resources/static-check-default-config.json", patterns)


if __name__ == "__main__":
    unittest.main()
