# Google Python Style Guide (Agentic)

**Version:** 0.86.1

## 1. Scope & Precedence
- **Target audience:** LLM coding and review agents.
- **Documentation precedence:** `Document_Source_Code_in_Doxygen_Style.md` is authoritative for all Python docstrings. Do NOT emit Google-style `Args:`, `Returns:`, `Yields:`, `Raises:`, or `Attributes:` prose headings. Use Doxygen-LLM `"""! ... """` (or `""" ... """` per repository convention) with ONLY the 18 canonical `@tag` tags (Section 3.8).
- **Formatting tools:** Follow repository auto-formatter (`ruff`/`black`/`pyink`) and static checkers (`pylint`/`mypy`/`pytype`).

## 2. Python Language Rules

### 2.1 Lint & Unused Arguments
- Run configured linters (`pylint`/`ruff`) cleanly.
- Suppress false positives inline with symbolic names and brief rationale: `# pylint: disable=invalid-name  # WSGI method name`. Never use deprecated `pylint: disable-msg`.
- Suppress unused parameters by deleting them at function entry with a comment (`del beans, eggs  # Unused.`) rather than renaming to `_` or `unused_*` (which breaks keyword-argument callers).

### 2.2 Imports & Packages
- Import packages and modules ONLY (`import x`, `from pkg import mod`); do NOT import individual functions, classes, or constants.
- **Exemptions:** Import symbols directly from `typing`, `collections.abc`, and `typing_extensions` (and legacy `six.moves`).
- Use `from pkg import mod as alias` only to resolve name collisions, avoid public-parameter conflicts, shorten excessively long names, or disambiguate generic module names (`from storage.fs import options as fs_options`).
- Use `import pkg as alias` only for universal abbreviations (`import numpy as np`).
- ALWAYS use full absolute package paths; NEVER use relative imports or assume the script's directory is on `sys.path`.

### 2.3 Exceptions & Assertions
- Prefer built-in exceptions (`ValueError`, `TypeError`, `KeyError`, `RuntimeError`) when semantics match.
- Custom exceptions MUST inherit from `Exception` (or a specific subclass), end in `Error`, and avoid redundant module repetition (`foo.FooError`).
- NEVER use `assert` in production code for input validation, control flow, or type narrowing (`assert` is stripped under `-O`); production code MUST behave identically if every `assert` is removed. (`assert` is standard and expected in `pytest` tests.)
- NEVER use bare `except:` or broad `except Exception:` unless re-raising or creating an explicit top-level isolation boundary (e.g., worker thread/CLI boundary) that records and handles the failure.
- Minimize statements inside `try:` blocks so unrelated exceptions are not masked. Use `finally:` or context managers for cleanup.

### 2.4 Mutable Global State
- Avoid mutable module-level variables and mutable class attributes.
- If strictly required, mark internal (`_state`), restrict external access to public functions/methods, and document the design rationale in comments.
- Module-level immutable constants are encouraged: `PUBLIC_CONST` / `_INTERNAL_CONST`.

### 2.5 Nested Classes & Functions
- Permit inner classes and nested functions ONLY when closing over a local variable other than `self`/`cls` (e.g., decorators/closures).
- Do NOT nest a function merely to hide it; define a module-level `_helper` so unit tests can import and test it directly.

### 2.6 Comprehensions & Generator Expressions
- Allow list/dict/set comprehensions and generator expressions ONLY for simple cases (single `for` clause and at most one simple `if` filter).
- NEVER write nested/multiple `for` clauses or multiple filter expressions in comprehensions; use explicit loops instead.

### 2.7 Default Iterators & Operators
- Use container default iterators and membership tests: `for k in d:`, `if x in seq:`, `for line in f:`, `for k, v in d.items():`.
- Avoid `d.keys()` for iteration and `f.readlines()` when streaming lines. NEVER mutate a container while iterating over it.

### 2.8 Generators
- Use generators for lazy sequences to reduce memory overhead.
- If a generator holds expensive resources, guarantee deterministic cleanup (e.g., context manager wrapper).
- Document yielded element semantics using `@return` and `@details` in Doxygen-LLM format (NEVER `Yields:`).

### 2.9 Lambdas & Conditional Expressions
- **Lambdas:** Single-line expressions (`<= 60–80` chars) only; prefer generator expressions over `map()`/`filter()` + `lambda`; use `operator` module functions (`operator.mul`) for standard operations; otherwise define a named function.
- **Ternary (`a if cond else b`):** Simple cases only where each of true-expr, `if`-expr, and `else`-expr fits on one line; otherwise use a standard `if`/`else` block.

