"""!
@file test_templates_contract.py
@brief Offline standard-library contract tests for bundled templates and acceptance docs.
@details Verifies the 5 canonical non-symlink regular template files under
  `src/usereq/resources/templates/`, zero install tokens and zero Doxygen
  annotations on templates, `Execution_Protocol_Common.md` sections §1-§7 aligned
  strictly to live Protocol "1" `cli-usereq` capabilities, canonical anchors
  across the remaining 4 templates, and synchronization of `tests/orchestration.md`
  and `tests/context_keyword_resolution.md`.
@satisfies PRM-009, PRM-026, PRM-028, PRM-037, PRM-042, PRM-044, PRM-045,
  PRM-046, PRM-068, PRM-073, PRM-079, PRM-082, PRM-085, PRM-093, PRM-094,
  PRM-155, PRM-162, PRM-163, PRM-164, PRM-166, PRM-167, PRM-168, PRM-169,
  PRM-172
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
TEMPLATES_DIR: Path = REPO_ROOT / "src" / "usereq" / "resources" / "templates"
GUIDELINES_DIR: Path = REPO_ROOT / "src" / "usereq" / "resources" / "guidelines"
TESTS_DIR: Path = REPO_ROOT / "tests"

PROTOCOL = TEMPLATES_DIR.parent / "protocols" / "Execution_Protocol_Common.md"
CANONICAL_TEMPLATES: tuple[str, ...] = (
    "Agentic_Text_Authoring_Guidance.md",
    "Document_Source_Code_in_Doxygen_Style.md",
    "HDT_Test_Authoring_Guide.md",
    "Requirements_Template.md",
)

CANONICAL_GUIDELINES: tuple[str, ...] = (
    "Google_C++_Style_Guide.md",
    "Google_Go_Style_Guide.md",
    "Google_Python_Style_Guide.md",
    "Google_Rust_Style_Guide.md",
    "Google_TypeScript_Style_Guide.md",
    "RFC2119.md",
    "VHDL_Style_Guide.md",
    "lowRISC_SystemVerilog_DV_Coding_Style_Guide.md",
    "lowRISC_Verilog_Coding_Style_Guide.md",
)

_TOKEN_RE = re.compile(r"%%[^%\r\n]*%%")
_DOXYGEN_BLOCK_RE = re.compile(
    r"(?m)(?:^\s*(?:/\*\*|///\s*@|\"\"\"!)|<!--[^>]*@(?:satisfies|brief|file)\b)"
)
_DOXYGEN_SATISFIES_ID_RE = re.compile(r"@satisfies\s+[A-Z]{2,6}-\d{3}\b")
_H2_RE = re.compile(r"^## .+$", re.MULTILINE)


def _strip_fenced_and_inline_code(text: str) -> str:
    """!
    @brief Strip fenced code blocks and inline backtick spans from Markdown text.
    @param text {str} Raw Markdown file text.
    @return {str} Unfenced prose text without code spans.
    @satisfies PRM-167
    """
    out_lines: list[str] = []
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
            out_lines.append(re.sub(r"(?<!\\)`[^`\n]+(?<!\\)`", "", line))
        elif (
            stripped.startswith(fence_char * fence_len)
            and set(stripped.strip()) == {fence_char}
        ):
            in_fence = False

    return "\n".join(out_lines)


class TestTemplatesAndAcceptanceDocsContract(unittest.TestCase):
    """!
    @brief Deterministic contract suite for `src/usereq/resources/templates/*.md` and test specs.
    @satisfies PRM-093, PRM-094, PRM-155, PRM-166, PRM-167, PRM-168, PRM-169, PRM-172
    """

    def test_template_inventory_zero_tokens_and_no_doxygen_annotations(self) -> None:
        """!
        @brief Verify 4 templates plus one protocol with zero `%%...%%` and zero Doxygen tags.
        @satisfies PRM-167, PRM-168, PRM-169
        """
        self.assertTrue(TEMPLATES_DIR.is_dir())
        self.assertFalse(TEMPLATES_DIR.is_symlink())
        present = sorted(p.name for p in TEMPLATES_DIR.iterdir())
        self.assertEqual(present, list(CANONICAL_TEMPLATES))

        self.assertFalse(PROTOCOL.parent.is_symlink())
        self.assertEqual(list(PROTOCOL.parent.iterdir()), [PROTOCOL])
        paths = [TEMPLATES_DIR / name for name in CANONICAL_TEMPLATES]
        for path in [*paths, PROTOCOL]:
            name = path.name
            self.assertFalse(path.is_symlink(), f"{name} must not be a symlink")
            self.assertTrue(path.is_file(), f"{name} must be a regular file")
            text = path.read_text(encoding="utf-8")
            self.assertEqual(
                _TOKEN_RE.findall(text),
                [],
                f"{name} must contain zero %%...%% install tokens",
            )
            cleaned = _strip_fenced_and_inline_code(text)
            self.assertIsNone(
                _DOXYGEN_BLOCK_RE.search(cleaned),
                f"{name} must not carry Doxygen comment blocks outside code examples",
            )
            self.assertIsNone(
                _DOXYGEN_SATISFIES_ID_RE.search(cleaned),
                f"{name} must not carry Doxygen @satisfies REQ tags outside examples",
            )
            for dropped in ("handoff-check", "verification-check"):
                self.assertNotIn(
                    dropped,
                    text,
                    f"{name} must not mention dropped command {dropped!r}",
                )

    def test_execution_protocol_common_sections_and_protocol_v1(self) -> None:
        """!
        @brief Verify `Execution_Protocol_Common.md` preserves §1-§6 and adds live §7.
        @satisfies PRM-155, PRM-166
        """
        text = PROTOCOL.read_text(
            encoding="utf-8"
        )
        self.assertNotIn("**Version:**", text)
        self.assertIn('**Workflow Protocol:** "1"', text)
        headings = _H2_RE.findall(text)
        expected_prefixes = (
            "## 1. Pre-Flight Context Resolution",
            "## 2. CLI Base-Parameter & Search Rules",
            "## 3. Progressive Context",
            "## 4. Stateless Worktree Lifecycle & Commit Protocol",
            "## 5. Canonical `WORKFLOW.md` Runtime Model Schema",
            "## 6. Executive Delegation, Report Schema & Handoff Grammar",
            '## 7. Workflow Protocol "1" Compatibility Contract',
        )
        self.assertEqual(len(headings), len(expected_prefixes))
        for actual, expected in zip(headings, expected_prefixes, strict=True):
            self.assertTrue(
                actual.startswith(expected),
                f"Expected heading starting with {expected!r}, got {actual!r}",
            )

        required_protocol_terms = (
            'usereq-protocol: "1"',
            "src/usereq/resources/prompts/*.md",
            "multi-provider",
            "cli_version",
            "prompts_version",
            "workflow_protocols",
            "catalog-check",
            "workflow-state",
            "content_hash",
            "NO_SOURCE_CODE_DETECTED",
            "EMPTY_SELECTION",
            "PASS",
            "FAIL",
            "INCOMPLETE",
            "--include-file",
            "srs-diff --base <REF>",
            "srs-renumber --apply",
            "commit_owned_by_host",
            "merge_owned_by_host",
            "Four Elementary Pre-Write Consistency Checks",
            "git-wt-create {{WORKTREE_NAME}} --json",
            "created_worktree_here == true` AND `cleanup_owned_by_host == false",
            "5-point inline handoff validation checklist",
            "Out-of-Scope Recommendations",
            "Blocked Pending Work",
            "Inline per-ID cardinality & uniqueness checklist",
            "unlaunchable",
            "explicit `success`",
            "17 executive skills",
            "18 source prompts",
            "18 canonical prompts",
            "2 canonical token names (`ARGS`, `TEMPLATE_PATH`)",
            "2-token whitelist",
            "req-release",
            "Non-worktree exception",
        )
        for term in required_protocol_terms:
            self.assertIn(
                term,
                text,
                f"Execution_Protocol_Common.md missing Protocol v1 term {term!r}",
            )

        self.assertNotIn(
            "CLIUSEREQVERSION",
            text,
            "Execution_Protocol_Common.md must not reference removed CLIUSEREQVERSION token",
        )
        self.assertNotIn(
            "3-token whitelist",
            text,
            "Execution_Protocol_Common.md must specify the 2-token whitelist",
        )

        self.assertNotIn(
            "git -C {{WT_GIT_BASE}} diff --name-only",
            text,
            "Execution_Protocol_Common.md §5 must use workflow-state --json",
        )

        for forbidden_subcommand in ("handoff-check", "verification-check"):
            self.assertNotIn(
                forbidden_subcommand,
                text,
                f"Execution_Protocol_Common.md must not mention {forbidden_subcommand}",
            )

    def test_sibling_template_canonical_anchors(self) -> None:
        """!
        @brief Verify canonical section anchors and authoring rules across sibling templates.
        @satisfies PRM-085, PRM-094, PRM-162, PRM-163, PRM-164, PRM-168
        """
        expected_anchors: dict[str, tuple[str, ...]] = {
            "Agentic_Text_Authoring_Guidance.md": (
                "# Agentic Text Authoring Guidance",
                "## 1. Contract and applicability",
                "## 2. Intake and authority contract",
            ),
            "Document_Source_Code_in_Doxygen_Style.md": (
                "# Source-Code Documentation Standard (Doxygen-LLM)",
                "### Scope Exclusion (Agentic Instruction Markdown)",
                "## 2) Language & Format Constraints",
                "@satisfies",
                "--include-file <PATH>",
                "NEVER reference tombstoned `[REMOVED]` IDs",
            ),
            "HDT_Test_Authoring_Guide.md": (
                "# HDT Unit Test Authoring Guide (Agentic File-Editing Standard)",
                "## 1) Purpose and Non-Negotiables",
                "## 2) Mode Selection: Generator vs Refactorer",
                "@satisfies",
                "--include-file <PATH>",
                "NEVER reference tombstoned `[REMOVED]`",
                "unlaunchable runner = `FAIL`",
            ),
            "Requirements_Template.md": (
                "# {{project name}} Requirements",
                "### 1.1 Document Rules",
                "[DEPRECATED]",
                "[REMOVED]",
                "[UNIMPLEMENTED]",
                "{{TODO:",
                "- **REQ-001** [UNIMPLEMENTED]:",
                "| Exit Code | Condition | Observable Behavior |",
                "without explicit retirement decision evidence",
            ),
        }

        for filename, anchors in expected_anchors.items():
            text = (TEMPLATES_DIR / filename).read_text(encoding="utf-8")
            for anchor in anchors:
                self.assertIn(anchor, text, f"{filename} missing anchor {anchor!r}")

        req_template = (TEMPLATES_DIR / "Requirements_Template.md").read_text(
            encoding="utf-8"
        )
        req_lines = [
            ln
            for ln in req_template.splitlines()
            if ln.lstrip().startswith("- **") and not ln.lstrip().startswith("- **Lifecycle")
        ]
        angle_placeholder_re = re.compile(r"<[a-zA-Z][^>]*>")
        for line in req_lines:
            self.assertIsNone(
                angle_placeholder_re.search(line),
                f"Requirements_Template.md must use {{{{TODO: ...}}}}: {line!r}",
            )

    def test_verilog_systemverilog_doxygen_and_hdt_rules(self) -> None:
        """!
        @brief Verify Verilog/SystemVerilog Doxygen guidance and HDL test rules.
        @satisfies PRM-163, PRM-164
        """
        doxygen_doc = (
            TEMPLATES_DIR / "Document_Source_Code_in_Doxygen_Style.md"
        ).read_text(encoding="utf-8")

        required_doxygen_terms = (
            "### Verilog",
            "### SystemVerilog",
            "### Verilog / SystemVerilog Tag Mapping",
            "`///`",
            "`//!`",
            "`///<`",
            "`//!<`",
            "`/**<",
            "not nestable",
            "`module`",
            "`interface`",
            "`modport`",
            "`package`",
            "`class`",
            "`function`",
            "`task`",
            "`typedef`",
            "`parameter`",
            "`localparam`",
            "`always_ff`",
            "`always_comb`",
            "`always_latch`",
            "`generate`",
            "`@clock`",
            "`@reset`",
            "`@latency`",
            "`@complexity`",
            "`@side_effect`",
            "NEVER** use `@return` or `@retval` on `module`, `task`, or `interface`",
            "18 canonical tags",
            "module sync_counter",
            "module valid_stage",
            "function automatic logic [7:0] sat_inc",
        )
        for term in required_doxygen_terms:
            self.assertIn(
                term,
                doxygen_doc,
                f"Document_Source_Code_in_Doxygen_Style.md missing {term!r}",
            )

        section6 = doxygen_doc.split("## 6) Compact Multi-Language Examples", 1)[1]
        for forbidden_tag in ("@clock", "@reset", "@latency", "@complexity", "@side_effect"):
            self.assertNotIn(
                forbidden_tag,
                section6,
                f"Section 6 examples must not use custom tag {forbidden_tag!r}",
            )

        for lang_fence in ("```verilog", "```systemverilog"):
            self.assertIn(lang_fence, section6, f"Missing {lang_fence} example block")

        sv_block = section6.split("```systemverilog", 1)[1].split("```", 1)[0]
        sv_module_comment = sv_block.split("module valid_stage", 1)[0].split("/**", 1)[1]
        self.assertIsNone(
            re.search(r"@(?:return|retval)\b", sv_module_comment),
            "SystemVerilog module doc comment must not use @return or @retval",
        )

        v_block = section6.split("```verilog", 1)[1].split("```", 1)[0]
        v_module_comment = v_block.split("module sync_counter", 1)[0]
        self.assertIsNone(
            re.search(r"@(?:return|retval)\b", v_module_comment),
            "Verilog module doc comment must not use @return or @retval",
        )
        self.assertIn("@satisfies", v_module_comment)
        self.assertIn("@satisfies", sv_module_comment)

        hdt_doc = (TEMPLATES_DIR / "HDT_Test_Authoring_Guide.md").read_text(
            encoding="utf-8"
        )
        required_hdt_terms = (
            "RTL build/simulation/waveform output dirs",
            "Verilog/SystemVerilog testbench (`module`/`class`), Verilator C++ harness",
            "Verilog / SystemVerilog: doc comment `/// @satisfies REQ-012`, `// @satisfies REQ-012`, or `/** @satisfies REQ-012 */`",
            "tb_<module>.v",
            "tb_<module>.sv",
            "test_<module>.py",
            "self-checking",
            "deterministic clock/reset sequences",
            "fixed random seed",
            "$fatal",
            "$error",
            "non-zero exit code",
            "never rely solely on manual waveform dumps",
            "`verilator`",
            "`iverilog` + `vvp`",
            "`cocotb`",
            "unlaunchable runner = `FAIL`",
        )
        for term in required_hdt_terms:
            self.assertIn(
                term,
                hdt_doc,
                f"HDT_Test_Authoring_Guide.md missing {term!r}",
            )

    def test_vhdl_doxygen_and_hdt_rules(self) -> None:
        """!
        @brief Verify VHDL Doxygen guidance and VHDL testbench rules.
        @satisfies PRM-163, PRM-164, SRS-856
        """
        doxygen_doc = (
            TEMPLATES_DIR / "Document_Source_Code_in_Doxygen_Style.md"
        ).read_text(encoding="utf-8")

        for term in (
            "### VHDL",
            "### VHDL Tag Mapping",
            "`--!`",
            "`--!<`",
            "`entity`",
            "`architecture`",
            "`package body`",
            "`configuration`",
            "`component`",
            "`process`",
            "`procedure`",
            "`generic`",
            "`clk'event`",
            "NEVER** use `@return` or `@retval` on `entity`, `architecture`, `procedure`, `process`, `package`, `package body`, `configuration`, or `component`",
            "entity sync_counter is",
            "function sat_inc(cur_i : unsigned) return unsigned is",
        ):
            self.assertIn(
                term,
                doxygen_doc,
                f"Document_Source_Code_in_Doxygen_Style.md missing {term!r}",
            )

        section6 = doxygen_doc.split("## 6) Compact Multi-Language Examples", 1)[1]
        self.assertIn("```vhdl", section6)
        vhdl_block = section6.split("```vhdl", 1)[1].split("```", 1)[0]
        vhdl_entity_comment = vhdl_block.split("entity sync_counter", 1)[0].split("/**", 1)[1]
        self.assertIsNone(
            re.search(r"@(?:return|retval)\b", vhdl_entity_comment),
            "VHDL entity doc comment must not use @return or @retval",
        )
        self.assertIn("@satisfies", vhdl_entity_comment)

        hdt_doc = (TEMPLATES_DIR / "HDT_Test_Authoring_Guide.md").read_text(
            encoding="utf-8"
        )
        for term in (
            "VHDL testbench (`entity`/`architecture`), VUnit testbench",
            "VHDL: doc comment `--! @satisfies REQ-012`, `-- @satisfies REQ-012`, or VHDL-2008 `/** @satisfies REQ-012 */`",
            "tb_<entity>.vhd",
            "assert ... report ... severity failure",
            "`ghdl`",
            "`nvc`",
            "`vunit`",
        ):
            self.assertIn(
                term,
                hdt_doc,
                f"HDT_Test_Authoring_Guide.md missing {term!r}",
            )

    def test_acceptance_docs_synchronized_and_live_evals_marked_not_run(self) -> None:
        """!
        @brief Verify `tests/orchestration.md` and `tests/context_keyword_resolution.md`.
        @satisfies PRM-093, PRM-172
        """
        orch_doc = (TESTS_DIR / "orchestration.md").read_text(encoding="utf-8")
        ctx_doc = (TESTS_DIR / "context_keyword_resolution.md").read_text(
            encoding="utf-8"
        )

        stale_patterns = (
            r"\bNone\.",
            r"STATUS:\s*ERROR",
            r"all 16 `?src/(?:usereq/resources/)?prompts/\*\.md`?",
            r"src/prompts/",
            r"src/templates/",
            r"description/usage",
            r"--prj-base=\{\{PRJ_BASE\}\}\s+--git-base=\{\{GIT_BASE\}\}",
            r"7-provider",
        )
        for doc_name, content in (
            ("orchestration.md", orch_doc),
            ("context_keyword_resolution.md", ctx_doc),
        ):
            for pat in stale_patterns:
                self.assertIsNone(
                    re.search(pat, content),
                    f"{doc_name} contains stale pattern {pat!r}",
                )
            self.assertIn('Protocol "1"', content, f"{doc_name} missing Protocol v1")
            self.assertIn("18", content, f"{doc_name} must reflect 18 prompts")
            self.assertIn(
                "src/usereq/resources/prompts/",
                content,
                f"{doc_name} must reference CLI-useReq bundled prompt paths",
            )
            self.assertIn("PRM-", content, f"{doc_name} must use PRM-* IDs")
            self.assertIn(
                "NOT RUN",
                content,
                f"{doc_name} must mark live-model evaluations NOT RUN",
            )
            self.assertIn(
                "test_prompts_contract.py",
                content,
                f"{doc_name} must reference automated unittest suite",
            )

    def test_hardcoded_single_src_contract_and_no_legacy_dir_tokens(self) -> None:
        """!
        @brief Enforce direct hardcoded `usereq/docs`, `src`, and `tests` contract across all 4 templates.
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
        for name in CANONICAL_TEMPLATES:
            text = (TEMPLATES_DIR / name).read_text(encoding="utf-8")
            for forbidden in forbidden_tokens:
                self.assertNotIn(
                    forbidden,
                    text,
                    f"{name} must not contain legacy directory token {forbidden!r}",
                )

        common = PROTOCOL.read_text(
            encoding="utf-8"
        )
        for term in (
            "{{WT_PRJ_BASE}}/usereq/docs",
            "{{WT_PRJ_BASE}}/src",
            "{{WT_PRJ_BASE}}/tests",
            "omits project directory keys",
            "subfolders of `src/`",
            "outside `src/` and `tests/`",
            "defined under `src/`",
            "outside `src/`",
        ):
            self.assertIn(term, common, f"Execution_Protocol_Common.md missing {term!r}")

        hdt = (TEMPLATES_DIR / "HDT_Test_Authoring_Guide.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("outside `tests/`", hdt)
        self.assertNotIn("outside default test directories", hdt)

    def test_hdt_guide_version_matches_canonical_project_version(self) -> None:
        """!
        @brief Verify all 4 templates and 9 style guides match canonical README version via `.usereq.conf` `ver_rules` and remain Doxygen-compatible.
        @satisfies PRM-164, PRM-413, SRS-835, SRS-855
        """
        usereq_conf = json.loads((REPO_ROOT / ".usereq.conf").read_text(encoding="utf-8"))
        ver_rules = usereq_conf.get("ver_rules", [])
        readme_rule = next(r for r in ver_rules if r["pattern"] == "README.md")
        tpl_rule = next(
            r for r in ver_rules if r["pattern"] == "src/usereq/resources/templates/*.md"
        )
        guide_rule = next(
            r for r in ver_rules if r["pattern"] == "src/usereq/resources/guidelines/*.md"
        )

        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        readme_match = re.search(readme_rule["regex"], readme_text)
        self.assertIsNotNone(readme_match)
        assert readme_match is not None  # nosec B101
        canonical_version = readme_match.group(1)

        for name in CANONICAL_TEMPLATES:
            tpl_text = (TEMPLATES_DIR / name).read_text(encoding="utf-8")
            self.assertFalse(tpl_text.startswith("---\n"), f"{name} must omit YAML frontmatter")
            self.assertTrue(tpl_text.startswith("# "), f"{name} must start with H1")
            self.assertIn(f"**Version:** {canonical_version}", tpl_text)
            tpl_match = re.search(tpl_rule["regex"], tpl_text)
            self.assertIsNotNone(tpl_match, f"{name} must match templates ver_rules regex")
            assert tpl_match is not None  # nosec B101
            self.assertEqual(tpl_match.group(1), canonical_version)

        present_guidelines = sorted(p.name for p in GUIDELINES_DIR.iterdir())
        self.assertEqual(present_guidelines, list(CANONICAL_GUIDELINES))
        for name in CANONICAL_GUIDELINES:
            gpath = GUIDELINES_DIR / name
            self.assertFalse(gpath.is_symlink(), f"{name} must not be a symlink")
            gtext = gpath.read_text(encoding="utf-8")
            self.assertFalse(gtext.startswith("---\n"), f"{name} must omit YAML frontmatter")
            self.assertTrue(gtext.startswith("# "), f"{name} must start with H1")
            self.assertIn(f"**Version:** {canonical_version}", gtext)
            gmatch = re.search(guide_rule["regex"], gtext)
            self.assertIsNotNone(gmatch, f"{name} must match guidelines ver_rules regex")
            assert gmatch is not None  # nosec B101
            self.assertEqual(gmatch.group(1), canonical_version)
            if name != "RFC2119.md":
                self.assertIn("Document_Source_Code_in_Doxygen_Style.md", gtext)
                self.assertIn("@brief", gtext)
                self.assertIn("@satisfies", gtext)


if __name__ == "__main__":
    unittest.main()
