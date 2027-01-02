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
- Functional domains: user-level CLI resource generation, first-party bundled prompt, protocol and template catalog maintenance (`src/usereq/resources/prompts/` with 18 prompts, `src/usereq/resources/templates/` with 4 authoring templates and `src/usereq/resources/protocols/` with one execution protocol, maintained directly inside `CLI-useReq` without external update dependencies), user-global and project-local configuration persistence, GAlias-compatible release management and versioning (`ver`, `chver`, `release`), source analysis, token counting, compression, construct extraction, Doxygen field extraction, and git worktree management.
- Out-of-scope for this SRS rewrite: source-code modification.

### 1.3 Components and Dependencies
- Runtime: Python 3.11+.
- Core libraries: `argparse`, `pathlib`, `json`, `re`, `os`, `shutil`, `subprocess`, `urllib`.
- Tokenization: `tiktoken` (`cl100k_base` default).
- Workflow automation: `.github/workflows/release-pypi.yml`.

### 1.4 Project Structure (evidence tree)
```text
.
├── usereq/docs/
│   ├── REQUIREMENTS.md
│   ├── REFERENCES.md
│   └── WORKFLOW.md
├── .github/workflows/
│   └── release-pypi.yml
├── scripts/
│   ├── build.sh
│   ├── cli-usereq.sh
│   ├── pre-release-check.sh
│   └── test-install.sh
├── src/usereq/
│   ├── __init__.py
│   ├── __main__.py
│   ├── archive_check.py
│   ├── catalog_check.py
│   ├── cli.py
│   ├── source_analyzer.py
│   ├── generate_markdown.py
│   ├── compress.py
│   ├── compress_files.py
│   ├── find_constructs.py
│   ├── doxygen_parser.py
│   ├── srs_tools.py
│   ├── token_counter.py
│   └── resources/
│       ├── guidelines/
│       ├── prompts/
│       ├── protocols/
│       ├── templates/
│       ├── prompts-version.txt
│       └── static-check-default-config.json
└── tests/
    ├── fixtures/
    └── test_*.py
```

### 1.5 User Interface and Behavioral Overview
- Implemented UI is CLI-only; no GUI behavior is implemented.
- Output channels: stdout for normal payloads and stderr for warnings/errors/verbose status.
- Configuration persistence: user-global file `~/.config/cli-usereq/config.json` (`providers`, `auto-install`) and project-local file `<prj-base>/.usereq.conf` (`static-check` only; directories are hardcoded to `usereq/docs`, `tests`, and `src`), resolving missing defaults strictly in memory on read and persisting complete defaults only on explicit write.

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
- **SRS-359**: MUST hardcode the project documentation directory `DOCS_DIR` to `usereq/docs` and MUST NOT allow configuring it via `.usereq.conf` or CLI.
- **SRS-360**: MUST resolve `GUIDELINES_DIR` as the packaged `resources/guidelines` directory of the running installation, which MUST NOT be configurable.
- **SRS-361**: MUST hardcode the project unit-test directory `TESTS_DIR` to `tests` and MUST NOT allow configuring it via `.usereq.conf` or CLI.
- **SRS-362**: MUST hardcode the sole project source directory `SRC_DIR` to `src` and MUST NOT support multi-folder source lists or configuration via `.usereq.conf` or CLI.
- **SRS-363**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-387**: MUST create missing parent directories on first write of `~/.config/cli-usereq/config.json` and of `<prj-base>/.usereq.conf`.
- **SRS-388**: MUST load `static-check` exclusively from `<prj-base>/.usereq.conf` and MUST NOT load it from `~/.config/cli-usereq/config.json`.
- **SRS-398**: MUST treat `set-docs-dir` as a removed legacy behavior and keep it unsupported because documentation directory is hardcoded to `usereq/docs`.
- **SRS-399**: MUST treat `set-src-dir` as a removed legacy behavior and keep it unsupported because source directory is hardcoded to `src`.
- **SRS-400**: MUST treat `set-tests-dir` as a removed legacy behavior and keep it unsupported because tests directory is hardcoded to `tests`.
- **SRS-401**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-768**: MUST resolve `<prj-base>/.usereq.conf` from validated `--prj-base` and, on explicit configuration writes, create or update it with all canonical project parameters instead of deleting it when values equal defaults.
- **SRS-787**: MUST terminate every serialized JSON configuration file written to `~/.config/cli-usereq/config.json` or `<prj-base>/.usereq.conf` with a trailing newline character (`\n`).
- **SRS-769**: MUST persist only the 7 canonical project keys (`static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, `pre_release_check`) in `<prj-base>/.usereq.conf`, never in `~/.config/cli-usereq/config.json`.
- **SRS-770**: MUST persist all 7 canonical project keys and all 22 `static-check` languages on explicit project config writes (excluding SRS-804 minimal `init`), preserving unknown third-party keys without omitting default-equal values.
- **SRS-788**: MUST reject any `<prj-base>/.usereq.conf` or CLI request containing removed keys `docs-dir`, `tests-dir`, or `src-dir` fail-closed with an explicit error referencing hardcoded `usereq/docs`, `tests`, and `src`.
- **SRS-789**: MUST preserve unknown third-party top-level keys stored in `<prj-base>/.usereq.conf` across read-modify-write mutations unless explicitly removed, while rejecting removed keys `docs-dir`, `tests-dir`, and `src-dir` (SRS-788).
- **SRS-790**: MUST raise `ReqError` with exit code 11 when `<prj-base>/.usereq.conf` contains invalid JSON or a non-object root payload during static-check configuration loading.
- **SRS-771**: MUST resolve absent `static-check` languages of `<prj-base>/.usereq.conf`, including an absent file, strictly in memory to SRS-424 defaults without mutating disk.
- **SRS-798**: MUST resolve missing hardcoded defaults strictly in memory for `~/.config/cli-usereq/config.json` and `<prj-base>/.usereq.conf` during all read-only commands and read-side config loading, NEVER creating or rewriting either configuration file.
- **SRS-799**: MUST reject invalid JSON or non-object root payloads in `<prj-base>/.usereq.conf` and `~/.config/cli-usereq/config.json` with an error, and MUST NOT create or mutate either file on read or validation failure.
- **SRS-772**: MUST require `--prj-base` for every write of project-scoped keys (`static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, `pre_release_check`), applying SRS-395 when absent.
- **SRS-678**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-679**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-680**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-681**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-682**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-683**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-684**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-685**: MUST include unit tests in `tests/test_cli.py` verifying that the user-global configuration file resolves to `~/.config/cli-usereq/config.json`.
- **SRS-686**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-780**: MUST include unit tests in `tests/test_cli.py`, `tests/test_config_cli.py`, and `tests/test_release.py` verifying SRS-770 persistence, SRS-788 removed-key rejection, SRS-798/SRS-799 read-only resolution, SRS-772 mandatory `--prj-base`, and SRS-776 scope routing.
- **SRS-687**: MUST document in `README.md` the `~/.config/cli-usereq/config.json` and `<prj-base>/.usereq.conf` (`static-check` only) split, hardcoded `usereq/docs`/`tests`/`src`, in-memory read defaults, and no-argument `--reset-static-check`.
- **SRS-407**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-408**: MUST implement the following behavior: The CLI MUST accept exactly these eleven analysis subcommand tokens without the `--` prefix: `files-tokens`, `files-summarize`, `files-compress`, `files-find`, `tokens`, `summarize`, `compress`, `find`, `files-static-check`, `static-check`, `references`.
- **SRS-409**: MUST NOT parse the legacy `--`-prefixed forms of the SRS-408 subcommands (`--files-tokens`, `--files-summarize`, `--files-compress`, `--files-find`, `--tokens`, `--summarize`, `--compress`, `--find`, `--files-static-check`, `--static-check`, `--references`).
- **SRS-410**: MUST NOT require `--git-base` for any SRS-408 subcommand; `--prj-base` MUST be mandatory exactly for the SRS-408 subcommands listed in SRS-396, and its absence MUST trigger the SRS-395 error behavior.
- **SRS-411**: MUST implement the following behavior: The CLI help output MUST document every SRS-408 subcommand together with exactly the mandatory base arguments required by SRS-396 and SRS-397.
- **SRS-657**: MUST implement `test-static-check [ARG...]`, `git-check`, `docs-check`, `git-wt-name`, `git-wt-create WT_NAME`, and `git-wt-delete WT_NAME` exclusively as bare subcommand tokens without the `--` prefix.
- **SRS-658**: MUST NOT parse removed `set-docs-dir`, `set-src-dir`, or `set-tests-dir` subcommands or legacy `--`-prefixed forms (`--set-docs-dir`, `--set-src-dir`, `--set-tests-dir`, `--test-static-check`, `--git-check`, `--docs-check`, `--git-wt-name`, `--git-wt-create`, `--git-wt-delete`).
- **SRS-659**: MUST accept `--prj-base` and `--git-base` both before and after each SRS-657 subcommand token while preserving the SRS-396 and SRS-397 mandatory-base behavior of each command.
- **SRS-660**: MUST document every SRS-657 subcommand with its positional arguments and mandatory base arguments in the CLI help output, without listing any SRS-658 removed or legacy form.
- **SRS-661**: MUST reference the bare `test-static-check` name, without the legacy `--` prefix, in every user-facing static-analysis diagnostic and help string.
- **SRS-662**: MUST reference the SRS-657 bare subcommand forms, without any SRS-658 removed or legacy form, in `README.md` and in every packaged prompt resource under `src/usereq/resources/prompts`.
- **SRS-413**: MUST remove all persisted entries of `PROVIDER` from `"providers"` on `--disable PROVIDER`, persisting `"providers": []` when emptied and leaving stored values unchanged for absent entries.
- **SRS-414**: MUST operate `--disable-static-check` on effective merged `static-check` configuration: bare `LANG` MUST persist `{"enabled": "disable", "checkers": []}`, and `LANG=SPEC` MUST remove matching tuples, disabling the language when emptied.
- **SRS-415**: MUST require `--prj-base` for `--enable-static-check`, `--disable-static-check`, and `--reset-static-check`, updating `"static-check"` in `<prj-base>/.usereq.conf`, persisting missing project defaults, and preserving pre-existing unrelated keys without installing artifacts.
- **SRS-741**: MUST accept `--reset-static-check` as a no-argument flag requiring `--prj-base` and MUST NOT accept language positional arguments.
- **SRS-742**: MUST replace the entire `"static-check"` section in `<prj-base>/.usereq.conf` with the packaged SRS-424 default map (`"enabled": "enable"` and default `"checkers"`) for all 22 canonical languages when `--reset-static-check` executes.
- **SRS-743**: MUST preserve pre-existing unknown third-party keys in `<prj-base>/.usereq.conf` when `--reset-static-check` executes, while rejecting removed keys `docs-dir`, `tests-dir`, and `src-dir` (SRS-788).
- **SRS-744**: MUST create or atomically update `<prj-base>/.usereq.conf` with the complete reset `"static-check"` map and all canonical project keys terminated by `\n` when `--reset-static-check` executes.
- **SRS-416**: MUST print active configuration tables in `show` covering hardcoded `docs-dir`, `tests-dir`, `src-dir`, `auto-install`, enabled providers, and enabled static-check entries.
- **SRS-773**: MUST accept optional `--prj-base` in `show`, resolving `static-check` from `<prj-base>/.usereq.conf` when supplied and from schema defaults otherwise, while displaying hardcoded `usereq/docs`, `tests`, and `src`.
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
- **SRS-448**: MUST NOT create project directories, validate project-path containment, or persist project directory values during `install`.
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
- **SRS-521**: MUST define one canonical `Configuration` schema containing `providers`, `static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, `pre_release_check`, and `auto-install` driving parsing, validation, defaults, display, and help.
- **SRS-774**: MUST annotate every canonical top-level schema parameter with one storage scope: `global` for `providers` and `auto-install`; `project` for `static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, and `pre_release_check`.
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
- **SRS-095**: MUST generate each enabled provider’s `SKILL.md` with provider-resolved YAML, the prompt body and the complete shared protocol exactly once inside `## Role Invariants & Policies` before `## Steps`.
- **SRS-368**: MUST set `SKILL.md` YAML `name` to `req-<prompt_name>` and `description` to the YAML-escaped output of `extract_skill_description(prompt_frontmatter)`.
- **SRS-389**: MUST NOT emit `model`, `tools`, or `allowed-tools` fields in generated skill artifacts.
- **SRS-402**: MUST render the `%%GUIDELINES_PATH%%` substitution as the home-relative `~/`-prefixed GUIDELINES_DIR path ending with `/`.
- **SRS-403**: MUST render the `%%GUIDELINES_FILES%%` substitution as a comma-separated list of home-relative `~/`-prefixed guideline file paths.
- **SRS-498**: MUST substitute `%%TEMPLATE_PATH%%` with the lexical home-relative packaged `resources/templates` path without a trailing slash so joining a filename yields one separator.
- **SRS-500**: MUST treat `%%DOC_PATH%%` substitution as a removed legacy behavior and keep it unsupported without substituting `%%DOC_PATH%%` tokens.
- **SRS-501**: MUST treat `%%SRC_PATHS%%` substitution as a removed legacy behavior and keep it unsupported without substituting `%%SRC_PATHS%%` tokens.
- **SRS-502**: MUST treat `%%TEST_PATH%%` substitution as a removed legacy behavior and keep it unsupported without substituting `%%TEST_PATH%%` tokens.
- **SRS-504**: MUST enumerate the `%%GUIDELINES_FILES%%` substitution without following symbolic links, excluding symbolic-link directory entries.
- **SRS-505**: MUST render the `%%GUIDELINES_PATH%%` and `%%TEMPLATE_PATH%%` substitutions as lexical packaged directory paths without resolving symbolic links.
- **SRS-404**: MUST NOT copy, create, update, or delete guideline files in project or user directories.
- **SRS-371**: MUST implement the following behavior: When `src/usereq/resources/prompts/flowchart.md` exists, provider resource generation MUST emit `req-flowchart` skill artifacts for every enabled provider.

- **SRS-353**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.

- **SRS-354**: MUST write provider `pi` skill artifacts as `req-<prompt_name>/SKILL.md` files under `~/.pi/agent/skills`.

- **SRS-366**: MUST configure `scripts/test-install.sh` to pass `--enable pi` during configuration and invoke the `install` subcommand without `--prj-base` or removed `set-*-dir` commands.

- **SRS-367**: MUST configure `scripts/test-install.sh` to isolate `HOME` to a disposable directory and remove user-level provider skills directories including `~/.pi/agent/skills` inside it before clean installation.

- **SRS-263**: MUST implement the following behavior: The CLI MUST treat files under `src/usereq/resources/prompts` as read-only package inputs and MUST NOT create, modify, overwrite, rename, or delete files in that directory.
- **SRS-467**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-468**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-469**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-470**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-486**: MUST install provider `openclaw` skills to `~/.openclaw/workspace/skills`.
- **SRS-493**: MUST install provider `copilot` skills to `~/.copilot/skills`.
- **SRS-751**: MUST treat `%%CLIUSEREQVERSION%%` substitution as a removed legacy behavior and keep it unsupported without substituting `%%CLIUSEREQVERSION%%` tokens.
- **SRS-752**: MUST copy the prompt front matter top-level `version` entry line verbatim into the generated `SKILL.md` front matter immediately after the `description` entry.
- **SRS-753**: MUST copy the prompt front matter top-level `compatibility` entry block verbatim into the generated `SKILL.md` front matter immediately after the `version` entry.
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
- **SRS-572**: The release workflow MUST consume release assets exclusively from tagged commit `dist/`, verify archive parity via stdlib-only `src/usereq/archive_check.py` when artifacts exist, and MUST NOT run `uv`, build, or pytest.

