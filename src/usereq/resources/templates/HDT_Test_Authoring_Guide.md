# HDT Unit Test Authoring Guide (Agentic File-Editing Standard)

**Version:** 0.86.1

## 1) Purpose and Non-Negotiables
Authoritative unit-test specification for LLM coding agents creating or updating tests directly in repository files. Do NOT emit standalone chat test essays or prompt cards; apply edits directly to repository test files and report execution evidence in the active workflow's verification output (`verification_delta` / `## **Verification Delta**`).

All HDT unit tests MUST be:
- **Deterministic:** 100% reproducible across runs, OSes, timezones, and execution order.
- **Isolated:** Zero real network, external DB, live services, wall-clock dependence, or unseeded randomness. Ephemeral per-test temporary directories (e.g., `/tmp`, pytest `tmp_path`, Rust `tempfile::tempdir`, Go `t.TempDir()`, Node `fs.mkdtempSync`, or isolated RTL build/simulation/waveform output dirs) ARE permitted for filesystem/CLI/git/HDL tests and MUST clean up; writing to real user, `$HOME`, or tracked repository paths is FORBIDDEN.
- **Dependency-aware (Leveled):** Order tests by call-graph depth (`Level 0` atomic leaf units -> `Level 1..N` composed units) using native grouping/markers or directories.
- **Framework-native:** Use native fixtures, assertions, parametrization, and markers; NEVER embed custom `if/return` CI-gating logic inside test bodies.
- **CI-gated (outside tests):** Block higher levels on lower-level failures via CI stages/runner invocations, while supporting signal-rich dev runs that collect multiple failures.
- **SRS-traceable:** Every test module, class, function, Verilog/SystemVerilog testbench (`module`/`class`), Verilator C++ harness, VHDL testbench (`entity`/`architecture`), VUnit testbench, or `cocotb` test covering active SRS requirements MUST carry `@satisfies <REQ-ID[, ...]>` (and `TST-XXX` when applicable) so automated trace tooling verifies test coverage.

## 2) Mode Selection: Generator vs Refactorer
Select the mode matching active workflow test permissions before editing:
- **Generator (Create New Tests):** Adding coverage for new features, newly implemented/covered requirements, greenfield modules, or targeted defect reproducers.
- **Refactorer (Update Existing Tests):** Updating assertions that intentionally conflict with an applied `Requirement Delta` (map each modified test to its changed REQ ID), mechanical import/path updates after behavior-preserving refactoring, or repairing flaky/brittle tests when explicitly authorized. Default to **Refactorer** if ambiguous.

NEVER weaken passing assertions for unchanged requirements to mask a regression.

## 3) Universal HDT Test Principles

### 3.1 Determinism
Tests MUST NOT depend on:
- Real wall-clock time (freeze or inject clocks).
- Unseeded randomness (inject fixed seeds or deterministic fakes; for HDL, fix `$urandom`, constrained-random, `ieee.math_real.uniform`, or `cocotb` seeds).
- Unordered collection iteration (sort or compare as sets).
- Ambient locale, timezone, `cwd`, or environment variables (set/isolate explicitly).
- Shared mutable global state or cross-test execution order.
- Nondeterministic HDL delta-cycle or wall-clock races (use deterministic clock/reset sequences).

### 3.2 Isolation
- **Network / APIs / DBs:** Mock, stub, or use in-memory fakes; zero live endpoints.
- **Filesystem / CLI / Git:** Use ephemeral per-test temp directories under `/tmp` or framework temp fixtures; always clean up; never mutate tracked fixtures or `$HOME`.
- **HDL simulation artifacts:** Isolate build/work/waveform dirs (`obj_dir`, `ghdl --workdir=<tmp>`, `nvc --work=<tmp>/work`) in ephemeral temp dirs; never pollute the repo tree.
- **Process state:** Isolate env vars, `cwd`, and stdin/stdout captures via framework fixtures.

### 3.3 Behavior Over Implementation, AAA & Explicit Outcomes
- Structure every test as **Arrange -> Act -> Assert** with a clear Act step.
- Assert observable contracts (return values, outputs, exit codes, explicit exception types); avoid asserting private helper call counts or brittle snapshots unless the snapshot is a stable contract.
- Every test MUST declare an explicit expected outcome (value/state or specific exception type; assert error message only when stable and intentional).

### 3.4 Mandatory SRS Traceability (`@satisfies`)
Annotate every test covering active SRS IDs (NEVER reference tombstoned `[REMOVED]` IDs; use repeatable `--include-file <PATH>` when tracing explicitly authorized files outside `tests/`):
- Python: `"""! @satisfies REQ-012, TST-004 ... """` or `# @satisfies REQ-012`
- TypeScript / JS / C++ / Java / Go / Rust: `/// @satisfies REQ-012`, `// @satisfies REQ-012`, or `/** @satisfies REQ-012 */`
- Verilog / SystemVerilog: doc comment `/// @satisfies REQ-012`, `// @satisfies REQ-012`, or `/** @satisfies REQ-012 */` (`cocotb` Python tests use Python syntax)
- VHDL: doc comment `--! @satisfies REQ-012`, `-- @satisfies REQ-012`, or VHDL-2008 `/** @satisfies REQ-012 */` (`cocotb` Python tests use Python syntax)
- Optional framework markers (e.g., `@pytest.mark.satisfies("REQ-012")`) MAY accompany the comment/docstring.

