# Google Go Style Guide (Agentic)

**Version:** 0.86.1

## 1. Scope & Precedence
- **Target audience:** LLM coding and review agents.
- **Priority hierarchy:** Clarity > Simplicity (least mechanism: core constructs -> stdlib -> project libs) > Concision (high signal-to-noise) > Maintainability > Consistency.
- **Documentation precedence:** `Document_Source_Code_in_Doxygen_Style.md` is authoritative for all Go documentation comments (`//` blocks with ONLY the 18 canonical `@tag` tags, Section 6). Local consistency NEVER overrides core rules (such as `gofmt`, no assertion libraries, or Doxygen-LLM compliance).

## 2. Formatting, Layout & Structure
- **Mandatory `gofmt`:** Format ALL Go source files (including generated code via `go/format.Source`) with `gofmt`.
- **Line length:** No fixed column limit. Refactor overly long lines (extract locals, option structs) instead of inserting arbitrary line breaks. NEVER split a line before an indentation change (function signatures, `if`/`for`/`switch` headers) or break URLs/long string literals.
- **Indentation confusion:** Avoid line breaks that align continuation lines with block bodies; keep `if`, `for`, `switch`, `case`, and function signatures on one line (for excessively long `case` lists, indent cases and separate with a blank line).
- **Composite literals:**
  - ALWAYS specify field names for structs from external packages (and large structs / table-test structs).
  - Match opening/closing brace indentation (trailing comma + closing `}` on its own line for multiline literals). Cuddling (`}, {`) is permitted ONLY when inner elements are literals/proto builders and brace indentation matches.
  - Omit redundant element type names in slice/map literals (`gofmt -s`) and omit zero-value fields unless clarity requires them.
- **Package & file layout:** Group cohesive types/constructors/methods in reasonably sized packages (no 1-type-per-file rule); split large packages across logical files; optionally place long package docs in `doc.go`.

## 3. Naming & Imports
- **Case:** ALWAYS `MixedCaps` (exported) / `mixedCaps` (unexported), including constants (`MaxPacketSize`, NEVER `MAX_PACKET_SIZE` or `kMaxSize`). Name constants by role, not value.
- **Underscores:** FORBIDDEN in Go identifiers. Exceptions ONLY: `*_test.go` test/benchmark/example names, `_test` test package suffixes, generated protobuf APIs, and OS/cgo `syscall` interop. (Source filenames MAY use underscores.)
- **Initialisms & acronyms:** Keep uniform case per initialism (`URL`/`url`, `ID`/`id`, `DB`/`db`, `XMLAPI`/`xmlAPI`). Mixed-case terms (`iOS`, `gRPC`, `DDoS`) keep prose casing unless the leading letter flips for visibility (`IOS`, `GRPC`, `ddos`).
- **Packages:** Concise lowercase letters/digits only (no underscores/caps). Avoid generic names (`util`, `common`, `helper`, `model`) and names easily shadowed by common locals (`count`, `url`).
- **Receivers:** 1–2 letter abbreviation of type, identical across all methods of that type (NEVER `this`, `self`, or `_`; omit if unused).
- **Functions & methods:** Avoid `Get` prefix unless the domain verb is GET (use noun `Counts()`, verb `WriteTo()`, `Compute`/`Fetch` for expensive/remote calls). Use `New` when a package exports one primary type. Avoid repeating package, receiver, parameter, or return type names (`yamlconfig.Parse`, not `yamlconfig.ParseYAMLConfig`). Add type suffix only when disambiguating (`ParseInt64`).
- **Variables:** Length proportional to scope and inversely proportional to usage count; avoid redundant type words (`users`, not `userSlice`). Single letters ok for receivers, `r`/`w` (`io.Reader`/`Writer`), loop indices (`i`, `x`, `y`), and tight range loops. Guard against accidental `:=` shadowing in inner blocks (`if` scopes) and shadowing imported package names.
- **Test doubles:** Place in `<pkg>test` (`testonly`), name concisely (`Stub`, `AlwaysDeclines`, or `StubService` if multiple types), prefix local test double variables (`spyCC`).
- **Imports:**
  - Group in order with blank lines: (1) stdlib, (2) project/third-party, (3) protobuf (`foopb`/`foogrpc`), (4) blank imports `_ "..."`.
  - Rename ONLY to resolve collisions (prefer renaming local/project import), rename generated protos (strip `_`, append `pb`/`grpc`), avoid local-var collisions (`urlpkg`), or clarify uninformative names (`v1`).
  - Blank imports (`import _`) ONLY in `package main`, tests, `_ "embed"` with `//go:embed`, or explicit static-checker exemptions.
  - FORBIDDEN: `import .` (dot imports).

