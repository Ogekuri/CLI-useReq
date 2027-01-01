# Google C++ Style Guide (Agentic)

**Version:** 0.86.0

## 1. Scope & Precedence
- **Target audience:** LLM coding and review agents targeting **C++20** (no C++23 features, no nonstandard compiler extensions).
- **Documentation precedence:** `Document_Source_Code_in_Doxygen_Style.md` is authoritative for all C++ declaration documentation comments (`/** ... */` or `///` with ONLY the 18 canonical `@tag` tags). Use `//` for implementation-only comments inside bodies (Section 7).

## 2. Headers & Includes
- **Self-contained headers:** Every `.h` MUST compile standalone and include all direct dependencies. Keep inline/template definitions in the `.h` (NEVER use `-inl.h` files). Use `.inc` sparingly only for non-self-contained textual fragments.
- **`#define` guards:** Mandatory on all `.h` files (NEVER `#pragma once`):
  ```cpp
  #ifndef PROJECT_PATH_FILE_H_
  #define PROJECT_PATH_FILE_H_
  // ...
  #endif  // PROJECT_PATH_FILE_H_
  ```
- **Include What You Use (IWYU):** Directly `#include` every header providing a referenced symbol; NEVER rely on transitive includes (even in `foo.cc` for symbols included by `foo.h`).
- **Forward declarations:** Avoid where possible; prefer `#include`. NEVER forward-declare symbols in `namespace std` (undefined behavior).
- **Header function definitions:** Define a function at its public declaration ONLY if trivial/short (`<= 10` lines). Place longer header-required definitions (templates, `constexpr`) in `private:`, an `internal` namespace, or below `// Implementation details only below here`, ensuring ODR safety (`inline`, template, or in-class definition).
- **Include order** (full project-relative paths, no `.` or `..`; alphabetical within each group; 1 blank line between non-empty groups):
  1. Related header (`dir/foo.h` in `dir/foo.cc` or `dir/foo_test.cc`)
  2. C system headers (`<unistd.h>`, `<stdlib.h>`)
  3. C++ standard library headers (`<algorithm>`, `<string>`, `<vector>`)
  4. Third-party library headers
  5. Project headers (`"project/component/file.h"`)
  Place platform-conditional `#ifdef` includes after standard groups.

## 3. Scoping & Storage Duration
- **Namespaces:** Wrap project code in unique `snake_case` namespaces (`namespace proj::comp { ... }  // namespace proj::comp`). Do NOT indent namespace contents. Terminate multi-line namespaces with closing comments.
  - FORBIDDEN: `using namespace foo;` (using-directives), `inline namespace`, declaring anything in `namespace std`, and namespace aliases in public header scope (allowed in `.cc`, function bodies, and `internal_*` namespaces).
  - Name internal namespaces uniquely per header (e.g., `proj::internal_widget`, not bare `proj::internal`).
- **Internal linkage:** Put `.cc`-local definitions in an unnamed namespace (`namespace { ... }  // namespace`) or declare `static`. NEVER use internal linkage in `.h` files.
- **Nonmember & static functions:** Place free functions in namespaces (rarely global). NEVER use a class merely to group unrelated `static` methods.
- **Local variables:** Declare in the narrowest scope possible and initialize at declaration (including inside `if`/`for`/`while`). Exception: hoist expensive objects out of tight loops to avoid repeated construction/destruction.
- **Static & global variables:** Objects with static storage duration MUST be **trivially destructible** (no static `std::string`, `std::map`, `std::unique_ptr`, or `std::shared_ptr`). Mark constant-initialized statics `constexpr` or `constinit`. Avoid dynamic initialization of non-local statics (permitted only if zero order dependencies exist). When dynamic lifetime is unavoidable, use a function-local immortal object: `static const auto& obj = *new T(args...);`.
- **`thread_local` variables:** Prefer `thread_local` for per-thread state. Namespace/class-scope `thread_local` MUST be `constinit` (or wrap dynamic init in a function-scope `thread_local`). Prefer trivial destructors so thread exit cannot trigger cross-`thread_local` use-after-free.

## 4. Classes & Structs
- **Constructors:** NEVER call virtual functions in constructors. Avoid fallible constructor work when exceptions are disabled (use a factory function; avoid two-phase `Init()` on stateless objects).
- **Implicit conversions:** Mark all conversion operators and single-argument constructors `explicit` (except copy/move constructors and single-`std::initializer_list` constructors).
- **Copyable & movable types:** Explicitly state copy/move semantics in `public:` unless trivially obvious (e.g., pure `struct` or non-copyable base):
  - Copyable: declare copy ctor & copy assign (`= default` or custom); add move ops only for meaningful speedup.
  - Move-only: declare move ctor & move assign (optionally `= delete` copy ops).
  - Immovable: `= delete` copy ctor & copy assign (optionally `= delete` move ops).
  - Always declare/delete constructor and assignment operator as a pair. Make polymorphic base classes abstract (protected ctor/dtor or pure virtual method) to prevent slicing.