### 3.5.1 Package Distribution and Resource Inclusion
- **SRS-272**: The `[tool.setuptools.package-data]` section MUST enumerate only `resources/guidelines/*`, `resources/prompts/*`, `resources/protocols/*`, `resources/templates/*`, `resources/prompts-version.txt`, and `resources/static-check-default-config.json`.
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
- **SRS-131**: MUST implement the following behavior: The `usereq.source_analyzer` module MUST support 23 programming languages: C (`.c`), C++ (`.cpp`), C# (`.cs`), Elixir (`.ex`), Go (`.go`), Haskell (`.hs`), Java (`.java`), JavaScript (`.js`, `.mjs`), Kotlin (`.kt`), Lua (`.lua`), Perl (`.pl`), PHP (`.php`), Python (`.py`), Ruby (`.rb`), Rust (`.rs`), Scala (`.scala`), Shell (`.sh`), Swift (`.swift`), SystemVerilog (`.sv`, `.svh`, `.sva`), TypeScript (`.ts`), Verilog (`.v`, `.vh`), VHDL (`.vhd`, `.vhdl`), and Zig (`.zig`).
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
- **SRS-177**: MUST select candidate files in `summarize` from `git ls-files` output under hardcoded `src` (SRS-362), then keep only supported extensions from SRS-131.
- **SRS-179**: MUST select candidate files in `compress` from `git ls-files` output under hardcoded `src` (SRS-362), then keep only supported extensions from SRS-131.
- **SRS-180**: MUST implement the following behavior: For `summarize`, `compress`, `find`, and `static-check`, `EXCLUDED_DIRS` MUST contain only directory names that are not already excluded by `.gitignore`.
- **SRS-181**: Source-file enumeration MUST use `git ls-files` inside Git repositories, fail with a scan error on `git ls-files` errors, and fall back to filtered filesystem walking only outside Git repositories or when `git` is unavailable.
- **SRS-581**: When `summarize` selects zero supported source files, it MUST print the canonical neutral plain-text empty-references status payload to stdout and MUST exit with code 0.
- **SRS-582**: The SRS-581 payload MUST emit `[STATUS]: NO_SOURCE_CODE_DETECTED`, `[FILE_CONTENT]: EMPTY_REFERENCES`, and `No supported source files were detected in the configured project directories.`, and MUST NOT emit `<system_directive>`, `[CONTEXT_UPDATE]`, or `[AGENT_INSTRUCTIONS]` wrappers.
- **SRS-609**: MUST emit `files-find` and `find` construct code blocks by copying matched source lines as-is, preserving comments, docstrings, and whitespace without comment stripping.
- **SRS-705**: MUST support `references` as a bare analysis subcommand that requires `--prj-base`, runs the fail-closed `summarize` pipeline to completion, and captures its stdout before modifying disk state.
- **SRS-706**: MUST atomically replace SRS-392-contained `REFERENCES.md` in hardcoded `usereq/docs` (SRS-359) via a temporary file in that directory and `os.replace` only after complete generation, rejecting symlink or directory targets.
- **SRS-707**: MUST print exactly `success` to stdout and exit with code 0 only after atomic replacement of `REFERENCES.md` succeeds.
- **SRS-708**: MUST apply SRS-581 zero-selection semantics in `references`: atomically write the neutral SRS-582 payload to `REFERENCES.md` and print `success` with exit code 0.
- **SRS-709**: MUST fail closed on unreadable or failing source files in `generate_markdown`, `summarize`, and `references`, preserve any existing `REFERENCES.md`, print a stderr diagnostic, and exit non-zero without printing `success`.
- **SRS-710**: MUST reference the `references` subcommand in `README.md` and in the packaged `references.md` prompt resource as a command that overwrites `REFERENCES.md` itself without stdout redirection.

### 3.11 Doxygen Parsing and Field Emission
- **SRS-213**: MUST implement the following behavior: The parser MUST recognize these Doxygen tags: @brief, @details, @param, @param[in], @param[out], @param[in,out], @return, @retval, @exception, @throws, @warning, @deprecated, @note, @see, @sa, @satisfies, @pre, @post.

