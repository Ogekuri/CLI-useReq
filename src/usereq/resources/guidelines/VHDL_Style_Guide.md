# VHDL Style Guide (Agentic)

**Version:** 0.87.0

## 1. Scope & Precedence
- **Target audience:** LLM coding and review agents authoring IEEE 1076 VHDL (VHDL-93/2008) RTL and testbenches, aligned with `vhdl-style-guide` (VSG) formatting and structural rules.
- **Documentation precedence:** `Document_Source_Code_in_Doxygen_Style.md` is authoritative for all VHDL documentation comments (`--!`, contiguous `--`, postfix `--!<`, and VHDL-2008 `/** ... */` / `/**< ... */` with ONLY the 18 canonical `@tag` tags, Section 7). Where VSG comment rules (e.g., `comment_011` inline-comment relocation or naive spacing rules) conflict with Doxygen-LLM syntax, Doxygen-LLM takes precedence.

## 2. Layout, Whitespace & Length Limits
- **Indentation:** 2 spaces per level; NEVER use tabs (neither leading nor embedded — `whitespace_002`).
- **Line, file & process limits:**
  - Max line length: **120 characters** (`length_001`; aligns with Doxygen `@brief <= 120` chars).
  - Max file length: **2,000 lines** (`length_002`; split large modules into focused design units/packages).
  - Max process length: **500 lines** (`length_003`; decompose complex processes into smaller clocked/combinational processes or subprograms).
- **Horizontal whitespace:**
  - No trailing spaces (`whitespace_001`).
  - No space before `;` or `,`; no space immediately after `(` or before `)` (`whitespace_003..006`).
  - Single space after `,` (`whitespace_007`), and at least one space before and after concatenation (`&`), math (`+`, `-`, `*`, `/`, `**`), relational, and logical operators, as well as direction keywords (`in`, `out`, `inout`, `buffer`) (`whitespace_010..103`).
- **Vertical whitespace:**
  - Insert 1 blank line separating major sections (`library` groups, design units, declarative regions, `begin`/`end`, `process` blocks, `if`/`case`/loop blocks where appropriate).
  - Bound consecutive blank lines (avoid runs of multiple empty lines — `whitespace_200`).
- **Column alignment:** Align consecutive identifier names, colons `:`, assignment operators (`:=`, `<=`, `=>`), and inline comments across contiguous declarations, maps, and sequential/concurrent assignment groups.

## 3. Case, Naming & Reserved Words
- **Keywords:** Write ALL VHDL keywords in **lowercase** (`library`, `use`, `context`, `entity`, `architecture`, `package`, `package body`, `component`, `generic`, `port`, `signal`, `constant`, `variable`, `type`, `subtype`, `record`, `process`, `function`, `procedure`, `if`, `elsif`, `else`, `then`, `case`, `when`, `for`, `while`, `loop`, `generate`, `with`, `select`, `to`, `downto`, `and`, `or`, `xor`, `not`, `sll`, `srl`, `sla`, `sra`, `rol`, `ror`, `wait`, `assert`, `report`, `severity`, `transport`, `inertial`, `reject`, `after`, `null`, `all`, `is`, `begin`, `end`).
- **Identifier case consistency:** VHDL is case-insensitive, so enforce **identical spelling and capitalization** across every declaration and reference to the same entity, architecture, package, signal, constant, variable, type, subtype, enum literal, subprogram, or alias.
- **Reserved words:** NEVER use VHDL reserved words as identifiers or labels (`reserved_001`).
- **Prefix / suffix conventions:** Follow repository-configured naming conventions consistently (common idioms: `_i` / `_o` / `_io` / `_ni` for ports, `g_` / `G_` for generics, `c_` / `C_` for constants, `v_` for variables, `s_` for internal signals, `t_` for types, `p_` for processes).
- **Bit string literals & exponents:** Keep base specifiers (`x"..."`, `b"..."`), hex digits, and exponent markers (`e`) consistently cased across the codebase.

## 4. Design Units, Libraries & Declarations
- **Libraries & `use` clauses:**
  - Place each `library` and `use` statement on its own line (indent 0; single space after keyword; blank line above `library` clauses).
  - Use standard IEEE packages (`ieee.std_logic_1164.all`, `ieee.numeric_std.all`); avoid deprecated non-standard arithmetic packages (`std_logic_arith`, `std_logic_unsigned`, `std_logic_signed`).
  - Place each `context` reference on its own line with a single selected name per clause.
