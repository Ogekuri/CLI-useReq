# lowRISC SystemVerilog Design Verification (DV) Coding Style Guide (LLM-Native)

**Version:** 0.87.0

## 1. Scope & Precedence
- Supplemental SystemVerilog DV/UVM style guide extending `lowRISC_Verilog_Coding_Style_Guide.md` for LLM coding agents authoring verification components, testbenches, and SVA checkers (derived from lowRISC SystemVerilog DV Coding Style Guide).
- **Documentation precedence (CRITICAL):** All DV source documentation (`module`, `interface`, `package`, `class`, `function`, `task`, `property`, `checker`, `typedef`, parameters, ports) MUST follow `resources/templates/Document_Source_Code_in_Doxygen_Style.md` using `/** ... */` (never nested), `///`, `//!`, or postfix `///<`/`//!<`/`/**< ... */` with ONLY the 18 canonical Doxygen tags (`@brief` `<= 120` chars, `@details`, `@param[in|out|in,out]`, `@return` on non-`void` functions ONLY, `@satisfies <REQ-ID>`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@deprecated`). NEVER apply `@return`/`@retval` to `module`, `interface`, `package`, `class`, `task`, `property`, or `checker`.

## 2. Naming & Handle Conventions
Inherit general naming from `lowRISC_Verilog_Coding_Style_Guide.md`. Standardize UVM handles:

| Component | Canonical Declaration |
| --- | --- |
| Virtual interface | `virtual <if_name>_if <if_name>_vif;` |
| Environment / Env cfg / Env cov | `<dut>_env env;` / `rand <dut>_env_cfg cfg;` / `<dut>_env_cov cov;` |
| Agent / Agent cfg / Agent cov | `<dut>_agent m_<dut>_agent;` / `rand <dut>_agent_cfg m_<dut>_agent_cfg;` / `<dut>_agent_cov cov;` |
| Driver / Monitor / Scoreboard | `<dut>_driver driver;` / `<dut>_monitor monitor;` / `<dut>_scoreboard scoreboard;` |
| Virtual sequencer / Sequencer | `<dut>_virtual_sequencer virtual_sequencer;` / `<dut>_sequencer <dut>_sequencer;` |

- **Top-level TB:** Name top-level file `tb.sv`, top module `tb`, DUT instance `dut`.
- **Factory names:** Pass the exact variable handle name to `type_id::create(...)` so diagnostics match handles.
- **Package scoping:** Prefix global/package-level typedefs, enums, enum values, parameters/localparams, functions/tasks, and macros uniquely (not required inside classes/modules/interfaces). Always explicitly type package variables/parameters.
- **Class object members:** Recommend `m_` prefix for class-object member handles (not primitives); for multiple instances use `<class> m_<role>`; for arrays use plural (`m_my_animals[N]`) or `_array` (`m_my_animal_array[N]`).
- **Enums:** `lower_snake_case` type name with block prefix and `_e` suffix (`uart_interrupt_e`); `UpperCamelCase` values prefixed with enum name (`UartInterruptFrameErr`).

## 3. Directory Structure & Packages
- **One class per file** matching class name.
- **Extensions:** `.svh` for `` `include ``-ed headers (classes, sequence lists, macro headers); `.sv` for standalone compilation units (packages, interfaces, modules, `tb.sv`).
- **Agent layout (`<block>_agent/`):** `<block>_if.sv`, `<block>_agent_pkg.sv`, `<block>_{item,agent,agent_cfg,agent_cov,driver,monitor,sequencer}.svh` (plus optional `_host_driver.svh` / `_device_driver.svh`), `seq_lib/<block>_base_seq.svh`. Keep agent directories separate from env code for vertical reuse.
- **Env layout (`<dut>/dv/`):**
  - `env/`: `<dut>_{env,env_cfg,env_cov,scoreboard,virtual_sequencer}.svh`, `<dut>_env_pkg.sv` (imports `<dut>_agent_pkg`, `` `include ``s `seq_lib/<dut>_vseq_list.svh`), `seq_lib/<dut>_{base,sanity}_vseq.svh`.
  - `tb/tb.sv`, `tests/<dut>_base_test.svh`, `tests/<dut>_test_pkg.sv` (imports `<dut>_env_pkg`).
  - Keep all files `` `include ``-ed by one package in one directory.
- **Standard package/tb boilerplate:** Include `` `include "uvm_macros.svh" ``, `` `include "dv_macros.svh" ``, and `import uvm_pkg::*;` in agent/env/test packages and `tb.sv`.

## 4. UVM Component & Transaction Rules
- **Test selection:** Always call `run_test()` with no argument; select tests via `+UVM_TESTNAME=<testname>`.
- **Class definitions:**
  1. Register classes after member declarations with `` `uvm_object_utils `` / `` `uvm_component_utils `` (or `*_param_utils` for parameterized classes). Register sequence-item fields inside `*_utils_begin`/`*_utils_end` with `UVM_DEFAULT` (masking flags like `UVM_DEFAULT | UVM_NOCOMPARE | UVM_NOPRINT`); NEVER use `uvm_field_*` on `uvm_component` subclasses.
  2. Constructors: use `` `uvm_object_new `` / `` `uvm_component_new `` unless custom init is needed; manual `new()` MUST call `super.new(...)` on line 1 with NO extra arguments beyond `name` (and `parent`).
  3. **`new()` defaults:** `uvm_object` subclasses MUST default `string name = ""`; non-`uvm_object` classes (including `uvm_component`) MUST NOT have default argument values.
  4. Instantiate objects in `build_phase()` (components) or start of `body()` (sequences) to preserve factory overrides.
  5. Overridden component phase methods MUST call `super.<phase>_phase(phase)`.
  6. Sequence items extend `uvm_sequence_item`, carry interface-transaction data only (not transport mechanics), and MUST randomize to legal transactions (consider unit-testing constraints).
- **Scoreboard:** Use unbounded `uvm_tlm_analysis_fifo` connected to analysis ports for queued comparisons; verify emptiness in `check_phase()` (e.g., `DV_EOT_PRINT_*` macros).
- **Agent:** Contains ONLY sequencer, driver, monitor, and config object (one agent per DUT interface); gate driver/sequencer instantiation on `cfg.is_active`. For dual-mode interfaces (host/device), define two separate drivers with dedicated sequences selected in `build_phase()`.
- **Driver:** Connects to one sequencer on one SV interface; zero analysis ports; NEVER randomizes data arriving from analysis ports; MUST drive `X` on controlled buses during don't-care cycles.
- **No `uvm_do` macros:** Always execute explicitly: `start_item(req, prio)` -> randomize -> `finish_item(req, prio)` -> `get_response(rsp)`.

## 5. Macros & Preprocessor Hygiene
- **UVM & `dv_macros.svh` conventions:**
  - Lowercase `` `uvm_* `` macros omit trailing semicolons; macros wrapping core UVM APIs use `lower_snake_case`, while general convenience macros (`DV_CHECK_*`, `DV_SPINWAIT`, `DV_WAIT`) use `UPPER_SNAKE_CASE`.
  - Use `gfn`/`gtn`/`gn`/`gmv`, `downcast`, `uvm_create_obj`/`uvm_create_comp`, `DV_CHECK_*` / `DV_CHECK_*_FATAL`, `DV_CHECK_[STD_|MEMBER_]RANDOMIZE[_WITH]_FATAL`, `DV_WAIT`, and `DV_SPINWAIT` where `dv_macros.svh` is present.
- **Parameters vs macros:** Use typed `parameter`/`localparam` for scalar/expression constants; reserve macros strictly for code/slice abstractions.
- **Safety rules:**
  - Parenthesize EVERY macro argument and every expression-macro expansion: `` `define AND(a, b) ((a) && (b)) ``.
  - Wrap multi-statement macros in `begin ... end`.
  - Prefix all macros with file/package domain (`DV_*`, `<BLK>_*`) to prevent global-unit collisions.
  - Global macro headers: macro-only `*_macros.svh` with `` `ifndef `` guards (NEVER put functions/tasks in headers).
  - File/package-local macros: place at top WITHOUT `` `ifndef `` guards (so collisions warn) and `` `undef `` at end of file/package.

## 6. Factory, Config DB, Sequences, RAL & Objections
- **Factory:** Register all classes (except TLM objects and covergroups, which call `new()` directly). Create via explicit `<type>::type_id::create(name[, this])` (never type parameters). Index array element names via `$sformatf("arr[%0d]", i)`. Pass `this` as parent for `uvm_component`; prefix non-component `uvm_object` names with `` {`gfn, ".<name>"} ``. Apply type/instance overrides BEFORE creation.
- **Config DB:** Use `uvm_config_db` ONLY (NEVER `uvm_resource_db` or deprecated `set/get_config_*`). Pass structured config objects (env cfg containing agent cfgs), NOT raw ints/strings. ALWAYS check `get()` return and call `` `uvm_fatal `` on failure. NEVER use wildcards in the `field_name` argument of `set()`.
- **Sequences:** Keep sequences generic (avoid directed unless required); avoid absolute-time delays (cycle delays OK for emulation); keep `body()` strictly functional and put housekeeping in `pre_start()`/`post_start()` (NEVER `pre_body()`/`post_body()`). Always randomize sequences before starting; use virtual sequences (on null or virtual sequencer) to coordinate multiple agents/sequences.
- **RAL:** Guard concurrent `uvm_reg::set()` / `uvm_reg::update()` calls (non-atomic).
- **Objections & End-of-Test:**
  - Tests raise/drop objections for stimulus; components (prefer monitor only, not scoreboard) use `phase_ready_to_end()` with a traffic-resetting watchdog for drain.
  - Always pass a descriptive string as the second argument to `raise_objection` / `drop_objection`.
  - Configure default timeout via `uvm_root::set_timeout(limit, 1)` in base test (overridable via `+UVM_TIMEOUT=...`).

## 7. Logging & DPI
- **Logging:** Keep console output minimal; send details to single-line, timestamped, parse-friendly log files (avoid multi-line `uvm_object::print()`).
  - Use `` `uvm_info `` / `` `uvm_error `` / `` `uvm_fatal `` ONLY (NEVER `uvm_report_*`, `$display`, or `` `uvm_warning ``—escalate warnings to error/fatal).
  - **Message IDs:** Use fixed `lower_snake_case` kind IDs in components/sequences (e.g., `"sram_write"`, `"eot_check"`) without runtime values or redundant component paths; use `gtn` or kind ID in other objects; use `$sformatf("%m")` outside classes.
  - **Verbosity:** NEVER use `UVM_NONE` or `UVM_FULL`. Use `UVM_LOW` (lifecycle/init/traffic bounds), `UVM_MEDIUM` (CSR fields, FIFO full/empty), `UVM_HIGH` (transaction/memory/DUT progress), `UVM_DEBUG` (failure-debug detail).
- **DPI:** Use only for C/C++ ref models, optimized libs, or emulation (not logic native to SV). Prefix SV->C exports `sv_dpi_*` and C->SV imports `c_dpi_*`. Minimize boundary crossings, pass basic types, and protect non-thread-safe time-consuming C calls with a semaphore.

## 8. SystemVerilog DV Language Rules
- **Functions:** Explicitly declare `automatic` or `static` on all package/module/interface functions (`automatic` inside packages).
- **Randomization & constraints:** Suffix constraint names with `_c`; replace `foreach` membership loops with `inside`; avoid computations inside constraint loops; prefer bitmasks over `%`; split complex constraints; randomize object arrays element-by-element via loop.
- **No side effects in `assert()`:** NEVER wrap `randomize()` or any side-effecting function in `assert()`; use checked randomization macros/explicit checks.
- **Interfaces & clocking:** NEVER use `program` blocks; generate clocks/resets in modules, interfaces, or UVM components (NEVER `uvm_object`); use clocking blocks to drive/sample synchronous DUT interfaces.
- **Loops & waits:** Prefer `foreach`; guard EVERY `wait` or non-forever polling loop with a watchdog (`DV_WAIT` / `DV_SPINWAIT`).
- **Fork/join isolation:** Wrap `fork ... join_any; disable fork;` inside an outer labeled `fork : isolation_fork begin ... end join` (or compact `fork : isolation_fork begin ... end join` when single-block) so sibling threads are never killed. Never mix bare statements after a `begin..end` block inside a `fork`.
- **Void casts:** NEVER void-cast useful return values except system functions, RAL `predict()`, and FIFO/queue methods.
- **Associative arrays:** NEVER use wildcard `[*]`; always specify an explicit index type.
- **Simulator guards:** Guard simulator-specific code with `` `ifdef VCS `` / `INCA` / `XCELIUM`.
- **Forbidden system calls:** NEVER use `$psprintf` (use `$sformatf`), `$random`/`$dist_*` (breaks random stability—use `$urandom`/macros), or `$srandom` (use `process::self().srandom()`).
- **Chip-level backdoor force/probe:** Target module I/O ports, scalar/vector `logic` (or cast vectors to structs), and CSR hierarchies; NEVER target unanchored internal nets or clocks/resets (use anchored buffers if unavoidable).
- **Functional coverage:** NEVER rely on `illegal_bins` as a sole failure checker; pair with an explicit scoreboard check or assertion outside coverage-enable guards.

## 9. SystemVerilog Assertions (SVA)
- Prefer inline RTL assertions (`prim_assert.sv` macros like `` `ASSERT ``) where feasible; extract complex/multi-hierarchy checks into standalone SVA modules:
  1. SVA module ports MUST be **inputs only** (strictly passive).
  2. Use assertion macros rather than raw verbose `assert property (...) else $error(...)`.
  3. Attach via `bind` (NEVER instantiate SVA modules inside `tb`); `.*` implicit connections are allowed when all SVA ports are inputs.
  4. Use relative/partial paths from the bound RTL module (or closest common ancestor)—NEVER absolute paths like `tb.dut...`.
  5. Place all `bind` directives in a separate reusable top-level bindfile module (e.g., `aes_sva_bind`), NOT inside `tb`.
  6. Bind to RTL module types (`bind aes_core ...`), NOT specific instances (if instance binding is unavoidable, use `bind <mod>: <inst>` without absolute paths).
