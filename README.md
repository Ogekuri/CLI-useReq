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

# useReq / req (0.86.1)

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-GPL--3.0-491?style=flat-square" alt="License: GPL-3.0">
  <img src="https://img.shields.io/badge/platform-Linux-6A7EC2?style=flat-square&logo=terminal&logoColor=white" alt="Platforms">
  <img src="https://img.shields.io/badge/docs-live-b31b1b" alt="Docs">
  <img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="uv">
</p>

<p align="center">
<strong>The `req` CLI provisions requirements-driven development skills for LLM agents.</strong><br>
In more detail: useReq packages a catalog of requirements-engineering prompts (write, create, change, implement, check, and more) and installs them as user-level skills for the CLIs and agents you already use — exposed as `/skill:req-<name>`, `/req-<name>`, or `$req-<name>` depending on the provider. It also ships an embedded source-analysis toolkit (token counting, references, compression, construct extraction, static checks) that operates on your project across 23 programming languages, plus git-worktree helpers for parallel task execution. Provider and auto-install preferences are stored in `~/.config/cli-usereq/config.json`, while project `static-check` overrides live in `<prj-base>/.usereq.conf` (project directories are hardcoded to `usereq/docs`, `src`, and `tests`). It runs as a Python package (installed as `req` or `cli-usereq`) or directly via `uvx`.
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
- **Embedded source analysis** for 23 languages (Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, Verilog, SystemVerilog, VHDL): token counting, reference markdown, compression, and construct extraction.
- **Configurable static analysis** with Command-Line checkers resolved on your `PATH` — sensible defaults included (`pyright --outputjson`, `ruff check --output-format concise --no-fix`, `bandit`, and more), with per-checker pre-flight validation that never blocks the run.
- **Declarative provider configuration**: enable/disable providers in the user-global config and static checkers in the project-local `<prj-base>/.usereq.conf`; `install`/`uninstall`/`show`/`check` lifecycle subcommands report exactly what is deployed where.
- **Self-maintaining**: optional auto-install re-provisions your providers after every self-upgrade.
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

**3. Run** — install the skills for the configured providers:

```bash
req install
```

Skills are installed under your HOME (e.g. `~/.pi/agent/skills/` for pi or `~/.vibe/skills/` for Mistral Vibe). Start with `req-orchestrate` using your provider's invocation syntax, such as `/skill:req-orchestrate` in pi or `/req-orchestrate` in Vibe. This skill delegates to `req-write` to draft the SRS of a new project, `req-create` to derive it from existing source code, and to the implementation skills such as `req-implement`, `req-change`, and `req-new`.

<!-- Legacy section anchor retained for SRS-342 tooling: ## Requirements -->
# Requirements