### 2.10 Default Argument Values
- NEVER use mutable objects (`[]`, `{}`, `set()`) or import-time dynamic expressions (`time.time()`, unparsed CLI flags) as default argument values.
- Use `None` (creating the mutable container inside the body) or immutable defaults (`()`, `frozenset()`).

### 2.11 Properties, Getters & Setters
- Expose plain attributes publicly when no logic is needed; do NOT wrap trivial get/set in `@property` or getter/setter methods.
- Use `@property` ONLY for cheap, unsurprising, side-effect-free derived values or read-only/validated access; avoid properties on logic subclasses may override/extend; avoid manual descriptors.
- Use explicit `get_x()` / `set_x()` methods when access has significant cost, side effects, or state invalidation. Never silently convert an existing `@property` into a costly operation; break visibly to explicit methods.

### 2.12 True/False Evaluations
- Prefer implicit boolean truthiness (`if not users:`, `if seq:`) with mandatory caveats:
  - ALWAYS test `None` via `is None` / `is not None`.
  - NEVER compare booleans using `== False` / `== True`; use `if not x:` (or `if not x and x is not None:` to distinguish `False` from `None`).
  - Prefer `if seq:` / `if not seq:` over `len(seq) > 0` / `len(seq) == 0`.
  - Compare known integers (not `len()` results) explicitly against `0` (`if i % 10 == 0:`).
  - Remember `'0'` is truthy.
  - For NumPy arrays, check `.size` (`if not arr.size:`) rather than implicit truthiness.

### 2.13 Lexical Scoping, Decorators, Threading & Power Features
- **Lexical scoping:** Any assignment to a variable inside a block binds that name as local across the entire block.
- **Decorators:** Use judiciously; state decorator nature in `@brief`/`@details`; write unit tests; avoid external I/O or runtime dependencies at decoration/import time. NEVER use `@staticmethod` (use a module-level function unless an external API requires it). Use `@classmethod` ONLY for named constructors or class-specific routines managing necessary class/process state.
- **Threading:** NEVER rely on atomicity of Python built-ins (`dict`, variable assignment). Communicate between threads via `queue.Queue`; synchronize via `threading.Condition` and `threading` locks.
- **Power features:** Avoid custom metaclasses, bytecode manipulation, on-the-fly compilation, dynamic reparenting, import hacks, unnecessary `getattr` reflection, and `__del__` finalizers. Standard-library abstractions (`abc.ABCMeta`, `dataclasses`, `enum`) are permitted.
- **`__future__` imports:** Encouraged for forward compatibility (e.g., `from __future__ import annotations`); retain until minimum supported Python version makes them obsolete.

### 2.14 Stateful Resources
- Explicitly close files, sockets, DB connections, `mmap` handles, and similar resources using `with` statements (or `contextlib.closing()` for non-context-manager closeables).
- NEVER rely on `__del__` / garbage collection for cleanup. If context management is infeasible, document exact lifetime ownership in `@details`/`@note`.

## 3. Python Style & Formatting Rules