- **`struct` vs `class`:** Use `struct` ONLY for passive data aggregates (all fields public, no cross-field invariants) or stateless STL traits/functors. Use `class` for anything enforcing invariants or encapsulation.
- **`struct` vs `std::pair`/`std::tuple`:** Prefer a named `struct` whenever fields have meaningful domain names.
- **Inheritance:** Prefer composition over implementation inheritance. Use `public` inheritance ONLY (never `private`/`protected` inheritance). Avoid multiple implementation inheritance. Use `final` on leaf classes when appropriate. Annotate virtual overrides with `override` or `final` and NEVER repeat `virtual`.
- **Operator overloading:** Overload ONLY when semantics are obvious and match built-in conventions; define in the same header/namespace as the type; define non-modifying binary ops as non-members; define `operator==` (and `operator<=>` if a natural total order exists). NEVER overload `&&`, `||`, `,`, unary `&`, or user-defined literals `operator""` (and do not use UDLs).
- **Access control & declaration order:** Make class data members `private:` (constants exempt; `protected:` data members allowed only in `.cc`-local GoogleTest fixtures). Order sections `public:`, `protected:`, `private:` (omitting empty sections). Within each section: (1) types/aliases/enums/nested classes/friend types, (2) struct non-static data members, (3) static constants, (4) factories, (5) ctors & assignment ops, (6) destructor, (7) other functions & friend functions, (8) data members.