- **Explicit closing keywords & names:** ALWAYS include optional `is` keywords and closing unit keywords + names/labels:
  - `entity <name> is ... end entity <name>;`
  - `architecture <arch> of <ent> is ... end architecture <arch>;`
  - `package <pkg> is ... end package <pkg>;`
  - `package body <pkg> is ... end package body <pkg>;`
  - `component <name> is ... end component <name>;`
  - `context <name> is ... end context <name>;`
  - `function <name>(...) return <type> is ... end function <name>;`
  - `procedure <name>(...) is ... end procedure <name>;`
  - `type <name> is record ... end record <name>;`
  - `<label> : process (...) is ... end process <label>;`
  - `<label> : block is ... end block <label>;`
  - `<label> : for/if/case ... generate ... end generate <label>;`
- **Generics & ports (`entity` / `component`):**
  - Keep `(` on the same line as `generic` / `port`; place NO declarations on the `generic (` or `port (` line; place closing `);` on its own line aligned with `generic`/`port`.
  - Declare **one generic or port per line** (NEVER multiple identifiers on one port/generic declaration).
  - ALWAYS specify explicit port mode (`in`, `out`, `inout`, `buffer`); avoid default assignments on ports (`port_012`) unless specifically required by the interface contract.
  - Keep port/generic documentation authoritative on `entity`; do NOT duplicate port/generic inline comments in `component` declarations (`component_019`) or `port map`/`generic map` instantiations (`port_map_010`).
- **Signals, constants, variables & types:**
  - Prefer one signal/constant/variable per line (at most 2 per line if tightly coupled, column-aligned). Keep `:=` on the same line as the declaration keyword; align `:` and `:=` across declarative blocks.
  - Avoid default signal/variable initializers in synthesizable RTL unless explicitly required by the target FPGA/ASIC flow (prefer explicit reset logic).
  - For multiline enumerated types and arrays, place the first item after `(` on the next indented line and the closing `);` on its own line.

## 5. Instantiations, Processes & Control Flow
- **Instantiations (`generic map` / `port map`):**
  - ALWAYS use **named association** (`formal => actual`); NEVER use positional generic or port maps (`generic_map_008`, `port_map_008`).
  - Place `generic map (` and `port map (` on separate indented lines below the instance header, one mapping per line, aligned on `=>`, with closing `)` / `);` on its own line.
  - Prefer direct entity instantiation (`u_foo : entity work.foo`) over redundant `component` declarations when target tooling supports it.
- **Processes:**
  - ALWAYS label every `process` (`p_name : process (...) is`) and repeat the label on `end process p_name;` (`process_016`, `process_018`).
  - Keep sensitivity lists compact (or use VHDL-2008 `process (all)` for combinational processes); align multiline sensitivity list closing `)`. Place `begin` on its own line.
  - Separate synchronous (clocked) logic from combinational logic cleanly; assign defaults at the top of combinational processes to prevent inferred latches.
- **Labels:** Require labels on `process`, `block`, and `generate` statements; omit redundant labels on `case`, concurrent assignments, `report`, and procedure calls.
- **`if` / `elsif` / `else` / `end if`:**
  - Start the condition on the same line as `if`/`elsif`; keep `then` at the end of the condition line (never alone on a line).
  - Place NO statements on the same line after `then` or `else`; place `elsif`, `else`, and `end if;` on their own lines.
- **`case` / `when`:**
  - Place NO executable statement on the same line after `=>` (`case_012`); indent branch body on subsequent lines; include `when others =>` for complete coverage.
- **Conditional & selected assignments:**
  - Keep `else` at the end of the preceding waveform line (`when_001`), never at the start of a line; align multiline continuations to the space after `<=` or `(`.
  - In `with <expr> select <target> <=`, keep `when` and its choice aligned on each branch line.
