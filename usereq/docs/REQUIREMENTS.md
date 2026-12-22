---
title: "useReq Requirements"
description: "Software Requirements Specification"
date: "2026-11-30"
version: 1.30
author: "Ogekuri"
scope:
  paths:
    - "**/*.py"
  excludes:
    - ".*/**"
visibility: "draft"
tags: ["markdown", "requirements", "srs"]
---

# useReq Requirements

## 1. Introduction
useReq is a text-based CLI that initializes and updates repository resources for multi-agent workflows and source-analysis commands.

### 1.1 Document Rules
- This document MUST be written and maintained in English.
- RFC 2119 keywords MUST be used exclusively: MUST, MUST NOT, SHOULD, SHOULD NOT, MAY.
- Each requirement MUST be atomic, single-sentence, and testable; target <= 35 words per requirement; split compound behavior into separate requirement IDs.
- Requirement bullets in requirements sections MUST start with a unique, stable requirement ID and MUST preserve all pre-existing ID values.
- Pre-existing requirement IDs MUST NOT be renumbered, renamed, or reused; newly created requirement IDs MUST be appended beyond the current highest ID.
- This document MUST NOT introduce requirements about source-code comment authoring style beyond already preserved requirements.

### 1.2 Project Scope
- Primary interface: CLI (`req`, `usereq`, `cli-usereq`).
- Functional domains: user-level CLI resource generation, user-global and project-local configuration persistence, source analysis, token counting, compression, construct extraction, Doxygen field extraction, and git worktree management.
- Out-of-scope for this SRS rewrite: source-code modification.

### 1.3 Components and Dependencies
- Runtime: Python 3.11+.
- Core libraries: `argparse`, `pathlib`, `json`, `re`, `os`, `shutil`, `subprocess`, `urllib`.
- Tokenization: `tiktoken` (`cl100k_base` default).
- Workflow automation: `.github/workflows/release-pypi.yml`.

### 1.4 Project Structure (evidence tree)
```text
.
├── docs/
│   ├── REQUIREMENTS.md
│   ├── REFERENCES.md
│   └── WORKFLOW.md
├── .github/workflows/
│   └── release-pypi.yml
├── src/usereq/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── source_analyzer.py
│   ├── generate_markdown.py
│   ├── compress.py
│   ├── compress_files.py
│   ├── find_constructs.py
│   ├── doxygen_parser.py
│   ├── token_counter.py
│   └── resources/
│       ├── guidelines/
│       ├── prompts/
│       └── templates/
└── tests/
    ├── fixtures/
    └── test_*.py
```

### 1.5 User Interface and Behavioral Overview
- Implemented UI is CLI-only; no GUI behavior is implemented.
- Output channels: stdout for normal payloads and stderr for warnings/errors/verbose status.
- Configuration persistence: user-global file `~/.config/cli-usereq/config.json` (`providers`, `auto-install`) and project-local file `<prj-base>/.usereq.conf` (`docs-dir`, `tests-dir`, `src-dir`, `static-check`), resolving missing defaults strictly in memory on read and persisting complete defaults only on explicit write.

### 1.6 Performance Evidence
No explicit performance optimizations identified.

## 2. Project Requirements

### 2.1 Project Functions

### 2.2 Project Constraints

## 3. Requirements

### 3.1 Design and Implementation Constraints

