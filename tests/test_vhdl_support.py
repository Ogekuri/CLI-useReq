"""!
@file test_vhdl_support.py
@brief Comprehensive unit and integration tests for organic VHDL (IEEE 1076) language support.
@details Covers VHDL extension/alias detection, Doxygen parsing (`--!`, `--!<`, `--`, VHDL-2008
  `/** ... */` / `/**< ... */`), VHDL lexical edge cases (case-insensitive keywords, `'0'`/`'1'`
  character literals, `clk'event` tick attributes, `""` quote escapes, `\\...\\` extended
  identifiers), block-span scanning (`entity`, `architecture`, `package`, `package body`,
  `configuration`, `component`, `generate`, `function`, `procedure`, `process`, `record`, `enum`),
  source compression, end-to-end `references --trace-index` / `trace` / `srs-renumber`,
  `context --json` `VHDL_Style_Guide.md` filtering, and `static-check` (`ghdl` + `vsg`).
@satisfies SRS-852, SRS-853, SRS-854, SRS-855, SRS-856
"""

from __future__ import annotations

import os
import shutil
import subprocess  # nosec B404
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from usereq import cli
from usereq.compress import compress_source
from usereq.compress import detect_language as compress_detect_language
from usereq.config_schema import DEFAULT_STATIC_CHECK, STATIC_CHECK_LANGUAGES
from usereq.doxygen_parser import parse_doxygen_comment
from usereq.find_constructs import LANGUAGE_TAGS, find_constructs_in_files
from usereq.generate_markdown import (
    detect_language as md_detect_language,
)
from usereq.generate_markdown import (
    extract_comment_spans,
    generate_markdown,
)
from usereq.source_analyzer import ElementType, SourceAnalyzer
from usereq.srs_tools import (
    build_project_context,
    build_traceability_matrix,
    renumber_srs,
)
from usereq.static_check import (
    STATIC_CHECK_EXT_TO_LANG,
    STATIC_CHECK_LANG_CANONICAL,
    dispatch_static_check_for_file,
)