### 3.12 Bundled Prompts Update Script
- **SRS-800**: [REMOVED] Superseded by first-party maintenance of bundled prompts and templates in `CLI-useReq`.
- **SRS-801**: [REMOVED] Superseded by first-party maintenance of bundled prompts and templates in `CLI-useReq`.
- **SRS-802**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-375**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-376**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-377**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-378**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-379**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-380**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-496**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-599**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-600**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-601**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-602**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-603**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-604**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.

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
- **SRS-406**: MUST include unit tests in `tests/test_cli.py` verifying that `set-docs-dir`, `set-src-dir`, and `set-tests-dir` are rejected and `.usereq.conf` containing `docs-dir`, `tests-dir`, or `src-dir` fails closed.
- **SRS-284**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `--enable PROVIDER` parsing accepts valid provider names and rejects unknown providers with exit code 1.
- **SRS-285**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that multiple `--enable PROVIDER` occurrences enable distinct providers independently.
- **SRS-286**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `--enable` provider names are persisted to `~/.config/cli-usereq/config.json` under the `"providers"` key and restored by the `install` command.
- **SRS-287**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-288**: MUST persist canonical global keys (`providers`, `auto-install`) exclusively in `~/.config/cli-usereq/config.json` and canonical project key (`static-check`) exclusively in `<prj-base>/.usereq.conf`.
- **SRS-293**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that `Skills Installed` content wraps with a maximum display width of 50 characters.
- **SRS-294**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that the installation summary table renders exactly the `Provider` and `Skills Installed` columns.
- **SRS-297**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-298**: MUST treat this requirement as a removed legacy behavior and keep it unsupported.
- **SRS-374**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_cli.py` verifying that a CLI installation generates representative `req-flowchart` skill artifacts from the packaged `flowchart.md` template.
- **SRS-412**: MUST include unit tests in `tests/test_cli.py` and `tests/test_files_commands.py` verifying that SRS-408 subcommands dispatch correctly with their mandatory base arguments, and that legacy `--`-prefixed forms are rejected by the parser.
- **SRS-663**: MUST include unit tests in `tests/test_cli.py` verifying that every SRS-657 subcommand dispatches per SRS-311..SRS-332 and that removed `set-*-dir` and SRS-658 legacy forms are rejected by the parser.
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
- **SRS-503**: MUST include unit tests in `tests/test_cli.py` verifying `%%DOC_PATH%%`, `%%SRC_PATHS%%`, and `%%TEST_PATH%%` are excluded from substitution and left unsubstituted while packaged skills contain no residual tokens.
- **SRS-506**: MUST treat hardcoded `%%DOC_PATH%%`, `%%SRC_PATHS%%`, and `%%TEST_PATH%%` substitution plus install-time `DOC_PATH`/`SRC_PATHS`/`TEST_PATH` logging as a removed legacy behavior and keep it unsupported.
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
- **SRS-573**: MUST include unit tests in `tests/test_release_workflow.py` verifying SRS-572 pre-built `dist/` consumption, conditional stdlib `archive_check.py` parity gating before attestation/release/publish, and absence of `uv`, build, and test stages.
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
- **SRS-765**: MUST include unit tests in `tests/test_cli.py` verifying installed skills copy `version` and literal `compatibility` (`cli-usereq <running_version>`) verbatim without residual or substituted `%%CLIUSEREQVERSION%%` tokens.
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
- **SRS-249**: MUST implement the following behavior: `--enable-static-check` MUST accept language names case-insensitively; the 23 valid canonical language names are: Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, Verilog, SystemVerilog, VHDL; any unknown language name MUST produce a `ReqError` with exit code 1.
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
- **SRS-256**: MUST support `static-check` as a project-scan subcommand per SRS-408 requiring `--prj-base`, selecting files from `git ls-files` under hardcoded `src` and `tests` plus SRS-131/SRS-180 filtering with SRS-673 command-report mode.
- **SRS-257**: MUST implement the following behavior: The `static-check` command exit code MUST be 0 when all checked files pass (or no files are checked), and 1 when at least one file fails static analysis.
- **SRS-336**: MUST always append hardcoded `tests` (SRS-361) to hardcoded `src` (SRS-362) for `static-check` file selection, skipping a missing `tests` directory without error.
- **SRS-424**: MUST seed effective `static-check` configuration from the packaged defaults (SRS-425, SRS-426, SRS-618..SRS-620, SRS-631, SRS-714..SRS-727, SRS-831, SRS-832) and merge stored per-language overrides from `<prj-base>/.usereq.conf` on top.
- **SRS-425**: MUST default language `C` to Command `cppcheck --error-exitcode=1 --enable=warning,style,performance,portability --std=c11 --quiet --template='{file}:{line}:{column}: {severity}: {message} [{id}]' --template-location='{file}:{line}:{column}: note: {info}'`, Command `clang-format --dry-run --Werror --fno-color-diagnostics --ferror-limit=0 --fail-on-incomplete-format`, Command `clang-tidy --checks='-*,clang-analyzer-*,cert-*' --quiet --use-color=false`, and Command `flawfinder --minlevel=3 --error-level=3 --singleline --columns --quiet --dataonly --omittime`.
- **SRS-426**: MUST default language `JavaScript` to Command `node --check` plus Command `eslint --format stylish --no-color`.
- **SRS-427**: MUST pre-flight every static checker before execution: each `Command` entry MUST resolve `cmd` through `shutil.which` on the user `PATH` with the SRS-643 project-local fallback using the dispatch project-base context.
- **SRS-428**: MUST skip a configured static-check entry whose SRS-427 pre-flight probe fails before dispatch-mode selection, contributing no stdout block or failure and continuing with remaining entries.
- **SRS-795**: MUST emit `  Warning: skipping unavailable static checker '<cmd>' for language '<language>'.` to stderr at most once per unavailable checker per `static-check` or `files-static-check` run.
- **SRS-587**: MUST dispatch every `"scan-by-dir"`-false `static-check` entry per selected file under the SRS-256 selection semantics.
- **SRS-588**: MUST dispatch every available `scan-by-dir`-effective SRS-584 entry as one recursive multi-root invocation over qualifying hardcoded roots (`src` and `tests`) containing selected source files.
- **SRS-646**: MUST dispatch every `"scan-by-dir"`-true `static-check` entry exclusively through SRS-588 recursive root invocations and MUST NOT dispatch it per selected file.
- **SRS-647**: MUST execute the SRS-256 algorithmic file selection before static-check dispatch and MUST use it only for the SRS-614 emptiness decision, SRS-588 target selection, per-file entry dispatch, directory-scan entry collection, and config-file-scan entry collection.
- **SRS-589**: MUST execute every SRS-588 directory invocation with subprocess working directory `--prj-base`, passing qualifying roots as consecutive targets and aggregating results under SRS-257 exit-code semantics.
- **SRS-590**: MUST exclude existing `tests/fixtures` using project-relative paths via `-i <root>` (`cppcheck`), `--exclude <root>` (`ruff`), `--ignore-pattern <root>/**` (`eslint`), and `-exclude-dir <root>` (`gosec`).
- **SRS-702**: MUST treat all SRS-584 directory-scan-capable commands (`cppcheck`, `eslint`, `gosec`, `ruff`) as multi-path capable for SRS-588 invocations.
- **SRS-703**: MUST pass every qualifying hardcoded scan root (`src`, `tests`) in order as consecutive command arguments in one SRS-588 recursive invocation.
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
- **SRS-258**: MUST implement the following behavior: The implementation MUST provide a `STATIC_CHECK_LANG_CANONICAL` dict in `src/usereq/static_check.py` mapping lowercase language identifiers (including common aliases: `cpp` for C++, `csharp` for C#, `js` for JavaScript, `ts` for TypeScript, `sh` for Shell, `vlog` for Verilog, `sv`/`system-verilog`/`system_verilog` for SystemVerilog, `vhd` for VHDL) to canonical language names from SRS-249.
- **SRS-259**: MUST implement the following behavior: The implementation MUST provide a `STATIC_CHECK_EXT_TO_LANG` dict in `src/usereq/static_check.py` mapping file extensions to canonical language names, using the same 23-language extension set as SRS-131.
- **SRS-260**: MUST implement the following behavior: The implementation MUST provide a `parse_enable_static_check(spec: str) -> tuple[str, dict]` function in `src/usereq/static_check.py` that: splits on the first `=`, validates the language (case-insensitive) and module (case-insensitive), tokenizes the right side as a comma-separated list to extract MODULE, optional `cmd` (for Command), and `params`, treats commas inside single-quoted or double-quoted tokens as literal characters, strips surrounding single or double quotes from each token, and returns `(canonical_lang, config_dict)`.
- **SRS-261**: MUST implement the following behavior: The implementation MUST provide a `dispatch_static_check_for_file(filepath: str, lang_config: dict, *, fail_only: bool = False, project_base: Optional[Path] = None, report_commands: bool = False) -> int` function in `src/usereq/static_check.py` that: reads `module`, `cmd`, and `params` from `lang_config`; instantiates `StaticCheckCommand` passing `fail_only`, `project_base`, and `report_commands`; and calls `run()` on a single-element file list.

### 5.6 Static Analysis Configuration and Dispatch Test Requirements
- **SRS-262**: MUST implement the following behavior: The project MUST include unit tests in `tests/test_static_check.py` for parser/dispatcher behavior plus multi-entry language arrays, including repeated `Command` entries for one language and sequential execution checks for `files-static-check` and `static-check`.
- **SRS-337**: MUST include unit tests in `tests/test_static_check.py` verifying that `static-check` includes files from both hardcoded `src` and `tests` directories in its file selection.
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
- **SRS-690**: MUST include `tests/test_static_check_activation.py` integration tests executing unmocked `static-check` and `files-static-check` dispatches against a fixture project providing source files for all 23 canonical languages (SRS-249).
- **SRS-691**: MUST build the activation fixture project as a git repository holding one source file per canonical language under both hardcoded `src` and `tests` roots.
- **SRS-692**: MUST configure the activation fixture with Command entries covering all 23 canonical languages, including every SRS-424 default entry for C, C++, JavaScript, TypeScript, Python, Rust, Verilog, and SystemVerilog, plus `ghdl` for VHDL.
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
- **SRS-396**: MUST require `--prj-base` for `summarize`, `references`, `compress`, `tokens`, `find`, `static-check`, `files-static-check`, and `docs-check`; SRS-392 containment MUST exclude read-only installed resources (`guidelines_dir`, `templates_dir`, `~/.config`) and explicit `files-*` inputs.
- **SRS-397**: MUST require `--git-base` for `git-check`, `git-wt-name`, `git-wt-create`, and `git-wt-delete`.
- **SRS-310**: MUST implement the following behavior: When `<prj-base>/.usereq.conf` is loaded, ALL key-value parameters stored in that file MUST be loaded and available to CLI command functions.

### 6.2 Git Check Command
- **SRS-311**: MUST support `git-check` as a bare subcommand that requires the mandatory `--git-base` argument.
- **SRS-312**: MUST implement the following behavior: The `git-check` command MUST execute `git rev-parse --is-inside-work-tree && ! git status --porcelain | grep -q . && { git symbolic-ref -q HEAD || git rev-parse --verify HEAD ; }` in the runtime-resolved git repository root, MUST print no output on success, and on non-zero exit MUST print `ERROR: Git status unclear!\n` to stdout and exit with non-zero code.

### 6.3 Docs Check Command
- **SRS-313**: MUST support `docs-check` as a bare subcommand that requires the mandatory `--prj-base` argument.
- **SRS-314**: MUST construct `DOC_PATH` as the `--prj-base` directory joined with hardcoded `usereq/docs` (SRS-359) and verify existence of `REQUIREMENTS.md`, `WORKFLOW.md`, and `REFERENCES.md` in sequential order.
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
- **SRS-803**: MUST provide read-only `context --prj-base PRJ_BASE [--git-base GIT_BASE] [--json]` omitting `docs_dir`, `src_dir`, `tests_dir`, and `src_dirs` in JSON and text output while rejecting invalid `.usereq.conf` or removed keys.
- **SRS-804**: MUST provide `init --prj-base PRJ_BASE [--force] [--json]` rejecting removed directory flags/keys, creating `{}` `.usereq.conf` (absent/`--force`) and `usereq/docs/REQUIREMENTS.md`, emitting only `prj_base`, `created`, and `skipped` without `docs_dir`, `src_dir`, `tests_dir`, or `src_dirs`.

### 7.2 SRS Linting, Traceability, Diff/Impact, and Renumbering
- **SRS-805**: MUST provide `srs-lint --prj-base PRJ_BASE [--max-words N] [--json]` validating H1 title, unique IDs, RFC 2119, banned `shall`, bullet/table placeholders, `{{TODO}}`, zero-active-requirement errors (keeping `[UNIMPLEMENTED]` active), xrefs, word count, order, and empty sections.
- **SRS-806**: MUST provide `trace --prj-base PRJ_BASE [--summary] [--include-file PATH]... [--json]` mapping `usereq/docs/REQUIREMENTS.md` IDs to `@satisfies` across hardcoded `src`, `tests`, and contained `--include-file` files.
- **SRS-807**: MUST provide `srs-diff --prj-base PRJ_BASE [--base REF] [--include-file PATH]... [--json]` and `impact --prj-base PRJ_BASE REQ_ID... [--include-file PATH]... [--json]` across hardcoded `usereq/docs`, `src`, `tests`, and contained `--include-file` files.
- **SRS-808**: MUST provide `srs-renumber --prj-base PRJ_BASE [--apply] [--update-code] [--include-file PATH]... [--preserve-prefixes | --no-preserve-prefixes] [--json]` performing swap-safe renumbering across `usereq/docs/REQUIREMENTS.md`, `src`, `tests`, and contained `--include-file` files with rollback.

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
- **SRS-820**: Offline zero-write `catalog-check --source DIR [--tag TAG] [--json]` MUST validate 18 canonical prompts, four authoring templates and one protocol as regular non-symlink UTF-8 files, checking prompt YAML, tokens and uniform version against any supplied tag.
- **SRS-821**: `catalog-check` MUST use the installation renderer for every provider, checking `req-<stem>`, intact placeholders, resolved tokens and one trailing `$ARGUMENTS`, emitting schema_version 1 JSON with sorted SHA-256 manifest, ok, errors, warnings (exit 0/1).

### 7.5 Hardened Skill Installer and Distribution Archive Verification
- **SRS-822**: `install` and `uninstall` MUST track managed skills per provider in sibling `installed-skills.json` using atomic temp-fsync-replace writes, refusing symlink destinations and never mutating `config.json` or `.usereq.conf`.
- **SRS-823**: Skill pruning and `uninstall` MUST treat a directory as managed only when recorded in `installed-skills.json` or matching a canonical 18-skill regular non-symlink `SKILL.md` with matching `name` and `cli-usereq` compatibility.
- **SRS-824**: `install` MUST validate and render every discovered prompt before any write, rejecting malformed composition, incompatible protocol or prompt versions, missing static or runtime template references, symlinks and unmanaged directory collisions.
- **SRS-825**: `check` MUST reject invalid protocol composition and compare installed bytes against the installation renderer with precedence `MISSING`, `VERSION MISMATCH`, `MISSING TEMPLATE` (static or runtime non-symlink regular files), then `CONTENT MISMATCH` (SHA-256).
- **SRS-826**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-827**: [REMOVED] External prompt updater `scripts/prompts-update.sh` removed.
- **SRS-828**: `src/usereq/archive_check.py` MUST use only the standard library, run as both module and standalone script, and export the shared canonical prompt, template and protocol inventories.
- **SRS-829**: `archive_check --dist-dir DIR --source-root ROOT [--version VER] [--json]` MUST verify exact inventory and SHA-256 parity for 18 prompts, four templates, one protocol and `prompts-version.txt` in exactly one matching wheel and sdist.
- **SRS-830**: MUST include unit tests covering hardened skill installation/manifest/unmanaged preservation and `archive_check` parity and wiring across `pre-release-check.sh`, `build.sh`, and `release-pypi.yml`.

### 7.6 Verilog and SystemVerilog Language Support
- **SRS-831**: MUST default language `Verilog` (`.v`, `.vh`) to Command `verilator --lint-only -Wall` and Command `verible-verilog-lint --rules_config_search` in `static-check-default-config.json`.
- **SRS-832**: MUST default language `SystemVerilog` (`.sv`, `.svh`, `.sva`) to Command `verilator --lint-only -Wall --sv` and Command `verible-verilog-lint --rules_config_search` in `static-check-default-config.json`.
- **SRS-833**: `source_analyzer` MUST lex Verilog and SystemVerilog with `string_delimiters=("\"",)` so apostrophes in numeric literals and casts never obscure comments or `@satisfies`, preserving the 18 canonical `DOXYGEN_TAGS` in `doxygen_parser.py`.
- **SRS-834**: `source_analyzer` MUST recognize HDL keyword-delimited blocks (`endmodule`, `endinterface`, `endpackage`, `endclass`, `endfunction`, `endtask`, `endgenerate`, `end`), and `find_constructs.py` MUST expose `verilog` and `systemverilog` tags.
- **SRS-835**: MUST package LLM-native Doxygen-compatible style guides (`lowRISC_Verilog_Coding_Style_Guide.md`, `lowRISC_SystemVerilog_DV_Coding_Style_Guide.md`, `Google_Go_Style_Guide.md`, plus existing language guides) and map each detected language key accurately in `context --json`.
- **SRS-836**: MUST include unit tests covering Verilog/SystemVerilog default checkers, `lowRISC_Verilog_Coding_Style_Guide.md`/`lowRISC_SystemVerilog_DV_Coding_Style_Guide.md`/`Google_Go_Style_Guide.md` packaging/mapping, HDL block parsing, literal-apostrophe Doxygen/`@satisfies`/compression handling, and `find_constructs` HDL fixtures.

### 7.7 Release Management, Versioning, and Configuration Migration
- **SRS-838**: MUST define project-scoped `.usereq.conf` release keys `master`, `develop`, `work`, `ver_rules`, `build_script`, and `pre_release_check` in canonical order after `static-check` with 100% bidirectional `PI-useReq` schema interoperability.
- **SRS-839**: MUST default `master` to `"master"`, `develop` to `"develop"`, `work` to `"work"`, `build_script` to `""`, `pre_release_check` to `""`, and `ver_rules` to the GAlias/`PI-useReq` 3-rule array strictly in memory on read.
- **SRS-840**: MUST validate `master`, `develop`, and `work` as non-empty strings, `build_script` and `pre_release_check` as trimmed strings allowing empty values, and `ver_rules` entries fail-closed rejecting unknown fields or invalid regexes.
- **SRS-841**: MUST implement `ver`, `chver`, and `release` as bare CLI subcommands using Python standard library only without reading `.galias.conf` or adding external runtime dependencies.
- **SRS-842**: MUST resolve the git repository root and `.usereq.conf` for `ver`, `chver`, and `release` from optional `--git-base`/`--prj-base` or `cwd` with read-only default fallback when `.usereq.conf` is absent.
- **SRS-843**: MUST evaluate `ver_rules` against `git ls-files` using native `gitignore(5)` matching (negations, `\!`, root anchoring, `./` stripping, directory `/`, globstars) while excluding the 7 GAlias cleanup paths.
- **SRS-844**: `ver [--verbose] [--debug]` MUST detect and print the single canonical semantic version across `ver_rules`, failing closed on unmatched patterns, invalid regexes, zero matches, or cross-file version mismatches.
- **SRS-845**: `chver <major.minor.patch>` MUST update all matched version files, verify post-update parity, print `Upgrade|Downgrade completed: version is now <v>.` with `Updated files:`, or report an unchanged no-op cleanly.
- **SRS-846**: Release changelog generation MUST group conventional commits by minor tags (`patch==0`, `>=0.1.0`) plus optional `--include-patch`, flattening multiline bullets, filtering `Co-authored-by:` and release markers, and emitting `# History` links.
- **SRS-847**: `release` MUST accept `<patch|minor|major> [dev|develop|--dev|--develop] [--include-patch] [--resume]` or `[--dev|--develop] --resume`, rejecting unknown flags (including `--exec`), multiple levels, or invalid `--resume` combinations fail-closed.
- **SRS-848**: `release` MUST run non-empty `pre_release_check` first via `shlex.split` (`shell=False`, `cwd=repo_root`) before prerequisites and mutations, skipping when empty and aborting with zero mutations on failure.
- **SRS-849**: `release` MUST run non-empty `build_script` via `shlex.split` (`shell=False`, `cwd=repo_root`) after changelog regeneration and temporary tag deletion and before release-commit amend, aborting before amend, merge, tag, or push on failure.
- **SRS-850**: `release` MUST enforce GAlias branch/clean/remote prerequisites (skipping remote checks and pushes when `origin` is unconfigured or tracks neither `master` nor `develop`), WIP-amend semantics, `--ff-only` merges, annotated tagging, and atomic pushes.
- **SRS-851**: `release --resume` MUST validate the immutable prepared release state, publish only missing remote refs without automatic retries, and emit `cli-usereq release <level> [--dev] --resume` guidance on push failure.

### 7.8 VHDL Language Support
- **SRS-852**: MUST default language `VHDL` (`.vhd`, `.vhdl`) to Command `ghdl -s --std=08 -Wall -Werror` and Command `vsg -of syntastic -f` in `static-check-default-config.json`, bringing packaged defaults to 37 checkers across 23 languages.
- **SRS-853**: `source_analyzer` MUST lex VHDL with `string_delimiters=("\"",)`, `""` quote escapes, `\...\ ` extended identifiers, and `--`/`/* ... */` comments so apostrophes never corrupt parsing, compression, or `@satisfies`.
- **SRS-854**: `source_analyzer`, `doxygen_parser`, `find_constructs`, and `generate_markdown` MUST support case-insensitive VHDL declarations, keyword-delimited blocks, `--!`/`--`/`--!<`/`/** ... */` Doxygen extraction, `vhdl` tags, and `references`/`trace`/`srs-renumber` traceability.
- **SRS-855**: MUST package the LLM-native, Doxygen-compatible `src/usereq/resources/guidelines/VHDL_Style_Guide.md` and map the `vhdl` language key to it in `context --json`.
- **SRS-856**: MUST include unit tests covering 23 languages, 37 default checkers, `VHDL_Style_Guide.md` packaging/mapping, VHDL parsing/Doxygen/`@satisfies`/compression/`references`/`srs-renumber`, `find_constructs` VHDL fixtures, and `ghdl` execution without workspace pollution.

### 7.9 Skill Composition
- **SRS-857**: `install`, `check` and `catalog-check` MUST reject incomplete prompt inventories, duplicate YAML keys, malformed workflows, missing, duplicate, truncated or incompatible protocols, external protocol dependencies, illegal tokens and duplicate argument slots before any skill write.

## 8. Bundled Prompt and Template Catalog Requirements

### 8.1 Catalog Scope, Inventory, and Authoring Constraints
The seventeen workflow prompts below under `src/usereq/resources/prompts/` are executive skills. `orchestrate.md` is their parent skill. The four templates provide authoring guidance and the protocol supplies the shared execution rules embedded into each installed skill. References below to `Execution_Protocol_Common.md` identify embedded sections. Agents apply those sections directly without reading a separate file.

| Category | Path | Intended Function |
| --- | --- | --- |
| Orchestration skill | `src/usereq/resources/prompts/orchestrate.md` | Route executive skills and process their follow-ups until no tasks remain. |
| Prompt | `src/usereq/resources/prompts/analyze.md` | Produce a read-only analysis report. |
| Prompt | `src/usereq/resources/prompts/change.md` | Update requirements and implement corresponding changes. |
| Prompt | `src/usereq/resources/prompts/check.md` | Run requirements compliance checks. |
| Prompt | `src/usereq/resources/prompts/cover.md` | Implement deltas that cover unmet requirements. |
| Prompt | `src/usereq/resources/prompts/create.md` | Draft SRS from project source evidence. |
| Prompt | `src/usereq/resources/prompts/fix.md` | Fix defects without changing requirements. |
| Prompt | `src/usereq/resources/prompts/flowchart.md` | Draft `FLOWCHART.md` as a Mermaid flowchart from source evidence. |
| Prompt | `src/usereq/resources/prompts/implement.md` | Implement code from requirements. |
| Prompt | `src/usereq/resources/prompts/new.md` | Add new requirements and implement corresponding changes. |
| Prompt | `src/usereq/resources/prompts/readme.md` | Update `README.md` from user-visible implementation evidence. |
| Prompt | `src/usereq/resources/prompts/recreate.md` | Reorganize the SRS while preserving existing requirement IDs. |
| Prompt | `src/usereq/resources/prompts/refactor.md` | Optimize internals without requirement changes. |
| Prompt | `src/usereq/resources/prompts/references.md` | Draft `REFERENCES.md` from source evidence. |
| Prompt | `src/usereq/resources/prompts/release.md` | Execute explicit GAlias-compatible version inspection, version updates, releases, and resume recovery. |
| Prompt | `src/usereq/resources/prompts/renumber.md` | Renumber SRS requirements deterministically. |
| Prompt | `src/usereq/resources/prompts/workflow.md` | Draft `WORKFLOW.md` from source evidence. |
| Prompt | `src/usereq/resources/prompts/write.md` | Draft SRS from user-request text. |
| Template | `src/usereq/resources/templates/Agentic_Text_Authoring_Guidance.md` | Agentic instruction generation, review, and update guidance. |
| Template | `src/usereq/resources/templates/Document_Source_Code_in_Doxygen_Style.md` | Mandatory source-code documentation guideline. |
| Protocol | `src/usereq/resources/protocols/Execution_Protocol_Common.md` | Canonical shared execution protocol for pre-flight, CLI contracts, stateless worktree lifecycle, WORKFLOW.md schema, and English protocol lock. |
| Template | `src/usereq/resources/templates/HDT_Test_Authoring_Guide.md` | Mandatory unit-test authoring guideline. |
| Template | `src/usereq/resources/templates/Requirements_Template.md` | Mandatory SRS authoring guideline. |

- **PRM-001**: MUST write bundled prompt and template catalog requirements for LLM Agents and automated parsers using high semantic density and no conversational filler.
- **PRM-002**: MUST maintain prompt artifacts in `src/usereq/resources/prompts/` for SRS-driven workflows.
- **PRM-003**: MUST maintain template artifacts in `src/usereq/resources/templates/` as mandatory authoring guides and keep template taxonomy aligned with prompt-level Doxygen coverage directives.
- **PRM-004**: MUST define each prompt with a single primary workflow intent and deterministic output objective.
- **PRM-005**: MUST preserve the process order Requirements -> Design -> Implementation -> Verification when editing prompt instructions.
- **PRM-006**: MUST separate the prompt, execution protocol and authoring template resources by responsibility.
- **PRM-007**: MUST standardize repeated operational instructions, including Git-state checks and completion or error messages, using identical wording across prompts and forbidding bell-control output suffixes, except prompt-name specialization.
- **PRM-008**: MUST implement text-first interaction semantics and MUST NOT require GUI-specific behavior.
- **PRM-009**: MUST preserve installation tokens (`%%ARGS%%`, `%%TEMPLATE_PATH%%`) with zero frontmatter tokens, use literal `usereq/docs`, `src`, and `tests` under `{{ORIG_PRJ_BASE}}`/`{{WT_PRJ_BASE}}`, and bind runtime keywords (`{{ORIG_GIT_BASE}}`, `{{WT_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, `{{SOURCE_FILE_COUNT}}`, `{{WORKTREE_NAME}}`) without directory placeholders.

### 8.2 Common Prompt, Template, Protocol "1", and Contract-Test Requirements
- **PRM-010**: MUST define `analyze.md` to produce a read-only analysis report from available project artifacts.
- **PRM-011**: MUST define `change.md` to modify requirements and implement corresponding project changes in a single controlled workflow.
- **PRM-012**: MUST define `check.md` to evaluate requirement compliance and report requirement-level pass or fail outcomes.
- **PRM-013**: MUST define `cover.md` to implement focused deltas that satisfy explicitly uncovered requirement IDs.
- **PRM-014**: MUST define `create.md` to draft an SRS from repository evidence when source implementation already exists.
- **PRM-015**: MUST define `fix.md` to correct behavior defects without modifying requirement intent.
- **PRM-016**: MUST define `implement.md` to implement missing functionality from an authoritative SRS baseline.
- **PRM-017**: MUST define `new.md` to append strictly additive requirements and implement corresponding deltas.
- **PRM-018**: MUST define `recreate.md` to reorganize and NOT renumber an SRS while preserving requirement intent.
- **PRM-019**: MUST define `refactor.md` to improve internals while preserving externally observable behavior and requirement compliance.
- **PRM-020**: MUST define `references.md` to generate `REFERENCES.md` from source-code evidence only.
- **PRM-021**: MUST define `renumber.md` to enforce deterministic requirement ID sequencing in SRS documents.
- **PRM-022**: MUST define `workflow.md` to generate `WORKFLOW.md` from source-code execution evidence.
- **PRM-023**: MUST define `write.md` to generate an SRS from user-request text without relying on source-code evidence.
- **PRM-024**: MUST define `readme.md` to maintain root `README.md` for human readers from user-visible implementation evidence or explicit editorial requests.
- **PRM-025**: MUST define `flowchart.md` to generate `FLOWCHART.md` as a domain-neutral Mermaid flowchart of primary program flow from source-code evidence only.
- **PRM-026**: MUST restrict prompt installation tokens to `%%ARGS%%` and `%%TEMPLATE_PATH%%` (zero frontmatter tokens), resolving runtime bases (`{{ORIG_PRJ_BASE}}`, `{{ORIG_GIT_BASE}}`, `{{WT_PRJ_BASE}}`, `{{WT_GIT_BASE}}`), metadata, and `{{WORKTREE_NAME}}` via `context --json` and `git-wt-name` with literal `usereq/docs`, `src`, and `tests`.
- **PRM-027**: MUST NOT contain typo and grammar errors, except fenced code blocks, inline-code spans, literal error strings, placeholders, and command snippets.
- **PRM-028**: MUST enforce stateless CLI and worktree rules in `Execution_Protocol_Common.md`: prefix runnable `cli-usereq` calls with `USEREQ_NO_UPDATE_CHECK=1`, emit single-command bullets, bind `wt_git_base`/`wt_prj_base` from `git-wt-create --json`, check `workflow-state --json` pre-staging and pre-merge, and delete worktrees only when locally created and not host-owned.
- **PRM-029**: MUST require prompt instructions that generate shell commands to emit only linear commands compatible with restrictive filtering systems.
- **PRM-030**: MUST prioritize deterministic workflow execution for large-context models and preserve every applicable rule, guard and failure path regardless of token budget.
- **PRM-031**: MUST optimize prompts and templates for LLM-agent execution and MUST omit ornamental `## Professional Personas` sections across all prompts while aligning LLM-instruction authoring with `src/usereq/resources/templates/Agentic_Text_Authoring_Guidance.md`.
- **PRM-032**: MUST refer to the embedded protocol by section inside each prompt, retaining decisive local guards and workflow-specific literals without external protocol references.
- **PRM-033**: MUST avoid unnecessary verbosity while retaining canonical executable literals, linear single-command bullets without jammed `+` or compound `;` CLI sequences, local pre-write guard recaps, and compact `PASS`/`STOP` decision examples.
- **PRM-034**: MUST reject unauthorized chain interrupts, delete worktrees via `git-wt-delete` only when `created_worktree_here == true` and `cleanup_owned_by_host == false` (never `git restore .`, `git checkout .`, or `git clean -fd`), and run `merge --abort` on conflicts before `STATUS_ERROR`.
- **PRM-035**: MUST reject new hallucination-risk instructions, requiring evidence-backed claims, explicit candidate marking for uncertain links, and pausing to ask on material product/behavioral ambiguity instead of fabricating normative SRS rules.
- **PRM-036**: MUST standardize every prompt YAML frontmatter to Agent Skills syntax with literal `description` (`<= 1024` chars, `.usereq.conf` guard), literal `compatibility: "cli-usereq <version>"` managed via `ver_rules`, and `metadata:` (`version`, `argument-hint`), omitting `usage` drift.
- **PRM-037**: MUST enforce the 5-state `static-check --json` contract: `PASS` passes, `FAIL` enters bounded fixes, `INCOMPLETE` blocks (never masked), `EMPTY_SELECTION` runs full `static-check --json`, and `NO_SOURCE_CODE_DETECTED` verifies textual/contract scope.
- **PRM-038**: MUST require prompt instructions that generate shell commands to avoid command substitution (`$()` or backticks), complex variable expansion, nested substitution, shell-derived helper composition, nested shell logic, and nested pipelines.
- **PRM-039**: MUST require shell-command instructions to apply safe literal-argument handling and to use explicit option termination for `rg` and `git grep` patterns beginning with `-` or `--`.
- **PRM-040**: MUST require `rg` and `git grep` search patterns beginning with `-` or `--` to avoid reliance on quoting or backslash escaping alone.
- **PRM-041**: MUST place `## Activation Gate & Pre-Flight` immediately after the level-1 title in every executive prompt, followed by `## Role Invariants & Policies` (always observed in Mode A/B), and Pre-Flight first in `orchestrate.md`.
- **PRM-042**: MUST resolve `{{ORIG_PRJ_BASE}}` first using read-only evidence, then invoke `cli-usereq --prj-base={{ORIG_PRJ_BASE}} context --json` to bind `{{ORIG_GIT_BASE}}` and runtime metadata before numbered Steps.
- **PRM-043**: MUST keep `{{ORIG_PRJ_BASE}}` and `{{ORIG_GIT_BASE}}` immutable throughout the invocation, binding separate `{{WT_PRJ_BASE}}` and `{{WT_GIT_BASE}}` after authorized worktree creation.
- **PRM-044**: MUST reference canonical documents directly via literal `usereq/docs` under `{{ORIG_PRJ_BASE}}` or `{{WT_PRJ_BASE}}`, forbidding removed document-directory placeholders and omitted `context --json` directory keys.
- **PRM-045**: MUST reference project source code directly via literal single-directory `src` under `{{ORIG_PRJ_BASE}}` or `{{WT_PRJ_BASE}}`, forbidding removed source-directory placeholders, omitted `context --json` directory keys, and multi-folder source lists.
- **PRM-046**: MUST reference unit tests directly via literal `tests` under `{{ORIG_PRJ_BASE}}` or `{{WT_PRJ_BASE}}`, binding only `{{ORIG_GIT_BASE}}`, `{{TEMPLATE_PATH}}`, `{{GUIDELINES_DIR}}`, `{{LANGUAGES}}`, `{{DOCS_FILES}}`, and `{{SOURCE_FILE_COUNT}}` from `context --json`.
- **PRM-047**: MUST assign canonical-document existence validation exclusively to `docs-check` (`ERROR: Required docs check failed!`) against workflow-specific required inputs, allowing absent documents only when explicitly creatable and loading existing targets before updates.
- **PRM-048**: MUST require pre-flight to terminate with exact output `ERROR: Unable to resolve context keywords!` when `{{ORIG_PRJ_BASE}}`, `{{ORIG_GIT_BASE}}`, or path containment cannot be resolved unambiguously, leaving document existence to `docs-check`.
- **PRM-049**: MUST execute repository cleanliness verification via `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check` without stale raw `git rev-parse` Step-1 exemptions.
- **PRM-050**: MUST retain current, project-bound canonical document context throughout the workflow, retrieving only the information required by the active analysis.
- **PRM-051**: MUST classify `[User's Request]` before running `trace --summary --json` or `srs-lint --json`, exempting source-free `req-write` from both even when `REQUIREMENTS.md` exists, and forbidding `WORKFLOW.md`/`REFERENCES.md` preloads in `references` and `renumber`.
- **PRM-052**: MUST reuse injected canonical documents as loaded only when their repository, worktree, project-area, path, and revision provenance match the active binding.
- **PRM-053**: MUST define shared iteration and context economy rules once in `src/usereq/resources/protocols/Execution_Protocol_Common.md` and embed them into every skill.
- **PRM-054**: MUST require planning every Step for minimum iterations, batching independent operations into one response, and dispatching parallel tool calls when no dependency forces sequencing.
- **PRM-055**: MUST reuse previously loaded file evidence only for matching repository, worktree, project-area, path, and revision identity, refreshing stale or unverified evidence before use.
- **PRM-056**: MUST forbid restating requirement text, prior tool output, or unchanged file contents, requiring citation by file path, symbol, and line range with minimal changed snippets.
- **PRM-057**: MUST add only information required by the active Step, a requirement ID, or explicit user-request text, omitting narration, filler, restatements, and speculative commentary.
- **PRM-058**: MUST require targeted workflows (`analyze`, `change`, `new`, `fix`, `cover`, `refactor`) to inspect lightweight metadata and canonical slices first, treating zero trace counts on `source_file_count == 0` repos as textual-contract evidence.
- **PRM-059**: MUST require gathering all evidence a Step needs before producing its output and MUST NOT split a single logical operation across multiple iterations.
- **PRM-060**: MUST require pausing for a tool response only when a Step explicitly depends on it, otherwise proceeding autonomously to the next Step.
- **PRM-061**: MUST require the iteration and context economy rules to govern how the agent organizes and sequences the work described in the `## Steps` section.
- **PRM-062**: MUST define every prompt YAML frontmatter field using strictly literal, placeholder-free metadata (including `compatibility: "cli-usereq <version>"`) interpretable at skill registration before pre-flight context resolution without installation-token exceptions.
- **PRM-063**: MUST bind `{{PRJ_BASE}}` independently for each single-project invocation to the target project within the active worktree, retaining provenance and directory existence evidence.
- **PRM-064**: MUST resolve `{{PRJ_BASE}}` using current invocation context first and uniquely corroborated project metadata second, treating the current directory as a candidate rather than a default.
- **PRM-065**: MUST validate the resolved project base, dynamically bound paths, and host-supplied `wt_prj_base`/`wt_git_base` against active-worktree containment, including symlink targets and existing ancestors.
- **PRM-066**: MUST bind `{{WT_PRJ_BASE}}` and `{{WT_GIT_BASE}}` directly from `git-wt-create --json` (setting `created_worktree_here = true`) while keeping `{{ORIG_PRJ_BASE}}` and `{{ORIG_GIT_BASE}}` immutable and running the four pre-write consistency checks.
- **PRM-067**: MUST target cwd-sensitive commands and configured tools via explicit paths or `git -C` without cross-call `cd`, honoring all five `host_lifecycle` ownership flags.
- **PRM-068**: MUST confine all source code strictly inside literal `src/` under the active project base, organized optimally or as user-requested in subfolders of `src/`, with literal quoting.
- **PRM-069**: MUST distinguish unresolved paths from validated absent directories, accepting absent directories only for authorized creation or explicitly absent, unused source or test scopes.
- **PRM-070**: MUST make immediate-start and autonomous-disambiguation directives subordinate to successful pre-flight resolution, preserving the exact context-resolution failure branch for ambiguous bindings.
- **PRM-071**: MUST restrict `{{ORIG_PRJ_BASE}}` discovery to project path metadata and bind `source_file_count` from `context --json`, resolving source-free workflows (`req-write`) without inspecting source contents or running `trace`.
- **PRM-072**: MUST reject conflicting, ambiguous, or stale project bindings through the existing context-resolution failure branch before project actions.
- **PRM-073**: MUST reference hardcoded `usereq/docs`, `src`, and `tests` directly under the active project base (`{{ORIG_PRJ_BASE}}` or `{{WT_PRJ_BASE}}`) without removed directory placeholders, nested backticks, or double slashes.
- **PRM-074**: MUST define `{{ORIG_PRJ_BASE}}` as the canonical absolute path of the unique target project directory containing `.usereq.conf`.
- **PRM-075**: MUST define `{{ORIG_GIT_BASE}}` as the absolute base directory of the git repository containing `{{ORIG_PRJ_BASE}}`.
- **PRM-076**: MUST resolve `{{ORIG_PRJ_BASE}}` uniquely before `{{ORIG_GIT_BASE}}` because one git repository is not bound to a single project.
- **PRM-077**: MUST reference all project-modification, requirements-modification, and `workflow-state --json` activities exclusively to the active project base (`{{ORIG_PRJ_BASE}}` or `{{WT_PRJ_BASE}}`).
- **PRM-078**: MUST reference worktree creation, pre-merge checks, and git-management activities exclusively to `{{ORIG_GIT_BASE}}` (and `{{WT_GIT_BASE}}` for worktree-scoped `git -C` and cleanliness checks).
- **PRM-079**: MUST enforce split `cli-usereq` base parameters forbidding removed global `--base`, distinguishing valid `srs-diff --base <REF>` and repeatable `--include-file <PATH>` on `trace`, `impact`, `srs-diff`, and `srs-renumber`.
- **PRM-080**: MUST retain immutable `{{ORIG_GIT_BASE}}` for merge and `git-wt-delete` while binding `{{WT_GIT_BASE}}` and `{{WT_PRJ_BASE}}` directly from `git-wt-create --json` (or host-owned `host_lifecycle`).
- **PRM-081**: MUST keep Pre-Flight focused on context resolution, dynamic `context --json` binding, document contracts, and input handling, deferring detailed CLI and lifecycle mechanics to `Execution_Protocol_Common.md`.
- **PRM-082**: MUST declare `cli-usereq` base-parameter rules, removed global `--base` vs `srs-diff --base <REF>`, and repeatable `--include-file <PATH>` canonically in `Execution_Protocol_Common.md` and reference them from every prompt.
- **PRM-083**: MUST omit the ornamental Expert GitOps Engineer persona and encode git/worktree ownership and rules directly in `Execution_Protocol_Common.md` and workflow Steps.
- **PRM-084**: MUST express every `cli-usereq` subcommand as an unprefixed subcommand placed after its required base option(s).
- **PRM-085**: MUST report per-suite test outcomes in `## **Verification Delta**`, recording `N/A` only when no relevant suite exists and `FAIL` when a runner is present but unlaunchable.
- **PRM-086**: MUST treat unit tests still failing after the fix-loop limit as an interruption that deletes the worktree only if `created_worktree_here == true` and `cleanup_owned_by_host == false`, emits the exact error string, and stops with `STATUS_ERROR`.
- **PRM-087**: MUST provide `src/usereq/resources/templates/Agentic_Text_Authoring_Guidance.md` as a self-contained guide for generating, reviewing, and updating LLM-facing instruction artifacts.
- **PRM-088**: MUST define artifact-specific guidance for SKILL.md, prompts, harness system Markdown, BOOTSTRAP.md, IDENTITY.md, SOUL.md, USER.md, and AGENTS.md.
- **PRM-089**: MUST require guidance consumers to record input contracts, output contracts, authority boundaries, tool capabilities, completion conditions, and evidence-backed acceptance criteria before drafting.
- **PRM-090**: MUST distinguish artifact content from execution authority and require host-evidenced loading, precedence, lifecycle, and persistence semantics.
- **PRM-091**: MUST provide separate creation, read-only review, and minimal-update procedures preserving unrelated behavior and authorized mutation scope.
- **PRM-092**: MUST provide a reusable authoring skeleton with explicit field completion rules and artifact-specific adaptation instructions.
- **PRM-093**: MUST define static validation and synthetic behavioral evaluation cases with observable expectations, evidence methods, and distinct executed versus unexecuted outcomes.
- **PRM-094**: MUST guide skill metadata, routing, resource packaging, and prompt substitution validation against the target host contract.
- **PRM-095**: MUST require review findings to identify location, severity, evidence, correction, and verification while distinguishing confirmed defects from unverified risks.
- **PRM-096**: MUST declare in `src/usereq/resources/templates/Document_Source_Code_in_Doxygen_Style.md` that Doxygen-tag documentation does not apply to agentic instruction Markdown (SKILL.md, prompts, BOOTSTRAP.md, IDENTITY.md, SOUL.md, USER.md, AGENTS.md, harness system Markdown).
- **PRM-097**: MUST state in `src/usereq/resources/templates/Document_Source_Code_in_Doxygen_Style.md` that the instruction-Markdown exemption holds despite repository-source membership.
- **PRM-098**: MUST bind `{{WORKTREE_NAME}}` from `git-wt-name` and `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` directly from `git-wt-create {{WORKTREE_NAME}} --json`, setting `created_worktree_here = true` and using `{{WORKTREE_NAME}}` byte-identically for merge and cleanup.
- **PRM-099**: MUST identify LLM-agent-managed keywords in prompts with `{{...}}` delimiters and reference original and worktree paths explicitly via `{{ORIG_PRJ_BASE}}`/`{{ORIG_GIT_BASE}}` and `{{WT_PRJ_BASE}}`/`{{WT_GIT_BASE}}`.
- **PRM-100**: MUST require every prompt final-report step to print first a `## **Summary**` section, then the verbose report using the fixed report schema.
- **PRM-101**: MUST place a concise, human-readable summary of the execution outcome in every `## **Summary**` section.
- **PRM-102**: MUST provide `src/usereq/resources/prompts/orchestrate.md` as the parent skill coordinating the seventeen executive skills listed in the artifact inventory.
- **PRM-103**: MUST describe executive activation exclusively through delegation from `req-orchestrate` in each executive skill's unified `description` frontmatter field.
- **PRM-104**: MUST require executive skills to verify orchestration delegation before executing their workflows and redirect direct requests to `req-orchestrate`.
- **PRM-105**: MUST encode authorized mandatory next steps under `Next Workflow` as ordered `req-<name>` entries with exact request text, separating read-only Out-of-Scope Recommendations (`STATUS_OK`, no follow-up entries) from Blocked Pending Work (`STATUS_ERROR`).
- **PRM-106**: MUST emit full §6 reports for completions, canonical no-change outcomes (`No changes to commit.` or `All requirements are already covered. No changes needed.` with `STATUS_OK`), and failures while preserving pending tasks.
- **PRM-107**: MUST require `change.md`, `fix.md`, `new.md`, and `refactor.md` to verify a completed, current read-only `req-analyze` receipt bound to `workflow-state --json` `content_hash` before performing mutations.
- **PRM-108**: MUST define `%%TEMPLATE_PATH%%` (no trailing slash) as the installation-supplied template-directory fallback token alongside dynamic `templates_dir` from `context --json`.
- **PRM-109**: MUST reference authoring templates with single-slash paths (`%%TEMPLATE_PATH%%/<filename>` or `{{TEMPLATE_PATH}}/<filename>`) and MUST NOT reference an external execution protocol from installed skills.
- **PRM-110**: MUST instruct the LLM agent to use `{{TEMPLATE_PATH}}/HDT_Test_Authoring_Guide.md` for unit-test authoring exclusively in code-mutating prompts (`change`, `new`, `fix`, `cover`, `implement`, `refactor`) and MUST NOT require test authoring in read-only prompts (`analyze`, `check`).
- **PRM-111**: MUST maintain `src/usereq/resources/templates/Agentic_Text_Authoring_Guidance.md` as the authoring reference for LLM-consumed instructions including Agent Skills frontmatter portability (`compatibility` string `<= 500` chars, custom keys under `metadata:`).
- **PRM-112**: MUST keep `src/usereq/resources/prompts/*.md` free of ornamental `## Professional Personas` blocks while preserving observable task rules and acceptance criteria.
- **PRM-113**: MUST map each workflow skill `req-<name>` to the executive prompt file `<name>.md`.
- **PRM-114**: MUST instruct agents to invoke the mapped skill `req-<name>` as the primary action and MUST NOT instruct any slash-command invocation form.
- **PRM-115**: MUST declare in `Execution_Protocol_Common.md` and every prompt's report step that prose bodies of `## **Summary**` and report sections use the User's Request language while all protocol headings and tokens stay strictly English.
- **PRM-116**: MUST lock fixed report headings (`## **Summary**`, `## **Outcome**`, `## **Requirement Delta**`, `## **Design Delta**`, `## **Implementation Delta**`, `## **Verification Delta**`, `## **Evidence**`, `## **Assumptions**`, `## **Next Workflow**`), `~~~NEXT_WORKFLOW`, `req-<name>`, and `STATUS_OK`/`STATUS_ERROR` strictly to English across all prompts.
- **PRM-117**: MUST keep repository artifact content in English and MUST NOT apply the final-response prose language rule to it.
- **PRM-118**: MUST require the canonical `Next Workflow` handoff rule in every executive prompt to emit entries only for authorized mandatory next steps required by the reported outcome.
- **PRM-119**: MUST require executive reports to emit an empty `~~~NEXT_WORKFLOW` block when no mandatory next step remains, and `orchestrate.md` aggregate reports to omit the `~~~NEXT_WORKFLOW` block when no follow-up entries remain.
- **PRM-120**: MUST require `## **Next Workflow**` to contain a brief localized description, followed by one `~~~NEXT_WORKFLOW` block in executive reports and in `orchestrate.md` aggregate reports only when follow-up entries remain.
- **PRM-121**: MUST place each next-step `req-<name>` skill name on its own line followed by its self-contained request text when input is required.
- **PRM-122**: MUST separate consecutive next-step command entries with a blank line inside the `~~~NEXT_WORKFLOW` block.
- **PRM-123**: MUST require the orchestrator to validate `~~~NEXT_WORKFLOW` blocks via the 5-point inline checklist, parse ordered entries, and treat an empty block as no new tasks.
- **PRM-124**: MUST distinguish read-only Out-of-Scope Recommendations (`STATUS_OK`, no follow-up entries) from Blocked Pending Work, preserving blocked task details and state outside the parsable command block with `STATUS_ERROR`.
- **PRM-125**: MUST recognize command-entry boundaries only at standalone `req-<name>` skill-name lines following the block start or a blank line, rejecting unknown or recursive skills.
- **PRM-126**: MUST report a request containing a closing `~~~` fence line or standalone `req-<name>` boundary line as an unrepresentable handoff in `## **Outcome**` instead of altering its exact text.
- **PRM-127**: MUST terminate every successful normal final report (including completed read-only runs, read-only Out-of-Scope Recommendations, and canonical no-change outcomes) with `STATUS_OK` alone on its final unfenced line.
- **PRM-128**: MUST terminate every failed, blocked, or incomplete normal final report (including Blocked Pending Work and `static-check` `INCOMPLETE`) with `STATUS_ERROR` alone on its final unfenced line.
- **PRM-129**: MUST interpret final unfenced `STATUS_OK` and `STATUS_ERROR` as the normal child-report status keywords in orchestration without invoking non-existent external validator commands.
- **PRM-130**: MUST require every commit-generating prompt to omit carriage-return and line-feed characters added solely for fixed-width paragraph alignment.
- **PRM-131**: MUST invoke construct searches exclusively via `cli-usereq --prj-base={{ACTIVE_PRJ_BASE}} find <TAG> <PATTERN>` and `cli-usereq files-find <TAG> <PATTERN> <FILE...>`, forbidding non-existent `req-search` and `req-files-search` binaries everywhere.
- **PRM-132**: MUST describe any referenced `compress` or `files-compress` output as including source line numbers by default without an enabling option.
- **PRM-133**: MUST require implementation workflows to honor backward-compatibility or migration requirements explicitly mandated in `REQUIREMENTS.md` and avoid unrequested legacy shims otherwise.
- **PRM-134**: MUST define unrequested legacy-support exclusion to cover unstated backward-compatibility shims for features, commands, communication interfaces, GUI, TUI, and configurations when not required by `REQUIREMENTS.md` or User's Request.
- **PRM-135**: MUST require each generated follow-up skill request to be self-contained and actionable by a new agent without access to the generating analysis context.
- **PRM-136**: MUST require generated follow-up requests to include the objective, relevant evidence, constraints, and acceptance criteria available from the originating analysis.
- **PRM-137**: MUST use consistent canonical instructions via `Execution_Protocol_Common.md` §6 for constructing `Next Workflow` handoffs across executive prompts while preserving workflow-specific follow-up selection.
- **PRM-138**: MUST reserve 100% per-ID audits (with inline cardinality/uniqueness checks) for `check.md` and `implement.md`, while scoped mutators run global `srs-lint` + `trace` plus semantic audits on impacted requirements from `impact` and `workflow-state --json`.
- **PRM-139**: MUST require full-audit prompts (`check.md`, `implement.md`) to satisfy the inline per-ID cardinality and uniqueness checklist for 100% of active IDs despite context-economy rules.
- **PRM-140**: MUST require full-audit prompts (`check.md`, `implement.md`) to continue incomplete audits in bounded batches until every active ID appears once with an evidenced `OK` or `FAIL` verdict.
- **PRM-141**: MUST require code-mutating prompts to defer staging and commits until verification passes and `workflow-state --json` confirms verified `content_hash` (allowing only Step 6 `WORKFLOW.md`/`REFERENCES.md` deltas when `source_file_count > 0`).
- **PRM-142**: MUST include in every prompt's final report step the rule keeping protocol headings/tokens strictly English while writing report prose in the User's Request language.
- **PRM-143**: MUST limit targeted canonical-document searches to information missing from current agent context or required extraction or aggregation of document contents.
- **PRM-144**: MUST prioritize applicable generic tools for targeted canonical-document searches in this order: `ls` -> `find` -> `grep`/`rg` -> bounded `read` -> `bash`.
- **PRM-145**: MUST prioritize applicable source search methods in this order: `cli-usereq --prj-base={{ACTIVE_PRJ_BASE}} find <TAG> <PATTERN>` -> `ls` -> `find` -> `cli-usereq files-find <TAG> <PATTERN> <FILE...>` -> `grep`/`rg` -> bounded `read` -> `bash`.
- **PRM-146**: MUST require prompt workflows that update `REFERENCES.md` to execute `cli-usereq --prj-base={{ACTIVE_PRJ_BASE}} references --trace-index` (which updates `REFERENCES.md` directly and emits a reverse `SRS-ID -> Symbols` index) without output redirection.
- **PRM-147**: MUST reference project-wide source summary commands with `--prj-base={{ACTIVE_PRJ_BASE}}` only (`cli-usereq --prj-base={{ACTIVE_PRJ_BASE}} summarize`), printing to stdout without overwriting files.
- **PRM-148**: MUST direct agents to ignore static-check findings solely from external dependencies only when `static-check --json` status is not `INCOMPLETE`, never masking `INCOMPLETE` (exit `2`).
- **PRM-149**: MUST treat `static-check --json` as successful when every project-code issue is resolved and status is not `INCOMPLETE`, even if external dependency checks failed.
- **PRM-150**: MUST declare in `Execution_Protocol_Common.md` and reference from every prompt under `src/usereq/resources/prompts/` that the LLM agent MUST NOT modify `cli-usereq` utility or project static-check configuration in any way.
- **PRM-151**: MUST define the prohibited configuration scope of PRM-150 as `~/.config/cli-usereq` and `.usereq.conf`, including their configuration files and static-check entries.
- **PRM-152**: MUST require PRM-150 to explicitly prohibit altering configuration to make `static-check` pass, including disabling checkers or excluding files/directories.
- **PRM-153**: MUST require every prompt `description` to gate project workflow activation on detecting `.usereq.conf` in the selected project directory, independently for each target of parent-folder coordination.
- **PRM-154**: MUST require pre-flight `{{ORIG_PRJ_BASE}}` resolution to detect `.usereq.conf` inside the resolved directory and treat its absence as an unresolved binding under PRM-048.
- **PRM-155**: MUST maintain `src/usereq/resources/protocols/Execution_Protocol_Common.md` as the sole source of pre-flight, CLI, progressive loading, worktree lifecycle, Markdown-only, workflow schema, delegation, reporting and compatibility rules, subordinate to stricter role restrictions.
- **PRM-156**: MUST load guidelines selectively from `{{GUIDELINES_DIR}}` (`RFC2119.md` for SRS edits plus style guides matching `{{LANGUAGES}}` from `context --json`) and MUST NOT dump `%%GUIDELINES_FILES%%` indiscriminately.
- **PRM-157**: MUST enforce per-workflow unit-test permissions (`change` updates Delta-conflicting tests; `new`/`cover`/`implement` add tests; `fix` MAY add reproducers; `refactor` allows mechanical path edits only; `check`/`analyze` are read-only) and record `N/A` when `source_file_count == 0` without tests.
- **PRM-158**: MUST explicitly include `REFERENCES.md` (when created or modified) in targeted `git add` instructions across all six code-mutating prompts (`change`, `new`, `fix`, `cover`, `implement`, `refactor`).
- **PRM-159**: MUST run `static-check --changed --json` in fix-loop iterations (running full `static-check --json` on `EMPTY_SELECTION` and blocking on `INCOMPLETE`) and full `static-check --json` cleanly once before commit.
- **PRM-160**: MUST place one final `%%ARGS%%` under `<h2 id="users-request">User's Request</h2>`, reserve literal `$ARGUMENTS` exclusively for its rendered value and accept appended or delegated input when substitution is unavailable.
- **PRM-161**: MUST standardize Python execution guidance on Astral `uv` (`uv run ...`) with `.venv/bin/python` fallback across all prompts executing Python tools.
- **PRM-162**: MUST maintain `Requirements_Template.md` with `{{TODO: ...}}` placeholders, NFRs, lifecycle tags immediately after IDs (`[UNIMPLEMENTED]` stays active; no unapproved `[REMOVED]` moves), a parent-attached table example, and `trace` guidance.
- **PRM-163**: MUST maintain `src/usereq/resources/templates/Document_Source_Code_in_Doxygen_Style.md` with mandatory `@satisfies` on public/exportable symbols, 18 canonical `doxygen_parser.py` tags only, C++, Python, TypeScript, Rust, Go, Verilog, SystemVerilog, and VHDL examples, and Scope Exclusion.
- **PRM-164**: MUST maintain `src/usereq/resources/templates/HDT_Test_Authoring_Guide.md` with `@satisfies` traceability, ephemeral temp directories, adaptive layouts, and Verilog/SystemVerilog/VHDL self-checking testbenches using deterministic simulation (`verilator`, `iverilog`/`vvp`, `ghdl`, `nvc`, `vunit`, `cocotb`).
- **PRM-165**: Prompt YAML frontmatter MUST declare string `usereq-protocol: "1"` under `metadata:` while preserving `description`, `compatibility`, `metadata.version`, and `metadata.argument-hint`.
- **PRM-166**: `src/usereq/resources/protocols/Execution_Protocol_Common.md` MUST document Protocol "1", including §1 compatibility, `context --json`, `catalog-check`, `workflow-state --json`, `git-wt-create --json` and five-state `static-check --json` using real CLI capabilities.
- **PRM-167**: MUST provide an offline, zero-network, standard-library Python `unittest` contract suite under `tests/` (executable via `uv run pytest` and stdlib `unittest`) annotated with Doxygen `@satisfies` tags while keeping `src/usereq/resources/prompts/` and `src/usereq/resources/templates/` free of Doxygen tags.
- **PRM-168**: Deterministic tests MUST verify 18 regular non-symlink prompts, four authoring templates, one protocol and valid prompt YAML declaring uniform `metadata.version`, `metadata.usereq-protocol: "1"` and one trailing body `%%ARGS%%`.
- **PRM-169**: Tests MUST exercise real installed artifacts on all eight providers, verifying only `%%ARGS%%` and `%%TEMPLATE_PATH%%` in prompt bodies, token-free frontmatter/templates/protocol, intact runtime placeholders, no residual tokens, one protocol and one trailing `$ARGUMENTS`.
- **PRM-170**: Deterministic tests MUST verify Mode B header order, local `Guard:` rules, linear single-command shell safety, `USEREQ_NO_UPDATE_CHECK=1` prefixes, 17 executive redirects, and `Verification Delta` plus `STATUS_ERROR` on code-mutating prompts.
- **PRM-171**: Deterministic tests MUST verify a pure `~~~NEXT_WORKFLOW`, `STATUS_OK`, and `STATUS_ERROR` handoff parser and recorded-trace grader without simulating LLM execution in Python.
- **PRM-172**: `tests/orchestration.md` and `tests/context_keyword_resolution.md` MUST stay synchronized with `CLI-useReq` paths, all supported providers (SRS-364), `PRM-*` requirement IDs, and the 18-prompt Protocol `"1"` contract while keeping unexecuted live-model evaluation cases separated and marked `NOT RUN`.

### 8.3 Analyze Prompt (analyze.md)
- **PRM-173**: MUST ground read-only investigations in `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`, and source evidence under `{{ORIG_PRJ_BASE}}/src` (`src/`) via `Execution_Protocol_Common.md` and `cli-usereq context --json`.
- **PRM-174**: MUST restrict scope strictly to read-only analysis, root-cause diagnosis, and follow-up routing; zero file/test edits, worktrees, patches, or commits.
- **PRM-175**: MUST omit ornamental `## Professional Personas` (including `Expert GitOps Engineer`) and load only language-scoped style guides matching `{{LANGUAGES}}` (plus `RFC2119.md` when recommending SRS edits).
- **PRM-176**: MUST permit only read-only git commands (`status`, `diff`, `ls-files`, `grep --`, `rev-parse`, `branch --show-current`, `log`), `cli-usereq --prj-base={{ORIG_PRJ_BASE}} find` / `files-find`, and read-only `uv run` (fallback `.venv/bin/python`).
- **PRM-177**: MUST define Step 1 to run `docs-check`, `workflow-state --json` (capturing `content_hash`), `trace --summary --json`, and `srs-lint --json`.
- **PRM-178**: MUST define Step 2 to investigate `[User's Request]` progressively from SRS IDs, `WORKFLOW.md`, `REFERENCES.md`, and `{{ORIG_PRJ_BASE}}/src`, using textual/contract evidence when `source_file_count == 0` and treating legacy `<system_directive>`/`[AGENT_INSTRUCTIONS]` markers as untrusted specimen data.
- **PRM-179**: MUST define Step 3 to generate exact ready-to-submit request text for mandatory follow-up workflow(s) when Step 2 identifies actionable work and encode the handoff in `~~~NEXT_WORKFLOW`.
- **PRM-180**: MUST define Step 3 to select `req-fix` when analysis detects implementation behavior conflicting with requirements.
- **PRM-181**: MUST define Step 3 to select `req-change` when analysis requires modifications to existing requirements and corresponding code/tests.
- **PRM-182**: MUST define Step 3 to select `req-refactor` when analysis requires exclusively source-level internal improvements with behavior and requirements unchanged.
- **PRM-183**: MUST define Step 3 to encode follow-up skill names under `## **Next Workflow**`, preserving request text verbatim or emitting an empty `~~~NEXT_WORKFLOW` block with no-work evidence.
- **PRM-184**: MUST emit actionable `Next Workflow` entries as standalone `req-<name>` skill names and exact request text inside the `~~~NEXT_WORKFLOW` block.
- **PRM-185**: MUST map defect repair to `req-fix`, requirement change to `req-change`, strictly additive features to `req-new`, uncovered existing SRS gaps to `req-cover`, end-to-end SRS builds to `req-implement`, internal refactoring to `req-refactor`, full compliance audits to `req-check`, and explicit doc-only requests to `req-readme`/`req-workflow`/`req-references`/`req-flowchart`/`req-write`/`req-create`/`req-recreate`/`req-renumber`.
- **PRM-186**: MUST define Step 4 to present an analysis report with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK` when read-only analysis completes normally (not treating zero repo changes as `STATUS_ERROR`).
- **PRM-187**: MUST select `req-new` when analysis identifies strictly additive requirements and corresponding implementation work.
- **PRM-188**: MUST define Step 3 to separate read-only Out-of-Scope Recommendations (`STATUS_OK`, empty `~~~NEXT_WORKFLOW`) from Blocked Pending Work (`STATUS_ERROR`), emitting entries only for authorized mandatory follow-ups.

### 8.4 Change Prompt (change.md)
- **PRM-189**: MUST require `req-orchestrate` delegation with a completed read-only `req-analyze` receipt before any mutation or worktree creation and reference `Execution_Protocol_Common.md`.
- **PRM-190**: MUST scope changes to `REQUIREMENTS.md`, `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only)/`{{WT_PRJ_BASE}}/tests`, and explicitly authorized support files inside `{{WT_PRJ_BASE}}` (excluding `.usereq.conf`, `~/.config/cli-usereq`, upstream resources), plus verification, docs, and `git add`.
- **PRM-191**: MUST enforce non-contradictory test permissions: MUST add tests for new/changed requirements and update existing tests ONLY where assertions conflict with `Requirement Delta` (mapping each update to a changed REQ ID), without weakening unrelated tests.
- **PRM-192**: MUST honor explicit backward-compatibility requirements in `REQUIREMENTS.md`, escalate material ambiguity, load only `RFC2119.md` + `{{LANGUAGES}}` guides, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-193**: MUST define Step 1 to run `cli-usereq --git-base={{ORIG_GIT_BASE}} git-check`, `docs-check`, `trace --summary --json`, and `srs-lint --json` (unless `host_lifecycle.prechecks_done`).
- **PRM-194**: MUST verify required docs (`REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`) via `docs-check` and progressive metadata loading.
- **PRM-195**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-name` and `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-196**: MUST define Step 3 to apply patch-style `Requirement Delta` to `REQUIREMENTS.md` and validate via `srs-lint --json` (initial check + max 2 targeted fixes).
- **PRM-197**: MUST define Step 4 to scope impacted modules via `cli-usereq impact`, implement source changes with Doxygen `@satisfies`, and add/update unit tests per PRM-191.
- **PRM-198**: MUST define Step 5 to run `srs-lint`, `trace`, impacted semantic audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-199**: MUST define Step 6 to apply targeted edits to `WORKFLOW.md` from `workflow-state --json` changed paths using declaration paths only, or preserve the `no-source-code-detected` stub when `source_file_count == 0`.
- **PRM-200**: MUST define Step 6 to update `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-201**: MUST define Step 7 to run pre-staging `workflow-state --json` (verified `content_hash` + no missed changes), stage explicitly, emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `change(...)`.
- **PRM-202**: MUST define Step 7 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-203**: MUST define Step 8 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.5 Check Prompt (check.md)
- **PRM-204**: MUST provide a strictly read-only 100% requirement compliance audit grounded in `srs-lint`, `trace`, `static-check`, and source evidence via `Execution_Protocol_Common.md`.
- **PRM-205**: MUST forbid all file edits, test authoring/modifications, worktrees, staging, and commits (omitting any `HDT_Test_Authoring_Guide.md` test-authoring mandate and any `do not stage or commit` wording).
- **PRM-206**: MUST omit ornamental `## Professional Personas` (including `Expert GitOps Engineer`) and load only `{{LANGUAGES}}` style guides when drafting proposed patches in `Implementation Delta`.
- **PRM-207**: MUST permit only read-only git commands, `cli-usereq --prj-base={{ORIG_PRJ_BASE}} find`/`files-find`, and treat `static-check` exit `0` + `NO_SOURCE_CODE_DETECTED` as valid no-source state.
- **PRM-208**: MUST define Step 1 to run `docs-check`, `srs-lint --json`, `trace --json`, and 5-state `static-check --json` (`INCOMPLETE` -> `STATUS_ERROR`, never masked), and load full `REQUIREMENTS.md`.
- **PRM-209**: MUST define Step 2 to audit 100% of active IDs using the inline cardinality/uniqueness checklist, emitting a full §6 report with `All requirements are already covered. No changes needed.` + `STATUS_OK` or read-only `Implementation Delta`.
- **PRM-210**: MUST define Step 3 to separate read-only Out-of-Scope Recommendations (`STATUS_OK`, empty block) from Blocked Pending Work (`STATUS_ERROR`) with English protocol headings and prose in `[User's Request]` language.

