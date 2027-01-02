# lowRISC Verilog & SystemVerilog Coding Style Guide (LLM-Native)

**Version:** 0.88.0

## 1. Scope & Precedence
- Authoritative Verilog-2001 (IEEE 1364) and SystemVerilog-2017 (IEEE 1800-2017) RTL and testbench style standard for LLM coding agents (derived from lowRISC Verilog Coding Style Guide, Apache-2.0). Prefer SystemVerilog-2017 unless Verilog-2001 compatibility is required.
- Justify any necessary deviation with an inline comment and lint waiver pragma where appropriate.
- **Documentation precedence (CRITICAL):** All symbol documentation (`module`, `interface`, `modport`, `package`, `class`, `function`, `task`, `typedef`, `parameter`, `localparam`, ports, procedural/`generate` blocks) MUST follow `resources/templates/Document_Source_Code_in_Doxygen_Style.md` using `/** ... */` (never nested), `///`, `//!`, or postfix `/**< ... */`/`///<`/`//!<` with ONLY the 18 canonical Doxygen tags (`@brief` `<= 120` chars, `@details`, `@param[in|out|in,out]`, `@return` on non-`void` functions ONLY, `@satisfies <REQ-ID>`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@deprecated`). NEVER apply `@return`/`@retval` to `module`, `interface`, `package`, `task`, `property`, or `checker`.

## 2. File Layout, Formatting & Spacing
- **Extensions & units:** `.sv` / `.v` = standalone compilation units (1 module per file matching filename, e.g., `foo.sv` -> `module foo`, except netlists); `.svh` / `.vh` = `` `include `` headers only.
- **Encoding & line hygiene:** ASCII only, LF (`\n`), POSIX trailing newline, max **100** chars/line (except unbreakable paths), **no tabs**, **no trailing whitespace**.
- **Indentation & wrapping:** 2 spaces per nested paired keyword (`begin/end`, `module/endmodule`, `package/endpackage`, `class/endclass`, `function/endfunction`); 4 spaces for wrapped continuations (or align to opening `(`/`{`); place closing `)`/`}` of multi-line groups on their own line; keep operator placement (line-start vs line-end) consistent per file.
- **`begin` / `end`:** Required whenever a block/statement/case-item wraps across lines; omit ONLY when the entire `;`-terminated statement (or case-item) fits on one line. Put `begin` at end of keyword line, `end` on new line, `end else begin` on one line (exception: labeled `end : a` puts `else begin : b` on next line).
- **Preprocessor indentation:** Left-align branching directives (`` `ifdef ``, `` `ifndef ``, `` `else ``, `` `elsif ``, `` `endif ``) at column 0 even when nested; indent conditional body and non-branching directives (`` `include ``, `` `define ``) normally. Right-align `\` line continuations in multi-line macros (within 100 chars).
- **Spacing rules:**
  - Single space after commas in lists; spaces around binary operators (compact `[WIDTH-1:0]` vector ranges permitted).
  - Space around packed dimensions (`logic [7:0][3:0] data[128][2];`); NO space between adjacent dimensions or between identifier and unpacked/dynamic/associative/queue dimensions (`arr[]`, `q[$]`).
  - Space before `#(...)` on unqualified types/modules (`my_fifo #(.W(4))`), NO space in `::`-qualified names (`my_pkg::cls#(8)`).
  - Block labels: spaces both sides of colon (`begin : foo` / `end : foo`).
  - Case items: NO space before `:`, at least 1 space after `:` (including `default:`).
  - Function/task/macro calls: NO space before `(`.
  - Keywords: space around keywords (except after `(`, at line start, or at line end).
  - **Tabular alignment:** Encouraged for declaration/assignment groups; **mandatory** for port connections in module instantiations (zero spaces before `(` of longest port name; zero spaces inside `(expr)`). Blank lines split alignment tables.
- **Parentheses:** Parenthesize whenever operator precedence is non-obvious; MUST parenthesize ternaries nested in a true branch (`a ? (b ? x : y) : z`; cascaded priority-mux chains `a ? x : b ? y : z` MAY omit parens).
- **Comments:** Use Doxygen blocks (`/** ... */`, `///`, `//!`, postfix `///<`/`//!<`/`/**< ... */`) for symbol documentation per `Document_Source_Code_in_Doxygen_Style.md`; use `//` for implementation comments and boxed `// Section //` functional headers (avoid `//----` bars around loops).

## 3. Naming & Suffixes
| Construct | Style |
| --- | --- |
| `module`, `class`, `package`, `interface`, instances, signals, ports, vars, functions, tasks, named blocks | `lower_snake_case` |
| Tunable module/class/interface `parameter`, derived/tunable `localparam` | `UpperCamelCase` |
| `` `define `` macros, immutable true constants (`localparam` / package `parameter` / fixed opcodes) | `ALL_CAPS` |
| Enum types / other `typedef` types | `lower_snake_case_e` / `lower_snake_case_t` |
| Enum values | `ALL_CAPS` (fixed encodings) or `UpperCamelCase` (arbitrary/FSM states) |

- **Suffixes (concatenate without extra `_`, `_n` first, `_i`/`_o`/`_io` last — e.g., `rst_ni`, `lvds_po`):**
  - `_i` / `_o` / `_io`: module input / output / inout ports.
  - `_n`: active-low signal (all other signals assumed active-high); `_p`/`_n`: differential pair.
  - `_d` / `_q` / `_q2`, `_q3`...: register next-state / 1-cycle registered / N-cycle pipelined signals (`_d`/`_q` need not cross module boundaries).
- **Signals & hierarchy:** Descriptive whole words; NEVER end signals with `_<digit>` (collides with synthesized netlists); never use Verilog/SV or foreign reserved keywords. Prefix related interfaces (`wr_valid_i`, `wr_ready_o`) and secondary clock-domain signals (`dram_*`). Keep identical signal names across hierarchy levels where directly connected.
- **Clocks & resets:** Main clock = `clk` (`clk_i` port); all clocks MUST start with `clk` (`clk_dram`, `clk_axi`). Default reset = active-low asynchronous `rst_n` (`rst_ni` port; domain-specific `rst_<domain>_n`). Prefer `always_ff @(posedge clk or negedge rst_n)` over comma-separated sensitivity.
- **Constants & units:** Declare global constants as typed `parameter` in a `package` (or `` `define `` in `.vh` for Verilog-2001); local constants as typed `localparam`. Suffix unit unless unitless or bits (`FooLengthBytes`, `SYSTEM_CLOCK_HZ`).
- **Macros:** Prefix global macros `<NAMESPACE>__<NAME>`; prefix file-local macros `_<NAME>`, avoid `` `include `` between `` `define `` and `` `undef ``, and ALWAYS `` `undef `` at end of use. NEVER use `` `define `` or `defparam` to parameterize modules.

## 4. Modules, Packages & Types
- **Preferred SV constructs:** `always_comb` (over `always @*`), `logic` (over `reg`/`wire`), typed package `parameter` (over global `` `define ``).
- **Explicit declarations:** Declare ALL signals with explicit types before use (no implicit nets); declare close to first use. Use 4-state `logic` in synthesizable RTL (NEVER 2-state `bit`/`int` in RTL; `wire` allowed for `inout` or `wire [7:0] sum = a + b;` continuous assign — NEVER `logic [7:0] sum = a + b;` as non-synthesizable init). In DV, check 4-state nets for `X` before crossing into 2-state vars.
- **Enums:** Always `typedef enum logic [W-1:0] { ... } name_e;` (never anonymous enums; 4-state storage in RTL).
- **Endianness:** Packed vectors/arrays MUST be little-endian (`[MSB:LSB]`, `MSB >= LSB`). Unpacked arrays MUST be big-endian (`[0:N-1]` or shorthand `[N]`, NEVER `[N-1:0]`).
- **Packages:** Zero cyclic package dependencies. Wildcard `import ip_pkg::*;` allowed ONLY for packages within the SAME IP, placed ONLY in module header or module body (NEVER `$root` / file scope, NEVER foreign IP packages).
- **Module declaration:** Verilog-2001 combined ANSI port header ONLY (never Verilog-95). Opening `(` on `module` line, closing `);` at column 0. Declare clocks FIRST, then resets. Give tunable parameters explicit constraining types (`int unsigned`, `bit`) + defaults, and check constraints with assertions; declare derived parameters as `localparam`.
- **Module instantiation:** Named ports ONLY (`.port(sig)` or same-name `.port`), in declaration order, tabular-aligned, listing ALL ports (explicit `.unused_o()` and tied `.unused_i(8'd0)`). FORBID positional ports, `.*`, `defparam`, and recursive instantiation. Named parameters ONLY (positional allowed solely for an obvious single parameter like width).

