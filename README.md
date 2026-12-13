> [!CAUTION]
> ### 🚨 STRICTLY EXPERIMENTAL — PROOF OF CONCEPT (PRE-ALPHA)
> 
> ![Status: Proof of Concept](https://img.shields.io/badge/Status-Proof_of_Concept-red?style=flat-square) ![Stage: Pre-Alpha](https://img.shields.io/badge/Stage-Pre--Alpha-critical?style=flat-square) ![Maintenance: Personal Use Only](https://img.shields.io/badge/Scope-Personal_Use_Only-important?style=flat-square) ![Issues: Closed](https://img.shields.io/badge/Issues_%26_PRs-Not_Accepted-inactive?style=flat-square)
>
> **PLEASE READ CAREFULLY BEFORE USING THIS SOFTWARE:**
> 
> * **Very Early Stage:** This project is currently a raw **Proof of Concept (PoC)** in a **pre-alpha** state. It is nowhere near production-ready and may contain severe bugs, breaking changes, or incomplete logic.
> * **Personal Use Only:** This repository is developed, maintained, and shared strictly for **personal use**. 
> * **No Support or Feature Requests:** Please **do not** open issues, bug reports, or feature requests. They will not be addressed or accepted at this stage of development.
> * **No Warranty:** This software is provided **"AS IS"**, without warranty of any kind, express or implied. You may use it strictly for **testing and evaluation purposes** at your own sole risk.

# useReq / req (0.79.0)

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-GPL--3.0-491?style=flat-square" alt="License: GPL-3.0">
  <img src="https://img.shields.io/badge/platform-Linux-6A7EC2?style=flat-square&logo=terminal&logoColor=white" alt="Platforms">
  <img src="https://img.shields.io/badge/docs-live-b31b1b" alt="Docs">
  <img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="uv">
</p>

<p align="center">
<strong>The `req` CLI provisions requirements-driven development skills for LLM agents.</strong><br>
In more detail: useReq packages a catalog of requirements-engineering prompts (write, create, change, implement, check, and more) and installs them as project-level skills under `<prj-base>` for the CLIs and agents you already use — exposed as `/skill:req-<name>` or `$req-<name>` depending on the provider. It also ships an embedded source-analysis toolkit (token counting, references, compression, construct extraction, static checks) that operates on your project across 20 programming languages, plus git-worktree helpers for parallel task execution. Provider preferences are stored in `~/.config/cli-usereq/config.json`, while project directories and static-check overrides live in `<prj-base>/.usereq.config`. It runs as a Python package (installed as `req` or `cli-usereq`) or directly via `uvx`.
</p>

<p align="center">
  <a href="#feature-highlights">Feature Highlights</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#requirements">Requirements</a> |
  <a href="#users-guide">User's Guide</a> |
  <a href="#acknowledgments">Acknowledgments</a>
</p>

<p align="center">
🚧 <strong>STAGE:</strong> PRE-ALPHA 📝 - Proof-of-Concept (PoC) version 🏗️ 🚧<br>
⚠️ <strong>IMPORTANT NOTICE</strong>: Created with <a href="https://www.npmjs.com/package/pi-usereq"><strong>PI-useReq/pi-usereq</strong></a> 🤖✨ ⚠️<br>
</p>

# Feature Highlights

The highlights below are what give the most value day-to-day:

- **Drives development through requirement changes**, keeping the work under control with an uninterrupted linear progression.
- **One catalog, many CLIs**: a single skill catalog published to pi.dev, Antigravity, Claude Code, GitHub Copilot, OpenAI Codex, OpenClaw, and OpenCode through a common interface.
- **LLM-optimized documentation**: creates and maintains a *Software Requirements Specification* (SRS) plus `WORKFLOW.md`, `REFERENCES.md`, and `FLOWCHART.md` for new or existing projects, tuned for LLM-agent reasoning.
- **Embedded source analysis** for 20 languages (Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir): token counting, reference markdown, compression, and construct extraction.
- **Configurable static analysis** with Command-Line checkers resolved on your `PATH` — sensible defaults included (`pyright --outputjson`, `ruff check --output-format concise --no-fix`, `bandit`, and more), with per-checker pre-flight validation that never blocks the run.
- **Declarative provider configuration**: enable/disable providers in the user-global config and static checkers in the project-local `<prj-base>/.usereq.config`; `install`/`uninstall`/`show`/`check` lifecycle subcommands operate on `<prj-base>` and report exactly what is deployed where.
- **Git worktree support** to parallelize tasks on clean repositories.
- Compatible with [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) and [release-changelog-builder-action](https://github.com/mikepenz/release-changelog-builder-action); integrates with [G/Git-Alias CLI](https://github.com/Ogekuri/G).

# Quick Start

Get running in three steps: install the tool, configure one provider, and install the artifacts into your CLI.

**1. Install** (pick one):

```bash
# persistent install from PyPI (recommended)
uv tool install cli-usereq

# or persistent install tracking the git repository
uv tool install cli-usereq --force --refresh --from git+https://github.com/Ogekuri/CLI-useReq.git

# or run instantly without installing (PyPI release)
uvx --from cli-usereq req --help

# or run instantly without installing (git repository)
uvx --from git+https://github.com/Ogekuri/CLI-useReq.git req --help
```

**2. Configure** — enable a provider by name (configuration only; nothing is installed yet, all providers are disabled by default):

```bash
req --enable pi
```

**3. Run** — install the skills for the configured providers into your project:

```bash
req install --prj-base /path/to/your/project
```

Skills are installed under `<prj-base>` (e.g. `<prj-base>/.pi/skills/` for the `pi` provider) and are immediately available as `/skill:req-<name>` skills. Start with `req-orchestrate` (for example `/skill:req-orchestrate` on pi), the parent skill that routes every executive workflow: it delegates to `req-write` to draft the SRS of a new project, `req-create` to derive it from existing source code, and to the implementation skills such as `req-implement`, `req-change`, and `req-new`.

<!-- Legacy section anchor retained for SRS-342 tooling: ## Requirements -->
# Requirements

- **Astral `uv` tool is required** to run `scripts/cli-usereq.sh` and is the recommended workflow for all project CLI executions. Install it from [https://docs.astral.sh/uv/getting-started/installation/](https://docs.astral.sh/uv/getting-started/installation/).
- **Python 3.11+**.
- **git** — required by project-scan commands (`summarize`, `compress`, `find`, `static-check`) and by the git-integration commands.
- **Primary validated environment: Linux** — automatic `--upgrade` and `--uninstall` execution is Linux-only; on other platforms the manual command is printed instead.
- `uv.lock` is the canonical dependency lockfile for this repository; no root `requirements.txt` is maintained.
- Optional external binaries for the default static-check configuration, resolved on your `PATH` (no static-analysis tool is bundled with the package): `cppcheck`, `clang-format`, `flawfinder`, and `clang-tidy` (C/C++), `node` (JavaScript), `eslint` and `tsc` (TypeScript), `pyright`, `ruff`, and `bandit` (Python), `cargo` (Rust), `dotnet` (C#), `pmd` (Java), `staticcheck` (Go), `rubocop` (Ruby), `phpstan` (PHP), `swiftlint` (Swift), `detekt` (Kotlin), `scala-cli` (Scala), `luacheck` (Lua), `shellcheck` (Shell), `perlcritic` (Perl), `hlint` (Haskell), `zig` (Zig), and `mix` (Elixir). Missing binaries are skipped per check and never abort the run.

# User's Guide

## Install, Upgrade, and Uninstall

### Tool installation

```bash
uv tool install cli-usereq
```

PyPI is the canonical distribution channel (project [`cli-usereq`](https://pypi.org/project/cli-usereq/), published via OIDC trusted publishing by the `release-pypi.yml` workflow for `master` tags). GitHub hosts intermediate and test releases; see [Install from GitHub (alternative channel)](#install-from-github-alternative-channel) below.

This exposes the CLI as `req` (also callable as `cli-usereq` or `python -m usereq`). After installation, verify with `req --version`.

### Tool upgrade

```bash
req --upgrade

# force full package download and complete reinstallation
req --upgrade --force
```

On Linux this executes `uv tool install cli-usereq --upgrade --refresh` from the PyPI index, so cached index data is revalidated and an outdated installation is actually upgraded to the latest published version in a single invocation; when the installed tool was provisioned from a non-PyPI source (for example by `req --upgrade --develop`), the command additionally carries `--force` so `uv` discards the recorded git source and installs the production PyPI release, downgrading when that release is older; on other platforms the manual command is printed and `uv` is not executed. Adding `--force` forces full package download and complete reinstallation: `req --upgrade --force` executes `uv tool install cli-usereq --force --reinstall --refresh`. Use `req --upgrade --develop` (or the equivalent `req --upgrade --dev`) to install the latest tagged GitHub release instead of PyPI. After upgrading, run `req install --prj-base <P>` on each project to refresh its project-level skills (use `req check --prj-base <P>` to detect version mismatches).

### Install from GitHub (alternative channel)

Intermediate and test releases are published on GitHub at [`Ogekuri/CLI-useReq`](https://github.com/Ogekuri/CLI-useReq) and can be installed as an alternative to the PyPI channel:

```bash
# persistent install tracking the git repository
uv tool install cli-usereq --force --refresh --from git+https://github.com/Ogekuri/CLI-useReq.git

# or run instantly without installing
uvx --from git+https://github.com/Ogekuri/CLI-useReq.git req --help

# or upgrade an existing installation to the latest GitHub release
req --upgrade --develop
```

On Linux `req --upgrade --develop` (or `req --upgrade --dev`) executes the standard `uv tool install cli-usereq --from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` command, where `<TAG>` is the latest tagged release resolved through the GitHub releases API regardless of the branch holding it; on other platforms the manual command is printed and `uv` is not executed. Adding `--force` (`req --upgrade --develop --force`) executes `uv tool install cli-usereq --force --reinstall --refresh --from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` instead.

### Tool removal

```bash
req --uninstall     # executes `uv tool uninstall cli-usereq` on Linux and cleans the release-check cache
```

### Provider artifacts

- `req install --prj-base <P>` — installs or updates the skills of the providers persisted in the configuration into project-level directories under `<P>` and prints a Unicode installation summary report (`Provider` / `Skills Installed` columns). Requires `--prj-base` (exit code 1 when absent, exit code 2 when missing or not a directory) and at least one enabled provider (exit code 4 otherwise). Skills are the only supported artifact type: prompts and agents are no longer installed.
- `req uninstall --prj-base <P>` — reciprocal of `install`: requires `--prj-base` and removes the `req-*` skill artifacts of the configured providers from the project-level skills directories under `<P>`, pruning emptied skills roots without touching unrelated project files.
- `req show --prj-base <P>` — requires `--prj-base` and prints four tables: `Active Configuration` (`docs-dir`, `tests-dir`, `src-dir`), `Providers` (every configurable provider in alphabetical order with the `CLI`, `Enabled`, and project-relative `Skills Path` columns), a single `Installation Status` table (`Type`, `Name`, `CLI`, `Enabled`, `Installed`) with one row per packaged prompt name and enabled provider pair ordered by prompt name then provider name, reporting `OK` or `MISSING` per skill under `<P>`, and `Static Checks` (configured language, module, command, and parameters resolved from `<P>/.usereq.config`).
- `req check --prj-base <P>` — requires `--prj-base` (never `--git-base`), verifies the project-level skills installed under `<P>` for the enabled providers against the packaged prompts and the running cli-usereq version, and prints one `Skills Check` table (`Type`, `Name`, `CLI`, `Status`, `Installed`, `Expected`) listing only the anomalies: `MISSING` skills (no `SKILL.md` on disk) and `VERSION MISMATCH` skills whose front matter `version` differs from the packaged prompt `version` or whose `compatibility.cli-usereq` differs from the running version. It prints `(none)` and exits 0 when every skill is present and conforming, exits 1 when at least one anomaly is reported or `--prj-base` is absent, and requires at least one enabled provider (exit code 4 otherwise).

Skills are always installed into **project-level CLI configuration directories under `--prj-base`** (`<prj-base>/.claude/skills`, `<prj-base>/.codex/skills`, `<prj-base>/.github/skills`, `<prj-base>/.gemini/skills`, `<prj-base>/.openclaw/skills`, `<prj-base>/.opencode/skills`, `<prj-base>/.pi/skills`); user HOME CLI directories are never read, written, or deleted.

## Configuration

Configuration is split by storage scope between two files:

- User-global file `~/.config/cli-usereq/config.json`: `providers`. The same enabled provider list applies to every project the tool is used on.
- Project-local file `<prj-base>/.usereq.config`: `docs-dir`, `tests-dir`, `src-dir`, `static-check`. The file is resolved from the mandatory `--prj-base` of every command that configures those parameters, and its values apply only to that project.

Canonical keys: `docs-dir`, `tests-dir`, `src-dir`, `providers`, `static-check`.

Both configuration files persist all canonical parameters of their scope: whenever the program reads or writes `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.config` and detects missing canonical parameters that have hardcoded/packaged defaults (`providers` in the user-global file; `docs-dir`, `tests-dir`, `src-dir`, and all 20 canonical `static-check` languages in the project-local file), it persists those default values automatically while preserving all pre-existing stored values and any unknown top-level keys. Default-equal values are always persisted and `<prj-base>/.usereq.config` is never deleted when values equal defaults. `--prj-base` and `--git-base` are never persisted in either file, and no legacy per-project configuration file is read or migrated.

### Configuration commands

The configuration file is inspected and edited exclusively through these commands. Paths are colon-separated, case-sensitive canonical tokens rooted at `Configuration`; the virtual root label `Application_Configuration` is not accepted on the command line.

```bash
req --print [PATH]           # render the configuration tree, or one subtree/parameter
req --info [PATH]            # render schema documentation, defaults, and copyable commands
req --print-raw              # print the unmodified bytes of ~/.config/cli-usereq/config.json
req --write-config           # add the schema default of every global-scoped parameter missing from the file
req --get PATH               # print the JSON value stored at PATH
req --set PATH VALUE         # validate and store VALUE at PATH
req --unset PATH             # restore the schema default or remove the addressed element
```

- Example paths: `Configuration`, `Configuration:docs-dir`, `Configuration:providers`, `Configuration:static-check`, `Configuration:static-check:Python:0:module`.
- Arrays accept `:<Idx>` (0-based), `:append`, `:+`, and `:insert:<Idx>` writes; single-item writes take one item, whole-array writes take a JSON array (e.g. `req --set Configuration:providers:+ pi`, `req --set Configuration:src-dir '["src","lib"]'`).
- Booleans, arrays, dictionaries, and sections require JSON text; plain strings are taken verbatim.
- `--write-config` persists the schema default of every global-scoped canonical top-level parameter (`providers`) missing from `~/.config/cli-usereq/config.json` without altering any stored value; it emits no stdout and exits with code 0 on success and 1 with an English stderr diagnostic on failure.
- Storage routing of `--set` and `--unset`: global-scoped paths (`Configuration:providers`) are written to `~/.config/cli-usereq/config.json`; project-scoped paths (`Configuration:docs-dir`, `Configuration:tests-dir`, `Configuration:src-dir`, `Configuration:static-check`) are written to `<prj-base>/.usereq.config` and require `--prj-base` (exit code 1 without it). A root-section `--set Configuration ...` or `--unset Configuration` addresses the project-local file when `--prj-base` is supplied and the user-global file otherwise, persisting only the keys of that scope.
- `--print`, `--info`, and `--get` accept optional `--prj-base`: project-scoped parameters resolve from `<prj-base>/.usereq.config` when it is supplied and from the schema defaults otherwise. `--print-raw` and `--write-config` address only the user-global file.
- A missing configuration file or missing canonical parameters with hardcoded defaults are automatically persisted on read and write while preserving pre-existing values; complete files are not rewritten on read. Each write is validated as a whole and persisted atomically, so a rejected operation leaves stored values unchanged.
- Valid payloads go to stdout, every diagnostic goes to stderr, and the exit code is 0 on success and 1 on failure.

### Project directories

- The `set-docs-dir DOCS_DIR`, `set-src-dir SRC_DIR [SRC_DIR...]`, and `set-tests-dir TESTS_DIR` subcommands persist project-relative directory values and any missing project defaults in `<prj-base>/.usereq.config` (each requires `--prj-base`; values must resolve under it; default-equal values are persisted and unrelated keys are preserved). Install-time prompt substitution renders `%%DOC_PATH%%`/`%%SRC_PATHS%%`/`%%TEST_PATH%%` from `<prj-base>/.usereq.config`, filling and persisting the schema defaults `usereq/docs`, `src`, and `tests` when absent.
- The same values are readable and writable through `Configuration:docs-dir`, `Configuration:src-dir`, and `Configuration:tests-dir` with `--prj-base` (`set-docs-dir` and `--set Configuration:docs-dir` are equivalent storage operations on `<prj-base>/.usereq.config`).
- Defaults when the project-local file stores no value: `usereq/docs` (documentation), `src` (sources), `tests` (tests).
- `install` creates only the enabled providers' project-level skills directories under `<prj-base>` and never creates `docs-dir`, `src-dir`, or `tests-dir` directories on disk.

Typical project layout:

```text
.
├── usereq/docs/     # default docs-dir: REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md, FLOWCHART.md
├── src/             # source code (default src-dir)
└── tests/           # unit test suite (default tests-dir)
```

### Providers

All providers are disabled by default. Provider enablement is exclusive to the repeatable config-only flag, which accepts only the provider CLI name exactly like `--disable PROVIDER`:

```bash
req --enable PROVIDER
```

- `PROVIDER`: `antigravity`, `claude`, `codex`, `copilot`, `openclaw`, `opencode`, or `pi`.
- Example: `req --enable pi`, or equivalently `req --set Configuration:providers:+ pi`.

Behavior:

- `--enable` only updates `~/.config/cli-usereq/config.json`; it never installs artifacts. Enabling a provider again replaces all its previously persisted entries while preserving every other provider.
- `--disable PROVIDER` removes all persisted entries of that provider (unknown tokens exit with code 1).
- Unknown or invalid tokens print an English error identifying the invalid token and exit with code 1.
- Configuration flags may be combined with the `install` subcommand in one invocation (`req --enable pi install --prj-base <P>`): configuration is applied first, then project-level installation proceeds.

Provider skills paths (relative to `--prj-base`):

| Provider | Skills path |
| --- | --- |
| antigravity | `<prj-base>/.gemini/skills` |
| claude | `<prj-base>/.claude/skills` |
| codex | `<prj-base>/.codex/skills` |
| copilot | `<prj-base>/.github/skills` |
| openclaw | `<prj-base>/.openclaw/skills` |
| opencode | `<prj-base>/.opencode/skills` |
| pi | `<prj-base>/.pi/skills` |

### Static checks

```bash
req --prj-base <P> --enable-static-check SPEC    # repeatable, config-only, requires --prj-base
req --prj-base <P> --disable-static-check SPEC   # reciprocal removal, requires --prj-base
req --prj-base <P> --reset-static-check          # reset all static-check languages to packaged defaults, requires --prj-base
```

- Static-check configuration is project-scoped: it is stored under the `"static-check"` key of `<prj-base>/.usereq.config`. Without `--prj-base` these commands print an English error and exit with code 1.

- `SPEC` format: `LANG=MODULE[,CMD[,PARAM...]]`.
- `MODULE`: `Command` (the only module; case-insensitive); `CMD` is the mandatory binary resolved on `PATH` and the remaining tokens are `params`. Tokens containing commas must be wrapped in single or double quotes.
- `LANG`: the 20 canonical language names, case-insensitive (Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir); aliases like `cpp`, `csharp`, `js`, `ts`, `sh` are accepted.
- Enabling merges into the configuration without replacing existing entries: pre-existing entries are preserved, identity-duplicates (same language, module, cmd, params) are ignored, and all canonical project defaults are persisted.
- Disabling: `LANG=MODULE[,CMD[,PARAM...]]` removes the exact matching entry (disabling the language when its checkers list becomes empty); bare `LANG` persists `{"enabled": "disable", "checkers": []}` while preserving all other languages and project keys.
- `--reset-static-check` takes no language arguments, requires `--prj-base`, replaces the entire `"static-check"` section in `<prj-base>/.usereq.config` with the packaged defaults for all 20 canonical languages, preserves pre-existing non-`static-check` keys (`docs-dir`, `tests-dir`, `src-dir`, and unknown keys), and persists any missing canonical project defaults.

Default static-check configuration (persisted for all 20 canonical languages whenever missing in `<prj-base>/.usereq.config` or reset via `--reset-static-check`):

| Language | Default checkers |
| --- | --- |
| C | `cppcheck --error-exitcode=1 --enable=warning,style,performance,portability --std=c11 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]' --template-location='{file}:{line}:{column}: note: {info}'`, `clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0 --fail-on-incomplete-format`, `flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet --dataonly --omittime`, `clang-tidy --checks="-*,clang-analyzer-*,cert-*" --quiet --use-color=false` |
| C++ | `cppcheck --error-exitcode=1 --enable=warning,style,performance,portability --std=c++20 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]' --template-location='{file}:{line}:{column}: note: {info}'`, `clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0 --fail-on-incomplete-format`, `flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet --dataonly --omittime`, `clang-tidy --checks="-*,clang-analyzer-*,cert-*" --quiet --use-color=false` |
| C# | `dotnet build --no-restore --nologo --verbosity quiet --tl:off -p:RunAnalyzers=true -p:GenerateFullPaths=true -clp:NoSummary` (crate-level: no target path, working directory at the checked file's parent) |
| Rust | `cargo clippy --quiet --color never --message-format=short -- -D warnings`, `cargo geiger --locked --quiet --output-format GitHubMarkdown --color never 2>&1 | awk '1; tolower($0) ~ /error/ && tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'` |
| JavaScript | `node --check`, `eslint --format stylish --no-color` |
| TypeScript | `eslint --format stylish --no-color`, `tsc --noEmit --pretty false` |
| Java | `pmd check --format text --no-progress --rulesets rulesets/java/quickstart.xml --dir <file>` |
| Go | `staticcheck -f text <file>` |
| Ruby | `rubocop --format simple --no-color <file>` |
| PHP | `phpstan analyse --level=5 --error-format=raw --no-progress --no-ansi <file>` |
| Swift | `swiftlint lint --quiet --reporter xcode <file>` |
| Kotlin | `detekt --input <file>` |
| Scala | `scala-cli compile --server=false -O -deprecation -O -unchecked -O -color -O never <file>` |
| Lua | `luacheck --formatter plain --no-color --codes --no-cache <file>` |
| Shell | `shellcheck --format=gcc --color=never <file>` |
| Perl | `perlcritic --verbose '%f:%l:%c: severity=%s [%p] %m\n' <file>` |
| Haskell | `hlint --no-summary <file>` |
| Zig | `zig ast-check <file>` |
| Elixir | `mix credo suggest --strict --format flycheck <file>` |
| Python | `pyright --outputjson`, `ruff check --output-format concise --no-fix`, `bandit -q -r -f custom --msg-template '{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'` |

Pre-flight: before executing any checker, availability is verified through `shutil.which` on your `PATH` (with the optional `<prj-base>/node_modules/.bin/<cmd>` fallback when `--prj-base` is given). An unavailable checker is skipped without output and without failure contribution, and execution continues with the remaining checks.

Each stored entry exposes the fields `module`, `cmd`, and `params` as writable config paths (e.g. `Configuration:static-check:Python:0:module`); run `req --info Configuration:static-check` for the complete entry schema and copyable commands.

A standalone testbed is available: `req test-static-check command <cmd> [FILES...]`, where `[FILES]` may be files, directories (direct children only), or glob patterns including `**` recursive expansion. It prints the `# Static-Check(Command[<cmd>])` header and `Result: OK`/`Result: FAIL` block for each file.

### Static-check installation audit

```bash
req audit    # audit static-check tool installation; --prj-base is optional
```

- `req audit` loads the configured static-check entries from `<prj-base>/.usereq.config` when `--prj-base` is supplied (applying the default static-check configuration when `--prj-base` or the `"static-check"` key is absent) and prints exactly one table with the `Language`, `Static-Check`, and `Installed` columns, one row per configured `Command` entry. Every static-check entry is a `Command` entry (an external executable resolved on `PATH`), so every configured checker is audited; with the default configuration the table lists 31 rows, including `pyright --outputjson` and `ruff check --output-format concise --no-fix` under `Python`.
- Rows are grouped by canonical language in alphabetical order; entries of the same language keep their persisted insertion order. The `Static-Check` cell shows the external binary name (the entry's `cmd` token, for example `cppcheck`); the `Installed` cell shows `yes` or `no` according to a `PATH` lookup of that binary.
- `--prj-base` is optional: the command runs without it; when provided, it is validated and used as the project-base context of the audit and selects the project-local static-check configuration. The audit never executes any checker, so unavailable tools are reported in the table without changing the exit code (always 0).

### Skills version check

```bash
req check --prj-base <P>    # verify project-level installed skill versions; requires --prj-base
```

- Every installed `SKILL.md` carries the prompt `version` entry verbatim and a `compatibility.cli-usereq` entry holding the cli-usereq version that performed the installation: the `%%CLIUSEREQVERSION%%` token of each bundled prompt is replaced with the running version by `install` and the implicit installation flow, while the prompt `version` entry is copied unaltered.
- `req check --prj-base <P>` loads the enabled providers from `~/.config/cli-usereq/config.json` and evaluates every packaged prompt and enabled provider pair, ordered by prompt name then provider name, against `{project skills root}/req-<prompt>/SKILL.md` under `<P>`.
- The single `Skills Check` table lists one row per anomaly with the `Type`, `Name`, `CLI`, `Status`, `Installed`, and `Expected` columns. `Status` is `MISSING` when the `SKILL.md` file is absent (`Installed` renders `-`) or `VERSION MISMATCH` when the installed `version` or `compatibility.cli-usereq` value differs from the packaged prompt `version` or the running cli-usereq version. Version cells render as `<version> (cli-usereq <version>)`.
- Exit code is 0 when every skill is present and conforming (`(none)` is printed instead of the table) and 1 when at least one anomaly is reported (or `--prj-base` is absent); without an enabled provider an English error is printed and the exit code is 4.

## Command Reference

`req` can be run from any directory. Two path arguments drive location resolution:

- `--prj-base <project-folder>` — mandatory for skill lifecycle commands (`install`, `uninstall`, `show`, `check`), commands that read or write project files (`docs-check`, `git-wt-create`, `set-docs-dir`, `set-src-dir`, `set-tests-dir`, and the project-scan subcommands `tokens`, `summarize`, `references`, `compress`, `find`, `static-check`, `files-static-check`), static-check configuration flags (`--enable-static-check`, `--disable-static-check`, `--reset-static-check`), and `--set`/`--unset` on project-scoped paths; `audit`, `--print`, `--info`, and `--get` accept it as optional context.
- `--git-base <git-repository-folder>` — mandatory for the git subcommands (`git-check`, `git-wt-name`, `git-wt-create`, `git-wt-delete`); not required by any analysis subcommand.
- `--prj-base` and `--git-base` are never persisted in `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.config`.
- The configuration commands `--print`, `--info`, `--print-raw`, `--write-config`, and `--get` require neither base argument; `--set` and `--unset` require `--prj-base` exactly for project-scoped paths; paths are resolved from the configuration schema, not from a project.

### Analysis subcommands

The analysis commands are bare subcommands (no `--` prefix); the project-scan ones require `--prj-base`, and none of them requires `--git-base`. Legacy `--`-prefixed forms are not accepted.

| Subcommand | Purpose |
| --- | --- |
| `files-tokens FILE [FILE ...]` | Count tokens and chars for the given files |
| `files-summarize FILE [FILE ...]` | Generate LLM reference markdown for the given files |
| `files-compress FILE [FILE ...]` | Generate compressed output for the given files (lines prefixed with original `<n>:` line numbers) |
| `files-find TAG PATTERN FILE [FILE ...]` | Find and extract specific constructs from the given files (as-is code, lines prefixed with original `<n>:` line numbers) |
| `files-static-check --prj-base P FILE [FILE ...]` | Run static analysis on the given files |
| `tokens --prj-base P` | Count tokens/chars for canonical docs (`REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`) in configured `docs-dir` |
| `summarize --prj-base P` | Reference markdown for source files selected by `git ls-files --cached --others --exclude-standard` under configured `src-dir` |
| `references --prj-base P` | Execute `summarize` on the same project selection and overwrite `REFERENCES.md` in configured `docs-dir` with its captured output; prints `success` |
| `compress --prj-base P` | Compressed output for the same project selection (lines prefixed with original `<n>:` line numbers) |
| `find --prj-base P TAG PATTERN` | Extract constructs from the same project selection (as-is code, lines prefixed with original `<n>:` line numbers) |
| `static-check --prj-base P` | Static analysis on `src-dir` + `tests-dir` selections (excluding `fixtures/`) |

Notes:

- `files-compress`, `compress`, `files-find`, and `find` always prefix code lines with `<n>:` original source line numbers; no option is needed or available (`--enable-line-numbers` is not accepted). `compress`/`files-compress` strip comments and blank lines; `find`/`files-find` emit extracted construct code as-is, preserving comments.
- `files-static-check` and `static-check` exit with code 0 when all executed checks pass, when no configured checker is available on `PATH`, or when no source file is selected, and 1 when at least one executed checker fails. Every executed invocation prints the full command line (for example `pyright --outputjson /abs/path/file.py` or `ruff check --exclude <fixtures> /abs/root`), followed by the checker output and one blank line.
- `static-check` includes files from both `src-dir` and `tests-dir`; if `tests-dir` is missing or invalid, test-directory inclusion is skipped without error.

#### Supported &lt;TAG&gt; in `find` commands

- **Python**: CLASS, FUNCTION, DECORATOR, IMPORT, VARIABLE
- **C**: STRUCT, UNION, ENUM, TYPEDEF, MACRO, FUNCTION, IMPORT, VARIABLE
- **C++**: CLASS, STRUCT, ENUM, NAMESPACE, FUNCTION, MACRO, IMPORT, TYPE_ALIAS
- **C#**: CLASS, INTERFACE, STRUCT, ENUM, NAMESPACE, FUNCTION, PROPERTY, IMPORT, DECORATOR, CONSTANT
- **Rust**: FUNCTION, STRUCT, ENUM, TRAIT, IMPL, MODULE, MACRO, CONSTANT, TYPE_ALIAS, IMPORT, DECORATOR
- **JavaScript**: CLASS, FUNCTION, COMPONENT, CONSTANT, IMPORT, MODULE
- **TypeScript**: INTERFACE, TYPE_ALIAS, ENUM, CLASS, FUNCTION, NAMESPACE, MODULE, IMPORT, DECORATOR
- **Java**: CLASS, INTERFACE, ENUM, FUNCTION, IMPORT, MODULE, DECORATOR, CONSTANT
- **Go**: FUNCTION, METHOD, STRUCT, INTERFACE, TYPE_ALIAS, CONSTANT, IMPORT, MODULE
- **Ruby**: CLASS, MODULE, FUNCTION, CONSTANT, IMPORT, DECORATOR
- **PHP**: CLASS, INTERFACE, TRAIT, FUNCTION, NAMESPACE, IMPORT, CONSTANT
- **Swift**: CLASS, STRUCT, ENUM, PROTOCOL, EXTENSION, FUNCTION, IMPORT, CONSTANT, VARIABLE
- **Kotlin**: CLASS, INTERFACE, ENUM, FUNCTION, CONSTANT, VARIABLE, MODULE, IMPORT, DECORATOR
- **Scala**: CLASS, TRAIT, MODULE, FUNCTION, CONSTANT, VARIABLE, TYPE_ALIAS, IMPORT
- **Lua**: FUNCTION, VARIABLE
- **Shell**: FUNCTION, VARIABLE, IMPORT
- **Perl**: FUNCTION, MODULE, IMPORT, CONSTANT
- **Haskell**: MODULE, TYPE_ALIAS, STRUCT, CLASS, FUNCTION, IMPORT
- **Zig**: FUNCTION, STRUCT, ENUM, UNION, CONSTANT, VARIABLE, IMPORT
- **Elixir**: MODULE, FUNCTION, PROTOCOL, IMPL, STRUCT, IMPORT

### Git and docs subcommands

- `git-check` — verify clean working tree and valid HEAD in the `--git-base` repository (requires `--git-base`).
- `docs-check` — verify existence of `REQUIREMENTS.md`, `WORKFLOW.md`, and `REFERENCES.md` in the configured `docs-dir` (requires `--prj-base`).
- `git-wt-name` — print a standardized worktree name `useReq-<PROJECT>-<BRANCH>-<TIMESTAMP>` (requires `--git-base`).
- `git-wt-create WT_NAME` — create an isolated git worktree and branch with the given name under the `--git-base` repository; copies `.venv` and `node_modules` from `--prj-base` into the new worktree when they exist (requires both `--git-base` and `--prj-base`).
- `git-wt-delete WT_NAME` — force-remove the exact target worktree and branch by name (requires `--git-base`).

### Other flags

- `--verbose` / `--debug` — detailed and diagnostic output.
- `--ver` / `--version` — print the installed package version and query PyPI and GitHub, printing three aligned lines: `Current Installed : <version>`, `Latest @ PyPI : <version>`, and `Latest @ GitHub : <version>` (`unknown` when a repository cannot be reached).
- `--develop` / `--dev` — with `--upgrade`: install the latest tagged GitHub release from `git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>`, with `<TAG>` resolved through the GitHub releases API regardless of branch, instead of PyPI; `--dev` is an equivalent alias of `--develop`.
- `--force` — with `--upgrade`: force full package download and complete reinstallation (`uv tool install ... --force --reinstall --refresh`); without `--force` the command requests the latest PyPI version through `--upgrade --refresh` (revalidating cached index data so one invocation installs the latest published release) and runs without `--reinstall`, adding `--force` only when the installed tool comes from a non-PyPI source that `--upgrade` alone cannot replace.
- `-h` / `--help` — print command help and exit.

A startup release check queries the latest PyPI release (idle-gated to at most once per hour; once per day on API failures) and prints a bright-green stderr notice when a newer version is available.

## Prompt Catalog

| Prompt | Description |
| --- | --- |
| `orchestrate` | Route a software-development request and drive the delegated executive skills until no follow-up tasks remain |
| `write` | Produce a *SRS* draft based on the User Request description |
| `create` | Write a *Software Requirements Specification* using the project's source code |
| `recreate` | Reorganize and update the *SRS* based on source code analysis (preserve requirement IDs) |
| `renumber` | Deterministically renumber requirement IDs in the *SRS* without changing requirement text or order |
| `analyze` | Produce an analysis report |
| `change` | Update the requirements and implement the corresponding changes |
| `check` | Run the requirements check |
| `cover` | Implement minimal changes to cover uncovered existing requirements |
| `fix` | Fix a defect without changing the requirements |
| `implement` | Implement source code from requirements (from scratch) |
| `new` | Implement a new requirement and the corresponding source code changes |
| `refactor` | Perform a refactor without changing the requirements |
| `readme` | Write `README.md` from user-visible implementation evidence |
| `references` | Write a `REFERENCES.md` using the project's source code |
| `workflow` | Write a `WORKFLOW.md` using the project's source code |
| `flowchart` | Write a `FLOWCHART.md` using the project's source code |

# Documentation

## Supported CLIs and Extensions

### High-Level Assessment

- 🌟 **pi.dev CLI** 🌟 - Supports project-level Agent Skills from `<prj-base>/.pi/skills/`.
- 🌟 **Antigravity CLI** 🌟 - Evolution of Gemini CLI; supports project-level skills from `<prj-base>/.gemini/skills/`.
- 👍 **OpenClaw** 👍 - Supports project-level skills from `<prj-base>/.openclaw/skills/`.
- 👍 **OpenCode** 👍 - Many models available; supports project-level skills from `<prj-base>/.opencode/skills/`.
- ⚖️ **Claude Code** ⚖️ - Only supports Claude/Anthropic models; supports project-level skills from `<prj-base>/.claude/skills/`.
- ⚖️ **GitHub Copilot** ⚖️ - Supports project-level skills from `<prj-base>/.github/skills/`.
- 🆘 **OpenAI Codex** 🆘 - Only supports OpenAI models; supports project-level skills from `<prj-base>/.codex/skills/`.

### useReq/req Support

- ✅ pi.dev CLI
- ✅ Antigravity CLI
- ✅ Claude Code
- ✅ GitHub Copilot
- ✅ OpenAI Codex
- ✅ OpenClaw
- ✅ OpenCode

| ✅ supported | ❌ not supported |

The supported provider set is exactly the seven CLI names listed above and in the `providers` configuration array; any other CLI is unsupported, and a provider token outside that set is rejected with an English error and exit code 1. Prompts and agents are no longer supported artifacts: useReq installs skills only.

### Skills Details

Every enabled provider receives `req-<name>/SKILL.md` skill directories under its hardcoded project-level skills root inside `--prj-base`:

- ✅ pi.dev CLI: [`/skill:req-create`] — `<prj-base>/.pi/skills/req-create/SKILL.md`; pi discovers project skills from `.pi/skills/` and registers them as `/skill:name` commands; arguments after the command are appended to the skill content as `User: <args>`.
- ✅ Antigravity CLI: [`$req-create`] — `<prj-base>/.gemini/skills/req-create/SKILL.md`.
- ✅ OpenAI Codex: [`$req-create`] — `<prj-base>/.codex/skills/req-create/SKILL.md`.
- ✅ Claude Code: [`/req-create`] — `<prj-base>/.claude/skills/req-create/SKILL.md`.
- ✅ GitHub Copilot: [`/req-create`] — `<prj-base>/.github/skills/req-create/SKILL.md`.
- ✅ OpenClaw: [`$req-create`] — `<prj-base>/.openclaw/skills/req-create/SKILL.md`.
- ✅ OpenCode: [`/req-create`] — `<prj-base>/.opencode/skills/req-create/SKILL.md`.

## Default Workflow

Click to zoom flowchart image.

[![Flowchart](https://raw.githubusercontent.com/Ogekuri/CLI-useReq/refs/heads/master/images/flowchart-bw.svg)](https://raw.githubusercontent.com/Ogekuri/CLI-useReq/refs/heads/master/images/flowchart-bw.svg)

## Guidelines

`GUIDELINES_DIR` is fixed to the packaged `resources/guidelines` directory of the running installation and is not configurable. Generated prompts and skills reference the packaged resources of the active installation through home-relative paths, including `%%TEMPLATE_PATH%%` for templates; guideline files themselves are never copied, created, or modified in project or user directories. Re-run `req install --prj-base <P>` after an upgrade so rendered paths follow the active installation.

## Repository Documentation

Requirements-driven projects keep their normative documentation under the configured `docs-dir`:

- `REQUIREMENTS.md` — the Software Requirements Specification (SRS).
- `WORKFLOW.md` — runtime model: execution units, call-trace trees, communication edges.
- `REFERENCES.md` — structured symbol index of the source code.
- `FLOWCHART.md` — workflow flowchart.

## Development Notes

- `scripts/cli-usereq.sh` runs the CLI via `uv run cli-usereq` from the repository root, forwarding all user arguments unchanged.
- `scripts/test-install.sh` performs an isolated-HOME project-level smoke installation (`--enable pi` + `install --prj-base <folder>`).
- `scripts/prompts-update.sh` synchronizes the bundled prompts and document templates from the upstream [Ogekuri/CLI-Prompts](https://github.com/Ogekuri/CLI-Prompts) releases into `src/usereq/resources/prompts` and `src/usereq/resources/templates`, and persists the release version marker.
- `scripts/build.sh` performs a clean release build into `dist/`: it verifies `uv` and `git`, removes non-tracked and old-version `dist/` entries, builds the sdist and wheel with the frozen lockfile, prunes build intermediates, and prints the artifact and cleanup summary.
- `scripts/pre-release-check.sh` runs the release gate in order: environment, worktree cleanliness (skippable with `--allow-dirty`), the system-installed `cli-usereq` pre-flight static check, `uv sync --frozen`, a temporary-directory sdist/wheel build, `static-check`, and `uv run pytest`, cleaning every generated intermediate on exit.
- `uv.lock` is the canonical dependency lockfile for execution, build, development, testing, and static analysis.

## Note on Git usage

This section describes the Git behavior when executing the commands provided by the scripts.

- Required state before execution:
  - Execute commands from a working branch (not in detached HEAD).
  - Preferably, the working tree should be clean: avoid unintended changes in the repository before starting the scripts.
  - Save all files and verify that you are in the correct project directory.
  - **IMPORTANT:** `useReq/req` stores provider configuration in the user-global file `~/.config/cli-usereq/config.json` and project directory/static-check configuration in the project-local file `<prj-base>/.usereq.config` (all canonical defaults are persisted when missing while preserving pre-existing values).

- What the scripts do to the repository:
  - The scripts may modify, create, or remove files in the working tree (files on disk).
  - They do not modify Git history (HEAD), branches, or tags automatically.
  - The index (staging area) and history remain unchanged until the user manually performs staging/commit operations.

- How to commit (recommended practice):
  - Review changes generated by the scripts before including them in a commit.
  - Manually add files to commit using `git add <file...>`.
  - Execute the commit with a structured message, for example:
    `git commit -m "change(<COMPONENT>): <SHORT-DESCRIPTION> [<DATE>]"`.
  - Staging and commit operations are under the user's control; the scripts do not perform automatic commits or update Git references.

- Practical warnings:
  - Do not use destructive commands (e.g., `git reset --hard`, `git clean -fd`) to "clean" the repository without verifying the impact.
  - If you prefer to isolate changes, execute commands in a branch or a copy of the repository.

# License

Copyright (C) Ogekuri.

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License as published by the Free Software Foundation, version 3** (GPL-3.0), of which a full copy is provided in the [`LICENSE`](LICENSE) file of this repository.

This program is distributed in the hope that it will be useful, but **without any warranty**; without even the implied warranty of merchantability or fitness for a particular purpose. See the LICENSE file for details.

# Acknowledgments

- **[Ogekuri/CLI-Prompts](https://github.com/Ogekuri/CLI-Prompts)** — upstream source of the bundled requirements-engineering prompt catalog (`src/usereq/resources/prompts`).
- **[Astral](https://astral.sh)** — for `uv`, the Python package and project manager that powers installation, execution, and self-upgrade.
- **[OpenAI tiktoken](https://github.com/openai/tiktoken)** — token counting for LLM context budgeting.
- **[pyright](https://github.com/microsoft/pyright)** and **[ruff](https://github.com/astral-sh/ruff)** — the static-analysis engines invoked as `Command` checkers from your `PATH`.
- **[tree-sitter](https://tree-sitter.github.io/tree-sitter/)** — inspiration for the multi-language source-analysis approach.