## 4) Dependency Awareness & Adaptive Repository Layout

### 4.1 Call-Graph Levels
Before authoring, identify: (1) UUTs & Requirement IDs, (2) **Level 0 (Atomic)** leaf units with zero internal dependencies, (3) **Level 1..N (Composed)** units calling lower-level units or isolated external boundaries, and (4) external boundaries to isolate.

### 4.2 Adaptive Directory & Naming Conventions
Preserve the target repository's existing layout under `tests/`; organize greenfield suites cleanly by level (`tests/unit/atomic/`, `tests/unit/composed/`, optional `tests/unit/module/`) or idiomatic language layout:
- **Python:** `tests/test_<module>.py`
- **Rust:** inline `#[cfg(test)] mod tests` + `tests/<feature>.rs`
- **Go:** sibling `<file>_test.go`
- **TypeScript / JavaScript:** `<module>.test.ts` / `tests/<module>.test.ts`
- **C / C++:** existing `tests/` CTest / GoogleTest / Catch2 layout
- **Verilog / SystemVerilog (HDL/RTL):** existing `tb/`, `sim/`, or `tests/` layout with self-checking `tb_<module>.v` / `tb_<module>.sv` testbenches, Verilator C++ harnesses, or `cocotb` `test_<module>.py` tests (`Level 0` -> `Level 1..N`). Every HDL testbench MUST be **self-checking** (deterministic clock/reset sequences, fixed random seed when randomized, explicit failure via `$fatal`/`$error` or non-zero exit code; never rely solely on manual waveform dumps or inspection).
- **VHDL (IEEE 1076 HDL/RTL):** existing `tb/`, `sim/`, or `tests/` layout with self-checking `tb_<entity>.vhd` / `tb_<entity>.vhdl` testbenches, VUnit suites, or `cocotb` `test_<entity>.py` tests (`Level 0` -> `Level 1..N`). Every VHDL testbench MUST be **self-checking** (deterministic clock/reset sequences, fixed seed when randomized, explicit failure via `assert ... report ... severity failure` or VUnit `check_*` with non-zero exit code; isolate simulation workdirs in ephemeral temp dirs).

Name tests `test_<unit>_<scenario>_<expected_outcome>` covering **happy path**, **boundary cases** (empty, null/None, min/max, overflow, encoding, invalid types), and **error cases**. Avoid test-to-test ordering dependencies (`Test B depends on Test A`).

## 5) Agentic Execution Workflow
### Generator Flow
1. Map UUTs, active REQ IDs, call-graph levels (`Level 0` first), and external boundaries.
2. Challenge pre-flight assumptions: leaf boundaries, exact exception types, boundary inputs, determinism hazards, implementation coupling.
3. Author framework-native AAA tests directly in repository test files with `@satisfies <REQ-ID>` and isolated temp dirs.
4. Execute project test runner (`uv run pytest`, `cargo test`, `go test ./...`, `npm test`, or HDL runners `verilator`, `iverilog` + `vvp`, `ghdl`, `nvc`, `vunit`, `cocotb`) and record command + pass/fail evidence. Record `N/A` ONLY when no relevant test suite exists; if a suite exists/is configured but the runner is missing or crashes on startup, record `FAIL` (`unlaunchable runner = \`FAIL\``).

### Refactorer Flow
1. Audit failing/targeted tests: classify flakiness, real I/O, brittle assertions, missing levels/cases, or `Requirement Delta` conflict.
2. Edit only authorized test files directly; map every changed behavioral assertion to its changed REQ ID (or mechanical refactor note); remove sleeps/retries hiding flakes; preserve passing assertions for unchanged requirements.
3. Re-run affected and full relevant suites and record exact command + pass/fail evidence.

## 6) CI Gating vs Dev Runs
- **CI:** Enforce strict fail-fast staged gating (`atomic` -> `composed` -> `module`) in CI config/runner commands, never inside test bodies.
- **Dev / Agent runs:** Run full targeted suites without hiding failures so all regressions surface together; run full relevant suite before commit.

## 7) Pre-Commit Self-Check
- [ ] Mode matches workflow test permissions (`Generator` vs `Refactorer`).
- [ ] Every new/updated test carries active `@satisfies <REQ-ID>` (zero `[REMOVED]` IDs).
- [ ] Deterministic & isolated (ephemeral temp dirs only; zero real user/project/network writes; no sleeps hiding flakes).
- [ ] Level 0 + composed tests cover happy, boundary, and error paths with explicit behavioral assertions.
- [ ] Zero weakened assertions on unchanged requirements.
- [ ] Suite executed cleanly with command and verdict recorded (`N/A` only if absent; unlaunchable runner = `FAIL`).