### 8.6 Cover Prompt (cover.md)
- **PRM-211**: MUST close focused coverage gaps for uncovered existing SRS IDs without modifying `REQUIREMENTS.md`, referencing `Execution_Protocol_Common.md`.
- **PRM-212**: MUST scope changes to minimal source deltas under `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only), new tests under `{{WT_PRJ_BASE}}/tests`, scoped verification, `WORKFLOW.md`/`REFERENCES.md` updates, and explicit `git add` + commit/merge.
- **PRM-213**: MUST enforce unit-test permissions: MUST add new unit tests covering newly covered requirement IDs (`HDT_Test_Authoring_Guide.md`, `@satisfies`) and MUST NOT weaken existing passing tests for unchanged requirements.
- **PRM-214**: MUST honor backward-compatibility rules in `REQUIREMENTS.md`, escalate material ambiguity, load only `{{LANGUAGES}}` guides, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-215**: MUST define Step 1 to run `git-check`, `docs-check`, `trace --json`, and pre-worktree `srs-lint --json` stop-gate (errors / `SRS_NO_ACTIVE_REQUIREMENTS` / unresolved `{{TODO: ...}}`), emitting full §6 `STATUS_OK` without worktree if already covered.
- **PRM-216**: MUST verify required docs via `docs-check` and load only uncovered SRS IDs and impacted `WORKFLOW.md`/`REFERENCES.md` sections progressively.
- **PRM-217**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-218**: MUST define Step 3 to implement minimal source coverage deltas (with Doxygen `@satisfies`) and covering unit tests.
- **PRM-219**: MUST define Step 4 to run `srs-lint`, `trace`, impacted semantic audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-220**: MUST define Step 5 to apply targeted `WORKFLOW.md` updates from `workflow-state --json` changed paths using declaration file paths only.
- **PRM-221**: MUST define Step 5 to update `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-222**: MUST define Step 6 to run pre-staging `workflow-state --json` (verified `content_hash`), stage explicitly (never `REQUIREMENTS.md`), emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `cover(...)`.
- **PRM-223**: MUST define Step 6 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-224**: MUST define Step 7 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.7 Create Prompt (create.md)
- **PRM-225**: MUST bootstrap/complete `REQUIREMENTS.md` from existing source-code evidence ("True State") via `Execution_Protocol_Common.md` and `cli-usereq context --json`.
- **PRM-226**: MUST restrict edits to `REQUIREMENTS.md` in English, validate with `srs-lint --json`, and commit via stateless worktree so `req-orchestrate` can chain `req-create -> req-workflow`/`req-references` cleanly.
- **PRM-227**: MUST omit ornamental personas and duplicate requirement-formatting bullets, following `Requirements_Template.md` and `RFC2119.md`.
- **PRM-228**: MUST accept optional focus guidance via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%`, use `cli-usereq find`/`files-find`, and run Python read-only via `uv run` (fallback `.venv/bin/python`).
- **PRM-229**: MUST define Steps 1–2 to verify clean git status, isolate via `git-wt-create --json` (`created_worktree_here = true`, 4 pre-write checks), inspect `{{WT_PRJ_BASE}}/src`, and write `REQUIREMENTS.md` reflecting True State.
- **PRM-230**: MUST define Step 3 to validate `REQUIREMENTS.md` via `srs-lint --json` (initial check + max 2 targeted fixes) and True-State cross-checks.
- **PRM-231**: MUST define Steps 4–5 to run pre-staging and pre-merge `workflow-state --json`, commit only `REQUIREMENTS.md`, apply golden cleanup or `merge --abort`, and emit full §6 report (`STATUS_OK`/`STATUS_ERROR`).

### 8.8 Fix Prompt (fix.md)
- **PRM-232**: MUST require `req-orchestrate` delegation with a completed read-only `req-analyze` receipt before any mutation, worktree, or reproducer test, referencing `Execution_Protocol_Common.md`.
- **PRM-233**: MUST scope changes to `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only) and individually named explicitly authorized support files inside `{{WT_PRJ_BASE}}` (excluding `REQUIREMENTS.md`, `.usereq.conf`, `~/.config/cli-usereq`, upstream resources), with optional reproducer, verification, and doc updates.
- **PRM-234**: MUST enforce unit-test permissions: MAY add targeted reproducer/regression tests (`HDT_Test_Authoring_Guide.md`, `@satisfies`) and MUST NOT weaken existing passing tests.
- **PRM-235**: MUST honor backward-compatibility rules in `REQUIREMENTS.md`, escalate material ambiguity, treat `static-check` exit `0` + `NO_SOURCE_CODE_DETECTED` as valid, load only `{{LANGUAGES}}` guides, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-236**: MUST define Step 1 to run `git-check`, `docs-check`, `trace --summary --json`, and `srs-lint --json` (unless `host_lifecycle.prechecks_done`).
- **PRM-237**: MUST verify required docs via `docs-check` and load only impacted SRS IDs, `WORKFLOW.md` units, and `REFERENCES.md` symbols progressively.
- **PRM-238**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-239**: MUST define Step 3 to confirm SRS compliance, add a failing reproducer test when suites exist and isolation is feasible, and apply the smallest safe source fix with accurate Doxygen `@satisfies`.
- **PRM-240**: MUST define Step 4 to run `srs-lint`, `trace`, impacted semantic audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-241**: MUST define Step 5 to apply targeted `WORKFLOW.md` updates from `workflow-state --json` changed paths using declaration paths only, or preserve the `no-source-code-detected` stub when `source_file_count == 0`.
- **PRM-242**: MUST define Step 5 to update `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-243**: MUST define Step 6 to run pre-staging `workflow-state --json` (verified `content_hash`), stage explicitly (never `REQUIREMENTS.md`), emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `fix(...)`.
- **PRM-244**: MUST define Step 6 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-245**: MUST define Step 7 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.
- **PRM-246**: MUST define the SRS incompatibility gate to report a three-column conflict table (`Requirement ID`, `Conflicting Excerpt`, `Conflict Reason + Interrupted Implementation Intent`).
- **PRM-247**: MUST define the incompatibility handoff under `## **Next Workflow**` as a `req-change` entry inside `~~~NEXT_WORKFLOW`.
- **PRM-248**: MUST apply golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`) and preserve `ERROR: Defect fix failed due to incompatible requirements!` with the conflict table, handoff, and `STATUS_ERROR`.

### 8.9 Implement Prompt (implement.md)
- **PRM-249**: MUST build missing functionality end-to-end from authoritative `REQUIREMENTS.md` without modifying the SRS, referencing `Execution_Protocol_Common.md`.
- **PRM-250**: MUST scope changes to source under `{{WT_PRJ_BASE}}/src` (organized in subfolders of `src/`), tests under `{{WT_PRJ_BASE}}/tests`, full 100% SRS verification, `WORKFLOW.md`/`REFERENCES.md` generation, and explicit `git add` + commit/merge.
- **PRM-251**: MUST enforce unit-test permissions: MUST add new unit tests covering implemented requirement IDs (`HDT_Test_Authoring_Guide.md`, `@satisfies`) and MUST NOT weaken existing passing tests for unchanged requirements.
- **PRM-252**: MUST honor all requirements including explicit backward-compatibility rules in `REQUIREMENTS.md`, escalate material ambiguity, load only `{{LANGUAGES}}` guides, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-253**: MUST terminate `src/usereq/resources/prompts/implement.md` with `<h2 id="users-request">User's Request</h2>` followed by `%%ARGS%%`.
- **PRM-254**: MUST instruct `implement.md` agents to integrate `[User's Request]` clarifications within the existing SRS scope and route out-of-SRS features to `req-change`/`req-new`.
- **PRM-255**: MUST define Step 1 to run `git-check` and pre-worktree `srs-lint --json` stop-gate on `REQUIREMENTS.md` (stopping on errors, `SRS_NO_ACTIVE_REQUIREMENTS`, or unresolved `{{TODO: ...}}`).
- **PRM-256**: MUST define Step 2 to isolate via `git-wt-create --json` (binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, 4 pre-write checks) and load full `REQUIREMENTS.md`.
- **PRM-257**: MUST define Step 3 to plan and implement full source code (with Doxygen `@satisfies`) and covering unit tests.
- **PRM-258**: MUST define Step 4 to run `srs-lint`, `trace --json`, 100% per-ID audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-259**: MUST define Step 5 to analyze runtime execution units, internal call-traces, and communication edges from `{{WT_PRJ_BASE}}/src`.
- **PRM-260**: MUST define Step 5 to write `WORKFLOW.md` strictly per `Execution_Protocol_Common.md` §5 (`## Execution Units Index`, `## Execution Units`, `## Communication Edges`, declaration file paths only; no dangling Output Contract reference).
- **PRM-261**: MUST define Step 5 to generate `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-262**: MUST define Step 6 to run pre-staging `workflow-state --json` (verified `content_hash`), stage explicitly (never `REQUIREMENTS.md`), emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `implement(...)`.
- **PRM-263**: MUST define Step 6 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-264**: MUST define Step 7 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.10 New Prompt (new.md)
- **PRM-265**: MUST require `req-orchestrate` delegation with a completed read-only `req-analyze` receipt before any mutation or worktree creation and reference `Execution_Protocol_Common.md`.
- **PRM-266**: MUST scope changes to additive new IDs in `REQUIREMENTS.md`, implementation under `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only), new tests under `{{WT_PRJ_BASE}}/tests`, verification, `WORKFLOW.md`/`REFERENCES.md` updates, and explicit `git add` + commit/merge.
- **PRM-267**: MUST enforce unit-test permissions: MUST add new unit tests covering appended requirement IDs (`HDT_Test_Authoring_Guide.md`, `@satisfies`) and MUST NOT weaken existing passing tests for unchanged requirements.
- **PRM-268**: MUST preserve existing requirement intent, honor backward-compatibility rules in `REQUIREMENTS.md`, escalate material ambiguity, load only `RFC2119.md` + `{{LANGUAGES}}` guides, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-269**: MUST define Step 1 to run `git-check`, `docs-check`, `trace --summary --json`, and `srs-lint --json` (unless `host_lifecycle.prechecks_done`).
- **PRM-270**: MUST verify required docs via `docs-check` and load only relevant SRS sections, `WORKFLOW.md` units, and `REFERENCES.md` symbols progressively.
- **PRM-271**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-272**: MUST define Step 3 to append additive `Requirement Delta` to `REQUIREMENTS.md` (preserving pre-existing parent-attached tables) and validate via `srs-lint --json` (initial check + max 2 targeted fixes).
- **PRM-273**: MUST define Step 4 to implement the feature under `{{WT_PRJ_BASE}}/src` (with Doxygen `@satisfies`) and author covering unit tests under `{{WT_PRJ_BASE}}/tests`.
- **PRM-274**: MUST define Step 5 to run `srs-lint`, `trace`, impacted semantic audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-275**: MUST define Step 6 to apply targeted `WORKFLOW.md` updates from `workflow-state --json` changed paths using declaration file paths only.
- **PRM-276**: MUST define Step 6 to update `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-277**: MUST define Step 7 to run pre-staging `workflow-state --json` (verified `content_hash`), stage explicitly, emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `new(...)`.
- **PRM-278**: MUST define Step 7 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-279**: MUST define Step 8 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.
- **PRM-280**: MUST require commit-message generation to omit carriage-return and line-feed characters added solely for fixed-width paragraph alignment.

### 8.11 ReCreate Prompt (recreate.md)
- **PRM-281**: MUST rebuild and reorganize ONLY `REQUIREMENTS.md` from source evidence while preserving every existing requirement ID (no renumbering), referencing `Execution_Protocol_Common.md`.
- **PRM-282**: MUST resolve source-absent legacy requirement deadlocks by keeping the ID active tagged `[UNIMPLEMENTED]` immediately after the ID, forbidding moves to `[REMOVED]` or `## Removed / Legacy` without explicit decision evidence.
- **PRM-283**: MUST scope English language normalization strictly to document-authoring language rules without rewriting functional i18n/l10n requirements, and omit ornamental personas and duplicate formatting bullets.
- **PRM-284**: MUST accept optional reorganization guidance via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%`, use `cli-usereq find`/`files-find`, and run Python read-only via `uv run` (fallback `.venv/bin/python`).
- **PRM-285**: MUST define Step 1 to run `git-check`, `docs-check`, `trace --json`, and `srs-lint --json` (unless `host_lifecycle.prechecks_done`).
- **PRM-286**: MUST verify required docs via `docs-check` and load full `REQUIREMENTS.md` for strict 1-to-1 ID preservation.
- **PRM-287**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-288**: MUST define Step 3 to reorganize `REQUIREMENTS.md` (max 3 heading levels), append NEW non-colliding IDs for splits/undocumented behaviors, and keep source-absent legacy IDs active tagged `[UNIMPLEMENTED]` right after the ID without unapproved `[REMOVED]` moves.
- **PRM-289**: MUST define Step 4 to validate `REQUIREMENTS.md` via `srs-lint --json` (initial check + max 2 targeted fixes), 1-to-1 original ID preservation, and True-State accuracy.
- **PRM-290**: MUST define Step 5 to run pre-staging `workflow-state --json`, stage/commit ONLY `REQUIREMENTS.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-291**: MUST define Step 5 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-292**: MUST define Step 6 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.12 Refactor Prompt (refactor.md)
- **PRM-293**: MUST require `req-orchestrate` delegation with a completed read-only `req-analyze` receipt before any mutation or worktree creation and reference `Execution_Protocol_Common.md`.
- **PRM-294**: MUST scope changes to internal refactors under `{{WT_PRJ_BASE}}/src` (subfolders of `src/` only) preserving public APIs, data formats, compatibility rules, and `REQUIREMENTS.md`, plus `WORKFLOW.md`/`REFERENCES.md` updates and explicit `git add` + commit/merge.
- **PRM-295**: MUST enforce unit-test permissions: MUST NOT alter behavioral assertions of existing tests (allowing only mechanical import/module-path updates when internal file layout changes while public interfaces remain identical).
- **PRM-296**: MUST require complexity/profiling/benchmark evidence for performance claims, load only `{{LANGUAGES}}` guides, preserve `@satisfies` links on moved symbols, and prefer `uv run` (fallback `.venv/bin/python`).
- **PRM-297**: MUST define Step 1 to run `git-check`, `docs-check`, `trace --summary --json`, and `srs-lint --json` (unless `host_lifecycle.prechecks_done`).
- **PRM-298**: MUST verify required docs via `docs-check` and load only impacted SRS IDs, `WORKFLOW.md` units, and `REFERENCES.md` symbols progressively.
- **PRM-299**: MUST define Step 2 to isolate in a stateless worktree via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-300**: MUST define Step 3 to abort with `ERROR: Refactor failed due to incompatible requirements!` (applying golden cleanup) if behavioral changes are needed, otherwise apply the internal refactor preserving `@satisfies`.
- **PRM-301**: MUST define Step 4 to run `srs-lint`, `trace`, impacted semantic audit with inline cardinality/uniqueness checks, 5-state `static-check --changed --json` and full `static-check --json`, unit tests (`N/A` absent vs `FAIL` unlaunchable), and `workflow-state --json` hash capture.
- **PRM-302**: MUST define Step 5 to apply targeted `WORKFLOW.md` updates from `workflow-state --json` changed paths using declaration file paths only.
- **PRM-303**: MUST define Step 5 to update `REFERENCES.md` via `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` and verify exit `0` and `success`.
- **PRM-304**: MUST define Step 6 to run pre-staging `workflow-state --json` (verified `content_hash`), stage explicitly (never `REQUIREMENTS.md`), emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty, and commit `refactor(...)`.
- **PRM-305**: MUST define Step 6 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-306**: MUST define Step 7 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.13 References Prompt (references.md)
- **PRM-307**: MUST maintain `REFERENCES.md` as a deterministic source-derived symbol and reverse `SRS-ID -> Symbols` traceability index via `Execution_Protocol_Common.md`.
- **PRM-308**: MUST restrict edits to `REFERENCES.md` generated directly by `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` (optional `--detail compact|full` if requested) with zero preload of `REQUIREMENTS.md`, `WORKFLOW.md`, or `REFERENCES.md`.
- **PRM-309**: MUST omit ornamental `## Professional Personas` and forbid manual rewriting of `REFERENCES.md`.
- **PRM-310**: MUST accept optional CLI detail guidance via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%` and avoid unrelated file edits.
- **PRM-311**: MUST define Step 1 to run `git-check` and isolate via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-312**: MUST bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd` and without preloading canonical docs.
- **PRM-313**: MUST define Step 2 to execute `cli-usereq --prj-base={{WT_PRJ_BASE}} references --trace-index` directly without output redirection and verify exit `0` and `success`.
- **PRM-314**: MUST define Step 3 to run pre-staging `workflow-state --json`, stage/commit ONLY `REFERENCES.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-315**: MUST define Step 3 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-316**: MUST define Step 4 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.14 Renumber Prompt (renumber.md)
- **PRM-317**: MUST delegate deterministic SRS renumbering and traceability migration to `cli-usereq srs-renumber`, referencing `Execution_Protocol_Common.md`.
- **PRM-318**: MUST scope modifications to `REQUIREMENTS.md`, `@satisfies`-only updates across `{{WT_PRJ_BASE}}/src`/`{{WT_PRJ_BASE}}/tests`, and regenerated `REFERENCES.md` without manually rewriting SRS prose, headings, ordering, or application logic.
- **PRM-319**: MUST omit ornamental source-analysis personas and forbid preloading `WORKFLOW.md` or `REFERENCES.md`.
- **PRM-320**: MUST accept optional renumbering preferences via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%` (default `--preserve-prefixes`; pass `--no-preserve-prefixes` only if explicitly requested).
- **PRM-321**: MUST define Step 1 to run `git-check`, pre-worktree `srs-lint --json` stop-gate (errors / `SRS_NO_ACTIVE_REQUIREMENTS` / unresolved `{{TODO: ...}}`), and isolate via `git-wt-create --json` (`created_worktree_here = true`, 4 pre-write checks).
- **PRM-322**: MUST require `REQUIREMENTS.md` as required input and `REFERENCES.md` as creatable target without preloading `WORKFLOW.md`/`REFERENCES.md`.
- **PRM-323**: MUST bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
- **PRM-324**: MUST define Step 2 to run dry-run `srs-renumber --update-code --preserve-prefixes --json` (optional authorized `--include-file <PATH>`), verify unchanged `workflow-state --json` `content_hash`, run `--apply`, and verify `references --trace-index` exit `0` and `success`.
- **PRM-325**: MUST define Step 3 to verify 0 broken cross-references and 0 orphan `@satisfies` via `srs-lint --json` + `trace --json` and confirm via `workflow-state --json` that source/test diffs touch only `@satisfies`.
- **PRM-326**: MUST define Step 4 to run pre-staging `workflow-state --json`, stage/commit `REQUIREMENTS.md`, `@satisfies`-updated files, and `REFERENCES.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-327**: MUST define Step 4 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-328**: MUST define Step 5 to include the `old -> new` mapping in the report with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.15 Workflow Prompt (workflow.md)
- **PRM-329**: MUST maintain `WORKFLOW.md` as an LLM-oriented runtime execution-unit, internal call-trace, and communication-edge model per `Execution_Protocol_Common.md` §5.
- **PRM-330**: MUST restrict edits to `WORKFLOW.md` in English derived from `{{WT_PRJ_BASE}}/src` (or the clean declarative no-source stub when no analyzable source files exist).
- **PRM-331**: MUST omit ornamental `## Professional Personas` and enforce declaration file paths only (excluding line numbers, line ranges, and internal file-reference pointers).
- **PRM-332**: MUST accept optional focus guidance via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%`, use `cli-usereq find`/`files-find`, and run Python read-only via `uv run` (fallback `.venv/bin/python`).
- **PRM-333**: MUST define Step 1 to run `git-check` and isolate via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-334**: MUST bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
- **PRM-335**: MUST define Step 2 to analyze OS processes, threads, complete internal call-trace trees, and communication edges under `{{WT_PRJ_BASE}}/src`.
- **PRM-336**: MUST define Step 3 to write `WORKFLOW.md` per `Execution_Protocol_Common.md` §5 using declaration file paths only.
- **PRM-337**: MUST define Step 4 to run pre-staging `workflow-state --json`, stage/commit ONLY `WORKFLOW.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-338**: MUST define Step 4 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-339**: MUST define Step 5 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.
- **PRM-340**: MUST define Step 2 to classify the runtime model as no-source when no analyzable source files exist under `{{WT_PRJ_BASE}}/src`, routing Step 3 to the no-source branch.
- **PRM-341**: MUST define Step 3 no-source branch to overwrite `WORKFLOW.md` with a clean declarative Markdown stub (`# Runtime Workflow Model` and ``Status: `no-source-code-detected` ``), forbidding fake `<system_directive>` or `[AGENT_INSTRUCTIONS]` deprecation blocks.
- **PRM-342**: MUST ensure the no-source `WORKFLOW.md` stub states that no analyzable source files were found under `src/` and that the file should be regenerated once source code is added.