## 5. Functions, Ownership & C++ Features
- **Inputs & outputs:** Prefer returning by value (or reference; raw pointer only if nullable) over output parameters. Non-optional inputs: value or `const T&`; optional by-value inputs: `std::optional<T>`; optional non-copyable inputs: `const T*`; non-optional outputs/in-out: `T&`; optional outputs/in-out: `T*`. Never retain a reference parameter past the call (copy or take pointer and document lifetime/non-null). Order inputs before outputs.
- **Function length:** Keep functions small and focused; review/decompose beyond ~40 lines.
- **Overloading & defaults:** Overload only when call sites are unambiguous without knowing which overload is selected (prefer `std::string_view` over `std::string`/`const char*` pairs). Default arguments are FORBIDDEN on virtual functions and forbidden when non-deterministic; prefer overloads when clearer.
- **Return syntax:** Use leading return types by default; use trailing `auto F(...) -> Ret` only for lambdas or when parameter-dependent return types are significantly clearer.
- **Ownership & smart pointers:** Prefer single fixed ownership (`std::unique_ptr` for explicit transfer); pass non-owning raw pointers/references when ownership stays with caller. Avoid `std::shared_ptr` unless justified (primarily immutable `std::shared_ptr<const T>`). NEVER use `std::auto_ptr`.
- **Rvalue references (`&&`):** Use ONLY for move ctors/assignment, `&&`-qualified `*this`-consuming methods, forwarding references with `std::forward`, or benchmark-justified `(const T&, T&&)` pairs.
- **`friend`:** Permitted sparingly, typically within the same file (e.g., builders, unit tests).
- **Exceptions & `noexcept`:** Google C++ disables exceptions (including `std::exception_ptr` and `std::nested_exception`); use status/error returns and assertions. (If a repository explicitly enables exceptions, document all thrown types via `@throws`.) Mark move constructors (and proven-beneficial non-throwing functions) `noexcept` (unconditional when exceptions are disabled).
- **RTTI:** Avoid `dynamic_cast`/`typeid` in production (prefer virtual methods or Visitor; avoid hand-rolled type-tag workarounds); acceptable in unit tests.
- **Casting:** NEVER use C-style `(T)x` (except `(void)x`). Use brace-init `int64_t{x}` for non-narrowing arithmetic conversion, `T(x)` for class types, `static_cast`, `const_cast`, `reinterpret_cast` (aliasing-safe only), `std::bit_cast` for bit-level type punning, and `absl::implicit_cast` for explicit up-casts.
- **Streams:** Use only for simple developer-facing/debug/test I/O (never untrusted/localized end-user I/O). Avoid stateful stream manipulators (`imbue`, `xalloc`, `register_callback`). Overload `<<` only for human-readable value output (use `DebugString()` for internals).
- **Increment/decrement:** Use prefix `++i`/`--i` unless postfix value is needed.
- **`const`, `constexpr`, `constinit`, `consteval`:** Use `const` consistently on API references/pointers (`const T&`, `const T*`) and non-mutating methods (must be safe for concurrent `const` calls unless documented thread-unsafe); omit top-level `const` on pass-by-value parameters in declarations. Place `const` before type (`const int*`) consistently. Use `constexpr` for true constants, `constinit` for constant-initialized mutable statics/`thread_local`, `consteval` for compile-time-only evaluation.
- **Types & portability:** Use built-in `int` (assume >=32-bit) or exact-width `<stdint.h>` types (`int16_t`, `int64_t`, `uint32_t`, `size_t`, `ptrdiff_t`, `uintptr_t` for integer addresses). NEVER use `short`, `long`, `long long`, or `long double` (use IEEE-754 `float`/`double` only). Avoid unsigned integers except for bitmasks or modulo-$2^N$ arithmetic (never merely for non-negativity). Use type-safe formatting and proper serialization (never `printf` or raw memory dumps).
- **Preprocessor macros:** Avoid macros (prefer `inline`, `constexpr`, `enum`, references). NEVER define C++ APIs via macros or leak macros from `.h` files; if exported, prefix with `PROJECT_NAMESPACE_`. Otherwise `#define` immediately before use and `#undef` right after.
- **Literals & `sizeof`:** Use `nullptr` for pointers and `'\0'` for null char (never `0`/`NULL`). Prefer `sizeof(varname)` over `sizeof(type)`.
- **Type deduction (`auto`, CTAD, structured bindings):** Use ONLY when it makes code clearer or safer (e.g., `std::make_unique`, map iterators); never hide non-obvious types. Avoid `decltype(auto)` and avoid deduced return types on public header functions. Use CTAD only on opted-in templates (`std::` or explicit deduction guide). Annotate mismatched structured-binding field names: `auto [/*field=*/local_name, ...] = ...;`.
- **Designated initializers:** Use C++20-compliant field declaration order ONLY.
- **Lambdas:** Use explicit captures whenever the lambda can escape scope. Use `[&]` ONLY when lifetime is obviously shorter than all captures; use `[=]` ONLY for short lambdas without implicit `this` capture. Never use init captures to introduce unrelated new names.
- **Templates, concepts, modules, coroutines & libraries:** Avoid complex template metaprogramming/SFINAE (isolate internally if essential). Prefer `requires(std::integral<T>)` over `template<Concept T>` and `std::enable_if`; rarely define new `concept`s and NEVER expose them in public headers or use concepts for compiler-unenforced semantics. FORBIDDEN: C++20 modules, custom coroutine promise/awaitable types (approved libraries only), `<ratio>`, `<cfenv>`/`<fenv.h>`, `<filesystem>`, non-approved Boost libraries, and nonstandard extensions (`__attribute__`, `#pragma`, VLA, `alloca`, `?:`) outside designated portability headers.
- **Aliases:** Prefer `using` over `typedef`. NEVER expose implementation-convenience aliases in public headers; document compatibility guarantees on public aliases.
- **`switch`:** Require `default:` on non-enum switches (log/handle unexpected values as errors). Annotate intentional non-empty fallthrough with `[[fallthrough]];`.

## 6. Naming & Inclusive Language
- Use inclusive, neutral terminology across identifiers and comments (avoid `master`/`slave`, `blacklist`/`whitelist`, etc.).
- Name descriptively proportional to scope; avoid cryptic abbreviations or letter-deletion; capitalize acronyms as words (`StartRpc`, `HttpServer`).

| Entity | Convention | Examples |
| --- | --- | --- |
| Files | `lower_snake_case` (`.cc`, `.h`, `.inc`, `_test.cc`) | `http_server.h`, `http_server_test.cc` |
| Types / Concepts / Type Template Params | `PascalCase` | `UrlTable`, `PropertiesMap` |
| Functions / Methods | `PascalCase` (trivial accessors/mutators `snake_case`) | `AddEntry()`, `count()`, `set_count()` |
| Variables / Params / Struct Fields | `snake_case` | `table_name`, `num_entries` |
| Class Data Members (non-const) | `snake_case_` (trailing underscore) | `table_name_`, `pool_` |
| Static/Global Constants & Enumerators | `kPascalCase` | `kDaysInAWeek`, `kOutOfMemory` |
| Namespaces | `snake_case` (never nested `std`/`absl`) | `my_project::net` |
| Macros | `PROJECT_CAPS_WITH_UNDER` | `MYPROJECT_ROUND(x)` |

- Exceptions permitted when matching C/STL/Rust-interop conventions (`sparse_hash_map`, `INT_MAX`).

