# TypeScript Style Guide (LLM-Native)

**Version:** 0.86.1

## 1. Scope & Precedence
- Authoritative TypeScript/JavaScript coding standard for LLM coding agents (distilled from Google TypeScript Style Guide). Uses RFC 2119 semantics (`MUST`/`SHOULD`/`MAY`).
- **Documentation precedence (CRITICAL):** All source doc comments (`/** ... */`) MUST follow `resources/templates/Document_Source_Code_in_Doxygen_Style.md` (Tier 1/Tier 2 policy, ONLY the 18 canonical Doxygen tags, `@satisfies` traceability). Where upstream Google JSDoc rules conflict (e.g., `@fileoverview`, `@desc`, `@nocollapse`, or omitting `@brief`/`@param`/`@return` on Tier 1 exported functions), the Doxygen-LLM standard takes precedence.

## 2. File Basics & Structure
- **Encoding & whitespace:** UTF-8; ASCII `0x20` horizontal space only (escape all other whitespace in strings); use special escapes (`\'`, `\"`, `\\`, `\b`, `\f`, `\n`, `\r`, `\t`, `\v`), NEVER legacy octals; use literal printable Unicode (`'μs'`) and `\uXXXX` + comment for non-printable chars (`'\ufeff'`).
- **File section order** (separated by 1 blank line each): (1) copyright/license comment (if required), (2) file-level Doxygen doc block (if needed), (3) imports, (4) implementation.

## 3. Modules, Imports & Exports
- **ES modules ONLY:** NEVER use `namespace Foo {}`, legacy `module Foo {}`, `/// <reference .../>`, or `import x = require(...)` (namespaces allowed only for third-party interop).
- **Imports:**
  - Use named (`import {Foo} from './foo';`) for frequent/clear symbols and namespace (`import * as tableview from './tableview';`) for large APIs or colliding names (`Model`/`Controller`); use default imports ONLY for external libraries requiring them; use side-effect imports (`import '...';`) ONLY for intentional load side effects.
  - Prefer relative paths (`./`, `../`) within the same project; avoid deep `../../../` chains.
  - Prefer `import type {T}` / `import {type T, val}` and `export type {T}` for type-only references (`isolatedModules`-safe).
  - Resolve collisions via namespace imports or upstream renaming before `as` aliases.
- **Exports:**
  - **Named exports ONLY** (`export class Foo`, `export function bar`); NEVER use `export default`.
  - Minimize exported surface; export only externally consumed symbols.
  - **No mutable exports (`export let`):** Expose mutable module state via explicit getter functions; finalize conditional exports during module evaluation (`export const Api = pickApi();`).
  - **No static-only container classes:** Export top-level functions and `const` values instead.

## 4. Variables, Literals & Data Structures
- **Declarations:** `const` by default, `let` only when reassigned, NEVER `var`; one variable per declaration; never reference before declaration.
- **Arrays:** NEVER call `Array()` / `new Array()`; use `[]` literals or `Array.from<T>({length: n}).fill(0)`. NEVER attach non-numeric properties to arrays. Only spread iterables into arrays (`[...iter]`), never primitives/`null`/`undefined`. For optional destructured array params, put defaults on LHS and `= []` on RHS: `([a = 4, b = 2] = [])`.
- **Objects:** NEVER use `new Object()`; use `{}`. NEVER use unfiltered `for...in` (filter with `Object.hasOwn`/`hasOwnProperty`, or prefer `for...of Object.keys/values/entries()`). Only spread plain objects into objects (`{...obj}`), never arrays/primitives/class instances. Keep destructured object params flat (1 level, unquoted shorthands, LHS defaults, optional param `= {}`). Do not mix quoted/computed non-symbol keys with unquoted keys in object literals.
- **Strings:** Use single quotes `'...'` (or template literals `` `...` `` to avoid escaping `'` or for multi-part interpolation/multi-line text); NEVER use backslash line continuations inside strings.
- **Numbers:** Use lowercase `0x`, `0o`, `0b`; never leading zero on decimals.
- **Type coercion & parsing:**
  - Allowed coercions: `String(x)`, `Boolean(x)` (NEVER `new String/Boolean/Number`), template literals, `!!x` (NEVER redundant `!!` inside `if`/`for`/`while`).
  - **Enums:** NEVER coerce enum values (or enum unions) implicitly or explicitly to boolean; ALWAYS compare explicitly (`level !== Level.NONE`).
  - **Numeric parsing:** Use `Number(s)` + explicit `Number.isFinite()`/`Number.isNaN()` check (plus `Math.trunc`/`Math.floor` for ints). NEVER use unary `+s`. NEVER use `parseInt`/`parseFloat` for base-10 (allowed only for non-base-10 after regex digit validation).