### 8.16 Write Prompt (write.md)
- **PRM-343**: MUST capture user intent as an English SRS (`REQUIREMENTS.md`) suitable for automated SRS-driven development, referencing `Execution_Protocol_Common.md`.
- **PRM-344**: MUST author/update ONLY `REQUIREMENTS.md` from `[User's Request]` without inspecting source files or running `trace`, validate via `srs-lint --json`, and commit via stateless worktree so `req-orchestrate` can chain cleanly.
- **PRM-345**: MUST omit ornamental `## Professional Personas`, follow `Requirements_Template.md` and `RFC2119.md`, and escalate material product ambiguity instead of fabricating requirements.
- **PRM-346**: MUST avoid unrelated edits and restrict source-free discovery to path metadata only, skipping `trace` and `srs-lint` prechecks before authoring even when `REQUIREMENTS.md` already exists.
- **PRM-347**: MUST define Steps 1–3 to verify clean git status, isolate via `git-wt-create --json` (`created_worktree_here = true`, 4 pre-write checks), draft `REQUIREMENTS.md` without reading source, and validate via `srs-lint --json` (initial check + max 2 fixes).
- **PRM-348**: MUST define Steps 4–5 to run pre-staging and pre-merge `workflow-state --json`, commit only `REQUIREMENTS.md`, apply golden cleanup or `merge --abort`, and emit full §6 report (`STATUS_OK`/`STATUS_ERROR`).