- **Loops, `assert`, `report`, `wait`, `pragma`:**
  - Place NO code after `loop`; place `end loop;` on its own line.
  - Place `report` and `severity` clauses on separate indented lines below `assert` (and `severity` below `report`).
  - Indent synthesis pragmas (`-- synthesis translate_off` / `-- synthesis translate_on`) to enclosing scope with blank-line separation (`pragma_300`, `pragma_400..403`).

## 6. VHDL Lexical Pitfalls for Agents
- `'0'`, `'1'`, `'Z'`, `'U'` are character literals (single quotes); `"0101"` and `x"FF"` are bit-string literals (double quotes).
- Tick `'` is also used for attributes (`clk'event`, `sig'range`, `vec'length`) and qualified expressions (`std_logic'('1')`).
- `\identifier\` is an extended identifier; VHDL-2008 block comments `/* ... */` are **not nestable** (never nest `/* ... */` inside Doxygen blocks).

## 7. Comments & Documentation (Doxygen-LLM Aligned)
**Authoritative rule:** All VHDL documentation comments MUST conform to `Document_Source_Code_in_Doxygen_Style.md`:
- **Delimiters:** Use `--!`, contiguous `--` doc blocks, postfix `--!<`, or VHDL-2008 `/** ... */` / `/**< ... */`.
- **VSG comment alignment:** Indent full-line comments to the enclosing scope (`comment_010`), leave at least 1 space before inline comments (`comment_004`), and leave 1 space after `--` / `--!` / `--!<` (`comment_100`, where `--!` is a built-in exception). Exempt Doxygen `@tag` tokens from VHDL identifier-casing rules.
- **Canonical tags ONLY (18 max):** `@brief`, `@details`, `@param`, `@param[in]`, `@param[out]`, `@param[in,out]`, `@return`, `@retval`, `@satisfies`, `@throws`, `@exception`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@sa`, `@deprecated`. NEVER invent custom HDL tags (`@clock`, `@reset`, `@latency`, `@synthesizable`).
- **Strict `@return` rule:** Use `@return` / `@retval` **ONLY** on VHDL `function` declarations/bodies. **NEVER** emit `@return` or `@retval` on `entity`, `architecture`, `procedure`, `process`, `package`, `package body`, `configuration`, or `component`.
- **Tier 1 (`entity`, `architecture`, `package`, `package body`, `configuration`, `component`, non-trivial `function`, `procedure`, `process`, labeled `generate`):**
  - `@brief` (mandatory, `<= 120` chars): hardware role or subprogram action.
  - `@param[in|out|in,out]` (mandatory for generics, ports, and subprogram parameters with VHDL types/ranges).
  - `@return` (mandatory ONLY on `function`).
  - `@satisfies` (mandatory for active SRS IDs; NEVER reference `[REMOVED]` IDs).
  - `@details` / `@note` / `@warning` (conditional: clock domain, reset polarity/synchronicity, cycle latency, synthesizability, CDC hazards, latch avoidance).
- **Tier 2 (`generic`, `port`, `type`/`subtype`/`record`/`constant`, internal `signal`, trivial helpers):**
  - Concise `@brief` or postfix `--!<` / `/**< ... */` (plus `@satisfies` when applicable); no boilerplate `@details`.

```vhdl
--! @brief Parameterized synchronous up-counter (IEEE 1076-2008).
--! @details Synthesizable RTL on rising_edge(clk_i); synchronous active-low rst_ni overrides en_i; 1-cycle latency.
--! @param[in] G_WIDTH Counter bit width (default 8).
--! @param[in] clk_i Rising-edge system clock.
--! @param[in] rst_ni Synchronous active-low reset.
--! @param[in] en_i Count enable strobe.
--! @param[out] count_o Registered counter output `std_logic_vector(G_WIDTH - 1 downto 0)`.
--! @note Uses ieee.numeric_std unsigned arithmetic; no CDC crossing performed.
--! @satisfies REQ-045
entity sync_counter is
  generic (
    G_WIDTH : positive := 8 --!< Counter output width in bits.
  );
  port (
    clk_i   : in  std_logic;                             --!< Rising-edge clock.
    rst_ni  : in  std_logic;                             --!< Synchronous active-low reset.
    en_i    : in  std_logic;                             --!< Enable increment when '1'.
    count_o : out std_logic_vector(G_WIDTH - 1 downto 0) --!< Registered counter value.
  );
end entity sync_counter;
```