## 5. Signal Widths, Arithmetic, Operators & Formatting
- **Explicit widths:** Always size literals (`4'd4`, `8'h00`; exceptions: `'0`/`'1`, `1'b1` on parameterized increments or `Width'(1)`, and literals assigned to integer types). Match port widths explicitly via concatenation/slicing (never rely on implicit extension/truncation).
- **No multi-bit booleans:** NEVER use multi-bit vectors directly in `if (vec)` or `&&`/`||`; compare explicitly (`vec != '0`).
- **Operators:** Use logical (`!`, `&&`, `||`, `==`, `!=`) for boolean conditions; use bitwise (`~`, `&`, `|`, `^`) for data operations (even 1-bit data).
- **Bit slicing & overflow:** Only slice partial ranges (NEVER redundant `a[7:0]` on 8-bit `a`). Watch shift expansion; dropping add/sub carry on assignment or via explicit size cast `4'(cnt_q + 4'h1)` is allowed.
- **Signed arithmetic:** Cast unsigned operands explicitly with `signed'({1'b0, u})` (`$signed` in V-2001) to avoid silent unsigned coercion warnings.
- **Number formatting:** Print hex with `0x%0x`, binary with `0b%0b`, decimal `%0d` (no `0d`); group `> 8`-bit binary/hex literals with `_` (`16'b0010_0011_0000_1101`).