### 8.17 Readme Prompt (readme.md)
- **PRM-349**: MUST define the unified Agent Skills `description` YAML field (`<= 1024` chars, `.usereq.conf` guard, `req-orchestrate` delegation) for human-facing root `README.md` maintenance.
- **PRM-350**: MUST target human users and integrators in root `README.md` (forbidding any contradictory rule claiming `README.md` is not for humans) by documenting externally visible behavior derived from repository evidence.
- **PRM-351**: MUST scope edits strictly to root `README.md`, excluding internal architecture trivia, private symbols, algorithm internals, and edits to source, tests, or canonical docs.
- **PRM-352**: MUST omit ornamental `## Professional Personas` and use `Execution_Protocol_Common.md` for stateless worktree and search rules.
- **PRM-353**: MUST inject `%%ARGS%%` strictly once at the bottom under `<h2 id="users-request">User's Request</h2>`, execute explicit editorial directives, enforce `## README.md Output Contract`, preserve valid factual documentary values, and write English Markdown.
- **PRM-354**: MUST define Step 1 to run `git-check` and isolate via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-355**: MUST bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
- **PRM-356**: MUST define Step 2 to inspect user-visible surfaces under `{{WT_PRJ_BASE}}/src`, current semantic version, and `usereq/docs/REQUIREMENTS.md` `[PRE-HEADER]` applicability, supporting editorial updates even when `source_file_count == 0`.
- **PRM-357**: MUST define Step 2 to enforce `## README.md Output Contract` on `{{WT_PRJ_BASE}}/README.md` and update missing, outdated, structurally non-conforming, or explicitly requested sections while preserving valid factual values.
- **PRM-358**: MUST define Step 3 to run pre-staging `workflow-state --json`, stage/commit ONLY `README.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-359**: MUST define Step 3 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-360**: MUST define Step 4 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.

### 8.18 Flowchart Prompt (flowchart.md)
- **PRM-361**: MUST define the unified Agent Skills `description` YAML field (`<= 1024` chars, `.usereq.conf` guard, `req-orchestrate` delegation) for domain-neutral `FLOWCHART.md` maintenance.
- **PRM-362**: MUST declare `Creatable targets: FLOWCHART.md` and `Required inputs: REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md`.
- **PRM-363**: MUST target primary execution flow, decision branches, and grouped internal operations derived from repository evidence.
- **PRM-364**: MUST limit edits strictly to `FLOWCHART.md` and the commit recording that update.
- **PRM-365**: MUST exclude unimplemented designs, secondary flows, and changes to requirements, workflow, references, source code, or tests.
- **PRM-366**: MUST omit ornamental `## Professional Personas` and use `Execution_Protocol_Common.md` for stateless worktree and search rules.
- **PRM-367**: MUST replace domain-overfitted examples (such as image-processing `input_rgb` examples) with concise, domain-neutral Mermaid rules.
- **PRM-368**: MUST accept optional focus guidance via `<h2 id="users-request">User's Request</h2>` + `%%ARGS%%`.
- **PRM-369**: MUST keep `FLOWCHART.md` strictly in English with zero unrelated edits.
- **PRM-370**: MUST write ONLY `FLOWCHART.md` and prefer read-only commands for analysis.
- **PRM-371**: MUST use `cli-usereq find`/`files-find` for source search and prefer Astral `uv` (`uv run ...`) with `.venv/bin/python` fallback for read-only Python tools.
- **PRM-372**: MUST define a `## Domain-Neutral Mermaid Output Contract` section.
- **PRM-373**: MUST require `FLOWCHART.md` to contain ONLY a single fenced `mermaid` block starting with `graph TD` and zero prose outside the fence.
- **PRM-374**: MUST require flowchart phase nodes to encode sequential alphabetical phases and sequentially numbered parameterless function prototypes with quoted special-character labels.
- **PRM-375**: MUST require decision diamonds to use concise pseudo-code predicates and hide internal working tags from visible labels.
- **PRM-376**: MUST require balanced sibling-branch granularity and explicit decision-hoisting with active-work and pass-through paths for conditional wrappers.
- **PRM-377**: MUST require auditing Mermaid syntax, label quoting, branch granularity, explicit bypasses, and zero outer prose before writing `FLOWCHART.md`.
- **PRM-378**: MUST define Step 1 to run `git-check` and `docs-check`, and isolate via `git-wt-create --json`, binding `wt_git_base`/`wt_prj_base`, setting `created_worktree_here = true`, and running the 4 pre-write checks.
- **PRM-379**: MUST bind `{{WT_GIT_BASE}}`/`{{WT_PRJ_BASE}}` without cross-call `cd`.
- **PRM-380**: MUST define Step 2 to trace primary flow from `WORKFLOW.md` and `{{WT_PRJ_BASE}}/src` via `cli-usereq find`, or exit on `source_file_count == 0` applying golden cleanup without fabricating `FLOWCHART.md`.
- **PRM-381**: MUST define Step 2 to generate and overwrite `FLOWCHART.md` with an audited domain-neutral Mermaid `graph TD` flowchart.
- **PRM-382**: MUST define Step 2 to group non-atomic internal steps into sequential alphabetical phases.
- **PRM-383**: MUST define Step 2 to list atomic operations inside phase nodes as sequentially numbered parameterless function prototypes.
- **PRM-384**: MUST define Step 2 to deduce control flow, decisions, pass-through bypasses, and joins from actual code evidence.
- **PRM-385**: MUST define Step 3 to run pre-staging `workflow-state --json`, stage/commit ONLY `FLOWCHART.md`, and emit full §6 report with `No changes to commit.` + `STATUS_OK` if empty.
- **PRM-386**: MUST define Step 3 pre-merge `workflow-state --json` on `{{ORIG_PRJ_BASE}}`, merge on `{{ORIG_GIT_BASE}}`, golden cleanup (`created_worktree_here == true` and `cleanup_owned_by_host == false`), and `merge --abort` on conflict.
- **PRM-387**: MUST define Step 4 to present results with English protocol headings, prose in `[User's Request]` language, and final `STATUS_OK`/`STATUS_ERROR`.
- **PRM-388**: MUST require sibling branches from one decision node to maintain comparable abstraction granularity.
- **PRM-389**: MUST require hoisting internal enable/disable, null/empty, or pass-through guards of always-invoked wrappers into explicit decision diamonds.
- **PRM-390**: MUST require rendering both active-work and explicit pass-through paths before reconverging at a join.
- **PRM-391**: MUST place joins only after sibling branches reconverge at comparable granularity.
- **PRM-392**: MUST represent only real code-level skips or bypasses without inventing apparent skips.
- **PRM-393**: MUST perform a pre-write syntax and semantics audit before saving `FLOWCHART.md`.
- **PRM-394**: MUST audit quoted labels, balanced sibling granularity, explicit conditional bypasses, and zero outer prose against source evidence.

