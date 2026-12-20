# {{project name}} Requirements

<!-- Optional: omit a Table of Contents to reduce token footprint for LLM agents. If a TOC is included, it MUST be auto-generated and kept minimal. -->

## 1. Introduction
<!-- Overview of the SRS: purpose, scope, audience, and document organization. Avoid detailed requirements here. -->

### 1.1 Document Rules
This document MUST follow these authoring rules (LLM-first, normative SRS):
- This document MUST be written and maintained in English.
- Use RFC 2119 keywords exclusively (`MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, `MAY`). Do not use `"shall"`.
- In requirements sections, every requirement bullet MUST start with a unique, stable Requirement ID (e.g., `**REQ-001**`).
- Requirement IDs MUST be stable: never manually renumber, reuse, or repurpose an ID. `req-recreate` reorganizes structure while preserving existing IDs; `req-renumber` (via `cli-usereq srs-renumber` dry-run then `--apply --update-code`) performs deterministic renumbering, emits an `old -> new` mapping, and migrates `@satisfies` annotations in source and test files.
- Requirement ID prefixes MUST be consistent; if additional prefixes are needed beyond `PRJ`/`CTN`/`DES`/`REQ`/`NFR`/`TST`, they MUST be defined once in this section before first use.
- Each requirement MUST be atomic, single-sentence, and testable; target `<= 35` words per requirement; split compound behaviors into separate IDs.
- Structured specification tables (exit codes, CLI flag matrices, data schemas, state transitions) MAY be attached directly under a single parent requirement ID rather than exploding into dozens of micro-requirements.
- **Lifecycle markers**: place lifecycle markers immediately after the bold ID and before the colon:
  - `- **REQ-001** [UNIMPLEMENTED]: MUST ...` — keeps the requirement **active** in place when source implementation is absent or pending.
  - `- **REQ-002** [DEPRECATED]: SHOULD ...` — marks deprecated behavior scheduled for future replacement.
  - `- **REQ-003** [REMOVED]: ...` — tombstones a permanently retired ID (never reuse the ID; remove `@satisfies` references to it).
  - Do NOT move source-absent `[UNIMPLEMENTED]` requirements to `[REMOVED]` or `## Removed / Legacy` without explicit retirement decision evidence.
- **Draft placeholders**: mark unresolved draft fields exclusively with `{{TODO: ...}}` so `cli-usereq srs-lint --json` detects them deterministically before implementation.
- Write for LLM Agents and automated parsers (high semantic density; zero conversational filler).
- On every change to this document:
  - Keep the first line as a level-1 title beginning with `# `.
  - Do NOT add YAML front matter or in-document revision history; use git history / `CHANGELOG.md` for change tracking.

### 1.2 Project Scope
<!-- The project (name/version), primary purpose, key capabilities, and boundaries. Keep brief and focus on "what" and "why", not "how". Avoid detailed requirements here. -->

## 2. Project Requirements
<!-- Background and context that shape the project's requirements. Avoid detailed requirements here. -->

### 2.1 Project Functions
<!-- Major functional areas or features of the project -->
- **PRJ-001**: MUST {{TODO: provide single-sentence core project capability (<= 35 words)}}.
- **PRJ-002**: MUST {{TODO: support secondary project function with observable boundary (<= 35 words)}}.
<!-- add here other project function requirements -->

### 2.2 Project Constraints
<!-- Design and implementation constraints that affect the solution of the project -->
- **CTN-001**: MUST {{TODO: enforce single-sentence runtime, platform, or operational constraint (<= 35 words)}}.
- **CTN-002**: MUST NOT {{TODO: violate declared compatibility, licensing, or environment boundary (<= 35 words)}}.
<!-- add here other project constraint requirements -->

## 3. Requirements
<!-- Identifiable, verifiable, and testable requirements. Avoid implementation details. -->

### 3.1 Design and Implementation
<!-- Constraints and mandates on design, deployment, and maintenance -->
- **DES-001**: MUST {{TODO: enforce modular architecture, interface, or persistence design constraint (<= 35 words)}}.
- **DES-002**: SHOULD {{TODO: adhere to deterministic configuration or deployment convention (<= 35 words)}}.
<!-- add here other design constraint requirements -->

### 3.2 Functions
<!-- Externally observable behaviors organized by feature or use case -->
- **REQ-001**: MUST {{TODO: perform single observable behavior given explicit trigger and produce expected outcome}}.
- **REQ-002**: MUST return the exit codes specified in the parent-attached matrix below for every CLI invocation.

| Exit Code | Condition | Observable Behavior |
| --- | --- | --- |
| `0` | Success | {{TODO: emit deterministic stdout payload and exit cleanly}} |
| `1` | Validation or domain error | {{TODO: emit structured diagnostic on stderr without partial writes}} |
| `2` | Tooling or environment incomplete | {{TODO: report missing dependency or unreadable input and fail closed}} |

- **REQ-003** [UNIMPLEMENTED]: MUST {{TODO: example active requirement awaiting implementation without retiring the ID}}.
<!-- add here other function requirements; structured tables (flags, exit codes, schemas) MAY appear directly beneath their owning REQ ID -->

### 3.3 Non-Functional Requirements
<!-- Quality attributes grouped by Security, Performance/SLOs, Reliability/Compatibility, and Observability -->
- **NFR-001**: MUST {{TODO: enforce security boundary, input validation, or least-privilege rule}}.
- **NFR-002**: SHOULD {{TODO: meet measurable performance, latency, memory, or scalability SLO}}.
- **NFR-003**: MUST {{TODO: preserve reliability, atomic failure handling, or declared backward-compatibility contract}}.
- **NFR-004**: SHOULD {{TODO: emit structured diagnostics, logs, or status telemetry for observability}}.

## 4. Verification and Traceability
<!-- Automated traceability is enforced via `cli-usereq trace`, which maps every active SRS requirement ID to `@satisfies` tags in source and test files (and explicitly authorized `--include-file` paths). Avoid duplicating every REQ-XXX as a boilerplate TST-XXX meta-requirement; add `TST-` entries only for explicit non-trivial verification protocols, fixtures, or acceptance criteria. -->

- **TST-001**: MUST verify `REQ-001` using {{TODO: reproducible test procedure}} with explicit pass/fail criteria.

<!-- Do not add a revision history section here; use git history / CHANGELOG.md instead. -->