### 3.2 CLI Interface and Lifecycle
- **SRS-034**: MUST accept `--upgrade` and `--uninstall`, keep provider configuration exclusive to `--enable`/`--disable PROVIDER`, and reject removed legacy flags (`--provider`, `--enable-provider`, `--disable-provider`, `--base`, `--here`, `--get-base-path`, `--docs-dir`, `--src-dir`, `--tests-dir`, `--guidelines-dir`, `--add-guidelines`, `--upgrade-guidelines`, `--update`, `--remove`).
- **SRS-035**: MUST implement the following behavior: The `install` command MUST require at least one enabled provider persisted under `"providers"`; otherwise it MUST print an English error and exit code 4. Each enabled provider installs skills only.
- **SRS-036**: MUST implement the following behavior: The installation summary table MUST include rows only for providers whose skills were installed during the current invocation.
- **SRS-049**: MUST implement the following behavior: Immediately after the SRS-513/SRS-514 resource report, CLI MUST print a Unicode box-drawing installation summary table with bright-red border lines.
- **SRS-290**: MUST implement the following behavior: The `Skills Installed` column MUST use a maximum display width of 50 characters and MUST wrap overflowing content onto subsequent lines.
- **SRS-291**: MUST implement the following behavior: The installation summary table MUST contain exactly the `Provider` and `Skills Installed` columns.
- **SRS-296**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-055**: MUST implement the following behavior: The repository MUST keep `uv.lock` as the canonical committed dependency lockfile for execution, build, development, testing, and static analysis environments, and MUST NOT keep a root `requirements.txt` manifest.
- **SRS-056**: MUST implement the following behavior: `scripts/cli-usereq.sh` MUST execute the CLI via the `cli-usereq` program name through `uv run` from repository root, MUST forward all user-provided CLI arguments unchanged, and MUST rely on uv-managed runtime environments.
- **SRS-342**: MUST implement the following behavior: `README.md` MUST include a `Requirements` section stating that Astral `uv` tool is required for `scripts/cli-usereq.sh` and recommended project CLI execution workflows.
- **SRS-352**: MUST implement the following behavior: `README.md` MUST describe only currently supported CLI flags and provider syntax, and MUST NOT describe removed standalone flags or `--enable SPEC` syntax superseded by `--enable PROVIDER`.
- **SRS-610**: MUST document in `README.md` that `files-compress`, `compress`, `files-find`, and `find` emit `<n>:`-prefixed lines by default and MUST NOT document `--enable-line-numbers`.
- **SRS-611**: MUST document in CLI inline help that `files-compress`, `compress`, `files-find`, and `find` emit `<n>:`-prefixed lines by default without any enabling option.
- **SRS-629**: MUST document in `README.md` the `audit` subcommand, including that `--prj-base` is optional and that the audit table reports per-checker installation status resolved on the user `PATH`.
- **SRS-667**: MUST document in `README.md` that `Command` is the only static-check module, that checkers resolve from the user `PATH` instead of bundled packages, and the Python defaults `pyright --outputjson`, `ruff check --output-format concise --no-fix`, and `bandit`.
- **SRS-264**: MUST implement the following behavior: Runtime dependency declarations in `pyproject.toml` `[project].dependencies` MUST be present in the locked package set defined by `uv.lock`; `[project].dependencies` MUST include `bandit`; `[build-system].requires` MAY be outside `uv.lock`.
- **SRS-666**: MUST declare `ruff` and `pyright` in `pyproject.toml` `[dependency-groups].dev` so `uv run` exposes them on `PATH` for the project `static-check` stage.
- **SRS-064**: MUST load persisted `providers` from `~/.config/cli-usereq/config.json` for the `install` command and the implicit installation flow; if no provider remains enabled, it MUST raise a config-invalid error.
- **SRS-275**: MUST implement the following behavior: The CLI MUST accept a repeatable `--enable PROVIDER` argument as the sole mechanism for provider enablement, accepting only the provider CLI name exactly like `--disable PROVIDER`.
- **SRS-364**: `PROVIDER` MUST be one of `antigravity`, `claude`, `codex`, `copilot`, `mistral-vibe`, `openclaw`, `opencode`, or `pi`.
- **SRS-365**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-276**: MUST implement the following behavior: `--enable` MUST only update `~/.config/cli-usereq/config.json` and MUST NOT install provider artifacts.
- **SRS-278**: MUST implement the following behavior: If an `--enable` or `--disable` token is unknown, invalid, or misplaced, the CLI MUST print an English error message identifying the invalid token and exit with code 1.
- **SRS-279**: MUST implement the following behavior: The CLI MUST persist `--enable PROVIDER` provider names in the `"providers"` JSON array, replacing all previously persisted entries of the named providers while preserving other providers.
- **SRS-280**: MUST accept bare `install`, `uninstall`, and `show` subcommands without the `--` prefix and MUST NOT require `--git-base`.
- **SRS-281**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-282**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-343**: MUST implement the following behavior: `--upgrade` MUST execute `uv tool install cli-usereq` from the PyPI index only on Linux; on non-Linux, it MUST NOT execute `uv` and MUST print the manual command.
- **SRS-430**: MUST implement the following behavior: The startup release-check MUST query the PyPI JSON API endpoint `https://pypi.org/pypi/cli-usereq/json` and read `info.version` as the latest version.
- **SRS-344**: MUST implement the following behavior: `--uninstall` on Linux MUST execute `uv tool uninstall cli-usereq` and MUST run release-check cache cleanup per SRS-346; on non-Linux, it MUST NOT execute `uv` and MUST print the manual command.
- **SRS-345**: MUST persist startup release-check idle-state at `~/.cache/usereq/check_version_idle-time.json`; idle-state writes MUST create parent directories; `--ver`/`--version` MUST force the HTTP release-check and bypass idle gating.
- **SRS-346**: MUST implement the following behavior: On Linux, `--uninstall` MUST delete `~/.cache/usereq/check_version_idle-time.json` when present and MUST remove `~/.cache/usereq` only when the directory is empty.
- **SRS-348**: MUST execute the startup HTTP release-check only when the idle-state file is missing, the persisted `idle_until_timestamp` is expired, or `--ver`/`--version` is active; otherwise it MUST skip the request.
- **SRS-349**: MUST persist a 3600-second idle-delay after a successful startup HTTP release-check; when the fetched version is newer than the installed version, it MUST print a bright-green stderr message `New version available: installed <installed_version>, latest <latest_version>.`.
- **SRS-350**: MUST print a bright-red stderr diagnostic for every startup release-check failure and MUST rewrite `~/.cache/usereq/check_version_idle-time.json` with a newly calculated `idle_until_timestamp` on every failure.
- **SRS-351**: MUST use an 86400-second idle-delay for startup release-check API call failures (`HTTPError`, `URLError`, `TimeoutError`); all other startup release-check failures MUST use the default 3600-second idle-delay.
- **SRS-359**: MUST use `usereq/docs` as the `docs-dir` default value when `<prj-base>/.usereq.conf` stores no `docs-dir` entry.
- **SRS-360**: MUST resolve `GUIDELINES_DIR` as the packaged `resources/guidelines` directory of the running installation, which MUST NOT be configurable.
- **SRS-361**: MUST use `tests` as the `tests-dir` default value when `<prj-base>/.usereq.conf` stores no `tests-dir` entry.
- **SRS-362**: MUST use `src` as the sole `src-dir` list entry when `<prj-base>/.usereq.conf` stores no `src-dir` entry.
- **SRS-363**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-387**: MUST create missing parent directories on first write of `~/.config/cli-usereq/config.json` and of `<prj-base>/.usereq.conf`.
- **SRS-388**: MUST load `docs-dir`, `tests-dir`, `src-dir`, and `static-check` exclusively from `<prj-base>/.usereq.conf` and MUST NOT load them from `~/.config/cli-usereq/config.json`.
- **SRS-398**: MUST support `set-docs-dir DOCS_DIR` as a bare subcommand that persists the project-relative `docs-dir` value in `<prj-base>/.usereq.conf`.
- **SRS-399**: MUST support the `set-src-dir` bare subcommand with one or more `SRC_DIR` positionals to persist the ordered project-relative `src-dir` list in `<prj-base>/.usereq.conf`, replacing previous entries.
- **SRS-400**: MUST support `set-tests-dir TESTS_DIR` as a bare subcommand that persists the project-relative `tests-dir` value in `<prj-base>/.usereq.conf`.
- **SRS-401**: MUST preserve all unrelated configuration keys when `set-docs-dir`, `set-src-dir`, or `set-tests-dir` writes `<prj-base>/.usereq.conf`.
- **SRS-768**: MUST resolve `<prj-base>/.usereq.conf` from validated `--prj-base` and, on explicit configuration writes, create or update it with all canonical project parameters instead of deleting it when values equal defaults.
- **SRS-787**: MUST terminate every serialized JSON configuration file written to `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.conf` with a trailing newline character (`\n`).
- **SRS-769**: MUST persist `docs-dir`, `tests-dir`, `src-dir`, and `static-check` in `<prj-base>/.usereq.conf` with the same JSON key structure and MUST NOT persist them in `~/.config/cli-usereq/config.json`.
- **SRS-770**: MUST persist every canonical project-scoped key (`docs-dir`, `tests-dir`, `src-dir`, and all 22 `static-check` languages) only on explicit configuration-mutating writes (excluding SRS-804 minimal `init`), preserving pre-existing and unknown keys without omitting default-equal values.
- **SRS-788**: MUST normalize `docs-dir`, `tests-dir`, and `src-dir` to POSIX relative strings without leading `./` or trailing `/` on load and on explicit write.
- **SRS-789**: MUST preserve unknown top-level keys stored in `<prj-base>/.usereq.conf` across read-modify-write mutations unless explicitly removed.
- **SRS-790**: MUST raise `ReqError` with exit code 11 when `<prj-base>/.usereq.conf` contains invalid JSON or a non-object root payload during static-check configuration loading.
- **SRS-771**: MUST resolve each absent project-scoped key or canonical `static-check` language of `<prj-base>/.usereq.conf`, including an absent file, strictly in memory to its SRS-359, SRS-361, SRS-362, or SRS-424 default without mutating disk.
- **SRS-798**: MUST resolve missing hardcoded defaults strictly in memory for `~/.config/cli-usereq/config.json` and `<prj-base>/.usereq.conf` during all read-only commands and read-side config loading, NEVER creating or rewriting either configuration file.
- **SRS-799**: MUST reject invalid JSON or non-object root payloads in `<prj-base>/.usereq.conf` and `~/.config/cli-usereq/config.json` with an error, and MUST NOT create or mutate either file on read or validation failure.
- **SRS-772**: MUST require `--prj-base` for every write of `docs-dir`, `tests-dir`, `src-dir`, or `static-check`, including `--set` and `--unset` on project-scoped paths, and MUST apply SRS-395 when absent.
- **SRS-678**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-679**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-680**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-681**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-682**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-683**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-684**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-685**: MUST include unit tests in `tests/test_cli.py` verifying that the user-global configuration file resolves to `~/.config/cli-usereq/config.json`.
- **SRS-686**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-780**: MUST include unit tests in `tests/test_cli.py` and `tests/test_config_cli.py` verifying SRS-770 explicit write persistence, SRS-798/SRS-799 zero-write read-only resolution and non-object JSON rejection, SRS-772 mandatory `--prj-base`, and SRS-776 scope routing.
- **SRS-687**: MUST document in `README.md` the `~/.config/cli-usereq/config.json` and `<prj-base>/.usereq.conf` key split, in-memory read defaults with explicit-write persistence (SRS-770, SRS-798), and no-argument `--reset-static-check` (SRS-741, SRS-742).
- **SRS-407**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-408**: MUST implement the following behavior: The CLI MUST accept exactly these eleven analysis subcommand tokens without the `--` prefix: `files-tokens`, `files-summarize`, `files-compress`, `files-find`, `tokens`, `summarize`, `compress`, `find`, `files-static-check`, `static-check`, `references`.
- **SRS-409**: MUST NOT parse the legacy `--`-prefixed forms of the SRS-408 subcommands (`--files-tokens`, `--files-summarize`, `--files-compress`, `--files-find`, `--tokens`, `--summarize`, `--compress`, `--find`, `--files-static-check`, `--static-check`, `--references`).
- **SRS-410**: MUST NOT require `--git-base` for any SRS-408 subcommand; `--prj-base` MUST be mandatory exactly for the SRS-408 subcommands listed in SRS-396, and its absence MUST trigger the SRS-395 error behavior.
- **SRS-411**: MUST implement the following behavior: The CLI help output MUST document every SRS-408 subcommand together with exactly the mandatory base arguments required by SRS-396 and SRS-397.
- **SRS-657**: MUST implement `set-docs-dir DOCS_DIR`, `set-src-dir SRC_DIR [SRC_DIR...]`, `set-tests-dir TESTS_DIR`, `test-static-check [ARG...]`, `git-check`, `docs-check`, `git-wt-name`, `git-wt-create WT_NAME`, and `git-wt-delete WT_NAME` exclusively as bare subcommand tokens without the `--` prefix.
- **SRS-658**: MUST NOT parse the legacy `--`-prefixed forms of the SRS-657 commands (`--set-docs-dir`, `--set-src-dir`, `--set-tests-dir`, `--test-static-check`, `--git-check`, `--docs-check`, `--git-wt-name`, `--git-wt-create`, `--git-wt-delete`).
- **SRS-659**: MUST accept `--prj-base` and `--git-base` both before and after each SRS-657 subcommand token while preserving the SRS-396 and SRS-397 mandatory-base behavior of each command.
- **SRS-660**: MUST document every SRS-657 subcommand with its positional arguments and mandatory base arguments in the CLI help output, without listing any SRS-658 legacy form.
- **SRS-661**: MUST reference the bare `test-static-check` name, without the legacy `--` prefix, in every user-facing static-analysis diagnostic and help string.
- **SRS-662**: MUST reference the SRS-657 bare subcommand forms, without any SRS-658 legacy form, in `README.md` and in every packaged prompt resource under `src/usereq/resources/prompts`.
- **SRS-413**: MUST remove all persisted entries of `PROVIDER` from `"providers"` on `--disable PROVIDER`, persisting `"providers": []` when emptied and leaving stored values unchanged for absent entries.
- **SRS-414**: MUST operate `--disable-static-check` on effective merged `static-check` configuration: bare `LANG` MUST persist `{"enabled": "disable", "checkers": []}`, and `LANG=SPEC` MUST remove matching tuples, disabling the language when emptied.
- **SRS-415**: MUST require `--prj-base` for `--enable-static-check`, `--disable-static-check`, and `--reset-static-check`, updating `"static-check"` in `<prj-base>/.usereq.conf`, persisting missing project defaults, and preserving pre-existing unrelated keys without installing artifacts.
- **SRS-741**: MUST accept `--reset-static-check` as a no-argument flag requiring `--prj-base` and MUST NOT accept language positional arguments.
- **SRS-742**: MUST replace the entire `"static-check"` section in `<prj-base>/.usereq.conf` with the packaged SRS-424 default map (`"enabled": "enable"` and default `"checkers"`) for all 22 canonical languages when `--reset-static-check` executes.
- **SRS-743**: MUST preserve pre-existing non-`static-check` keys (`docs-dir`, `tests-dir`, `src-dir`, and unknown keys) in `<prj-base>/.usereq.conf` while persisting missing canonical project defaults when `--reset-static-check` executes.
- **SRS-744**: MUST create or atomically update `<prj-base>/.usereq.conf` with the complete reset `"static-check"` map and all canonical project keys terminated by `\n` when `--reset-static-check` executes.
- **SRS-416**: MUST print active configuration tables in `show` covering `docs-dir`, `tests-dir`, `src-dir`, `auto-install`, enabled providers, and enabled static-check entries.
- **SRS-773**: MUST accept optional `--prj-base` in `show`, resolving `docs-dir`, `tests-dir`, `src-dir`, and `static-check` from `<prj-base>/.usereq.conf` when supplied and from schema defaults otherwise.
- **SRS-417**: MUST implement the following behavior: The `show` subcommand MUST print exactly one installation-status table titled `Installation Status` covering every enabled provider.
- **SRS-462**: MUST implement the following behavior: The `show` Providers table MUST print every configurable provider with the `CLI`, `Enabled`, and `Skills Path` columns.
- **SRS-463**: MUST render each `show` Providers `Skills Path` cell as the home-relative `~/`-prefixed hardcoded provider skills root defined in SRS-382..SRS-386, SRS-486, SRS-493, and SRS-837.
- **SRS-464**: MUST pre-render all discovered prompts in memory and atomically write non-symlink `{skills_root}/req-{prompt_name}/SKILL.md` files for enabled providers, refusing symlink targets or unmanaged colliding directories.
- **SRS-465**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-466**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-418**: MUST atomically install or update user-level managed skills for persisted `"providers"` in `install`, record ownership in `installed-skills.json`, and print the installation summary report.
- **SRS-419**: MUST remove only cli-usereq-managed `req-*` skill directories for persisted `"providers"` in `uninstall`, preserving user-owned skills, pruning emptied roots, and updating `installed-skills.json`.
- **SRS-420**: MUST default `auto-install` to enabled; `--disable-auto-install` MUST persist `"auto-install": false` and `--enable-auto-install` MUST persist `"auto-install": true` in `~/.config/cli-usereq/config.json`.
- **SRS-421**: MUST execute the provider installation flow with persisted providers after `--upgrade` succeeds when `auto-install` is enabled.
- **SRS-450**: SHOULD print an English stderr warning and skip post-upgrade auto-install when no provider is persisted.
- **SRS-422**: MUST print an English error and exit with code 1 when `--disable-static-check` receives an unknown language token or `--disable` receives an unknown provider token.
- **SRS-440**: MUST implement the following behavior: `--upgrade --develop` MUST install the latest tagged GitHub release resolved per SRS-451; without `--develop`/`--dev`, `--upgrade` MUST install from the PyPI index.
- **SRS-445**: MUST implement the following behavior: `--dev` MUST be accepted as an equivalent command-line alias of `--develop` when selecting the GitHub upgrade source for `--upgrade`.
- **SRS-441**: MUST implement the following behavior: `--ver`/`--version` MUST print exactly three stdout lines in order: installed version, PyPI latest version, and GitHub latest version.
- **SRS-442**: MUST implement the following behavior: `--ver`/`--version` MUST query the PyPI JSON API and the GitHub latest-release API bypassing idle gating; unfetchable versions MUST print `unknown`.
- **SRS-518**: MUST implement the following behavior: Each `--ver`/`--version` line MUST render `<LABEL>` left-justified in an 18-character field followed by `: <version>`; labels MUST be `Current Installed`, `Latest @ PyPI`, and `Latest @ GitHub`.
- **SRS-443**: MUST implement the following behavior: `README.md` MUST present PyPI as the primary install/upgrade channel and a dedicated non-primary GitHub section covering GitHub installation and `--develop`/`--dev` upgrades.
- **SRS-446**: MUST implement the following behavior: The CLI help output MUST NOT document removed legacy project-directory persistence and removal flags.
- **SRS-447**: MUST accept the `install` subcommand without `--prj-base`; the `install` subparser MUST NOT define or consume `--prj-base`.
- **SRS-448**: MUST NOT create project directories, validate project-path containment, or persist `docs-dir`/`tests-dir`/`src-dir` values during `install`.
- **SRS-449**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-451**: MUST implement the following behavior: `--upgrade --develop` MUST resolve the installation tag by querying `https://api.github.com/repos/Ogekuri/CLI-useReq/releases/latest` and reading `tag_name`, regardless of the branch holding that tag.
- **SRS-452**: MUST implement the following behavior: On Linux, `--upgrade --develop` MUST execute `uv tool install cli-usereq --from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>`; non-Linux MUST print this manual command and MUST NOT execute `uv`.
- **SRS-453**: MUST implement the following behavior: When the SRS-451 GitHub query fails, `--upgrade --develop` MUST print an English stderr error, MUST NOT execute `uv`, and MUST exit with code 1.
- **SRS-485**: MUST implement the following behavior: The `show` subcommand MUST print providers in alphabetical order by provider name in every provider table.
- **SRS-488**: MUST implement the following behavior: The Providers table `Enabled` cell MUST print `yes` when the provider is enabled and `no` when the provider is disabled.
- **SRS-489**: MUST implement the following behavior: The installation-status table MUST contain one row for every packaged prompt name and enabled provider pair, ordered by prompt name then provider name.
- **SRS-490**: MUST print `OK` in each `Installation Status` `Installed` cell when `req-<prompt_name>` exists under the user-level provider skills root and `MISSING` otherwise.
- **SRS-491**: MUST implement the following behavior: Each installation-status row MUST report `Type` `Skill`, the skill name `req-<prompt_name>`, the provider CLI name, and the provider enabled state.
- **SRS-755**: MUST support `check` as a bare subcommand without the `--` prefix; the `check` subparser MUST NOT define or consume `--prj-base` or `--git-base`.
- **SRS-756**: MUST implement the following behavior: `check` MUST require at least one enabled provider persisted under `"providers"`; otherwise it MUST print an English error and exit with code 4.
- **SRS-757**: MUST evaluate every packaged prompt and enabled provider pair in prompt-then-provider order against `{skills_root}/req-<prompt_name>/SKILL.md`.
- **SRS-758**: MUST implement the following behavior: `check` MUST report status `MISSING` for a pair whose `SKILL.md` is not a regular file.
- **SRS-759**: `check` MUST report `VERSION MISMATCH` when installed frontmatter `version` or `cli-usereq` compatibility differs from the packaged prompt version or running CLI version, before content checks.
- **SRS-760**: `check` MUST print one `Skills Check` table with columns `Type`, `Name`, `CLI`, `Status`, `Installed`, and `Expected`, listing each `MISSING`, `VERSION MISMATCH`, `MISSING TEMPLATE`, or `CONTENT MISMATCH` anomaly, or `(none)`.
- **SRS-761**: `check` rows MUST render `Type` `Skill`, `Name` `req-<prompt_name>`, `CLI` provider name, and `Installed`/`Expected` version pairs or content/template diagnostics, using `-` when absent.
- **SRS-762**: MUST implement the following behavior: `check` MUST exit with code 0 when no anomaly is reported and with code 1 when at least one anomaly is reported.
- **SRS-763**: MUST document `check` in CLI inline help, usage synopsis, and subcommand metavar, including its columns, `MISSING`/`VERSION MISMATCH`/`MISSING TEMPLATE`/`CONTENT MISMATCH` statuses, and exit codes.
- **SRS-764**: MUST document `check` in `README.md`, including enabled-provider requirement, anomaly table, and exit code 1 on anomalies.
- **SRS-508**: MUST implement the following behavior: `--upgrade` MUST accept the auxiliary `--force` argument that forces full package download and complete reinstallation.
- **SRS-509**: MUST implement the following behavior: `--upgrade --force` MUST execute `uv tool install cli-usereq --force --reinstall --refresh` on Linux only; on non-Linux it MUST print this command and MUST NOT execute `uv`.
- **SRS-510**: MUST implement the following behavior: `--upgrade --develop --force` MUST execute `uv tool install cli-usereq --force --reinstall --refresh --from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` on Linux; non-Linux MUST print this manual command and MUST NOT execute `uv`.
- **SRS-511**: MUST implement the following behavior: The CLI inline help MUST document `--force` as an auxiliary `--upgrade` argument that forces download and complete reinstallation.
- **SRS-512**: MUST implement the following behavior: `README.md` MUST document the `--force` auxiliary argument of `--upgrade` for both PyPI and GitHub develop upgrade channels.
- **SRS-513**: MUST implement the following behavior: When installation completes, the CLI MUST print the home-relative packaged guidelines directory path ending with `/` on one line, then bare guideline file names on the next line.
- **SRS-514**: MUST implement the following behavior: Immediately after SRS-513, the CLI MUST print the home-relative packaged templates directory path ending with `/` on one line, then bare template file names on the next line.
- **SRS-515**: MUST implement the following behavior: Every path printed by the installation completion report MUST be composed lexically and MUST NOT resolve symbolic links.
- **SRS-516**: MUST implement the following behavior: Guideline and template file-name lists MUST enumerate only non-hidden, non-symbolic-link regular files in deterministic sorted order.

