# Source-Code Documentation Standard (Doxygen-LLM)

**Version:** 0.86.0

## 1) Primary Objective
Authoritative specification for LLM agents generating, updating, and auditing source-code documentation consumed by automated Doxygen parsers, requirement-traceability tools, and downstream LLM agents.

### Coverage & Comment Syntax
- **Tiered Doxygen Policy (Section 3):** Match documentation depth strictly to symbol tier (Tier 1 vs Tier 2).
- **Tag Taxonomy (Section 4):** Use ONLY the 18 canonical tags listed in Section 4; NEVER invent unlisted tags.
- **Atomic LLM-native syntax:** Write dense, deterministic, parser-safe Markdown inside native Doxygen delimiters:
  - C / C++ / TypeScript / JavaScript / Java / C# / Kotlin / Scala / Swift / PHP: `/** ... */` (or `///`)
  - Python: `"""! ... """` (preferred for Doxygen compatibility) or `""" ... """` (consistent per repository)
  - Rust / Zig: `///` (item docs) and `//!` (module docs)
  - Go: `//` immediately preceding declarations
  - Shell / Ruby / Perl / Elixir / Lua / Haskell: native comment prefix (`##`, `#`, `--`) carrying Doxygen tags
  - **Verilog (`.v`, `.vh`) & SystemVerilog (`.sv`, `.svh`, `.sva`):** `/** ... */`, `///`, `//!`, and postfix `/**< ... */`, `///<`, `//!<`. Cover `module`, `interface`, `modport`, `package`, `class`, `function`, `task`, `typedef`, `parameter`, `localparam`, ports (`input`/`output`/`inout`), procedural blocks (`always`/`always_ff`/`always_comb`/`always_latch`), and `generate` blocks. Apostrophe `'` is literal/cast syntax (`8'h00`, `'0`), not a string delimiter. Block comments `/* ... */` are **not nestable**—never nest them inside Doxygen blocks.
  - **VHDL (`.vhd`, `.vhdl`, IEEE 1076):** `--!`, contiguous `--` doc blocks, postfix `--!<`, and VHDL-2008 `/** ... */` / `/**< ... */`. Cover `entity`, `architecture`, `package`, `package body`, `configuration`, `component`, `process`, `function`, `procedure`, `generic`, `port` (`in`/`out`/`inout`/`buffer`/`linkage`), `type`/`subtype`/`record`/`constant`, and `generate` blocks. Keywords are case-insensitive; `'0'`/`'1'`/`'Z'` are character literals, `clk'event`/`sig'range` are tick attributes, `std_logic'('1')` is a qualified expression, `\...\` is an extended identifier, and VHDL-2008 `/* ... */` comments are **not nestable**.

### Scope Exclusion (Agentic Instruction Markdown)
- **Excluded artifacts:** Doxygen tags (`@brief`, `@details`, `@param`, `@return`, `@satisfies`, or any Section 4 tag) MUST NOT be mandated or inserted in LLM-facing instruction Markdown or harness/CLI system Markdown: `SKILL.md`, prompt and prompt-template Markdown files, `BOOTSTRAP.md`, `IDENTITY.md`, `SOUL.md`, `USER.md`, `AGENTS.md`, and any harness/CLI system Markdown document.
- **Boundary:** Applies even when stored under source directories (e.g., `src/prompts/`, `src/templates/`, `src/resources/`); repository membership alone does not make an instruction document executable code.
- **Required format:** Excluded artifacts use plain structured Markdown with zero Doxygen tags. Remove stray Doxygen blocks on update. Compliance checks MUST NOT flag excluded Markdown files for missing Doxygen tags. Executable source code remains strictly governed by Sections 1–6.

## 2) Language & Format Constraints
- **Format:** Standard Doxygen with Markdown support, parsed deterministically by automated Doxygen/trace parsers.
- **Language:** Strict US English.
- **Target Audience:** Automated Parsers, Static Analysis Tools, and LLM Agents (never human-narrative prose).

## 3) LLM-Native Strategy & Tiered Doxygen Policy
Maximize semantic density so downstream LLM agents can reason, refactor, trace requirements, and test symbols without reading full bodies. Eliminate conversational filler, subjective adjectives, ambiguity, and zero-signal boilerplate.

### Tiered Coverage Rules
1. **Tier 1 — Exported/public symbols, APIs, classes, structs, modules, entities, interfaces, packages, and non-trivial functions/methods:**
   - `@brief` (mandatory): single-line technical action summary (`<= 120` chars).
   - `@param` / `@param[in]` / `@param[out]` / `@param[in,out]` (mandatory when parameters exist): in dynamic languages (Python, JS) include explicit `{type}`; in static languages (C++, TS, Rust, Go, Java, Verilog, SystemVerilog, VHDL) rely on the signature and state domain/width/direction constraints (optional `{type}` allowed if non-redundant or required by repository style). Use `[out]` / `[in,out]` on mutated pointers/references and output/inout ports.
   - `@return` / `@retval` (mandatory ONLY on value-returning functions/methods): omit for `void`, constructors, classes, interfaces, enums, type declarations, Verilog/SystemVerilog `module`/`interface`/`package`/`task`/`property`/`checker`, and VHDL `entity`/`architecture`/`package`/`package body`/`configuration`/`component`/`procedure`/`process`.
   - `@throws` / `@exception` (mandatory whenever the symbol can raise/throw or return a typed error state).
   - `@satisfies` (mandatory whenever implementing or verifying active SRS IDs; NEVER reference tombstoned `[REMOVED]` IDs).
   - `@details` (conditional): include ONLY for non-obvious algorithms, invariants, hardware clock/reset/latency semantics, complexity `> O(1)`, or non-obvious side effects; keep concise (`<= 3` dense sentences).
2. **Tier 2 — Types, interfaces, enums, constants, config fields, ports/generics/parameters, and trivial private helpers:**
   - `@brief` (mandatory, `<= 120` chars) + `@satisfies` (when applicable) + optional postfix `///<` / `//!<` / `--!<` / `/**< ... */`.
   - Do NOT add verbose `@details`, `@return`, or filler tags on Tier 2 items.
