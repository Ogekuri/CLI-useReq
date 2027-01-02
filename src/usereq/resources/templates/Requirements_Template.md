# {{project name}} Requirements

**Version:** 0.88.0
<!-- Drafting note: replace `{{project name}}` with the target project name and omit this Version/comment block when instantiating a project's `usereq/docs/REQUIREMENTS.md`. -->

## 1. Introduction

### 1.1 Document Rules
All SRS authoring and updates MUST satisfy these rules (LLM-native, normative SRS):
- **Language & audience:** Strict US English; high semantic density for LLM agents and automated parsers; zero conversational filler.
- **RFC 2119 keywords:** Use ONLY `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, `MAY` (NEVER `"shall"`).
- **Heading & metadata layout:** Line 1 MUST be `# {{project name}} Requirements`. NEVER add YAML front matter, manual `Evidence Matrix` / symbol-mapping tables, or in-document revision history (use git history / `CHANGELOG.md`). Omit a Table of Contents unless auto-generated and minimal. Maximum heading depth is 3 (`###`).
- **Atomic requirement bullets:** In requirement sections, every bullet MUST start with a unique, stable bold ID (`- **REQ-001**: ...`), express one atomic, testable sentence (`<= 35` words), and split compound behaviors into separate IDs.
- **Structured parent-attached tables:** Exit codes, CLI flag matrices, schemas, and state transitions MAY attach directly beneath one owning requirement ID instead of fragmenting into micro-IDs.
- **ID stability & renumbering:** NEVER manually renumber, reuse, or repurpose an ID. Reorganize structure preserving IDs via the reorganization workflow; renumber deterministically ONLY via the dedicated renumbering workflow (`req-renumber` / `/req-renumber`), which emits an `old -> new` map and migrates `@satisfies` annotations in code and tests.
- **Prefix consistency:** Default prefixes are `PRJ`, `CTN`, `DES`, `REQ`, `NFR`, `TST`. Any additional prefix MUST be declared once in this section before first use.
- **Lifecycle markers (immediately after bold ID, before colon):**
  - `- **REQ-001** [UNIMPLEMENTED]: MUST ...` — active requirement awaiting source implementation.
  - `- **REQ-002** [DEPRECATED]: SHOULD ...` — deprecated behavior scheduled for future replacement.
  - `- **REQ-003** [REMOVED]: ...` — permanently retired tombstone (never reuse ID; remove `@satisfies` references).
  - NEVER move source-absent `[UNIMPLEMENTED]` requirements to `[REMOVED]` or a legacy section without explicit retirement decision evidence.
- **Draft placeholders:** Mark unresolved draft fields exclusively with `{{TODO: ...}}` (never angle-bracket placeholders in requirement lines) so automated SRS linting detects them deterministically before implementation.

### 1.2 Project Scope
- Fixed non-configurable repository layout: canonical documentation in `usereq/docs/`, all source code exclusively inside `src/` (organized in subfolders of `src/` as needed), and tests in `tests/`. Do NOT specify configurable or additional top-level source directories.
- Summarize project purpose, primary capabilities, and boundaries concisely without duplicating detailed requirements.

## 2. Project Requirements

### 2.1 Project Functions
- **PRJ-001**: MUST {{TODO: state single-sentence core project capability (<= 35 words)}}.
- **PRJ-002**: MUST {{TODO: state secondary project function with observable boundary (<= 35 words)}}.

### 2.2 Project Constraints
- **CTN-001**: MUST {{TODO: state single-sentence runtime, platform, or operational constraint (<= 35 words)}}.
- **CTN-002**: MUST NOT {{TODO: state prohibited compatibility, licensing, or environment boundary (<= 35 words)}}.

## 3. Requirements
<!-- For large SRS documents, group requirements by subsystem using depth-3 headings (`### 3.3 <Subsystem>`, etc.); never exceed depth 3. -->

### 3.1 Design and Implementation
- **DES-001**: MUST {{TODO: state modular architecture, interface, or persistence constraint (<= 35 words)}}.
- **DES-002**: SHOULD {{TODO: state deterministic configuration or deployment convention (<= 35 words)}}.

### 3.2 Functions
- **REQ-001**: MUST {{TODO: specify single observable behavior given explicit trigger and expected outcome}}.
- **REQ-002**: MUST return the exit codes defined in the parent-attached matrix below for every CLI invocation.

| Exit Code | Condition | Observable Behavior |
| --- | --- | --- |
| `0` | Success | {{TODO: emit deterministic stdout payload and exit cleanly}} |
| `1` | Validation or domain error | {{TODO: emit structured diagnostic on stderr without partial writes}} |
| `2` | Tooling or environment incomplete | {{TODO: report missing dependency or unreadable input and fail closed}} |

- **REQ-003** [UNIMPLEMENTED]: MUST {{TODO: example active requirement awaiting implementation without retiring the ID}}.

### 3.3 Non-Functional Requirements
- **NFR-001**: MUST {{TODO: specify security boundary, input validation, or least-privilege rule}}.
- **NFR-002**: SHOULD {{TODO: specify measurable performance, latency, memory, or scalability SLO}}.
- **NFR-003**: MUST {{TODO: specify reliability, atomic failure handling, or backward-compatibility contract}}.
- **NFR-004**: SHOULD {{TODO: specify structured diagnostics, logs, or observability telemetry}}.

## 4. Verification and Traceability
<!-- Automated traceability maps active SRS IDs to `@satisfies` tags in source and test files (plus authorized `--include-file` paths) and generates `REFERENCES.md`. Add `TST-*` entries only for explicit non-trivial verification protocols, fixtures, or acceptance criteria—never duplicate every `REQ-*` as boilerplate. -->
- **TST-001**: MUST verify `REQ-001` using {{TODO: reproducible test procedure}} and assert {{TODO: explicit pass/fail criteria}}.