## 4. Errors, Logging & Control Flow
- **Return `error` last:** Exported functions MUST return the `error` interface (NEVER concrete pointer error types like `*os.PathError`, which cause non-nil interface traps). Prefer `(val, ok)` or `(val, error)` over in-band `-1`/`""` sentinels. Callers MUST treat non-error results as unspecified when `err != nil` unless documented otherwise.
- **Error strings:** Start lowercase (unless proper noun, acronym, or exported identifier) and omit trailing punctuation.
- **Handle errors explicitly:** Never discard with `_` unless provably infallible (comment why, e.g., `bytes.Buffer.Write`). Indent error flow early (`if err != nil { return ... }`) and keep normal path unindented (no `else` after terminal `return`/`continue`). Boost rare inverted checks with a comment (`if err == nil { // if NO error`).
- **Structured errors & wrapping:**
  - Use sentinel errors (`ErrNotFound`) with `errors.Is` or typed errors with `errors.As` when callers branch on failure class—NEVER match `err.Error()` substrings.
  - Add concise non-redundant action context without stop words (`"failed to"`, `"unable to"`).
  - Use `%v` to format/translate errors (especially at RPC/IPC/storage boundaries); use `%w` ONLY when preserving unwrap contracts for `errors.Is`/`errors.As`. Place `%w` at the end (`"load config: %w"`), EXCEPT when prepending a categorizing sentinel (`"%w: invalid header"`).
- **Logging:** Do NOT both log and return an error (let the caller decide). Avoid PII in logs; use error-level logging only for actionable conditions; guard expensive verbose arguments with `if log.V(2) { ... }`.
- **Panics & `Must`:** NEVER use `panic` for normal errors. In `package main`, use `log.Exit` for config/startup errors and `log.Fatal` for unrecoverable invariant bugs; avoid broad `recover` that masks corrupted state. Internal `panic`/`recover` is allowed ONLY if strictly contained inside a package and never escapes its API. `MustXYZ` functions are allowed ONLY at package init/startup or in `t.Helper()` test value builders (calling `t.Fatal`).
- **Conditionals & `switch`:** No Yoda conditions (`x == "foo"`, not `"foo" == x`). Omit redundant `break` at end of `switch` cases (use labeled `break loop` to exit an enclosing `for`).

## 5. Language Idioms, Concurrency & API Design
- **Slices & variables:** Declare empty local slices as `var s []T` (not `[]T{}`). Check emptiness with `len(s) == 0`; NEVER distinguish `nil` vs empty slice in API contracts. Use `:=` for non-zero init, `var` for ready-to-use zero values; preallocate (`make(..., 0, n)`) only when size is known or benchmarked.
- **Strings:** Use `%q` when quoting strings in diagnostics. Use `+` for few pieces, `fmt.Sprintf`/`fmt.Fprintf` for formatted output, `strings.Builder` for loops/piecemeal assembly, and raw backticks `` `...` `` for multiline constants.
- **Copying & receivers:** NEVER copy structs containing `sync.Mutex`, `bytes.Buffer`, or types with pointer-receiver methods. Pass values for strings, interfaces, maps, slices, chans, funcs, and small immutable POD; pass pointers for mutating receivers, uncopyable types, large/growing structs, and protobuf messages. Keep all methods on a type consistently value OR pointer receivers.
- **Synchronous functions & goroutines:** Prefer synchronous APIs (let callers spawn goroutines). Every spawned goroutine MUST have a clear, deterministic exit path (`context.Context` cancellation, `sync.WaitGroup`, signal channel)—never leak goroutines or send on closed channels. Specify channel directions (`<-chan T`, `chan<- T`).
- **Interfaces:** Define ONLY when justified (multiple implementations, decoupling cycles, narrowing large concrete APIs). Consumer defines small minimal interfaces (keep unexported if internal); producer exports only when the interface is a shared protocol (`io.Writer`). Accept interfaces, return concrete types (exceptions: `error`, strict encapsulation, strategy/factory/chaining, breaking import cycles). NEVER wrap RPC clients or export test-only backdoors.
- **Generics & types:** Use generics only when multiple concrete types genuinely benefit (not single-type code or DSLs/error frameworks). Prefer `any` over `interface{}`. Prefer type definitions (`type T1 T2`) over rare migration aliases (`type T1 = T2`).
- **Parameter lists:** Avoid long signatures; group options into an Option Struct (last param; NEVER contains `context.Context`) or Variadic Functional Options (`func(*opts)`) with parameterized option constructors (`FailFast(bool)`), applied in order (last wins).
- **Common libraries & global state:**
  - `context.Context`: ALWAYS first parameter (including test helpers); NEVER store in a struct; NEVER define custom context types; pass through from caller (`req.Context()`, `t.Context()`, `context.WithoutCancel` in cleanup); use `context.Background()` only at entrypoints (`main`/`init`).
  - CLI flags: define ONLY in `package main` (`snake_case` flag name, `mixedCaps` variable).
  - Randomness: ALWAYS use `crypto/rand` (NEVER `math/rand`) for keys, tokens, or secrets.
  - Global state: Avoid mutable package-level state and global singletons/registries; inject dependencies explicitly. If a convenience default instance is provided, it MUST be a thin proxy over an instantiable type, resettable for tests, and used only by binaries (not libraries).