### 3.2.1 Configuration Schema, CLI Access, and Tree Rendering
- **SRS-519**: MUST expose configuration display and mutation exclusively through `--print [Path]`, `--info [Path]`, `--print-raw`, `--get Path`, `--set Path Value`, `--unset Path`, and `--write-config`.
- **SRS-520**: MUST resolve canonical configuration paths as colon-separated case-sensitive schema tokens and MUST NOT accept the virtual root label `Application_Configuration` inside any CLI path.
- **SRS-521**: MUST define one canonical schema for the `Configuration` section containing `docs-dir`, `tests-dir`, `src-dir`, `providers`, `static-check`, and `auto-install` that drives parsing, validation, defaults, display, and help.
- **SRS-774**: MUST annotate every canonical top-level schema parameter with one storage scope: `global` for `providers` and `auto-install`; `project` for `docs-dir`, `tests-dir`, `src-dir`, and `static-check`.
- **SRS-522**: MUST display every configuration node identifier as its exact canonical schema token, byte for byte, with descriptions and statuses appended after the token.
- **SRS-523**: MUST render every section heading in `--print` and `--info` output as `Token - [Path: <full canonical path>]`.
- **SRS-524**: MUST render `--print` and `--info` through one recursive renderer whose `├──`, `└──`, `│   `, and four-space prefixes derive only from real configuration node topology.
- **SRS-525**: MUST render attached detail lines with the owning node continuation prefix and MUST NOT start any detail line with `├── ` or `└── `.
- **SRS-526**: MUST render a requested subtree as its unconnected node heading followed only by that node's details and descendants.
- **SRS-527**: MUST emit `--get` output as JSON only on stdout without labels, tree decoration, or prompts.
- **SRS-528**: MUST emit `--print-raw` as the unmodified bytes of `~/.config/cli-usereq/config.json` without tree formatting, headings, or reformatting.
- **SRS-529**: MUST create missing `~/.config/cli-usereq/config.json` parent directories and initialize global-scoped schema defaults only on explicit global write commands (`--set`, `--unset`, `--write-config`, `--enable`, `--disable`, `--enable-auto-install`, `--disable-auto-install`), never on read-only commands.
- **SRS-530**: MUST validate the complete resulting configuration against the schema before any `--set` or `--unset` write and MUST NOT mutate stored values when validation fails.
- **SRS-531**: MUST persist `--set` and `--unset` atomically through a same-directory temporary file using flush, fsync, and atomic replacement while preserving the file mode.
- **SRS-532**: MUST write valid `--get`, `--print`, `--print-raw`, and `--info` payloads to stdout and every diagnostic to stderr with exit code 1 on failure and 0 on success.
- **SRS-533**: MUST accept `:<Idx>` array tokens as non-negative 0-based indices and MUST reject negative or out-of-range indices without mutation.
- **SRS-534**: MUST support `append`, `+`, and `insert:<Idx>` array operations that insert exactly one validated item and keep indices contiguous after deletion.
- **SRS-535**: MUST accept exactly one JSON item for `:<Idx>`, `:append`, `:+`, and `:insert:<Idx>` array writes and a JSON array only for whole-array writes.
- **SRS-536**: MUST reject `--unset` on a required dictionary field without a schema default with an English error and no mutation.
- **SRS-537**: MUST render `--print` parameters as `Token = <JSON value>` followed by `(default)` or `(custom | default: <default>)`, and collections as summaries with attached rectangular tables.
- **SRS-538**: MUST render `--info` parameters as `Token - [Type: constraints] Description` followed by `Default`, `Set cmd`, `Reset cmd`, schema tables, and complete canonical-path command examples.
- **SRS-539**: MUST build every table from measured Unicode display widths with aligned borders and MUST omit tables for empty collections in favor of complete-path action hints.
- **SRS-540**: MUST document `static-check` entry fields through an `Item Schema` table and expose field-level `Configuration:static-check:<Language>:checkers:<Idx>:<Field>` write paths.
- **SRS-541**: MUST render every published command example with shell quoting, a complete canonical path, and a value valid under the active schema.
- **SRS-542**: MUST update the shared schema, CLI behavior, `--info` documentation, and tests together whenever configurable options, defaults, constraints, or storage change.
- **SRS-775**: MUST implement the following behavior: `--print`, `--info`, and `--get` MUST accept optional `--prj-base`, resolving project-scoped parameters from `<prj-base>/.usereq.conf` when supplied and from schema defaults otherwise.
- **SRS-776**: MUST implement the following behavior: `--set` and `--unset` MUST write global-scoped paths to `~/.config/cli-usereq/config.json` and project-scoped paths to `<prj-base>/.usereq.conf`, requiring `--prj-base` only for project-scoped paths.
- **SRS-777**: MUST implement the following behavior: root-section `--set Configuration` and `--unset Configuration` MUST address `<prj-base>/.usereq.conf` when `--prj-base` is supplied and `~/.config/cli-usereq/config.json` otherwise, persisting only addressed-scope keys.
- **SRS-778**: MUST implement the following behavior: `--print-raw` and `--write-config` MUST address only `~/.config/cli-usereq/config.json` and MUST ignore `--prj-base`.
- **SRS-779**: MUST append `--prj-base <path>` to every published `--set` or `--unset` command example addressing a project-scoped parameter.
- **SRS-593**: MUST support `--write-config` persisting into `~/.config/cli-usereq/config.json` the schema default value of every global-scoped canonical top-level parameter missing from the stored payload.
- **SRS-594**: MUST implement the following behavior: `--write-config` MUST NOT alter the stored value of any parameter already present in `~/.config/cli-usereq/config.json`.
- **SRS-595**: MUST implement the following behavior: `--write-config` MUST validate the complete resulting configuration per SRS-530 and MUST persist it through the SRS-531 atomic writer.
- **SRS-596**: MUST implement the following behavior: `--write-config` MUST bootstrap an absent `~/.config/cli-usereq/config.json` from global-scoped schema defaults per SRS-529 and MUST NOT require `--prj-base`.
- **SRS-597**: MUST implement the following behavior: `--write-config` MUST emit no stdout payload and MUST exit with code 0 on success and 1 with an English stderr diagnostic on failure.

### 3.2.2 CLI Table Rendering Style
- **SRS-636**: MUST render the top and bottom borders of every CLI-generated table with rounded corner glyphs `╭`, `╮`, `╰`, `╯` joined by `─` segments and `┬`/`┴` column junctions.
- **SRS-637**: MUST render the header-to-content separator of every CLI-generated table as one double line composed of `╞`, repeated `═` segments, `╪` column junctions, and `╡`.
- **SRS-638**: MUST render inter-row separators of CLI-generated tables, when a table emits them, as single `├`/`┼`/`┤` lines so only the header separator is double.
- **SRS-641**: MUST render every structural character of every CLI-generated table using exclusively the base glyph set `╭ ╮ ╰ ╯ │ ─ ┬ ┴ ├ ┼ ┤` plus the separator glyph set `═ ╤ ╧ ╞ ╪ ╡`.
- **SRS-642**: MUST NOT constrain the color or font of CLI-generated table cell content; table style requirements govern only structural border and separator glyphs.

### 3.3 Provider Resource Generation
- **SRS-381**: MUST install provider skills exclusively into user-level CLI configuration directories under the user HOME directory and MUST NOT write into project or git-repository directories.
- **SRS-382**: MUST install provider `claude` skills to `~/.claude/skills`.
- **SRS-383**: MUST install provider `codex` skills to `~/.codex/skills`.
- **SRS-384**: MUST install provider `antigravity` skills to `~/.gemini/config/skills`.
- **SRS-385**: MUST install provider `opencode` skills to `~/.config/opencode/skills`.
- **SRS-386**: MUST install provider `pi` skills to `~/.pi/agent/skills`.
- **SRS-095**: MUST generate `SKILL.md` for each skill subdirectory of every enabled provider using prompt body substituted with only `%%TEMPLATE_PATH%%`, `%%GUIDELINES_FILES%%`, `%%GUIDELINES_PATH%%`, `%%DOC_PATH%%`, `%%SRC_PATHS%%`, `%%TEST_PATH%%`, `%%ARGS%%`, and `%%CLIUSEREQVERSION%%` tokens, and provider-resolved YAML front matter.
- **SRS-368**: MUST set `SKILL.md` YAML `name` to `req-<prompt_name>` and `description` to the YAML-escaped output of `extract_skill_description(prompt_frontmatter)`.
- **SRS-389**: MUST NOT emit `model`, `tools`, or `allowed-tools` fields in generated skill artifacts.
- **SRS-402**: MUST render the `%%GUIDELINES_PATH%%` substitution as the home-relative `~/`-prefixed GUIDELINES_DIR path ending with `/`.
- **SRS-403**: MUST render the `%%GUIDELINES_FILES%%` substitution as a comma-separated list of home-relative `~/`-prefixed guideline file paths.
- **SRS-498**: MUST render the `%%TEMPLATE_PATH%%` substitution as the home-relative `~/`-prefixed packaged `resources/templates` directory path of the running installation, ending with `/`.
- **SRS-500**: MUST render `%%DOC_PATH%%` as the SRS-359 schema default `docs-dir` value because `install` consumes no `--prj-base` (SRS-447).
- **SRS-501**: MUST render `%%SRC_PATHS%%` as comma-separated backticked SRS-362 schema default `src-dir` entries, each ending with `/`.
- **SRS-502**: MUST render `%%TEST_PATH%%` as the backticked SRS-361 schema default `tests-dir` value, ending with `/`.
- **SRS-504**: MUST enumerate the `%%GUIDELINES_FILES%%` substitution without following symbolic links, excluding symbolic-link directory entries.
- **SRS-505**: MUST render the `%%GUIDELINES_PATH%%` and `%%TEMPLATE_PATH%%` substitutions as lexical packaged directory paths without resolving symbolic links.
- **SRS-404**: MUST NOT copy, create, update, or delete guideline files in project or user directories.
- **SRS-371**: MUST implement the following behavior: When `src/usereq/resources/prompts/flowchart.md` exists, provider resource generation MUST emit `req-flowchart` skill artifacts for every enabled provider.

- **SRS-353**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.

- **SRS-354**: MUST write provider `pi` skill artifacts as `req-<prompt_name>/SKILL.md` files under `~/.pi/agent/skills`.

- **SRS-366**: MUST configure `scripts/test-install.sh` to pass `--enable pi` during configuration and invoke the `install` subcommand without `--prj-base` for installation.

- **SRS-367**: MUST configure `scripts/test-install.sh` to isolate `HOME` to a disposable directory and remove user-level provider skills directories including `~/.pi/agent/skills` inside it before clean installation.

- **SRS-263**: MUST implement the following behavior: The CLI MUST treat files under `src/usereq/resources/prompts` as read-only package inputs and MUST NOT create, modify, overwrite, rename, or delete files in that directory.
- **SRS-467**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-468**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-469**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-470**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-486**: MUST install provider `openclaw` skills to `~/.openclaw/workspace/skills`.
- **SRS-493**: MUST install provider `copilot` skills to `~/.copilot/skills`.
- **SRS-751**: MUST substitute every `%%CLIUSEREQVERSION%%` occurrence of a packaged prompt document with the running cli-usereq version resolved by `load_package_version()` before front matter extraction.
- **SRS-752**: MUST copy the prompt front matter top-level `version` entry line verbatim into the generated `SKILL.md` front matter immediately after the `description` entry.
- **SRS-753**: MUST copy the prompt front matter top-level `compatibility` entry block verbatim, after SRS-751 substitution, into the generated `SKILL.md` front matter immediately after the `version` entry.
- **SRS-754**: MUST omit the `version` or `compatibility` entry from the generated `SKILL.md` front matter when the prompt front matter declares no such top-level entry.
- **SRS-837**: MUST install provider `mistral-vibe` skills to `~/.vibe/skills`.

### 3.4 Removal and Cleanup
- **SRS-390**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.

### 3.5 CI/CD Release Workflow
- **SRS-129**: MUST implement the following behavior: The workflow MUST create GitHub Release for the tag and load any assets present under `dist/`.
- **SRS-130**: MUST implement the following behavior: The workflow MUST generate artifact certifications for every file present in `dist/` when any exist.
- **SRS-268**: MUST implement the following behavior: The `.github/workflows/release-pypi.yml` workflow MUST define `workflow_dispatch` under `on` in addition to tag-push triggers so releases MAY be launched manually without altering automatic tag-trigger behavior.
- **SRS-431**: MUST implement the following behavior: The release automation workflow MUST be defined at `.github/workflows/release-pypi.yml` and the legacy `.github/workflows/release-uvx.yml` file MUST be absent from the repository.
- **SRS-432**: MUST implement the following behavior: On canonical version-tag push, the workflow MUST execute provenance attestation and GitHub Release creation from any pre-built `dist/` artifacts present in the tagged commit independently of `origin/master` reachability.
- **SRS-433**: MUST implement the following behavior: The workflow MUST publish any sdist and wheel present in the tagged commit `dist/` to PyPI project `cli-usereq` through the official `pypa/gh-action-pypi-publish` GitHub Action authenticated via GitHub OIDC trusted publishing.
- **SRS-434**: MUST implement the following behavior: The PyPI publish job MUST execute only when the tagged commit is reachable from `origin/master`; tags reachable only from `origin/develop` MUST skip PyPI publication.
- **SRS-455**: MUST execute every JavaScript-based GitHub Action referenced by `.github/workflows/release-pypi.yml` on Node24 runtime or later.
- **SRS-456**: MUST reference `actions/checkout@v5` major or later in `.github/workflows/release-pypi.yml`.
- **SRS-457**: MUST reference `actions/attest-build-provenance@v3`, `softprops/action-gh-release@v3`, and `mikepenz/release-changelog-builder-action@v6` majors or later.
- **SRS-458**: MUST NOT set `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION` or `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24` environment overrides in the workflow.
- **SRS-572**: The release workflow MUST consume release assets exclusively from tagged commit `dist/`, verify archive parity via stdlib-only `src/usereq/archive_check.py` when artifacts exist, and MUST NOT run `uv`, build, pytest, or `prompts-update.sh`.

### 3.5.1 Package Distribution and Resource Inclusion
- **SRS-272**: MUST implement the following behavior: The `[tool.setuptools.package-data]` section in `pyproject.toml` MUST enumerate only `resources/guidelines/*`, `resources/prompts/*`, `resources/templates/*`, `resources/prompts-version.txt`, and `resources/static-check-default-config.json`.
- **SRS-273**: MUST implement the following behavior: The `[tool.setuptools.package-data]` section in `pyproject.toml` MUST NOT list glob patterns that reference non-existent directories under `src/usereq/resources/`.
- **SRS-274**: MUST implement the following behavior: The built distribution (sdist and wheel) MUST include every file under `src/usereq/resources/`, ensuring congruent behavior between local development execution, `uv`-installed package execution, and `uvx` live execution.
- **SRS-435**: MUST implement the following behavior: `pyproject.toml` `[project].name` MUST be `cli-usereq`, matching the registered PyPI trusted-publisher project name for repository `Ogekuri/CLI-useReq` and workflow `release-pypi.yml`.
- **SRS-436**: MUST implement the following behavior: `pyproject.toml` `[project].authors` MUST declare `Ogekuri` as the author.
- **SRS-437**: MUST implement the following behavior: `pyproject.toml` `[project.urls]` `Homepage` and `Repository` MUST reference the `https://github.com/Ogekuri/CLI-useReq` repository.
- **SRS-454**: MUST deploy exactly the console-script entry points `req` and `cli-usereq` declared in `pyproject.toml` `[project.scripts]`, both bound to `usereq.cli:main`.
- **SRS-495**: MUST resolve the packaged document-template directory as `src/usereq/resources/templates` and MUST raise an English error when it is absent or contains no non-hidden files.
- **SRS-497**: MUST bundle the guideline documents as package data under `src/usereq/resources/guidelines`, and the directory MUST contain at least one non-hidden guideline file.
- **SRS-746**: MUST distribute the Google Rust Style Guide as the packaged guideline file `src/usereq/resources/guidelines/Google_Rust_Style_Guide.md`, included in built distributions per SRS-274.