3. **Forbidden Mechanical Boilerplate:**
   - NEVER emit zero-signal filler such as `"compile-time only and introduces no runtime cost"`, `"Runtime is O(1). No external state is mutated."`, `"Access complexity is O(1)."`, or `"No external state is mutated."` on trivial declarations.

### Construct-to-Tier Mapping (HDL / RTL)
| Language | Tier 1 Constructs | Tier 2 Constructs |
| --- | --- | --- |
| **Verilog / SystemVerilog** | `module`, `interface`, `package`, `class`, non-trivial `function`/`task`, SVA `property`/`checker` | `parameter`/`localparam`, ports (`input`/`output`/`inout`), `typedef`/`struct`/`enum`, `` `define `` macros, trivial helpers |
| **VHDL** | `entity`, `architecture`, `package`, `package body`, `configuration`, `component`, non-trivial `function`, `procedure`, `process`, labeled `generate` | `generic`, `port` (`in`/`out`/`inout`/`buffer`), `type`/`subtype`/`record`/`constant`, internal `signal`, trivial helpers |

## 4) Tag Taxonomy (18 Canonical Tags Only)
Use ONLY these **18 canonical tags** (`@tag` or `\tag`). Missing a mandatory Tier 1/2 tag is a compliance failure. NEVER invent custom tags (e.g., `@clock`, `@reset`, `@latency`, `@complexity`, `@side_effect`).

### A. Core Tags (8)
- `@brief`: mandatory on all Tier 1 & Tier 2 symbols; single-line technical description (`<= 120` chars).
- `@details`: conditional on Tier 1 for non-obvious logic, invariants, complexity `> O(1)`, side effects, or RTL clock/reset/latency semantics (`<= 3` dense sentences).
- `@param`, `@param[in]`, `@param[out]`, `@param[in,out]`: mandatory per parameter/generic/port on Tier 1; use `[out]`/`[in,out]` on mutated outputs.
- `@return`, `@retval`: mandatory on non-void Tier 1 functions/methods only.

### B. Context-Mandatory Tags (3)
- `@satisfies`: mandatory when implementing or verifying active SRS requirement IDs (e.g., `@satisfies REQ-026, REQ-045`). MUST reference active IDs only (including `[UNIMPLEMENTED]` once implemented); NEVER reference tombstoned `[REMOVED]` IDs. Supports automated traceability tools (including repeatable `--include-file <PATH>` for explicitly authorized non-source files).
- `@exception`, `@throws`: mandatory when raising/throwing exceptions or returning typed error states; list exact error types.

### C. Optional Semantic-Enrichment Tags (7)
Use only for non-obvious constraints:
- `@pre`: invocation preconditions.
- `@post`: post-execution state guarantees.
- `@warning`: critical usage hazards (e.g., non-thread-safe, destructive I/O, CDC hazard). NEVER use `@warning` for positive guarantees (use `@note` instead).
- `@note`: vital constraints, thread-safety guarantees, or synthesis/lint notes.
- `@see`, `@sa`: cross-links to related symbols.
- `@deprecated`: deprecation notice and replacement symbol.

## 5) Operational Rules
1. **Update Imperative:** On every signature, behavior, side-effect, or requirement change, update associated Doxygen blocks immediately and remove `@satisfies` links to `[REMOVED]` IDs; verify zero dangling/tombstoned links via automated trace checks (passing `--include-file <PATH>` when authorized).
2. **Parser-First Compliance:** Record complexity, side effects, clock domain, reset polarity/synchronicity, latency, and synthesizability inside `@details` or `@note`—NEVER via custom tags (`@clock`, `@reset`, `@latency`, `@complexity`, `@side_effect`).
3. **Style-Guide Precedence:** This Doxygen-LLM standard is authoritative for source-code doc comments; language style guides MUST be interpreted compatibly with these delimiters and tags.

### Verilog / SystemVerilog Tag Mapping
Use ONLY the 18 canonical tags from Section 4 for IEEE 1364 (Verilog) and IEEE 1800 (SystemVerilog):

| Canonical Tag(s) | Verilog / SystemVerilog Usage |
| --- | --- |
| `@brief` / `@details` | Hardware role, synthesizability, clock domain, reset strategy/polarity (sync/async, active-high/low), cycle latency, and `always_ff` vs `always_comb`/`always_latch` semantics. |
| `@param[in]` / `@param[out]` / `@param[in,out]` | Module ports, `parameter`/`localparam`, and `function`/`task` args with direction and bit width (e.g., `[WIDTH-1:0]`). |
| `@return` / `@retval` | **ONLY** for non-`void` `function` declarations. **NEVER** use `@return` or `@retval` on `module`, `task`, or `interface`. |
| `@satisfies` | Active SRS requirement IDs only (never tombstoned `[REMOVED]` IDs). |
| `@pre` / `@post` / `@warning` / `@note` / `@see` / `@deprecated` | Reset/timing preconditions, CDC risks, bit-width/overflow bounds, latch-avoidance/synthesis notes, related modules, deprecations. |

### VHDL Tag Mapping
Use ONLY the 18 canonical tags from Section 4 for IEEE 1076 (VHDL):

| Canonical Tag(s) | VHDL Usage |
| --- | --- |
| `@brief` / `@details` | Hardware role, synthesizability, clock domain, reset polarity/synchronicity, cycle latency, and clocked vs combinational `process`/`generate` semantics. |
| `@param[in]` / `@param[out]` / `@param[in,out]` | Entity `generic` constants, `port` signals (`in`/`out`/`inout`/`buffer`), and `function`/`procedure` parameters with VHDL types and vector ranges. |
| `@return` / `@retval` | **ONLY** on `function` declarations/bodies. **NEVER** use `@return` or `@retval` on `entity`, `architecture`, `procedure`, `process`, `package`, `package body`, `configuration`, or `component`. |
| `@satisfies` | Active SRS requirement IDs only (never tombstoned `[REMOVED]` IDs). |
| `@pre` / `@post` / `@warning` / `@note` / `@see` / `@deprecated` | Reset/timing preconditions, CDC hazards, range invariants, latch-avoidance/synthesis notes, related entities/packages, deprecations. |

## 6) Compact Multi-Language Examples
All examples strictly use Section 4 canonical tags only.

### C++
```cpp
/**
 * @brief Validates user credentials against local cache.
 * @details Constant-time SHA-256 comparison; short-circuits on empty fields.
 * @pre u.password_hash must be non-empty.
 * @param[in] u Target user entity.
 * @return True on match; false on mismatch or cache miss.
 * @throws AuthError If hashing service is unreachable.
 * @satisfies REQ-012, NFR-001
 * @note Thread-safe for concurrent read calls.
 * @see User::login
 */