## 6. Sequential, Combinational, FSM, Case & Generate Rules
- **Golden assignment rule:** Sequential (`always_ff`, `always_latch`) -> non-blocking (`<=`) ONLY. Combinational (`always_comb`, `always @*`) -> blocking (`=`) ONLY. NEVER mix `=` and `<=` in one block. Zero `#delay` (including `#0`) in synthesizable RTL.
- **Registers & latches:** Avoid latches (use flops; if unavoidable, use `always_latch` with `<=`). Keep `always_ff` minimal (reset + next-state latch + optional enable); compute next-state logic in separate `always_comb`. Avoid multiple non-blocking assignments to the same bit (use `else if`).
- **Combinational logic:** Prefer `assign` for simple expressions; use `always_comb` (`always @*` in V-2001) with NO manual sensitivity lists; no on-chip tri-state (`Z`) muxing; never infer latches inside functions.
- **Case statements:** Prefer `unique case` (or `case inside` with `?` wildcards; `casez` only for V-2001; NEVER `casex`, NEVER `full_case`/`parallel_case` pragmas). ALWAYS include `default:` and assign every output on every path (either via defaults before `case` + `default: ;` or in every branch + `default:`).
- **No RTL `X` assignments:** NEVER assign `X` as synthesis don't-care in RTL. Define deterministic values and detect invalid conditions via SVAs (`ASSERT_KNOWN` on module outputs except uninitialized memories/FIFOs, qualified `valid |-> !$isunknown(sig)` on gated inputs, `ASSERT_I`/`ASSERT_INIT`/`ASSERT`, and `*_SEC` suffixes in security-critical case/ternary guards). Guard non-power-of-2 dynamic array indexing (`idx < $bits(arr)` or pad to power of 2).
- **FSMs:** Three parts: (1) `typedef enum logic [...] { StIdle, ... } <name>_state_e;`, (2) `always_comb` with default `state_d = state_q;` + default outputs before `unique case (state_q)` and state comments per branch, (3) minimal `always_ff` latching `state_q <= state_d;` with reset only. Prefer 1 FSM per module; prefix states if multiple FSMs exist.
- **Generate constructs:** ALWAYS label every `if`/`else`/`for` generate block in `lower_snake_case` (`begin : block_name`); do NOT wrap in redundant `begin..end` or `generate`/`endgenerate` regions; NEVER use bare floating `begin..end` generate blocks.
- **Synthesizable functions/tasks:** Declare RTL functions `automatic` in package or module with explicit 4-state `logic`-derived argument/return types, input-only arguments (no `output`/`inout`/`ref`), explicit `return result;` (not `fn_name = ...`), full assignment of all locals on every path, and zero non-local signal reads (parameters/constants allowed). Do NOT use `task` in synthesizable RTL.
- **Discouraged/prohibited RTL features:** Avoid `interface` and `alias` in RTL; PROHIBIT hierarchical references in synthesizable RTL (allowed only when macro-guarded out of synthesis, e.g., SVAs).