### 3.5.2 Release Build Script and Repository Ignore Policy
- **SRS-546**: MUST implement the following behavior: `scripts/build.sh` MUST resolve the repository root from its own filesystem location and MUST execute every build stage from that root independently of the caller working directory.
- **SRS-547**: MUST implement the following behavior: `scripts/build.sh` MUST verify that the `uv` command is executable and MUST print an English error and exit with code 1 when it is absent.
- **SRS-548**: MUST implement the following behavior: `scripts/build.sh` MUST remove from `dist/` every non-git-tracked entry and every git-tracked release artifact whose embedded version differs from the project version, and MUST remove an emptied `dist/` directory.
- **SRS-549**: MUST implement the following behavior: `scripts/build.sh` MUST build the sdist and wheel into `dist/` via `uv run --project <root> --frozen --with build python -m build --outdir <root>/dist` and MUST exit with a non-zero code when the build fails.
- **SRS-550**: `scripts/build.sh` MUST verify `dist/` after building via `python -m usereq.archive_check` for exact versioned wheel/sdist inventory and bundled resource byte parity, exiting non-zero on failure.
- **SRS-551**: MUST implement the following behavior: `scripts/build.sh` MUST print a summary listing every artifact in `dist/` and MUST exit with code 0 only when every stage succeeds.
- **SRS-566**: MUST implement the following behavior: `scripts/build.sh` MUST verify that the `git` command is executable and MUST print an English error and exit with code 1 when it is absent.
- **SRS-567**: MUST implement the following behavior: `scripts/build.sh` MUST remove the `build/` directory and every `src/*.egg-info` directory before the compile stage.
- **SRS-568**: MUST implement the following behavior: `scripts/build.sh` MUST preserve every removal target containing git-tracked files except old-version `dist/` artifacts, and MUST print an English warning identifying each preserved target.
- **SRS-569**: MUST implement the following behavior: `scripts/build.sh` MUST remove the `build/` directory and every `src/*.egg-info` directory after the build, leaving only git-tracked files and the built artifacts in `dist/`.
- **SRS-570**: MUST implement the following behavior: `scripts/build.sh` MUST print a summary listing every removed and every skipped cleanup path.
- **SRS-578**: MUST implement the following behavior: `scripts/build.sh` MUST resolve the project name and the project version from the `name` and `version` fields of the `[project]` section of the repository `pyproject.toml`.
- **SRS-579**: MUST execute the SRS-548 `dist/` removal before the SRS-549 compile stage.
- **SRS-580**: MUST implement the following behavior: When `pyproject.toml` declares no project name or version, `scripts/build.sh` MUST skip only the git-tracked old-version `dist/` removal and MUST continue the build.
- **SRS-552**: MUST implement the following behavior: The `.gitignore` file MUST preserve the inverse exclusion strategy of default exclusions followed by `!` re-inclusion rules.
- **SRS-553**: MUST implement the following behavior: The `.gitignore` file MUST NOT ignore the `dist/` directory or any entry beneath it, and MUST re-include `dist/` and `dist/**/*` in the `Include specific files and directories` section.
- **SRS-554**: MUST implement the following behavior: Every file under `dist/`, git-tracked or newly generated, MUST remain versionable and MUST NOT be excluded by the `.gitignore` rules.
- **SRS-555**: MUST implement the following behavior: The `.gitignore` file MUST NOT contain any exclusion rule that matches `dist/` or any file beneath it.

### 3.6 Source Analysis Core
- **SRS-131**: MUST implement the following behavior: The `usereq.source_analyzer` module MUST support 22 programming languages: C (`.c`), C++ (`.cpp`), C# (`.cs`), Elixir (`.ex`), Go (`.go`), Haskell (`.hs`), Java (`.java`), JavaScript (`.js`, `.mjs`), Kotlin (`.kt`), Lua (`.lua`), Perl (`.pl`), PHP (`.php`), Python (`.py`), Ruby (`.rb`), Rust (`.rs`), Scala (`.scala`), Shell (`.sh`), Swift (`.swift`), SystemVerilog (`.sv`, `.svh`, `.sva`), TypeScript (`.ts`), Verilog (`.v`, `.vh`), and Zig (`.zig`).
- **SRS-133**: MUST implement the following behavior: Each recognized element MUST contain: element type, initial row, final row, source code extract (maximum 5 rows), optional name, optional signature, optional visibility, optional parent name, optional inheritance, hierarchical depth.
- **SRS-143**: MUST implement the following behavior: The `usereq.source_analyzer` module MUST extract the documentation comment blocks associated with each construct and store them in `SourceElement` for the Doxygen parsing downstream.

### 3.7 Token Counting

### 3.8 Reference Markdown Generation

### 3.9 Source Compression
- **SRS-605**: MUST prefix every emitted code line of the `files-compress`, `compress`, `files-find`, and `find` subcommands with `<n>:` carrying the original source line number; line numbering MUST be unconditional.
- **SRS-606**: MUST define no line-number option for the `files-compress`, `compress`, `files-find`, and `find` subcommands; line-numbered output MUST be produced without any option.
- **SRS-607**: MUST implement the following behavior: `compress_source`, `compress_file`, `compress_files`, `format_construct`, and `find_constructs_in_files` MUST expose no line-number toggle parameter and MUST emit line numbers unconditionally.
- **SRS-608**: MUST keep the `files-compress` and `compress` compression pipeline removing comments, docstrings, blank lines, and extra whitespace from emitted code blocks.

### 3.10 Construct Extraction and Command Operations
- **SRS-177**: MUST implement the following behavior: The `summarize` command MUST select candidate files from `git ls-files` output under `src-dir` values loaded from `<prj-base>/.usereq.conf`, then keep only supported extensions from SRS-131.
- **SRS-179**: MUST implement the following behavior: The `compress` command MUST select candidate files from `git ls-files` output under `src-dir` values loaded from `<prj-base>/.usereq.conf`, then keep only supported extensions from SRS-131.
- **SRS-180**: MUST implement the following behavior: For `summarize`, `compress`, `find`, and `static-check`, `EXCLUDED_DIRS` MUST contain only directory names that are not already excluded by `.gitignore`.
- **SRS-181**: Source-file enumeration MUST use `git ls-files` inside Git repositories, fail with a scan error on `git ls-files` errors, and fall back to filtered filesystem walking only outside Git repositories or when `git` is unavailable.
- **SRS-581**: When `summarize` selects zero supported source files, it MUST print the canonical neutral plain-text empty-references status payload to stdout and MUST exit with code 0.
- **SRS-582**: The SRS-581 payload MUST emit `[STATUS]: NO_SOURCE_CODE_DETECTED`, `[FILE_CONTENT]: EMPTY_REFERENCES`, and `No supported source files were detected in the configured project directories.`, and MUST NOT emit `<system_directive>`, `[CONTEXT_UPDATE]`, or `[AGENT_INSTRUCTIONS]` wrappers.
- **SRS-609**: MUST emit `files-find` and `find` construct code blocks by copying matched source lines as-is, preserving comments, docstrings, and whitespace without comment stripping.
- **SRS-705**: MUST support `references` as a bare analysis subcommand that requires `--prj-base`, runs the fail-closed `summarize` pipeline to completion, and captures its stdout before modifying disk state.
- **SRS-706**: MUST atomically replace SRS-392-contained `REFERENCES.md` in the configured `docs-dir` via a temporary file in that directory and `os.replace` only after complete generation, rejecting symlink or directory targets.
- **SRS-707**: MUST print exactly `success` to stdout and exit with code 0 only after atomic replacement of `REFERENCES.md` succeeds.
- **SRS-708**: MUST apply SRS-581 zero-selection semantics in `references`: atomically write the neutral SRS-582 payload to `REFERENCES.md` and print `success` with exit code 0.
- **SRS-709**: MUST fail closed on unreadable or failing source files in `generate_markdown`, `summarize`, and `references`, preserve any existing `REFERENCES.md`, print a stderr diagnostic, and exit non-zero without printing `success`.
- **SRS-710**: MUST reference the `references` subcommand in `README.md` and in the packaged `references.md` prompt resource as a command that overwrites `REFERENCES.md` itself without stdout redirection.

### 3.11 Doxygen Parsing and Field Emission
- **SRS-213**: MUST implement the following behavior: The parser MUST recognize these Doxygen tags: @brief, @details, @param, @param[in], @param[out], @param[in,out], @return, @retval, @exception, @throws, @warning, @deprecated, @note, @see, @sa, @satisfies, @pre, @post.

### 3.12 Bundled Prompts Update Script
- **SRS-800**: MUST treat every file under `src/usereq/resources/prompts` and `src/usereq/resources/templates` as externally maintained READ-ONLY inputs owned by the upstream GitHub repository `https://github.com/Ogekuri/CLI-Prompts`.
- **SRS-801**: MUST NOT create, modify, overwrite, rename, or delete any file under `src/usereq/resources/prompts` or `src/usereq/resources/templates` except through manual execution of `scripts/prompts-update.sh`.
- **SRS-802**: MUST execute `scripts/prompts-update.sh` only manually and MUST NOT invoke it from any build, CI/CD, release, test, or agentic workflow stage.
- **SRS-375**: `scripts/prompts-update.sh` MUST fully synchronize the upstream `src/prompts` directory of `https://github.com/Ogekuri/CLI-Prompts` into `src/usereq/resources/prompts`, overwriting existing files and removing files absent upstream.
- **SRS-376**: `scripts/prompts-update.sh` MUST resolve the upstream release solely from GitHub `releases/latest` JSON, rejecting non-object, draft, prerelease, missing, non-canonical `vX.Y.Z`, or `master`-unreachable tags with zero fallback to `develop` tags or branch HEAD.
- **SRS-377**: `scripts/prompts-update.sh` MUST print the resolved release version and the stored version before modifications and MUST proceed automatically without any interactive confirmation input.
- **SRS-378**: `scripts/prompts-update.sh` MUST report `unknown` for a missing or empty version marker and MUST write the resolved release version to `src/usereq/resources/prompts-version.txt` only after successful synchronization.
- **SRS-379**: `scripts/prompts-update.sh` MUST clone upstream `master` (not `develop`) into a temporary directory via `.git`, plain URL, then SSH BatchMode fallback, verify tag existence and `master` reachability, and remove temporary directories on every exit.
- **SRS-380**: `scripts/prompts-update.sh` MUST preserve upstream timestamps, abort if any of the three target paths is dirty while preserving unrelated edits, and never modify paths outside those three targets.
- **SRS-496**: `scripts/prompts-update.sh` MUST fully synchronize the upstream `src/templates` directory of `https://github.com/Ogekuri/CLI-Prompts` into `src/usereq/resources/templates`, overwriting existing files and removing files absent upstream.
- **SRS-599**: `scripts/prompts-update.sh` MUST abort without modifications when the resolved release version compares lower than or equal to the stored version, printing an English diagnostic to stderr.
- **SRS-600**: `scripts/prompts-update.sh` MUST compare versions as numeric dot-separated component tuples after stripping one leading `v` prefix and MUST proceed when the stored version is `unknown`.
- **SRS-601**: `scripts/prompts-update.sh` MUST stage only `src/usereq/resources/prompts`, `src/usereq/resources/templates`, and `src/usereq/resources/prompts-version.txt` and create one git commit on the current branch after pre-swap validation and synchronization succeed.
- **SRS-602**: The SRS-601 commit message MUST state that the bundled prompts were updated from the previous version to the new version and MUST include both version numbers.
- **SRS-603**: `scripts/prompts-update.sh` MUST print an English notice and exit with code 0 when a successful synchronization produces no commit content.
- **SRS-604**: `scripts/prompts-update.sh` MUST roll back the three target paths and their index state to exact pre-run content and exit non-zero whenever synchronization or commit creation fails.

### 3.13 Pre-Release Verification Script
- **SRS-471**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST resolve the repository root from its own filesystem location, MUST execute every stage from that root, and MUST NOT depend on the caller working directory.
- **SRS-472**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST accept an optional `--allow-dirty` argument that skips the working-tree cleanliness gate; any other argument MUST produce an English error and exit code 1.
- **SRS-473**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST verify that the `uv` command is executable and MUST print an English error and exit with code 1 when it is absent.
- **SRS-474**: MUST implement the following behavior: Without `--allow-dirty`, `scripts/pre-release-check.sh` MUST print an English error and exit with a non-zero code when `git status --porcelain` output is non-empty.
- **SRS-475**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST run `uv sync --frozen` to synchronize the SRS-055 lockfile environment and MUST exit with a non-zero code when synchronization fails.
- **SRS-476**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST build the sdist and wheel in a script-created temporary directory outside the repository `dist/` directory.
- **SRS-574**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST execute the canonical frozen-lock build command for the SRS-476 temporary build and MUST exit with a non-zero code when the build fails.
- **SRS-477**: After building, `scripts/pre-release-check.sh` MUST verify the SRS-476 temporary build directory via `python -m usereq.archive_check` for exact versioned wheel/sdist inventory and bundled resource byte parity, exiting non-zero on failure.
- **SRS-478**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST execute the project `static-check` command with `--prj-base` set to the repository root and MUST exit with a non-zero code when static analysis fails.
- **SRS-479**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST execute the unit-test suite through `uv run pytest` and MUST exit with a non-zero code when any test fails.
- **SRS-480**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST stop at the first failing stage, MUST print `Pre-release check failed at stage <stage>.` on failure, and MUST print `Pre-release check passed.` only when every stage succeeds.
- **SRS-481**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST NOT modify or delete any git-tracked repository file, and build intermediates MUST remain confined to the `build/`, `src/*.egg-info`, and SRS-476 temporary build directory paths.
- **SRS-482**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST remove the `build/`, `.pytest_cache/`, `src/*.egg-info`, and `src/`- or `tests/`-scoped `__pycache__` directories and the SRS-476 temporary build directory on every termination path.
- **SRS-483**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST skip removing any cleanup target containing git-tracked files and MUST print an English warning identifying it.
- **SRS-484**: MUST implement the following behavior: After termination, `scripts/pre-release-check.sh` MUST leave the repository directory containing only git-tracked files, the uv-managed `.venv` environment, and the pre-existing `dist/` directory content.
- **SRS-556**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST NOT create, read, delete, modify, or verify any entry under the repository `dist/` directory on any execution path.

## 4. Test Requirements