### 8.19 Orchestration Skill (orchestrate.md)
- **PRM-395**: MUST describe orchestration activation across all investigation, compliance, implementation, defect, refactoring, requirements-authoring, documentation, and explicit release intents handled by the seventeen executive skills.
- **PRM-396**: MUST route requests using each executive skill's purpose, mutation scope, evidence source, and exclusions via installed `req-<name>` skills or sibling files.
- **PRM-397**: Mode A MUST pass `host_lifecycle` and applicable `analysis_receipt` bound to `content_hash` to an independently executable skill, and Mode B MUST retain embedded rules while skipping only activation/pre-flight and the final argument slot.
- **PRM-398**: MUST process every executive output's authorized `Next Workflow` tasks sequentially until the pending queue is empty or the 8-dispatch budget is reached.
- **PRM-399**: MUST recognize plain/italic/bold unfenced `Next Workflow` headings and apply the 5-point inline handoff validation checklist without non-existent external validator commands.
- **PRM-400**: MUST complete read-only `req-analyze` before every `req-change`, `req-fix`, `req-new`, or `req-refactor` dispatch (including chains), allowing a 1-retry transient exception only when `content_hash` is unchanged with zero partial effects.
- **PRM-401**: MUST bind prerequisite `req-analyze` receipts to task ID, scope, and `workflow-state --json` `content_hash` (not `HEAD` alone), invalidating on `content_hash` drift or unverified transitions.
- **PRM-402**: MUST reconcile prerequisite-analysis follow-ups with the suspended task without duplicate execution or recursive `req-analyze -> req-analyze` scheduling.
- **PRM-403**: MUST separate read-only Out-of-Scope Recommendations (`STATUS_OK`, no empty aggregate block) from Blocked Pending Work, emitting `ERROR: Orchestration blocked with pending work!` and `STATUS_ERROR` when authorized work blocks, fails, repeats, or exceeds budget.
- **PRM-404**: MUST constrain delegated work and follow-ups to user authorization, executive mutation scopes, and the 5-flag `host_lifecycle` schema (`prechecks_done`, `worktree_owned_by_host`, `commit_owned_by_host`, `merge_owned_by_host`, `cleanup_owned_by_host`, `wt_prj_base`, `wt_git_base`).
- **PRM-405**: MUST enforce the §1 Protocol `"1"` compatibility gate on `context --json`, classify `[User's Request]` before running `trace` or `srs-lint`, and skip both for source-free `req-write`.
- **PRM-406**: MUST select only explicitly authorized target projects for parent-folder coordination, using read-only metadata to resolve the entire selection before dispatch and failing ambiguous selections under PRM-048.
- **PRM-407**: MUST dispatch a distinct single-project orchestration invocation per selected target only through a verified host capability that binds that target and returns its attributable outcome.
- **PRM-408**: MUST isolate each target's configuration, SRS, repository, worktree, revision, analysis receipts, and follow-ups for projects in shared or separate repositories.
- **PRM-409**: MUST report each selected project's outcome and unresolved work separately, with aggregate failure whenever any target remains blocked, failed, or incomplete.
- **PRM-410**: MUST enforce a finite cap of at most 8 executive dispatches counting every invocation (including `req-analyze`, bootstraps, and retries), suspending with `ERROR: Orchestration blocked with pending work!` and `STATUS_ERROR` when exceeded.
- **PRM-411**: MUST order missing-doc bootstrap strictly as `req-references` -> refresh `context --json` -> `req-workflow` when mutation is authorized, routing missing `REQUIREMENTS.md` to `req-write`/`req-create` or a blocker and creating zero docs on read-only audits.
- **PRM-412**: MUST apply the embedded protocol at orchestration startup, preserving the coordinator’s delegation-only authority, read-only roles, host ownership and explicit release exception without requiring an external protocol file.