bool check_user(const User& u);
```

### Python
```python
def process_telemetry(data: dict[str, float], threshold: int = 10) -> list[float]:
    """!
    @brief Filters and normalizes input telemetry stream.
    @details Drops 'legacy_*' keys and applies Z-score normalization in O(N) time; logs warning if >50% keys drop.
    @pre data must be non-empty.
    @param data {dict[str, float]} Raw sensor payload.
    @param threshold {int} Noise cutoff (default 10).
    @return {list[float]} Normalized values in [0.0, 1.0].
    @throws ValueError If standard deviation is zero.
    @satisfies REQ-041
    @note Does not mutate input dictionary.
    """
    ...
```

### TypeScript
```ts
/**
 * @brief Normalized configuration record for static checks.
 * @satisfies DES-004
 */
export interface StaticCheckConfig {
  readonly enabled: boolean;
  readonly timeoutMs: number;
}

/**
 * @brief Parses CLI config JSON and validates required keys.
 * @details Strips comments, parses JSON, and enforces schema defaults in O(N) time.
 * @param raw Raw UTF-8 config file content.
 * @return Validated immutable configuration object.
 * @throws ConfigError On invalid JSON or missing required keys.
 * @satisfies REQ-005
 */
export function parseConfig(raw: string): StaticCheckConfig { /* ... */ }
```

### Rust
```rust
/// @brief Computes bounded token count for UTF-8 source text.
/// @details Uses cached BPE encoder in O(N) time without intermediate heap buffers.
/// @param input UTF-8 text slice to measure.
/// @return Exact token count or encoding error.
/// @satisfies REQ-018, NFR-002
pub fn count_tokens(input: &str) -> Result<usize, TokenError> { /* ... */ }
```

### Go
```go
// @brief Resolves canonical project root containing .usereq.conf.
// @details Walks ancestor directories lexically in O(D) depth without following external symlinks.
// @param startPath Candidate directory path.
// @return Canonical project base path or ErrNotFound.
// @satisfies REQ-003
func ResolveProjectBase(startPath string) (string, error) { /* ... */ }
```

### Verilog
```verilog
/**
 * @brief Synchronous up-counter with active-high reset and enable (IEEE 1364).
 * @details Synthesizable sequential RTL on posedge clk; synchronous active-high rst overrides en; 1-cycle update; wraps modulo 2^WIDTH.
 * @pre clk must be free-running during reset assertion.
 * @param[in] WIDTH Counter bit width (default 8).
 * @param[in] clk Rising-edge system clock.
 * @param[in] rst Synchronous active-high reset.
 * @param[in] en Count enable strobe.
 * @param[out] count Registered counter output `[WIDTH-1:0]`.
 * @satisfies REQ-041
 */