## 7. Comments & Documentation (Doxygen-LLM Aligned)
**Authoritative rule:** All declaration-level documentation comments MUST conform to `Document_Source_Code_in_Doxygen_Style.md`:
- **Delimiters:** Use `/** ... */` or `///` (and postfix `///<` / `/**< ... */` on Tier 2 members/enumerators) for declaration docs; use `//` for implementation-only comments.
- **Canonical tags ONLY (18 max):** `@brief`, `@details`, `@param`, `@param[in]`, `@param[out]`, `@param[in,out]`, `@return`, `@retval`, `@satisfies`, `@throws`, `@exception`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@sa`, `@deprecated`. NEVER invent custom tags.
- **Tier 1 (multi-abstraction headers, classes, structs, exported/non-trivial functions/methods):**
  - `@brief` (mandatory, single line `<= 120` chars, third-person verb phrase for functions e.g. `Returns...`).
  - `@param[in|out|in,out]` (mandatory per parameter; document pointer nullability, ownership/lifetime retention, and output mutation behavior).
  - `@return` / `@retval` (mandatory on non-`void` functions/methods; omit on `void`, constructors, destructors, classes, structs, enums).
  - `@throws` / `@exception` (mandatory when exceptions are enabled and thrown, or for typed error states).
  - `@satisfies` (mandatory for active SRS IDs; NEVER reference `[REMOVED]` IDs).
  - `@details` / `@note` / `@warning` (conditional: synchronization/thread-safety invariants, complexity `> O(1)`, non-obvious side effects).
  - For unified overload sets with identical semantics, place a single umbrella Doxygen block on the first overload or individual blocks where distinct.
- **Tier 2 (enums, constants, public aliases, trivial accessors/overrides, data members with sentinel/invariant semantics):**
  - Concise `@brief` (and `@satisfies` if applicable); optional postfix `///<`.
- **Declaration vs definition:** Put contract/usage Doxygen comments on the declaration (`.h`); put `//` implementation comments on the definition (`.cc`) explaining *why* and tricky invariants without repeating declaration docs.
- **Call-site argument comments:** Prefer named constants, `enum`s, or options structs over magic booleans/literals; as a last resort use `/*param_name=*/value`.
- **TODO comments:** `// TODO: <bug-or-doc-ref> - <actionable description with date/trigger>`.

```cpp
/**
 * @brief Retrieves an iterator positioned at the first entry >= start_word.
 * @details Returned iterator borrows table storage and is invalidated when table is destroyed.
 * @param[in] start_word Lower-bound key prefix.
 * @return Owned iterator, or nullptr if no entry >= start_word exists.
 * @note Safe for concurrent const calls.
 * @satisfies REQ-014
 */
std::unique_ptr<Iterator> GetIterator(std::string_view start_word) const;
```

## 8. Formatting & Portability Exceptions
- **Line length:** Max **80 chars** (exceptions: unbreakable URLs/commands/raw literals, `#include`, `#define` guards, `using`, and Doxygen `@brief` `<= 120` chars).
- **Encoding:** UTF-8; minimize non-ASCII; avoid `u8`, `char16_t`, `char32_t`, and `wchar_t` (except Windows API interop).
- **Indentation & braces:** 2 spaces (NEVER tabs); 4-space hanging indent for wrapped parameters, call arguments, and constructor initializer lists (`:` on wrapped line); opening `{` on same line with preceding space; attributes (`[[nodiscard]]`) precede return type; no indentation inside namespaces; `public:`/`protected:`/`private:` indented 1 space with blank line before non-first sections.
- **Expressions & whitespace:**
  - Floating-point literals MUST have digits on both sides of `.` (`1.0f`, `-0.5`, `1248.0e6`).
  - Pointer/reference attached to type: `char* c;`, `const std::string& s;` — NEVER declare multiple pointer/ref variables on one line.
  - Braces required on `if`/`else`/`for`/`while`/`do` (braces optional only on single-keyword 1–2 line `if` unless repo requires braces); empty loops use `{}` or `continue;` (NEVER bare `;`).
  - No redundant parens in `return expr;`; use punctuation operators (`&&`, `~`), not word operators (`and`, `compl`).
  - Preprocessor `#` ALWAYS at column 0.
  - Two spaces before inline `//` comments; no trailing whitespace; use vertical blank lines sparingly.
- **Consistency & Windows exceptions:** Match legacy non-conformant local code when editing. On Windows: no Hungarian notation, use `.cc` and `#define` guards (no `#pragma once`), wrap `__declspec(dllimport|dllexport)` in macros, allow COM/ATL multiple inheritance only when required, and disable exceptions in ATL/STL where feasible.