- **Astral `uv` tool is required** to run `scripts/cli-usereq.sh` and is the recommended workflow for all project CLI executions. Install it from [https://docs.astral.sh/uv/getting-started/installation/](https://docs.astral.sh/uv/getting-started/installation/).
- **Python 3.11+**.
- **git** — required by project-scan commands (`summarize`, `compress`, `find`, `static-check`) and by the git-integration commands.
- **Primary validated environment: Linux** — automatic `--upgrade` and `--uninstall` execution is Linux-only; on other platforms the manual command is printed instead.
- `uv.lock` is the canonical dependency lockfile for this repository; no root `requirements.txt` is maintained.
- Optional external binaries for the default static-check configuration, resolved on your `PATH` (no static-analysis tool is bundled with the package): `cppcheck`, `clang-format`, `flawfinder`, and `clang-tidy` (C/C++), `node` (JavaScript), `eslint` and `tsc` (TypeScript), `pyright`, `ruff`, and `bandit` (Python), `cargo` (Rust), `dotnet` (C#), `pmd` (Java), `staticcheck` (Go), `rubocop` (Ruby), `phpstan` (PHP), `swiftlint` (Swift), `detekt` (Kotlin), `scala-cli` (Scala), `luacheck` (Lua), `shellcheck` (Shell), `perlcritic` (Perl), `hlint` (Haskell), `zig` (Zig), `mix` (Elixir), `verilator` and `verible-verilog-lint` (Verilog/SystemVerilog), and `ghdl` and `vsg` (VHDL). Missing binaries are skipped per check and never abort the run.

# User's Guide

## Install, Upgrade, and Uninstall

### Tool installation

```bash
uv tool install cli-usereq
```

PyPI is the canonical distribution channel (project [`cli-usereq`](https://pypi.org/project/cli-usereq/), published via OIDC trusted publishing by the `release-pypi.yml` workflow for `master` tags). GitHub hosts intermediate and test releases; see [Install from GitHub (alternative channel)](#install-from-github-alternative-channel) below.

This exposes the CLI as `req` (also callable as `cli-usereq` or `python -m usereq`). After installation, verify with `req --version`.

### Tool upgrade and auto-install

```bash
req --upgrade

# force full package download and complete reinstallation
req --upgrade --force
```

On Linux this executes `uv tool install cli-usereq --upgrade --refresh` from the PyPI index, so cached index data is revalidated and an outdated installation is actually upgraded to the latest published version in a single invocation; when the installed tool was provisioned from a non-PyPI source (for example by `req --upgrade --develop`), the command additionally carries `--force` so `uv` discards the recorded git source and installs the production PyPI release, downgrading when that release is older; on other platforms the manual command is printed and `uv` is not executed. Adding `--force` forces full package download and complete reinstallation: `req --upgrade --force` executes `uv tool install cli-usereq --force --reinstall --refresh`. Use `req --upgrade --develop` (or the equivalent `req --upgrade --dev`) to install the latest tagged GitHub release instead of PyPI. When the upgrade succeeds and `auto-install` is enabled (the default), the persisted providers are automatically re-provisioned — equivalent to running `install`; no `--prj-base` is required. When no provider is enabled, a warning is printed and the automatic installation is skipped. Disable the behavior persistently with `--disable-auto-install` and re-enable it with `--enable-auto-install`.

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

- `req install` — renders all 18 skills in memory, embedding the [complete workflow protocol](#default-workflow) once in each `SKILL.md`. An incomplete prompt inventory, incompatible metadata, missing or invalid protocol, missing referenced template, unsafe symlink or collision with an unmanaged skill stops installation before any skills or manifest are written.
  - For each enabled provider, `install` atomically writes each skill, records ownership in `~/.config/cli-usereq/installed-skills.json` and prunes only obsolete managed skills. It preserves user-owned directories such as `req-local`, leaves `config.json` and `.usereq.conf` unchanged and prints a `Provider` / `Skills Installed` summary. Enable at least one provider to avoid exit code `4`.
- `req uninstall [--all]` — reciprocal of `install`: removes only `cli-usereq`-managed `req-*` skill directories (those recorded in `~/.config/cli-usereq/installed-skills.json` or legacy canonical 18-skill regular non-symlink `SKILL.md` files with matching `name` and `cli-usereq` compatibility) for the configured providers — or across all supported providers with `--all` — preserving user-owned `req-*` directories such as `req-local`, never deleting symbolic links, pruning emptied non-symlink skills roots, and atomically updating `installed-skills.json`.
- `req show` — prints four tables: `Active Configuration` (hardcoded `docs-dir`, `tests-dir`, `src-dir`, and `auto-install`), `Providers` (every configurable provider in alphabetical order with the `CLI`, `Enabled`, and `Skills Path` columns), a single `Installation Status` table (`Type`, `Name`, `CLI`, `Enabled`, `Installed`) with one row per packaged prompt name and enabled provider pair ordered by prompt name then provider name, reporting `OK` or `MISSING` per skill on disk, and `Static Checks` (configured language, module, command, and parameters); `--prj-base` is optional and resolves `static-check` from `<prj-base>/.usereq.conf` strictly in memory instead of the schema defaults.
- `req check` — [verifies installed skills](#skills-version-and-integrity-check) against the running CLI and a fresh rendering of the packaged prompts with the full protocol. It checks referenced templates and reports only anomalies. It reads no project configuration and requires neither `--prj-base` nor `--git-base`.

Skills are always installed into **user-level CLI configuration directories under your HOME** (`~/.claude/skills`, `~/.codex/skills`, `~/.copilot/skills`, `~/.gemini/config/skills`, `~/.vibe/skills`, `~/.openclaw/workspace/skills`, `~/.config/opencode/skills`, `~/.pi/agent/skills`).

## Configuration

Configuration is split by storage scope between two files:

- User-global file `~/.config/cli-usereq/config.json`: `providers`, `auto-install`. The same values apply to every project the tool is used on.
- Project-local file `<prj-base>/.usereq.conf`: `static-check` only. Project directories are hardcoded (`usereq/docs`, `tests`, `src`) and are not configurable; any `.usereq.conf` containing the removed keys `docs-dir`, `tests-dir`, or `src-dir` is rejected fail-closed.

Canonical keys: `providers`, `static-check`, `auto-install`.

Configuration loading follows a strict **read-only in-memory / explicit-write persistence** model:

- **Read-only commands** (`show`, `audit`, `check`, `context`, `workflow-state`, `--print`, `--info`, `--get`, `tokens`, `summarize`, `references`, `compress`, `find`, `static-check`, `files-static-check`, `srs-lint`, `trace`, `srs-diff`, `impact`, and dry-run `srs-renumber`) resolve any missing canonical defaults (`providers` and `auto-install` globally; all canonical `static-check` languages per project) **strictly in memory** without creating or rewriting `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.conf`. Invalid JSON, non-object root payloads, or removed keys (`docs-dir`, `tests-dir`, `src-dir`) are rejected with an error without creating or mutating either file.
- **Explicit configuration-mutating commands** (`--enable`, `--disable`, `--enable-auto-install`, `--disable-auto-install`, `--write-config`, `--set`, `--unset`, `--enable-static-check`, `--disable-static-check`, `--reset-static-check`) persist complete canonical defaults for their addressed scope while preserving all pre-existing stored values and any unknown third-party top-level keys (while always rejecting removed directory keys `docs-dir`, `tests-dir`, `src-dir`). Default-equal values are always persisted, writes are validated as a whole and persisted atomically, and `<prj-base>/.usereq.conf` is never deleted when values equal defaults.
- **Project bootstrap (`init`)**: `req init --prj-base <P>` creates a minimal empty `{}` `.usereq.conf` and `usereq/docs/REQUIREMENTS.md` template when absent; when `--force` is omitted, an existing valid `.usereq.conf` is preserved untouched.
- `--prj-base` and `--git-base` are never persisted in either file, and no legacy per-project configuration file is read or migrated.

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

- Example paths: `Configuration`, `Configuration:providers`, `Configuration:auto-install`, `Configuration:static-check`, `Configuration:static-check:Python:checkers:0:module`.
- Arrays accept `:<Idx>` (0-based), `:append`, `:+`, and `:insert:<Idx>` writes; single-item writes take one item, whole-array writes take a JSON array (e.g. `req --set Configuration:providers:+ pi`, `req --set Configuration:providers '["pi","claude"]'`).
- Booleans, arrays, dictionaries, and sections require JSON text; plain strings are taken verbatim.
- `--write-config` persists the schema default of every global-scoped canonical top-level parameter (`providers`, `auto-install`) missing from `~/.config/cli-usereq/config.json` without altering any stored value; it emits no stdout and exits with code 0 on success and 1 with an English stderr diagnostic on failure.
- Storage routing of `--set` and `--unset`: global-scoped paths (`Configuration:providers`, `Configuration:auto-install`) are written to `~/.config/cli-usereq/config.json`; project-scoped paths (`Configuration:static-check`) are written to `<prj-base>/.usereq.conf` and require `--prj-base` (exit code 1 without it). Removed directory paths (`Configuration:docs-dir`, `Configuration:tests-dir`, `Configuration:src-dir`) are rejected. A root-section `--set Configuration ...` or `--unset Configuration` addresses the project-local file when `--prj-base` is supplied and the user-global file otherwise, persisting only the keys of that scope.
- `--print`, `--info`, and `--get` are strictly read-only and accept optional `--prj-base`: missing files or missing canonical parameters resolve from schema defaults in memory without creating or rewriting either file. `--print-raw` and `--write-config` address only the user-global file.
- Each write (`--set`, `--unset`, `--write-config`) is validated as a whole and persisted atomically, persisting complete canonical defaults for the target scope while preserving pre-existing and unknown keys; a rejected operation leaves stored values unchanged.
- Valid payloads go to stdout, every diagnostic goes to stderr, and the exit code is 0 on success and 1 on failure.

### Project directories

Project directories are hardcoded and cannot be configured via `.usereq.conf` or CLI flags:

- `usereq/docs` — documentation (`REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`, `FLOWCHART.md`).
- `src` — single source code directory (multi-folder source lists are not supported).
- `tests` — unit test suite.

Any `.usereq.conf` containing the removed keys `docs-dir`, `tests-dir`, or `src-dir` is rejected with an explicit error; the legacy `set-docs-dir`, `set-src-dir`, and `set-tests-dir` subcommands and `init --docs-dir/--src-dir/--tests-dir` flags are removed. `install` never creates project directories.

Project layout:

```text
.
├── usereq/docs/     # hardcoded docs directory: REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md, FLOWCHART.md
├── src/             # hardcoded single source directory
└── tests/           # hardcoded unit test directory
```

### Providers

All providers are disabled by default. Provider enablement is exclusive to the repeatable config-only flag, which accepts only the provider CLI name exactly like `--disable PROVIDER`:

```bash
req --enable PROVIDER
```

- `PROVIDER`: `antigravity`, `claude`, `codex`, `copilot`, `mistral-vibe`, `openclaw`, `opencode`, or `pi`.
- Example: `req --enable pi`, or equivalently `req --set Configuration:providers:+ pi`.

Behavior:

- `--enable` only updates `~/.config/cli-usereq/config.json`; it never installs artifacts. Enabling a provider again replaces all its previously persisted entries while preserving every other provider.
- `--disable PROVIDER` removes all persisted entries of that provider (unknown tokens exit with code 1).
- Unknown or invalid tokens print an English error identifying the invalid token and exit with code 1.
- Combine `--enable` with `install` to configure a provider and install its user-level skills in one invocation. For Mistral Vibe, run `req --enable mistral-vibe install`.

Provider skills paths:

| Provider | Skills path |
| --- | --- |
| antigravity | `~/.gemini/config/skills` |
| claude | `~/.claude/skills` |
| codex | `~/.codex/skills` |
| copilot | `~/.copilot/skills` |
| mistral-vibe | `~/.vibe/skills` |
| openclaw | `~/.openclaw/workspace/skills` |
| opencode | `~/.config/opencode/skills` |
| pi | `~/.pi/agent/skills` |

### Static checks

```bash
req --prj-base <P> --enable-static-check SPEC    # repeatable, config-only, requires --prj-base
req --prj-base <P> --disable-static-check SPEC   # reciprocal removal, requires --prj-base
req --prj-base <P> --reset-static-check          # reset all static-check languages to packaged defaults, requires --prj-base
```

- Static-check configuration is project-scoped: it is stored under the `"static-check"` key of `<prj-base>/.usereq.conf`. Without `--prj-base` these commands print an English error and exit with code 1.

- `SPEC` format: `LANG=MODULE[,CMD[,PARAM...]]`.
- `MODULE`: `Command` (the only module; case-insensitive); `CMD` is the mandatory binary resolved on `PATH` and the remaining tokens are `params`. Tokens containing commas must be wrapped in single or double quotes.
- `LANG`: the 23 canonical language names, case-insensitive (Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, Verilog, SystemVerilog, VHDL); aliases like `cpp`, `csharp`, `js`, `ts`, `sh`, `vlog`, `sv`, `vhd` are accepted.
- Enabling merges into the configuration without replacing existing entries: pre-existing entries are preserved, identity-duplicates (same language, module, cmd, params) are ignored, and all canonical project defaults are persisted.
- Disabling: `LANG=MODULE[,CMD[,PARAM...]]` removes the exact matching entry (disabling the language when its checkers list becomes empty); bare `LANG` persists `{"enabled": "disable", "checkers": []}` while preserving all other languages and project keys.
- `--reset-static-check` takes no language arguments, requires `--prj-base`, replaces the entire `"static-check"` section in `<prj-base>/.usereq.conf` with the packaged defaults for all canonical languages, and preserves pre-existing unknown third-party keys (while rejecting removed directory keys `docs-dir`, `tests-dir`, `src-dir`).

Default static-check configuration (resolved in memory on read-only commands, and persisted for all 23 canonical languages on explicit project-configuration writes or reset via `--reset-static-check`):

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
| Verilog | `verilator --lint-only -Wall <file>`, `verible-verilog-lint --rules_config_search <file>` |
| SystemVerilog | `verilator --lint-only -Wall --sv <file>`, `verible-verilog-lint --rules_config_search <file>` |
| VHDL | `ghdl -s --std=08 -Wall -Werror <file>`, `vsg -of syntastic -f <file>` |
| Python | `pyright --outputjson`, `ruff check --output-format concise --no-fix`, `bandit -q -r -f custom --msg-template '{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'` |

Pre-flight: before executing any checker, availability is verified through `shutil.which` on your `PATH` (with the optional `<prj-base>/node_modules/.bin/<cmd>` fallback when `--prj-base` is given). An unavailable checker is skipped without output and without failure contribution, and execution continues with the remaining checks.

Each stored entry exposes the fields `module`, `cmd`, and `params` as writable config paths (e.g. `Configuration:static-check:Python:0:module`); run `req --info Configuration:static-check` for the complete entry schema and copyable commands.

A standalone testbed is available: `req test-static-check command <cmd> [FILES...]`, where `[FILES]` may be files, directories (direct children only), or glob patterns including `**` recursive expansion. It prints the `# Static-Check(Command[<cmd>])` header and `Result: OK`/`Result: FAIL` block for each file.

### Static-check installation audit

```bash
req audit    # audit static-check tool installation; --prj-base is optional
```

- `req audit` loads the configured static-check entries from `<prj-base>/.usereq.conf` when `--prj-base` is supplied (applying the default static-check configuration when `--prj-base` or the `"static-check"` key is absent) and prints exactly one table with the `Language`, `Static-Check`, and `Installed` columns, one row per configured `Command` entry. Every static-check entry is a `Command` entry (an external executable resolved on `PATH`), so every configured checker is audited; with the default configuration the table lists 37 rows, including `pyright --outputjson` and `ruff check --output-format concise --no-fix` under `Python`.
- Rows are grouped by canonical language in alphabetical order; entries of the same language keep their persisted insertion order. The `Static-Check` cell shows the external binary name (the entry's `cmd` token, for example `cppcheck`); the `Installed` cell shows `yes` or `no` according to a `PATH` lookup of that binary.
- `--prj-base` is optional: the command runs without it; when provided, it is validated and used as the project-base context of the audit and selects the project-local static-check configuration. The audit never executes any checker, so unavailable tools are reported in the table without changing the exit code (always 0).

### Skills version and integrity check

```bash
req check    # verify versions, referenced templates and full skill content, including the protocol
```

- Each `SKILL.md` preserves the prompt's `metadata.version`, `metadata.usereq-protocol` (`"1"`) and `compatibility` (`"cli-usereq <version>"`). Explicit installation and post-upgrade auto-install use the same rendering rules.
- `req check` reads the enabled providers from `~/.config/cli-usereq/config.json` and renders the expected skills in memory. A missing, symlinked, duplicate or malformed packaged protocol stops both `install` and `check` with exit code `9`. Repair or reinstall the CLI package before regenerating skills.
- With a valid package, `req check` compares each expected skill with `{skills root}/req-<prompt>/SKILL.md`, ordered by prompt name then provider name. It leaves skills and configuration unchanged.
- The single `Skills Check` table lists one row per anomaly with the `Type`, `Name`, `CLI`, `Status`, `Installed`, and `Expected` columns, evaluated in strict precedence order:
  1. `MISSING` — `SKILL.md` (or its skill directory) is absent, non-regular, or a symbolic link (`Installed` renders `-`, `Expected` renders `<version> (cli-usereq <version>)`).
  2. `VERSION MISMATCH` — the installed prompt version or CLI compatibility differs from the packaged prompt version or running CLI version (`Installed` and `Expected` show `<version> (cli-usereq <version>)`).
  3. `MISSING TEMPLATE` — any template referenced by the packaged prompt under the installation's `templates` directory is absent, non-regular, or a symbolic link (`Installed` renders `-`, `Expected` lists the missing template filenames).
  4. `CONTENT MISMATCH` — the installed file's SHA-256 digest differs from the complete rendering, for example when the embedded protocol is missing or edited but versions still match. `Installed` and `Expected` show `sha256:<12hex>` (`-` for an unreadable file).
- Exit code is 0 when every skill is present and conforming (`(none)` is printed instead of the table) and 1 when at least one anomaly is reported; without an enabled provider an English error is printed and the exit code is 4.

## Command Reference

`req` can be run from any directory. Two path arguments drive location resolution:

- `--prj-base <project-folder>` — mandatory for commands that read or write project files (`docs-check`, `git-wt-create`, the project-scan subcommands `tokens`, `summarize`, `references`, `compress`, `find`, `static-check`, `files-static-check`, and the workflow/SRS subcommands `context`, `init`, `workflow-state`, `srs-lint`, `trace`, `srs-diff`, `impact`, `srs-renumber`), for the static-check configuration flags (`--enable-static-check`, `--disable-static-check`, `--reset-static-check`), and for `--set`/`--unset` on project-scoped paths; `install`, `uninstall`, `check`, and `catalog-check` do not require `--prj-base`, while `audit`, `show`, `--print`, `--info`, and `--get` accept it as optional read-only context.
- `--git-base <git-repository-folder>` — mandatory for the git subcommands (`git-check`, `git-wt-name`, `git-wt-create`, `git-wt-delete`); optional on `context` and not required by any analysis or SRS subcommand.
- `--prj-base` and `--git-base` are never persisted in `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.conf`.
- The configuration commands `--print`, `--info`, `--print-raw`, `--write-config`, and `--get` require neither base argument; `--set` and `--unset` require `--prj-base` exactly for project-scoped paths; paths are resolved from the configuration schema, not from a project.

### Analysis subcommands

The analysis commands are bare subcommands (no `--` prefix); the project-scan ones require `--prj-base`, and none of them requires `--git-base`. Legacy `--`-prefixed forms are not accepted.

| Subcommand | Purpose |
| --- | --- |
| `files-tokens FILE [FILE ...]` | Count tokens and chars for the given files |
| `files-summarize FILE [FILE ...]` | Generate LLM reference markdown for the given files |
| `files-compress FILE [FILE ...]` | Generate compressed output for the given files (lines prefixed with original `<n>:` line numbers) |
| `files-find TAG PATTERN FILE [FILE ...]` | Find and extract specific constructs from the given files (as-is code, lines prefixed with original `<n>:` line numbers) |
| `files-static-check --prj-base P [--json] FILE [FILE ...]` | Run static analysis on the given files |
| `tokens --prj-base P` | Count tokens/chars for canonical docs (`REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`) in hardcoded `usereq/docs` |
| `summarize --prj-base P [--detail full\|compact] [--trace-index]` | Reference markdown for source files selected by `git ls-files --cached --others --exclude-standard` under hardcoded `src` |
| `references --prj-base P [--detail full\|compact] [--trace-index]` | Execute `summarize` on the same project selection and overwrite `REFERENCES.md` in hardcoded `usereq/docs` with its captured output; prints `success` |
| `compress --prj-base P` | Compressed output for the same project selection (lines prefixed with original `<n>:` line numbers) |
| `find --prj-base P TAG PATTERN` | Extract constructs from the same project selection (as-is code, lines prefixed with original `<n>:` line numbers) |
| `static-check --prj-base P [--changed] [--since REF] [--lang LANG] [--json]` | Static analysis on hardcoded `src` + `tests` selections (excluding `tests/fixtures/`) |

Notes:

- `files-compress`, `compress`, `files-find`, and `find` always prefix code lines with `<n>:` original source line numbers; no option is needed or available (`--enable-line-numbers` is not accepted). `compress`/`files-compress` strip comments and blank lines; `find`/`files-find` emit extracted construct code as-is, preserving comments.
- In default text mode, `files-static-check` and `static-check` exit with code 0 when all executed checks pass, when no configured checker is available on `PATH`, or when no source file is selected, and 1 when at least one executed checker fails. Every executed invocation prints the full command line (for example `pyright --outputjson /abs/path/file.py` or `ruff check --exclude <fixtures> /abs/root`), followed by the checker output and one blank line. When an unfiltered project contains zero supported source or test files, `static-check` emits a neutral plain-text status (`[STATUS]: SUCCESS` / `[STATIC_CHECK_RESULT]: NO_SOURCE_CODE_DETECTED`) and `references` emits `[STATUS]: NO_SOURCE_CODE_DETECTED` / `[FILE_CONTENT]: EMPTY_REFERENCES` without override wrappers.
- With `--json`, `static-check --json` and `files-static-check --json` emit one `schema_version` `1` JSON payload on stdout (`command`, `status`, `prj_base`, `filters`, `candidate_file_count`, `selected_file_count`, `executed_checker_count`, `languages`, `reasons`, `raw_exit_code`, `effective_exit_code`) enforcing a 5-state `status` contract while leaving text mode unchanged:
  - `NO_SOURCE_CODE_DETECTED` (exit `0`) — `static-check` when the unfiltered project has zero supported source/test files;
  - `EMPTY_SELECTION` (exit `0`) — when `--changed`, `--since`, `--lang`, or explicit file arguments select zero supported files;
  - `PASS` (exit `0`) — all selected languages ran checkers and passed;
  - `FAIL` (exit `1`) — at least one executed checker failed;
  - `INCOMPLETE` (exit `2`) — selected files exist and at least one selected language ran zero checkers (disabled language, no configured checkers, or all configured checkers unavailable on `PATH`).
- `static-check` includes files from both hardcoded `src` and `tests`; if `tests` is missing, test-directory inclusion is skipped without error. `--changed` restricts the scan to files modified relative to `HEAD` (staged, unstaged, untracked), `--since REF` restricts to files modified since git `REF`, and repeatable `--lang LANG` filters by language.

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
- **Verilog**: MODULE, FUNCTION, TASK, CONSTANT, MACRO, IMPORT
- **SystemVerilog**: MODULE, INTERFACE, PACKAGE, CLASS, FUNCTION, TASK, TYPEDEF, CONSTANT, MACRO, IMPORT
- **VHDL**: MODULE, IMPL, NAMESPACE, COMPONENT, FUNCTION, METHOD, STRUCT, ENUM, TYPE_ALIAS, CONSTANT, SIGNAL, IMPORT

### Workflow, SRS, and catalog subcommands

Protocol `"1"` deterministic subcommands provide structured inspection, validation, and refactoring for requirements-driven workflows (all read-only commands resolve missing defaults strictly in memory):

| Subcommand | Purpose |
| --- | --- |
| `context --prj-base P [--git-base G] [--json]` | Emit resolved project context (`prj_base`, `git_base`, `templates_dir`, `guidelines_dir`, detected `languages`, `docs_files`, `source_file_count`) plus `cli_version`, normalized `prompts_version`, and `workflow_protocols` (`["1"]`) |
| `init --prj-base P [--force] [--json]` | Bootstrap a minimal empty `{}` `.usereq.conf`, `usereq/docs`, and `usereq/docs/REQUIREMENTS.md` template; preserves an existing valid `.usereq.conf` when `--force` is omitted |
| `workflow-state --prj-base P [--json]` | Read-only Git state snapshot (`schema_version: 1`) using NUL-delimited Git porcelain and HEAD probes (`branch`, `head_state`, `head_commit`, `is_clean`), deterministic length/NUL-framed SHA-256 `content_hash` over all non-ignored contained working-tree files under `--prj-base`, and sorted project-relative `staged`, `unstaged`, `untracked`, `deleted`, and `renamed` inventories (fails closed outside Git) |
| `catalog-check --source DIR [--tag TAG] [--json]` | Validate a catalog root containing `prompts/`, `templates/` and `protocols/` offline. Dry-render every skill in memory for all supported providers without `--prj-base` or disk writes. |
| `srs-lint --prj-base P [--max-words N] [--json]` | Deterministically validate `REQUIREMENTS.md` (H1 title, duplicate IDs, RFC 2119 keywords, banned `shall`, parent-attached Markdown tables, unfilled `{{TODO: ...}}` and template placeholders, empty SRS documents with zero active requirements, broken internal cross-references, word-count threshold, ID monotonicity, empty leaf sections) |
| `trace --prj-base P [--summary] [--include-file PATH]... [--json]` | Build a bidirectional SRS traceability matrix mapping `usereq/docs/REQUIREMENTS.md` IDs to `@satisfies` tags across hardcoded `src`, `tests`, and repeatable `--include-file` paths |
| `srs-diff --prj-base P [--base REF] [--include-file PATH]... [--json]` | Diff `REQUIREMENTS.md` (including parent-attached Markdown tables) against a git ref (default `HEAD`) and list impacted source, test, and `--include-file` symbols |
| `impact --prj-base P REQ_ID [REQ_ID ...] [--include-file PATH]... [--json]` | Report requirement details (including parent-attached tables) and linked source, test, and `--include-file` symbols |
| `srs-renumber --prj-base P [--apply] [--update-code] [--include-file PATH]... [--preserve-prefixes \| --no-preserve-prefixes] [--json]` | Deterministically renumber `REQUIREMENTS.md` IDs and internal cross-references (dry-run by default), optionally updating `@satisfies` tags in `src`, `tests`, and `--include-file` paths with transactional rollback of all touched files on write failure |

Notes:

- Repeatable `--include-file <PATH>` on `trace`, `srs-diff`, `impact`, and `srs-renumber` accepts project-relative supported files outside hardcoded `src` and `tests` (enforcing strict `--prj-base` containment).
- `srs-lint`, `srs-diff`, `impact`, and `srs-renumber` treat contiguous Markdown pipe tables immediately attached to a requirement bullet as part of that parent requirement (validating placeholders inside table rows and detecting table edits in diffs).
- `catalog-check` expects 18 prompts, 4 authoring templates and 1 common protocol as regular UTF-8 files without symlinks. It checks YAML frontmatter, consistent normalized versions (including optional `--tag`) and a single trailing `%%ARGS%%`. Only `%%ARGS%%` and `%%TEMPLATE_PATH%%` are allowed in prompt bodies. Frontmatter, templates and the protocol must contain no install tokens.
  - Each dry run checks `name: req-<stem>`, one complete embedded protocol, one final `$ARGUMENTS`, preserved `{{...}}` placeholders and no leftover install tokens. A missing or invalid protocol produces `CATALOG_INVALID_PROTOCOL`, as does a leftover copy under `templates/`.
  - `--json` returns `schema_version: 1`, `prompt_count`, `template_count`, `protocol_count`, a sorted SHA-256 `manifest` including the protocol, `ok`, `errors` and `warnings`. Exit code `0` indicates success and `1` indicates errors.

### Git and docs subcommands

- `git-check` — verify clean working tree and valid HEAD in the `--git-base` repository (requires `--git-base`).
- `docs-check` — verify existence of `REQUIREMENTS.md`, `WORKFLOW.md`, and `REFERENCES.md` in hardcoded `usereq/docs` (requires `--prj-base`).
- `git-wt-name` — print a collision-probed standardized worktree name `useReq-<PROJECT>-<BRANCH>-<TIMESTAMP>-<6HEX>` (requires `--git-base`).
- `git-wt-create WT_NAME [--json]` — create an isolated git worktree and branch with the given name under the `--git-base` repository, enforcing strict `--prj-base` containment inside `--git-base`, pre-checking branch/path/worktree collisions, copying `.venv` and `node_modules` from `--prj-base` into the matching relative path when present, and rolling back only objects created in the call on failure (requires both `--git-base` and `--prj-base`). With `--json`, emits `schema_version` `1` worktree metadata (`wt_name`, `git_base`, `prj_base`, `wt_git_base`, `wt_prj_base`, `rel_prj_path`, `branch`, `base_commit`).
- `git-wt-delete WT_NAME` — hardened removal of the exact target worktree and branch by name (requires `--git-base`): queries parsed porcelain worktree records fail-closed, refuses deleting the main worktree, requires the worktree to be checked out on `refs/heads/<WT_NAME>`, and never executes `git branch -D` if `git worktree remove` fails.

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
| `release` | Inspect or change the version, publish a release or resume publication only on explicit request |

# Documentation

## Supported CLIs and Extensions

### High-Level Assessment

- 🌟 **pi.dev CLI** 🌟 - Supports user-level Agent Skills from `~/.pi/agent/skills/`.
- 🌟 **Antigravity CLI** 🌟 - Evolution of Gemini CLI; supports user-level skills from `~/.gemini/config/skills/`.
- 👍 **OpenClaw** 👍 - Supports user-level skills from `~/.openclaw/workspace/skills/`.
- 👍 **OpenCode** 👍 - Many models available; supports user-level skills from `~/.config/opencode/skills/`.
- **Mistral Vibe CLI** (`vibe`) - Supports user-level skills from `~/.vibe/skills/`. [Mistral Vibe skills documentation](https://docs.mistral.ai/vibe/code/cli/skills)
- ⚖️ **Claude Code** ⚖️ - Only supports Claude/Anthropic models; supports user-level skills from `~/.claude/skills/`.
- ⚖️ **GitHub Copilot** ⚖️ - Supports user-level skills from `~/.copilot/skills/`.
- 🆘 **OpenAI Codex** 🆘 - Only supports OpenAI models; supports user-level skills from `~/.codex/skills/`.

### useReq/req Support

- ✅ pi.dev CLI
- ✅ Antigravity CLI
- ✅ Claude Code
- ✅ GitHub Copilot
- ✅ Mistral Vibe CLI
- ✅ OpenAI Codex
- ✅ OpenClaw
- ✅ OpenCode

| ✅ supported | ❌ not supported |

Use the provider identifiers in the [Providers table](#providers) to configure these CLIs. An unknown provider token produces an English error and exit code 1. useReq installs skills only.

### Skills Details

Every enabled provider receives `req-<name>/SKILL.md` skill directories under its hardcoded skills root:

- ✅ pi.dev CLI: [`/skill:req-create`] — `~/.pi/agent/skills/req-create/SKILL.md`; pi discovers user skills from `~/.pi/agent/skills/` and registers them as `/skill:name` commands; arguments after the command are appended to the skill content as `User: <args>`.
- ✅ Antigravity CLI: [`$req-create`] — `~/.gemini/config/skills/req-create/SKILL.md`.
- ✅ OpenAI Codex: [`$req-create`] — `~/.codex/skills/req-create/SKILL.md`.
- ✅ Claude Code: [`/req-create`] — `~/.claude/skills/req-create/SKILL.md`.
- ✅ GitHub Copilot: [`/req-create`] — `~/.copilot/skills/req-create/SKILL.md`.
- ✅ Mistral Vibe CLI: [`/req-create`] — `~/.vibe/skills/req-create/SKILL.md`.
- ✅ OpenClaw: [`$req-create`] — `~/.openclaw/workspace/skills/req-create/SKILL.md`.
- ✅ OpenCode: [`/req-create`] — `~/.config/opencode/skills/req-create/SKILL.md`.

## Default Workflow

Each installed `SKILL.md` contains the complete workflow protocol under `Role Invariants & Policies`. The agent can read all seven sections without opening a separate protocol file. Installation delivers the instructions deterministically. It cannot guarantee that a model will follow them.

Start with `req-orchestrate`. It coordinates the other 17 skills and leaves project edits, worktrees and commits to authorized roles.

- **Mode A (subagent)** — each child loads its entire installed skill, including the protocol, and checks project context and compatibility independently.
- **Mode B (inline)** — the coordinator loads the full delegated skill and reuses its verified project context. It skips only the skill's `Activation Gate & Pre-Flight` and final argument slot. The role rules, embedded protocol, output contract and numbered steps still apply.

In both modes, `req-analyze` and `req-check` are read-only. Roles that edit project files use an isolated worktree and respect any steps the host owns. `req-release` acts directly on the original repository only for explicitly authorized version or release operations.

Click to zoom flowchart image.

[![Flowchart](https://raw.githubusercontent.com/Ogekuri/CLI-useReq/refs/heads/master/images/flowchart-bw.svg)](https://raw.githubusercontent.com/Ogekuri/CLI-useReq/refs/heads/master/images/flowchart-bw.svg)

## Guidelines

`GUIDELINES_DIR` points to the active package's `resources/guidelines` directory and is fixed. Guideline files stay in the package. `%%TEMPLATE_PATH%%` resolves to the home-relative path of the four authoring templates. The protocol is embedded at installation and needs no runtime path.

After upgrading the CLI package, run `req install` to refresh the embedded protocol and template paths, then `req check` to verify the result. If auto-install already regenerated the skills, run `req check` directly.

## Repository Documentation

Requirements-driven projects keep their normative documentation under hardcoded `usereq/docs`:

- `REQUIREMENTS.md` — the Software Requirements Specification (SRS).
- `WORKFLOW.md` — runtime model: execution units, call-trace trees, communication edges.
- `REFERENCES.md` — structured symbol index of the source code.
- `FLOWCHART.md` — workflow flowchart.

## Development Notes

- `scripts/cli-usereq.sh` runs the CLI via `uv run cli-usereq` from the repository root, forwarding all user arguments unchanged.
- `scripts/test-install.sh` performs an isolated-HOME smoke installation (`--enable pi` + `install`).
- The first-party catalog under `src/usereq/resources/` contains 18 workflow prompts in `prompts/`, 4 authoring templates in `templates/` and 1 shared protocol in `protocols/Execution_Protocol_Common.md`. Validate it offline with `req catalog-check --source src/usereq/resources` and `uv run pytest`.
- `src/usereq/archive_check.py` is a stdlib-only archive parity verifier with zero relative imports runnable both as `python3 -m usereq.archive_check` and bare `python3 src/usereq/archive_check.py --dist-dir DIR --source-root ROOT [--version VER] [--json]`. It verifies exact versioned wheel (`*.whl`) and sdist (`*.tar.gz`) counts and byte-for-byte SHA-256 parity of all 18 canonical prompts, 4 authoring templates, the common protocol and `prompts-version.txt` against `src/usereq/resources/`.
- `scripts/build.sh` performs a clean release build into `dist/`: it verifies `uv` and `git`, removes non-tracked and old-version `dist/` entries, builds the sdist and wheel with the frozen lockfile, prunes build intermediates, verifies archive inventory and bundled-resource parity via `python -m usereq.archive_check`, and prints the artifact and cleanup summary.
- `scripts/pre-release-check.sh` runs the release gate in order: environment, worktree cleanliness (skippable with `--allow-dirty`), the system-installed `cli-usereq` pre-flight static check, `uv sync --frozen`, a temporary-directory sdist/wheel build verified by `usereq.archive_check`, `static-check`, and `uv run pytest`, cleaning every generated intermediate on exit.
- `.github/workflows/release-pypi.yml` runs bare `python3 src/usereq/archive_check.py` against pre-built `dist/` artifacts before build-provenance attestation, GitHub Release creation, and master-only PyPI publication via OIDC trusted publishing.
- `uv.lock` is the canonical dependency lockfile for execution, build, development, testing, and static analysis.

## Note on Git usage

This section describes the Git behavior when executing the commands provided by the scripts.

- Required state before execution:
  - Execute commands from a working branch (not in detached HEAD).
  - Preferably, the working tree should be clean: avoid unintended changes in the repository before starting the scripts.
  - Save all files and verify that you are in the correct project directory.
  - **IMPORTANT:** `useReq/req` stores provider configuration in the user-global file `~/.config/cli-usereq/config.json` and project `static-check` configuration in the project-local file `<prj-base>/.usereq.conf` (project directories are hardcoded to `usereq/docs`, `src`, and `tests`). Read-only commands resolve missing canonical defaults strictly in memory without creating or modifying either file; explicit configuration-mutating commands persist complete scope defaults while preserving pre-existing and unknown third-party keys.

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

- **[Astral](https://astral.sh)** — for `uv`, the Python package and project manager that powers installation, execution, and self-upgrade.
- **[OpenAI tiktoken](https://github.com/openai/tiktoken)** — token counting for LLM context budgeting.
- **[pyright](https://github.com/microsoft/pyright)** and **[ruff](https://github.com/astral-sh/ruff)** — the static-analysis engines invoked as `Command` checkers from your `PATH`.
- **[tree-sitter](https://tree-sitter.github.io/tree-sitter/)** — inspiration for the multi-language source-analysis approach.