class TestVhdlLanguageRegistrationAndDoxygen(unittest.TestCase):
    """!
    @brief Level 0 tests for VHDL language registration, Doxygen parsing, and compression.
    @satisfies SRS-852, SRS-853, SRS-854, SRS-856
    """

    def test_vhdl_extensions_and_aliases(self) -> None:
        """! @brief Verify `.vhd`/`.vhdl` and `vhdl`/`vhd` normalization across registries.
        @satisfies SRS-852, SRS-853, SRS-856
        """
        for path in ("rtl/counter.vhd", "rtl/COUNTER.VHD", "rtl/alu.vhdl", "rtl/ALU.VHDL"):
            self.assertEqual(md_detect_language(path), "vhdl")
            self.assertEqual(compress_detect_language(path), "vhdl")
        self.assertIn("VHDL", STATIC_CHECK_LANGUAGES)
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL["vhdl"], "VHDL")
        self.assertEqual(STATIC_CHECK_LANG_CANONICAL["vhd"], "VHDL")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG[".vhd"], "VHDL")
        self.assertEqual(STATIC_CHECK_EXT_TO_LANG[".vhdl"], "VHDL")
        self.assertIn(".vhd", cli.SUPPORTED_EXTENSIONS)
        self.assertIn(".vhdl", cli.SUPPORTED_EXTENSIONS)
        self.assertIn("vhdl", LANGUAGE_TAGS)

    def test_vhdl_doxygen_comment_variants(self) -> None:
        """! @brief Verify `--!`, `--!<`, `--`, and VHDL-2008 `/** ... */` / `/**< ... */` parsing.
        @satisfies SRS-854, SRS-856
        """
        block_bang = (
            "--! @brief Synchronous saturating counter.\n"
            "--! @param[in] clk_i Rising-edge clock.\n"
            "--! @return Next unsigned count.\n"
            "--! @satisfies REQ-001, REQ-002"
        )
        parsed_bang = parse_doxygen_comment(block_bang)
        self.assertEqual(parsed_bang["brief"], ["Synchronous saturating counter."])
        self.assertEqual(parsed_bang["param[in]"], ["clk_i Rising-edge clock."])
        self.assertEqual(parsed_bang["return"], ["Next unsigned count."])
        self.assertEqual(parsed_bang["satisfies"], ["REQ-001, REQ-002"])

        parsed_postfix = parse_doxygen_comment("--!< @brief Active-low reset port.")
        self.assertEqual(parsed_postfix["brief"], ["Active-low reset port."])

        parsed_block_postfix = parse_doxygen_comment("/**< @brief Registered output vector. */")
        self.assertEqual(parsed_block_postfix["brief"], ["Registered output vector."])

        parsed_plain = parse_doxygen_comment(
            "-- @brief Plain dash doc block.\n"
            "-- @note Preserves VHDL apostrophes like '0' and clk'event."
        )
        self.assertEqual(parsed_plain["brief"], ["Plain dash doc block."])
        self.assertEqual(
            parsed_plain["note"],
            ["Preserves VHDL apostrophes like '0' and clk'event."],
        )

    def test_vhdl_lexical_edge_cases_and_compression(self) -> None:
        """! @brief Verify apostrophes, `""` quotes, and `\\...\\` extended identifiers never corrupt comment lexing or compression.
        @satisfies SRS-853, SRS-856
        """
        src = (
            "--! @brief Lexical stress test.\n"
            "entity lex_test is\n"
            "end entity lex_test;\n"
            "architecture rtl of lex_test is\n"
            '  constant C_MSG : string := "say ""-- not a comment"" /* nope */"; -- trailing comment\n'
            "  signal \\a--b\\ : std_logic := '0'; /* inline block comment */\n"
            "begin\n"
            "  p_sync : process (clk_i) is\n"
            "  begin\n"
            "    if clk_i'event and clk_i = '1' then --! @satisfies REQ-001\n"
            "      \\a--b\\ <= std_logic'('1');\n"
            "    end if;\n"
            "  end process p_sync;\n"
            "end architecture rtl;\n"
        )
        spans = extract_comment_spans(src, "vhdl")
        texts = [sp.text for sp in spans]
        self.assertTrue(any("--! @satisfies REQ-001" in t for t in texts))
        self.assertTrue(any("/* inline block comment */" in t for t in texts))
        self.assertFalse(any("not a comment" in t for t in texts))
        self.assertFalse(any("--b\\" in t for t in texts))

        compressed = compress_source(src, "vhdl")
        self.assertIn('say ""-- not a comment"" /* nope */', compressed)
        self.assertIn("\\a--b\\ : std_logic := '0';", compressed)
        self.assertIn("if clk_i'event and clk_i = '1' then", compressed)
        self.assertIn("std_logic'('1')", compressed)
        self.assertNotIn("trailing comment", compressed)
        self.assertNotIn("inline block comment", compressed)


