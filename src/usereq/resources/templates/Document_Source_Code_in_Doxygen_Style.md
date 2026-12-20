# Source-Code Documentation Standard (Doxygen-LLM)

## 1) Primary Objective
This standard governs generating, updating, and maintaining source-code documentation consumed by **Doxygen parsers** (`cli-usereq` / `doxygen_parser.py`) and **downstream LLM Agents**.

Coverage and syntax rules:
- **Public / exportable symbols** (public functions, methods, classes, structs, interfaces, traits, exported types/constants, modules): MUST carry full **Mandatory** and applicable **Context-Mandatory** tags from Section 4.
- **Internal / private helpers**: MUST carry at least `@brief` plus `@satisfies` (when implementing an SRS requirement), and SHOULD include `@param`/`@return`/`@throws` when non-trivial.
- **Atomic syntax**: write machine-interpretable Markdown inside language-native Doxygen comment blocks (`/** ... */`, `///`, `"""! ... """`, or `""" ... """`).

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
2. **Parser-First Compliance**: never invent non-standard tags (such as `@complexity` or `@side_effect`); record complexity and side effects inside `@details` or `@note` so `doxygen_parser.py` extracts them cleanly.
3. **Python Docstring Convention**: `doxygen_parser.py` accepts both `"""! ... """` (Doxygen-explicit) and standard `""" ... """`. Prefer `"""! ... """` when standard Doxygen compatibility is also desired; keep style consistent per repository.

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

## 7) Minimal Agent-Focused Reference
- Keep this guide strictly parser-first and policy-focused.
- Exclude generic Doxygen tutorial prose that does not change repository behavior or parser output.