### 3.1 Semicolons, Line Length & Parentheses
- **Semicolons:** NEVER end lines with `;` or place multiple statements on one line with `;`.
- **Line length:** Max **80 characters** (exceptions: long imports, URLs/paths/flags in comments, unbreakable constant strings, `# pylint: disable=...` directives, formatter-unbreakable lines, and Doxygen `@brief` lines up to 120 chars).
- **Line continuation:** NEVER use backslash `\` for explicit statement continuation; use implicit joining inside `()`, `[]`, `{}`. Break at the highest syntactic level. (Backslash newline escapes inside string literals are permitted.)
- **Parentheses:** Omit redundant parens in `if`, `while`, and `return` statements except for implicit line continuation or 1-element tuples `(item,)`.

### 3.2 Indentation, Trailing Commas, Blank Lines & Whitespace
- **Indentation:** 4 spaces; NEVER tabs. Align wrapped elements vertically with the opening delimiter OR use a 4-space hanging indent with nothing after the opening delimiter. Align closing delimiter on its own line with the opening line.
- **Trailing commas:** Include a trailing comma when the closing `)`, `]`, `}` is on a separate line (and on 1-element tuples).
- **Blank lines:** 2 blank lines between top-level functions/classes; 1 blank line between methods and between a class docstring and its first method; 0 blank lines immediately after `def ...:`; single blank lines inside bodies for logical grouping.
- **Whitespace:**
  - No spaces inside `()`, `[]`, `{}`.
  - No space before `,`, `;`, `:`, or call/index `(`/`[`; space after `,`, `;`, `:` (except end-of-line).
  - No trailing whitespace.
  - Single space around `=`, comparisons (`==`, `!=`, `<`, `in`, `is`), and boolean ops (`and`, `or`, `not`).
  - No spaces around `=` in keyword arguments or untyped parameter defaults (`f(x=1)`); ALWAYS put spaces around `=` when a type annotation is present (`def f(x: int = 1):`).
  - NEVER vertically align tokens (`=`, `:`, `#`) across consecutive lines with extra spaces.

### 3.3 Shebang, Imports Formatting & Statements
- **Shebang:** Only on directly executable scripts: `#!/usr/bin/env python3` (or `#!/usr/bin/python3`).
- **Imports formatting:** Place at file top immediately after module docstring, one import per line (multi-symbol single-line imports allowed for `typing`, `collections.abc`, `typing_extensions`). Group in order:
  1. `from __future__ import ...`
  2. Standard library
  3. Third-party packages
  4. Local repository packages (all local sub-packages together)
  Sort each group lexicographically (case-insensitive) by full import path.
- **Statements:** One statement per line. Single-line `if cond: action()` is allowed ONLY if it fits on one line with no `else`; NEVER use single-line `try`/`except`.

### 3.4 Strings, Logging & Error Messages
- Format strings with f-strings, `%`, or `.format()`. A single `a + b` join is fine; NEVER format via chained `+` or accumulate strings in loops with `+`/`+=` (collect into a `list` and `''.join()`, or use `io.StringIO`).
- Keep quote character (`'` or `"`) consistent per file (switch quote only to avoid backslash-escaping quotes). Always use `"""` for docstrings; prefer `"""` for multiline strings, avoiding stray indentation via implicit string concatenation or `textwrap.dedent("""\ ...""")`.
- **Logging:** ALWAYS pass a literal `%`-format pattern string as the first argument with values as subsequent arguments (`logger.error('Failed %r: %r', path, err)`). NEVER pass pre-formatted f-strings to logger methods.
- **Error messages:** Accurately describe the exact failure condition (e.g., `if not 0 <= p <= 1:` handles `NaN`), make interpolated values unambiguous (`{p=}`, `%r`), and keep static text greppable.

### 3.5 Naming & File Layout
- Use descriptive names; avoid ambiguous abbreviations and redundant type suffixes (`id_to_name_dict`).
- Filenames MUST end in `.py` with `lower_with_under` and NO dashes (`-`).
- Avoid single-character names except: narrow loop counters/iterators (`i`, `j`, `k`), `e` in `except`, `f` in `with`, private unconstrained type vars (`_T`, `_P`), or established mathematical notation (cite source in comment/docstring + narrowly scoped `pylint: disable=invalid-name`; still use descriptive names for public APIs).
- NEVER define `__dunder__` names (Python-reserved). Avoid double-leading-underscore `__private` name mangling; prefer single leading `_` for internal/protected symbols.
- Group related classes and functions in the same module (no one-class-per-file rule).

| Entity | Public | Internal |
| --- | --- | --- |
| Packages / Modules | `lower_with_under` | `_lower_with_under` |
| Classes / Exceptions / Type Aliases | `CapWords` | `_CapWords` |
| Functions / Methods / Variables / Params | `lower_with_under` | `_lower_with_under` |
| Global / Class Constants | `CAPS_WITH_UNDER` | `_CAPS_WITH_UNDER` |
| Unit tests | `test_<unit>_<state>` | — |

### 3.6 Main & Function Length
- Keep all modules safely importable with zero top-level execution side effects.
- Executable modules MUST put entrypoint logic in `def main(...)` guarded by `if __name__ == '__main__': main()` (or `app.run(main)` under `absl`).
- Keep functions small and focused; consider decomposing functions exceeding ~40 lines.

### 3.7 Type Annotations
- Annotate public APIs, complex/error-prone code, and stable modules.
- Omit annotations on `self`/`cls` unless `typing.Self` is required; return annotation on `__init__` (`-> None`) is optional unless required by repo strictness. Use `Any` only when a type genuinely cannot be expressed.
- **Line breaking:** Put one parameter per line with trailing comma when wrapping, aligning closing `)` with `def`. Break between parameters, never between parameter name and type; use a `TypeAlias` (`CapWords` / `_Private`) for long types.
- **Forward references:** Use `from __future__ import annotations` (preferred) or string literals `'ClassName'`.
- **Nullability:** Use explicit `X | None` (Python 3.10+) or `Optional[X]`; NEVER use implicit `a: str = None`.
- **Variables:** Use annotated assignments (`x: Foo = build()`); NEVER add legacy `# type: Foo` comments. Use `# type: ignore[code]` or `# pytype: disable=name` narrowly with rationale.
- **Collections & strings:** Prefer abstract `collections.abc` (`Sequence`, `Mapping`, `Iterable`) in parameters and built-in generics (`list[int]`, `tuple[int, ...]`, `tuple[int, str]`, `dict[str, int]`) over deprecated `typing.List`/`Dict`/`Tuple`. Always specify generic type arguments (avoid bare `Sequence`); prefer `TypeVar` over `Any` when relating input/output types. Use `str` for text, `bytes` for binary, `AnyStr` when `str`/`bytes` must match; NEVER use `typing.Text`.
- **Type variables:** Give public or constrained/bound `TypeVar`/`ParamSpec` descriptive `CapWords` names (`AddableType`); single-letter `_T`/`_P` allowed ONLY when private and unconstrained.
- **Conditional & circular typing imports:** Avoid circular dependencies (refactor first; `Any` alias as last resort). Place type-only imports in `if TYPE_CHECKING:` directly after regular imports (sorted, no blank lines, stringified annotations if not using `from __future__ import annotations`).

### 3.8 Comments & Docstrings (Doxygen-LLM Aligned)
**Authoritative rule:** All module, class, function, method, property, and generator docstrings MUST conform to `Document_Source_Code_in_Doxygen_Style.md`:
- **Delimiters:** Use triple double quotes `"""! ... """` (preferred for Doxygen compatibility) or `""" ... """` consistently per repository.
- **Canonical tags ONLY (18 max):** `@brief`, `@details`, `@param`, `@param[in]`, `@param[out]`, `@param[in,out]`, `@return`, `@retval`, `@satisfies`, `@throws`, `@exception`, `@pre`, `@post`, `@warning`, `@note`, `@see`, `@sa`, `@deprecated`. NEVER emit Google prose headers (`Args:`, `Returns:`, `Yields:`, `Raises:`, `Attributes:`) and NEVER invent custom tags.
- **Tier 1 (modules, public/exported APIs, classes, non-trivial functions/methods/properties/generators):**
  - `@brief` (mandatory, single line `<= 120` chars): technical summary of what the symbol does (for classes/exceptions, what the instance represents; for `@property`, what the attribute represents).
  - `@param name {type}` (mandatory per parameter, including `*args`/`**kwargs`; include `{type}` for dynamic Python clarity).
  - `@return {type}` (mandatory on value-returning functions/generators; describe tuple structure explicitly as a tuple; for generators describe the yielded item semantics in `@return`/`@details`; omit on `None`-only functions, `__init__`, and classes).
  - `@throws ExcType` (mandatory for contract-relevant exceptions; omit arbitrary API-misuse exceptions unless part of contract).
  - `@satisfies REQ-ID` (mandatory whenever implementing/verifying active SRS IDs; NEVER reference `[REMOVED]` IDs).
  - `@details` (conditional, `<= 3` dense sentences for non-obvious behavior, invariants, complexity `> O(1)`, side effects, or public class attributes).
- **Tier 2 (constants, config fields, trivial private helpers, trivial `@override` methods with unchanged contract):**
  - Concise `@brief` (and `@satisfies` if applicable); no boilerplate `@details`. If an `@override` method refines behavior or adds side effects, document full Tier 1 deltas.
- **Test modules:** Include concise `@brief` (and `@satisfies` when tracing requirements) plus any non-obvious setup/run instructions; avoid vacuous restatements.
- **Block & inline comments (`#`):** Use `#` for non-obvious implementation rationale and invariants (explain *why*, never narrate obvious Python syntax). Start inline `#` at least 2 spaces after code with 1 space after `#`. Use clear grammar and punctuation.
- **TODO comments:** `# TODO: <issue-or-bug-link> - <actionable description>` (with concrete trigger/date if deferred). Avoid legacy `# TODO(user):` or person-only contexts.

```python
def fetch_rows(
    table: Table,
    keys: Sequence[bytes | str],
    require_all: bool = False,
) -> Mapping[bytes, tuple[str, ...]]:
    """!
    @brief Fetches table rows matching the requested keys.
    @details Encodes str keys as UTF-8; omits missing keys when require_all is False.
    @param table {Table} Open table handle.
    @param keys {Sequence[bytes | str]} Row keys to retrieve.
    @param require_all {bool} If True, return rows only when all keys exist.
    @return {Mapping[bytes, tuple[str, ...]]} Map from UTF-8 bytes key to row string tuple.
    @throws OSError If table storage access fails.
    @satisfies REQ-010
    """
    ...
```

## 4. Consistency
Match existing local repository conventions for choices unspecified here, without preserving obsolete anti-patterns or violating Doxygen-LLM documentation rules.