### 4.1 Test and Verification Requirements
- **SRS-231**: MUST implement the following behavior: Every file in `tests/fixtures/` MUST include one file-level Doxygen block with `@file`, `@brief`, and `@details`, and MUST retain at least five construct-level blocks with `@brief`, `@details`, `@param`, and `@return`.
- **SRS-233**: MUST include `tests/fixtures/`-based Doxygen tests selecting one or more supported construct types with `|` separator, validating expected Doxygen fields, and verifying pre- and post-construct comment association.
- **SRS-234**: MUST verify in `tests/test_files_commands.py` that `files-summarize` outputs Doxygen field bullets with original tags from SRS-213 (`@brief` ... `@post`) and never emits converted labels like `Brief:`.
- **SRS-235**: MUST verify in `tests/test_files_commands.py` that `summarize` outputs Doxygen field bullets with original tags from SRS-213 (`@brief` ... `@post`) and never emits converted labels like `Brief:`.
- **SRS-236**: MUST verify command-level `files-find` emits original SRS-213 tags after `> Lines:` and before the code block in SRS-213 order, omitting absent tags and never emitting converted labels.
- **SRS-237**: MUST verify command-level `find` emits original SRS-213 tags after `> Lines:` and before the code block in SRS-213 order, omitting absent tags and never emitting converted labels.
- **SRS-405**: MUST include unit tests in `tests/test_cli.py` verifying that commands requiring `--prj-base` or `--git-base` exit with code 1 when the required argument is absent.
- **SRS-406**: MUST include unit tests in `tests/test_cli.py` verifying that `set-docs-dir`, `set-src-dir`, and `set-tests-dir` persist their keys and missing project defaults in `<prj-base>/.usereq.conf`, keep default-equal values, and preserve unrelated keys.
- **SRS-284**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `--enable PROVIDER` parsing accepts valid provider names and rejects unknown providers with exit code 1.
- **SRS-285**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that multiple `--enable PROVIDER` occurrences enable distinct providers independently.
- **SRS-286**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `--enable` provider names are persisted to `~/.config/cli-usereq/config.json` under the `"providers"` key and restored by the `install` command.
- **SRS-287**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-288**: MUST persist canonical global keys (`providers`, `auto-install`) exclusively in `~/.config/cli-usereq/config.json` and project keys (`docs-dir`, `tests-dir`, `src-dir`, `static-check`) exclusively in `<prj-base>/.usereq.conf`.
- **SRS-293**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `Skills Installed` content wraps with a maximum display width of 50 characters.
- **SRS-294**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that the installation summary table renders exactly the `Provider` and `Skills Installed` columns.
- **SRS-297**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-298**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-374**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that a CLI installation generates representative `req-flowchart` skill artifacts from the packaged `flowchart.md` template.
- **SRS-412**: MUST include unit tests in `tests/test_cli.py` and `tests/test_files_commands.py` verifying that SRS-408 subcommands dispatch correctly with their mandatory base arguments, and that legacy `--`-prefixed forms are rejected by the parser.
- **SRS-663**: MUST include unit tests in `tests/test_cli.py` verifying that every SRS-657 subcommand dispatches per SRS-311..SRS-332 and SRS-398..SRS-401, and that every SRS-658 legacy form is rejected by the parser.
- **SRS-423**: MUST include unit tests in `tests/test_cli.py` verifying `--enable`/`--disable` persistence, `--enable-auto-install`/`--disable-auto-install` persistence, `--disable-static-check` removal, `show`, `install`, `uninstall`, and post-upgrade auto-install.
- **SRS-745**: MUST include unit tests in `tests/test_cli.py` verifying that `--reset-static-check` resets all 22 canonical languages to SRS-424 defaults, persists full project defaults, preserves unrelated keys, requires `--prj-base`, and rejects positional arguments.
- **SRS-438**: MUST include unit tests in `tests/test_release_workflow.py` verifying the `.github/workflows/release-pypi.yml` location, the SRS-433 OIDC publication steps, the SRS-434 master-only publication gating, and the SRS-432 release independence from master reachability.
- **SRS-439**: MUST include unit tests in `tests/test_dependency_manifests.py` verifying the SRS-435 project name, the SRS-436 author, and the SRS-437 repository URLs in `pyproject.toml`.
- **SRS-444**: MUST include unit tests in `tests/test_update_check.py` verifying the SRS-430 PyPI endpoint, the SRS-343/SRS-440/SRS-509/SRS-510 upgrade commands, and the SRS-441/SRS-442 `--ver` output.
- **SRS-459**: MUST include unit tests in `tests/test_release_workflow.py` verifying the SRS-455 Node24 runtime, the SRS-456/SRS-457 action-major floors, and the SRS-458 opt-out override prohibition.
- **SRS-461**: MUST include unit tests in `tests/test_cli.py` verifying that `install` neither accepts `--prj-base` nor performs project-side operations, and that `git-wt-create` requires `--prj-base` and seeds `.venv`/`node_modules`.
- **SRS-487**: MUST include unit tests in `tests/test_cli.py` verifying that the `show` Providers table renders every configurable provider with `CLI`, `Enabled`, and `Skills Path` columns in alphabetical order.
- **SRS-492**: MUST include unit tests in `tests/test_cli.py` verifying the single `Installation Status` table with `Type`, `Name`, `CLI`, `Enabled`, and `Installed` columns reporting only enabled providers with `OK` and `MISSING` rows.
- **SRS-494**: MUST include unit tests in `tests/test_cli.py` verifying that `codex` skills install to `~/.codex/skills` and `copilot` skills install to `~/.copilot/skills`.
- **SRS-499**: MUST include unit tests in `tests/test_cli.py` verifying installed skills contain no residual `%%TEMPLATE_PATH%%` token and rendered template and guideline paths target the packaged resources of the running installation.
- **SRS-503**: MUST include unit tests in `tests/test_cli.py` verifying installed skills contain no residual `%%DOC_PATH%%`/`%%SRC_PATHS%%`/`%%TEST_PATH%%` tokens and render SRS-500..SRS-502 schema default directory values.
- **SRS-506**: MUST render the `%%DOC_PATH%%`, `%%SRC_PATHS%%`, and `%%TEST_PATH%%` substitutions from the SRS-500..SRS-502 values without filesystem resolution.
- **SRS-507**: MUST include unit tests in `tests/test_cli.py` verifying substitution sources exclude or do not resolve symbolic links.
- **SRS-517**: MUST include unit tests in `tests/test_cli.py` verifying that the installation completion report prints guidelines and templates directory paths followed by bare file-name lists without symbolic-link resolution.
- **SRS-543**: MUST include unit tests in `tests/test_config_cli.py` verifying exact renderer output for single child, root siblings, nested siblings, detail-bearing leaves, branch details, empty collections, and requested subtrees.
- **SRS-544**: MUST include unit tests in `tests/test_config_cli.py` verifying tree topology invariants, section path badges, and rectangular table alignment.
- **SRS-545**: MUST include unit tests in `tests/test_config_cli.py` verifying `--get`, `--set`, `--unset`, `--print`, `--info`, and `--print-raw` behavior, exit codes, stdout/stderr separation, and no mutation on rejection.
- **SRS-557**: MUST include unit tests in `tests/test_dependency_manifests.py` verifying the SRS-552, SRS-553, SRS-554, and SRS-555 `.gitignore` rules for `dist/`.
- **SRS-558**: MUST include unit tests in `tests/test_pre_release_check.py` verifying SRS-556 `dist/` independence and SRS-476/SRS-482 temporary build directory lifecycle.
- **SRS-738**: MUST include unit tests in `tests/test_pre_release_check.py` verifying that the `pre-flight-static-check` stage executes before the build stages and that the pipeline fails at that stage when `cli-usereq` is absent from `PATH`.
- **SRS-735**: MUST include unit tests in `tests/test_cli.py` verifying that audit-table `Static-Check` cells exceeding 120 display characters wrap onto aligned continuation lines and that every physical table line respects the 120-character width limit.
- **SRS-565**: MUST include unit tests in `tests/test_build_script.py` verifying SRS-548 dist/ cleanup, SRS-566 git availability, SRS-567 and SRS-569 intermediate removal, SRS-568 git-tracked preservation warnings, and SRS-570 summary and exit-code semantics.
- **SRS-573**: MUST include unit tests in `tests/test_release_workflow.py` verifying SRS-572 pre-built `dist/` consumption, conditional stdlib `archive_check.py` parity gating before attestation/release/publish, and absence of `uv`, build, test, and `prompts-update.sh` stages.
- **SRS-583**: MUST include unit tests in `tests/test_files_commands.py` verifying that `summarize` prints the neutral SRS-582 payload without `<system_directive>`, `[CONTEXT_UPDATE]`, or `[AGENT_INSTRUCTIONS]` wrappers and exits 0 when no supported source file exists.
- **SRS-711**: MUST include unit tests in `tests/test_files_commands.py` verifying that `references` atomically writes captured `summarize` output to contained `REFERENCES.md`, preserves prior content on failure, and prints `success` with exit code 0 on success.
- **SRS-712**: MUST include unit tests in `tests/test_files_commands.py` verifying neutral SRS-582 output in `references`, unreadable-file fail-closed errors without corrupting `REFERENCES.md`, symlink/containment rejection, and SRS-395 missing `--prj-base` handling.
- **SRS-598**: MUST include unit tests in `tests/test_config_cli.py` verifying that `--write-config` adds only missing canonical defaults, preserves stored values, bootstraps an absent configuration file, rejects multi-command combinations, and reports failures on stderr with exit code 1.
- **SRS-612**: MUST include unit tests verifying that `compress` and `files-compress` output prefixes match the original source line numbers of extracted functions.
- **SRS-613**: MUST include unit tests verifying that `files-find` and `find` output line numbers match original source positions and construct code equals the as-is source lines including comments.
- **SRS-630**: MUST include unit tests in `tests/test_cli.py` verifying that `audit` executes without `--prj-base`, renders the audit-table columns and language grouping, renders per-entry complete `cmd`-with-`params` commands in `Static-Check` cells, and resolves `Installed` cells for `Command` entries.
- **SRS-677**: MUST include unit tests in `tests/test_cli.py` verifying that `audit` renders the SRS-675 default rows and resolves `pyright` and `ruff` installation through `PATH`.
- **SRS-644**: MUST include unit tests in `tests/test_cli.py` verifying that the `Installed` cell resolves `yes` through the SRS-643 `--prj-base` local-bin fallback and `no` when neither `PATH` nor the local bin resolves.
- **SRS-639**: MUST include unit tests verifying every CLI-generated table renders the rounded corner borders of SRS-636 and the double-line header separator of SRS-637.
- **SRS-747**: MUST include unit tests in `tests/test_cli.py` verifying that the packaged guidelines directory contains `Google_Rust_Style_Guide.md` as a non-hidden regular file enumerated by the `%%GUIDELINES_FILES%%` substitution.
- **SRS-765**: MUST include unit tests in `tests/test_cli.py` verifying that installed skills carry the prompt `version` entry verbatim and `compatibility.cli-usereq` equal to the running version, with no residual `%%CLIUSEREQVERSION%%` token.
- **SRS-766**: MUST include unit tests in `tests/test_cli.py` verifying that `check` prints `(none)` with exit code 0 when every skill is present and conforming.
- **SRS-767**: MUST include unit tests in `tests/test_cli.py` verifying `check` reports `MISSING`, `VERSION MISMATCH`, `MISSING TEMPLATE`, and `CONTENT MISMATCH` rows, exit code 1 on anomalies, and exit code 4 without enabled providers.

## 5. Static Code Analysis Requirements

### 5.1 Static Analysis Feature Overview
- **SRS-240**: MUST implement the following behavior: The `test-static-check` subcommand MUST accept an optional list of `[FILES]...` arguments following the checker name and optional checker-specific options. Each element of `[FILES]` MAY be: a path to a directory (direct children only), a glob pattern (e.g., `path/**/*.py`) with full `**` recursive expansion support, or a specific file path. No custom `--recursive` flag is defined; recursive traversal is expressed via `**` glob syntax.
- **SRS-668**: MUST accept only `command <cmd>` as the `test-static-check` checker form; any other checker token MUST print an English error and exit with code 1.
- **SRS-241**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-242**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-243**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-669**: MUST implement `StaticCheckBase` as an abstract base declaring `is_available`, `_check_file`, and `_directory_command` as abstract methods overridden by `StaticCheckCommand`.
- **SRS-244**: MUST implement the following behavior: The implementation MUST provide a `StaticCheckCommand` class, the only static-check module, derived from `StaticCheckBase` that requires `command <cmd>`, invokes external tools as `<cmd> [params...] <filename>` with `cmd` availability resolved by the SRS-427 pre-flight; when `fail_only` mode is inactive, MUST emit `# Static-Check(Command[<cmd>]): <filename> [OPTIONS]`, emit pass/fail output, and append exactly one trailing blank line after each per-file block; when `fail_only` mode is active, a passing file MUST produce no output and a failing file MUST emit header, `Result: FAIL\nEvidence:\n<output>`, and one trailing blank line.
- **SRS-245**: MUST implement the following behavior: All static-check classes MUST resolve `[FILES]` input using glob expansion (with `**` recursive support always enabled) for patterns, and direct-children-only traversal for bare directory entries, collecting only regular files. If the resolved file list is empty, the command MUST print a warning to stderr and exit with code 0.

### 5.2 Static Analysis Test Requirements
- **SRS-247**: MUST include `tests/test_static_check.py` unit tests for `StaticCheckCommand` availability check and OK/FAIL branches with mocked subprocess and `fail_only` mode suppressing all output on pass.
- **SRS-670**: MUST include `tests/test_static_check.py` unit tests for glob pattern resolution including `**` recursive expansion, direct-children-only directory resolution, and empty-file-list warning behavior.