## 6. Comments & Documentation (Doxygen-LLM Aligned)
**Authoritative rule:** All Go documentation comments MUST conform to `Document_Source_Code_in_Doxygen_Style.md` (superseding prose-only Godoc conventions):
- **Delimiters:** Use contiguous `//` lines immediately preceding declarations (including a single package comment per package immediately above `package <name>`, or in `doc.go`, with no blank line).
- **Canonical tags ONLY (18 max):** `@brief`, `@details`, `@param`, `@param[in]`, `@param[out]`, `@param[in,out]`, `@return`, `@retval`, `@satisfies`, `@throws`, `@exception`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@sa`, `@deprecated`. NEVER invent custom tags.
- **Tier 1 (package docs, all exported types/interfaces/functions/methods/sentinels, and non-obvious unexported declarations):**
  - `@brief` (mandatory, single line `<= 120` chars).
  - `@param name` (mandatory per parameter on Tier 1 functions/methods; document non-obvious constraints, ownership, or non-standard `context.Context` lifetime/cancellation behavior).
  - `@return` / `@retval` (mandatory on value/error-returning functions; specify significant sentinel errors, concrete error pointer vs value types e.g. `*os.PathError`, and caller cleanup requirements like `Close()`/`Stop()`/`cancel()`).
  - `@throws` (mandatory when returning documented sentinel/typed error states).
  - `@satisfies` (mandatory for active SRS IDs; NEVER reference `[REMOVED]` IDs).
  - `@details` / `@note` / `@warning` (conditional: concurrency guarantees when non-obvious or internally synchronized, multi-method interface contracts, complexity `> O(1)`).
- **Tier 2 (exported constants, struct fields, trivial private helpers):**
  - Concise `// @brief ...` (and `@satisfies` if applicable); no boilerplate `@details`.
- **Named result parameters:** Use ONLY to disambiguate identical return types, document required caller action (e.g., `cancel`), or update values in `defer`; restrict naked returns to very short functions.
- **Implementation comments & examples:** Explain *why* and tricky invariants (never restate syntax); prefer runnable `Example*` functions in `*_test.go`.

```go
// @brief Resolves canonical project root containing .usereq.conf.
// @details Walks ancestor directories lexically in O(D) depth without following external symlinks.
// @param startPath Candidate directory path.
// @return Canonical project base path or ErrNotFound.
// @throws ErrNotFound When no ancestor directory contains .usereq.conf.
// @satisfies REQ-003
func ResolveProjectBase(startPath string) (string, error) { /* ... */ }
```

## 7. Testing
- **Framework:** Use standard `testing` package ONLY. FORBIDDEN: assertion libraries and third-party test frameworks.
- **Actionable failures:** Identify function, inputs, `got` before `want` (`Func(%q) = %v, want %v`). Use `github.com/google/go-cmp/cmp` (`cmp.Equal`, `cmp.Diff` with explicit legend `(-want +got)`, `protocmp.Transform`) for full-structure comparisons—NEVER `reflect.DeepEqual` or brittle serialized string equality.
- **Error checks:** Check error semantics (`errors.Is`, `cmpopts.EquateErrors`, or `err != nil`), NOT exact error message text.
- **Keep going:** Prefer `t.Errorf` over `t.Fatalf`; reserve `t.Fatalf` for setup failures or unrecoverable subtest steps. NEVER call `t.Fatal`/`t.FailNow` from a goroutine other than the test's own goroutine.
- **Structure & helpers:** Use table-driven tests with named struct fields and independent `t.Run` subtests (concise filterable names without spaces or `/`; never identify failures solely by row index `#i`; avoid data-driven branching traps). Use `t.Helper()` and `t.Cleanup()` for setup/teardown helpers—keep validation and failure calls in `Test*` (or return `error` from validation/acceptance helpers). Scope setup per test (`sync.Once` only for expensive teardown-free setup; custom `TestMain` only when the whole package requires shared teardown). Prefer real transports against test-double servers over hand-rolled client mocks.
