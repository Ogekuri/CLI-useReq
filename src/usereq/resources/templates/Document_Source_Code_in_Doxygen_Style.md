# Source-Code Documentation Standard (Doxygen-LLM)

## 1) Primary Objective
This standard governs generating, updating, and maintaining source-code documentation consumed by **Doxygen parsers** (`cli-usereq` / `doxygen_parser.py`) and **downstream LLM Agents**.

Coverage and syntax rules:
- **Public / exportable symbols** (public functions, methods, classes, structs, interfaces, traits, exported types/constants, modules): MUST carry full **Mandatory** and applicable **Context-Mandatory** tags from Section 4.
- **Internal / private helpers**: MUST carry at least `@brief` plus `@satisfies` (when implementing an SRS requirement), and SHOULD include `@param`/`@return`/`@throws` when non-trivial.
- **Atomic syntax**: write machine-interpretable Markdown inside language-native Doxygen comment blocks (`/** ... */`, `///`, `//!`, `--!`, `--`, `"""! ... """`, or `""" ... """`, plus postfix notes `///<`, `//!<`, `--!<`, `/**< ... */` on ports, generics, parameters, and struct/record/type fields).
- **HDL construct coverage (Verilog / SystemVerilog)**: apply comments to `module`, `interface`, `modport`, `package`, `class`, `function`, `task`, `typedef`, `parameter`, `localparam`, ports (`input`/`output`/`inout`), procedural blocks (`always`/`always_ff`/`always_comb`/`always_latch`), and `generate` blocks. Block comments `/* ... */` are **not nestable** in Verilog or SystemVerilog—never nest them inside Doxygen blocks.
- **HDL construct coverage (VHDL — IEEE 1076)**: apply comments (`--!`, contiguous `--` doc blocks, postfix `--!<`, and VHDL-2008 `/** ... */` / `/**< ... */`) to `entity`, `architecture`, `package`, `package body`, `configuration`, `component`, `process`, `function`, `procedure`, `generic`, `port` (`in`/`out`/`inout`/`buffer`/`linkage`), `type`/`subtype`/`record`/`constant`, and `generate` blocks. VHDL keywords are case-insensitive; character literals (`'0'`, `'1'`, `'Z'`), tick attributes (`clk'event`, `sig'range`), qualified expressions (`std_logic'('1')`), and extended identifiers (`\...\`) are not string/comment delimiters, and VHDL-2008 `/* ... */` comments are **not nestable**.

### Scope Exclusion (Agentic Instruction Markdown)
- **Excluded artifacts**: Doxygen tags MUST NOT be applied to LLM-facing instruction Markdown: `SKILL.md`, prompt and prompt-template files, `BOOTSTRAP.md`, `IDENTITY.md`, `SOUL.md`, `USER.md`, `AGENTS.md`, and harness/CLI system Markdown.
- **Boundary**: this exclusion holds even when stored under repository source directories (e.g., `src/prompts/`, `src/templates/`); repository membership alone does not make an instruction document a code component.
- **Required format** for excluded artifacts: plain structured Markdown (purpose, contract, procedure, validation); remove Doxygen-tag blocks if present. Compliance checks MUST NOT flag excluded Markdown files for missing Doxygen tags.

## 2) Language & Format Constraints
- **Format**: Standard Doxygen with Markdown support, parsed by `cli-usereq` (`doxygen_parser.py`).
- **Language**: English (US English).
- **Target Audience**: Automated Parsers, Static Analysis Tools, and LLM Agents.

## 3) LLM-Native Documentation Strategy
Formulate source documentation as high-density semantic metadata so an LLM can refactor, extend, trace requirements, or generate tests without reading full function bodies:
- **Avoid**: conversational filler ("This function basically..."), subjective adjectives, ambiguity.
- **Enforce**: explicit types, complexity, side effects, error conditions, and `@satisfies` requirement linkage.

## 4) Tag Taxonomy (Supported by `doxygen_parser.py`)
Use ONLY tags recognized by the parser (`@tag` or `\tag`). Missing a **Mandatory** tag on a public/exportable symbol is a compliance failure.

### A. Mandatory Tags (Every public/exportable symbol)
- **`@brief`**: single-line technical description of the symbol's action.
- **`@details`**: high-density logical summary covering critical algorithmic behavior, Time/Space complexity (e.g., `Complexity: O(n log n)`), and side effects (e.g., `Side effects: mutates cache`).
- **`@param`** / **`@param[in]`** / **`@param[out]`** / **`@param[in,out]`**: required for every parameter. Include explicit types in dynamic languages (e.g., `{Dict[str, Any]}`) and `[out]`/`[in,out]` when references/pointers are mutated.
- **`@return`** (or **`@retval`**): required for every non-void/value-returning symbol; describe returned structure or specific values.

### B. Context-Mandatory Tags (Required when condition holds)
- **`@satisfies`**: **MANDATORY** for every public/exportable symbol (and relevant internal helper or test) implementing or verifying one or more active SRS requirements (e.g., `@satisfies REQ-026, REQ-045`). MUST reference only active requirement IDs (including `[UNIMPLEMENTED]` once implemented); NEVER reference tombstoned `[REMOVED]` IDs. Drives automated traceability in `cli-usereq trace` (including repeatable `--include-file <PATH>` for explicitly authorized non-source files) and `REFERENCES.md`.
- **`@exception`** (or **`@throws`**): MANDATORY when the symbol can raise/throw an exception or return a typed error state.

### C. Optional Tags (Semantic Enrichment)
- **`@pre`**: pre-conditions required before invocation.
- **`@post`**: post-conditions / state guarantees after execution.
- **`@warning`**: critical usage hazards (e.g., non-thread-safe, destructive I/O).
- **`@note`**: vital implementation constraints, complexity notes, or edge-case behavior.
- **`@see`** (or **`@sa`**): cross-links to related symbols.
- **`@deprecated`**: deprecation notice and replacement symbol.

## 5) Operational Rules
1. **Update Imperative & Active Lifecycle**: update associated Doxygen blocks immediately whenever code signatures, behavior, side effects, or satisfied requirement IDs change; remove `@satisfies` references to tombstoned `[REMOVED]` IDs and verify zero dangling or tombstoned links via `cli-usereq trace --json` (passing `--include-file <PATH>` where explicitly authorized).
2. **Parser-First Compliance**: never invent non-standard tags (such as `@complexity`, `@side_effect`, `@clock`, `@reset`, or `@latency`); record complexity, side effects, clock/reset semantics, latency, and synthesizability inside `@details` or `@note` so `doxygen_parser.py` extracts them cleanly.
3. **Python Docstring Convention**: `doxygen_parser.py` accepts both `"""! ... """` (Doxygen-explicit) and standard `""" ... """`. Prefer `"""! ... """` when standard Doxygen compatibility is also desired; keep style consistent per repository.

### Verilog / SystemVerilog Tag Mapping
Use ONLY the 18 canonical tags from Section 4 when documenting IEEE 1364 (Verilog) and IEEE 1800 (SystemVerilog) RTL or verification code:

| Canonical Tag(s) | Verilog / SystemVerilog Usage |
| --- | --- |
| `@brief` / `@details` | Hardware role, synthesizability, clock domain, reset strategy/polarity (sync/async, active-high/low), latency in clock cycles, and sequential (`always_ff`) vs combinational (`always_comb`/`always_latch`) semantics. |
| `@param[in]` / `@param[out]` / `@param[in,out]` | Module ports, `parameter`/`localparam` values, and `function`/`task` arguments; state direction and bit width when relevant (e.g., `[WIDTH-1:0]`). |
| `@return` / `@retval` | **ONLY** for non-`void` `function` declarations. **NEVER** use `@return` or `@retval` on `module`, `task`, or `interface`. |
| `@satisfies` | Active SRS requirement IDs only (never tombstoned `[REMOVED]` IDs). |
| `@pre` / `@post` / `@warning` / `@note` / `@see` / `@deprecated` | Reset/timing preconditions, CDC risks, bit-width/overflow constraints, synthesis/lint notes (e.g., unintended-latch avoidance), related modules, or deprecations. |

### VHDL Tag Mapping
Use ONLY the 18 canonical tags from Section 4 when documenting IEEE 1076 (VHDL) RTL, packages, or testbenches:

| Canonical Tag(s) | VHDL Usage |
| --- | --- |
| `@brief` / `@details` | Hardware role, synthesizability, clock domain, reset polarity/synchronicity, latency in cycles, and clocked vs combinational `process` or `generate` semantics. |
| `@param[in]` / `@param[out]` / `@param[in,out]` | Entity `generic` constants, `port` signals (`in`/`out`/`inout`/`buffer`), and `function`/`procedure` parameters with VHDL types and vector ranges (e.g., `std_logic_vector(G_WIDTH - 1 downto 0)`). |
| `@return` / `@retval` | **ONLY** on `function` declarations/bodies. **NEVER** use `@return` or `@retval` on `entity`, `architecture`, `procedure`, `process`, `package`, `package body`, `configuration`, or `component`. |
| `@satisfies` | Active SRS requirement IDs only (never tombstoned `[REMOVED]` IDs). |
| `@pre` / `@post` / `@warning` / `@note` / `@see` / `@deprecated` | Reset/timing preconditions, CDC hazards, bit-width/range invariants, latch-avoidance or synthesis notes, related entities/packages, or deprecations. |

## 6) Compact Multi-Language Examples

### C++
```cpp
/**
 * @brief Validates user credentials against local cache.
 * @details Constant-time SHA-256 hash comparison; short-circuits on empty fields.
 * Complexity: O(1). Side effects: none (read-only).
 * @pre Input UserStruct must be initialized with non-null password_hash.
 * @param[in] u {UserStruct} Target user entity to validate.
 * @return {bool} True if credentials match; false on mismatch or cache miss.
 * @throws {AuthError} If hashing service is unreachable.
 * @satisfies REQ-012, NFR-001
 * @warning Thread-safe for concurrent read calls.
 */
bool check_user(const UserStruct& u);
```

### Python
```python
def process_telemetry(data: dict[str, float], threshold: int = 10) -> list[float]:
    """!
    @brief Filters and normalizes input telemetry stream.
    @details Applies Z-score normalization and drops keys prefixed with 'legacy_'.
    Complexity: O(N) over input keys. Side effects: logs warning if >50% of keys are dropped.
    @pre data must be non-empty.
    @param data {dict[str, float]} Raw sensor telemetry payload.
    @param threshold {int} Noise cutoff value (default 10).
    @return {list[float]} Normalized values in [0.0, 1.0].
    @throws {ValueError} If standard deviation is zero.
    @satisfies REQ-041
    @note Preserves input dictionary without mutation.
    """
    ...
```

### TypeScript
```ts
/**
 * @brief Parses CLI config JSON and validates required keys.
 * @details Strips comments, parses JSON, and enforces schema defaults. Complexity: O(N).
 * @param raw {string} Raw UTF-8 config file content.
 * @return {Config} Validated immutable configuration object.
 * @throws {ConfigError} On invalid JSON or missing required directory keys.
 * @satisfies REQ-005
 */
export function parseConfig(raw: string): Config { /* ... */ }
```

### Rust
```rust
/// @brief Computes bounded token count for UTF-8 source text.
/// @details Uses cached BPE encoder without allocating intermediate buffers. Complexity: O(N).
/// @param input {&str} UTF-8 text slice to measure.
/// @return {Result<usize, TokenError>} Exact token count or encoding error.
/// @satisfies REQ-018, NFR-002
pub fn count_tokens(input: &str) -> Result<usize, TokenError> { /* ... */ }
```

### Go
```go
// @brief Resolves canonical project root containing .usereq.conf.
// @details Walks lexical path without following external symlinks. Complexity: O(D) depth.
// @param startPath {string} Candidate directory path.
// @return {string, error} Canonical project base or ErrNotFound.
// @satisfies REQ-003
func ResolveProjectBase(startPath string) (string, error) { /* ... */ }
```

### Verilog
```verilog
/**
 * @brief Synchronous up-counter with active-high reset and enable (IEEE 1364).
 * @details Synthesizable sequential RTL. Clock domain: clk (posedge). Reset: synchronous, active-high.
 * Latency: 1 clock cycle from en assertion to count update. Wraps modulo 2^WIDTH.
 * @pre clk must be free-running during reset assertion.
 * @param[in] WIDTH {parameter integer} Counter bit width (default 8).
 * @param[in] clk {1-bit} Rising-edge system clock.
 * @param[in] rst {1-bit} Synchronous active-high reset.
 * @param[in] en {1-bit} Count enable.
 * @param[out] count {[WIDTH-1:0]} Current registered counter value.
 * @warning All state updates occur inside always @(posedge clk); synchronous reset overrides en.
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
        if (rst)
            count <= {WIDTH{1'b0}};
        else if (en)
            count <= count + 1'b1;
    end
endmodule
```

### VHDL
```vhdl
--! @brief Computes saturating unsigned increment (IEEE 1076-2008).
--! @details Pure combinational helper function. Synthesizable; zero latency.
--! @param[in] cur_i {unsigned} Current unsigned counter value.
--! @return {unsigned} Incremented value saturated at all-ones.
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
 * @details Synthesizable sequential RTL. Clock domain: clk_i (rising_edge).
 * Reset: synchronous, active-low (rst_ni = '0'). Latency: 1 clock cycle.
 * @param[in] G_WIDTH {positive} Counter bit width (default 8).
 * @param[in] clk_i {std_logic} Rising-edge system clock.
 * @param[in] rst_ni {std_logic} Synchronous active-low reset.
 * @param[in] en_i {std_logic} Count enable strobe.
 * @param[out] count_o {std_logic_vector(G_WIDTH - 1 downto 0)} Registered counter value.
 * @note Uses numeric_std unsigned arithmetic; no CDC crossing performed.
 * @satisfies REQ-045
 */
entity sync_counter is
    generic (
        G_WIDTH : positive := 8 --!< Counter output width in bits.
    );
    port (
        clk_i   : in  std_logic;                                --!< Rising-edge clock.
        rst_ni  : in  std_logic;                                --!< Synchronous active-low reset.
        en_i    : in  std_logic;                                --!< Enable increment when '1'.
        count_o : out std_logic_vector(G_WIDTH - 1 downto 0)    /**< Registered counter value. */
    );
end entity sync_counter;
```

### SystemVerilog
```systemverilog
/// @brief Computes saturating increment for an unsigned bus value (IEEE 1800).
/// @details Pure combinational helper function. Synthesizable; zero latency.
/// @param[in] val {logic [7:0]} Current unsigned 8-bit value.
/// @return {logic [7:0]} Incremented value saturated at 8'hFF.
/// @satisfies REQ-042
function automatic logic [7:0] sat_inc(input logic [7:0] val);
    return (val == 8'hFF) ? 8'hFF : (val + 8'd1);
endfunction

/**
 * @brief Pipelined valid-ready stage with active-low async reset (IEEE 1800).
 * @details Synthesizable single-stage register slice using always_ff and always_comb.
 * Clock domain: clk (posedge). Reset: asynchronous, active-low (rst_n). Latency: 1 cycle.
 * @param[in] DATA_W {parameter int} Payload bit width (default 8).
 * @param[in] clk {logic} Rising-edge clock.
 * @param[in] rst_n {logic} Asynchronous active-low reset.
 * @param[in] in_valid {logic} Upstream valid strobe.
 * @param[in] in_data {logic [DATA_W-1:0]} Upstream payload.
 * @param[out] out_valid {logic} Registered valid output.
 * @param[out] out_data {logic [DATA_W-1:0]} Registered payload output.
 * @note Uses always_comb defaults to avoid inferred latches; no CDC crossing performed.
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

    always_comb begin
        next_valid = in_valid;
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_valid <= 1'b0;
            out_data  <= RESET_VAL;
        end else begin
            out_valid <= next_valid;
            if (in_valid)
                out_data <= in_data;
        end
    end
endmodule
```

### VHDL
```vhdl
--! @brief Computes saturating unsigned increment (IEEE 1076-2008).
--! @details Pure combinational helper function. Synthesizable; zero latency.
--! @param[in] cur_i {unsigned} Current unsigned counter value.
--! @return {unsigned} Incremented value saturated at all-ones.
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
 * @details Synthesizable sequential RTL. Clock domain: clk_i (rising_edge).
 * Reset: synchronous, active-low (rst_ni = '0'). Latency: 1 clock cycle.
 * @param[in] G_WIDTH {positive} Counter bit width (default 8).
 * @param[in] clk_i {std_logic} Rising-edge system clock.
 * @param[in] rst_ni {std_logic} Synchronous active-low reset.
 * @param[in] en_i {std_logic} Count enable strobe.
 * @param[out] count_o {std_logic_vector(G_WIDTH - 1 downto 0)} Registered counter value.
 * @note Uses numeric_std unsigned arithmetic; no CDC crossing performed.
 * @satisfies REQ-045
 */
entity sync_counter is
    generic (
        G_WIDTH : positive := 8 --!< Counter output width in bits.
    );
    port (
        clk_i   : in  std_logic;                                --!< Rising-edge clock.
        rst_ni  : in  std_logic;                                --!< Synchronous active-low reset.
        en_i    : in  std_logic;                                --!< Enable increment when '1'.
        count_o : out std_logic_vector(G_WIDTH - 1 downto 0)    /**< Registered counter value. */
    );
end entity sync_counter;
```

## 7) Minimal Agent-Focused Reference
- Keep this guide strictly parser-first and policy-focused.
- Exclude generic Doxygen tutorial prose that does not change repository behavior or parser output.
