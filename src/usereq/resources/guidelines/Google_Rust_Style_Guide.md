# Rust Style Guide (LLM-Native)

**Version:** 0.88.0

## 1. Scope & Precedence
- Authoritative Rust coding, API-design, and formatting standard for LLM coding agents (distilled from Google Rust Style Guide + public Rust Style Guide / Rust API Guidelines).
- Follow public `rustfmt` and Rust API Guidelines wherever they do not conflict with this guide.
- **API strictness:** Rules on API design are **mandatory** for library code (general, cross-project) and **strong defaults** for application code (favor simplicity/directness over premature generalization).
- **Documentation precedence (CRITICAL):** All item/module doc comments (`///`, `//!`) MUST follow `resources/templates/Document_Source_Code_in_Doxygen_Style.md` (Tier 1/Tier 2 policy, 18 canonical Doxygen tags ONLY, `@satisfies` traceability). Where upstream Rustdoc conventions conflict (e.g., omitting `@brief` on public items or prose-only `# Arguments`/`# Returns` sections), the Doxygen-LLM standard takes precedence.

## 2. Code Organization & Imports
- **Crate & module structure:**
  - Prefer small, focused crates; re-export public APIs from leaf submodules in root modules.
  - Name leaf modules and `.rs` files after their primary user-defined item (e.g., `Foo` -> `mod foo` / `foo.rs`).
  - Keep non-leaf modules to module declarations (`mod ...;`), re-exports (`pub use ...;`), and minimal glue; leaf modules MAY hold `#[cfg(test)] mod tests` and FFI bridge modules (`#[cxx::bridge]`).
  - *(Chromium-only: flat single-directory layout per `rust_library` crate and `chromium::import!()`.)*
- **Imports (`use`):**
  - **No glob imports (`use x::*`)**, except: `use super::*;` in inline modules, `use Enum::*;` inside functions/methods centered on that enum, `pub use submodule::*;` in non-leaf modules, private C++ namespace-merge modules, or reviewer-approved third-party preludes. Avoid defining new preludes.
  - **Module granularity (`imports_granularity = Module`):** Each `use` statement imports from one module only (zero `::` inside `{...}`): `use foo::bar::{Bar, Baz};`.
  - **Trait imports:** Prefer function-local `use path::Trait;` unless used extensively throughout the file.
  - **Function calls:** Import parent module and qualify cross-module free function calls (`mem::transmute(y)`), except disambiguated C++ interop names, colliding module names, or single-purpose small crates.
  - **Types & traits:** Import and reference unqualified (`Regex`), except disambiguating common names (`io::Error` or `as IoError`), huge type groups, macros/generated code, or dependency-heavy files.

## 3. Formatting (`rustfmt`)
- Run `rustfmt`; do not hand-format against it.
- Canonical settings (when supported on active toolchain): `max_width = 100`, `hex_literal_case = Lower` (`0xab12`), `format_macro_matchers = true`, and explicit `\u{...}` escapes for invisible Unicode characters.
- Allow `#[rustfmt::skip]` ONLY for justified manual tabular/matrix alignment or generated code—NEVER for personal style preferences.

## 4. Ownership, Borrowing & Function Signatures
- **Ownership:** Prefer unique ownership and borrowing over `Rc`/`Arc` (use shared pointers only when ownership graphs would be unreasonably complex).
- **Borrowing vs cloning:** Use `.clone()` only for genuine deep copies (or cheap `Rc`/`Arc` handle clones), never as a lazy workaround for borrowing.
- **Flexible immutable borrows:** Accept `&T` (not `&Box<T>`), `&[T]` (not `&Vec<T>`), `&str` (not `&String`), `Option<&T>` (not `&Option<T>`), unless expecting non-linear rope/cord data.
- **Collections vs iterators:**
  - In libraries, prefer returning concrete iterators or `impl Iterator` over `Vec<T>` unless callers need an owned/random-access `Vec`, the function constructs/returns an existing `Vec`, or loop simplicity dominates.
  - In libraries, accept `impl IntoIterator` for read-only iteration; in application code, `&[T]` and `Vec<T>` are fine when simpler.