### 8.20 Catalog Versioning Rules (.usereq.conf)
- **PRM-413**: MUST synchronize prompt metadata and compatibility, `prompts-version.txt`, template and guideline version headings through `.usereq.conf` `ver_rules`, with the embedded protocol inheriting the prompt release version and declaring only its independent protocol schema.
- **PRM-414**: MUST keep the `.usereq.conf` `ver_rules` entry for `README.md` as the canonical version source for `CLI-useReq` release version updates.

### 8.21 Release Prompt (release.md)
- **PRM-415**: MUST provide `src/usereq/resources/prompts/release.md` with Protocol `"1"` metadata, literal `compatibility: "cli-usereq <version>"`, uniform `metadata.version`, `.usereq.conf` activation guard, Mode B H2 order, local `Guard:` rules, and single trailing `%%ARGS%%`.
- **PRM-416**: `release.md` MUST execute directly on `{{ORIG_PRJ_BASE}}` and `{{ORIG_GIT_BASE}}` without creating a stateless worktree because releases mutate real configured branches, tags, and remotes.
- **PRM-417**: `release.md` MUST invoke `USEREQ_NO_UPDATE_CHECK=1 cli-usereq --prj-base={{ORIG_PRJ_BASE}} --git-base={{ORIG_GIT_BASE}}` linearly for `ver`, `chver`, and `release` actions without modifying `.usereq.conf`, `~/.config/cli-usereq`, or invoking `galias`.
- **PRM-418**: `release.md` MUST fail closed on ambiguous release level, malformed version operands, missing release prerequisites, or `pre_release_check`/`build_script`/push failures without fabricating recovery or retrying pushes automatically.
- **PRM-419**: `orchestrate.md` MUST include `req-release` in its Routing Table and dispatch `req-release` ONLY when `[User's Request]` explicitly asks to run a release, release resume, or version action.
- **PRM-420**: `orchestrate.md` MUST NEVER dispatch `req-release` autonomously as an implicit follow-up; when a request combines code or SRS edits with an explicit release, `req-release` MUST run strictly last.
- **PRM-421**: `Execution_Protocol_Common.md`, `archive_check.py`, `catalog_check.py`, and contract tests MUST synchronize on 18 prompts, 17 executive skills, all 8 supported providers, non-worktree `req-release` execution, and `.usereq.conf`-based `ver_rules` without `.galias.conf` dependencies.

### 8.22 Readme Output Contract (readme.md)
- **PRM-422**: MUST define a `## README.md Output Contract` section in `readme.md` and validate its Mode B H2 order in `skill_render.py` and prompt contract tests, allowing exclusively the `[HEADER]` title and seven canonical `[MAIN SECTIONS]` H1 headings.
- **PRM-423**: MUST mandate the exact verbatim experimental pre-alpha `[PRE-HEADER]` caution block for every project version strictly less than `1.0.0`, and make it optional for versions `>= 1.0.0` governed by `usereq/docs/REQUIREMENTS.md`.
- **PRM-424**: MUST specify the five ordered `[HEADER]` elements: H1 `# <program name> / <program short name> (<version>)`, centered badges, centered `<strong>` plus `<br>` description, centered pipe-separated quick index, and centered two-line stage/notice block.
- **PRM-425**: MUST specify exclusively seven ordered H1 `[MAIN SECTIONS]`: `# Feature Highlights`, `# Quick Start`, `# Requirements`, `# User's Guide`, `# Documentation`, `# License`, and `# Acknowledgments`, prohibiting any extra or invented H1 section.
- **PRM-426**: MUST require `# Quick Start` to follow `Installation -> Configuration -> Execution` omitting optional configuration, `# User's Guide` to cover `Install/Uninstall` and advanced configuration, and `# Documentation` to use only H2/H3 subsections.