### 5.3 Static Analysis Configuration Requirements
- **SRS-248**: MUST support repeatable `--enable-static-check SPEC` (`LANG=MODULE[,CMD[,PARAM...]]`) merging onto effective defaults, setting target language `"enabled"` to `"enable"`, appending new entries, and persisting the complete project configuration.
- **SRS-249**: MUST implement the following behavior: `--enable-static-check` MUST accept language names case-insensitively; the 22 valid canonical language names are: Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, Verilog, SystemVerilog; any unknown language name MUST produce a `ReqError` with exit code 1.
- **SRS-250**: MUST accept `Command` as the only module name (case-insensitive) after `=`; the second comma-separated token is the mandatory `cmd` binary; unknown module names MUST produce a `ReqError` with exit code 1.
- **SRS-671**: MUST resolve Command `cmd` parsed from command-line SPECs to an executable program (`shutil.which`) or fail with `ReqError` exit code 1 before persisting configuration.
- **SRS-672**: MUST store tokens after `cmd` as the `params` JSON array; commas inside single-quoted or double-quoted tokens MUST NOT split parameters; surrounding quotes MUST be stripped before persistence.
- **SRS-251**: MUST implement the following behavior: When `--enable-static-check` is specified multiple times, entries MUST be preserved in insertion order per canonical language; an entry structurally identical (`module`, `cmd`, and `params` fields all equal) to an already-accumulated entry for the same canonical language MUST be silently discarded.
- **SRS-301**: MUST load effective `static-check` entries (defaults merged with stored overrides) during `--enable-static-check` and deduplicate each new entry by exact `(canonical language, module, cmd, params)` tuple before appending.
- **SRS-252**: MUST implement the following behavior: When `--enable-static-check` is used during installation or update, the `<prj-base>/.usereq.conf` key `"static-check"` MUST be a JSON object keyed by canonical language name, and each language value MUST satisfy the SRS-781 object schema; every checker object carries required `"module"` and optional `"cmd"`/`"params"`/`"scan-by-dir"`/`"scan-by-crate"`/`"scan-by-config"`/`"config-scan-args"`/`"config-fallback-args"` fields.
- **SRS-781**: MUST require each `static-check` language value to be a JSON object accepting optional `"enabled"` (`"enable"`/`"disable"`) and optional `"checkers"` array (possibly empty), rejecting non-objects and legacy arrays with `ReqError` exit code 1.
- **SRS-791**: MUST resolve an omitted `"checkers"` field in a stored `static-check` language object from the language's packaged default and derive an omitted `"enabled"` as `"enable"` if non-empty else `"disable"`.
- **SRS-782**: MUST reject any static-check checker object containing the legacy keys `config-file`, `config-args`, or `file-args` with an explicit English schema-validation error and exit code 1; no backward compatibility is provided.
- **SRS-783**: MUST skip every `"enabled": "disable"` language's checkers silently, without error and without execution, in `static-check` and `files-static-check` dispatch.
- **SRS-784**: MUST resolve omitted `scan-by-dir`, `scan-by-crate`, and `scan-by-config` flags to `true` for capable commands (SRS-584, SRS-785, SRS-649) and `false` otherwise, preserving explicit persisted booleans.
- **SRS-785**: MUST resolve effective `scan-by-crate` mode when lowercased basename `cmd` is `cargo` or `dotnet` and `"scan-by-crate"` is omitted or `true`, dispatching once per run from `--prj-base` with token `scan-by-crate`.
- **SRS-792**: MUST filter captured `scan-by-crate` stdout and stderr lines referencing any excluded fixture root by absolute or project-relative slash-normalized path before rendering evidence.
- **SRS-786**: MUST define the `tsc` config-scan contract (`configFile`: `tsconfig.json`, default `config-scan-args`: SRS-732, default `config-fallback-args`: SRS-733), applying contract defaults when entry fields are omitted.
- **SRS-793**: MUST resolve the `scan-by-config` target file as the token following `-p`/`--project` in effective `config-scan-args` when present, falling back to the command contract's `configFile`.
- **SRS-584**: MUST resolve directory-scan capability from the lowercased basename of `Command` `cmd`, treating `cppcheck`, `ruff`, `eslint`, and `gosec` as capable and all other commands as incapable.
- **SRS-585**: MUST support optional boolean `"scan-by-dir"` per static-check checker entry, defaulting an absent or non-boolean value to `true` for SRS-584-capable commands and `false` otherwise.
- **SRS-586**: MUST reject `"scan-by-dir": true` on an SRS-584-incapable entry with an English error and no configuration mutation.
- **SRS-736**: MUST implement the following behavior: `scripts/pre-release-check.sh` MUST execute a `pre-flight-static-check` stage in its initial stage sequence before the dependency-sync and build stages, running `cli-usereq static-check --prj-base <PROJECT BASE> >/dev/null` with `<PROJECT BASE>` set to the repository root.
- **SRS-737**: MUST implement the following behavior: The `pre-flight-static-check` stage MUST resolve `cli-usereq` exclusively from the user system `PATH`, MUST NOT invoke the repository project CLI, and MUST fail the stage when `cli-usereq` is absent from `PATH` or static analysis reports a failure.
- **SRS-728**: MUST distribute the SRS-424 default static-check configuration as the JSON file `static-check-default-config.json` under `src/usereq/resources/`, shipped as package data per SRS-272 and SRS-274.
- **SRS-729**: MUST load `static-check-default-config.json` at application bootstrap as the sole source of the SRS-424 default static-check configuration; source code MUST NOT declare any default static-check entry table.
- **SRS-730**: MUST fail the bootstrap with an English error when `static-check-default-config.json` is missing, unreadable, not a JSON object with a canonical `"languages"` array and `"checkers"` object, when `"languages"` deviates from the SRS-249 canonical language names, when a `"checkers"` key falls outside the SRS-249 canonical names, or when a `"checkers"` language value is not a non-empty array of checker objects.