- **`impl Into<T>`:** Use selectively in libraries when call-site ergonomics justify generic monomorphization cost; almost never in application code.
- **Enums over `bool`:** Use descriptive `enum` parameters instead of ambiguous `bool` flags (if `bool` is kept, document meaning clearly).

## 5. Error Reporting & Panics
- **`Option<T>`:** Simple, self-evident absence/failure needing no diagnostic context (e.g., `checked_add`, lookup miss).
- **`Result<T, E>`:** Recoverable failures where caller needs structured error context (e.g., I/O, parsing, external boundaries).
- **`panic!`:** Violated internal invariants/caller bugs only (or tests / developer-facing CLI tools unless the codebase requires panic-free `Result`).
- **Pattern matching over unwrap:** Use `if let` / `match` / `let ... else` instead of `is_some()` + `.unwrap()`.
- **`expect` over `unwrap`:** When panicking on an invariant unexpressible in the type system, use `.expect("invariant reason")` rather than `.unwrap()`.
- **No `panic::catch_unwind`:** Forbidden in first-party code (must remain compatible with `panic=abort`).
- **Assertions with context:** Add format context strings to `assert!` whenever explaining an invariant, logging failing values, or distinguishing caller misuse from internal bugs; do not merely restate the boolean expression.

## 6. Types, Traits & API Design
- **Newtypes vs aliases:** Use single-field tuple-struct newtypes for semantic distinctness, dedicated APIs, future representation flexibility, or preventing unit/domain mix-ups (`Day`/`Month`/`Year`).
- **Named fields:** Prefer structs with named fields over multi-element tuples or non-newtype tuple structs (except trivial local scopes).
- **Traits:**
  - Implement standard traits proactively in libraries, on-demand in applications.
  - Implement standard library traits (`FromStr`, `From`, `TryFrom`, `Display`, `AsRef`, etc.) instead of ad-hoc equivalent methods; pair primary `From` impls with explicit constructors (`new`, `from_foo`).
  - Prefer `#[derive(...)]` over manual impls whenever possible.
  - Prefer generics (`T: Trait` / `impl Trait`) over `dyn Trait` in libraries unless code size or heterogeneity requires dynamic dispatch.
  - Define traits ONLY for generic bounds, `impl`/`dyn Trait` boundaries, or extension traits; use inherent `impl` blocks for regular methods (never traits just for code organization).
  - **Extension traits:** Name `<Target>Ext`; normally owned by the type's owning crate/team to avoid method collisions.
  - **Common trait rules:** Error types SHOULD implement `Copy` when feasible; implement `Copy` when future compatibility is clear; implement `Clone` except for external resource handles; implement `Default` if `new()` or a natural default exists (always on all-public options structs for `..Default::default()`); prefer `PartialEq`/`PartialOrd` over `Eq`/`Ord` unless reflexivity/total order holds; map keys MUST implement `Hash + Eq` (+ `Ord` if totally ordered).
- **Getters, setters & paired APIs:**
  - `foo(&self) -> &T` (or `T` if `Copy`), `foo_mut(&mut self) -> &mut T`, `set_foo(&mut self, v: T)`, `take_foo(&mut self) -> Option<T>`, `replace_foo(&mut self, v: T) -> T`, `with_foo(&self, f: impl FnOnce(&T) -> R) -> R`, `with_mut_foo(...)` (prefer closure accessors over leaking `MutexGuard`/`RefCell` guards).
  - Implement expected API sets together (`len()` + `is_empty()`).
- **API stability & attributes:**
  - Apply `#[non_exhaustive]` on cross-team public enums and all-public structs likely to grow (exempt closed ontologies, 2-state enums, or FRU-intended structs).
  - Apply `#[must_use]` on pure functions, critical-return functions (not already returning `Result`/other `#[must_use]` types), error types, and lazy computations.
  - Mark public `const fn` ONLY when guaranteed to remain `const` long-term.
  - NEVER access third-party `#[doc(hidden)]` items.
  - Use operator overloading ONLY for mathematical/logical semantics.
  - NEVER execute code before `main()` (no `ctor`-style pre-main hooks).
  - NEVER use unstable (`#![feature(...)]`) Rust features in standard projects.