## 5. Classes & Functions
- **Classes:**
  - No trailing semicolon on `class Foo {}` declarations or method declarations; require semicolon on class expressions (`const C = class {};`). Separate constructor and methods with 1 blank line.
  - Omit empty or pure `super(...)`-forwarding constructors (keep when parameter properties, visibility modifiers, or decorators exist). Always call constructors with `()`: `new Foo()`.
  - **No `#private` fields:** Use TypeScript `private`/`protected` modifiers. NEVER bypass `private` via `obj['prop']`. Mark never-reassigned properties `readonly`.
  - Prefer **parameter properties** (`constructor(private readonly svc: Svc) {}`) and direct field initializers (`items: string[] = [];`); avoid mutating instance shape post-constructor (init optional fields to `undefined` if needed).
  - Never write redundant `public` modifier EXCEPT on non-`readonly` public constructor parameter properties.
  - Prefer module-local functions over `private static` methods. NEVER use `this` in static methods; call static methods directly on the declaring class (not subclasses or dynamic class vars).
  - **Accessors:** Getters MUST be pure (no observable side effects); avoid pass-through getter/setter pairs with zero logic (expose property or `readonly`); NEVER define via `Object.defineProperty`.
  - **Computed class properties:** Allowed ONLY for `Symbol` (e.g., `[Symbol.iterator]`).
  - `toString()` overrides MUST never throw or cause visible side effects.
  - NEVER modify built-in prototypes or add globals; avoid direct `prototype` manipulation and mixins.
- **Functions:**
  - Prefer `function foo()` declarations for named functions (arrow functions OK when typing via interface or nested inside methods needing lexical `this`).
  - NEVER use anonymous `function() {}` expressions (use arrow functions; exception: generators `function*` or required dynamic `this`).
  - **Arrow bodies:** Use concise expression bodies ONLY when the return value is used; use block bodies `{ ... }` (or `void expr`) when return value is ignored.
  - **Callbacks & `this`:** Wrap callbacks in arrow functions to prevent arity/optional-arg bugs (e.g., `.map(n => parseInt(n, 10))` not `.map(parseInt)`). Only use `this` inside class constructors/methods, explicit `this:` functions, or arrows enclosed by them. Avoid arrow-function class properties except for event handlers needing a stable reference for `removeEventListener` (never use `.bind()` inline in `addEventListener`).
  - **Parameters & formatting:** Default initializers MUST be pure (no side effects or shared mutable defaults); prefer destructured options objects for many optional params. Use `...rest` (no space after `...`) instead of `arguments`, and spread instead of `.apply()`. Attach `*` to `function*`/`yield*`. No blank lines at start/end of function bodies.

## 6. Control Flow, Exceptions & Disallowed Features
- **Braces:** Always brace `if`/`else`/`for`/`do`/`while` (single-line `if (x) doFoo();` MAY omit braces). Avoid assignment in conditions (if intentional, wrap in double parens `while ((x = next()))`).
- **Iteration:** Prefer `for...of` for arrays/iterables (`Object.keys/values/entries` for plain objects); NEVER `for...in` on arrays.
- **Equality:** ALWAYS use `===` and `!==` (exception: `x == null` / `x != null` permitted to test `null | undefined`).
- **Switch:** MUST end with `default:` (even if empty); non-empty `case` blocks MUST NOT fall through (`break`/`return`/`throw`).
- **Grouping:** Keep parentheses where precedence isn't obvious; omit redundant parens around entire expressions after `return`, `throw`, `typeof`, `void`, `delete`, `in`, `of`, `yield`.
- **Exceptions:** Prefer throwing `Error` subclasses via `new Error(...)` over ad-hoc error wrappers; NEVER throw/reject non-`Error` values. In `catch (e: unknown)`, assume `Error` via narrowing/assertion (only handle non-`Error` if a known external API violates this, with a comment). Keep `try` blocks tightly scoped (except wrapping hot loops). Empty `catch` blocks require a justifying comment.
- **Disallowed:** Relying on ASI (always end statements with `;`), `const enum`, `debugger`, `with`, `eval` / `new Function(...)`, non-standard/draft ECMAScript features, custom decorators (use framework decorators only, placed directly above target with zero blank lines).