### 5.4 Static Analysis Execution Commands
- **SRS-253**: MUST support `files-static-check FILE [FILE ...]` as a subcommand per SRS-408 requiring `--prj-base`; for each FILE it MUST resolve the absolute path, detect the language, load the language array from `"static-check"`, and execute all configured entries sequentially with the SRS-673 command-report mode active and a dispatch context containing the mandatory `--prj-base` value.
- **SRS-254**: MUST implement the following behavior: When `<prj-base>/.usereq.conf` is absent, `files-static-check` MUST apply the SRS-424 default static-check configuration silently and continue with SRS-255 exit-code semantics.
- **SRS-255**: MUST implement the following behavior: The `files-static-check` command exit code MUST be 0 when all checked files pass (or no files are checked), and 1 when at least one file fails static analysis.
- **SRS-256**: MUST support `static-check` as a project-scan subcommand per SRS-408 requiring `--prj-base`, with file selection from `git ls-files` under configured `src-dir` values and the `tests-dir` value plus SRS-131/SRS-180 filtering; all checks MUST execute with the SRS-673 command-report mode active and dispatch context containing `--prj-base`.
- **SRS-257**: MUST implement the following behavior: The `static-check` command exit code MUST be 0 when all checked files pass (or no files are checked), and 1 when at least one file fails static analysis.
- **SRS-336**: MUST implement the following behavior: The `static-check` command MUST load the `tests-dir` value from `<prj-base>/.usereq.conf`, applying the SRS-361 default when the key is absent, and append it to the `src-dir` list for file selection; an invalid `tests-dir` value MUST skip test directory inclusion without error.
- **SRS-424**: MUST seed effective `static-check` configuration from the packaged defaults (SRS-425, SRS-426, SRS-618..SRS-620, SRS-631, SRS-714..SRS-727, SRS-831, SRS-832) and merge stored per-language overrides from `<prj-base>/.usereq.conf` on top.
- **SRS-425**: MUST default language `C` to Command `cppcheck --error-exitcode=1 --enable=warning,style,performance,portability --std=c11 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]' --template-location='{file}:{line}:{column}: note: {info}'`, Command `clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0 --fail-on-incomplete-format`, Command `clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false`, and Command `flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet --dataonly --omittime`.
- **SRS-426**: MUST default language `JavaScript` to Command `node --check` plus Command `eslint --format stylish --no-color`.
- **SRS-427**: MUST pre-flight every static checker before execution: each `Command` entry MUST resolve `cmd` through `shutil.which` on the user `PATH` with the SRS-643 project-local fallback using the dispatch project-base context.
- **SRS-428**: MUST skip a configured static-check entry whose SRS-427 pre-flight probe fails before dispatch-mode selection, contributing no stdout block or failure and continuing with remaining entries.
- **SRS-795**: MUST emit `  Warning: skipping unavailable static checker '<cmd>' for language '<language>'.` to stderr at most once per unavailable checker per `static-check` or `files-static-check` run.
- **SRS-587**: MUST dispatch every `"scan-by-dir"`-false `static-check` entry per selected file under the SRS-256 selection semantics.
- **SRS-588**: MUST dispatch every available `scan-by-dir`-effective SRS-584 entry as one recursive multi-root invocation over all qualifying configured roots (`src-dir` plus `tests-dir`) containing selected source files.
- **SRS-646**: MUST dispatch every `"scan-by-dir"`-true `static-check` entry exclusively through SRS-588 recursive root invocations and MUST NOT dispatch it per selected file.
- **SRS-647**: MUST execute the SRS-256 algorithmic file selection before static-check dispatch and MUST use it only for the SRS-614 emptiness decision, SRS-588 target selection, per-file entry dispatch, directory-scan entry collection, and config-file-scan entry collection.
- **SRS-589**: MUST execute every SRS-588 directory invocation with subprocess working directory `--prj-base`, passing qualifying roots as consecutive targets and aggregating results under SRS-257 exit-code semantics.
- **SRS-590**: MUST exclude existing `tests/fixtures` and `<tests-dir>/fixtures` roots using project-relative paths via `-i <root>` (`cppcheck`), `--exclude <root>` (`ruff`), `--ignore-pattern <root>/**` (`eslint`), and `-exclude-dir <root>` (`gosec`).
- **SRS-702**: MUST treat all SRS-584 directory-scan-capable commands (`cppcheck`, `eslint`, `gosec`, `ruff`) as multi-path capable for SRS-588 invocations.
- **SRS-703**: MUST pass every qualifying scan root in configured root order as consecutive command arguments in one SRS-588 recursive invocation.
- **SRS-591**: MUST ignore `"scan-by-dir"` in `files-static-check` and dispatch every configured entry per explicit input file, except SRS-785 crate entries dispatched exactly once per run and SRS-649 config-file-scan-capable entries dispatched as one SRS-653 batched per-file fallback invocation carrying effective `"config-fallback-args"`.
- **SRS-592**: MUST render directory-scan blocks with the SRS-244 header and result format, using the directory path in place of the filename.
- **SRS-632**: MUST dispatch static-check entries with effective SRS-785 scan-by-crate mode as crate-level `<cmd> [params...]` invocations that append no input target and execute with the subprocess working directory set to the project base.
- **SRS-633**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-634**: MUST build Command `cargo` static-check invocations without fixture-exclusion flags; fixture exclusion relies on SRS-792 evidence filtering and cargo manifest discovery.
- **SRS-713**: MUST execute a `Command` entry through `/bin/sh -c` whenever any composed argv token contains a shell control operator (`|`, `&`, `;`, `<`, `>`), quote character (`'`, `"`), or whitespace.
- **SRS-739**: MUST execute a `Command` entry whose tokens contain no shell control operator, quote character, or whitespace directly as argv without shell interpretation.
- **SRS-748**: MUST render SRS-713 shell command lines by emitting quote-bearing and whitespace-free tokens verbatim, wrapping other whitespace-bearing tokens in double quotes, and joining with single spaces.
- **SRS-749**: MUST pass quote-bearing tokens verbatim to `/bin/sh -c` without quote-delimiter stripping so the shell preserves native quoting semantics.
- **SRS-648**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-649**: MUST resolve effective `scan-by-config` capability when lowercased basename `cmd` has a config-scan contract (`tsc`) and `"scan-by-config"` is omitted or `true`.
- **SRS-650**: MUST dispatch each available SRS-649 entry whose SRS-793 target file exists under `<prj-base>` once as `<cmd> [params...] <effective config-scan-args>` with working directory `--prj-base`.
- **SRS-651**: When a config-file dispatch executes for an entry, static-check MUST NOT dispatch that entry per selected file or per scanned root in the same run.
- **SRS-652**: MUST render every SRS-650 config-file result block with the SRS-793-discovered `<prj-base>/<config-file>` path in place of the filename.
- **SRS-653**: MUST fall back for an available SRS-649 entry with a missing SRS-793 target file to one batched per-file invocation over every selected language file.
- **SRS-794**: MUST emit `  Warning: static-check config file '<config-file>' not found for checker '<cmd>' in language '<language>'; falling back to per-file scan.` to stderr once per SRS-653 fallback after confirming executable availability.
- **SRS-654**: MUST compose each SRS-653 fallback as `<cmd> [params...] <effective config-fallback-args> <files...>` from `--prj-base`, stripping `--ignoreConfig` for basename-normalized `tsc` in both per-file and fallback invocations.
- **SRS-655**: MUST resolve the `static-check` dispatch priority per configured entry as: SRS-650 config-file scan first, then the SRS-785 crate scan, then the SRS-588 directory scan, then the SRS-587 per-file scan.
- **SRS-796**: MUST execute and emit `static-check` command blocks in order: per-file checks, then `scan-by-dir`, then `scan-by-crate`, then `scan-by-config`, then `scan-by-config` batched fallbacks.
- **SRS-614**: When the unfiltered project has zero supported source or test files, `static-check` MUST print the neutral plain-text empty-project status payload to stdout and MUST exit with code 0.
- **SRS-615**: The SRS-614 payload MUST emit `[STATUS]: SUCCESS`, `[STATIC_CHECK_RESULT]: NO_SOURCE_CODE_DETECTED`, and `No supported source files were detected in the configured project directories.` as plain text with no source-file mapping output.
- **SRS-616**: The SRS-614 payload MUST NOT emit `<system_directive>`, `</system_directive>`, `[CONTEXT_UPDATE]`, or `[AGENT_INSTRUCTIONS]` override wrappers or prompt-injection directives.
- **SRS-617**: When `--lang` filters a non-empty project selection to zero files, `static-check` MUST emit a neutral filter-empty status line without `NO_SOURCE_CODE_DETECTED` and MUST exit with code 0.
- **SRS-618**: MUST default language `C++` to Command `cppcheck --error-exitcode=1 --enable=warning,style,performance,portability --std=c++20 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]' --template-location='{file}:{line}:{column}: note: {info}'`, Command `clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0 --fail-on-incomplete-format`, Command `clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false`, and Command `flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet --dataonly --omittime`.
- **SRS-619**: MUST default language `TypeScript` to Command `eslint --format stylish --no-color` plus Command `tsc --noEmit --pretty false`.
- **SRS-732**: MUST default the packaged TypeScript `tsc` static-check entry to `"scan-by-config": true` and `"config-scan-args": ["-p", "tsconfig.json"]`.
- **SRS-733**: MUST default the packaged TypeScript `tsc` static-check entry `"config-fallback-args"` to `["--ignoreConfig", "--types", "node", "--module", "nodenext", "--moduleResolution", "nodenext", "--target", "es2022", "--skipLibCheck"]`.
- **SRS-620**: MUST default language `Python` to Command `pyright --outputjson`, Command `ruff check --output-format concise --no-fix`, and Command `bandit -q -r -f custom --msg-template '{abspath}:{line}:{col}: {severity} [{test_id}] (confidence={confidence}) {msg}'` in that order.
- **SRS-631**: MUST default language `Rust` to Command `cargo clippy --quiet --color never --message-format=short -- -D warnings` and Command `cargo geiger --locked --quiet --output-format GitHubMarkdown --color never 2>&1 | awk '1; tolower($0) ~ /error/ && tolower($0) !~ /^error: found [0-9]+ warnings?$/ {e=1} END {exit e}'`.
- **SRS-714**: MUST default language `C#` to the single crate-level Command `dotnet build --no-restore --nologo --verbosity quiet --tl:off -p:RunAnalyzers=true -p:GenerateFullPaths=true -clp:NoSummary` dispatched per SRS-632 without a target argument.
- **SRS-715**: MUST default language `Java` to Command `pmd check --format text --no-progress --rulesets rulesets/java/quickstart.xml --dir` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-716**: MUST default language `Go` to Command `staticcheck -f text` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-717**: MUST default language `Ruby` to Command `rubocop --format simple --no-color` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-718**: MUST default language `PHP` to Command `phpstan analyse --level=5 --error-format=raw --no-progress --no-ansi` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-719**: MUST default language `Swift` to Command `swiftlint lint --quiet --reporter xcode` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-720**: MUST default language `Kotlin` to Command `detekt --input` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-721**: MUST default language `Scala` to Command `scala-cli compile --server=false -O -deprecation -O -unchecked -O -color -O never` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-722**: MUST default language `Lua` to Command `luacheck --formatter plain --no-color --codes --no-cache` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-723**: MUST default language `Shell` to Command `shellcheck --format=gcc --color=never` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-724**: MUST default language `Perl` to Command `perlcritic --verbose '%f:%l:%c: severity=%s [%p] %m\n'` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-725**: MUST default language `Haskell` to Command `hlint --no-summary` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-726**: MUST default language `Zig` to Command `zig ast-check` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-727**: MUST default language `Elixir` to Command `mix credo suggest --strict --format flycheck` completed by the SRS-244 per-file `<filename>` argument.
- **SRS-673**: MUST render every executed `static-check` and `files-static-check` checker invocation header as the markdown comment `# Static-Check(Command[<cmd>] (<scan-type>)): <executed argv joined by single spaces>`.
- **SRS-699**: MUST render `<scan-type>` as exactly `scan-by-config` for every SRS-650 config-file dispatch, `scan-by-dir` for every SRS-588 directory dispatch, `scan-by-crate` for every SRS-785 crate dispatch, and `scan-by-file` for every SRS-587 per-file and SRS-653 batched fallback dispatch.
- **SRS-688**: MUST print `Result: OK` on checker exit code 0 and `Result: ERROR` otherwise immediately after the SRS-689 closing fence, or directly after the SRS-673 header when the captured output is empty.
- **SRS-689**: MUST emit, when the captured checker stdout+stderr is non-empty, a ``` fence line immediately after the SRS-673 header, the captured output lines, and a closing ``` fence line, on pass and on fail.
- **SRS-700**: MUST NOT emit SRS-689 fences when the captured checker stdout+stderr is empty; the SRS-688 `Result` line then immediately follows the SRS-673 header.
- **SRS-701**: MUST emit exactly one blank line after each SRS-688 `Result` line as the final line of every command-report block, on pass and on fail.
- **SRS-674**: MUST exit `static-check` and `files-static-check` with code 0 when no configured checker is available or no source file is selected, and with code 1 when at least one executed checker fails.
### 5.5 Static Analysis Dispatch Implementation Requirements
- **SRS-258**: MUST implement the following behavior: The implementation MUST provide a `STATIC_CHECK_LANG_CANONICAL` dict in `src/usereq/static_check.py` mapping lowercase language identifiers (including common aliases: `cpp` for C++, `csharp` for C#, `js` for JavaScript, `ts` for TypeScript, `sh` for Shell, `vlog` for Verilog, `sv`/`system-verilog`/`system_verilog` for SystemVerilog) to canonical language names from SRS-249.
- **SRS-259**: MUST implement the following behavior: The implementation MUST provide a `STATIC_CHECK_EXT_TO_LANG` dict in `src/usereq/static_check.py` mapping file extensions to canonical language names, using the same 22-language extension set as SRS-131.
- **SRS-260**: MUST implement the following behavior: The implementation MUST provide a `parse_enable_static_check(spec: str) -> tuple[str, dict]` function in `src/usereq/static_check.py` that: splits on the first `=`, validates the language (case-insensitive) and module (case-insensitive), tokenizes the right side as a comma-separated list to extract MODULE, optional `cmd` (for Command), and `params`, treats commas inside single-quoted or double-quoted tokens as literal characters, strips surrounding single or double quotes from each token, and returns `(canonical_lang, config_dict)`.
- **SRS-261**: MUST implement the following behavior: The implementation MUST provide a `dispatch_static_check_for_file(filepath: str, lang_config: dict, *, fail_only: bool = False, project_base: Optional[Path] = None, report_commands: bool = False) -> int` function in `src/usereq/static_check.py` that: reads `module`, `cmd`, and `params` from `lang_config`; instantiates `StaticCheckCommand` passing `fail_only`, `project_base`, and `report_commands`; and calls `run()` on a single-element file list.

### 5.6 Static Analysis Configuration and Dispatch Test Requirements
- **SRS-262**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_static_check.py` for parser/dispatcher behavior plus multi-entry language arrays, including repeated `Command` entries for one language and sequential execution checks for `files-static-check` and `static-check`.
- **SRS-337**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_static_check.py` verifying that `--static-check` includes files from both `src-dir` and `tests-dir` directories in its file selection.
- **SRS-338**: MUST NOT declare `ruff` or `pyright` in `pyproject.toml` `[project].dependencies`; static-analysis tools MUST be resolved from the user `PATH` and MUST NOT be distributed with the package.
- **SRS-339**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-341**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-340**: MUST include unit tests in `tests/test_dependency_manifests.py` verifying that `ruff` and `pyright` are absent from `pyproject.toml` `[project].dependencies` and present in `[dependency-groups].dev`.
- **SRS-676**: MUST include unit tests in `tests/test_static_check.py` verifying the SRS-673 command-report blocks for per-file, directory, crate, and config-file dispatch, the SRS-674 exit codes, and the SRS-668 rejection of removed `test-static-check` checker tokens.
- **SRS-740**: MUST include unit tests in `tests/test_static_check.py` verifying that SRS-713 shell operators, quotes, or whitespace select `/bin/sh -c` with SRS-748 quoting and pipeline exit-code semantics.
- **SRS-750**: MUST include unit tests in `tests/test_static_check.py` verifying that SRS-739 plain argv executes directly without shell and SRS-749 passes quote-bearing tokens verbatim to `/bin/sh -c`.
- **SRS-429**: MUST include unit tests in `tests/test_static_check.py` verifying SRS-424 sparse default merging and SRS-427/SRS-428/SRS-795 unavailable-checker skip diagnostics and continuation behavior.
- **SRS-731**: MUST include unit tests in `tests/test_static_check_default_config.py` verifying that the packaged `static-check-default-config.json` exists, that the bootstrap-loaded SRS-424 default map equals the file payload `"checkers"` section, that every SRS-730 invalid-file condition raises an English bootstrap error, and that the `tsc` default entry matches the SRS-732/SRS-733 declaration.
- **SRS-635**: MUST include unit tests in `tests/test_static_check.py` verifying Command `cargo` crate-level dispatch, project-base working directory, SRS-792 fixture evidence filtering, capability defaults, and SRS-631 Rust defaults.
- **SRS-645**: MUST include unit tests in `tests/test_static_check.py` verifying that per-file and directory `Command` dispatch resolve availability through the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback and execute the resolved binary path.
- **SRS-656**: MUST include unit tests in `tests/test_static_check.py` verifying SRS-649/SRS-786 contract defaults, SRS-793 file discovery, SRS-650/SRS-652 config dispatch, SRS-651 exclusivity, SRS-653/SRS-794 availability-gated fallback warning, and SRS-654 `--ignoreConfig` stripping.
- **SRS-797**: MUST include unit tests in `tests/test_config_cli.py`, `tests/test_cli.py`, and `tests/test_static_check.py` verifying `.usereq.conf` schema behavior (explicit-write persistence, read-only in-memory defaults, empty `checkers: []`, `gosec`, omitted `scan-by-*` defaults, crate fixture filtering, and shell quoting).
- **SRS-690**: MUST include `tests/test_static_check_activation.py` integration tests executing unmocked `static-check` and `files-static-check` dispatches against a fixture project providing source files for all 22 canonical languages (SRS-249).
- **SRS-691**: MUST build the activation fixture project as a git repository holding one source file per canonical language under both a configured `src-dir` root and the configured `tests-dir` root.
- **SRS-692**: MUST configure the activation fixture with Command entries covering all 22 canonical languages, including every SRS-424 default entry for C, C++, JavaScript, TypeScript, Python, Rust, Verilog, and SystemVerilog.
- **SRS-693**: MUST gate every external-command activation test on a pre-flight `audit` execution reporting `Installed` cell `yes` for every configured entry.
- **SRS-694**: MUST verify via SRS-673 headers that `static-check` dispatches config-file entries once per run, multi-path-capable `scan-by-dir` entries once per run per SRS-703, and per-file entries once per selected file.
- **SRS-704**: MUST verify via SRS-673 headers that SRS-785 crate entries dispatch once per run and SRS-588 `scan-by-dir` entries dispatch once across qualifying roots per SRS-703.
- **SRS-695**: MUST verify complete multi-entry external-command coverage: every configured entry of every configured language appears in the executed SRS-673 headers of both `static-check` and `files-static-check` runs.
- **SRS-696**: MUST verify via SRS-673 headers that `files-static-check` dispatches every configured entry of each input file's language exactly once per file, including SRS-785 crate entries and SRS-653 batched fallbacks once per run per SRS-591.
- **SRS-697**: MUST verify SRS-674 exit-code consistency: the dispatched command exits 1 exactly when at least one emitted block reports `Result: ERROR`, and 0 otherwise.
- **SRS-698**: MUST fail any gated activation test with an English diagnostic naming every not-installed configured checker when a pre-flight audit `Installed` cell is `no`; installing the missing checkers is the only recovery.

### 5.7 Static Analysis Installation Audit
- **SRS-621**: MUST implement the following behavior: The CLI MUST accept `audit` as a bare subcommand executable without `--prj-base`; its absence MUST NOT trigger the SRS-395 missing-argument error.
- **SRS-622**: MUST implement the following behavior: The `audit` subcommand MUST accept optional `--prj-base`; when provided, it MUST be validated per SRS-395 existence semantics and supplied as the project-base context of the audit; `--prj-base` MUST NOT be mandatory.
- **SRS-623**: MUST implement the following behavior: The `audit` subcommand MUST load static-check entries from the `"static-check"` key of `<prj-base>/.usereq.conf` when `--prj-base` is supplied, resolving the SRS-424 default configuration when `--prj-base` or the key is absent.
- **SRS-675**: MUST render one audit row per SRS-424 default `Command` entry when the `"static-check"` key is absent, including `pyright --outputjson` and `ruff check --output-format concise --no-fix` under `Python`.
- **SRS-624**: MUST verify every configured `Command` static-check entry, resolving each entry installation per SRS-643 through `shutil.which` on the user `PATH` with the optional project-local bin fallback.
- **SRS-625**: MUST implement the following behavior: `audit` MUST print exactly one audit table with columns `Language`, `Static-Check`, and `Installed`, one row per configured `Command` static-check entry, without inter-row separator lines between content rows.
- **SRS-626**: MUST implement the following behavior: Audit-table rows MUST be grouped by canonical language in ascending alphabetical order and MUST preserve persisted entry insertion order within each language.
- **SRS-627**: MUST implement the following behavior: The `Static-Check` cell MUST render the `cmd` token of the audited `Command` entry followed by every `params` element in stored order, each separated by one space.
- **SRS-640**: MUST implement the following behavior: The audit-table `Installed` cell MUST render `yes` when the entry `cmd` resolves per SRS-643 and `no` otherwise.
- **SRS-643**: MUST implement the following behavior: When `--prj-base` is provided, entry installation resolution MUST probe `<prj-base>/node_modules/.bin/<cmd>` as an executable regular file when `shutil.which(cmd)` resolves nothing.
- **SRS-628**: MUST implement the following behavior: `audit` MUST exit with code 0 after printing the audit table; individual unavailable checkers MUST NOT change the exit code.
- **SRS-734**: MUST implement the following behavior: The audit table `Static-Check` column MUST use a maximum display width of 120 characters and MUST wrap overflowing command lines onto subsequent table lines.

## 6. Git Integration and Worktree Management Requirements

### 6.1 Runtime Path Resolution
- **SRS-391**: MUST execute every git-integration operation with the mandatory `--git-base` directory as working directory and MUST NOT derive git context from the current working directory.
- **SRS-392**: MUST accept `--prj-base PATH` as the sole project base and strictly contain configured roots, enumerated files, and canonical targets, rejecting absolute paths, `..` traversal, sibling-prefix escapes, and external or write-target symlinks.
- **SRS-393**: MUST accept `--git-base PATH` as the sole command-line source of the git repository base used for git operations.
- **SRS-394**: MUST NOT persist `--prj-base` or `--git-base` in `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.conf` and MUST NOT load them from either file.
- **SRS-395**: MUST print an English error to stderr and exit with code 1 when a required `--prj-base` or `--git-base` is absent, and exit with code 2 when `--prj-base` is missing or not a directory.
- **SRS-396**: MUST require `--prj-base` for `summarize`, `references`, `compress`, `tokens`, `find`, `static-check`, `files-static-check`, `docs-check`, `set-docs-dir`, `set-src-dir`, and `set-tests-dir`; SRS-392 containment MUST exclude read-only installed resources (`guidelines_dir`, `templates_dir`, `~/.config`) and explicit `files-*` inputs.
- **SRS-397**: MUST require `--git-base` for `git-check`, `git-wt-name`, `git-wt-create`, and `git-wt-delete`.
- **SRS-310**: MUST implement the following behavior: When `<prj-base>/.usereq.conf` is loaded, ALL key-value parameters stored in that file MUST be loaded and available to CLI command functions.

### 6.2 Git Check Command
- **SRS-311**: MUST support `git-check` as a bare subcommand that requires the mandatory `--git-base` argument.
- **SRS-312**: MUST implement the following behavior: The `git-check` command MUST execute `git rev-parse --is-inside-work-tree && ! git status --porcelain | grep -q . && { git symbolic-ref -q HEAD || git rev-parse --verify HEAD ; }` in the runtime-resolved git repository root, MUST print no output on success, and on non-zero exit MUST print `ERROR: Git status unclear!\n` to stdout and exit with non-zero code.

### 6.3 Docs Check Command
- **SRS-313**: MUST support `docs-check` as a bare subcommand that requires the mandatory `--prj-base` argument.
- **SRS-314**: MUST construct `DOC_PATH` as the `--prj-base` directory joined with the `docs-dir` value from `<prj-base>/.usereq.conf` and verify existence of `REQUIREMENTS.md`, `WORKFLOW.md`, and `REFERENCES.md` in sequential order.
- **SRS-315**: MUST implement the following behavior: If `DOC_PATH/REQUIREMENTS.md` does not exist, `docs-check` MUST print `ERROR: File <DOC_PATH>/REQUIREMENTS.md does not exist, generate it with the /req-write prompt!\n` to stdout and exit with non-zero code.
- **SRS-316**: MUST implement the following behavior: If `DOC_PATH/WORKFLOW.md` does not exist, `docs-check` MUST print `ERROR: File <DOC_PATH>/WORKFLOW.md does not exist, generate it with the /req-workflow prompt!\n` to stdout and exit with non-zero code.
- **SRS-317**: MUST implement the following behavior: If `DOC_PATH/REFERENCES.md` does not exist, `docs-check` MUST print `ERROR: File <DOC_PATH>/REFERENCES.md does not exist, generate it with the /req-references prompt!\n` to stdout and exit with non-zero code.

### 6.4 Git Worktree Name Command
- **SRS-318**: MUST support `git-wt-name` as a bare subcommand that requires the mandatory `--git-base` argument.
- **SRS-319**: `git-wt-name` MUST print `useReq-<PROJECT_NAME>-<ORIGINAL_BRANCH>-<YYYYMMDDHHmmss>-<6HEX>` using the git root basename, path-sanitized branch, and collision-probed 6-hex suffix unique across local branches, sibling paths, and git worktrees.

### 6.5 Git Worktree Create Command
- **SRS-320**: MUST support `git-wt-create WT_NAME [--json]` requiring mandatory `--git-base`, `--prj-base`, and `WT_NAME`, and MUST reject `--prj-base` outside resolved `--git-base` before creating any worktree.
- **SRS-321**: `git-wt-create` MUST validate `WT_NAME` rejecting empty, `.`, `..`, internal `..`, leading `-`, trailing `.`, and cross-platform invalid path characters, printing `ERROR: Invalid worktree/branch name: <WT_NAME>.\n` and exiting non-zero on failure.
- **SRS-322**: `git-wt-create` MUST verify `refs/heads/<WT_NAME>`, target path, and worktree entry are absent before `git worktree add "<parent-path>/<WT_NAME>" -b <WT_NAME>`, emitting `schema_version` 1 JSON on `--json` without changing text mode.
- **SRS-331**: `git-wt-create` MUST NOT change cwd; on failure, rollback MUST remove only objects created by that invocation, MUST NOT delete the branch if worktree removal fails, and MUST exit non-zero.
- **SRS-335**: MUST copy contained `--prj-base/.venv` into the created worktree at the same relative path when the source exists and destination is absent, skipping without error when absent without any fallback outside `--git-base`.
- **SRS-664**: MUST copy contained `--prj-base/node_modules` into the created worktree at the same relative path when the source exists and destination is absent, skipping without error when absent without any fallback outside `--git-base`.
- **SRS-460**: MUST document in the `git-wt-create` inline help that `--prj-base` is mandatory and supplies the `.venv` and `node_modules` sources copied into the created worktree.

### 6.6 Git Worktree Delete Command
- **SRS-326**: MUST support `git-wt-delete WT_NAME` requiring mandatory `--git-base` and `WT_NAME`, and MUST validate `WT_NAME` with the same path/ref safety rules as SRS-321 before any git worktree or branch inspection.
- **SRS-327**: `git-wt-delete` MUST match only exact branch `refs/heads/<WT_NAME>` and exact path `"<main-parent>/<WT_NAME>"` parsed from porcelain worktree records, refuse deleting main worktree, require matching checked-out branch, and fail closed on git errors.
- **SRS-328**: `git-wt-delete` MUST force-remove only the exact validated target worktree and exact branch via git commands even with uncommitted changes, and MUST NOT execute `git branch -D` if `git worktree remove` fails.
- **SRS-332**: `git-wt-delete` MUST NOT execute direct filesystem deletions of worktree paths, relying exclusively on `git worktree remove` and `git branch -D` after verifying branch existence via `git show-ref` without swallowing errors.

### 6.7 Git Repository Path Commands
- **SRS-333**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-334**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-347**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.

### 6.8 Git Integration Test Requirements
- **SRS-329**: MUST include unit tests in `tests/test_cli.py` verifying that git-integration commands execute git operations with `--git-base` as working directory.
- **SRS-330**: MUST include unit tests in `tests/test_cli.py` verifying the `git-check`, `docs-check`, `git-wt-name`, `git-wt-create` (including mandatory `--prj-base` validation and `.venv`/`node_modules` copy behavior), and `git-wt-delete` commands behave per their respective requirements.
- **SRS-665**: MUST include unit tests in `tests/test_cli.py` verifying that `git-wt-create` copies `--prj-base/node_modules` into the created worktree, skips the copy when the source is absent, and never uses `--git-base/node_modules` as source.

## 7. Deterministic SRS Engineering Tools

### 7.1 Dynamic Context & Project Bootstrap
- **SRS-803**: MUST provide a read-only `context --prj-base PRJ_BASE [--git-base GIT_BASE] [--json]` subcommand resolving SRS-392-contained project roots, git root, languages, installed guidelines, and docs presence while rejecting escaping roots or invalid `.usereq.conf` payloads.
- **SRS-804**: MUST provide `init --prj-base PRJ_BASE [--docs-dir D] [--src-dir S...] [--tests-dir T] [--force] [--json]` validating SRS-392 containment, creating `.usereq.conf` when absent, respecting existing `docs-dir` without `--force`, and seeding `REQUIREMENTS.md`.

### 7.2 SRS Linting, Traceability, Diff/Impact, and Renumbering
- **SRS-805**: MUST provide `srs-lint --prj-base PRJ_BASE [--max-words N] [--json]` validating H1 title, unique IDs, RFC 2119, banned `shall`, bullet/table placeholders, `{{TODO}}`, zero-active-requirement errors (keeping `[UNIMPLEMENTED]` active), xrefs, word count, order, and empty sections.
- **SRS-806**: MUST provide `trace --prj-base PRJ_BASE [--summary] [--include-file PATH]... [--json]` mapping `REQUIREMENTS.md` IDs to `@satisfies` across `src-dir`, `tests-dir`, and contained `--include-file` files, reporting coverage, dangling, tombstoned, and included-file results.
- **SRS-807**: MUST provide `srs-diff --prj-base PRJ_BASE [--base REF] [--include-file PATH]... [--json]` and `impact --prj-base PRJ_BASE REQ_ID... [--include-file PATH]... [--json]` detecting bullet and attached-table edits and mapping impacted source, test, and included-file symbols.
- **SRS-808**: MUST provide `srs-renumber --prj-base PRJ_BASE [--apply] [--update-code] [--include-file PATH]... [--preserve-prefixes | --no-preserve-prefixes] [--json]` performing swap-safe renumbering across SRS, source, test, and included files with transactional byte/mode rollback on failure.

### 7.3 Installer, Static-Check, and Analysis Enhancements
- **SRS-809**: MUST prefer frontmatter `description` over `usage`, support mapping and string `compatibility`, render clean tokens without nested backticks or double slashes, and prune only obsolete managed skills on `install`.
- **SRS-810**: MUST support `uninstall --all` to remove only cli-usereq-managed `req-*` skill directories across all supported providers, including disabled ones, while preserving user-owned skills.
- **SRS-811**: MUST prevent top-level `--upgrade`, `--uninstall`, and `--ver`/`--version` flags from hijacking subcommand positional arguments, and MUST skip startup update checks when `USEREQ_NO_UPDATE_CHECK=1` is set.
- **SRS-812**: MUST escape trailing filesystem target paths with `shlex.quote` whenever `static-check` executes shell-mode configured commands, anchor per-file checkers to `--prj-base`, normalize fixture-only crate failures to exit 0, and support `--changed`, `--since REF`, and `--lang LANG` filters.
- **SRS-813**: MUST support `--detail full|compact`, `--trace-index`, parent-attached Markdown SRS tables with xref extraction, AST-accurate Python spans/signatures in `SourceAnalyzer`, AST-safe Python compression, and delimiter-clean Doxygen extraction.
- **SRS-814**: MUST resolve main worktree via parsed porcelain records without swallowing errors in `git-wt-delete`, preserve non-dangling symlinks in `git-wt-create`, handle detached HEAD in `git-wt-name`, use direct `git` in `git-check`, and enforce SRS-181 enumeration.

### 7.4 Structured Static-Check, Workflow State, and Catalog Verification
- **SRS-815**: `static-check --json` and `files-static-check --json` MUST emit one `schema_version` `1` JSON payload (`command`, `status`, `prj_base`, `filters`, `candidate_file_count`, `selected_file_count`, `executed_checker_count`, `languages`, `reasons`, `raw_exit_code`, `effective_exit_code`) on stdout without changing text mode.
- **SRS-816**: In `--json` mode, `static-check` and `files-static-check` MUST emit `status` `INCOMPLETE` with exit code `2` whenever selected files run zero checkers for any language, distinguishing `NO_SOURCE_CODE_DETECTED`, `EMPTY_SELECTION`, `INCOMPLETE`, `FAIL`, and `PASS`.
- **SRS-817**: `workflow-state --prj-base PRJ_BASE [--json]` MUST run read-only using NUL-delimited Git porcelain and HEAD probes, reporting `schema_version` `1`, `prj_base`, `git_base`, `rel_prj_path`, `branch`, `head_commit`, `is_clean`, `content_hash`, and sorted project-relative `staged`, `unstaged`, `untracked`, `deleted`, `renamed`.
- **SRS-818**: `workflow-state` MUST compute `content_hash` as deterministic length/NUL-framed SHA-256 over sorted project-relative paths and working-tree bytes of all non-ignored contained files under `--prj-base`, including Markdown docs and dirty edits.
- **SRS-819**: `context --json` MUST include `cli_version`, normalized `prompts_version` from bundled `prompts-version.txt` (fallback `"unknown"`), and `workflow_protocols` (`["1"]`) without mutating disk or bundled resources.
- **SRS-820**: Offline zero-write `catalog-check --source DIR [--tag TAG] [--json]` (no `--prj-base`) MUST validate 17 canonical prompts and 5 templates as non-symlink files, valid YAML frontmatter, uniform version matching `--tag`, single trailing `%%ARGS%%`, and canonical tokens.
- **SRS-821**: `catalog-check` MUST dry-render every prompt in memory across all supported providers, verify `name` `req-<stem>`, zero `%%...%%`, and preserved `$ARGUMENTS`/`{{...}}`, and emit `schema_version` `1` JSON with sorted SHA-256 `manifest`, `ok`, `errors`, and `warnings` (exit `0`/`1`).

### 7.5 Hardened Skill Installer, Prompts Importer, and Distribution Archive Verification
- **SRS-822**: `install` and `uninstall` MUST track managed skills per provider in sibling `installed-skills.json` using atomic temp-fsync-replace writes, refusing symlink destinations and never mutating `config.json` or `.usereq.conf`.
- **SRS-823**: Skill pruning and `uninstall` MUST treat a directory as managed only when recorded in `installed-skills.json` or matching a canonical 17-skill regular non-symlink `SKILL.md` with matching `name` and `cli-usereq` compatibility.
- **SRS-824**: `install` MUST validate and render every discovered prompt in memory before touching disk, aborting with zero files written on any render, template, symlink, or unmanaged-directory collision failure.
- **SRS-825**: `check` MUST apply precedence `MISSING`, `VERSION MISMATCH`, `MISSING TEMPLATE` (verifying prompt-referenced templates as regular non-symlink files), then `CONTENT MISMATCH` (comparing installed `SKILL.md` SHA-256 against rendered expected bytes).
- **SRS-826**: `scripts/prompts-update.sh` MUST route `log()` messages to `stderr` and run `catalog-check --source <clone>/src --tag <tag> --json` before modifying any repository target path.
- **SRS-827**: `scripts/prompts-update.sh` MUST back up all three target paths in its temporary directory until commit succeeds and restore exact files, absences, and index state on any failure via `EXIT` trap.
- **SRS-828**: `src/usereq/archive_check.py` MUST use Python standard library only without relative imports, execute via both `python3 -m usereq.archive_check` and bare `python3 src/usereq/archive_check.py`, and export shared canonical prompt and template file lists.
- **SRS-829**: `archive_check` MUST accept `--dist-dir DIR --source-root ROOT [--version VER] [--json]`, enforce exactly one matching wheel and sdist, and verify exact inventory and SHA-256 parity for all 17 prompts, 5 templates, and `prompts-version.txt`.
- **SRS-830**: MUST include unit tests covering hardened skill installation/manifest/unmanaged preservation, isolated synthetic `prompts-update.sh` validation and rollback, and `archive_check` parity and wiring across `pre-release-check.sh`, `build.sh`, and `release-pypi.yml`.

### 7.6 Verilog and SystemVerilog Language Support
- **SRS-831**: MUST default language `Verilog` (`.v`, `.vh`) to Command `verilator --lint-only -Wall` and Command `verible-verilog-lint --rules_config_search` in `static-check-default-config.json`.
- **SRS-832**: MUST default language `SystemVerilog` (`.sv`, `.svh`, `.sva`) to Command `verilator --lint-only -Wall --sv` and Command `verible-verilog-lint --rules_config_search`, bringing packaged default checkers to 35 across 22 languages.
- **SRS-833**: `source_analyzer` MUST lex Verilog and SystemVerilog with `string_delimiters=("\"",)` so apostrophes in numeric literals and casts never obscure comments or `@satisfies`, preserving the 18 canonical `DOXYGEN_TAGS` in `doxygen_parser.py`.
- **SRS-834**: `source_analyzer` MUST recognize HDL keyword-delimited blocks (`endmodule`, `endinterface`, `endpackage`, `endclass`, `endfunction`, `endtask`, `endgenerate`, `end`), and `find_constructs.py` MUST expose `verilog` and `systemverilog` tags.
- **SRS-835**: MUST package `src/usereq/resources/guidelines/Google_Verilog_Style_Guide.md` (derived from lowRISC Verilog Coding Style Guide, Apache-2.0) and map both `verilog` and `systemverilog` keys to it in `context --json`.
- **SRS-836**: MUST include unit tests covering 22 languages, 35 default checkers, `Google_Verilog_Style_Guide.md` packaging/mapping, HDL block parsing, literal-apostrophe Doxygen/`@satisfies`/compression handling, and `find_constructs` HDL fixtures.
