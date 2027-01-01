# HDT Unit Test Authoring Guide (Agentic File-Editing Standard)

**Version:** 0.85.0  
**Audience:** LLM coding agents authoring or updating unit tests directly in repository files  
**Modes:** Generator (new tests) and Refactorer (existing tests)

---

## 1) Purpose and Non-Negotiables
Use this guide whenever an authorized workflow creates new unit tests or updates existing unit tests in the repository. Author and edit tests directly in repository test files (do not dump multi-block chat essays or copy-paste prompt cards).

All HDT unit tests MUST be:
- **Deterministic**: 100% reproducible across runs, OSes, timezones, and execution order.
- **Isolated**: no real network, external DB, live services, wall-clock dependence, or unseeded randomness. Ephemeral per-test temporary directories (e.g., pytest `tmp_path`, Rust `tempfile::tempdir`, Go `t.TempDir()`, or isolated RTL build/simulation/waveform output dirs) ARE permitted for filesystem/CLI/HDL unit tests; writing to real user, home, or repository paths is FORBIDDEN.
- **Dependency-aware (Leveled)**: organize tests by call-graph depth (`Level 0` atomic leaf units -> `Level 1..N` composed units) using framework-native grouping/markers or directories.
- **Framework-native**: use native fixtures, assertions, parametrization, and markers; never embed custom `if/return` CI-gating logic inside test bodies.
- **SRS-traceable**: every test module, class, test function, Verilog/SystemVerilog testbench (`module`/`class`), Verilator C++ harness, VHDL testbench (`entity`/`architecture`), VUnit testbench, or `cocotb` test covering SRS requirements MUST include `@satisfies <REQ-ID[, ...]>` (and `TST-XXX` when applicable) in its docstring or comment so `cli-usereq trace` verifies test coverage automatically.

## 2) Mode Selection: Generator vs Refactorer
Choose the mode matching the active workflow's test permissions:
- **Generator (Create New Tests)**: use when adding tests for new features (`req-new`), newly implemented/covered requirements (`req-implement`, `req-cover`), or targeted defect reproducers (`req-fix`).
- **Refactorer (Update Existing Tests)**: use when updating assertions that intentionally conflict with an applied `Requirement Delta` (`req-change`, mapping each modified test to its changed REQ ID), applying mechanical import/path updates after an internal refactor (`req-refactor`), or repairing flaky/brittle tests when explicitly authorized.

Never weaken passing assertions for unchanged requirements to mask a regression.

## 3) Universal HDT Test Principles

### 3.1 Determinism
Tests MUST NOT depend on:
- Real wall-clock time (freeze/inject clocks).
- Unseeded randomness (inject deterministic seeds/fakes).
- Unordered collection iteration (sort or compare as sets).
- Host locale, timezone, or ambient environment variables (set or isolate explicitly).
- Shared mutable global state across tests.

### 3.2 Isolation
Isolate all external boundaries:
- **Network / external APIs / DBs**: mock, stub, or use in-memory fakes.
- **Filesystem / CLI I/O**: use ephemeral framework-managed temp directories (`tmp_path`, `t.TempDir()`, `tempfile::tempdir()`) or in-memory streams; never mutate real project or `$HOME` files.
- **Process state**: isolate `cwd`, environment variables, and stdin/stdout captures via framework fixtures.

### 3.3 Behavior Over Implementation & AAA Structure
- Structure every test with clear **Arrange -> Act -> Assert** sections.
- Assert observable contracts (return values, outputs, exit codes, explicit exception types) rather than private helper call counts or brittle snapshots.
- Every test MUST declare an explicit expected outcome (value/state or specific exception type).

### 3.4 Mandatory SRS Traceability Annotation
Annotate every test unit covering active SRS requirements with `@satisfies` in a format parsed by `cli-usereq trace` (NEVER reference tombstoned `[REMOVED]` requirement IDs; use repeatable `--include-file <PATH>` when tracing explicitly authorized files outside `tests/`):
- Python: docstring `"""! @satisfies REQ-012, TST-004 ... """` or `# @satisfies REQ-012`
- TypeScript/JS/C++/Java/Go/Rust: doc comment `/// @satisfies REQ-012` or `// @satisfies REQ-012` or `/** @satisfies REQ-012 */`
- Verilog / SystemVerilog: doc comment `/// @satisfies REQ-012`, `// @satisfies REQ-012`, or `/** @satisfies REQ-012 */` (`cocotb` Python tests use the Python row above)
- VHDL: doc comment `--! @satisfies REQ-012`, `-- @satisfies REQ-012`, or VHDL-2008 `/** @satisfies REQ-012 */` (`cocotb` Python tests use the Python row above)
- Framework markers (e.g., `@pytest.mark.satisfies("REQ-012")`) MAY be added alongside the comment/docstring when used by the project.

## 4) Dependency Awareness & Adaptive Repository Layout

