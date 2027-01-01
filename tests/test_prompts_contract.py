"""!
@file test_prompts_contract.py
@brief Offline standard-library contract tests for all 18 bundled source prompts.
@details Validates regular-file inventory under `src/usereq/resources/prompts/`,
  Doxygen exclusion, YAML frontmatter, Protocol "1" declaration, uniform version
  parity with `prompts-version.txt` and `.usereq.conf` `ver_rules` patterns,
  2-token whitelist, single trailing `%%ARGS%%`, Mode B heading order, local
  `Guard:` rules, 17-row Routing Table and executive redirects, explicit-only
  `req-release` gating and non-worktree direct execution, linear shell safety,
  `USEREQ_NO_UPDATE_CHECK=1` prefixes, verification failure contracts, and
  ephemeral multi-provider synthetic rendering across all supported providers.
@satisfies PRM-009, PRM-026, PRM-028, PRM-034, PRM-036, PRM-037, PRM-042,
  PRM-044, PRM-045, PRM-046, PRM-062, PRM-066, PRM-068, PRM-073, PRM-079,
  PRM-085, PRM-086, PRM-093, PRM-094, PRM-098, PRM-104, PRM-107, PRM-111,
  PRM-124, PRM-128, PRM-129, PRM-138, PRM-148, PRM-159, PRM-165, PRM-166,
  PRM-167, PRM-168, PRM-169, PRM-170, PRM-215, PRM-255, PRM-282, PRM-324,
  PRM-399, PRM-400, PRM-401, PRM-403, PRM-404, PRM-410, PRM-413, PRM-414,
  PRM-415, PRM-416, PRM-417, PRM-418, PRM-419, PRM-420, PRM-421, SRS-364, SRS-819
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
PROMPTS_DIR: Path = REPO_ROOT / "src" / "usereq" / "resources" / "prompts"
PROMPTS_VERSION_PATH: Path = (
    REPO_ROOT / "src" / "usereq" / "resources" / "prompts-version.txt"
)
HDT_GUIDE_PATH: Path = (
    REPO_ROOT / "src" / "usereq" / "resources" / "templates" / "HDT_Test_Authoring_Guide.md"
)
USEREQ_CONF_PATH: Path = REPO_ROOT / ".usereq.conf"


def _load_project_ver_rules() -> list[dict[str, str]]:
    """!
    @brief Load canonical `ver_rules` list from repository `.usereq.conf`.
    @return {list[dict[str, str]]} List of `{"pattern": ..., "regex": ...}` rules.
    @satisfies PRM-413, PRM-414
    """
    payload = json.loads(USEREQ_CONF_PATH.read_text(encoding="utf-8"))
    rules = payload.get("ver_rules")
    if not isinstance(rules, list):
        raise TypeError(".usereq.conf must define a list-valued ver_rules key")
    return [
        {"pattern": str(item["pattern"]), "regex": str(item["regex"])}
        for item in rules
    ]

try:
    from usereq.config_schema import VALID_PROVIDER_NAMES as _IMPORTED_PROVIDERS
    from usereq.srs_tools import load_prompts_version as _imported_load_prompts_version

    PROVIDERS: tuple[str, ...] = tuple(sorted(_IMPORTED_PROVIDERS))

    def _load_prompts_version(prompts_version_file: Path | None = None) -> str:
        """!
        @brief Load normalized bundled prompts version via `usereq.srs_tools`.
        @param prompts_version_file {Path | None} Optional version marker file path.
        @return {str} Normalized version string.
        @satisfies SRS-819, PRM-168
        """
        return _imported_load_prompts_version(prompts_version_file)
except ImportError:  # pragma: no cover - stdlib-only unittest fallback
    PROVIDERS = (
        "antigravity",
        "claude",
        "codex",
        "copilot",
        "mistral-vibe",
        "openclaw",
        "opencode",
        "pi",
    )

    def _load_prompts_version(prompts_version_file: Path | None = None) -> str:
        """!
        @brief Stdlib fallback loader for normalized `prompts-version.txt`.
        @param prompts_version_file {Path | None} Optional version marker file path.
        @return {str} Normalized version string.
        @satisfies SRS-819, PRM-168
        """
        target = (
            prompts_version_file
            if prompts_version_file is not None
            else PROMPTS_VERSION_PATH
        )
        raw = target.read_text(encoding="utf-8").strip()
        if raw and raw[0] in {"v", "V"} and len(raw) > 1:
            raw = raw[1:].strip()
        return raw or "unknown"


CANONICAL_PROMPTS: tuple[str, ...] = (
    "analyze.md",
    "change.md",
    "check.md",
    "cover.md",
    "create.md",
    "fix.md",
    "flowchart.md",
    "implement.md",
    "new.md",
    "orchestrate.md",
    "readme.md",
    "recreate.md",
    "refactor.md",
    "references.md",
    "release.md",
    "renumber.md",
    "workflow.md",
    "write.md",
)

EXECUTIVE_PROMPTS: tuple[str, ...] = tuple(
    name for name in CANONICAL_PROMPTS if name != "orchestrate.md"
)

CODE_MUTATING_PROMPTS: tuple[str, ...] = (
    "change.md",
    "cover.md",
    "fix.md",
    "implement.md",
    "new.md",
    "refactor.md",
)

GATED_MUTATING_PROMPTS: tuple[str, ...] = (
    "change.md",
    "fix.md",
    "new.md",
    "refactor.md",
)

ALL_MUTATING_PROMPTS: tuple[str, ...] = tuple(
    name
    for name in EXECUTIVE_PROMPTS
    if name not in {"analyze.md", "check.md", "release.md"}
)

ALLOWED_INSTALL_TOKENS: frozenset[str] = frozenset(
    {
        "%%ARGS%%",
        "%%TEMPLATE_PATH%%",
    }
)

_FRONTMATTER_RE = re.compile(r"^\s*---\r?\n(.*?)\r?\n---\r?\n(.*)$", re.DOTALL)
_INSTALL_TOKEN_RE = re.compile(r"%%[^%\s]+%%")
_LEFTOVER_TOKEN_RE = re.compile(r"%%[^%\r\n]*%%")
_RUNTIME_PLACEHOLDER_RE = re.compile(r"\{\{[^{}\r\n]+\}\}")
_H2_RE = re.compile(r"^## .+$", re.MULTILINE)
_ROUTING_ROW_RE = re.compile(r"^\|\s*([^|\s]+)\s*\|\s*`(req-[a-z0-9-]+)`\s*\|")
_DOXYGEN_BLOCK_RE = re.compile(
    r"(?m)(?:^\s*(?:/\*\*|///\s*@|\"\"\"!)|<!--[^>]*@(?:satisfies|brief|file)\b)"
)
_DOXYGEN_SATISFIES_ID_RE = re.compile(r"@satisfies\s+[A-Z]{2,6}-\d{3}\b")
_JAMMED_PLUS_RE = re.compile(
    r"`[^`\n]*(?:cli-usereq|git )[^`\n]*`\s*\+\s*`[^`\n]*(?:cli-usereq|git )"
)
_CONCEPTUAL_CLI_REFS: frozenset[str] = frozenset(
    {
        "cli-usereq",
        "~/.config/cli-usereq",
        "cli-usereq references",
        "cli-usereq srs-renumber",
        "cli-usereq context --json",
    }
)


def _unquote_yaml_scalar(raw_value: str) -> tuple[str, bool]:
    """!
    @brief Decode a single-line YAML scalar value using stdlib only.
    @param raw_value {str} Raw scalar substring after `:`.
    @return {tuple[str, bool]} Decoded string value and whether it was quoted.
    @throws {ValueError} When a quoted scalar is malformed.
    @satisfies PRM-036, PRM-165, PRM-168
    """
    value = raw_value.strip()
    if not value:
        return "", False
    if value.startswith('"'):
        if len(value) < 2 or not value.endswith('"'):
            raise ValueError(f"Unterminated double-quoted YAML scalar: {value!r}")
        decoded = json.loads(value)
        if not isinstance(decoded, str):
            raise ValueError(f"Expected string scalar, got {type(decoded).__name__}")
        return decoded, True
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise ValueError(f"Unterminated single-quoted YAML scalar: {value!r}")
        return value[1:-1].replace("''", "'"), True
    return value, False


def _parse_frontmatter(text: str) -> tuple[dict[str, object], str, str]:
    """!
    @brief Parse leading YAML frontmatter into a typed dictionary without PyYAML.
    @details Supports top-level scalar fields and one-level nested mappings such as
      `metadata:`. Rejects duplicate keys, tab indentation, or malformed scalars.
    @param text {str} Full Markdown prompt text.
    @return {tuple[dict[str, object], str, str]} Parsed mapping, raw frontmatter
      text, and Markdown body text.
    @throws {ValueError} When leading YAML frontmatter is absent or invalid.
    @satisfies PRM-036, PRM-062, PRM-165, PRM-168
    """
    match = _FRONTMATTER_RE.match(text)
    if match is None:
        raise ValueError("Missing leading YAML frontmatter delimited by '---'.")
    fm_text, body = match.group(1), match.group(2)
    data: dict[str, object] = {}
    current_map: dict[str, str] | None = None
    current_map_key: str | None = None

    for line_no, line in enumerate(fm_text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in line:
            raise ValueError(f"Tab character forbidden in frontmatter line {line_no}.")
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            if ":" not in line:
                raise ValueError(f"Invalid frontmatter entry on line {line_no}.")
            key, raw_val = line.split(":", 1)
            key = key.strip()
            if not key or key in data:
                raise ValueError(f"Empty or duplicate top-level key {key!r}.")
            if raw_val.strip() == "":
                nested: dict[str, str] = {}
                data[key] = nested
                current_map = nested
                current_map_key = key
            else:
                decoded, _ = _unquote_yaml_scalar(raw_val)
                data[key] = decoded
                current_map = None
                current_map_key = None
        else:
            if current_map is None or current_map_key is None:
                raise ValueError(f"Unexpected indentation on line {line_no}.")
            if ":" not in line:
                raise ValueError(f"Invalid nested entry on line {line_no}.")
            sub_key, raw_sub_val = line.strip().split(":", 1)
            sub_key = sub_key.strip()
            if not sub_key or sub_key in current_map:
                raise ValueError(
                    f"Empty or duplicate nested key {sub_key!r} under "
                    f"{current_map_key!r}."
                )
            decoded_sub, was_quoted = _unquote_yaml_scalar(raw_sub_val)
            if sub_key == "usereq-protocol" and not was_quoted:
                raise ValueError(
                    "metadata.usereq-protocol MUST be a YAML quoted string."
                )
            current_map[sub_key] = decoded_sub

    return data, fm_text, body


def _strip_fenced_and_inline_code(text: str) -> str:
    """!
    @brief Remove Markdown fenced blocks and inline backtick code spans.
    @param text {str} Raw Markdown text.
    @return {str} Unfenced prose text without code spans.
    @satisfies PRM-167
    """
    unfenced_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        stripped = line.lstrip()
        if not in_fence:
            fence_match = re.match(r"^(`{3,}|~{3,})", stripped)
            if fence_match is not None:
                in_fence = True
                fence_char = fence_match.group(1)[0]
                fence_len = len(fence_match.group(1))
                continue
            unfenced_lines.append(re.sub(r"(?<!\\)`[^`\n]+(?<!\\)`", "", line))
        elif (
            stripped.startswith(fence_char * fence_len)
            and set(stripped.strip()) == {fence_char}
        ):
            in_fence = False

    return "\n".join(unfenced_lines)


def _extract_inline_code_spans(text: str) -> list[str]:
    """!
    @brief Extract inline Markdown code spans while honoring escaped backticks.
    @param text {str} Raw Markdown text.
    @return {list[str]} List of inline code span contents.
    @satisfies PRM-170
    """
    spans: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        stripped = line.lstrip()
        if not in_fence:
            fence_match = re.match(r"^(`{3,}|~{3,})", stripped)
            if fence_match is not None:
                in_fence = True
                fence_char = fence_match.group(1)[0]
                fence_len = len(fence_match.group(1))
                continue
            idx = 0
            length = len(line)
            while idx < length:
                if line[idx] == "\\" and idx + 1 < length:
                    idx += 2
                    continue
                if line[idx] == "`":
                    end = idx + 1
                    while end < length:
                        if line[end] == "\\" and end + 1 < length:
                            end += 2
                            continue
                        if line[end] == "`":
                            break
                        end += 1
                    if end < length and line[end] == "`":
                        spans.append(line[idx + 1 : end])
                        idx = end + 1
                        continue
                idx += 1
        elif (
            stripped.startswith(fence_char * fence_len)
            and set(stripped.strip()) == {fence_char}
        ):
            in_fence = False

    return spans


def _extract_frontmatter_block(fm_text: str, key: str) -> str:
    """!
    @brief Extract one top-level frontmatter key and its indented block verbatim.
    @param fm_text {str} Frontmatter text without `---` delimiters.
    @param key {str} Top-level YAML key name.
    @return {str} Extracted entry block or empty string.
    @satisfies PRM-169
    """
    lines = fm_text.splitlines()
    pattern = re.compile(rf"^{re.escape(key)}\s*:")
    for idx, line in enumerate(lines):
        if not pattern.match(line):
            continue
        block = [line]
        for nested in lines[idx + 1 :]:
            if nested.strip() and not nested[0].isspace():
                break
            block.append(nested)
        while block and not block[-1].strip():
            block.pop()
        return "\n".join(block)
    return ""


def _synthetic_render_skill(
    prompt_stem: str,
    raw_content: str,
    *,
    template_path: str,
    args_replacement: str,
) -> str:
    """!
    @brief Synthetically render one source prompt into an installed `SKILL.md`.
    @param prompt_stem {str} Prompt filename stem.
    @param raw_content {str} Raw UTF-8 prompt file content.
    @param template_path {str} Synthetic template path string.
    @param args_replacement {str} Replacement value for `%%ARGS%%`.
    @return {str} Rendered `SKILL.md` document.
    @satisfies PRM-026, PRM-094, PRM-169
    """
    parsed, fm_text, body = _parse_frontmatter(raw_content)
    desc_raw = parsed.get("description")
    desc_text = " ".join(str(desc_raw or "").split())
    desc_escaped = desc_text.replace("\\", "\\\\").replace('"', '\\"')

    rendered_body = body.replace("%%TEMPLATE_PATH%%", template_path).replace(
        "%%ARGS%%", args_replacement
    )
    if not rendered_body.endswith("\n"):
        rendered_body += "\n"

    fm_lines = [
        "---",
        f"name: req-{prompt_stem}",
        f'description: "{desc_escaped}"',
    ]
    for key in ("version", "compatibility", "metadata"):
        block = _extract_frontmatter_block(fm_text, key)
        if block:
            fm_lines.extend(block.splitlines())
    fm_lines.append("---")
    return "\n".join(fm_lines) + "\n\n" + rendered_body


class TestPromptsContract(unittest.TestCase):
    """!
    @brief Deterministic contract suite for the 17 prompts under `src/usereq/resources/prompts/`.
    @satisfies PRM-026, PRM-036, PRM-062, PRM-085, PRM-086, PRM-093, PRM-094,
      PRM-104, PRM-111, PRM-128, PRM-165, PRM-167, PRM-168, PRM-169, PRM-170,
      PRM-413, PRM-414, SRS-364, SRS-819
    """

    def test_inventory_regular_non_symlink_and_no_doxygen_tags(self) -> None:
        """!
        @brief Verify exact 18 non-symlink regular prompt files with zero Doxygen tags.
        @satisfies PRM-167, PRM-168, PRM-421
        """
        self.assertTrue(PROMPTS_DIR.is_dir())
        self.assertFalse(PROMPTS_DIR.is_symlink())
        present = sorted(p.name for p in PROMPTS_DIR.iterdir())
        self.assertEqual(present, list(CANONICAL_PROMPTS))

        for name in CANONICAL_PROMPTS:
            path = PROMPTS_DIR / name
            self.assertFalse(path.is_symlink(), f"{name} must not be a symlink")
            self.assertTrue(path.is_file(), f"{name} must be a regular file")
            text = path.read_text(encoding="utf-8")
            cleaned = _strip_fenced_and_inline_code(text)
            self.assertIsNone(
                _DOXYGEN_BLOCK_RE.search(cleaned),
                f"{name} must not contain Doxygen comment blocks",
            )
            self.assertIsNone(
                _DOXYGEN_SATISFIES_ID_RE.search(cleaned),
                f"{name} must not contain Doxygen @satisfies REQ annotations",
            )

    def test_frontmatter_schema_protocol_and_usereq_conf_ver_rules(self) -> None:
        """!
        @brief Validate YAML frontmatter fields, Protocol "1", `prompts-version.txt`, and `.usereq.conf` `ver_rules`.
        @satisfies PRM-036, PRM-062, PRM-111, PRM-165, PRM-168, PRM-413, PRM-414, PRM-415, PRM-421, SRS-819
        """
        ver_rules = _load_project_ver_rules()
        rules_by_pattern: dict[str, list[dict[str, str]]] = {}
        for rule in ver_rules:
            rules_by_pattern.setdefault(rule["pattern"], []).append(rule)

        self.assertIn("README.md", rules_by_pattern)
        self.assertIn("src/usereq/resources/prompts/*.md", rules_by_pattern)
        self.assertGreaterEqual(
            len(rules_by_pattern["src/usereq/resources/prompts/*.md"]),
            2,
            ".usereq.conf ver_rules must cover both metadata.version and compatibility in prompts/*.md",
        )
        self.assertIn("src/usereq/resources/prompts-version.txt", rules_by_pattern)
        self.assertIn(
            "src/usereq/resources/templates/*.md",
            rules_by_pattern,
        )
        self.assertIn(
            "src/usereq/resources/guidelines/*.md",
            rules_by_pattern,
        )

        prompt_ver_regexes = [
            re.compile(rule["regex"])
            for rule in rules_by_pattern["src/usereq/resources/prompts/*.md"]
        ]
        marker_ver_regex = re.compile(
            rules_by_pattern["src/usereq/resources/prompts-version.txt"][0]["regex"]
        )
        tpl_ver_regex = re.compile(
            rules_by_pattern["src/usereq/resources/templates/*.md"][0]["regex"]
        )
        guide_ver_regex = re.compile(
            rules_by_pattern["src/usereq/resources/guidelines/*.md"][0]["regex"]
        )

        marker_raw = PROMPTS_VERSION_PATH.read_text(encoding="utf-8")
        marker_match = marker_ver_regex.search(marker_raw)
        self.assertIsNotNone(
            marker_match,
            "prompts-version.txt must match .usereq.conf ver_rules regex",
        )
        expected_prompts_version = _load_prompts_version(PROMPTS_VERSION_PATH)
        self.assertNotEqual(expected_prompts_version, "unknown")
        if marker_match is not None:
            self.assertEqual(marker_match.group(1), expected_prompts_version)

        for tpl_path in sorted(HDT_GUIDE_PATH.parent.glob("*.md")):
            tpl_match = tpl_ver_regex.search(tpl_path.read_text(encoding="utf-8"))
            self.assertIsNotNone(
                tpl_match,
                f"{tpl_path.name} must match .usereq.conf templates ver_rules regex",
            )
            if tpl_match is not None:
                self.assertEqual(tpl_match.group(1), expected_prompts_version)

        guidelines_dir = REPO_ROOT / "src" / "usereq" / "resources" / "guidelines"
        for guide_path in sorted(guidelines_dir.glob("*.md")):
            guide_match = guide_ver_regex.search(guide_path.read_text(encoding="utf-8"))
            self.assertIsNotNone(
                guide_match,
                f"{guide_path.name} must match .usereq.conf guidelines ver_rules regex",
            )
            if guide_match is not None:
                self.assertEqual(guide_match.group(1), expected_prompts_version)

        versions: set[str] = set()

        for name in CANONICAL_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            parsed, fm_text, _ = _parse_frontmatter(text)

            self.assertNotIn("usage", parsed, f"{name} must omit redundant usage key")
            desc = parsed.get("description")
            self.assertIsInstance(desc, str, f"{name} description must be string")
            desc_str = str(desc)
            self.assertTrue(desc_str.strip(), f"{name} description must be non-empty")
            self.assertLessEqual(
                len(desc_str), 1024, f"{name} description exceeds 1024 chars"
            )
            self.assertIn(
                ".usereq.conf",
                desc_str,
                f"{name} description must mention .usereq.conf",
            )

            compat = parsed.get("compatibility")
            self.assertEqual(
                compat,
                f"cli-usereq {expected_prompts_version}",
                f"{name} compatibility mismatch",
            )
            self.assertLessEqual(len(str(compat)), 500)

            fm_tokens = set(_INSTALL_TOKEN_RE.findall(fm_text))
            self.assertEqual(
                fm_tokens,
                set(),
                f"{name} frontmatter must contain zero install tokens: {fm_tokens}",
            )

            metadata = parsed.get("metadata")
            self.assertIsInstance(metadata, dict, f"{name} metadata must be a mapping")
            if isinstance(metadata, dict):
                version = metadata.get("version")
                self.assertIsInstance(version, str)
                versions.add(str(version))
                self.assertEqual(
                    metadata.get("usereq-protocol"),
                    "1",
                    f"{name} must declare metadata.usereq-protocol: \"1\"",
                )
                arg_hint = metadata.get("argument-hint")
                self.assertIsInstance(arg_hint, str)
                self.assertTrue(str(arg_hint).strip())

            for prompt_regex in prompt_ver_regexes:
                regex_match = prompt_regex.search(text)
                self.assertIsNotNone(
                    regex_match,
                    f"{name} must match .usereq.conf ver_rules regex {prompt_regex.pattern!r}",
                )
                if regex_match is not None and isinstance(metadata, dict):
                    self.assertEqual(regex_match.group(1), metadata.get("version"))

        self.assertEqual(
            len(versions), 1, f"All 18 prompts must share one version, got {versions}"
        )
        self.assertEqual(
            next(iter(versions)),
            expected_prompts_version,
            "All 18 prompt metadata.version values must match prompts-version.txt",
        )

    def test_catalog_version_matches_canonical_readme_version(self) -> None:
        """!
        @brief Regression check verifying prompts-version.txt, HDT guide, and all 18 prompts match README.md canonical version.
        @satisfies PRM-168, PRM-413, PRM-414, SRS-819
        """
        readme_rule = next(
            rule
            for rule in _load_project_ver_rules()
            if rule["pattern"] == "README.md"
        )
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        readme_match = re.search(readme_rule["regex"], readme_text)
        self.assertIsNotNone(
            readme_match,
            "README.md must declare the canonical project version matching ver_rules",
        )
        if readme_match is None:
            return
        canonical_version = readme_match.group(1)

        prompts_version = _load_prompts_version(PROMPTS_VERSION_PATH)
        self.assertEqual(
            prompts_version,
            canonical_version,
            f"prompts-version.txt ({prompts_version}) must match README.md ({canonical_version})",
        )

        for name in CANONICAL_PROMPTS:
            parsed, _, _ = _parse_frontmatter(
                (PROMPTS_DIR / name).read_text(encoding="utf-8")
            )
            self.assertEqual(
                parsed.get("compatibility"),
                f"cli-usereq {canonical_version}",
                f"{name} compatibility must match README.md ({canonical_version})",
            )
            metadata = parsed.get("metadata")
            self.assertIsInstance(metadata, dict, f"{name} metadata must be a mapping")
            if isinstance(metadata, dict):
                self.assertEqual(
                    metadata.get("version"),
                    canonical_version,
                    f"{name} metadata.version ({metadata.get('version')}) must match README.md ({canonical_version})",
                )

    def test_token_whitelist_and_single_trailing_args(self) -> None:
        """!
        @brief Enforce 2-token whitelist and single trailing `%%ARGS%%` anchor.
        @satisfies PRM-026, PRM-168, PRM-169
        """
        for name in CANONICAL_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            tokens = set(_INSTALL_TOKEN_RE.findall(text))
            self.assertTrue(
                tokens <= ALLOWED_INSTALL_TOKENS,
                f"{name} contains non-canonical tokens: "
                f"{tokens - ALLOWED_INSTALL_TOKENS}",
            )
            self.assertEqual(
                text.count("%%ARGS%%"),
                1,
                f"{name} must contain exactly one %%ARGS%%",
            )
            non_empty_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            self.assertGreaterEqual(len(non_empty_lines), 2)
            self.assertEqual(
                non_empty_lines[-2],
                '<h2 id="users-request">User\'s Request</h2>',
                f"{name} must place User's Request heading right before %%ARGS%%",
            )
            self.assertEqual(
                non_empty_lines[-1],
                "%%ARGS%%",
                f"{name} must end with %%ARGS%%",
            )

    def test_mode_b_headers_guards_and_orchestration_routing(self) -> None:
        """!
        @brief Verify Mode B heading order, `Guard:` lines, and 16-row Routing Table.
        @satisfies PRM-104, PRM-170
        """
        orch_text = (PROMPTS_DIR / "orchestrate.md").read_text(encoding="utf-8")
        routing_skills: list[str] = []
        for line in orch_text.splitlines():
            match = _ROUTING_ROW_RE.match(line.strip())
            if match is not None:
                routing_skills.append(match.group(2))

        expected_skills = sorted(f"req-{Path(n).stem}" for n in EXECUTIVE_PROMPTS)
        self.assertEqual(len(routing_skills), 17)
        self.assertEqual(sorted(routing_skills), expected_skills)
        self.assertNotIn("req-orchestrate", routing_skills)

        for name in EXECUTIVE_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            headings = _H2_RE.findall(text)
            if name == "flowchart.md":
                expected_h2 = [
                    "## Activation Gate & Pre-Flight",
                    "## Role Invariants & Policies",
                    "## Domain-Neutral Mermaid Output Contract",
                    "## Steps",
                ]
            else:
                expected_h2 = [
                    "## Activation Gate & Pre-Flight",
                    "## Role Invariants & Policies",
                    "## Steps",
                ]
            self.assertEqual(headings, expected_h2, f"{name} H2 order mismatch")
            self.assertIn("Guard:", text, f"{name} must contain at least one Guard:")
            self.assertIn(
                "req-orchestrate",
                text,
                f"{name} must redirect direct calls to req-orchestrate",
            )
            self.assertIn(
                "ERROR: Executive skill requires orchestration!",
                text,
                f"{name} must preserve exact fallback orchestration error string",
            )

    def test_linear_shell_safety_and_update_check_prefixes(self) -> None:
        """!
        @brief Verify linear shell safety and `USEREQ_NO_UPDATE_CHECK=1` prefixes.
        @satisfies PRM-170
        """
        for name in CANONICAL_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            self.assertIsNone(
                _JAMMED_PLUS_RE.search(text),
                f"{name} must not jam CLI commands with `+`",
            )
            for span in _extract_inline_code_spans(text):
                if "cli-usereq" in span and span not in _CONCEPTUAL_CLI_REFS:
                    self.assertTrue(
                        span.startswith("USEREQ_NO_UPDATE_CHECK=1 cli-usereq"),
                        f"{name} runnable cli-usereq missing prefix: {span!r}",
                    )
                if any(
                    span.startswith(prefix)
                    for prefix in (
                        "USEREQ_NO_UPDATE_CHECK=1 ",
                        "cli-usereq ",
                        "git ",
                        "uv ",
                        "rg ",
                    )
                ):
                    for forbidden in (";", "$(", "&& echo"):
                        self.assertNotIn(
                            forbidden,
                            span,
                            f"{name} shell span contains {forbidden!r}: {span!r}",
                        )

    def test_code_mutating_verification_delta_and_status_error(self) -> None:
        """!
        @brief Verify Verification Delta, STATUS_ERROR, and git-wt-delete on mutators.
        @satisfies PRM-085, PRM-086, PRM-128, PRM-170
        """
        for name in CODE_MUTATING_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            self.assertIn(
                "## **Verification Delta**",
                text,
                f"{name} must require ## **Verification Delta**",
            )
            self.assertIn(
                "STATUS_ERROR",
                text,
                f"{name} must emit STATUS_ERROR on failure",
            )
            self.assertIn(
                "git-wt-delete",
                text,
                f"{name} must clean up worktree via git-wt-delete on failure",
            )

    def test_zero_dropped_validators_and_zero_unbounded_srs_lint_loops(self) -> None:
        """!
        @brief Reject dropped validator commands and unbounded `until exit 0` loops.
        @satisfies PRM-129, PRM-166, PRM-170
        """
        unbounded_re = re.compile(r"until\s+exit\s+`?0`?", re.IGNORECASE)
        for name in CANONICAL_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            for dropped in ("handoff-check", "verification-check"):
                self.assertNotIn(
                    dropped,
                    text,
                    f"{name} must not mention dropped command {dropped!r}",
                )
            self.assertIsNone(
                unbounded_re.search(text),
                f"{name} must use bounded srs-lint retries instead of 'until exit 0'",
            )

    def test_protocol_v1_gate_orchestration_and_readonly_contracts(self) -> None:
        """!
        @brief Verify Protocol v1 gate, content_hash receipts, handoff & read-only rules.
        @satisfies PRM-124, PRM-138, PRM-148, PRM-399, PRM-400, PRM-401, PRM-403,
          PRM-404, PRM-410
        """
        orch = (PROMPTS_DIR / "orchestrate.md").read_text(encoding="utf-8")
        for term in (
            "workflow_protocols",
            "cli_version",
            "prompts_version",
            "workflow-state --json",
            "content_hash",
            "5-point inline handoff validation checklist",
            "Out-of-Scope Recommendations",
            "Blocked Pending Work",
            "commit_owned_by_host",
            "merge_owned_by_host",
            "8-dispatch cap",
        ):
            self.assertIn(term, orch, f"orchestrate.md missing {term!r}")

        analyze = (PROMPTS_DIR / "analyze.md").read_text(encoding="utf-8")
        for term in (
            "workflow-state --json",
            "content_hash",
            "srs-diff --base <REF>",
            "--include-file <PATH>",
            "Out-of-Scope Recommendations",
            "Blocked Pending Work",
        ):
            self.assertIn(term, analyze, f"analyze.md missing {term!r}")

        check = (PROMPTS_DIR / "check.md").read_text(encoding="utf-8")
        for term in (
            "static-check --json",
            "INCOMPLETE",
            "EMPTY_SELECTION",
            "NO_SOURCE_CODE_DETECTED",
            "cardinality",
            "All requirements are already covered. No changes needed.",
            "Out-of-Scope Recommendations",
            "Blocked Pending Work",
        ):
            self.assertIn(term, check, f"check.md missing {term!r}")

    def test_code_mutating_five_state_verification_and_receipt_binding(self) -> None:
        """!
        @brief Verify 5-state static-check, hash guards, test runner rules & pre-gates.
        @satisfies PRM-037, PRM-085, PRM-107, PRM-138, PRM-148, PRM-159,
          PRM-215, PRM-255
        """
        for name in CODE_MUTATING_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            for term in (
                "static-check --changed --json",
                "static-check --json",
                "INCOMPLETE",
                "EMPTY_SELECTION",
                "NO_SOURCE_CODE_DETECTED",
                "cardinality/uniqueness",
                "workflow-state --json",
                "content_hash",
                "unlaunchable",
                "references --trace-index",
                "explicit `success`",
            ):
                self.assertIn(term, text, f"{name} missing {term!r}")

        for name in GATED_MUTATING_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            self.assertIn(
                "matches the completed `req-analyze` receipt",
                text,
                f"{name} must verify req-analyze receipt against content_hash",
            )

        for name in ("implement.md", "cover.md"):
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            self.assertIn("SRS_NO_ACTIVE_REQUIREMENTS", text)
            self.assertIn("{{TODO: ...}}", text)

        new_text = (PROMPTS_DIR / "new.md").read_text(encoding="utf-8")
        self.assertIn("pre-existing parent-attached tables", new_text)

    def test_all_mutating_prompts_worktree_lifecycle_and_srs_hardening(self) -> None:
        """!
        @brief Verify 5-flag lifecycle, git-wt-create --json, golden cleanup & SRS rules.
        @satisfies PRM-028, PRM-034, PRM-066, PRM-079, PRM-098, PRM-282, PRM-324
        """
        self.assertEqual(len(ALL_MUTATING_PROMPTS), 14)
        for name in ALL_MUTATING_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            for term in (
                "git-wt-create {{WORKTREE_NAME}} --json",
                "wt_git_base",
                "wt_prj_base",
                "created_worktree_here = true",
                "4 elementary pre-write consistency checks",
                "created_worktree_here == true` AND `cleanup_owned_by_host == false",
                "commit_owned_by_host",
                "merge_owned_by_host",
                "workflow-state --json",
                "No changes to commit.",
            ):
                self.assertIn(term, text, f"{name} missing lifecycle invariant {term!r}")

        recreate = (PROMPTS_DIR / "recreate.md").read_text(encoding="utf-8")
        self.assertIn("[UNIMPLEMENTED]", recreate)
        self.assertIn("without explicit", recreate)

        renumber = (PROMPTS_DIR / "renumber.md").read_text(encoding="utf-8")
        for term in (
            "SRS_NO_ACTIVE_REQUIREMENTS",
            "{{TODO: ...}}",
            "srs-renumber --update-code --preserve-prefixes --json",
            "srs-renumber --apply --update-code --preserve-prefixes --json",
            "--include-file <PATH>",
            "content_hash",
            "explicit `success`",
        ):
            self.assertIn(term, renumber, f"renumber.md missing {term!r}")

    def test_release_prompt_and_orchestrate_explicit_only_gate(self) -> None:
        """!
        @brief Verify `release.md` non-worktree direct execution and `orchestrate.md` explicit-only gate.
        @satisfies PRM-415, PRM-416, PRM-417, PRM-418, PRM-419, PRM-420, PRM-421
        """
        release_text = (PROMPTS_DIR / "release.md").read_text(encoding="utf-8")
        for term in (
            "{{ORIG_PRJ_BASE}}",
            "{{ORIG_GIT_BASE}}",
            "USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} ver",
            "USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} chver",
            "USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} release",
            "USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}} release --resume",
            "NEVER create a stateless worktree",
            ".usereq.conf",
            "~/.config/cli-usereq",
            "STATUS_ERROR",
            "pre_release_check",
            "build_script",
        ):
            self.assertIn(term, release_text, f"release.md missing {term!r}")
        self.assertNotIn("git-wt-create", release_text)

        orch_text = (PROMPTS_DIR / "orchestrate.md").read_text(encoding="utf-8")
        for term in (
            "`req-release`",
            "Explicit-request-only release hard rule",
            "ONLY when `[User's Request]` explicitly asks",
            "NEVER trigger `req-release` autonomously",
            "strictly last",
        ):
            self.assertIn(term, orch_text, f"orchestrate.md missing {term!r}")

    def test_ephemeral_all_provider_synthetic_rendering(self) -> None:
        """!
        @brief Render all 18 prompts across all supported providers in an ephemeral temp directory.
        @satisfies PRM-026, PRM-093, PRM-094, PRM-165, PRM-169, SRS-364
        """
        self.assertGreaterEqual(len(PROVIDERS), 8)
        self.assertIn("mistral-vibe", PROVIDERS)

        tricky_args = (
            "",
            "simple request with spaces",
            'quoted "arg" $(whoami); rm -rf / && echo pwned {{NOT_A_VAR}}',
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            for provider in PROVIDERS:
                for name in CANONICAL_PROMPTS:
                    stem = Path(name).stem
                    raw_text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
                    _, _, raw_body = _parse_frontmatter(raw_text)
                    src_placeholders = Counter(_RUNTIME_PLACEHOLDER_RE.findall(raw_text))
                    src_arg_count = raw_body.count("$ARGUMENTS")

                    rendered = _synthetic_render_skill(
                        stem,
                        raw_text,
                        template_path="/synthetic/templates dir",
                        args_replacement="$ARGUMENTS",
                    )
                    out_file = tmp_root / provider / f"req-{stem}" / "SKILL.md"
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file.write_text(rendered, encoding="utf-8")

                    saved_text = out_file.read_text(encoding="utf-8")
                    rendered_fm, _, rendered_body = _parse_frontmatter(saved_text)
                    self.assertEqual(rendered_fm.get("name"), f"req-{stem}")
                    metadata = rendered_fm.get("metadata")
                    self.assertIsInstance(metadata, dict)
                    if isinstance(metadata, dict):
                        self.assertEqual(metadata.get("usereq-protocol"), "1")
                    self.assertEqual(
                        _LEFTOVER_TOKEN_RE.findall(saved_text),
                        [],
                        f"Leftover token in {provider}/{name}",
                    )
                    self.assertEqual(
                        Counter(_RUNTIME_PLACEHOLDER_RE.findall(saved_text)),
                        src_placeholders,
                        f"Runtime placeholders drifted in {provider}/{name}",
                    )
                    self.assertEqual(
                        rendered_body.count("$ARGUMENTS"),
                        src_arg_count + 1,
                        f"$ARGUMENTS count drifted in {provider}/{name}",
                    )

            sample_raw = (PROMPTS_DIR / "analyze.md").read_text(encoding="utf-8")
            for arg_payload in tricky_args:
                rendered_payload = _synthetic_render_skill(
                    "analyze",
                    sample_raw,
                    template_path="/synthetic/templates",
                    args_replacement=arg_payload,
                )
                self.assertEqual(_LEFTOVER_TOKEN_RE.findall(rendered_payload), [])
                self.assertIn(arg_payload, rendered_payload)

    def test_hardcoded_single_src_layout_and_no_legacy_dir_tokens(self) -> None:
        """!
        @brief Enforce direct hardcoded `usereq/docs`, `src`, and `tests` layout with zero directory placeholders.
        @satisfies PRM-009, PRM-026, PRM-042, PRM-044, PRM-045, PRM-046, PRM-068, PRM-073
        """
        forbidden_tokens = (
            "src_dirs",
            "{{SRC_PATHS}}",
            "{{WT_SRC_PATHS}}",
            "{{DOC_PATH}}",
            "{{SRC_PATH}}",
            "{{TEST_PATH}}",
            "{{WT_DOC_PATH}}",
            "{{WT_SRC_PATH}}",
            "{{WT_TEST_PATH}}",
            "docs_dir",
            "src_dir",
            "tests_dir",
            "docs-dir",
            "tests-dir",
            "src-dir",
            "%%DOC_PATH%%",
            "%%SRC_PATHS%%",
            "%%TEST_PATH%%",
        )
        wt_docs_prompts = (
            "change.md",
            "cover.md",
            "create.md",
            "fix.md",
            "flowchart.md",
            "implement.md",
            "new.md",
            "recreate.md",
            "refactor.md",
            "references.md",
            "renumber.md",
            "workflow.md",
            "write.md",
        )
        wt_src_prompts = (
            "change.md",
            "cover.md",
            "create.md",
            "fix.md",
            "flowchart.md",
            "implement.md",
            "new.md",
            "readme.md",
            "recreate.md",
            "refactor.md",
            "workflow.md",
        )
        wt_tests_prompts = (
            "change.md",
            "cover.md",
            "fix.md",
            "implement.md",
            "new.md",
        )
        orig_src_prompts = (
            "analyze.md",
            "check.md",
        )
        src_rule_prompts = (
            "analyze.md",
            "change.md",
            "check.md",
            "cover.md",
            "create.md",
            "fix.md",
            "flowchart.md",
            "implement.md",
            "new.md",
            "orchestrate.md",
            "readme.md",
            "recreate.md",
            "refactor.md",
            "workflow.md",
            "write.md",
        )
        for name in CANONICAL_PROMPTS:
            text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
            for forbidden in forbidden_tokens:
                self.assertNotIn(
                    forbidden,
                    text,
                    f"{name} must not contain legacy directory token {forbidden!r}",
                )
            if name in wt_docs_prompts:
                self.assertIn(
                    "{{WT_PRJ_BASE}}/usereq/docs",
                    text,
                    f"{name} must reference literal {{{{WT_PRJ_BASE}}}}/usereq/docs",
                )
            if name in wt_src_prompts:
                self.assertIn(
                    "{{WT_PRJ_BASE}}/src",
                    text,
                    f"{name} must reference literal {{{{WT_PRJ_BASE}}}}/src",
                )
            if name in wt_tests_prompts:
                self.assertIn(
                    "{{WT_PRJ_BASE}}/tests",
                    text,
                    f"{name} must reference literal {{{{WT_PRJ_BASE}}}}/tests",
                )
            if name in orig_src_prompts:
                self.assertIn(
                    "{{ORIG_PRJ_BASE}}/src",
                    text,
                    f"{name} must reference literal {{{{ORIG_PRJ_BASE}}}}/src",
                )
            if name in src_rule_prompts:
                self.assertIn(
                    "subfolders of `src/`",
                    text,
                    f"{name} must state explicit src/ subfolder organization rule",
                )
                self.assertIn(
                    "usereq/docs/",
                    text,
                    f"{name} must reference hardcoded usereq/docs/",
                )
                self.assertIn(
                    "tests/",
                    text,
                    f"{name} must reference hardcoded tests/",
                )

        check_prompt = (PROMPTS_DIR / "check.md").read_text(encoding="utf-8")
        self.assertIn("{{ORIG_PRJ_BASE}}/usereq/docs/REQUIREMENTS.md", check_prompt)

        workflow = (PROMPTS_DIR / "workflow.md").read_text(encoding="utf-8")
        self.assertIn("under `src/`", workflow)
        self.assertNotIn("configured source directories", workflow)

        readme_prompt = (PROMPTS_DIR / "readme.md").read_text(encoding="utf-8")
        self.assertIn("canonical `usereq/docs/` files", readme_prompt)
        self.assertNotIn("canonical `docs/` files", readme_prompt)

        renumber = (PROMPTS_DIR / "renumber.md").read_text(encoding="utf-8")
        self.assertIn("outside `src/`/`tests/`", renumber)


if __name__ == "__main__":
    unittest.main()