## 7. Type System & Toolchain
- **Inference:** Omit trivially inferred annotations (`const x = 15`, `new Set<string>()`), annotate empty generic collections/complex returns where clarity or type-checking benefits. Explicit function return types are encouraged on exported APIs.
- **Nullability:** NEVER bake `| null` or `| undefined` into reusable `type` aliases; attach nullability at usage sites. Prefer optional `?` properties/params over `| undefined`.
- **Interfaces & structural types:** Prefer `interface` over object-literal `type` aliases; annotate object literals with `: Foo` (NEVER `as Foo`) so excess-property checks catch drift.
- **Arrays & records:** Use `T[]` / `readonly T[]` / `T[][]` for simple types; `Array<Complex>` / `ReadonlyArray<Complex>` for unions/objects/nested readonly. Prefer `Map`/`Set` over index signatures; name index-signature keys meaningfully (`{[fileName: string]: number}`). Keep mapped/conditional types minimal—prefer explicit interfaces when clearer.
- **Avoid `any`, `{}`, wrappers, unsafe assertions:**
  - Prefer specific types or `unknown` (+ type guards) over `any`; justify unavoidable test/mock `any` with an inline comment.
  - Avoid `{}` (use `unknown`, `Record<string, T>`, or `object`) and uppercase wrappers (`String`/`Boolean`/`Number`/`Object`).
  - Avoid return-type-only generics; avoid `as T` and `x!` without runtime checks or justifying comment; ALWAYS use `as` (never `<T>x`); double-cast ONLY via `as unknown as T`.
  - Use tuples (`[string, string]`) or inline object types (`{host: string; port: number}`) instead of trivial `Pair` interfaces.
- **Compiler checks:** Code MUST pass `tsc --noEmit` cleanly; NEVER use `@ts-ignore`, `@ts-nocheck`, or production `@ts-expect-error`.

## 8. Naming Conventions
- ASCII letters, digits, underscores (constants & structured tests only); avoid `$` except framework conventions (e.g., RxJS `Observable$`).
- No type-redundant decorations (`IMyInterface`, `opt_`, Hungarian `kFoo`, leading/trailing `_` on private members, bare `_` identifier).
- Treat acronyms as words in camelCase (`loadHttpUrl`, `customerId`, not `loadHTTPURL`/`customerID`). Avoid obscure or vowel-stripped abbreviations (single-letter vars OK only in `<= 10`-line local non-API scope).
- **Casing:** `UpperCamelCase` (classes, interfaces, types, enums, decorators, type params, TSX components); `lowerCamelCase` (vars, params, functions, methods, properties, module namespace aliases); `CONSTANT_CASE` (module-level constants, `static readonly` class constants, enum members); `snake_case` filenames (or consistent repo convention). Local aliases preserve source casing.

## 9. Comments & Documentation (Doxygen-LLM Aligned)
- **Doc comments (`/** ... */`) vs implementation comments (`//`):**
  - Use `/** ... */` exclusively for Doxygen documentation blocks; use `//` for implementation comments (multi-line implementation comments use consecutive `//`, never `/* ... */` boxes).
  - Place doc blocks **before** any decorators (`/** ... */` -> `@Component(...)` -> `export class ...`).
  - Inline parameter-name comments (`fn(a, /* shouldRender= */ true)`) are allowed when clarifying booleans/literals (prefer options interfaces when cleaner).
- **Mandatory Doxygen-LLM rules (`Document_Source_Code_in_Doxygen_Style.md`):**
  - Use ONLY the 18 canonical Doxygen tags (`@brief`, `@details`, `@param`, `@return`, `@retval`, `@throws`, `@exception`, `@satisfies`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@sa`, `@deprecated`). Do NOT emit non-canonical JSDoc/Closure tags (`@fileoverview`, `@desc`, `@implements`, `@enum`, `@private`, `@override`, `@nocollapse`, `@type`) in doc blocks.
  - **Tier 1** (exported functions/classes/methods and non-trivial internals): `@brief` (`<= 120` chars), `@param` for every parameter (including constructor parameter properties; omit redundant TypeScript signature types unless adding domain constraints), `@return` on non-`void` returns, `@throws` when throwing, `@satisfies` for active SRS IDs, conditional `@details`.
  - **Tier 2** (interfaces, types, enums, constants, trivial private helpers): `@brief` + `@satisfies` (when applicable); zero mechanical boilerplate.
  - Put each tag on its own line; indent wrapped tag continuations by 4 spaces; use Markdown lists inside doc blocks when enumerating items.
  - Mark deprecated symbols with `@deprecated <replacement>`.
- **Consistency & generated code:** Match existing file conventions only where they do not violate this guide; brand-new files MUST follow this guide; generated code is exempt except public identifiers referenced by hand-written code.