module sync_counter #(
  parameter WIDTH = 8 ///< Counter output width in bits.
) (
  input  wire             clk,   ///< Rising-edge clock.
  input  wire             rst,   ///< Synchronous active-high reset.
  input  wire             en,    ///< Enable increment when high.
  output reg  [WIDTH-1:0] count  ///< Registered counter value.
);
  always @(posedge clk) begin
    if (rst)     count <= {WIDTH{1'b0}};
    else if (en) count <= count + 1'b1;
  end
endmodule
```

### SystemVerilog
```systemverilog
/// @brief Computes saturating increment for an unsigned 8-bit bus value (IEEE 1800).
/// @details Pure combinational helper; synthesizable; zero-cycle update.
/// @param[in] val Current unsigned 8-bit value.
/// @return Incremented value saturated at 8'hFF.
/// @satisfies REQ-042
function automatic logic [7:0] sat_inc(input logic [7:0] val);
  return (val == 8'hFF) ? 8'hFF : (val + 8'd1);
endfunction

/**
 * @brief Pipelined valid-ready stage with active-low async reset (IEEE 1800).
 * @details Synthesizable single-stage register slice using always_ff and always_comb on posedge clk; async active-low rst_n; 1-cycle output delay.
 * @param[in] DATA_W Payload bit width (default 8).
 * @param[in] clk Rising-edge clock.
 * @param[in] rst_n Asynchronous active-low reset.
 * @param[in] in_valid Upstream valid strobe.
 * @param[in] in_data Upstream payload `[DATA_W-1:0]`.
 * @param[out] out_valid Registered valid output.
 * @param[out] out_data Registered payload output `[DATA_W-1:0]`.
 * @note Defaults in always_comb prevent inferred latches; no CDC crossing performed.
 * @satisfies REQ-043
 */
module valid_stage #(
  parameter int DATA_W = 8
) (
  input  logic              clk,
  input  logic              rst_n,
  input  logic              in_valid,
  input  logic [DATA_W-1:0] in_data,
  output logic              out_valid,
  output logic [DATA_W-1:0] out_data
);
  localparam logic [DATA_W-1:0] RESET_VAL = '0; ///< Reset payload constant.
  logic next_valid;
  always_comb next_valid = in_valid;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_valid <= 1'b0;
      out_data  <= RESET_VAL;
    end else begin
      out_valid <= next_valid;
      if (in_valid) out_data <= in_data;
    end
  end
endmodule
```

### VHDL
```vhdl
--! @brief Computes saturating unsigned increment (IEEE 1076-2008).
--! @details Pure combinational helper; synthesizable; zero-cycle update.
--! @param[in] cur_i Current unsigned counter value.
--! @return Incremented value saturated at all-ones.
--! @satisfies REQ-044
function sat_inc(cur_i : unsigned) return unsigned is
  constant C_MAX : unsigned(cur_i'range) := (others => '1');
begin
  if cur_i = C_MAX then
    return C_MAX;
  end if;
  return cur_i + 1;
end function sat_inc;

/**
 * @brief Parameterized synchronous counter in VHDL-2008.
 * @details Synthesizable sequential RTL on rising_edge(clk_i); synchronous active-low rst_ni; 1-cycle update.
 * @param[in] G_WIDTH Counter bit width (default 8).
 * @param[in] clk_i Rising-edge system clock.
 * @param[in] rst_ni Synchronous active-low reset.
 * @param[in] en_i Count enable strobe.
 * @param[out] count_o Registered counter value `std_logic_vector(G_WIDTH - 1 downto 0)`.
 * @note Uses numeric_std unsigned arithmetic; no CDC crossing performed.
 * @satisfies REQ-045
 */
entity sync_counter is
  generic (
    G_WIDTH : positive := 8 --!< Counter output width in bits.
  );
  port (
    clk_i   : in  std_logic;                             --!< Rising-edge clock.
    rst_ni  : in  std_logic;                             --!< Synchronous active-low reset.
    en_i    : in  std_logic;                             --!< Enable increment when '1'.
    count_o : out std_logic_vector(G_WIDTH - 1 downto 0) /**< Registered counter value. */
  );
end entity sync_counter;
```