### 4.1 Call-Graph Levels
Before writing tests, identify (internally or concisely in the workflow's Implementation Delta):
1. **UUTs** (units under test) and their **Requirement IDs**.
2. **Level 0 (Atomic)**: leaf functions/types with no internal project dependencies.
3. **Level 1..N (Composed)**: units calling lower-level internal units or isolated external boundaries.
4. **External boundaries to isolate** (I/O, clock, subprocess, network).

### 4.2 Adaptive Directory & Naming Conventions
Follow the target repository's existing language and test-layout conventions rather than forcing a single directory tree:
- **Python**: `tests/test_<module>.py` (or existing `tests/unit/` layout if already established).
- **Rust**: inline `#[cfg(test)] mod tests` for unit tests and `tests/<feature>.rs` for integration tests.
- **Go**: sibling `<file>_test.go` in the same package.
- **TypeScript / JavaScript**: existing `<module>.test.ts` / `tests/<module>.test.ts` convention.
- **C / C++**: existing `tests/` CTest/GoogleTest/Catch2 layout.
- **Verilog / SystemVerilog (HDL/RTL)**: existing `tb/`, `sim/`, or `tests/` layout with self-checking `tb_<module>.v` / `tb_<module>.sv` testbenches, Verilator C++ harnesses, or `cocotb` `test_<module>.py` tests, respecting `Level 0` -> `Level 1..N`. Every HDL testbench MUST be **self-checking** (deterministic clock/reset sequences, fixed random seed when randomized, and explicit failure via `$fatal`/`$error` or non-zero exit code; never rely solely on manual waveform dumps or inspection).
- **VHDL (IEEE 1076 HDL/RTL)**: existing `tb/`, `sim/`, or `tests/` layout with self-checking `tb_<entity>.vhd` / `tb_<entity>.vhdl` testbenches, VUnit suites, or `cocotb` `test_<entity>.py` tests, respecting `Level 0` -> `Level 1..N`. Every VHDL testbench MUST be **self-checking** (deterministic clock/reset sequences, fixed seed when randomized, and explicit failure via `assert ... report ... severity failure` or VUnit `check_*` with non-zero exit code; run simulation/work artifacts in ephemeral temp directories, e.g., `ghdl --workdir=<tmp>` or `nvc --work=<tmp>/work`, never polluting the repository tree).
- If no test layout exists yet, organize cleanly by level (`atomic` / `composed`) or by module using the language's idiomatic layout.

Use descriptive names: `test_<unit>_<scenario>_<expected_outcome>` covering **happy path**, **boundary cases** (empty, null/None, limits, encoding, invalid types), and **error cases**.

## 5) Agentic Execution Workflow

### Generator Flow (Direct File Edits)
1. Identify UUTs, Requirement IDs, call-graph levels (Level 0 first), and external boundaries to isolate.
2. Design minimal, high-signal cases per UUT: happy path + boundary + error.
3. Write or append framework-native tests directly into the appropriate repository test file(s), adding `@satisfies <REQ-ID>` annotations and using ephemeral temp dirs where filesystem testing is needed.
4. Execute the test suite using the project's test command (e.g., `uv run pytest`, `cargo test`, `go test ./...`, `npm test`, or HDL runners such as `verilator`, `iverilog` + `vvp`, `ghdl`, `nvc`, `vunit`, or `uv run pytest` with `cocotb`) and record command + pass/fail evidence in `## **Verification Delta**`. Record `N/A` ONLY when no relevant test suite exists; if a suite exists or is configured but the test runner is missing or cannot launch, record `FAIL` (never `N/A`).

### Refactorer Flow (Direct File Edits)
1. Audit existing failing or targeted tests to classify root cause (flakiness, real I/O, brittle assertion, or legitimate requirement change from `Requirement Delta`).
2. Update only authorized test files directly in the repository; map every changed behavioral assertion to its corresponding changed REQ ID in `Requirement Delta` (or document mechanical import/path fix for `req-refactor`).
3. Preserve passing behavioral assertions for all unchanged requirements.
4. Re-run the affected test suites and record exact command + pass/fail evidence in `## **Verification Delta**`.

## 6) CI Gating vs Dev Runs
- **CI gating belongs in CI configuration or runner invocations**, never inside test bodies (e.g., run atomic/unit tests fail-fast before composed/integration tests).
- **Local/agent verification runs**: run targeted suites without hiding failures so all regressions surface in one pass; run the full relevant suite before commit.

## 7) Pre-Commit Self-Check
Before finalizing test changes, verify:
- [ ] Mode matches workflow test permissions (`change` / `new` / `cover` / `implement` / `fix` / `refactor`).
- [ ] Every new/updated test carries active `@satisfies <REQ-ID>` traceability (zero tombstoned `[REMOVED]` IDs).
- [ ] Tests are deterministic and isolated (only ephemeral temp dirs for filesystem I/O; zero real user/project writes).
- [ ] Atomic (Level 0) and composed cases cover happy, boundary, and error paths with explicit assertions.
- [ ] Existing passing tests for unchanged requirements were not weakened.
- [ ] Suite executed cleanly with command and result recorded in `## **Verification Delta**` (`N/A` only when no suite exists; unlaunchable runner = `FAIL`).