## 7. Concurrency, Macros & Implementation Idioms
- **Mutex poisoning:** NEVER recover inner data from a poisoned `Mutex`. *(Platform-specific: Chromium uses sequences instead of `std::thread`/`async`; Fuchsia uses `fuchsia_sync::Mutex`.)*
- **Macros:** Prefer in order: (1) normal functions/types/traits/modules -> (2) `macro_rules!` -> (3) codegen -> (4) `proc_macro`. Avoid macro dialects that harm tooling and refactoring.
- **Type inference:** Annotate types on variable bindings (not turbofish unless forced) whenever generic returns (`.into()`, `.parse()`) or iterator chains obscure the type.
- **Matching `#[non_exhaustive]`:** Explicitly list known variants (grouping ignored ones with `_ => {}`) rather than collapsing everything into `_`; use `if let` / `let ... else` when matching a single variant.
- **Iterators vs loops:** Use short, clear combinators (`values.iter().any(...)`); replace long/stateful combinator chains, `Iterator::for_each`, or inline `for`-header chains with named iterator variables or explicit `for` loops.
- **String formatting:** Prefer `format!` / `write!` over chaining `> 2` `+` concatenations or repeated `str::replace` on templates.

## 8. Naming Conventions
- Follow Rust stdlib naming (`UpperCamelCase` types/traits/variants, `snake_case` functions/methods/modules/vars, `SCREAMING_SNAKE_CASE` consts/statics).
- **Conversions:** `as_*` (cheap `&self` borrow), `to_*` (expensive `&self` conversion), `into_*` (consuming `self` conversion).
- **Constructors:** `new()`, `new_with_<x>()`, fallible `try_new()`, value conversion `from_<x>()` paired with `From`.
- **Lifetimes:** Descriptive names on types (`'input`, `'conn`); anonymous `'_` where accepted; single-letter `'a`/`'b` only for simple input-output links or local HRTBs (`<= 2` lifetimes).
- **Generics:** Short descriptive letters/names tied to role or primary bound (`T`/`U` for general unconstrained types).
- **Abbreviations:** Avoid obscure abbreviations or vowel-stripping; allow universally standard abbreviations (`IpAddr`, `Utf8`, `Io`).

## 9. Documentation Comments (Doxygen-LLM Aligned) & Unsafe Code
- **Doc comments (`///`, `//!`):**
  - Use `///` on items and `//!` at module top; use `//` for internal implementation comments and TODOs (mixing `///` + `//` on the same item is permitted).
  - Format ALL item doc comments per `Document_Source_Code_in_Doxygen_Style.md` using ONLY the 18 canonical Doxygen tags (`@brief`, `@details`, `@param`, `@return`, `@throws`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@deprecated`, `@satisfies`, etc.):
    - **Tier 1** (`pub` items, structs/enums/traits, non-trivial functions): `@brief` (`<= 120` chars), `@param`, `@return` (omit on `()`), `@throws` (if returning `Result`/error), `@satisfies` (when implementing/verifying active SRS IDs), conditional `@details`.
    - **Tier 2** (types, constants, trivial private helpers): `@brief` + `@satisfies` (if applicable); zero filler boilerplate.
  - Document panic conditions via `@warning` or `@pre`, and `unsafe` API soundness invariants via `@pre` and `@warning` (replacing bare `# Safety`/`# Panics` prose headers so Doxygen parsers extract them cleanly).
  - Prefer direct `///`/`//!` comments over macro-generated docs.
- **Unsafe code:**
  - Avoid `unsafe` unless impossible in safe Rust; isolate inside minimal safe abstractions.
  - Document soundness contract on `unsafe fn`/`unsafe trait` via `/// @pre` + `/// @warning`.
  - Precede EVERY `unsafe { ... }` block / `unsafe impl` with a `// SAFETY: <concrete soundness proof>` comment and technical justification for why safe Rust cannot be used.
- **Testing:** Follow `HDT_Test_Authoring_Guide.md` and the target repository's test framework (standard `#[test]` + `cargo test`, or repo-specific harness when configured), annotating tests with `/// @satisfies <REQ-ID>`.