class TestVhdlBlocksAndEndToEndPipeline(unittest.TestCase):
    """!
    @brief Level 1 integration tests for VHDL parsing, `references`, `trace`, `srs-renumber`, `context`, and `static-check`.
    @satisfies SRS-852, SRS-853, SRS-854, SRS-855, SRS-856
    """

    def test_case_insensitive_blocks_unnamed_process_and_configuration_for(self) -> None:
        """! @brief Verify uppercase VHDL keywords, configuration `FOR ... END FOR;`, unnamed `PROCESS`, and `--! @file` merging.
        @satisfies SRS-853, SRS-854, SRS-856
        """
        vhdl_code = (
            "--! @file upper_unit.vhdl\n"
            "--! @brief Uppercase VHDL-2008 design unit.\n"
            "--! @details Tests case-insensitive keywords and configuration spans.\n"
            "--! @satisfies REQ-001\n"
            "\n"
            "LIBRARY IEEE;\n"
            "USE IEEE.STD_LOGIC_1164.ALL;\n"
            "\n"
            "--! @brief Uppercase entity.\n"
            "--! @satisfies REQ-001\n"
            "ENTITY Upper_Unit IS\n"
            "  PORT (\n"
            "    clk_i : IN STD_LOGIC;\n"
            "    q_o   : OUT STD_LOGIC\n"
            "  );\n"
            "END ENTITY Upper_Unit;\n"
            "\n"
            "--! @brief Behavioral architecture.\n"
            "ARCHITECTURE Beh OF Upper_Unit IS\n"
            "BEGIN\n"
            "  --! @brief Unnamed synchronous process.\n"
            "  --! @satisfies REQ-002\n"
            "  PROCESS (clk_i) IS\n"
            "  BEGIN\n"
            "    IF clk_i'EVENT AND clk_i = '1' THEN\n"
            "      q_o <= '1';\n"
            "    END IF;\n"
            "  END PROCESS;\n"
            "END ARCHITECTURE Beh;\n"
            "\n"
            "--! @brief Configuration with nested FOR block.\n"
            "CONFIGURATION Upper_Cfg OF Upper_Unit IS\n"
            "  FOR Beh\n"
            "  END FOR;\n"
            "END CONFIGURATION Upper_Cfg;\n"
        )
        with TemporaryDirectory(prefix="usereq-vhdl-upper-") as tmp:
            fpath = Path(tmp) / "upper_unit.vhdl"
            fpath.write_text(vhdl_code, encoding="utf-8")

            analyzer = SourceAnalyzer()
            elems = analyzer.analyze(str(fpath), "vhdl")
            analyzer.enrich(elems, "vhdl", str(fpath))

            by_name = {(e.element_type, e.name): e for e in elems if e.name}
            self.assertIn((ElementType.MODULE, "Upper_Unit"), by_name)
            self.assertEqual(by_name[(ElementType.MODULE, "Upper_Unit")].line_end, 16)
            self.assertIn((ElementType.IMPL, "Beh"), by_name)
            self.assertEqual(by_name[(ElementType.IMPL, "Beh")].line_end, 29)
            self.assertIn((ElementType.METHOD, "process"), by_name)
            self.assertEqual(by_name[(ElementType.METHOD, "process")].line_end, 28)
            self.assertIn((ElementType.MODULE, "Upper_Cfg"), by_name)
            self.assertEqual(by_name[(ElementType.MODULE, "Upper_Cfg")].line_end, 35)

            md = generate_markdown(
                [str(fpath)],
                output_base=Path(tmp),
                include_traceability_index=True,
            )
            self.assertIn("- @brief Uppercase VHDL-2008 design unit.", md)
            self.assertIn("- @details Tests case-insensitive keywords and configuration spans.", md)
            self.assertIn("## Traceability Index (SRS -> Symbols)", md)
            self.assertIn("**REQ-001**", md)
            self.assertIn("**REQ-002**", md)

            found = find_constructs_in_files([str(fpath)], "MODULE|METHOD", "Upper_Cfg|process")
            self.assertIn("MODULE: `Upper_Cfg`", found)
            self.assertIn("METHOD: `process`", found)

    def test_end_to_end_references_trace_renumber_and_context_guideline(self) -> None:
        """! @brief Verify full VHDL pipeline (`context`, `references`, `trace`, `srs-renumber`) on a temporary project.
        @satisfies SRS-854, SRS-855, SRS-856
        """
        with TemporaryDirectory(prefix="usereq-vhdl-e2e-") as tmp:
            proj = Path(tmp)
            (proj / "src").mkdir()
            (proj / "tests").mkdir()
            (proj / "usereq" / "docs").mkdir(parents=True)
            (proj / ".usereq.conf").write_text("{}\n", encoding="utf-8")

            srs_path = proj / "usereq" / "docs" / "REQUIREMENTS.md"
            srs_path.write_text(
                "# VHDL Demo Requirements\n\n"
                "## 1. Functional Requirements\n"
                "- **REQ-010**: The counter MUST increment on rising edge when enabled.\n"
                "- **REQ-020**: The counter MUST clear to zero on active-low reset.\n",
                encoding="utf-8",
            )

            src_file = proj / "src" / "demo_cnt.vhd"
            src_file.write_text(
                "--! @file demo_cnt.vhd\n"
                "--! @brief Demo VHDL counter.\n"
                "--! @details Synchronous 8-bit counter.\n"
                "library ieee;\n"
                "use ieee.std_logic_1164.all;\n"
                "use ieee.numeric_std.all;\n\n"
                "--! @brief Counter entity.\n"
                "--! @satisfies REQ-010, REQ-020\n"
                "entity demo_cnt is\n"
                "  port (\n"
                "    clk_i  : in  std_logic;\n"
                "    rst_ni : in  std_logic;\n"
                "    q_o    : out unsigned(7 downto 0)\n"
                "  );\n"
                "end entity demo_cnt;\n\n"
                "architecture rtl of demo_cnt is\n"
                '  constant C_DOC : string := "@satisfies REQ-010 should not change";\n'
                "  signal cnt_r : unsigned(7 downto 0) := (others => '0');\n"
                "begin\n"
                "  --! @brief Sync process.\n"
                "  --! @satisfies REQ-010, REQ-020\n"
                "  p_cnt : process (clk_i) is\n"
                "  begin\n"
                "    if rising_edge(clk_i) then\n"
                "      if rst_ni = '0' then\n"
                "        cnt_r <= (others => '0');\n"
                "      else\n"
                "        cnt_r <= cnt_r + 1;\n"
                "      end if;\n"
                "    end if;\n"
                "  end process p_cnt;\n"
                "  q_o <= cnt_r;\n"
                "end architecture rtl;\n",
                encoding="utf-8",
            )

            test_file = proj / "tests" / "tb_demo_cnt.vhdl"
            test_file.write_text(
                "--! @brief Self-checking testbench.\n"
                "--! @satisfies REQ-010, REQ-020\n"
                "entity tb_demo_cnt is\n"
                "end entity tb_demo_cnt;\n",
                encoding="utf-8",
            )

            # 1. context --json detects vhdl and attaches VHDL_Style_Guide.md
            ctx = build_project_context(
                proj,
                None,
                {},
                cli.RESOURCE_ROOT / "templates",
                cli.RESOURCE_ROOT / "guidelines",
            )
            self.assertEqual(ctx["languages"], ["vhdl"])
            self.assertTrue(
                any(Path(p).name == "VHDL_Style_Guide.md" for p in ctx["guidelines_files"]),
                f"Expected VHDL_Style_Guide.md in {ctx['guidelines_files']}",
            )
            self.assertFalse(
                any(Path(p).name == "lowRISC_Verilog_Coding_Style_Guide.md" for p in ctx["guidelines_files"])
            )

            # Non-VHDL project must NOT receive VHDL_Style_Guide.md
            py_proj = Path(tmp) / "py_only"
            (py_proj / "src").mkdir(parents=True)
            (py_proj / "tests").mkdir(parents=True)
            (py_proj / "usereq" / "docs").mkdir(parents=True)
            (py_proj / ".usereq.conf").write_text("{}\n", encoding="utf-8")
            (py_proj / "src" / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            py_ctx = build_project_context(
                py_proj,
                None,
                {},
                cli.RESOURCE_ROOT / "templates",
                cli.RESOURCE_ROOT / "guidelines",
            )
            self.assertFalse(
                any(Path(p).name == "VHDL_Style_Guide.md" for p in py_ctx["guidelines_files"])
            )

            # 2. trace finds REQ-010 and REQ-020 in both src and tests with zero dangling
            trace_report = build_traceability_matrix(proj)
            self.assertEqual(trace_report["stats"]["dangling_satisfies_count"], 0)
            self.assertEqual(trace_report["stats"]["covered_in_src"], 2)
            self.assertEqual(trace_report["stats"]["covered_in_tests"], 2)

            # 3. references --trace-index writes REFERENCES.md with reverse index
            with patch.dict(os.environ, {"USEREQ_NO_UPDATE_CHECK": "1"}):
                buf = StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["references", "--prj-base", str(proj), "--trace-index"])
            self.assertEqual(rc, 0)
            refs_md = (proj / "usereq" / "docs" / "REFERENCES.md").read_text(encoding="utf-8")
            self.assertIn("demo_cnt.vhd | VHDL", refs_md)
            self.assertIn("**REQ-010**", refs_md)
            self.assertIn("src/demo_cnt.vhd:demo_cnt", refs_md)
            self.assertIn("src/demo_cnt.vhd:p_cnt", refs_md)

            # 4. srs-renumber --apply --update-code updates comments only, never string literals
            renum = renumber_srs(proj, apply=True, update_code=True)
            self.assertEqual(renum["mapping"]["REQ-010"], "REQ-001")
            self.assertEqual(renum["mapping"]["REQ-020"], "REQ-002")
            updated_src = src_file.read_text(encoding="utf-8")
            self.assertIn("--! @satisfies REQ-001, REQ-002", updated_src)
            self.assertIn('constant C_DOC : string := "@satisfies REQ-010 should not change";', updated_src)
            updated_tb = test_file.read_text(encoding="utf-8")
            self.assertIn("--! @satisfies REQ-001, REQ-002", updated_tb)

    def test_static_check_vhdl_vsg_command_construction_and_ghdl_error_detection(self) -> None:
        """! @brief Verify mocked `vsg` argv construction and real `ghdl` failure detection without `.cf` pollution.
        @satisfies SRS-852, SRS-856
        """
        vhdl_defaults = DEFAULT_STATIC_CHECK["VHDL"]
        self.assertEqual(len(vhdl_defaults), 2)
        self.assertEqual(
            vhdl_defaults[0],
            {"module": "Command", "cmd": "ghdl", "params": ["-s", "--std=08", "-Wall", "-Werror"]},
        )
        self.assertEqual(
            vhdl_defaults[1],
            {"module": "Command", "cmd": "vsg", "params": ["-of", "syntastic", "-f"]},
        )

        with TemporaryDirectory(prefix="usereq-vhdl-sc-unit-") as tmp:
            tmp_path = Path(tmp)
            bad_vhd = tmp_path / "bad.vhd"
            bad_vhd.write_text(
                "library ieee;\n"
                "use ieee.std_logic_1164.all;\n"
                "entity bad is\n"
                "  port (a_i : in std_logic; y_o : out std_logic);\n"
                "end entity bad;\n"
                "architecture rtl of bad is\n"
                "begin\n"
                "  y_o <= 42;\n"
                "end architecture rtl;\n",
                encoding="utf-8",
            )

            # Mocked vsg invocation verifies exact argv ordering
            captured_cmds: list[list[str]] = []

            def _fake_run(cmd, **_kwargs):
                captured_cmds.append(list(cmd))
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            with (
                patch("shutil.which", return_value="/usr/local/bin/vsg"),
                patch("subprocess.run", side_effect=_fake_run),
            ):
                rc_vsg = dispatch_static_check_for_file(
                    str(bad_vhd),
                    vhdl_defaults[1],
                    project_base=tmp_path,
                    report_commands=True,
                )
            self.assertEqual(rc_vsg, 0)
            self.assertEqual(
                captured_cmds,
                [["vsg", "-of", "syntastic", "-f", str(bad_vhd)]],
            )

            # Real ghdl invocation catches type error with exit 1 and writes zero .cf files
            if shutil.which("ghdl") is not None:
                rc_ghdl = dispatch_static_check_for_file(
                    str(bad_vhd),
                    vhdl_defaults[0],
                    project_base=tmp_path,
                    report_commands=True,
                )
                self.assertEqual(rc_ghdl, 1)
                self.assertEqual(list(tmp_path.rglob("*.cf")), [])


if __name__ == "__main__":
    unittest.main()
