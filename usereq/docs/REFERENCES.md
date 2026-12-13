# Files Structure
```
.
└── src
    └── usereq
        ├── __init__.py
        ├── __main__.py
        ├── cli.py
        ├── compress.py
        ├── compress_files.py
        ├── config_cli.py
        ├── config_schema.py
        ├── doxygen_parser.py
        ├── find_constructs.py
        ├── generate_markdown.py
        ├── source_analyzer.py
        ├── static_check.py
        ├── table_style.py
        └── token_counter.py
```

# __init__.py | Python | 74L | 2 symbols | 6 imports | 5 comments
> Path: `src/usereq/__init__.py`
- @brief Initialization module for the `usereq` package.
- @details Exposes package metadata and lazily-resolved CLI entrypoints while avoiding eager
import of `usereq.cli` during package initialization.
@author GitHub Copilot
@version 0.0.70

## Imports
```
from __future__ import annotations
import importlib
from typing import TYPE_CHECKING, Any
from . import cli
from . import (
from .cli import main as cli_main
```

## Definitions

### fn `def main(argv: list[str] | None = None) -> int` (L31-46)
- @brief Semantic version string of the package."""
- @brief Execute the package CLI entrypoint without eager module import side effects.
- @details Lazily imports `usereq.cli.main` on call to avoid pre-loading `usereq.cli` during package initialization, preventing runpy module-execution RuntimeWarning for `python -m usereq.cli`.
- @param argv {list[str] | None} Optional CLI arguments list forwarded to `usereq.cli.main`.
- @return {int} CLI process exit code produced by `usereq.cli.main`.
- @satisfies SRS-056

### fn `def __getattr__(name: str) -> Any` `priv` (L47-62)
- @brief Lazily resolve deferred public package attributes.
- @details Resolves `cli` on first access to preserve backward-compatible attribute access (`usereq.cli`) while keeping package initialization free from eager CLI import.
- @param name {str} Requested attribute name.
- @return {Any} Resolved attribute object.
- @throws {AttributeError} Raised when the attribute is not a supported deferred symbol.
- @satisfies SRS-056

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`main`|fn|pub|31-46|def main(argv: list[str] | None = None) -> int|
|`__getattr__`|fn|priv|47-62|def __getattr__(name: str) -> Any|


---

# __main__.py | Python | 17L | 0 symbols | 2 imports | 2 comments
> Path: `src/usereq/__main__.py`
- @brief Package entry point for execution as a module.
- @details Enables running the package via `python -m usereq`. Delegates execution to the CLI main function.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import sys
from .cli import main
```


---

# cli.py | Python | 5834L | 198 symbols | 44 imports | 281 comments
> Path: `src/usereq/cli.py`
- @brief CLI entry point implementing the useReq initialization flow.
- @details Handles argument parsing, configuration management, and execution of useReq commands.
@author GitHub Copilot
@version 0.0.70

## Imports
```
from __future__ import annotations
import argparse
import contextlib
import copy
import io
import json
import os
import platform
import re
import shutil
import subprocess  # nosec B404
import sys
import textwrap
import time
import tomllib
import urllib.error
import urllib.request
from argparse import Namespace
from collections.abc import Mapping
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
import yaml
from . import config_cli
from .config_schema import (
from .table_style import (
from .static_check import validate_static_check_config
from .static_check import validate_static_check_config
from .static_check import parse_enable_static_check as _parse_sc
from .static_check import (
from .static_check import (
from .static_check import audit_static_check_installation
from .token_counter import count_files_metrics, format_pack_summary
from .generate_markdown import generate_markdown
from .compress_files import compress_files
from .find_constructs import find_constructs_in_files
from .generate_markdown import generate_markdown
from .compress_files import compress_files
from .find_constructs import find_constructs_in_files
from .static_check import (
from .static_check import (
from .static_check import run_static_check
import traceback
```

## Definitions

- var `REPO_ROOT = Path(__file__).resolve().parents[2]` (L62)
- var `RESOURCE_ROOT = Path(os.path.abspath(__file__)).parent / "resources"` (L65)
- @brief The absolute path to the repository root."""
- var `VERBOSE = False` (L68)
- @brief The absolute lexical path of the packaged resources directory; never resolves symbolic links (SRS-505)."""
- var `DEBUG = False` (L71)
- @brief Whether verbose output is enabled."""
- var `REQUIREMENTS_TEMPLATE_NAME = "Requirements_Template.md"` (L74)
- @brief Whether debug output is enabled."""
- var `CLI_USEREQ_VERSION_PLACEHOLDER = "%%CLIUSEREQVERSION%%"` (L77)
- @brief Name of the packaged requirements template file."""
- var `AUTO_INSTALL_CONFIG_KEY = "auto-install"` (L80)
- @brief Prompt document placeholder substituted with the running cli-usereq version at skill installation (SRS-751, SRS-095)."""
- var `VALID_PROVIDERS = frozenset(VALID_PROVIDER_NAMES)` (L83)
- @brief Configuration key storing the auto-install enabled flag (SRS-420)."""
- var `GLOBAL_CONFIG_DIRNAME = ".config"` (L86)
- @brief Valid provider names accepted by ``--enable PROVIDER`` and ``--disable PROVIDER`` (SRS-275, SRS-364)."""
- var `GLOBAL_CONFIG_APP_DIRNAME = "cli-usereq"` (L89)
- @brief Root configuration directory name located under the user HOME (SRS-387)."""
- var `GLOBAL_CONFIG_FILENAME = "config.json"` (L92)
- @brief Application subdirectory name under ``~/.config`` (SRS-387)."""
### fn `def home_dir() -> Path` (L96-106)
- @brief Canonical user-global configuration JSON filename holding `providers` and `auto-install` (SRS-288, SRS-387)."""
- @brief Resolve the user HOME directory used for user-level CLI configuration.
- @details Single indirection point over ``Path.home()`` so tests and embedders can redirect all user-level provider and configuration paths deterministically. Complexity: O(1).
- @return {Path} Absolute user HOME directory path.
- @satisfies SRS-381, SRS-387

### fn `def get_global_config_path() -> Path` (L107-123)
- @brief Resolve the user-global configuration file path.
- @details Builds ``~/.config/cli-usereq/config.json`` from the effective home directory returned by :func:`home_dir`; the file persists only the global-scoped keys `providers` and `auto-install` (SRS-288, SRS-774). Complexity: O(1).
- @return {Path} Absolute path of the user-global configuration file.
- @satisfies SRS-288, SRS-387

### fn `def get_project_config_path(project_base: Path) -> Path` (L124-138)
- @brief Resolve the project-local configuration file path.
- @details Composes `<project_base>/.usereq.conf` lexically from the validated `--prj-base` project base; existence is never tested here. The file persists all project-scoped keys `docs-dir`, `tests-dir`, `src-dir`, and `static-check`, saving missing defaults automatically on read and write while preserving pre-existing values (SRS-768, SRS-769, SRS-770, SRS-798).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {Path} Absolute path of the project-local configuration file.
- @satisfies SRS-768, SRS-769, SRS-770, SRS-798

### fn `def guidelines_dir() -> Path` (L139-151)
- @brief Resolve the packaged guidelines directory of the running installation.
- @details Composes the packaged resources root of the running installation with the non-configurable ``guidelines`` suffix so installed skills reference the resources shipped with this installation instead of any external copy (SRS-360, SRS-497); composition is lexical and never resolves symbolic links (SRS-505).
- @return {Path} Absolute path of the packaged guidelines directory.
- @satisfies SRS-360, SRS-497, SRS-505

### fn `def templates_dir() -> Path` (L152-164)
- @brief Resolve the packaged document-template directory of the running installation.
- @details Composes the packaged resources root of the running installation with the non-configurable ``templates`` suffix feeding the ``%%TEMPLATE_PATH%%`` substitution so installed skills reference the templates shipped with this installation (SRS-498); composition is lexical and never resolves symbolic links (SRS-505).
- @return {Path} Absolute path of the packaged templates directory.
- @satisfies SRS-495, SRS-498, SRS-505

### fn `def format_home_relative_path(path: Path) -> str` (L165-189)
- @brief Render an absolute path in ``~/`` home-relative form.
- @details Returns ``~`` for the HOME directory, ``~/<rel>`` with POSIX separators for any path under HOME, and the absolute string for paths outside HOME. Normalization is strictly lexical via ``os.path.abspath``: symbolic links are never resolved, so a symlinked ``~/.config`` or packaged resources directory still renders lexically and the hardcoded provider skills roots of SRS-382..SRS-386, SRS-486, and SRS-493 render verbatim (SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515). No filesystem access occurs beyond path composition. Complexity: O(1). Side effects: none.
- @param path {Path} Absolute path to render.
- @return {str} Home-relative rendering when the path is under HOME, otherwise absolute.
- @satisfies SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515

### fn `def provider_skills_root(provider: str) -> Path` (L190-223)
- @brief Resolve the user-level skills installation root for one provider.
- @details Maps ``provider`` to its hardcoded user-level skills directory under the user HOME (antigravity -> ``~/.gemini/config/skills``, claude -> ``~/.claude/skills``, codex -> ``~/.codex/skills``, copilot -> ``~/.copilot/skills``, openclaw -> ``~/.openclaw/workspace/skills``, opencode -> ``~/.config/opencode/skills``, pi -> ``~/.pi/agent/skills``). Paths are computed lazily from :func:`home_dir` so HOME redirection stays consistent across a single process run. Skills are the only supported artifact type (SRS-381). Complexity: O(1). Side effects: none.
- @param provider {str} Provider selector from ``{antigravity, claude, codex, copilot, openclaw, opencode, pi}``.
- @return {Path} Absolute user-level skills target directory for the provider.
- @throws {ReqError} Raised with exit code 1 when the provider defines no user-level skills root.
- @satisfies SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-354, SRS-486, SRS-493

### fn `def provider_skills_path(provider: str) -> str` (L224-238)
- @brief Render the home-relative hardcoded skills root shown in the `show` Providers table.
- @details Joins the effective user HOME with the hardcoded provider skills root from :func:`provider_skills_root` (SRS-382..SRS-386, SRS-486, SRS-493) and renders the result through :func:`format_home_relative_path` as a `~/`-prefixed POSIX path without resolving symbolic links. Complexity: O(1). Side effects: none.
- @param provider {str} Provider selector from ``{antigravity, claude, codex, copilot, openclaw, opencode, pi}``.
- @return {str} Home-relative skills installation root such as ``~/.pi/agent/skills``.
- @throws {ReqError} Raised with exit code 1 when the provider is unknown.
- @satisfies SRS-462, SRS-463, SRS-485

- var `INVALID_WT_NAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f\s]')` (L239)
### fn `def validate_provider_name(name: str) -> str` (L243-265)
- @brief Regex matching characters invalid in both Linux and Windows directory names."""
- @brief Validate one provider name token supplied via ``--enable`` or ``--disable``.
- @details Normalizes the token to lowercase and validates membership in :data:`VALID_PROVIDERS`; unknown tokens raise a deterministic English `ReqError` payload identifying the invalid token (SRS-278, SRS-422). Complexity: O(1). No side effects.
- @param name {str} Raw provider name token as supplied on the command line or read from the persisted `"providers"` array.
- @return {str} Normalized lowercase provider name.
- @throws {ReqError} Raised with exit code 1 when the token is not a valid provider.
- @satisfies SRS-275, SRS-278, SRS-364, SRS-422

### fn `def resolve_provider_configs(` (L266-267)

- var `ANSI_BRIGHT_RED = "\033[91m"` (L290)
- @brief Resolve per-provider enablement from ``--enable PROVIDER`` names only.
- @details Initializes every provider as disabled, validates each supplied name
through :func:`validate_provider_name`, and marks validated providers as enabled;
enabling a provider implicitly enables its skills, the only supported artifact
(SRS-035, SRS-464). Complexity: O(N) in provider-name token count. No external
side effects.
- @param provider_names {list[str]} Raw provider name strings from ``--enable`` or the
persisted `"providers"` array.
- @return {dict[str, bool]} Mapping provider -> enabled flag covering every valid provider.
- @throws {ReqError} Raised when a provider name is unknown (SRS-278).
- @see validate_provider_name
- @satisfies SRS-275, SRS-279, SRS-364
- var `ANSI_BRIGHT_GREEN = "\033[92m"` (L293)
- @brief ANSI escape prefix for bright red terminal output."""
- var `ANSI_RESET = "\033[0m"` (L296)
- @brief ANSI escape prefix for bright green terminal output."""
- var `RELEASE_CHECK_TIMEOUT_SECONDS = 2.0` (L299)
- @brief ANSI escape sequence that resets terminal style."""
- var `RELEASE_CHECK_IDLE_DELAY_SECONDS = 3600` (L302)
- @brief Hardcoded default timeout for startup release-check HTTP calls."""
- var `RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS = 86400` (L305)
- @brief Hardcoded startup release-check idle-delay in seconds."""
- var `TOOL_PROGRAM_NAME = "cli-usereq"` (L308)
- @brief Hardcoded startup release-check idle-delay in seconds for API rate limiting."""
- var `TOOL_RECEIPT_FILENAME = "uv-receipt.toml"` (L314)
- @brief Hardcoded uv tool requirement name matching the PyPI distribution name of this package (SRS-435).
- @details Used as the target of `uv tool install`/`uv tool uninstall` commands; it matches the
`[project].name` distribution name registered in the PyPI trusted publisher for repository
`Ogekuri/CLI-useReq` (SRS-343, SRS-344, SRS-433, SRS-435)."""
- var `NON_REGISTRY_REQUIREMENT_KEYS = (` (L317)
- @brief Canonical uv tool receipt filename recording the installed requirement source (SRS-343, SRS-440)."""
- var `RELEASE_CHECK_PROGRAM_NAME = "usereq"` (L331)
- @brief Receipt requirement keys marking a uv tool source other than the PyPI index (SRS-440).
- @details `uv` records the resolved source of every installed tool requirement in its receipt;
any of these keys means the requirement does not resolve from the PyPI index, so the plain
`--upgrade` form cannot replace the installed distribution (SRS-343, SRS-440)."""
- var `GITHUB_REPOSITORY_OWNER = "Ogekuri"` (L336)
- @brief Program identifier used in release-check idle-state cache directory.
- @details Fixes the idle-state cache path to `~/.cache/usereq/check_version_idle-time.json`
independently of the PyPI distribution name `cli-usereq` (SRS-345, SRS-346)."""
- var `GITHUB_REPOSITORY_NAME = "CLI-useReq"` (L339)
- @brief Hardcoded GitHub owner used by upgrade and release-check endpoints."""
- var `RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME = ".cache"` (L342)
- @brief Hardcoded GitHub repository used by upgrade and release-check endpoints."""
- var `RELEASE_CHECK_IDLE_FILENAME = "check_version_idle-time.json"` (L345)
- @brief Root cache directory name located under `$HOME`."""
- var `GITHUB_RELEASES_LATEST_URL = (` (L348)
- @brief Canonical release-check idle-state JSON filename."""
- var `GITHUB_UPGRADE_SOURCE = (` (L357)
- @brief Hardcoded GitHub API endpoint queried by `--ver`/`--version` and `--upgrade --develop` (SRS-442, SRS-451).
- @details Intermediate and test releases are published on GitHub; this endpoint resolves the
latest tagged release independently of the branch holding the tag. The default `--upgrade`
path never queries it and installs from the PyPI index (SRS-343, SRS-440)."""
- var `PYPI_PROJECT_JSON_URL = "https://pypi.org/pypi/cli-usereq/json"` (L364)
- @brief Hardcoded git source base used only by `--upgrade --develop` (alias `--dev`) installs (SRS-440, SRS-445).
- @details The uv `--from` reference appends `@<TAG>` with the raw SRS-451 release tag so the
install pins the latest tagged release regardless of the branch holding the tag (SRS-452)."""
- var `UNKNOWN_VERSION_LABEL = "unknown"` (L370)
- @brief Hardcoded PyPI JSON API endpoint for latest-version resolution (SRS-430).
- @details The startup release-check and `--ver`/`--version` read `info.version` from this
endpoint; PyPI is the sole source for version verification and default self-upgrade
(SRS-343, SRS-441, SRS-442)."""
- var `VERSION_REPORT_LABEL_WIDTH = 18` (L373)
- @brief Label printed by `--ver`/`--version` when a remote latest version cannot be fetched (SRS-442)."""
- var `FORCE_ONLINE_RELEASE_CHECK = False` (L376)
- @brief Left-justified label-field width aligning the `: <version>` column of every `--ver`/`--version` line (SRS-518)."""
### class `class ReqError(Exception)` : Exception (L380-397)
- @brief Startup-scoped override that bypasses release-check idle-state gating when enabled."""
- @brief Dedicated exception for expected CLI errors.
- @details This exception is used to bubble up known error conditions that should be reported to the user without a stack trace.
- fn `def __init__(self, message: str, code: int = 1) -> None` `priv` (L385-397)
  - @brief Dedicated exception for expected CLI errors.
  - @brief Initialize an expected CLI failure payload.
  - @details This exception is used to bubble up known error conditions that should be reported to the user without a stack trace.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @param message Human-readable error message.
  - @param code Process exit code bound to the failure category.
  - @return {None} Function return value.

### fn `def log(msg: str) -> None` (L398-407)
- @brief Prints an informational message.
- @details Implements the log function behavior with deterministic control flow.
- @param msg The message string to print.
- @return {None} Function return value.

### fn `def dlog(msg: str) -> None` (L408-418)
- @brief Prints a debug message if debugging is active.
- @details Implements the dlog function behavior with deterministic control flow.
- @param msg The debug message string to print.
- @return {None} Function return value.

### fn `def vlog(msg: str) -> None` (L419-429)
- @brief Prints a verbose message if verbose mode is active.
- @details Implements the vlog function behavior with deterministic control flow.
- @param msg The verbose message string to print.
- @return {None} Function return value.

### fn `def build_parser() -> argparse.ArgumentParser` (L430-629)
- @brief Builds the CLI argument parser.
- @details Defines all supported CLI arguments, flags, and help texts. Provider enablement is configured exclusively via the repeatable ``--enable PROVIDER`` argument, which accepts only the provider CLI name exactly like ``--disable PROVIDER`` (SRS-275, SRS-034); skills are the only supported artifact type. Every SRS-408 analysis subcommand accepts the global base arguments ``--prj-base`` and ``--git-base`` both before and after the subcommand token; ``--prj-base`` is mandatory only for the SRS-396 project-scan subcommands (enforced by ``_require_prj_base``) and ``--git-base`` is never mandatory for any SRS-408 subcommand (SRS-392, SRS-393, SRS-396, SRS-397, SRS-410). The SRS-657 commands (``set-docs-dir``, ``set-src-dir``, ``set-tests-dir``, ``test-static-check``, ``git-check``, ``docs-check``, ``git-wt-name``, ``git-wt-create``, ``git-wt-delete``) are bare subcommand tokens without the ``--`` prefix (SRS-657); legacy ``--``-prefixed forms are not parsed (SRS-658) and the global base arguments are accepted before and after each of these tokens (SRS-659). The ``--force`` auxiliary argument is accepted by ``--upgrade`` (with or without ``--develop``/``--dev``) and forces full package download and complete reinstallation (SRS-508, SRS-511). The ``audit`` subcommand accepts optional ``--prj-base`` context, audits every configured static-check entry installation, and never requires ``--prj-base`` (SRS-621..SRS-628). Directory and static-check configuration is project-scoped: ``set-*-dir`` and the static-check configuration flags require ``--prj-base`` and persist in ``<prj-base>/.usereq.conf`` (SRS-769, SRS-772); ``show`` accepts optional ``--prj-base`` (SRS-773), while ``install``, ``uninstall``, and ``check`` operate exclusively on user-level CLI skills directories under HOME (SRS-381, SRS-447, SRS-755).
- @return Configured ArgumentParser instance.

### fn `def parse_args(argv: list[str] | None = None) -> Namespace` (L1016-1025)
- @brief Parses command-line arguments into a namespace.
- @details Implements the parse_args function behavior with deterministic control flow.
- @param argv List of arguments (defaults to sys.argv).
- @return Namespace containing parsed arguments.

### fn `def load_package_version() -> str` (L1026-1040)
- @brief Reads the package version from __init__.py.
- @details Implements the load_package_version function behavior with deterministic control flow.
- @return Version string extracted from the package.
- @throws ReqError If version cannot be determined.

### fn `def maybe_print_version(argv: list[str], pypi_latest: str | None = None) -> bool` (L1041-1091)
- @brief Handles --ver/--version by printing installed, PyPI latest, and GitHub latest versions in aligned columns.
- @details When `--ver`/`--version` is present, prints exactly three stdout lines in order: installed version, PyPI latest version, GitHub latest version. Each line renders `<LABEL>` left-justified in :data:`VERSION_REPORT_LABEL_WIDTH` characters followed by `: <version>` so the version numbers align in one column (SRS-441, SRS-518); the labels are `Current Installed`, `Latest @ PyPI`, and `Latest @ GitHub`; fetch failures degrade to the `unknown` label without raising (SRS-442).
- @param argv Command line arguments to check.
- @param pypi_latest {Optional[str]} PyPI latest version already fetched by the startup release-check; when None, a direct PyPI JSON API fetch is attempted (SRS-441, SRS-442).
- @return {bool} True if version output was printed, False otherwise.
- @satisfies SRS-441, SRS-442, SRS-518

### fn `def _resolve_github_upgrade_tag() -> str` `priv` (L1092-1122)
- @brief Resolve the raw latest GitHub release tag for `--upgrade --develop` installations.
- @details Queries `GITHUB_RELEASES_LATEST_URL` through `fetch_github_latest_version(raw_tag=True)` and returns the raw `tag_name` value with the optional `v` prefix preserved so the uv `--from` reference targets an existing git tag regardless of the branch holding it (SRS-451). Maps fetch exceptions and empty payloads to one English `ReqError` so no uv process is spawned (SRS-453). Complexity: O(1). Side effects: one HTTP request.
- @return {str} Raw latest release tag, e.g. `v0.0.76`.
- @throws {ReqError} Raised with exit code 1 when the GitHub query fails or returns no tag (SRS-453).
- @satisfies SRS-451, SRS-453

### fn `def _installed_tool_uses_registry_source() -> bool` `priv` (L1123-1176)
- @brief Detect whether the installed `cli-usereq` uv tool requirement resolves from the PyPI index.
- @details Resolves the effective uv tool root through `uv tool dir` and reads the canonical `TOOL_RECEIPT_FILENAME` requirement record of `TOOL_PROGRAM_NAME`. A record declaring any `NON_REGISTRY_REQUIREMENT_KEYS` entry (`git`, `url`, `path`, `editable`, `rev`, `tag`, `branch`) reports a non-registry source: `uv tool install <name> --upgrade` then re-resolves that non-registry source instead of the PyPI index, so a `--develop` installation would never return to the production channel (SRS-440). Missing `uv`, a failing `uv tool dir`, an absent receipt, an unparsable receipt, and non-mapping payloads all report the registry assumption so the documented SRS-343 command stays byte-identical when the source cannot be proven non-registry. Complexity: O(1) plus one `uv tool dir` subprocess. Side effects: one read-only subprocess and one read-only file read.
- @return {bool} True when the installed requirement is registry-sourced or undeterminable; False when the receipt records a non-PyPI source.
- @note Command construction only: this helper never mutates the tool environment.
- @see run_upgrade
- @satisfies SRS-343, SRS-440

### fn `def run_upgrade(use_github: bool = False, force: bool = False) -> None` (L1177-1252)
- @brief Executes the upgrade using uv from the PyPI index or the latest GitHub release tag.
- @details Builds the standard `uv tool install cli-usereq` command against the PyPI index by default (SRS-343); without `force` no forcing option (`--force`, `--reinstall`) is passed so the standard install/update process runs unchanged, and `--upgrade --refresh` is appended so uv revalidates cached index data, resolves and installs the latest PyPI version instead of reusing the already-installed tool version; without `--refresh` the resolution could be served from cached simple-index HTTP data and the first invocation would reinstall the stale resolved version instead of the latest published release (SRS-343, SRS-440). When the installed tool requirement does not resolve from the PyPI index (for example an installation produced by `--upgrade --develop`), `--upgrade` alone re-resolves that non-registry source and never installs the production release, so `_installed_tool_uses_registry_source()` decides whether the single uv option `--force` must be appended: forcing makes uv discard the recorded git/URL/path requirement and install the PyPI distribution, which restores the production channel and downgrades when the production version is older (SRS-440). On a registry-sourced installation the command keeps the SRS-343 base form `uv tool install cli-usereq` plus only the upgrade and cache freshness options `--upgrade --refresh`. When `force` is True the command becomes the forced reinstallation form `uv tool install cli-usereq --force --reinstall --refresh` (SRS-509). When `use_github` is True, resolves the latest GitHub release tag through `_resolve_github_upgrade_tag()` (SRS-451) and appends `--from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` regardless of the branch holding that tag (SRS-440, SRS-452, SRS-510); the git source spec re-resolves the requested tag on every invocation, so no additional upgrade option is needed. Executes the command only on Linux; on non-Linux platforms prints the manual command and skips uv execution.
- @param use_github {bool} When True, install the latest tagged GitHub release instead of the PyPI index (`--upgrade --develop` or equivalent alias `--dev`, SRS-440, SRS-445).
- @param force {bool} When True, append `--force --reinstall --refresh` so uv re-downloads the package and fully reinstalls it (`--upgrade --force`, SRS-508, SRS-509, SRS-510).
- @return {None} Function return value.
- @throws {ReqError} When the SRS-451 GitHub tag resolution fails (exit code 1, SRS-453) or when the uv process fails.
- @note Tag resolution and the installed-source probe precede the platform gate so the non-Linux manual command embeds the resolved tag and the effective source switch (SRS-452).
- @note The `--develop`/`--dev` argv alias mapping to `use_github=True` and the `--force` argv token mapping to `force=True` are resolved by `main(...)` before calling this function.
- @satisfies SRS-343, SRS-440, SRS-445, SRS-451, SRS-452, SRS-453, SRS-508, SRS-509, SRS-510

### fn `def run_uninstall() -> None` (L1253-1285)
- @brief Executes the uninstallation using uv.
- @details Implements the run_uninstall function behavior with deterministic control flow.
- @return {None} Function return value.
- @throws ReqError If uninstall fails.
- @satisfies SRS-344, SRS-346

### fn `def normalize_release_tag(tag: str) -> str` (L1286-1298)
- @brief Normalizes the release tag by removing a 'v' prefix if present.
- @details Implements the normalize_release_tag function behavior with deterministic control flow.
- @param tag The raw tag string.
- @return The normalized version string.

### fn `def parse_version_tuple(version: str) -> tuple[int, ...] | None` (L1299-1323)
- @brief Converts a version into a numeric tuple for comparison.
- @details Accepts versions in 'X.Y.Z' format (ignoring any non-numeric suffixes).
- @param version The version string to parse.
- @return Tuple of integers or None if parsing fails.

### fn `def is_newer_version(current: str, latest: str) -> bool` (L1324-1342)
- @brief Returns True if latest is greater than current.
- @details Implements the is_newer_version function behavior with deterministic control flow.
- @param current The current installed version string.
- @param latest The latest available version string.
- @return True if update is available, False otherwise.

### fn `def parse_github_owner_repository(remote_url: str) -> tuple[str, str] | None` (L1343-1369)
- @brief Extract GitHub owner/repository from a git remote URL.
- @details Supports SSH (`git@github.com:owner/repo.git`), HTTPS (`https://github.com/owner/repo.git`), and SSH-scheme (`ssh://git@github.com/owner/repo.git`) forms. Removes optional `.git` suffix.
- @param remote_url Remote URL string from `git remote -v`.
- @return Tuple `(owner, repository)` when URL targets github.com; otherwise None.

### fn `def read_git_remote_verbose(cwd: str | None = None) -> str` (L1370-1389)
- @brief Read git remote definitions using `git remote -v`.
- @details Executes `git remote -v` with deterministic stderr capture and text decoding. When `cwd` is omitted, the current process working directory is used.
- @param cwd Optional working directory override for git execution context.
- @return Raw stdout output generated by `git remote -v`.
- @throws subprocess.CalledProcessError If git returns a non-zero status.

### fn `def resolve_github_owner_repository_from_active_remotes() -> tuple[str, str]` (L1390-1450)
- @brief Resolve GitHub owner/repository from active repository remotes.
- @details Reads `git remote -v`, prioritizes `origin` fetch URL, then other fetch remotes, then non-fetch entries, and returns the first parseable github.com owner/repository pair. If the first inspection fails outside the repository root context, retries once from `REPO_ROOT`.
- @return Tuple `(owner, repository)` resolved from active remotes.
- @throws ValueError If no github.com remote URL can be parsed from `git remote -v`.
- @throws ReqError If git remote inspection cannot execute successfully.

### fn `def resolve_pypi_latest_version_url() -> str` (L1451-1460)
- @brief Resolve the PyPI JSON API URL for latest-version resolution.
- @details Returns the static endpoint derived from the PyPI project `cli-usereq`.
- @return {str} Fully-qualified URL `https://pypi.org/pypi/cli-usereq/json`.
- @satisfies SRS-430

### fn `def fetch_pypi_latest_version(` (L1461-1462)

### fn `def fetch_github_latest_version(` (L1498-1501)
- @brief Fetch the latest published version of `cli-usereq` from the PyPI JSON API.
- @details Issues `GET https://pypi.org/pypi/cli-usereq/json` with JSON `Accept` headers,
parses `info.version`, and normalizes the value through `normalize_release_tag`.
Complexity: O(1). Side effects: one HTTP request.
- @param timeout_seconds {float} Timeout for the HTTP GET request.
- @return {Optional[str]} Normalized latest version string; None when `info.version` is
absent or not a non-empty string.
- @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
- @throws {urllib.error.URLError} On network-level failures.
- @throws {TimeoutError} When the request exceeds `timeout_seconds`.
- @throws {json.JSONDecodeError} When the response body is not valid JSON.
- @satisfies SRS-430, SRS-442

### fn `def format_unix_timestamp_utc(timestamp_seconds: int) -> str` (L1540-1552)
- @brief Fetch the latest GitHub release version from the GitHub latest-release API.
- @brief Convert a Unix timestamp into a UTC human-readable string.
- @details Issues `GET https://api.github.com/repos/Ogekuri/CLI-useReq/releases/latest` with
GitHub JSON `Accept` headers and parses `tag_name`. The endpoint answers with the latest
tagged release independently of the branch holding the tag. Normalized output feeds the
`--ver`/`--version` display (SRS-441, SRS-442); raw output feeds the `--upgrade --develop`
tag resolution (SRS-451). The startup release-check never calls this function (SRS-430).
Complexity: O(1). Side effects: one HTTP request.
- @details Implements deterministic UTC conversion for release-check idle-state persistence.
- @param timeout_seconds {float} Timeout for the HTTP GET request.
- @param raw_tag {bool} When True, return the raw `tag_name` value with its optional
`v` prefix preserved; when False, normalize through `normalize_release_tag`.
- @param timestamp_seconds Unix timestamp in seconds.
- @return {Optional[str]} Latest GitHub release tag: raw whitespace-stripped `tag_name` when
`raw_tag` is True, `v`-prefix-stripped otherwise; None when `tag_name` is absent or not a
non-empty string.
- @return UTC datetime string in ISO-like `YYYY-MM-DDTHH:MM:SSZ` format.
- @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
- @throws {urllib.error.URLError} On network-level failures.
- @throws {TimeoutError} When the request exceeds `timeout_seconds`.
- @throws {json.JSONDecodeError} When the response body is not valid JSON.
- @satisfies SRS-442, SRS-451

### fn `def get_release_check_idle_file_path(` (L1553-1554)

### fn `def cleanup_release_check_idle_state_cache(` (L1571-1572)
- @brief Resolve idle-state file path for startup release-check throttling.
- @details Builds the path using the effective home directory returned by `Path.home()`.
- @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
- @return Absolute path `$HOME/.cache/<program_name>/check_version_idle-time.json`.
- @satisfies SRS-345

### fn `def read_release_check_idle_state(file_path: Path) -> dict[str, int | str] | None` (L1595-1659)
- @brief Delete release-check idle-state file and remove empty cache directory.
- @brief Read and validate release-check idle-state JSON.
- @details Deletes `$HOME/.cache/<program_name>/check_version_idle-time.json` when present; removes `$HOME/.cache/<program_name>` only when it exists and has no remaining entries.
- @details Validates required keys `last_success_timestamp`, `last_success_human_readable_timestamp`, `idle_until_timestamp`, and `idle_until_human_readable_timestamp`; timestamps are normalized to integers.
- @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
- @param file_path Absolute idle-state JSON path under `$HOME`.
- @return Normalized idle-state dictionary or None when file does not exist.
- @throws OSError If filesystem operations fail.
- @throws OSError If file read fails.
- @throws json.JSONDecodeError If file content is not valid JSON.
- @throws ValueError If required keys are missing or value types are invalid.
- @satisfies SRS-346

### fn `def should_execute_release_check(` (L1660-1662)

### fn `def parse_retry_after_seconds(` (L1681-1683)
- @brief Decide whether startup release-check should execute in current invocation.
- @details Executes release-check when state is missing and skips only while the persisted `idle_until_timestamp` is greater than the current timestamp.
- @param idle_state Parsed idle-state payload or None when unavailable.
- @param now_timestamp Current Unix timestamp in seconds.
- @return True when release-check must execute; False when still in idle window.
- @satisfies SRS-348

### fn `def write_release_check_idle_state_payload(` (L1713-1716)
- @brief Parse an HTTP `Retry-After` header value into non-negative seconds.
- @details Supports integer-second values and HTTP-date values; HTTP-date values are converted to a delta from `now_timestamp`.
- @param retry_after_header Raw `Retry-After` header value.
- @param now_timestamp Current Unix timestamp in seconds.
- @return Retry delay in seconds when parsing succeeds; otherwise None.

### fn `def write_release_check_idle_state(` (L1743-1746)
- @brief Persist canonical release-check idle-state payload to disk.
- @details Serializes both numeric and UTC human-readable timestamps for the success instant and the idle-until instant.
- @param file_path Absolute idle-state JSON path.
- @param last_success_timestamp Unix timestamp of the last successful release-check.
- @param idle_until_timestamp Unix timestamp until startup release-check remains disabled.
- @throws OSError If file write fails.

### fn `def write_failed_release_check_idle_state(` (L1765-1769)
- @brief Persist release-check idle-state after a successful remote check.
- @details Computes `idle_until_timestamp = now_timestamp + idle_delay_seconds` and persists canonical idle-state keys.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Successful check timestamp in seconds.
- @param idle_delay_seconds Fixed idle-delay length in seconds.
- @throws OSError If file write fails.
- @satisfies SRS-349

### fn `def persist_failed_release_check_idle_state(` (L1797-1801)
- @brief Persist idle-state after a startup release-check failure.
- @details Computes `idle_until_timestamp = now + idle_delay_seconds`, rewrites the canonical idle-state payload on every failure, and preserves the previous successful timestamp when available.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Current Unix timestamp in seconds.
- @param idle_state Existing parsed idle-state payload or None.
- @param idle_delay_seconds Fixed failure idle-delay length in seconds.
- @throws OSError If file write fails.
- @satisfies SRS-350, SRS-351

### fn `def maybe_notify_newer_version(` (L1827-1828)
- @brief Persist failure idle-state and report write failures.
- @details Delegates failure idle-state persistence to `write_failed_release_check_idle_state(...)`; converts `OSError` into the standard bright-red stderr diagnostic without swallowing the original release-check failure.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Current Unix timestamp in seconds.
- @param idle_state Existing parsed idle-state payload or None.
- @param idle_delay_seconds Fixed failure idle-delay length in seconds.
- @return {None} Function return value.
- @satisfies SRS-350, SRS-351

### fn `def ensure_doc_directory(` (L1957-1958)
- @brief Executes idle-gated online PyPI version check and prints bright colored status messages.
- @details Reads idle-state from `$HOME/.cache/usereq/check_version_idle-time.json`, skips remote requests when idle window is active unless startup context enables `FORCE_ONLINE_RELEASE_CHECK`, fetches the latest version from the PyPI JSON API (SRS-430) when due, compares versions, prints a bright-green update message only for newer versions, persists a 3600-second idle-delay after successful HTTP/JSON validation, prints bright-red diagnostics on every failure, rewrites idle-state JSON on every failure, uses an 86400-second idle-delay for `HTTPError`, `URLError`, and `TimeoutError`, and uses the default 3600-second idle-delay for other release-check failures.
- @param timeout_seconds Time to wait for the version check response.
- @return {Optional[str]} The fetched PyPI latest version on successful validation; None when the check is idle-gated or fails.
- @satisfies SRS-345, SRS-348, SRS-349, SRS-350, SRS-351, SRS-430

### fn `def ensure_test_directory(` (L1987-1988)
- @brief Resolve and validate docs directory path under project base.
- @details Normalizes input path against project base, enforces in-repository containment, and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @param path {str} Candidate docs directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @return {None} Function return value.
- @throws {ReqError} Raised when path escapes project base or resolves to a file.
- @satisfies SRS-359, SRS-363

### fn `def ensure_src_directory(` (L2017-2018)
- @brief Resolve and validate tests directory path under project base.
- @details Normalizes input path against project base, enforces in-repository containment, and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @param path {str} Candidate tests directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @return {None} Function return value.
- @throws {ReqError} Raised when path escapes project base or resolves to a file.
- @satisfies SRS-361, SRS-363

### fn `def make_relative_if_contains_project(path_value: str, project_base: Path) -> str` (L2047-2088)
- @brief Resolve and validate source directory path under project base.
- @brief Normalizes the path relative to the project root when possible.
- @details Normalizes input path against project base, enforces in-repository containment, and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @details Handles cases where the path includes the project directory name redundantly.
- @param path {str} Candidate source directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @param path_value The input path string.
- @param project_base The base path of the project.
- @return {None} Function return value.
- @return The normalized relative path string.
- @throws {ReqError} Raised when path escapes project base or resolves to a file.
- @satisfies SRS-362, SRS-363

### fn `def resolve_absolute(normalized: str, project_base: Path) -> Path | None` (L2089-2104)
- @brief Resolves the absolute path starting from a normalized value.
- @details Implements the resolve_absolute function behavior with deterministic control flow.
- @param normalized The normalized relative path string.
- @param project_base The project root path.
- @return Absolute Path object or None if normalized is empty.

### fn `def resolve_git_root(target_path: Path) -> Path` (L2105-2133)
- @brief Resolve the git repository root for a given path.
- @param target_path Absolute path that must be inside a git repository.
- @return Absolute path to the git repository root.
- @throws ReqError If the path is not inside a git repository.
- @satisfies SRS-305, SRS-306

### fn `def sanitize_branch_name(branch: str) -> str` (L2134-2143)
- @brief Replace characters incompatible with Linux or Windows paths in a branch name.
- @param branch Raw git branch name.
- @return Sanitized string with incompatible characters replaced by `-`.
- @satisfies SRS-319

### fn `def validate_wt_name(wt_name: str) -> bool` (L2144-2155)
- @brief Validate that a worktree/branch name contains only valid directory characters.
- @param wt_name Candidate worktree name.
- @return True if valid, False if invalid characters are present.
- @satisfies SRS-321

### fn `def _project_payload_missing_defaults(raw: Mapping[str, Any]) -> bool` `priv` (L2156-2185)
- @brief Detect whether a project-local raw payload omits any canonical hardcoded default.
- @details Checks `PROJECT_CONFIG_KEYS` (`docs-dir`, `tests-dir`, `src-dir`, `static-check`) and verifies that every canonical language in `DEFAULT_STATIC_CHECK` exists inside `"static-check"` as a mapping with both `"enabled"` and `"checkers"` (SRS-771, SRS-791, SRS-798, SRS-799). Complexity: O(L) over 20 canonical languages. Side effects: none.
- @param raw {Mapping[str, Any]} Raw JSON object read from `<prj-base>/.usereq.conf`.
- @return {bool} True when at least one canonical project parameter or language field is absent.
- @satisfies SRS-771, SRS-791, SRS-798, SRS-799

### fn `def _merge_project_static_check(` `priv` (L2186-2187)

### fn `def _sync_project_payload(` `priv` (L2214-2217)
- @brief Merge validated stored `"static-check"` language entries onto packaged defaults.
- @details Seeds from `default_static_check_map()` (all 20 canonical languages, SRS-424)
and overlays each stored language object in `raw_sc`: omitted `"checkers"` inherits the
language's packaged default and omitted `"enabled"` derives `"enable"` when non-empty
else `"disable"` (SRS-791). Complexity: O(L + E). Side effects: none.
- @param raw_sc {Optional[Mapping[str, Any]]} Validated stored `"static-check"` mapping or None.
- @return {dict[str, dict[str, Any]]} Complete per-language static-check mapping.
- @satisfies SRS-424, SRS-781, SRS-791

### fn `def load_full_config(project_base: Path) -> dict` (L2275-2290)
- @brief Load ALL parameters stored in `<prj-base>/.usereq.conf`, backfilling missing defaults.
- @details Reads `<project_base>/.usereq.conf`, validates stored structure, persists any missing hardcoded project defaults without altering pre-existing values or rewriting complete files (SRS-771, SRS-798, SRS-799), and returns the full dictionary including unknown keys (SRS-310, SRS-789). Complexity: O(K + L + E). Side effects: at most one atomic write when defaults are missing.
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {dict} Full dictionary of every key-value pair in `<project_base>/.usereq.conf`.
- @throws {ReqError} Exit 11 on invalid JSON/non-object/write failure; exit 1 on `static-check` schema error.
- @satisfies SRS-310, SRS-768, SRS-771, SRS-789, SRS-798, SRS-799

### fn `def save_config(` (L2291-2297)

### fn `def update_directory_config(` (L2333-2337)
- @brief Persist directory and static-check parameters in the project-local configuration file.
- @details Read-modify-write of `<prj-base>/.usereq.conf`: replaces `docs-dir`, `tests-dir`,
`src-dir`, and `static-check` (when supplied), preserves every other stored
project-scoped key and unknown key, and persists all canonical project defaults
including all 20 `static-check` languages without omitting default-equal values
(SRS-768, SRS-769, SRS-770, SRS-798). `providers` (when truthy) is written to
`~/.config/cli-usereq/config.json`. `--prj-base` and `--git-base` are never written
(SRS-394). Complexity: O(K + L + E). Side effects: atomic configuration file write(s).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param doc_dir_value Project-relative docs directory value.
- @param test_dir_value Project-relative tests directory value.
- @param src_dir_values Ordered project-relative source directory values.
- @param static_check_config Optional dict of static-check config to persist under key
`"static-check"`; preserved unchanged when falsy (or filled from packaged defaults when absent).
- @param providers Optional list of provider names to persist under the `"providers"`
key of the user-global file (SRS-279).
- @return {None} Function return value.
- @throws ReqError If a configuration file holds invalid JSON or the atomic write fails.
- @satisfies SRS-279, SRS-288, SRS-394, SRS-768, SRS-769, SRS-770, SRS-798

### fn `def load_config(project_base: Path | None) -> dict[str, str | list[str]]` (L2365-2420)
- @brief Persist one or more directory configuration keys while preserving unrelated keys.
- @brief Loads directory parameters from the project-local configuration file.
- @details Loads the existing raw payload of `<prj-base>/.usereq.conf` when present,
replaces only the supplied directory keys, fills missing canonical project defaults,
and atomically writes the complete project configuration without omitting default-equal
values (SRS-394, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-798).
Complexity: O(K + L + E). Side effects: atomic project-local file write.
- @details Reads `<prj-base>/.usereq.conf`; when `project_base` is None, every key falls back to its in-memory default (`usereq/docs`, `tests`, `src`) (SRS-359, SRS-361, SRS-362). When `project_base` is provided, validates present directory values first so invalid files fail with `ReqError` exit 11 without mutation (SRS-799), then persists any missing hardcoded project defaults into `<prj-base>/.usereq.conf` without altering pre-existing values (SRS-771, SRS-798). Present values are normalized via `normalize_relative_dir` (SRS-788). Project-scoped keys are never read from the user-global file (SRS-388) and `--prj-base`/`--git-base` are never read from any file (SRS-394). Complexity: O(K + L + E + s). Side effects: filesystem read and at most one atomic write when defaults are missing.
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param docs_dir_value Project-relative docs directory value, or None to keep current.
- @param tests_dir_value Project-relative tests directory value, or None to keep current.
- @param src_dir_values Ordered project-relative source directory values, or None to keep current.
- @param project_base {Optional[Path]} Absolute project base resolved from `--prj-base`, or None when the caller carries no project context.
- @return {None} Function return value.
- @return {dict[str, str | list[str]]} Normalized `docs-dir`, `tests-dir`, and `src-dir`.
- @throws ReqError If the project-local configuration file holds invalid JSON or the atomic
write fails.
- @throws {ReqError} Exit 11 if the project-local file or any directory value is invalid.
- @satisfies SRS-394, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-798
- @satisfies SRS-359, SRS-361, SRS-362, SRS-388, SRS-394, SRS-771, SRS-788, SRS-798, SRS-799

### fn `def load_static_check_from_config(` (L2421-2424)

### fn `def _static_check_entry_identity(` `priv` (L2463-2464)

### fn `def _backfill_missing_global_defaults(config_path: Path, payload: dict | None) -> None` `priv` (L2487-2524)
- @brief Build the canonical identity tuple for one static-check entry.
- @brief Persist missing global-scoped defaults without altering valid pre-existing values.
- @details Identity is defined strictly by language, module, cmd, and params.
Unknown/additional keys in ``entry`` are ignored; ``params`` is normalized
to a tuple preserving order, and non-list params are treated as empty.
- @details Writes `~/.config/cli-usereq/config.json` atomically with trailing `\n` when the file is absent or lacks any canonical global key (`providers`, `auto-install`), keeping pre-existing valid values intact and skipping rewrites when every canonical global key is already present or when a stored canonical value fails type validation (SRS-387, SRS-531, SRS-787, SRS-798, SRS-799). Complexity: O(P) over P stored providers. Side effects: at most one atomic user-global configuration file write.
- @param canonical_lang Canonical language key that owns the entry.
- @param entry Static-check entry mapping loaded from config or parsed from CLI.
- @param config_path {Path} Absolute user-global configuration file path.
- @param payload {Optional[dict]} Parsed JSON object when the file exists, or None if absent.
- @return Tuple ``(canonical_lang, module, cmd, params_tuple)``.
- @return {None} Function return value.
- @satisfies SRS-301
- @satisfies SRS-387, SRS-531, SRS-787, SRS-798, SRS-799

### fn `def load_persisted_providers() -> list[str]` (L2525-2572)
- @brief Load persisted provider names from the user-global configuration file.
- @details Reads the ``"providers"`` key from `~/.config/cli-usereq/config.json` (SRS-064, SRS-279). When the file is absent or is a valid JSON object omitting any canonical global key (`providers`, `auto-install`), persists missing hardcoded defaults atomically without altering pre-existing valid values or unreadable/invalid files (SRS-387, SRS-531, SRS-787, SRS-798, SRS-799). When every canonical global key is already present, the file is never rewritten (SRS-799). Foreign entries (non-string values or unknown provider names) are dropped with one English stderr warning each; returns `[]` on any read or parse error rather than raising. Complexity: O(P) over P stored provider tokens. Side effects: at most one atomic write when global defaults are missing.
- @return {list[str]} List of valid provider names; empty list if key is missing, config is unreadable, or no persisted entry is a valid provider name.
- @see SRS-279, SRS-064, SRS-416, SRS-419
- @satisfies SRS-064, SRS-279, SRS-798, SRS-799

### fn `def _read_config_payload() -> dict` `priv` (L2573-2594)
- @brief Read the raw user-global configuration payload without key filtering.
- @details Single read path for global-scoped configuration commands performing read-modify-write updates (SRS-279, SRS-288, SRS-387, SRS-413, SRS-420). Only `providers` and `auto-install` are global-scoped (SRS-774).
- @return {dict} Raw JSON dictionary; empty dict when the file is absent or is not an object.
- @throws {ReqError} Raised when the file exists but holds invalid JSON (exit code 11).
- @satisfies SRS-288, SRS-387

### fn `def _write_config_payload(payload: dict) -> None` `priv` (L2595-2621)
- @brief Write the user-global configuration payload filtered to global-scoped keys.
- @details Creates missing parent directories on first write (SRS-387), always persists all canonical global keys (`providers` defaulting to `[]` and `auto-install` defaulting to `DEFAULT_AUTO_INSTALL` when absent), writes atomically with trailing `\n` via `config_cli.write_config` (SRS-531, SRS-787), never writes `--prj-base`/`--git-base` (SRS-394), and drops every project-scoped key (SRS-288, SRS-769, SRS-798). Complexity: O(P) over P providers. Side effects: atomic user-global config file write.
- @param payload {dict} Full payload; only `GLOBAL_CONFIG_KEYS` entries are written.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 if the atomic write fails.
- @satisfies SRS-288, SRS-387, SRS-394, SRS-420, SRS-531, SRS-769, SRS-787, SRS-798

### fn `def _read_project_payload(project_base: Path) -> dict` `priv` (L2622-2650)
- @brief Read the raw project-local configuration payload without key filtering.
- @details Single read path for project-scoped configuration commands performing read-modify-write updates (SRS-310, SRS-398, SRS-399, SRS-400, SRS-401, SRS-414).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {dict} Raw JSON dictionary stored in `<project_base>/.usereq.conf`; empty dict when the file is absent (SRS-771).
- @throws {ReqError} Raised when the file holds invalid JSON or is not a JSON object (exit code 11).
- @satisfies SRS-310, SRS-768, SRS-771

### fn `def _write_project_payload(project_base: Path, payload: dict) -> None` `priv` (L2651-2672)
- @brief Write the complete project-local configuration payload with all canonical defaults.
- @details Delegates to `config_cli.write_project_config`: persists all canonical project defaults without omitting default-equal values or deleting the file (SRS-768, SRS-770, SRS-798), preserves unknown keys (SRS-789), and never persists `--prj-base`/`--git-base` (SRS-394).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param payload {dict} Resulting payload; all `PROJECT_CONFIG_KEYS` entries (including default-equal values and all 20 `static-check` languages) plus preserved unknown keys are persisted.
- @return {None} Function return value.
- @throws {ReqError} Raised when the existing file is unreadable or the atomic write fails (exit code 11); the original file is preserved.
- @satisfies SRS-394, SRS-768, SRS-769, SRS-770, SRS-789, SRS-798

### fn `def load_auto_install_enabled() -> bool` (L2673-2698)
- @brief Resolve the persisted auto-install flag with enabled default.
- @details `auto-install` defaults to enabled; unreadable or invalid configuration falls back to the default without mutation (SRS-420, SRS-421, SRS-799). When the global config file is absent or omits canonical global keys, missing hardcoded defaults are persisted atomically while preserving pre-existing valid values (SRS-798, SRS-799). Complexity: O(P) over P stored providers. Side effects: at most one atomic write when global defaults are missing.
- @return {bool} True unless the configuration stores exactly `false`.
- @satisfies SRS-420, SRS-421, SRS-798, SRS-799

### fn `def apply_enabled_providers(names: list[str]) -> None` (L2699-2728)
- @brief Persist ``--enable PROVIDER`` names replacing the named providers' entries.
- @details Validates every token through `validate_provider_name` (SRS-275, SRS-278), removes all previously persisted entries of the named providers, appends the new names deduplicated in CLI order, and preserves every other provider (SRS-279). No artifact is installed (SRS-276).
- @param names {list[str]} Raw provider name tokens in CLI order.
- @return {None} Function return value.
- @throws {ReqError} Raised on invalid provider tokens with exit code 1 (SRS-278).
- @satisfies SRS-275, SRS-276, SRS-278, SRS-279

### fn `def apply_disabled_providers(names: list[str]) -> None` (L2729-2755)
- @brief Remove the named providers from the persisted `"providers"` array.
- @details Removes every persisted entry of each named provider; absent entries leave the stored list unchanged; when emptied, persists `"providers": []` rather than removing the key (SRS-413, SRS-798). Complexity: O(P). Side effects: atomic user-global config write.
- @param names {list[str]} Provider names supplied via `--disable`.
- @return {None} Function return value.
- @throws {ReqError} Raised on unknown provider tokens with exit code 1 (SRS-422).
- @satisfies SRS-413, SRS-422, SRS-798

### fn `def apply_enable_static_check_specs(project_base: Path, specs: list[str]) -> None` (L2756-2806)
- @brief Persist `--enable-static-check` entries merged onto effective defaults and overrides.
- @details Parses each SPEC (SRS-260), deduplicates within the invocation (SRS-251), validates Command executables (SRS-250, SRS-671), loads effective merged defaults plus stored overrides via `load_static_check_from_config(..., persist_missing=False)` (SRS-424, SRS-781, SRS-782), forces each target language `"enabled"` to `"enable"`, appends only non-duplicate `(language, module, cmd, params)` tuples (SRS-301), preserves unrelated keys (SRS-401, SRS-789), and persists the complete project configuration (including all 20 canonical languages and missing project defaults) to `<prj-base>/.usereq.conf` in one atomic write (SRS-248, SRS-768, SRS-770, SRS-798). Complexity: O(S + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @param specs {list[str]} Raw SPEC strings in CLI order.
- @return {None} Function return value.
- @throws {ReqError} Exit 1 on invalid language/module, missing executable, or schema error; exit 11 on malformed `.usereq.conf`.
- @satisfies SRS-248, SRS-250, SRS-251, SRS-301, SRS-415, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798

### fn `def apply_disable_static_check_specs(project_base: Path, specs: list[str]) -> None` (L2807-2867)
- @brief Disable static-check languages or remove specific checker entries.
- @details Validates every SPEC before mutating storage (SRS-422). Loads effective merged defaults plus stored overrides via `load_static_check_from_config(..., persist_missing=False)` (SRS-424, SRS-781). Bare `LANG` sets the language object to `{"enabled": "disable", "checkers": []}`; `LANG=SPEC` removes matching identity tuples and sets `"enabled"` to `"disable"` when the language's `"checkers"` list becomes empty (SRS-414). Writes through `_write_project_payload` so the complete project configuration (all 20 languages, missing project defaults, and preserved unrelated/unknown keys) is persisted atomically (SRS-401, SRS-768, SRS-769, SRS-770, SRS-789, SRS-798). Complexity: O(S + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @param specs {list[str]} SPEC strings (`LANG` or `LANG=MODULE[,CMD[,PARAM...]]`).
- @return {None} Function return value.
- @throws {ReqError} Exit 1 on unknown language/module or schema violation; exit 11 on malformed `.usereq.conf`.
- @satisfies SRS-414, SRS-415, SRS-422, SRS-424, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798

### fn `def apply_reset_static_check(project_base: Path) -> None` (L2868-2889)
- @brief Reset all static-check language configurations in `<prj-base>/.usereq.conf` to packaged defaults.
- @details Reads `<prj-base>/.usereq.conf` (empty dict if absent; exit 11 on malformed JSON without mutation, SRS-790, SRS-799), replaces the entire `"static-check"` section with `default_static_check_map()` covering all 20 canonical languages with `"enabled": "enable"` and packaged default `"checkers"` (SRS-424, SRS-742), preserves pre-existing non-`static-check` keys (`docs-dir`, `tests-dir`, `src-dir`, and unknown keys, SRS-743, SRS-789), and persists the complete project configuration including missing canonical project defaults atomically with trailing `\n` (SRS-744, SRS-768, SRS-770, SRS-787, SRS-798). Complexity: O(K + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 on malformed `.usereq.conf` or atomic write failure.
- @satisfies SRS-415, SRS-424, SRS-741, SRS-742, SRS-743, SRS-744, SRS-768, SRS-769, SRS-770, SRS-772, SRS-787, SRS-789, SRS-798

### fn `def apply_auto_install_config(enabled: bool) -> None` (L2890-2906)
- @brief Persist the auto-install enabled flag in the user-global configuration file.
- @details Read-modify-write of `~/.config/cli-usereq/config.json` preserving all unrelated global-scoped keys and persisting missing canonical global defaults (SRS-288, SRS-420, SRS-798). Complexity: O(P) over P stored providers. Side effects: one atomic global configuration write.
- @param enabled {bool} Value persisted under `"auto-install"`.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 if the global config is invalid JSON or cannot be written.
- @satisfies SRS-288, SRS-420, SRS-798

### fn `def _is_provider_config_command(args: Namespace) -> bool` `priv` (L2907-2927)
- @brief Check if args request a provider, static-check, or auto-install configuration command.
- @details Provider and auto-install configuration commands only update `~/.config/cli-usereq/config.json`; static-check configuration commands update `<prj-base>/.usereq.conf` and never install artifacts (SRS-276, SRS-413, SRS-414, SRS-415, SRS-420, SRS-741..SRS-744, SRS-769). Complexity: O(1). Side effects: none.
- @param args {Namespace} Parsed CLI namespace.
- @return {bool} True when any configuration flag is present.

### fn `def run_config_commands(args: Namespace) -> None` (L2928-2964)
- @brief Apply every provider, static-check, and auto-install configuration command.
- @details Application order: `--enable`, `--disable`, `--enable-static-check`, `--disable-static-check`, `--reset-static-check`, `--enable-auto-install`, `--disable-auto-install`; each step persists immediately (SRS-275, SRS-413, SRS-414, SRS-420, SRS-741..SRS-744). The static-check steps resolve the mandatory `--prj-base` before any mutation and write `<prj-base>/.usereq.conf` (SRS-415, SRS-772). Complexity: O(P + S + L + E). Side effects: updates global or project config.
- @param args {Namespace} Parsed CLI namespace carrying the configuration flag values.
- @return {None} Function return value.
- @throws {ReqError} If a static-check flag is present and `--prj-base` is absent or invalid.
- @satisfies SRS-275, SRS-276, SRS-413, SRS-414, SRS-415, SRS-420, SRS-741, SRS-742, SRS-743, SRS-744, SRS-772

### fn `def _non_symlink_regular_files(directory: Path) -> list[Path]` `priv` (L2965-2987)
- @brief List non-hidden regular files in one directory without following symbolic links.
- @details Scans ``directory`` with ``os.scandir`` and ``follow_symlinks=False`` so symbolic-link entries are never followed or resolved: symlinked files, symlinked subdirectories, and broken links are excluded, and only entries whose own inode is a regular file are kept (SRS-504). Hidden names starting with ``.`` are excluded. When ``directory`` is itself a symbolic link or is absent, returns an empty list so callers apply their absent-directory fallback instead of reading through the link.
- @param directory {Path} Absolute directory to enumerate.
- @return {list[Path]} Sorted paths of non-symlink regular files.
- @satisfies SRS-504

### fn `def generate_guidelines_file_list() -> str` (L2988-3008)
- @brief Build the `%%GUIDELINES_FILES%%` substitution payload from GUIDELINES_DIR.
- @details Enumerates non-hidden non-symlink regular files in :func:`guidelines_dir` (packaged `resources/guidelines` of the running installation, SRS-360) in deterministic sorted order without following symbolic links (SRS-504) and renders each as a backticked home-relative path (SRS-402). When the directory is absent, symlinked, or empty, renders the home-relative directory itself with a trailing slash.
- @return {str} Comma-separated backticked home-relative paths, or the directory fallback.
- @satisfies SRS-403, SRS-504

### fn `def generate_guidelines_file_names() -> list[str]` (L3009-3023)
- @brief List the bare guideline file names reported after installation.
- @details Returns one bare file name per non-hidden non-symlink regular file in :func:`guidelines_dir` (packaged `resources/guidelines` of the running installation) without following symbolic links (SRS-504, SRS-516); names carry no directory components, and an absent, symlinked, or empty directory yields an empty list.
- @return {list[str]} Bare guideline file names in deterministic sorted order.
- @satisfies SRS-360, SRS-513, SRS-516

### fn `def generate_templates_file_names() -> list[str]` (L3024-3036)
- @brief List the bare template file names reported after installation.
- @details Returns one bare file name per non-hidden non-symlink regular file in :func:`templates_dir` (packaged `resources/templates` of the running installation) without following symbolic links (SRS-516); names carry no directory components, and an absent, symlinked, or empty directory yields an empty list.
- @return {list[str]} Bare template file names in deterministic sorted order.
- @satisfies SRS-498, SRS-514, SRS-516

### fn `def _print_resource_report() -> None` `priv` (L3037-3058)
- @brief Print the compact post-installation packaged-resource report.
- @details Prints the home-relative lexical guidelines directory path ending with `/`, then one comma-separated line of bare guideline file names (SRS-513), then the home-relative lexical templates directory path ending with `/`, then one comma-separated line of bare template file names (SRS-514). Every printed path is composed lexically without resolving symbolic links (SRS-515); an empty enumeration emits no file-name line (SRS-516).
- @return {None} Function return value.
- @satisfies SRS-513, SRS-514, SRS-515, SRS-516

### fn `def ensure_relative(value: str, name: str, code: int) -> None` (L3059-3074)
- @brief Validates that the path is not absolute and raises an error otherwise.
- @details Implements the ensure_relative function behavior with deterministic control flow.
- @param value Input parameter `value`.
- @param name Input parameter `name`.
- @param code Input parameter `code`.
- @return {None} Function return value.

### fn `def apply_replacements(text: str, replacements: Mapping[str, str]) -> str` (L3075-3087)
- @brief Returns text with token replacements applied.
- @details Implements the apply_replacements function behavior with deterministic control flow.
- @param text Input parameter `text`.
- @param replacements Input parameter `replacements`.
- @return {str} Function return value.

### fn `def write_text_file(dst: Path, text: str) -> None` (L3088-3099)
- @brief Writes text to disk, ensuring the destination folder exists.
- @details Implements the write_text_file function behavior with deterministic control flow.
- @param dst Input parameter `dst`.
- @param text Input parameter `text`.
- @return {None} Function return value.

### fn `def copy_with_replacements(` (L3100-3101)

### fn `def extract_frontmatter(content: str) -> tuple[str, str]` (L3116-3129)
- @brief Copies a file substituting the indicated tokens with their values.
- @brief Extracts front matter and body from Markdown.
- @details Implements the copy_with_replacements function behavior with deterministic control flow.
- @details Implements the extract_frontmatter function behavior with deterministic control flow.
- @param src Input parameter `src`.
- @param dst Input parameter `dst`.
- @param replacements Input parameter `replacements`.
- @param content Input parameter `content`.
- @return {None} Function return value.
- @return {tuple[str, str]} Function return value.

### fn `def extract_frontmatter_entry(frontmatter: str, key: str) -> str` (L3130-3161)
- @brief Extract the verbatim text block of one top-level front matter entry.
- @details Scans `frontmatter` line by line for the first line whose leading token equals `key` at column zero (`^<key>\\s*:`), so a key nested inside another mapping never matches. The block spans the matched line plus every following line that is blank or indentation-prefixed (the nested mapping body); trailing blank lines are dropped, so a `version: "0.39.0"` scalar and a `compatibility:` mapping block both return as written in the prompt (SRS-752, SRS-753). Complexity: O(L) over L front matter lines. Side effects: none (pure text extraction).
- @param frontmatter {str} YAML front matter text without the `---` delimiters.
- @param key {str} Top-level entry key such as `version` or `compatibility`.
- @return {str} Verbatim entry block without a trailing newline; empty string when the top-level key is absent (SRS-754).
- @satisfies SRS-752, SRS-753, SRS-754

### fn `def _version_text(value: object) -> str` `priv` (L3162-3172)
- @brief Normalize one parsed YAML version scalar to a stripped string.
- @details None resolves to an empty string and every other value resolves to its whitespace-stripped string form (SRS-759). Complexity: O(1). Side effects: none.
- @param value {object} Parsed YAML scalar or None.
- @return {str} Stripped version text; empty string when the value is absent.

### fn `def read_skill_version_pair(frontmatter: str) -> tuple[str, str]` (L3173-3198)
- @brief Read the `version` and `compatibility.cli-usereq` string values of one front matter.
- @details Parses `frontmatter` with `yaml.safe_load`; a YAML error or a non-mapping payload resolves to an empty pair, a non-mapping `compatibility` value resolves the cli-usereq element to an empty string, and absent keys resolve the affected element to an empty string, so absent installed and expected values compare equal (SRS-759). Complexity: O(L) over L front matter lines. Side effects: none.
- @param frontmatter {str} YAML front matter text without the `---` delimiters.
- @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair holding the stripped `version` and `compatibility.cli-usereq` values; each element is empty when absent.
- @satisfies SRS-759

### fn `def format_skill_version_pair(prompt_version: str, cli_version: str) -> str` (L3199-3210)
- @brief Render one `<version> (cli-usereq <version>)` cell of the `check` table.
- @details Each empty value renders as `-` (SRS-761). Complexity: O(1). Side effects: none.
- @param prompt_version {str} Prompt `version` value; empty when absent.
- @param cli_version {str} `compatibility.cli-usereq` value; empty when absent.
- @return {str} Rendered pair such as `0.39.0 (cli-usereq 0.76.12)`.
- @satisfies SRS-761

### fn `def extract_purpose_first_bullet(body: str) -> str` (L3211-3235)
- @brief Returns the first bullet of the Purpose section.
- @details Implements the extract_purpose_first_bullet function behavior with deterministic control flow.
- @param body Input parameter `body`.
- @return {str} Function return value.

### fn `def _extract_section_text(body: str, section_name: str) -> str` `priv` (L3236-3263)
- @brief Extracts and collapses the text content of a named ## section.
- @details Scans `body` line by line for a heading matching `## <section_name>` (case-insensitive). Collects all subsequent non-empty lines until the next `##`-level heading (or end of string). Strips each line, joins with a single space, and returns the collapsed single-line result.
- @param[in] body str -- Full prompt body text (after front matter removal).
- @param[in] section_name str -- Target section name without `##` prefix (case-insensitive match).
- @return str -- Single-line collapsed text of the section; empty string if section absent or empty.

### fn `def extract_skill_description(frontmatter: str) -> str` (L3264-3282)
- @brief Extracts the usage field from YAML front matter as a single YAML-safe line.
- @details Parses the YAML front matter and returns the `usage` field value with all whitespace normalized to a single line. Returns an empty string if the field is absent.
- @param[in] frontmatter str -- YAML front matter text (without the leading/trailing `---` delimiters).
- @return str -- Single-line text of the usage field; empty string if absent.

### fn `def yaml_double_quote_escape(value: str) -> str` (L3283-3292)
- @brief Minimal escape for a double-quoted string in YAML.
- @details Implements the yaml_double_quote_escape function behavior with deterministic control flow.
- @param value Input parameter `value`.
- @return {str} Function return value.

### fn `def list_docs_templates() -> list[Path]` (L3293-3313)
- @brief Returns non-hidden files available in resources/templates.
- @details Implements the list_docs_templates function behavior with deterministic control flow.
- @return Sorted list of file paths under resources/templates.
- @throws ReqError If resources/templates does not exist or has no non-hidden files.
- @satisfies SRS-495

### fn `def find_requirements_template(docs_templates: list[Path]) -> Path` (L3314-3331)
- @brief Returns the packaged Requirements template file.
- @details Implements the find_requirements_template function behavior with deterministic control flow.
- @param docs_templates Runtime template file list from resources/templates.
- @return Path to `Requirements_Template.md`.
- @throws ReqError If `Requirements_Template.md` is not present.
- @satisfies SRS-495

### fn `def ensure_wrapped(target: Path, project_base: Path, code: int) -> None` (L3332-3347)
- @brief Verifies that the path is under the project root.
- @details Implements the ensure_wrapped function behavior with deterministic control flow.
- @param target Input parameter `target`.
- @param project_base Input parameter `project_base`.
- @param code Input parameter `code`.
- @return {None} Function return value.

### fn `def prune_empty_dirs(root: Path) -> None` (L3348-3365)
- @brief Removes empty directories under the specified root.
- @details Implements the prune_empty_dirs function behavior with deterministic control flow.
- @param root Input parameter `root`.
- @return {None} Function return value.

### fn `def remove_generated_resources() -> None` (L3366-3401)
- @brief Removes `req-*` skill artifacts generated by the tool from user-level provider directories.
- @details Loads the persisted `providers` array from the user-global configuration file, resolves each enabled provider user-level skills root via :func:`provider_skills_root`, and deletes only `req-*` skill directories and files. Empty user-level skills roots are pruned afterwards; unrelated user content is never touched (SRS-381, SRS-419). Complexity: O(V * F) over V enabled providers and F entries in each skills root. Side effects: deletes `req-*` skill files/directories and empty skills roots under HOME.
- @return {None} Function return value.
- @throws {ReqError} Raised if a persisted provider name is invalid.
- @satisfies SRS-381, SRS-419

### fn `def _render_simple_table(headers: list[str], rows: list[list[str]]) -> str` `priv` (L3402-3427)
- @brief Render one Unicode box-drawing table from headers and rows.
- @details Pure deterministic formatting used by the `show` subcommand (SRS-416, SRS-417).
- @param headers {list[str]} Column header labels.
- @param rows {list[list[str]]} Cell values per row; every row matches the header count.
- @return {str} Multi-line table with rounded `╭`/`╮`/`╰`/`╯` borders, `│` separators, and the double-line `╞`/`═`/`╪`/`╡` header separator (SRS-636, SRS-637), no ANSI styling.

### fn `def _line(cells: list[str]) -> str` `priv` (L3415-3421)
- @brief Render one Unicode box-drawing table from headers and rows.
- @details Pure deterministic formatting used by the `show` subcommand (SRS-416, SRS-417).
- @param headers {list[str]} Column header labels.
- @param rows {list[list[str]]} Cell values per row; every row matches the header count.
- @return {str} Multi-line table with rounded `╭`/`╮`/`╰`/`╯` borders, `│` separators, and the double-line `╞`/`═`/`╪`/`╡` header separator (SRS-636, SRS-637), no ANSI styling.

- var `AUDIT_STATIC_CHECK_WRAP_WIDTH = 120` (L3428)
### fn `def _wrap_audit_static_check_cell(value: str) -> list[str]` `priv` (L3431-3455)
- @brief Wrap one audit-table Static-Check cell payload into physical cell lines.
- @details Splits on explicit newlines first, then wraps every segment at AUDIT_STATIC_CHECK_WRAP_WIDTH display characters with ``break_long_words=True`` and ``break_on_hyphens=False`` so very long checker command lines split onto two or more physical cell lines while no physical line exceeds the width limit (SRS-734). Empty payloads resolve to one empty line. Complexity: O(n) over the payload length. Side effects: none (pure formatting).
- @param value {str} Complete checker command label rendered per SRS-627.
- @return {list[str]} Physical cell lines, each at most AUDIT_STATIC_CHECK_WRAP_WIDTH characters.
- @satisfies SRS-734

### fn `def _render_wrapped_table(` `priv` (L3456-3457)

### fn `def _physical_lines(cells: list[list[str]], height: int) -> list[str]` `priv` (L3483-3492)
- @brief Render one Unicode box-drawing table whose cells span multiple physical lines.
- @details Column widths derive from the maximum line length of every header and wrapped
cell; each logical row expands to the maximum wrapped cell line count with left-aligned
padding and empty filler lines for shorter cells, and borders use the rounded-corner
plus double-line header separator style (SRS-636, SRS-637). The table body emits no
inter-row separator lines between content rows: content rows are separated only by the
header separator above the first row and the bottom border below the last row (SRS-625).
Used by the `audit` subcommand so wrapped
`Static-Check` command lines keep the `Language` and `Installed` cells vertically
aligned on the first physical line of their logical row (SRS-734).
Complexity: O(R * (C + W)) over R logical rows, C columns, and W wrapped cell lines.
Side effects: none (pure formatting).
- @param headers {list[str]} Column header labels; every header renders on one line.
- @param rows {list[list[list[str]]]} One entry per logical row holding one line list per cell.
- @return {str} Multi-line table ready for printing.
- @satisfies SRS-625, SRS-734, SRS-636, SRS-637

### fn `def _provider_skill_installed(provider: str, skill_name: str) -> bool` `priv` (L3502-3519)
- @brief Detect whether one named skill artifact exists for a provider under HOME.
- @details Per-skill installation-status detection for the `show` `Installation Status` table (SRS-381, SRS-417, SRS-490); unknown providers and absent roots report `False`. Complexity: O(1). Side effects: none (read-only filesystem probe).
- @param provider {str} Provider selector from `{antigravity, claude, codex, copilot, openclaw, opencode, pi}`.
- @param skill_name {str} Skill directory name such as `req-<prompt_name>`.
- @return {bool} True when the skill path exists under the user-level provider skills root.
- @satisfies SRS-381, SRS-417, SRS-490

### fn `def _packaged_prompt_names() -> list[str]` `priv` (L3520-3534)
- @brief List the packaged prompt stem names defining installable skills.
- @details Enumeration source for the `show` `Installation Status` rows (SRS-489); returns an empty list when the packaged prompts directory is absent. Complexity: O(P log P) over P packaged prompts. Side effects: none (read-only).
- @return {list[str]} Sorted prompt file stems under the packaged `resources/prompts` directory.
- @satisfies SRS-489

### fn `def _read_installed_skill_version_pair(skill_file: Path) -> tuple[str, str]` `priv` (L3535-3559)
- @brief Read the version pair recorded in one installed `SKILL.md` front matter.
- @details Reads `skill_file` as UTF-8 and parses its leading front matter; an I/O error, a missing `---` block (`ReqError` from `extract_frontmatter`), or a YAML defect resolves to an empty pair, which never equals a declared expected pair and therefore reports as a version mismatch (SRS-759). Complexity: O(S) over S file bytes. Side effects: none (read-only filesystem probe).
- @param skill_file {Path} Absolute `{skills_root}/req-<prompt_name>/SKILL.md` path.
- @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair; both elements are empty strings when the file or its front matter is unreadable.
- @see read_skill_version_pair
- @satisfies SRS-759

### fn `def collect_skill_check_anomalies(` (L3560-3563)

- var `SKILL_CHECK_TABLE_TITLE = "Skills Check"` (L3624)
- @brief Build the `check` anomaly rows of every packaged prompt and enabled provider pair.
- @details Resolves the expected prompt `version` of each packaged prompt from
`resources/prompts/<prompt_name>.md` (an unreadable prompt resolves to an empty expected
version), then evaluates every pair in prompt-name then provider-name order (SRS-757)
against `{skills_root}/req-<prompt_name>/SKILL.md` under user HOME: a pair whose
`SKILL.md` is not a regular file yields a `MISSING` row whose `Installed` cell is `-`
(SRS-758); a pair whose installed `version` or `compatibility.cli-usereq` differs from
the expected prompt version or `cli_version` yields a `VERSION MISMATCH` row (SRS-759);
a conforming pair yields no row. Every row renders the `Type`, `Name`, `CLI`, `Status`,
`Installed`, and `Expected` cells per SRS-761.
Complexity: O(P * V) filesystem probes over P packaged prompts and V enabled providers.
Side effects: read-only filesystem probes under HOME; no write.
- @param prompt_names {list[str]} Sorted packaged prompt stem names.
- @param enabled_providers {list[str]} Sorted enabled provider names.
- @param cli_version {str} Running cli-usereq version resolved by `load_package_version()`.
- @return {list[list[str]]} Anomaly rows in evaluation order; empty when every skill is
present and conforming.
- @see read_skill_version_pair, format_skill_version_pair, provider_skills_root
- @satisfies SRS-381, SRS-757, SRS-758, SRS-759, SRS-761
- var `SKILL_CHECK_TABLE_COLUMNS = ("Type", "Name", "CLI", "Status", "Installed", "Expected")` (L3627)
- @brief Title of the single table printed by the `check` subcommand (SRS-760)."""
### fn `def run_check(args: Namespace) -> int` (L3631-3674)
- @brief Column headers of the `Skills Check` table in rendering order (SRS-760)."""
- @brief Execute check: report missing and non-conforming installed skills as one table.
- @details Loads the persisted `"providers"` names (SRS-064) and requires at least one enabled provider, raising `ReqError` exit code 4 otherwise (SRS-756); resolves the running cli-usereq version through `load_package_version()` and delegates evaluation to `collect_skill_check_anomalies` over every packaged prompt and enabled provider pair under user HOME (SRS-381, SRS-757, SRS-758, SRS-759); prints one blank line, the `Skills Check` title, then either the anomaly table rendered by `_render_simple_table` or `(none)` (SRS-760, SRS-636, SRS-637). Returns 0 when no anomaly is reported and 1 otherwise (SRS-762). No file is written and no base argument is consumed (SRS-755). Complexity: O(P * V) filesystem probes over P packaged prompts and V enabled providers. Side effects: one stdout report emission.
- @param args {Namespace} Parsed CLI namespace; `check` defines no positional and no base argument (SRS-755).
- @return {int} Process exit code: 0 when every skill is present and conforming, 1 when at least one anomaly is reported.
- @throws {ReqError} If no provider is enabled (exit code 4) or the package version is undeterminable (exit code 6).
- @see collect_skill_check_anomalies, _render_simple_table
- @satisfies SRS-381, SRS-636, SRS-637, SRS-755, SRS-756, SRS-757, SRS-758, SRS-759, SRS-760, SRS-761, SRS-762

### fn `def run_install(args: Namespace) -> None` (L3675-3690)
- @brief Execute install: install or update the persisted providers globally under HOME.
- @details Delegates to :func:`run` (SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448) which requires at least one enabled provider, installs skills strictly under user HOME, and prints the installation summary report (SRS-049). Install performs no project-side operations and does not consume `--prj-base` (SRS-447, SRS-448). Complexity: O(P * V). Side effects: writes user-level skill files and stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If no provider is enabled.
- @satisfies SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448

### fn `def run_uninstall_providers(args: Namespace) -> None` (L3691-3710)
- @brief Execute uninstall: remove user-level skill artifacts of configured providers under HOME.
- @details Requires the user-global configuration file for persisted `"providers"` and removes `req-*` skill artifacts under user HOME (SRS-381, SRS-419). Complexity: O(V * F). Side effects: deletes `req-*` artifacts and empty user-level skills roots under HOME.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If the global configuration file is missing (code 11).
- @satisfies SRS-381, SRS-419

### fn `def run_show(args: Namespace) -> None` (L3711-3817)
- @brief Execute show: print active global/project configuration and user-level skill status tables.
- @details Resolves optional `--prj-base` via :func:`_optional_prj_base` (SRS-773), then prints the `Active Configuration` table (`docs-dir`, `tests-dir`, `src-dir`, `auto-install`), the `Providers` table listing every configurable provider with `CLI`, `Enabled`, and home-relative `Skills Path` columns in alphabetical order (SRS-462, SRS-463, SRS-485, SRS-488), exactly one `Installation Status` table with `Type`, `Name`, `CLI`, `Enabled`, and `Installed` columns probing user HOME per packaged prompt and enabled provider pair ordered by prompt name then provider name (SRS-381, SRS-417, SRS-489, SRS-490, SRS-491), and the enabled `Static Checks` table from `<prj-base>/.usereq.conf` when `--prj-base` is supplied or schema defaults otherwise (SRS-416, SRS-773). Complexity: O(P * V + E). Side effects: stdout table emission.
- @param args {Namespace} Parsed CLI namespace carrying optional `prj_base`.
- @return {None} Function return value.
- @throws {ReqError} If a supplied `--prj-base` is invalid (code 2) or persisted providers/config are invalid.
- @satisfies SRS-381, SRS-416, SRS-417, SRS-462, SRS-463, SRS-485, SRS-488, SRS-489, SRS-490, SRS-491, SRS-773

### fn `def run_audit(args: Namespace) -> None` (L3818-3876)
- @brief Execute audit: audit configured static-check tool installation as a table.
- @details Resolves the optional `--prj-base` through the SRS-395 existence validation when provided and never requires it (SRS-621, SRS-622); loads the static-check entries from `<prj-base>/.usereq.conf` when `--prj-base` is supplied and the SRS-424 default configuration otherwise (SRS-623, SRS-771); audits only `Command` entries through `shutil.which(cmd)` with the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback (SRS-624) and prints exactly one audit table with `Language`, `Static-Check`, and `Installed` columns whose `Static-Check` cells render the complete checker command (`cmd` followed by every `params` element in stored order, SRS-627) wrapped onto subsequent table lines at a maximum display width of 120 characters (SRS-734) and whose `Installed` cells render `yes`/`no` per SRS-643 resolution (SRS-640); the audit table body emits no inter-row separator lines between content rows (SRS-625) (SRS-625, SRS-626). Every configured entry is a `Command` entry resolved through `shutil.which(cmd)` on the user `PATH`; no checker subprocess executes, so individual unavailable binaries never change the exit code (SRS-628). Complexity: O(E) over E configured entries. Side effects: one stdout audit-table emission.
- @param args Parsed CLI namespace carrying the optional `--prj-base` value.
- @return {None} Function return value.
- @throws ReqError If a provided `--prj-base` is absent or does not exist (SRS-395).
- @satisfies SRS-621, SRS-622, SRS-623, SRS-624, SRS-625, SRS-626, SRS-627, SRS-628, SRS-640, SRS-643, SRS-675, SRS-734

### fn `def _maybe_auto_install_after_upgrade(argv_list: list[str]) -> None` `priv` (L3877-3902)
- @brief Run the provider installation flow after a successful `--upgrade`.
- @details Executes the `install` flow with persisted providers when `auto-install` is enabled (SRS-420, SRS-421) regardless of `--prj-base` presence; prints an English stderr warning and skips when no provider is enabled (SRS-450). Complexity: O(P * V) when triggered. Side effects: installs user-level skills or prints a stderr warning.
- @param argv_list {list[str]} Raw CLI argument vector of the `--upgrade` invocation.
- @return {None} Function return value.
- @satisfies SRS-420, SRS-421, SRS-450

### fn `def run_set_directories(args: Namespace) -> None` (L3903-3970)
- @brief Persist `set-docs-dir`, `set-src-dir`, and `set-tests-dir` positional values.
- @details Requires `--prj-base` (SRS-396), normalizes each supplied path against the project base, rejects absolute or escaping paths, and writes the supplied keys plus any missing canonical project defaults to `<prj-base>/.usereq.conf` while preserving pre-existing unrelated and unknown keys and retaining default-equal values (SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-789, SRS-798). No project directory is created and no provider artifact is generated.
- @param args Parsed CLI namespace carrying the `set_docs_dir`, `set_src_dir`, and `set_tests_dir` values.
- @return {None} Function return value.
- @throws ReqError If `--prj-base` is absent or a supplied path escapes the project base.
- @satisfies SRS-396, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-769, SRS-770, SRS-772, SRS-798

### fn `def _validate_enable_static_check_command_executables(` `priv` (L3971-3974)

### fn `def run(args: Namespace) -> None` (L4003-4202)
- @brief Validate Command-module executables in `--enable-static-check` parsed entries.
- @brief Handles the main installation flow installing user-level skills for persisted providers.
- @details Validation scope is limited to Command entries coming from CLI specs.
Each Command `cmd` is resolved with `shutil.which`; on miss, raises `ReqError(code=1)`
before any configuration persistence.
- @details Loads the persisted `"providers"` names from `~/.config/cli-usereq/config.json` (SRS-064, SRS-279) requiring at least one enabled provider (SRS-035), resolves schema default `docs-dir`/`src-dir`/`tests-dir` values via `load_config(None)` because install never consumes `--prj-base` (SRS-359, SRS-361, SRS-362, SRS-447, SRS-500..SRS-502, SRS-506), and installs `req-<prompt_name>/SKILL.md` skill artifacts exclusively into user-level CLI configuration directories under user HOME (SRS-381..SRS-386, SRS-354, SRS-464, SRS-486, SRS-493) without ever touching project or git-repository directories. Substitutes `%%CLIUSEREQVERSION%%` before front matter extraction (SRS-751), copies top-level `version` and `compatibility` front matter entries verbatim (SRS-752..SRS-754), renders packaged guidelines/templates paths lexically without following symlinks (SRS-360, SRS-402, SRS-403, SRS-498, SRS-504, SRS-505), never creates project directories or persists project directory values (SRS-448), and prints the home-relative completion path, resource report, and installation summary table (SRS-036, SRS-049, SRS-290, SRS-291, SRS-513..SRS-516). Complexity: O(P * V) over P packaged prompts and V enabled providers. Side effects: creates user-level skills directories/files under HOME and writes stdout.
- @param static_check_config Parsed static-check entries grouped by canonical language.
- @param enforce When false, skip validation and return immediately.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @return {None} Function return value.
- @throws ReqError If a Command entry references a non-executable `cmd` on this system.
- @throws {ReqError} If no provider is enabled (code 4) or packaged prompts are missing (code 9).
- @see SRS-250
- @satisfies SRS-035, SRS-064, SRS-279, SRS-354, SRS-359, SRS-360, SRS-361, SRS-362, SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-387, SRS-388, SRS-402, SRS-403, SRS-418, SRS-447, SRS-448, SRS-464, SRS-486, SRS-493, SRS-498, SRS-500, SRS-501, SRS-502, SRS-504, SRS-505, SRS-506, SRS-513, SRS-514, SRS-515, SRS-516, SRS-751, SRS-752, SRS-753, SRS-754

- var `VERBOSE = getattr(args, "verbose", False)` (L4028)
- @brief Handles the main installation flow installing user-level skills for persisted providers.
- @details Loads the persisted `"providers"` names from `~/.config/cli-usereq/config.json`
(SRS-064, SRS-279) requiring at least one enabled provider (SRS-035), resolves schema
default `docs-dir`/`src-dir`/`tests-dir` values via `load_config(None)` because install
never consumes `--prj-base` (SRS-359, SRS-361, SRS-362, SRS-447, SRS-500..SRS-502,
SRS-506), and installs `req-<prompt_name>/SKILL.md` skill artifacts exclusively into
user-level CLI configuration directories under user HOME (SRS-381..SRS-386, SRS-354,
SRS-464, SRS-486, SRS-493) without ever touching project or git-repository directories.
Substitutes `%%CLIUSEREQVERSION%%` before front matter extraction (SRS-751), copies
top-level `version` and `compatibility` front matter entries verbatim (SRS-752..SRS-754),
renders packaged guidelines/templates paths lexically without following symlinks (SRS-360,
SRS-402, SRS-403, SRS-498, SRS-504, SRS-505), never creates project directories or
persists project directory values (SRS-448), and prints the home-relative completion path,
resource report, and installation summary table (SRS-036, SRS-049, SRS-290, SRS-291,
SRS-513..SRS-516).
Complexity: O(P * V) over P packaged prompts and V enabled providers.
Side effects: creates user-level skills directories/files under HOME and writes stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If no provider is enabled (code 4) or packaged prompts are missing (code 9).
- @satisfies SRS-035, SRS-064, SRS-279, SRS-354, SRS-359, SRS-360, SRS-361, SRS-362, SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-387, SRS-388, SRS-402, SRS-403, SRS-418, SRS-447, SRS-448, SRS-464, SRS-486, SRS-493, SRS-498, SRS-500, SRS-501, SRS-502, SRS-504, SRS-505, SRS-506, SRS-513, SRS-514, SRS-515, SRS-516, SRS-751, SRS-752, SRS-753, SRS-754
- var `DEBUG = getattr(args, "debug", False)` (L4029)
### fn `def _format_install_table(` `priv` (L4163-4164)

### fn `def _wrap_cell(value: str, width: int, allow_wrap: bool) -> list[str]` `priv` (L4196-4218)
- @brief Format the Unicode installation summary table.
- @brief Normalize one table cell to printable lines.
- @details Builds a deterministic box-drawing table with exactly the `Provider`
and `Skills Installed` columns (SRS-291). Rows are rendered only for providers
whose skills were installed during the current invocation (SRS-036), in
alphabetical order. `Skills Installed` wraps overflowing content onto
subsequent lines at a maximum width of 50 characters (SRS-290). Borders use
rounded corner glyphs, the double-line header separator, single-line inter-row
separators, and bright-red ANSI styling (SRS-049, SRS-636, SRS-637, SRS-638).
- @details Preserves explicit newline-separated segments. When wrapping is enabled, wraps each segment to the target width; otherwise keeps each segment as-is.
- @param skills_map {dict[str, set[str]]} Mapping: provider name -> installed skill identifiers.
- @param value {str} Cell text payload.
- @param width {int} Maximum cell width.
- @param allow_wrap {bool} Whether to apply line wrapping.
- @return {list[str]} Fully formatted table lines (including separators) ready for printing.
- @return {list[str]} Normalized printable lines for the cell.
- @note Complexity: O(C * (S log S)) where C is provider count and S is installed skills per provider.
- @note Side effects: None (pure formatting).
- @satisfies SRS-036, SRS-049, SRS-290, SRS-291, SRS-636, SRS-637, SRS-638

### fn `def _render_row(provider: str, skills: str) -> list[str]` `priv` (L4219-4240)
- @brief Render one logical table row into one or more physical lines.
- @details Applies per-cell wrapping and left alignment, then expands the row height to the maximum wrapped cell line count.
- @param provider {str} Provider cell text.
- @param skills {str} Skills Installed cell text.
- @return {list[str]} Physical row lines encoded with box-drawing separators.

### fn `def _colorize_table_border(line: str) -> str` `priv` (L4257-4269)
- @brief Colorize box-drawing border glyphs with bright-red ANSI style.
- @details Applies color to border characters while preserving cell payload text color.
- @param line {str} One already-rendered table line.
- @return {str} Line with border glyphs wrapped in ANSI bright-red and reset sequences.

- var `SUPPORTED_EXTENSIONS = frozenset(` (L4282)
### fn `def _collect_source_files(src_dirs: list[str], project_base: Path) -> list[str]` `priv` (L4338-4394)
- @brief Collect source files from git-indexed project paths.
- @details Uses `git ls-files --cached --others --exclude-standard` in project root, filters by src-dir prefixes, applies EXCLUDED_DIRS filtering, and keeps only SUPPORTED_EXTENSIONS files.
- @param src_dirs Input parameter `src_dirs`.
- @param project_base Input parameter `project_base`.
- @return {list[str]} Function return value.

### fn `def _build_ascii_tree(paths: list[str]) -> str` `priv` (L4395-4440)
- @brief Build a deterministic tree string from project-relative paths.
- @details Implements the _build_ascii_tree function behavior with deterministic control flow.
- @param paths Project-relative file paths.
- @return Rendered tree rooted at '.'.

### fn `def _emit(` `priv` (L4419-4421)
- @brief Build a deterministic tree string from project-relative paths.
- @details Implements the _build_ascii_tree function behavior with deterministic control flow.
- @param paths Project-relative file paths.
- @return Rendered tree rooted at '.'.

### fn `def _format_files_structure_markdown(files: list[str], project_base: Path) -> str` `priv` (L4441-4455)
- @brief Format markdown section containing the scanned files tree.
- @details Implements the _format_files_structure_markdown function behavior with deterministic control flow.
- @param files Absolute file paths selected for references processing.
- @param project_base Project root used to normalize relative paths.
- @return Markdown section with heading and fenced tree.

### fn `def _is_standalone_command(args: Namespace) -> bool` `priv` (L4456-4468)
- @brief Check if the parsed args select the standalone static-check testbed command.
- @details The standalone group contains only the bare `test-static-check` subcommand (SRS-240, SRS-657); the legacy `--test-static-check` flag form is not parsed (SRS-658). The former `--files-*` and project-scan analysis flags were converted to bare subcommands (SRS-408) whose base requirements follow SRS-396 and SRS-410.
- @param args Parsed CLI namespace.
- @return True when the bare `test-static-check` subcommand token is selected.

### fn `def _is_project_scan_command(args: Namespace) -> bool` `priv` (L4469-4487)
- @brief Check if the parsed args select a project-scan command.
- @details Project-scan bare subcommands: `git-check`, `docs-check`, `git-wt-name`, `git-wt-create`, and `git-wt-delete` (SRS-657); the legacy `--`-prefixed flag forms are not parsed (SRS-658). The analysis commands were converted to bare subcommands (SRS-408) and `--git-path` was removed (SRS-333, SRS-334).
- @param args Parsed CLI namespace.
- @return True when any project-scan subcommand token is selected.

### fn `def _is_directory_config_command(args: Namespace) -> bool` `priv` (L4488-4504)
- @brief Check if args select a directory configuration subcommand.
- @details Configuration subcommands persist project-relative directories and therefore require `--prj-base` without activating the installation flow (SRS-396, SRS-398, SRS-399, SRS-400, SRS-657); the legacy `--`-prefixed flag forms are not parsed (SRS-658).
- @param args Parsed CLI namespace.
- @return True when any bare `set-*-dir` subcommand token is selected.

### fn `def _require_prj_base(args: Namespace) -> Path` `priv` (L4505-4527)
- @brief Return the mandatory absolute project base directory for the current command.
- @details `--prj-base` is command-line only and is never loaded from configuration (SRS-392, SRS-394, SRS-395, SRS-396). It locates `<prj-base>/.usereq.conf`, the sole source of `docs-dir`, `tests-dir`, `src-dir`, and `static-check` (SRS-388, SRS-768). Complexity: O(1).
- @param args {Namespace} Parsed CLI namespace.
- @return {Path} Absolute project base directory path.
- @throws {ReqError} Exit code 1 if `--prj-base` is absent; exit code 2 if missing or not a directory.
- @satisfies SRS-392, SRS-394, SRS-395, SRS-396, SRS-768

### fn `def _optional_prj_base(args: Namespace) -> Path | None` `priv` (L4528-4543)
- @brief Return the validated optional project base of a display command.
- @details Absence never raises; a supplied value is validated exactly like :func:`_require_prj_base`.
- @param args Parsed CLI namespace carrying an optional `prj_base` value.
- @return {Optional[Path]} Absolute project base, or None when `--prj-base` is absent so project-scoped parameters resolve to schema defaults (SRS-773, SRS-775).
- @throws ReqError If a supplied `--prj-base` does not exist (exit code 2, SRS-395).
- @satisfies SRS-395, SRS-773, SRS-775

### fn `def _require_git_base_value(args: Namespace) -> Path` `priv` (L4544-4563)
- @brief Validate and return the `--git-base` argument value without repository resolution.
- @details Performs presence and existence validation only (SRS-395); git-integration commands reach this level through `_require_git_base` because they are the only commands that execute git operations through `--git-base` (SRS-397).
- @param args Parsed CLI namespace.
- @return {Path} Absolute `--git-base` path.
- @throws ReqError If `--git-base` is absent or does not exist.
- @satisfies SRS-393, SRS-394, SRS-395, SRS-397

### fn `def _require_git_base(args: Namespace) -> Path` `priv` (L4564-4577)
- @brief Return the mandatory absolute git repository base for the current command.
- @details `--git-base` is command-line only and is never loaded from configuration; the returned path is the repository root reported by `git rev-parse --show-toplevel` executed in `--git-base` (SRS-393, SRS-394, SRS-395, SRS-397).
- @param args Parsed CLI namespace.
- @return {Path} Absolute git repository root resolved from `--git-base`.
- @throws ReqError If `--git-base` is absent, does not exist, or is not inside a git work tree.
- @satisfies SRS-393, SRS-394, SRS-395, SRS-397

### fn `def run_git_check(args: Namespace) -> None` (L4578-4610)
- @brief Execute git-check: verify clean git status and valid HEAD.
- @details On failure prints `ERROR: Git status unclear!` to stdout per SRS-312 before raising; `main()` additionally forwards the message to stderr via ReqError handling.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError On git status unclear or when `--git-base` is outside a git repository.
- @satisfies SRS-311, SRS-312, SRS-391, SRS-397

### fn `def run_docs_check(args: Namespace) -> None` (L4611-4640)
- @brief Execute docs-check: verify existence of REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError If any required doc file is missing.
- @satisfies SRS-313, SRS-314, SRS-315, SRS-316, SRS-317, SRS-396

### fn `def run_git_wt_name(args: Namespace) -> None` (L4641-4666)
- @brief Execute git-wt-name: print standardized worktree name.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @satisfies SRS-318, SRS-319, SRS-391, SRS-397

### fn `def _worktree_path_exists_exact(git_path: Path, target_path: Path) -> bool` `priv` (L4667-4697)
- @brief Check whether a git worktree exists at the exact target path.
- @details Parses `git worktree list --porcelain` output by `worktree <path>` records and performs exact path comparison to prevent partial-name or substring matches.
- @param git_path Absolute git root path used as command cwd.
- @param target_path Absolute worktree path expected for WT_NAME.
- @return {bool} True only when target_path is listed as an exact worktree path.
- @throws ReqError On git command execution errors.

### fn `def _rollback_worktree_create(git_path: Path, wt_path: Path, wt_name: str) -> None` `priv` (L4698-4736)
- @brief Roll back worktree and branch created by git-wt-create on post-create failure.
- @details Uses `git worktree remove <path> --force` and `git branch -D <name>` to restore a clean git state when post-create copy/chdir operations fail.
- @param git_path Absolute git root path used as command cwd.
- @param wt_path Absolute worktree path to remove.
- @param wt_name Exact branch name to delete.
- @return {None} Function return value.
- @throws ReqError If rollback cannot remove the exact target worktree and branch.

### fn `def run_git_wt_create(args: Namespace) -> None` (L4737-4796)
- @brief Execute git-wt-create: create a git worktree, branch, and .venv/node_modules seeding from --prj-base.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError On invalid name, missing or invalid `--prj-base` (SRS-395), git command failure, or when CWD is outside a git repository.
- @satisfies SRS-320, SRS-321, SRS-322, SRS-331, SRS-335, SRS-664, SRS-391, SRS-395, SRS-397, SRS-460

### fn `def run_git_wt_delete(args: Namespace) -> None` (L4797-4868)
- @brief Execute git-wt-delete: remove a git worktree and branch by name.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError On invalid name or git removal failure.
- @satisfies SRS-326, SRS-327, SRS-328, SRS-332, SRS-391, SRS-397

### fn `def run_files_tokens(files: list[str]) -> None` (L4869-4892)
- @brief Execute files-tokens: count tokens for arbitrary files.
- @details Implements the run_files_tokens function behavior with deterministic control flow.
- @param files Input parameter `files`.
- @return {None} Function return value.
- @satisfies SRS-408

### fn `def run_files_summarize(files: list[str]) -> None` (L4893-4910)
- @brief Execute files-summarize: generate markdown for arbitrary files.
- @details Implements the run_files_summarize function behavior with deterministic control flow.
- @param files Input parameter `files`.
- @return {None} Function return value.
- @satisfies SRS-234, SRS-408

### fn `def run_files_compress(files: list[str]) -> None` (L4911-4928)
- @brief Execute files-compress: compress arbitrary files with line-numbered output.
- @details Renders output header paths relative to current working directory. Line numbers are always emitted (SRS-605); no line-number option exists (SRS-606).
- @param files {List[str]} List of source file paths to compress.
- @return {None} Function return value.
- @satisfies SRS-408, SRS-605, SRS-606

### fn `def run_files_find(args_list: list[str]) -> None` (L4929-4956)
- @brief Execute files-find: find constructs in arbitrary files with as-is line-numbered extracts.
- @details Line numbers are always emitted (SRS-605); extracted code is copied as-is without comment stripping (SRS-609).
- @param args_list {List[str]} Combined list: [TAG, PATTERN, FILE1, FILE2, ...].
- @return {None} Function return value.
- @satisfies SRS-236, SRS-408, SRS-605, SRS-609

### fn `def run_summarize(args: Namespace) -> None` (L4957-4982)
- @brief Execute summarize: generate markdown for project source files.
- @details Resolves the mandatory ``--prj-base`` project base and the configured ``src-dir`` entries, selects supported source files from the git index, and prints the files-structure section followed by generated references markdown. When the selection is empty, prints the canonical :data:`EMPTY_REFERENCES_DIRECTIVE` payload instead and returns successfully so documentation-only repositories produce a deterministic empty-references marker (SRS-581, SRS-582). Complexity: O(F) file analysis over F selected files. Side effects: stdout writes.
- @param args {Namespace} Parsed CLI namespace carrying the mandatory ``--prj-base`` value.
- @return {None} Function return value.
- @throws {ReqError} Raised when ``--prj-base`` is absent or a configured directory value is invalid.
- @satisfies SRS-177, SRS-180, SRS-181, SRS-235, SRS-396, SRS-408, SRS-581, SRS-582

### fn `def run_references(args: Namespace) -> None` (L4983-5023)
- @brief Execute references: run summarize and overwrite REFERENCES.md with its output.
- @details Resolves the mandatory ``--prj-base`` project base, executes the ``summarize`` pipeline through :func:`run_summarize` while capturing its stdout payload, then resolves the ``docs-dir`` value from ``<prj-base>/.usereq.conf`` (SRS-359 default when absent) under the project base and overwrites ``<docs-dir>/REFERENCES.md`` with the exact captured payload before printing the literal ``success`` line (SRS-705, SRS-706, SRS-707). A zero-source selection follows SRS-581 semantics: the captured payload is the canonical empty-references directive and is still written to ``REFERENCES.md`` and still reported as ``success`` (SRS-708). An invalid ``docs-dir`` or a failing file write raises ``ReqError`` so stdout never carries ``success`` for a failed operation (SRS-709). Complexity: O(F) file analysis over F selected files plus O(P) payload write. Side effects: ``REFERENCES.md`` file write and one stdout line.
- @param args {Namespace} Parsed CLI namespace carrying the mandatory ``--prj-base`` value.
- @return {None} Function return value.
- @throws {ReqError} Raised when ``--prj-base`` is absent or nonexistent, a configured directory value is invalid, ``docs-dir`` is missing or is not a directory, or the ``REFERENCES.md`` write fails.
- @satisfies SRS-705, SRS-706, SRS-707, SRS-708, SRS-709

### fn `def run_compress_cmd(args: Namespace) -> None` (L5024-5045)
- @brief Execute compress: compress project source files.
- @details Implements the run_compress_cmd function behavior with deterministic control flow.
- @param args Parsed CLI arguments namespace.
- @return {None} Function return value.
- @satisfies SRS-179, SRS-180, SRS-181, SRS-396, SRS-408

### fn `def run_find(args: Namespace) -> None` (L5046-5075)
- @brief Execute find: find constructs in project source files.
- @details Implements the run_find function behavior with deterministic control flow.
- @param args Parsed CLI arguments namespace.
- @return {None} Function return value.
- @throws ReqError If no source files found or no constructs match criteria with available TAGs listing.
- @satisfies SRS-180, SRS-237, SRS-396, SRS-408

### fn `def run_tokens(args: Namespace) -> None` (L5076-5105)
- @brief Execute tokens on the canonical documentation files in --docs-dir.
- @details Uses the mandatory `--prj-base` project base joined with the docs-dir value from `<prj-base>/.usereq.conf` (SRS-359 default when absent), selects only REQUIREMENTS.md/WORKFLOW.md/REFERENCES.md as direct regular files in fixed order, and delegates summary rendering to run_files_tokens.
- @param args Parsed CLI arguments namespace.
- @return None.
- @exception ReqError Raised when no canonical documentation file exists in configured docs-dir.
- @satisfies SRS-387, SRS-392, SRS-396, SRS-408, SRS-388, SRS-771

### fn `def run_files_static_check_cmd(files: list[str], args: Namespace) -> int` (L5106-5224)
- @brief Execute `files-static-check`: run static analysis on an explicit file list.
- @details Loads effective static-check configuration from `<prj-base>/.usereq.conf` merged over packaged SRS-424 defaults (SRS-254, SRS-424, SRS-771). For each valid file, resolves language via `STATIC_CHECK_EXT_TO_LANG`, skips disabled languages silently (SRS-783), probes executable availability before dispatch-mode selection (emitting at most one stderr skip warning per unavailable checker per run, SRS-428, SRS-795), deduplicates `scan-by-crate` entries once per run from `--prj-base` (SRS-632, SRS-785), batches `scan-by-config` entries into one SRS-654 fallback invocation carrying effective `config-fallback-args` (SRS-591, SRS-653, SRS-654), and dispatches remaining entries (ignoring `scan-by-dir`) per explicit file (SRS-253, SRS-591). Complexity: O(F * C) plus external checker execution. Side effects: stdout command-report blocks, stderr warnings, external subprocesses.
- @param files {list[str]} Raw file paths supplied by the caller.
- @param args {Namespace} Parsed CLI namespace with mandatory `--prj-base`.
- @return {int} Exit code: 0 if all executed checks pass or none run; 1 on failure.
- @satisfies SRS-253, SRS-254, SRS-255, SRS-396, SRS-408, SRS-428, SRS-591, SRS-632, SRS-653, SRS-654, SRS-673, SRS-674, SRS-783, SRS-785, SRS-795

### fn `def run_project_static_check_cmd(args: Namespace) -> int` (L5225-5424)
- @brief Execute `static-check`: run static analysis on project source and test files.
- @details Collects files from configured `src-dir` directories plus `tests-dir` (SRS-256, SRS-336), excludes `tests/fixtures` and `<tests-dir>/fixtures`, and emits `EMPTY_STATIC_CHECK_DIRECTIVE` with exit 0 when zero supported files remain (SRS-614..SRS-617). Probes executable availability before mode selection (emitting at most one stderr skip warning per unavailable checker per run, SRS-428, SRS-795), routes each available checker by descending priority `scan-by-config` > `scan-by-crate` > `scan-by-dir` > `scan-by-file` (SRS-655), and executes blocks in order: per-file, `scan-by-dir` (one multi-root invocation from `--prj-base` with project-relative fixture exclusions, SRS-588..SRS-590, SRS-702, SRS-703), `scan-by-crate` (from `--prj-base` with fixture-root evidence filtering, SRS-632, SRS-785, SRS-792), `scan-by-config` (from `--prj-base`, SRS-649..SRS-652, SRS-786, SRS-793), and `scan-by-config` batched fallbacks (with availability-gated stderr warning, SRS-653, SRS-654, SRS-794, SRS-796). Complexity: O(F * C + D) plus external checker cost. Side effects: stdout blocks, stderr warnings, external subprocesses.
- @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
- @return {int} Exit code: 0 on pass/empty selection/no available checkers; 1 on fail.
- @throws {ReqError} Raised when `--prj-base` or configuration is invalid.
- @satisfies SRS-256, SRS-257, SRS-336, SRS-396, SRS-408, SRS-428, SRS-584, SRS-585, SRS-587, SRS-588, SRS-589, SRS-590, SRS-592, SRS-614, SRS-615, SRS-616, SRS-617, SRS-632, SRS-634, SRS-646, SRS-647, SRS-649, SRS-650, SRS-651, SRS-652, SRS-653, SRS-654, SRS-655, SRS-673, SRS-674, SRS-702, SRS-703, SRS-783, SRS-785, SRS-786, SRS-792, SRS-793, SRS-794, SRS-795, SRS-796

### fn `def _resolve_project_base(args: Namespace) -> Path` `priv` (L5470-5482)
- @brief Resolve the mandatory project base path for project-level commands.
- @details The project base is never derived from the current working directory and is never loaded from configuration (SRS-392, SRS-394, SRS-395, SRS-396).
- @param args Parsed CLI arguments namespace.
- @return Absolute path of the project base supplied by `--prj-base`.
- @throws ReqError If `--prj-base` is missing or the resolved path does not exist.
- @satisfies SRS-392, SRS-394, SRS-395, SRS-396

### fn `def _resolve_project_src_dirs(args: Namespace) -> tuple[Path, list[str]]` `priv` (L5483-5513)
- @brief Resolve project base and src-dirs for project source commands.
- @details Loads the `src-dir` list from the project-local configuration file (`<prj-base>/.usereq.conf`; SRS-362 default when absent) and resolves it against the mandatory `--prj-base` project base (SRS-392, SRS-396, SRS-388, SRS-771).
- @param args Input parameter `args`.
- @return {tuple[Path, list[str]]} Tuple `(project_base, src_dirs)`.
- @throws ReqError If `--prj-base` is missing or `src-dir` is invalid.
- @satisfies SRS-392, SRS-396

### fn `def _is_config_schema_command(args: Namespace) -> bool` `priv` (L5514-5533)
- @brief Detect the canonical configuration CLI command path.
- @details Configuration schema commands are `--print`, `--info`, `--print-raw`, `--write-config`, `--get`, `--set`, and `--unset` (SRS-519, SRS-593); they never trigger provider installation.
- @param args {Namespace} Parsed CLI namespace.
- @return {bool} True when any configuration schema command flag is present.

### fn `def _config_path_scope(path: str) -> str` `priv` (L5534-5550)
- @brief Resolve the storage scope addressed by one canonical configuration path.
- @details The second path token names the top-level parameter whose schema scope selects the persisted file (SRS-774, SRS-776); an unknown token resolves as global so the schema resolver reports it with its own diagnostic. Complexity: O(K). No side effects.
- @param path {str} Canonical colon-separated configuration path; empty for the full tree.
- @return {str} `SCOPE_PROJECT` when the addressed top-level parameter is project-scoped, `SCOPE_GLOBAL` when it is global-scoped or unknown, `"root"` for the root section.
- @satisfies SRS-774, SRS-776

### fn `def _config_write_store(` `priv` (L5551-5552)

### fn `def run_config_schema_command(args: Namespace) -> int` (L5580-5696)
- @brief Resolve the write target of one `--set` or `--unset` path.
- @brief Execute one configuration schema command.
- @details Project-scoped paths address `<prj-base>/.usereq.conf` and require `--prj-base`;
root-section paths address `<prj-base>/.usereq.conf` when `--prj-base` is supplied
and `~/.config/cli-usereq/config.json` otherwise; global-scoped paths address
`~/.config/cli-usereq/config.json` (SRS-529, SRS-772, SRS-776, SRS-777). Complexity:
O(K). No side effects beyond the `--prj-base` validation.
- @details Dispatches `--print`, `--info`, `--print-raw`, `--write-config`, `--get`, `--set`, and `--unset`, writes payloads to stdout, and reports every diagnostic on stderr (SRS-519, SRS-532, SRS-597). Storage routing (SRS-776): `--print-raw` and `--write-config` address only `~/.config/cli-usereq/config.json` and ignore `--prj-base` (SRS-778); `--print`, `--info`, and `--get` accept optional `--prj-base`, resolve project-scoped parameters from `<prj-base>/.usereq.conf` when supplied (persisting missing hardcoded defaults without altering pre-existing values, SRS-771, SRS-798, SRS-799) and from in-memory schema defaults otherwise (SRS-775); `--set` and `--unset` write global-scoped paths to `~/.config/cli-usereq/config.json` and project-scoped paths to `<prj-base>/.usereq.conf`, requiring `--prj-base` exactly for project-scoped paths through the SRS-395 error (SRS-772) and persisting all canonical keys of the addressed scope (SRS-768, SRS-770, SRS-798); a root-section write addresses the project-local file when `--prj-base` is supplied and the user-global file otherwise, persisting only addressed-scope keys (SRS-777). `--write-config` persists the global-scoped schema default of every canonical top-level parameter missing from the stored payload without altering stored values (SRS-593, SRS-594) through the validated atomic writer (SRS-595, SRS-596).
- @param args {Namespace} Parsed CLI namespace carrying the optional `prj_base` value.
- @param path {str} Canonical configuration path being written.
- @param config_path {Path} Absolute user-global configuration file path.
- @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None
when `--prj-base` is absent.
- @param args {Namespace} Parsed CLI namespace carrying the configuration flag values and the optional `--prj-base` value.
- @return {tuple[Path, tuple[str, ...]]} `(file, keys)` of the addressed storage scope.
- @return {int} Process exit code: 0 on success, 1 on any configuration failure.
- @throws ReqError When a project-scoped path is written without a valid `--prj-base`
(SRS-395, SRS-772).
- @satisfies SRS-529, SRS-772, SRS-776, SRS-777
- @satisfies SRS-519, SRS-527, SRS-528, SRS-529, SRS-530, SRS-531, SRS-532, SRS-593, SRS-594, SRS-595, SRS-596, SRS-597, SRS-768, SRS-770, SRS-771, SRS-772, SRS-775, SRS-776, SRS-777, SRS-778, SRS-798, SRS-799

### fn `def main(argv: list[str] | None = None) -> int` (L5697-5832)
- @brief CLI entry point for console_scripts and `-m` execution.
- @details Returns an exit code (0 success, non-zero on error).
- @param argv Input parameter `argv`.
- @return {int} Function return value.

- var `FORCE_ONLINE_RELEASE_CHECK = force_online_release_check` (L5711)
- @brief CLI entry point for console_scripts and `-m` execution.
- @details Returns an exit code (0 success, non-zero on error).
- @param argv Input parameter `argv`.
- @return {int} Function return value.
- var `FORCE_ONLINE_RELEASE_CHECK = previous_force_online_release_check` (L5718)
- var `VERBOSE = getattr(args, "verbose", False)` (L5735)
- var `DEBUG = getattr(args, "debug", False)` (L5736)
## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`REPO_ROOT`|var|pub|62||
|`RESOURCE_ROOT`|var|pub|65||
|`VERBOSE`|var|pub|68||
|`DEBUG`|var|pub|71||
|`REQUIREMENTS_TEMPLATE_NAME`|var|pub|74||
|`CLI_USEREQ_VERSION_PLACEHOLDER`|var|pub|77||
|`AUTO_INSTALL_CONFIG_KEY`|var|pub|80||
|`VALID_PROVIDERS`|var|pub|83||
|`GLOBAL_CONFIG_DIRNAME`|var|pub|86||
|`GLOBAL_CONFIG_APP_DIRNAME`|var|pub|89||
|`GLOBAL_CONFIG_FILENAME`|var|pub|92||
|`home_dir`|fn|pub|96-106|def home_dir() -> Path|
|`get_global_config_path`|fn|pub|107-123|def get_global_config_path() -> Path|
|`get_project_config_path`|fn|pub|124-138|def get_project_config_path(project_base: Path) -> Path|
|`guidelines_dir`|fn|pub|139-151|def guidelines_dir() -> Path|
|`templates_dir`|fn|pub|152-164|def templates_dir() -> Path|
|`format_home_relative_path`|fn|pub|165-189|def format_home_relative_path(path: Path) -> str|
|`provider_skills_root`|fn|pub|190-223|def provider_skills_root(provider: str) -> Path|
|`provider_skills_path`|fn|pub|224-238|def provider_skills_path(provider: str) -> str|
|`INVALID_WT_NAME_RE`|var|pub|239||
|`validate_provider_name`|fn|pub|243-265|def validate_provider_name(name: str) -> str|
|`resolve_provider_configs`|fn|pub|266-267|def resolve_provider_configs(|
|`ANSI_BRIGHT_RED`|var|pub|290||
|`ANSI_BRIGHT_GREEN`|var|pub|293||
|`ANSI_RESET`|var|pub|296||
|`RELEASE_CHECK_TIMEOUT_SECONDS`|var|pub|299||
|`RELEASE_CHECK_IDLE_DELAY_SECONDS`|var|pub|302||
|`RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS`|var|pub|305||
|`TOOL_PROGRAM_NAME`|var|pub|308||
|`TOOL_RECEIPT_FILENAME`|var|pub|314||
|`NON_REGISTRY_REQUIREMENT_KEYS`|var|pub|317||
|`RELEASE_CHECK_PROGRAM_NAME`|var|pub|331||
|`GITHUB_REPOSITORY_OWNER`|var|pub|336||
|`GITHUB_REPOSITORY_NAME`|var|pub|339||
|`RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME`|var|pub|342||
|`RELEASE_CHECK_IDLE_FILENAME`|var|pub|345||
|`GITHUB_RELEASES_LATEST_URL`|var|pub|348||
|`GITHUB_UPGRADE_SOURCE`|var|pub|357||
|`PYPI_PROJECT_JSON_URL`|var|pub|364||
|`UNKNOWN_VERSION_LABEL`|var|pub|370||
|`VERSION_REPORT_LABEL_WIDTH`|var|pub|373||
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|376||
|`ReqError`|class|pub|380-397|class ReqError(Exception)|
|`ReqError.__init__`|fn|priv|385-397|def __init__(self, message: str, code: int = 1) -> None|
|`log`|fn|pub|398-407|def log(msg: str) -> None|
|`dlog`|fn|pub|408-418|def dlog(msg: str) -> None|
|`vlog`|fn|pub|419-429|def vlog(msg: str) -> None|
|`build_parser`|fn|pub|430-629|def build_parser() -> argparse.ArgumentParser|
|`parse_args`|fn|pub|1016-1025|def parse_args(argv: list[str] | None = None) -> Namespace|
|`load_package_version`|fn|pub|1026-1040|def load_package_version() -> str|
|`maybe_print_version`|fn|pub|1041-1091|def maybe_print_version(argv: list[str], pypi_latest: str...|
|`_resolve_github_upgrade_tag`|fn|priv|1092-1122|def _resolve_github_upgrade_tag() -> str|
|`_installed_tool_uses_registry_source`|fn|priv|1123-1176|def _installed_tool_uses_registry_source() -> bool|
|`run_upgrade`|fn|pub|1177-1252|def run_upgrade(use_github: bool = False, force: bool = F...|
|`run_uninstall`|fn|pub|1253-1285|def run_uninstall() -> None|
|`normalize_release_tag`|fn|pub|1286-1298|def normalize_release_tag(tag: str) -> str|
|`parse_version_tuple`|fn|pub|1299-1323|def parse_version_tuple(version: str) -> tuple[int, ...] ...|
|`is_newer_version`|fn|pub|1324-1342|def is_newer_version(current: str, latest: str) -> bool|
|`parse_github_owner_repository`|fn|pub|1343-1369|def parse_github_owner_repository(remote_url: str) -> tup...|
|`read_git_remote_verbose`|fn|pub|1370-1389|def read_git_remote_verbose(cwd: str | None = None) -> str|
|`resolve_github_owner_repository_from_active_remotes`|fn|pub|1390-1450|def resolve_github_owner_repository_from_active_remotes()...|
|`resolve_pypi_latest_version_url`|fn|pub|1451-1460|def resolve_pypi_latest_version_url() -> str|
|`fetch_pypi_latest_version`|fn|pub|1461-1462|def fetch_pypi_latest_version(|
|`fetch_github_latest_version`|fn|pub|1498-1501|def fetch_github_latest_version(|
|`format_unix_timestamp_utc`|fn|pub|1540-1552|def format_unix_timestamp_utc(timestamp_seconds: int) -> str|
|`get_release_check_idle_file_path`|fn|pub|1553-1554|def get_release_check_idle_file_path(|
|`cleanup_release_check_idle_state_cache`|fn|pub|1571-1572|def cleanup_release_check_idle_state_cache(|
|`read_release_check_idle_state`|fn|pub|1595-1659|def read_release_check_idle_state(file_path: Path) -> dic...|
|`should_execute_release_check`|fn|pub|1660-1662|def should_execute_release_check(|
|`parse_retry_after_seconds`|fn|pub|1681-1683|def parse_retry_after_seconds(|
|`write_release_check_idle_state_payload`|fn|pub|1713-1716|def write_release_check_idle_state_payload(|
|`write_release_check_idle_state`|fn|pub|1743-1746|def write_release_check_idle_state(|
|`write_failed_release_check_idle_state`|fn|pub|1765-1769|def write_failed_release_check_idle_state(|
|`persist_failed_release_check_idle_state`|fn|pub|1797-1801|def persist_failed_release_check_idle_state(|
|`maybe_notify_newer_version`|fn|pub|1827-1828|def maybe_notify_newer_version(|
|`ensure_doc_directory`|fn|pub|1957-1958|def ensure_doc_directory(|
|`ensure_test_directory`|fn|pub|1987-1988|def ensure_test_directory(|
|`ensure_src_directory`|fn|pub|2017-2018|def ensure_src_directory(|
|`make_relative_if_contains_project`|fn|pub|2047-2088|def make_relative_if_contains_project(path_value: str, pr...|
|`resolve_absolute`|fn|pub|2089-2104|def resolve_absolute(normalized: str, project_base: Path)...|
|`resolve_git_root`|fn|pub|2105-2133|def resolve_git_root(target_path: Path) -> Path|
|`sanitize_branch_name`|fn|pub|2134-2143|def sanitize_branch_name(branch: str) -> str|
|`validate_wt_name`|fn|pub|2144-2155|def validate_wt_name(wt_name: str) -> bool|
|`_project_payload_missing_defaults`|fn|priv|2156-2185|def _project_payload_missing_defaults(raw: Mapping[str, A...|
|`_merge_project_static_check`|fn|priv|2186-2187|def _merge_project_static_check(|
|`_sync_project_payload`|fn|priv|2214-2217|def _sync_project_payload(|
|`load_full_config`|fn|pub|2275-2290|def load_full_config(project_base: Path) -> dict|
|`save_config`|fn|pub|2291-2297|def save_config(|
|`update_directory_config`|fn|pub|2333-2337|def update_directory_config(|
|`load_config`|fn|pub|2365-2420|def load_config(project_base: Path | None) -> dict[str, s...|
|`load_static_check_from_config`|fn|pub|2421-2424|def load_static_check_from_config(|
|`_static_check_entry_identity`|fn|priv|2463-2464|def _static_check_entry_identity(|
|`_backfill_missing_global_defaults`|fn|priv|2487-2524|def _backfill_missing_global_defaults(config_path: Path, ...|
|`load_persisted_providers`|fn|pub|2525-2572|def load_persisted_providers() -> list[str]|
|`_read_config_payload`|fn|priv|2573-2594|def _read_config_payload() -> dict|
|`_write_config_payload`|fn|priv|2595-2621|def _write_config_payload(payload: dict) -> None|
|`_read_project_payload`|fn|priv|2622-2650|def _read_project_payload(project_base: Path) -> dict|
|`_write_project_payload`|fn|priv|2651-2672|def _write_project_payload(project_base: Path, payload: d...|
|`load_auto_install_enabled`|fn|pub|2673-2698|def load_auto_install_enabled() -> bool|
|`apply_enabled_providers`|fn|pub|2699-2728|def apply_enabled_providers(names: list[str]) -> None|
|`apply_disabled_providers`|fn|pub|2729-2755|def apply_disabled_providers(names: list[str]) -> None|
|`apply_enable_static_check_specs`|fn|pub|2756-2806|def apply_enable_static_check_specs(project_base: Path, s...|
|`apply_disable_static_check_specs`|fn|pub|2807-2867|def apply_disable_static_check_specs(project_base: Path, ...|
|`apply_reset_static_check`|fn|pub|2868-2889|def apply_reset_static_check(project_base: Path) -> None|
|`apply_auto_install_config`|fn|pub|2890-2906|def apply_auto_install_config(enabled: bool) -> None|
|`_is_provider_config_command`|fn|priv|2907-2927|def _is_provider_config_command(args: Namespace) -> bool|
|`run_config_commands`|fn|pub|2928-2964|def run_config_commands(args: Namespace) -> None|
|`_non_symlink_regular_files`|fn|priv|2965-2987|def _non_symlink_regular_files(directory: Path) -> list[P...|
|`generate_guidelines_file_list`|fn|pub|2988-3008|def generate_guidelines_file_list() -> str|
|`generate_guidelines_file_names`|fn|pub|3009-3023|def generate_guidelines_file_names() -> list[str]|
|`generate_templates_file_names`|fn|pub|3024-3036|def generate_templates_file_names() -> list[str]|
|`_print_resource_report`|fn|priv|3037-3058|def _print_resource_report() -> None|
|`ensure_relative`|fn|pub|3059-3074|def ensure_relative(value: str, name: str, code: int) -> ...|
|`apply_replacements`|fn|pub|3075-3087|def apply_replacements(text: str, replacements: Mapping[s...|
|`write_text_file`|fn|pub|3088-3099|def write_text_file(dst: Path, text: str) -> None|
|`copy_with_replacements`|fn|pub|3100-3101|def copy_with_replacements(|
|`extract_frontmatter`|fn|pub|3116-3129|def extract_frontmatter(content: str) -> tuple[str, str]|
|`extract_frontmatter_entry`|fn|pub|3130-3161|def extract_frontmatter_entry(frontmatter: str, key: str)...|
|`_version_text`|fn|priv|3162-3172|def _version_text(value: object) -> str|
|`read_skill_version_pair`|fn|pub|3173-3198|def read_skill_version_pair(frontmatter: str) -> tuple[st...|
|`format_skill_version_pair`|fn|pub|3199-3210|def format_skill_version_pair(prompt_version: str, cli_ve...|
|`extract_purpose_first_bullet`|fn|pub|3211-3235|def extract_purpose_first_bullet(body: str) -> str|
|`_extract_section_text`|fn|priv|3236-3263|def _extract_section_text(body: str, section_name: str) -...|
|`extract_skill_description`|fn|pub|3264-3282|def extract_skill_description(frontmatter: str) -> str|
|`yaml_double_quote_escape`|fn|pub|3283-3292|def yaml_double_quote_escape(value: str) -> str|
|`list_docs_templates`|fn|pub|3293-3313|def list_docs_templates() -> list[Path]|
|`find_requirements_template`|fn|pub|3314-3331|def find_requirements_template(docs_templates: list[Path]...|
|`ensure_wrapped`|fn|pub|3332-3347|def ensure_wrapped(target: Path, project_base: Path, code...|
|`prune_empty_dirs`|fn|pub|3348-3365|def prune_empty_dirs(root: Path) -> None|
|`remove_generated_resources`|fn|pub|3366-3401|def remove_generated_resources() -> None|
|`_render_simple_table`|fn|priv|3402-3427|def _render_simple_table(headers: list[str], rows: list[l...|
|`_line`|fn|priv|3415-3421|def _line(cells: list[str]) -> str|
|`AUDIT_STATIC_CHECK_WRAP_WIDTH`|var|pub|3428||
|`_wrap_audit_static_check_cell`|fn|priv|3431-3455|def _wrap_audit_static_check_cell(value: str) -> list[str]|
|`_render_wrapped_table`|fn|priv|3456-3457|def _render_wrapped_table(|
|`_physical_lines`|fn|priv|3483-3492|def _physical_lines(cells: list[list[str]], height: int) ...|
|`_provider_skill_installed`|fn|priv|3502-3519|def _provider_skill_installed(provider: str, skill_name: ...|
|`_packaged_prompt_names`|fn|priv|3520-3534|def _packaged_prompt_names() -> list[str]|
|`_read_installed_skill_version_pair`|fn|priv|3535-3559|def _read_installed_skill_version_pair(skill_file: Path) ...|
|`collect_skill_check_anomalies`|fn|pub|3560-3563|def collect_skill_check_anomalies(|
|`SKILL_CHECK_TABLE_TITLE`|var|pub|3624||
|`SKILL_CHECK_TABLE_COLUMNS`|var|pub|3627||
|`run_check`|fn|pub|3631-3674|def run_check(args: Namespace) -> int|
|`run_install`|fn|pub|3675-3690|def run_install(args: Namespace) -> None|
|`run_uninstall_providers`|fn|pub|3691-3710|def run_uninstall_providers(args: Namespace) -> None|
|`run_show`|fn|pub|3711-3817|def run_show(args: Namespace) -> None|
|`run_audit`|fn|pub|3818-3876|def run_audit(args: Namespace) -> None|
|`_maybe_auto_install_after_upgrade`|fn|priv|3877-3902|def _maybe_auto_install_after_upgrade(argv_list: list[str...|
|`run_set_directories`|fn|pub|3903-3970|def run_set_directories(args: Namespace) -> None|
|`_validate_enable_static_check_command_executables`|fn|priv|3971-3974|def _validate_enable_static_check_command_executables(|
|`run`|fn|pub|4003-4202|def run(args: Namespace) -> None|
|`VERBOSE`|var|pub|4028||
|`DEBUG`|var|pub|4029||
|`_format_install_table`|fn|priv|4163-4164|def _format_install_table(|
|`_wrap_cell`|fn|priv|4196-4218|def _wrap_cell(value: str, width: int, allow_wrap: bool) ...|
|`_render_row`|fn|priv|4219-4240|def _render_row(provider: str, skills: str) -> list[str]|
|`_colorize_table_border`|fn|priv|4257-4269|def _colorize_table_border(line: str) -> str|
|`SUPPORTED_EXTENSIONS`|var|pub|4282||
|`_collect_source_files`|fn|priv|4338-4394|def _collect_source_files(src_dirs: list[str], project_ba...|
|`_build_ascii_tree`|fn|priv|4395-4440|def _build_ascii_tree(paths: list[str]) -> str|
|`_emit`|fn|priv|4419-4421|def _emit(|
|`_format_files_structure_markdown`|fn|priv|4441-4455|def _format_files_structure_markdown(files: list[str], pr...|
|`_is_standalone_command`|fn|priv|4456-4468|def _is_standalone_command(args: Namespace) -> bool|
|`_is_project_scan_command`|fn|priv|4469-4487|def _is_project_scan_command(args: Namespace) -> bool|
|`_is_directory_config_command`|fn|priv|4488-4504|def _is_directory_config_command(args: Namespace) -> bool|
|`_require_prj_base`|fn|priv|4505-4527|def _require_prj_base(args: Namespace) -> Path|
|`_optional_prj_base`|fn|priv|4528-4543|def _optional_prj_base(args: Namespace) -> Path | None|
|`_require_git_base_value`|fn|priv|4544-4563|def _require_git_base_value(args: Namespace) -> Path|
|`_require_git_base`|fn|priv|4564-4577|def _require_git_base(args: Namespace) -> Path|
|`run_git_check`|fn|pub|4578-4610|def run_git_check(args: Namespace) -> None|
|`run_docs_check`|fn|pub|4611-4640|def run_docs_check(args: Namespace) -> None|
|`run_git_wt_name`|fn|pub|4641-4666|def run_git_wt_name(args: Namespace) -> None|
|`_worktree_path_exists_exact`|fn|priv|4667-4697|def _worktree_path_exists_exact(git_path: Path, target_pa...|
|`_rollback_worktree_create`|fn|priv|4698-4736|def _rollback_worktree_create(git_path: Path, wt_path: Pa...|
|`run_git_wt_create`|fn|pub|4737-4796|def run_git_wt_create(args: Namespace) -> None|
|`run_git_wt_delete`|fn|pub|4797-4868|def run_git_wt_delete(args: Namespace) -> None|
|`run_files_tokens`|fn|pub|4869-4892|def run_files_tokens(files: list[str]) -> None|
|`run_files_summarize`|fn|pub|4893-4910|def run_files_summarize(files: list[str]) -> None|
|`run_files_compress`|fn|pub|4911-4928|def run_files_compress(files: list[str]) -> None|
|`run_files_find`|fn|pub|4929-4956|def run_files_find(args_list: list[str]) -> None|
|`run_summarize`|fn|pub|4957-4982|def run_summarize(args: Namespace) -> None|
|`run_references`|fn|pub|4983-5023|def run_references(args: Namespace) -> None|
|`run_compress_cmd`|fn|pub|5024-5045|def run_compress_cmd(args: Namespace) -> None|
|`run_find`|fn|pub|5046-5075|def run_find(args: Namespace) -> None|
|`run_tokens`|fn|pub|5076-5105|def run_tokens(args: Namespace) -> None|
|`run_files_static_check_cmd`|fn|pub|5106-5224|def run_files_static_check_cmd(files: list[str], args: Na...|
|`run_project_static_check_cmd`|fn|pub|5225-5424|def run_project_static_check_cmd(args: Namespace) -> int|
|`_resolve_project_base`|fn|priv|5470-5482|def _resolve_project_base(args: Namespace) -> Path|
|`_resolve_project_src_dirs`|fn|priv|5483-5513|def _resolve_project_src_dirs(args: Namespace) -> tuple[P...|
|`_is_config_schema_command`|fn|priv|5514-5533|def _is_config_schema_command(args: Namespace) -> bool|
|`_config_path_scope`|fn|priv|5534-5550|def _config_path_scope(path: str) -> str|
|`_config_write_store`|fn|priv|5551-5552|def _config_write_store(|
|`run_config_schema_command`|fn|pub|5580-5696|def run_config_schema_command(args: Namespace) -> int|
|`main`|fn|pub|5697-5832|def main(argv: list[str] | None = None) -> int|
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|5711||
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|5718||
|`VERBOSE`|var|pub|5735||
|`DEBUG`|var|pub|5736||


---

# compress.py | Python | 385L | 11 symbols | 4 imports | 42 comments
> Path: `src/usereq/compress.py`
- @brief Source code compressor for LLM context optimization.
- @details Parses a source file and removes all comments (inline, single-line, multi-line), blank lines, trailing whitespace, and redundant spacing while preserving language semantics (e.g. Python indentation). Leverages LanguageSpec from source_analyzer to correctly identify comment syntax for each supported language.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import os
import sys
from .source_analyzer import build_language_specs
import argparse
```

## Definitions

- var `EXT_LANG_MAP = {` (L16)
- var `INDENT_SIGNIFICANT = {"python", "haskell", "elixir"}` (L28)
### fn `def _get_specs()` `priv` (L35-45)
- @brief Cached language specification dictionary initialized lazily."""
- @brief Return cached language specifications, initializing once.
- @details If cache is empty, calls `build_language_specs()` to populate it.
- @return Dictionary mapping normalized language keys to language specs.

### fn `def detect_language(filepath: str) -> str | None` (L46-55)
- @brief Detect language key from file extension.
- @details Uses `EXT_LANG_MAP` for lookup. Case-insensitive extension matching.
- @param filepath Source file path.
- @return Normalized language key, or None when extension is unsupported.

### fn `def _is_in_string(line: str, pos: int, string_delimiters: tuple) -> bool` `priv` (L56-97)
- @brief Check if position `pos` in `line` is inside a string literal.
- @details iterates through the line handling escaped delimiters.
- @param line The code line string.
- @param pos The character index to check.
- @param string_delimiters Tuple of string delimiter characters/sequences.
- @return True if `pos` is inside a string, False otherwise.

### fn `def _remove_inline_comment(line: str, single_comment: str,` `priv` (L98-141)
- @brief Remove trailing single-line comment from a code line.
- @details Respects string literals; does not remove comments inside strings.
- @param line The code line string.
- @param single_comment The single-line comment marker (e.g., "//", "#").
- @param string_delimiters Tuple of string delimiters to respect.
- @return The line content before the comment starts.

### fn `def _is_python_docstring_line(line: str) -> bool` `priv` (L142-155)
- @brief Check if a line is a standalone Python docstring (triple-quote only).
- @details Implements the _is_python_docstring_line function behavior with deterministic control flow.
- @param line The code line string.
- @return True if the line appears to be a standalone triple-quoted string.

### fn `def _format_result(entries: list[tuple[int, str]]) -> str` `priv` (L156-165)
- @brief Format compressed entries with unconditional original line-number prefixes.
- @details Deterministic one-to-one mapping; no line-number branch exists because numbering is unconditional (SRS-605, SRS-607).
- @param entries {List[Tuple[int, str]]} Tuples of (original_line_number, compressed_text).
- @return {str} Compressed payload where every line is `<n>: <text>` with the original source line number.

### fn `def compress_source(source: str, language: str) -> str` (L166-335)
- @brief Compress source code by removing comments, blank lines, and extra whitespace.
- @details Preserves indentation for indent-significant languages (Python, Haskell, Elixir). Comment, docstring, blank-line, and whitespace removal are unconditional (SRS-608); line-number prefixes reference pre-compression source positions.
- @param source The source code string.
- @param language {str} Language identifier (e.g. "python", "javascript").
- @return {str} Compressed payload with every line prefixed as `<n>:` carrying the original source line number (SRS-605, SRS-607).
- @throws ValueError If language is unsupported.

### fn `def compress_file(filepath: str, language: str | None = None) -> str` (L336-357)
- @brief Compress a source file by removing comments and extra whitespace, always emitting line numbers.
- @details Delegates to compress_source; line-number prefixes are unconditional (SRS-607).
- @param filepath {str} Path to the source file.
- @param language {str | None} Optional language override. Auto-detected from extension when None.
- @return {str} Compressed source code string with `<n>:` original line-number prefixes (SRS-605, SRS-607).
- @throws ValueError If language cannot be detected or is unsupported.

### fn `def main()` (L358-383)
- @brief Execute the standalone compression CLI.
- @details Parses command-line arguments and invokes `compress_file`, printing the line-numbered result to stdout or errors to stderr. No line-number option is defined (SRS-606); output is always line-numbered (SRS-605).
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`EXT_LANG_MAP`|var|pub|16||
|`INDENT_SIGNIFICANT`|var|pub|28||
|`_get_specs`|fn|priv|35-45|def _get_specs()|
|`detect_language`|fn|pub|46-55|def detect_language(filepath: str) -> str | None|
|`_is_in_string`|fn|priv|56-97|def _is_in_string(line: str, pos: int, string_delimiters:...|
|`_remove_inline_comment`|fn|priv|98-141|def _remove_inline_comment(line: str, single_comment: str,|
|`_is_python_docstring_line`|fn|priv|142-155|def _is_python_docstring_line(line: str) -> bool|
|`_format_result`|fn|priv|156-165|def _format_result(entries: list[tuple[int, str]]) -> str|
|`compress_source`|fn|pub|166-335|def compress_source(source: str, language: str) -> str|
|`compress_file`|fn|pub|336-357|def compress_file(filepath: str, language: str | None = N...|
|`main`|fn|pub|358-383|def main()|


---

# compress_files.py | Python | 124L | 4 symbols | 5 imports | 6 comments
> Path: `src/usereq/compress_files.py`
- @brief Compress and concatenate multiple source files.
- @details Uses the compress module to strip comments and whitespace from each input file, then concatenates results with a compact header per file for unique identification by an LLM agent.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import os
import sys
from pathlib import Path
from .compress import compress_file, detect_language
import argparse
```

## Definitions

### fn `def _extract_line_range(compressed_with_line_numbers: str) -> tuple[int, int]` `priv` (L17-34)
- @brief Extract source line interval from compressed output with <n>: prefixes.
- @details Parses the first token of each line as an integer line number.
- @param compressed_with_line_numbers {str} Line-numbered compressed payload emitted by compress_file (SRS-605).
- @return {Tuple[int, int]} Tuple (line_start, line_end) derived from preserved `<n>:` prefixes; returns (0, 0) when no prefixed lines exist.

### fn `def _format_output_path(filepath: str, output_base: Path | None) -> str` `priv` (L35-48)
- @brief Build the header-visible path for one compressed source file.
- @details Implements the _format_output_path function behavior with deterministic control flow.
- @param filepath Absolute or relative source file path.
- @param output_base Project-home base used to relativize output paths.
- @return Original filepath when output_base is None; otherwise POSIX relative path from output_base.

### fn `def compress_files(filepaths: list[str],` (L49-102)
- @brief Compress multiple source files and concatenate with identifying headers, always emitting line numbers.
- @details Each file is compressed with unconditional comment removal (SRS-608) and emitted as: header line `@@@ <path> | <lang>`, line-range metadata `> Lines: <start>-<end>`, and a fenced code block whose lines carry `<n>:` original line-number prefixes. No line-number toggle parameter exists (SRS-607). Files are separated by a blank line.
- @param filepaths {List[str]} List of source file paths.
- @param verbose {bool} If True, emits progress status messages on stderr.
- @param output_base {Path | None} Project-home base used to render header paths as relative paths.
- @return {str} Concatenated line-numbered compressed output string (SRS-605, SRS-607).
- @throws ValueError If no files could be processed.

### fn `def main()` (L103-122)
- @brief Execute the multi-file compression CLI command.
- @details Parses command-line arguments, calls `compress_files`, and prints the line-numbered output or errors. No line-number option is defined (SRS-606); output is always line-numbered (SRS-605).
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_extract_line_range`|fn|priv|17-34|def _extract_line_range(compressed_with_line_numbers: str...|
|`_format_output_path`|fn|priv|35-48|def _format_output_path(filepath: str, output_base: Path ...|
|`compress_files`|fn|pub|49-102|def compress_files(filepaths: list[str],|
|`main`|fn|pub|103-122|def main()|


---

# config_cli.py | Python | 1861L | 66 symbols | 14 imports | 69 comments
> Path: `src/usereq/config_cli.py`
- @brief Configuration CLI operations and deterministic tree rendering.
- @details Implements the canonical configuration interface of the useReq CLI:
typed path resolution, strict schema validation, atomic persistence, JSON reads, and the
single recursive tree renderer shared by `--print` and `--info` (SRS-519..SRS-545).
The module never imports `usereq.cli`; callers pass the resolved configuration file path
of the addressed storage scope and translate `ConfigError` into the CLI error channel.
Storage scopes (SRS-774): global-scoped keys persist in `~/.config/cli-usereq/config.json`;
project-scoped keys persist in `<prj-base>/.usereq.conf`. Both files persist all canonical
defaults of their storage scope whenever missing on read or write while preserving
pre-existing values (SRS-768, SRS-769, SRS-770, SRS-771, SRS-798, SRS-799).
@author useReq
@version 0.75.3

## Imports
```
from __future__ import annotations
import copy
import json
import os
import shlex
import stat
import tempfile
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from .config_schema import (
from .table_style import bottom_border, header_separator, top_border
```

## Definitions

- var `BRANCH = "├── "` (L55)
- var `LAST = "└── "` (L58)
- @brief Structural marker for a configuration node with a later sibling (SRS-524)."""
- var `INDENT = "    "` (L61)
- @brief Structural marker for the final configuration sibling at its depth (SRS-524)."""
- var `CONTINUE = "│   "` (L64)
- @brief Exact four-ASCII-space ancestor prefix segment (SRS-524)."""
- var `PROJECT_BASE_ARG = " --prj-base <path>"` (L70)
- @brief Sentinel marking an absent optional configuration value (SRS-527)."""
### class `class ConfigError(Exception)` : Exception (L74-91)
- @brief Argument suffix appended to published write examples of project-scoped parameters (SRS-779)."""
- @brief Expected configuration CLI failure with an English diagnostic.
- @details Carries the diagnostic text and the process exit code consumed by the CLI dispatcher so configuration failures never leak stack traces (SRS-532).
- fn `def __init__(self, message: str, code: int = 1) -> None` `priv` (L81-91)
  - @brief Expected configuration CLI failure with an English diagnostic.
  - @brief Initialize one configuration failure payload.
  - @details Carries the diagnostic text and the process exit code consumed by the CLI
dispatcher so configuration failures never leak stack traces (SRS-532).
  - @param message {str} English diagnostic text written to stderr.
  - @param code {int} Process exit code bound to the failure category.

### class `class RenderNode` `@dataclass` (L93-108)
- @brief One real configuration node of the rendered tree.
- @details Holds the canonical token, canonical path, node kind, the finalized heading line, attached detail blocks, and real child nodes. Tree topology derives exclusively from `children`; details never create structural depth (SRS-524, SRS-525).

### class `class Target` `@dataclass` (L110-124)
- @brief Resolved configuration path describing the operation target.
- @details `op` is one of `node`, `array_item`, `append`, `insert`, `dict_field`, or `map_key`. `container` is the mutable parent list/dictionary, `key` the list index or dictionary key, and `spec` the schema node governing the target value (SRS-533, SRS-534).

### fn `def default_config(keys: Sequence[str] = CONFIG_KEYS) -> dict[str, Any]` (L125-144)
- @brief Build the default configuration of the requested canonical keys from the schema.
- @details Defaults are deep-copied so callers never mutate the shared schema objects (SRS-521, SRS-529). A key subset selects one storage scope: `GLOBAL_CONFIG_KEYS` for `~/.config/cli-usereq/config.json` and `PROJECT_CONFIG_KEYS` for `<prj-base>/.usereq.conf` (SRS-774). Complexity: O(K) over K requested keys.
- @param keys {Sequence[str]} Canonical top-level keys to materialize; defaults to every key.
- @return {dict[str, Any]} Configuration payload holding the default of each requested key.

### fn `def read_raw_payload(config_path: Path) -> dict[str, Any]` (L145-175)
- @brief Read the raw configuration JSON payload without applying defaults.
- @details Only the raw stored payload is returned; unknown keys are preserved here and dropped by the canonical writer (SRS-528, SRS-530).
- @param config_path {Path} Absolute global configuration file path.
- @return {dict[str, Any]} Parsed JSON object; empty dictionary when the file is absent.
- @throws {ConfigError} Raised when the file is unreadable, not JSON, or not a JSON object.

### fn `def _type_name(value: Any) -> str` `priv` (L176-194)
- @brief Return a stable English type name for one JSON value.
- @param value {Any} Parsed JSON value.
- @return {str} JSON type name used inside diagnostics.

### fn `def validate_node(node: SchemaNode, value: Any, path: str) -> None` (L195-297)
- @brief Validate one value against its schema node, including nested values.
- @details Covers primitives, enums, arrays, map keys, fixed-field dictionaries, required fields, the Command `cmd` cross-field constraint, and the `scan-by-dir` capability cross-field constraint (SRS-530, SRS-536, SRS-586).
- @param node {SchemaNode} Schema node governing the value.
- @param value {Any} Parsed JSON value to validate.
- @param path {str} Canonical path used inside diagnostics.
- @return {None} Function return value.
- @throws {ConfigError} Raised with an English diagnostic on any schema violation.

### fn `def _normalize_static_check_map(` `priv` (L298-299)

### fn `def _normalize_effective_values(config: dict[str, Any]) -> dict[str, Any]` `priv` (L331-365)
- @brief Merge validated per-language static-check overrides over packaged defaults.
- @brief Normalize project directory values and static-check language objects in place.
- @details Starts from `default_static_check_map()` (all 20 packaged defaults) and
overlays each stored language entry: omitted `"checkers"` inherits the language's
packaged default list and omitted `"enabled"` derives `"enable"` when non-empty else
`"disable"` (SRS-424, SRS-781, SRS-791). Complexity: O(L + E) over languages and
checker entries. Side effects: none.
- @details Applies `normalize_relative_dir` to `docs-dir`, `tests-dir`, and `src-dir` elements (rejecting empty normalized paths) and completes any partial `static-check` language objects per SRS-791. Complexity: O(L + E + S). Side effects: mutates `config`.
- @param raw_map {Mapping[str, Any]} Validated raw `"static-check"` object from storage.
- @param config {dict[str, Any]} Validated configuration dictionary.
- @return {dict[str, dict[str, Any]]} Effective merged per-language static-check map.
- @return {dict[str, Any]} The normalized configuration dictionary.
- @throws {ConfigError} Raised when a normalized directory string becomes empty.
- @satisfies SRS-424, SRS-781, SRS-791
- @satisfies SRS-788, SRS-791

### fn `def normalize_config(` (L366-367)

### fn `def _has_missing_defaults(raw: Mapping[str, Any], keys: Sequence[str]) -> bool` `priv` (L397-430)
- @brief Merge a raw payload over the schema defaults and validate stored values.
- @brief Detect whether a raw stored configuration payload omits any hardcoded default.
- @details Keys outside `keys` are outside the addressed storage scope and are ignored
here (SRS-288, SRS-530, SRS-769). Project directory keys normalize via
`normalize_relative_dir` (SRS-788), and `static-check` merges stored per-language
overrides over `default_static_check_map()` (SRS-424, SRS-781, SRS-791). Complexity:
O(K + L + E). Side effects: none.
- @details Checks top-level canonical keys in `keys` and, when `"static-check"` belongs to `keys`, verifies that every canonical language in `STATIC_CHECK_LANGUAGES` is present as a mapping declaring both `"enabled"` and `"checkers"` (SRS-771, SRS-791, SRS-798, SRS-799). Complexity: O(K + L) over K keys and L canonical languages. Side effects: none.
- @param payload {dict[str, Any]} Raw stored JSON payload.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope; every
other key of `payload` is ignored.
- @param raw {Mapping[str, Any]} Raw stored JSON object loaded from disk (empty when absent).
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {dict[str, Any]} Effective configuration holding every requested key.
- @return {bool} True when at least one canonical key or `static-check` language/field is absent; False when every parameter is already persisted.
- @throws {ConfigError} Raised when a stored canonical value violates the schema.
- @satisfies SRS-288, SRS-424, SRS-530, SRS-769, SRS-781, SRS-788, SRS-791
- @satisfies SRS-771, SRS-791, SRS-798, SRS-799

### fn `def _build_complete_payload(` `priv` (L431-436)

### fn `def sync_missing_defaults(` (L479-483)
- @brief Materialize a complete scope payload filling only absent canonical defaults.
- @details Preserves every pre-existing canonical value in `raw`, fills missing top-level
keys from schema defaults, and merges `"static-check"` over `default_static_check_map()`
so all 20 canonical languages declare `"enabled"` and `"checkers"` (SRS-424, SRS-770,
SRS-771, SRS-791, SRS-798). When `normalize_dirs` is True, normalizes `docs-dir`,
`tests-dir`, and `src-dir` through `normalize_relative_dir` (SRS-788). When
`preserve_unknown` is True, retains keys outside `CONFIG_KEYS` (SRS-789). Complexity:
O(K + L + E). Side effects: none.
- @param raw {Mapping[str, Any]} Stored or merged input mapping.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param normalize_dirs {bool} True on explicit writes to normalize directory strings.
- @param preserve_unknown {bool} True to keep non-canonical keys outside `CONFIG_KEYS`.
- @return {dict[str, Any]} Complete payload ready for atomic persistence.
- @satisfies SRS-424, SRS-770, SRS-771, SRS-788, SRS-789, SRS-791, SRS-798

### fn `def load_effective_config(` (L515-520)
- @brief Read, validate, and backfill missing hardcoded defaults into one configuration file.
- @details Reads raw JSON from `config_path` (empty dict when absent), validates every
stored canonical parameter of `keys` via `normalize_config` before any write so
malformed or schema-invalid files are never mutated (SRS-530, SRS-799), skips disk
writes when the file exists and every canonical key and `static-check` language field
is already present (SRS-799), and otherwise atomically persists missing defaults while
preserving pre-existing stored values and optional unknown keys (SRS-387, SRS-531,
SRS-771, SRS-787, SRS-789, SRS-798). Complexity: O(K + L + E) plus optional file write.
Side effects: at most one atomic configuration file write when defaults are missing.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
- @return {dict[str, Any]} Validated effective configuration holding every key in `keys`.
- @throws {ConfigError} Raised when the file is unreadable, invalid JSON, schema-invalid,
or cannot be written; no mutation occurs on validation failure.
- @satisfies SRS-387, SRS-530, SRS-531, SRS-771, SRS-787, SRS-789, SRS-798, SRS-799

### fn `def load_merged_effective_config(` (L549-554)
- @brief Load and validate the effective configuration for one configuration command.
- @details When `persist_missing` is True, delegates to `sync_missing_defaults` so missing
hardcoded defaults (including an absent file) are persisted without altering pre-existing
values or rewriting complete files (SRS-771, SRS-798, SRS-799). Write commands pass
`persist_missing=False` prior to validating a requested mutation so rejected writes
leave the file untouched (SRS-530). Complexity: O(K + L + E). Side effects: at most
one atomic write when `persist_missing` is True and defaults are missing.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param persist_missing {bool} When True, persist missing defaults back to `config_path`.
- @param preserve_unknown {Optional[bool]} Whether to keep non-canonical keys; defaults to
True for `PROJECT_CONFIG_KEYS` and False otherwise.
- @return {dict[str, Any]} Effective configuration with defaults applied.
- @throws {ConfigError} Raised when the file is unreadable, schema-invalid, or unwritable.
- @satisfies SRS-530, SRS-771, SRS-798, SRS-799

### fn `def write_config(` (L597-602)
- @brief Load the effective configuration merged over both storage scopes.
- @details Resolution order: schema defaults of every canonical key, then global-scoped
keys of `global_path`, then project-scoped keys of `project_path` when supplied;
project-scoped keys keep in-memory defaults when `project_path` is None (SRS-773,
SRS-775, SRS-771). Global-scoped keys are never read from `project_path` and
project-scoped keys are never read from `global_path` (SRS-388, SRS-776). Missing
hardcoded defaults are persisted to each synchronized scope file without altering
pre-existing values (SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: at
most one atomic write per synchronized scope file when defaults are missing.
- @param global_path {Path} Absolute user-global configuration file path.
- @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None
when no `--prj-base` was supplied.
- @param sync_global {bool} When True, persist missing global defaults into `global_path`.
- @param sync_project {bool} When True and `project_path` is not None, persist missing
project defaults into `project_path`.
- @return {dict[str, Any]} Effective configuration holding every canonical key.
- @throws {ConfigError} Raised when either file is unreadable, schema-invalid, or unwritable.
- @satisfies SRS-388, SRS-771, SRS-773, SRS-775, SRS-776, SRS-798, SRS-799

### fn `def ensure_config_file(` (L662-663)
- @brief Atomically persist the configuration payload of one storage scope.
- @details Creates missing parent directories, writes a same-directory temporary file
formatted with two-space indentation and a trailing newline (`\n`, SRS-787), flushes
and fsyncs it, preserves the existing file mode, atomically replaces the target, and
fsyncs the parent directory (SRS-387, SRS-529, SRS-531). Canonical keys are filtered
to `keys` so cross-scope canonical keys are never leaked (SRS-288, SRS-769); when
`preserve_unknown` is True, non-canonical unknown keys outside `CONFIG_KEYS` are
appended after canonical keys (SRS-789). Complexity: O(n) in serialized payload size.
Side effects: filesystem directory creation and atomic file replacement.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param config {dict[str, Any]} Fully validated effective configuration.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
- @return {None} Function return value.
- @throws {ConfigError} Raised when the write fails; the original file is preserved.
- @satisfies SRS-288, SRS-387, SRS-529, SRS-531, SRS-769, SRS-787, SRS-789

### fn `def write_project_config(config_path: Path, payload: Mapping[str, Any]) -> bool` (L686-724)
- @brief Bootstrap an absent configuration file from the schema defaults of `keys`.
- @brief Persist the complete project-local configuration payload with all canonical defaults.
- @details Missing parent directories are created and the file is initialized from the
canonical schema defaults of `keys`; an existing file is never overwritten (SRS-529).
Complexity: O(K + L + E) on creation, O(1) when already present. Side effects: creates
file and parent directories when absent.
- @details Merges `payload` over any existing stored keys in `config_path`, normalizes project-relative directory values (`docs-dir`, `tests-dir`, `src-dir`) via `normalize_relative_dir` (SRS-788), materializes every missing canonical key in `PROJECT_CONFIG_KEYS` and every missing canonical language in `static-check` from packaged defaults (SRS-768, SRS-770, SRS-798), preserves pre-existing values and unknown non-canonical keys outside `CONFIG_KEYS` (SRS-288, SRS-789), and never omits default-equal values or deletes the file. Skips redundant disk rewrites when the existing file already holds the identical complete payload; otherwise persists atomically with trailing `\n` (SRS-531, SRS-787). `--prj-base` and `--git-base` are never persisted (SRS-394). Complexity: O(K + L + E). Side effects: at most one atomic file write.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys materialized by the bootstrap write.
- @param config_path {Path} Absolute `<prj-base>/.usereq.conf` path.
- @param payload {Mapping[str, Any]} Resulting project-scoped payload.
- @return {None} Function return value.
- @return {bool} True when the file was written; False when already identical on disk.
- @throws {ConfigError} Raised when the path is a directory or the bootstrap write fails.
- @throws {ConfigError} Raised when the existing file is unreadable or the atomic write fails; the original file is preserved on write failure.
- @satisfies SRS-387, SRS-529, SRS-531, SRS-787
- @satisfies SRS-288, SRS-387, SRS-394, SRS-531, SRS-768, SRS-769, SRS-770, SRS-787, SRS-788, SRS-789, SRS-798

### fn `def scope_argument_suffix(path: str) -> str` (L725-740)
- @brief Resolve the mandatory `--prj-base` suffix of one published write example path.
- @details The second path token names the top-level parameter; its storage scope decides the suffix (SRS-772, SRS-779). Root-section paths carry no suffix because their scope depends on `--prj-base` presence (SRS-777). Complexity: O(K). No side effects.
- @param path {str} Canonical colon-separated configuration path.
- @return {str} ` --prj-base <path>` when the addressed top-level parameter is project-scoped; empty text otherwise.

### fn `def _parse_index(token: str, path: str) -> int` `priv` (L741-756)
- @brief Parse one non-negative decimal array index token.
- @param token {str} Raw path token.
- @param path {str} Canonical path used inside diagnostics.
- @return {int} Parsed zero-based index.
- @throws {ConfigError} Raised for negative, signed, or non-decimal tokens.

### fn `def _out_of_range(owner_path: str, index: int, length: int) -> ConfigError` `priv` (L757-771)
- @brief Build the out-of-range diagnostic for an array access.
- @param owner_path {str} Canonical path of the owning array parameter.
- @param index {int} Rejected index.
- @param length {int} Current array length.
- @return {ConfigError} English diagnostic describing the valid range and append option.

### fn `def _child_of_section(spec: SchemaNode, token: str, path: str) -> SchemaNode` `priv` (L772-788)
- @brief Resolve one section/dictionary field token or raise an unknown-token error.
- @param spec {SchemaNode} Section or dictionary node holding candidate fields.
- @param token {str} Exact canonical field token.
- @param path {str} Canonical path used inside diagnostics.
- @return {SchemaNode} Matching field node.
- @throws {ConfigError} Raised when the token is not a canonical schema token.

### fn `def resolve_target(config: dict[str, Any], path: str) -> Target` (L789-919)
- @brief Resolve a canonical colon-separated path against the configuration schema.
- @details Paths are resolved token by token against the schema, never against displayed strings; `append`, `+`, and `insert:<Idx>` are recognized only inside array paths (SRS-520, SRS-533, SRS-534).
- @param config {dict[str, Any]} Effective configuration used as the resolution root.
- @param path {str} Canonical colon-separated configuration path.
- @return {Target} Resolved operation target.
- @throws {ConfigError} Raised for empty tokens, unknown tokens, invalid indices, out-of-range indices, and missing dynamic map keys.

### fn `def parse_cli_value(` (L920-921)

### fn `def get_value(config: dict[str, Any], path: str) -> Any` (L968-989)
- @brief Parse one CLI value into the schema type of the target node.
- @brief Read the effective value addressed by one canonical path.
- @details Plain strings are taken verbatim; booleans, arrays, maps, dictionaries, and
sections require JSON text so numbers and booleans stay typed (SRS-530, SRS-535).
- @param spec {SchemaNode} Schema node governing the target value.
- @param text {str} Raw CLI value text.
- @param path {str} Canonical path used inside diagnostics.
- @param reject_collections {bool} True for single-item array writes; rejects JSON arrays
and objects supplied where exactly one item is required.
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @return {Any} Parsed and validated typed value.
- @return {Any} JSON-serializable value addressed by the path.
- @throws {ConfigError} Raised for malformed JSON, invalid types, or schema violations.
- @throws {ConfigError} Raised for invalid paths, absent values, and write-only operations.

### fn `def apply_set(config: dict[str, Any], path: str, text: str) -> dict[str, Any]` (L990-1031)
- @brief Apply one `--set` operation to a copy of the effective configuration.
- @details Supports primitives, whole branches, whole arrays/maps, single array items, append and insert operations, dictionary fields, and dynamic map keys (SRS-530, SRS-533, SRS-534, SRS-535).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @param text {str} Raw CLI value text.
- @return {dict[str, Any]} New validated configuration payload.
- @throws {ConfigError} Raised before mutation when the path or value is invalid.

### fn `def apply_unset(config: dict[str, Any], path: str) -> dict[str, Any]` (L1032-1076)
- @brief Apply one `--unset` operation to a copy of the effective configuration.
- @details Restores declared schema defaults, deletes optional fields and map keys (restoring packaged per-language defaults for `static-check` language keys), and removes array elements while keeping indices contiguous (SRS-530, SRS-533, SRS-536, SRS-770).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @return {dict[str, Any]} New validated configuration payload.
- @throws {ConfigError} Raised for write-only operations, absent keys, and required fields.

### fn `def _display_width(text: str) -> int` `priv` (L1077-1090)
- @brief Measure the terminal display width of one table cell.
- @param text {str} Sanitized cell text.
- @return {int} Display column count honoring wide and combining characters.

### fn `def _sanitize_cell(text: str) -> str` `priv` (L1091-1111)
- @brief Escape control characters so one cell stays on one physical line.
- @param text {str} Raw cell payload.
- @return {str} Printable single-line cell text.

### fn `def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]` (L1112-1145)
- @brief Render one rectangular Unicode box-drawing table.
- @details Column widths derive from the maximum display width of the header and every formatted cell; all borders share the same column boundaries (SRS-539). Borders use the rounded-corner and double-line header separator style (SRS-636, SRS-637).
- @param headers {Sequence[str]} Column header labels.
- @param rows {Sequence[Sequence[str]]} Cell values matching the header count.
- @return {list[str]} Physical table lines without structural tree prefixes.

### fn `def line(cells: Sequence[str]) -> str` (L1132-1139)
- @brief Render one rectangular Unicode box-drawing table.
- @brief Build one padded table content line.
- @details Column widths derive from the maximum display width of the header and every
formatted cell; all borders share the same column boundaries (SRS-539). Borders use
the rounded-corner and double-line header separator style (SRS-636, SRS-637).
- @param headers {Sequence[str]} Column header labels.
- @param rows {Sequence[Sequence[str]]} Cell values matching the header count.
- @return {list[str]} Physical table lines without structural tree prefixes.

### fn `def render_tree(root: RenderNode) -> list[str]` (L1146-1161)
- @brief Render one configuration tree with the mandatory prefix algorithm.
- @details The display root has no structural marker and attached root details use a four-space indent; every real child is emitted by `_emit_node` (SRS-524, SRS-525).
- @param root {RenderNode} Display root of the requested tree.
- @return {list[str]} Complete physical output lines.

### fn `def _emit_node(` `priv` (L1162-1166)

### fn `def render_text(root: RenderNode) -> str` (L1194-1202)
- @brief Emit one real configuration node and its attached details recursively.
- @brief Render one configuration tree as newline-terminated text.
- @details Heading prefix and detail prefix derive only from real sibling topology;
details never receive a structural marker or additional depth (SRS-524, SRS-525).
- @param node {RenderNode} Node to emit.
- @param ancestor_has_next {list[bool]} Per-ancestor later-sibling flags.
- @param is_last {bool} True when the node is the final sibling at its depth.
- @param lines {list[str]} Accumulated output lines.
- @param root {RenderNode} Display root of the requested tree.
- @return {None} Function return value.
- @return {str} Complete output text without a trailing newline.

### fn `def _json_value(value: Any) -> str` `priv` (L1203-1211)
- @brief Encode one value as JSON text for display.
- @param value {Any} JSON-serializable value.
- @return {str} JSON-encoded text with non-ASCII characters preserved.

### fn `def _shell(value: str) -> str` `priv` (L1212-1220)
- @brief Shell-quote one literal value for a copyable command example.
- @param value {str} Literal value.
- @return {str} POSIX shell-quoted value.

### fn `def _example_item(node: SchemaNode) -> str` `priv` (L1221-1231)
- @brief Choose a schema-valid example value for one collection item.
- @param node {SchemaNode} Item schema node.
- @return {str} Example value text.

### fn `def _example_key(map_node: SchemaNode) -> str` `priv` (L1232-1242)
- @brief Choose a schema-valid example key for one dynamic map.
- @param map_node {SchemaNode} Map schema node.
- @return {str} Example key text.

### fn `def _print_marker(spec: SchemaNode, value: Any) -> str` `priv` (L1250-1263)
- @brief Schema-valid alternative example values for string parameters (SRS-541)."""
- @brief Build the default/custom status marker of one primitive parameter.
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @return {str} Empty text for nodes without defaults, otherwise the status marker.

### fn `def _collection_summary(spec: SchemaNode, value: Any, path: str) -> str` `priv` (L1264-1299)
- @brief Build the `--print` value summary of one collection parameter.
- @details Empty collections emit a complete-path action hint instead of an empty table (SRS-537, SRS-539).
- @param spec {SchemaNode} Collection schema node.
- @param value {Any} Current collection value.
- @param path {str} Canonical parameter path.
- @return {str} Collection summary text.

### fn `def _example_map_value(item: SchemaNode) -> str` `priv` (L1300-1314)
- @brief Build one schema-valid example JSON text for a map value.
- @param item {SchemaNode} Map value schema node.
- @return {str} JSON text accepted by the map value schema.

### fn `def _value_cell(spec: SchemaNode, value: Any) -> str` `priv` (L1315-1329)
- @brief Render one table cell value for a configuration value.
- @param spec {SchemaNode} Schema node of the value.
- @param value {Any} JSON-serializable value.
- @return {str} Single-line cell text.

### fn `def _print_parameter_details(` `priv` (L1330-1331)

### fn `def _dictionary_fields(spec: SchemaNode) -> tuple[SchemaNode, ...]` `priv` (L1375-1387)
- @brief Build the attached `--print` details of one parameter node.
- @brief Resolve the fixed field set documented by an `Item Schema` table.
- @details Non-empty collections attach measured rectangular tables; scalars attach no
details (SRS-537, SRS-539).
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @param path {str} Canonical parameter path.
- @param spec {SchemaNode} Array or dictionary schema node.
- @return {list[list[str]]} Attached detail blocks rendered with the owner prefix.
- @return {tuple[SchemaNode, ...]} Fixed fields, or an empty tuple for primitives.

### fn `def _item_schema_table(fields: Sequence[SchemaNode]) -> list[str]` `priv` (L1388-1417)
- @brief Render the `Item Schema` table of one fixed-field dictionary.
- @param fields {Sequence[SchemaNode]} Fixed field schema nodes.
- @return {list[str]} Table lines.

### fn `def _array_examples(spec: SchemaNode, path: str) -> list[list[str]]` `priv` (L1418-1456)
- @brief Build the attached `--info` command examples of one array parameter.
- @details Single-item operations receive exactly one JSON item; the whole-array overwrite receives a JSON array (SRS-535, SRS-541). Every command addressing a project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
- @param spec {SchemaNode} Array schema node.
- @param path {str} Canonical array path.
- @return {list[list[str]]} Detail blocks with complete copyable commands.

### fn `def _info_parameter_details(spec: SchemaNode, path: str) -> list[list[str]]` `priv` (L1457-1540)
- @brief Build the attached `--info` details of one parameter node.
- @details Required dictionary fields without defaults never advertise a reset command (SRS-536, SRS-538, SRS-541). Every published `--set` or `--unset` command addressing a project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
- @param spec {SchemaNode} Parameter schema node.
- @param path {str} Canonical parameter path.
- @return {list[list[str]]} Attached detail blocks with defaults, commands, and tables.

### fn `def _print_parameter_heading(spec: SchemaNode, value: Any, token: str, path: str) -> str` `priv` (L1541-1557)
- @brief Build the `--print` heading of one parameter node.
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @param token {str} Exact canonical node token.
- @param path {str} Canonical node path.
- @return {str} Heading text without structural prefix.

### fn `def _info_parameter_heading(spec: SchemaNode, token: str) -> str` `priv` (L1558-1570)
- @brief Build the `--info` heading of one parameter node.
- @param spec {SchemaNode} Parameter schema node.
- @param token {str} Exact canonical node token.
- @return {str} `Token - [Type: constraints] Description` heading text.

### fn `def _build_node(` `priv` (L1571-1576)

### fn `def _section_heading(path: str, info: bool) -> str` `priv` (L1623-1635)
- @brief Build one real configuration node for the requested display mode.
- @brief Build the section heading carrying the canonical path badge.
- @details Only sections expose real child nodes; metadata and tables stay attached
details (SRS-522, SRS-525, SRS-540).
- @param spec {SchemaNode} Schema node of the configuration value.
- @param value {Any} Current effective value.
- @param token {str} Exact canonical node token.
- @param path {str} Canonical node path.
- @param info {bool} True for `--info`; False for `--print`.
- @param path {str} Canonical section path.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Renderable node with attached details and real children.
- @return {str} `Token - [Path: <full canonical path>]` heading text.

### fn `def build_full_tree(config: dict[str, Any], info: bool) -> RenderNode` (L1636-1656)
- @brief Build the complete configuration tree for `--print` or `--info`.
- @param config {dict[str, Any]} Effective configuration.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Virtual display root holding the `Configuration` section.

### fn `def build_subtree(config: dict[str, Any], path: str, info: bool) -> RenderNode` (L1657-1680)
- @brief Build the requested subtree or parameter display.
- @details No ancestors are invented; the requested node becomes the display root with four-space-indented details and normally rendered real children (SRS-526).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Requested node as the unconnected display root.
- @throws {ConfigError} Raised for unknown paths and non-displayable collection elements.

### fn `def persist_config(` (L1681-1684)

### fn `def handle_get(` (L1706-1712)
- @brief Persist one mutated effective configuration into its storage scope.
- @details Global scope writes the scope-filtered payload with materialized defaults
(SRS-529, SRS-531); project scope writes through `write_project_config` persisting all
canonical project keys and all 20 static-check languages plus preserved unknown keys
(SRS-768, SRS-770, SRS-789, SRS-798). Complexity: O(K + L + E). Side effects: one
atomic configuration file write.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param config {dict[str, Any]} Validated configuration produced by `apply_set` or `apply_unset`.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {None} Function return value.
- @throws {ConfigError} Raised when the atomic write fails; the original file is preserved.
- @satisfies SRS-529, SRS-531, SRS-768, SRS-770, SRS-789, SRS-798

### fn `def handle_set(` (L1737-1742)
- @brief Execute one `--get` read and return JSON text.
- @details Uses `config` when preloaded by the scope-merging CLI dispatcher; otherwise loads
`config_path` through `load_effective_config` and persists missing defaults when
`persist_missing` is True (SRS-527, SRS-775, SRS-798). Complexity: O(K + L + E).
Side effects: optional atomic default backfill when `config` is None.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param config {Optional[dict[str, Any]]} Preloaded effective configuration, e.g. the
SRS-775 merge of both scopes; None loads `config_path`.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param persist_missing {bool} True to persist missing defaults on read when `config` is None.
- @return {str} JSON-encoded value text.
- @throws {ConfigError} Raised for invalid paths or schema-invalid stored values.
- @satisfies SRS-527, SRS-775, SRS-798

### fn `def handle_unset(` (L1764-1768)
- @brief Execute one `--set` write with validate-before-write atomicity.
- @details Loads the current effective configuration without disk mutation (`persist_missing=False`),
validates the full resulting configuration via `apply_set` so rejected writes never
mutate the stored file (SRS-530), and atomically persists the complete scope payload
including all missing canonical defaults through `persist_config` (SRS-531, SRS-768,
SRS-770, SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param text {str} Raw CLI value text.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {None} Function return value.
- @throws {ConfigError} Raised before mutation when the operation is invalid.
- @satisfies SRS-530, SRS-531, SRS-768, SRS-770, SRS-776, SRS-798

### fn `def handle_write_config(config_path: Path) -> None` (L1789-1810)
- @brief Execute one `--unset` write with validate-before-write atomicity.
- @brief Persist schema defaults for global-scoped parameters missing from the stored payload.
- @details Loads the current effective configuration without disk mutation (`persist_missing=False`),
validates the reset/removal via `apply_unset` so rejected operations never mutate the
stored file (SRS-530, SRS-536), and atomically persists the complete scope payload
including restored schema defaults through `persist_config` (SRS-531, SRS-768, SRS-770,
SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
- @details Delegates to `sync_missing_defaults(config_path, GLOBAL_CONFIG_KEYS)` which bootstraps an absent user-global configuration file from global-scoped schema defaults (SRS-529), validates the complete resulting global-scoped configuration before any write (SRS-530), writes the merged payload through the SRS-531 atomic writer only when at least one global-scoped canonical top-level parameter is missing from the stored payload, and never alters the stored value of any parameter already present (SRS-593, SRS-594, SRS-595, SRS-596, SRS-597). Addresses only `~/.config/cli-usereq/config.json` and ignores `--prj-base`; project-scoped keys are never written (SRS-778). Complexity: O(K) over K global-scoped top-level keys. Side effects: at most one atomic configuration write; no write occurs when every global-scoped key is already present.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param config_path {Path} Absolute user-global configuration file path.
- @return {None} Function return value.
- @return {None} Function return value.
- @throws {ConfigError} Raised before mutation when the operation is invalid.
- @throws {ConfigError} Raised when the file is unreadable, a stored canonical value violates the schema, or the atomic write fails; the stored file is preserved.
- @satisfies SRS-530, SRS-531, SRS-536, SRS-768, SRS-770, SRS-776, SRS-798
- @satisfies SRS-529, SRS-530, SRS-531, SRS-593, SRS-594, SRS-595, SRS-596, SRS-597, SRS-778

### fn `def handle_print_raw(config_path: Path) -> bytes` (L1811-1828)
- @brief Return the unmodified on-disk user-global configuration file bytes.
- @details Never reformats, prepends a heading, or appends explanatory text (SRS-528); addresses only `~/.config/cli-usereq/config.json` and ignores `--prj-base` (SRS-778).
- @param config_path {Path} Absolute user-global configuration file path.
- @return {bytes} Raw file bytes exactly as stored.
- @throws {ConfigError} Raised when the bootstrapped file cannot be read.

### fn `def handle_display(` (L1829-1836)

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`BRANCH`|var|pub|55||
|`LAST`|var|pub|58||
|`INDENT`|var|pub|61||
|`CONTINUE`|var|pub|64||
|`PROJECT_BASE_ARG`|var|pub|70||
|`ConfigError`|class|pub|74-91|class ConfigError(Exception)|
|`ConfigError.__init__`|fn|priv|81-91|def __init__(self, message: str, code: int = 1) -> None|
|`RenderNode`|class|pub|93-108|class RenderNode|
|`Target`|class|pub|110-124|class Target|
|`default_config`|fn|pub|125-144|def default_config(keys: Sequence[str] = CONFIG_KEYS) -> ...|
|`read_raw_payload`|fn|pub|145-175|def read_raw_payload(config_path: Path) -> dict[str, Any]|
|`_type_name`|fn|priv|176-194|def _type_name(value: Any) -> str|
|`validate_node`|fn|pub|195-297|def validate_node(node: SchemaNode, value: Any, path: str...|
|`_normalize_static_check_map`|fn|priv|298-299|def _normalize_static_check_map(|
|`_normalize_effective_values`|fn|priv|331-365|def _normalize_effective_values(config: dict[str, Any]) -...|
|`normalize_config`|fn|pub|366-367|def normalize_config(|
|`_has_missing_defaults`|fn|priv|397-430|def _has_missing_defaults(raw: Mapping[str, Any], keys: S...|
|`_build_complete_payload`|fn|priv|431-436|def _build_complete_payload(|
|`sync_missing_defaults`|fn|pub|479-483|def sync_missing_defaults(|
|`load_effective_config`|fn|pub|515-520|def load_effective_config(|
|`load_merged_effective_config`|fn|pub|549-554|def load_merged_effective_config(|
|`write_config`|fn|pub|597-602|def write_config(|
|`ensure_config_file`|fn|pub|662-663|def ensure_config_file(|
|`write_project_config`|fn|pub|686-724|def write_project_config(config_path: Path, payload: Mapp...|
|`scope_argument_suffix`|fn|pub|725-740|def scope_argument_suffix(path: str) -> str|
|`_parse_index`|fn|priv|741-756|def _parse_index(token: str, path: str) -> int|
|`_out_of_range`|fn|priv|757-771|def _out_of_range(owner_path: str, index: int, length: in...|
|`_child_of_section`|fn|priv|772-788|def _child_of_section(spec: SchemaNode, token: str, path:...|
|`resolve_target`|fn|pub|789-919|def resolve_target(config: dict[str, Any], path: str) -> ...|
|`parse_cli_value`|fn|pub|920-921|def parse_cli_value(|
|`get_value`|fn|pub|968-989|def get_value(config: dict[str, Any], path: str) -> Any|
|`apply_set`|fn|pub|990-1031|def apply_set(config: dict[str, Any], path: str, text: st...|
|`apply_unset`|fn|pub|1032-1076|def apply_unset(config: dict[str, Any], path: str) -> dic...|
|`_display_width`|fn|priv|1077-1090|def _display_width(text: str) -> int|
|`_sanitize_cell`|fn|priv|1091-1111|def _sanitize_cell(text: str) -> str|
|`format_table`|fn|pub|1112-1145|def format_table(headers: Sequence[str], rows: Sequence[S...|
|`line`|fn|pub|1132-1139|def line(cells: Sequence[str]) -> str|
|`render_tree`|fn|pub|1146-1161|def render_tree(root: RenderNode) -> list[str]|
|`_emit_node`|fn|priv|1162-1166|def _emit_node(|
|`render_text`|fn|pub|1194-1202|def render_text(root: RenderNode) -> str|
|`_json_value`|fn|priv|1203-1211|def _json_value(value: Any) -> str|
|`_shell`|fn|priv|1212-1220|def _shell(value: str) -> str|
|`_example_item`|fn|priv|1221-1231|def _example_item(node: SchemaNode) -> str|
|`_example_key`|fn|priv|1232-1242|def _example_key(map_node: SchemaNode) -> str|
|`_print_marker`|fn|priv|1250-1263|def _print_marker(spec: SchemaNode, value: Any) -> str|
|`_collection_summary`|fn|priv|1264-1299|def _collection_summary(spec: SchemaNode, value: Any, pat...|
|`_example_map_value`|fn|priv|1300-1314|def _example_map_value(item: SchemaNode) -> str|
|`_value_cell`|fn|priv|1315-1329|def _value_cell(spec: SchemaNode, value: Any) -> str|
|`_print_parameter_details`|fn|priv|1330-1331|def _print_parameter_details(|
|`_dictionary_fields`|fn|priv|1375-1387|def _dictionary_fields(spec: SchemaNode) -> tuple[SchemaN...|
|`_item_schema_table`|fn|priv|1388-1417|def _item_schema_table(fields: Sequence[SchemaNode]) -> l...|
|`_array_examples`|fn|priv|1418-1456|def _array_examples(spec: SchemaNode, path: str) -> list[...|
|`_info_parameter_details`|fn|priv|1457-1540|def _info_parameter_details(spec: SchemaNode, path: str) ...|
|`_print_parameter_heading`|fn|priv|1541-1557|def _print_parameter_heading(spec: SchemaNode, value: Any...|
|`_info_parameter_heading`|fn|priv|1558-1570|def _info_parameter_heading(spec: SchemaNode, token: str)...|
|`_build_node`|fn|priv|1571-1576|def _build_node(|
|`_section_heading`|fn|priv|1623-1635|def _section_heading(path: str, info: bool) -> str|
|`build_full_tree`|fn|pub|1636-1656|def build_full_tree(config: dict[str, Any], info: bool) -...|
|`build_subtree`|fn|pub|1657-1680|def build_subtree(config: dict[str, Any], path: str, info...|
|`persist_config`|fn|pub|1681-1684|def persist_config(|
|`handle_get`|fn|pub|1706-1712|def handle_get(|
|`handle_set`|fn|pub|1737-1742|def handle_set(|
|`handle_unset`|fn|pub|1764-1768|def handle_unset(|
|`handle_write_config`|fn|pub|1789-1810|def handle_write_config(config_path: Path) -> None|
|`handle_print_raw`|fn|pub|1811-1828|def handle_print_raw(config_path: Path) -> bytes|
|`handle_display`|fn|pub|1829-1836|def handle_display(|


---

# config_schema.py | Python | 688L | 33 symbols | 6 imports | 45 comments
> Path: `src/usereq/config_schema.py`
- @brief Canonical configuration schema for the user-global and project-local useReq configuration files.
- @details Single source of truth for the persisted configuration parameter set: section and
parameter tokens, node kinds, defaults, constraints, canonical paths, and storage scope. The
path resolver, typed value parser, tree renderer, and help generator of `usereq.config_cli`
consume this schema, so `--print`, `--info`, `--get`, `--set`, and `--unset` never maintain
duplicated parameter lists (SRS-521, SRS-542, SRS-774). Storage scopes: `providers` and
`auto-install` are global-scoped and persist in `~/.config/cli-usereq/config.json`;
`docs-dir`, `tests-dir`, `src-dir`, and `static-check` are project-scoped and persist in
`<prj-base>/.usereq.conf` with all canonical defaults saved when missing while preserving
pre-existing values (SRS-288, SRS-769, SRS-770, SRS-798).
The default `static-check` map is not declared in code:
it is loaded once at application bootstrap from the packaged resource
`static-check-default-config.json` beside this module (SRS-728, SRS-729).
@author useReq
@version 0.75.3

## Imports
```
from __future__ import annotations
import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
```

## Definitions

- var `KIND_SECTION = "section"` (L28)
- var `KIND_STRING = "string"` (L31)
- @brief Schema node kind for a named configuration section (SRS-523)."""
- var `KIND_BOOLEAN = "boolean"` (L34)
- @brief Schema node kind for a plain text value (SRS-521)."""
- var `KIND_ARRAY = "array"` (L37)
- @brief Schema node kind for a JSON boolean value (SRS-521)."""
- var `KIND_MAP = "map"` (L40)
- @brief Schema node kind for an ordered list value (SRS-533, SRS-534)."""
- var `KIND_DICTIONARY = "dictionary"` (L43)
- @brief Schema node kind for a dynamic string-keyed dictionary value (SRS-521)."""
- var `SCOPE_GLOBAL = "global"` (L46)
- @brief Schema node kind for a fixed-field dictionary value (SRS-540)."""
- var `SCOPE_PROJECT = "project"` (L49)
- @brief Storage scope of parameters persisted in `~/.config/cli-usereq/config.json` (SRS-774)."""
- var `PROJECT_CONFIG_FILENAME = ".usereq.conf"` (L52)
- @brief Storage scope of parameters persisted in `<prj-base>/.usereq.conf` (SRS-774)."""
- var `DEFAULT_DOCS_DIR = "usereq/docs"` (L58)
- @brief Sentinel marking a schema node without a declared default value (SRS-536)."""
- var `DEFAULT_TESTS_DIR = "tests"` (L61)
- @brief Default docs-dir value when the configuration stores no docs-dir entry (SRS-359)."""
- var `DEFAULT_SRC_DIRS = ("src",)` (L64)
- @brief Default tests-dir value when the configuration stores no tests-dir entry (SRS-361)."""
- var `DEFAULT_AUTO_INSTALL = True` (L67)
- @brief Default src-dir list when the configuration stores no src-dir entry (SRS-362)."""
- var `VALID_PROVIDER_NAMES = (` (L70)
- @brief Default auto-install state when the configuration stores no entry (SRS-420)."""
- var `STATIC_CHECK_LANGUAGES = (` (L92)
- @brief Short English meaning rendered by the providers `Allowed Values` table (SRS-538)."""
- var `STATIC_CHECK_MODULES = ("Command",)` (L116)
- @brief Canonical static-check language keys usable as `static-check` map keys (SRS-249, SRS-540)."""
### fn `def normalize_relative_dir(value: str) -> str` (L146-165)
- @brief Command `cmd` basenames with a project config-file scan contract (SRS-649, SRS-786).
- @brief Normalize a project-relative directory string into trailing-slash-free POSIX form.
- @details Members resolve omitted `scan-by-config` to `True` and supply contract default
arguments when `config-scan-args`/`config-fallback-args` are omitted.
- @details Trims whitespace, rewrites backslashes to `/`, strips leading `./` segments, collapses consecutive `/`, and strips trailing `/` while preserving root `/` and `.`. Complexity: O(n) in path length. Side effects: none.
- @param value {str} Raw relative directory string.
- @return {str} Normalized trailing-slash-free POSIX relative directory string.
- @satisfies SRS-649, SRS-786
- @satisfies SRS-788

### fn `def normalize_static_check_cmd_basename(cmd: Any) -> str` (L166-183)
- @brief Normalize a static-check Command `cmd` value to its lowercased executable basename.
- @details Rewrites backslashes to `/`, extracts the final path segment, and lowercases it so bare names and explicit paths compare identically. Complexity: O(n) in command length. Side effects: none.
- @param cmd {Any} Candidate Command executable name or path.
- @return {str} Lowercased executable basename, or empty string for non-string/blank input.
- @satisfies SRS-584, SRS-649, SRS-785

### fn `def static_check_dir_scan_default(module: Any, cmd: Any = None) -> bool` (L184-201)
- @brief Resolve the default directory-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` is `cppcheck`, `eslint`, `gosec`, or `ruff`; every other module token and non-string tokens are never capable (SRS-584). Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_DIR_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-584 directory-scan-capable entries, False otherwise.
- @satisfies SRS-584, SRS-585, SRS-784

### fn `def static_check_crate_scan_default(module: Any, cmd: Any = None) -> bool` (L202-218)
- @brief Resolve the default crate-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` is `cargo` or `dotnet`. Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_CRATE_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-785 crate-scan-capable entries, False otherwise.
- @satisfies SRS-784, SRS-785

### fn `def static_check_config_scan_default(module: Any, cmd: Any = None) -> bool` (L219-234)
- @brief Resolve the default config-file-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` belongs to `STATIC_CHECK_CONFIG_SCAN_COMMANDS` (`tsc`). Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_CONFIG_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-649 config-scan-capable entries, False otherwise.
- @satisfies SRS-649, SRS-784

- var `DEFAULT_STATIC_CHECK_CONFIG_FILENAME = "static-check-default-config.json"` (L235)
### fn `def load_default_static_check_config(` (L246-247)
- @brief File name of the packaged JSON resource holding the default static-check configuration.
- @details Distributed under `src/usereq/resources/` and shipped as package data (SRS-272,
SRS-274). `load_default_static_check_config` resolves the file lexically beside this
module and parses it once at application bootstrap to initialize `DEFAULT_STATIC_CHECK`
(SRS-728, SRS-729).
- @satisfies SRS-728, SRS-729

### fn `def default_static_check_map() -> dict[str, dict[str, Any]]` (L345-360)
- @brief Default static-check checker arrays loaded at bootstrap from the packaged
`static-check-default-config.json` resource (SRS-728, SRS-729).
- @brief Build a fresh copy of the packaged default per-language static-check mapping.
- @details Seeds the effective per-language `static-check` overlay merged with project-local
overrides stored in `<prj-base>/.usereq.conf` (SRS-424). Every default entry is a
`Command` entry resolved on the user `PATH` (SRS-244, SRS-338, SRS-675).
- @details Wraps every canonical language in `DEFAULT_STATIC_CHECK` into its SRS-781 enabled object (`{"enabled": "enable", "checkers": [...]}`) using deep copies so callers never mutate module bootstrap data. Complexity: O(L * E) over L languages and E total entries. Side effects: none.
- @return {dict[str, dict[str, Any]]} Fresh per-language default static-check map.
- @satisfies SRS-424, SRS-728, SRS-729, SRS-730
- @satisfies SRS-424, SRS-770, SRS-781

### class `class SchemaNode` `@dataclass(frozen=True)` (L362-395)
- @brief Typed schema node describing one configuration token or collection element.
- @details Nodes form an ordered tree rooted at `CONFIG_SECTION`. A node carries the exact canonical token, the node kind, a concise English description, the textual type label and constraints used by `--info`, the typed default (or `NO_DEFAULT`), enumeration metadata, and the child collection definitions used by validation and rendering (SRS-521, SRS-522, SRS-538). Top-level parameters carry the storage scope selecting their persisted file (SRS-774).
- fn `def has_default(self) -> bool` (L391-395)
  - @brief Return True when the node declares a typed default value (SRS-536).

### fn `def _entry_fields() -> tuple[SchemaNode, ...]` `priv` (L396-500)
- @brief Build the fixed field set of one static-check checker entry (SRS-540).
- @details The three boolean flags declare the SRS-784 scan modes (omitted flags default to `true` for capable commands and `false` otherwise); `config-scan-args` overrides the command contract's default config-file invocation tokens (SRS-650, SRS-786), and `config-fallback-args` overrides the SRS-653/SRS-654 batched per-file fallback tokens. The legacy `config-file`/`config-args`/`file-args` fields are removed and rejected (SRS-782). Complexity: O(1). Side effects: none.
- @return {tuple[SchemaNode, ...]} Ordered `module`, `cmd`, `params`, `scan-by-dir`, `scan-by-crate`, `scan-by-config`, `config-scan-args`, and `config-fallback-args` field nodes.
- @satisfies SRS-540, SRS-584, SRS-585, SRS-649, SRS-782, SRS-784, SRS-785, SRS-786

- var `CONFIG_SECTION = SchemaNode(` (L541)
- @brief Fixed-schema dictionary describing one static-check language object (SRS-781, SRS-791)."""
- var `ROOT_LABEL = "Application_Configuration"` (L622)
- @brief Root schema section holding every persisted configuration parameter (SRS-521)."""
### fn `def schema_parameter(token: str) -> SchemaNode | None` (L639-650)
- @brief Canonical keys persisted in `<prj-base>/.usereq.conf` (SRS-288, SRS-769, SRS-774)."""
- @brief Resolve one canonical top-level parameter node by its exact token.
- @details Matching is case-sensitive and byte-exact against `CONFIG_SECTION.children`; the returned node carries the `scope` selecting the persisted file (SRS-774). Complexity: O(K) over K canonical parameters. No side effects.
- @param token {str} Exact canonical top-level parameter token.
- @return {Optional[SchemaNode]} Matching top-level parameter node, or None for an unknown token.

### fn `def parameter_scope(token: str) -> str | None` (L651-664)
- @brief Resolve the storage scope of one canonical top-level parameter token.
- @details Scope selects the persisted file: global-scoped tokens persist in `~/.config/cli-usereq/config.json` and project-scoped tokens in `<prj-base>/.usereq.conf` (SRS-774, SRS-776). Complexity: O(K). No side effects.
- @param token {str} Exact canonical top-level parameter token.
- @return {Optional[str]} `SCOPE_GLOBAL` or `SCOPE_PROJECT`; None for an unknown token.

### fn `def find_field(node: SchemaNode, token: str) -> SchemaNode | None` (L665-679)
- @brief Look up one ordered child field of a section or dictionary node.
- @details Matching is case-sensitive and byte-exact so path resolution never depends on displayed labels or decorative text (SRS-520, SRS-522).
- @param node {SchemaNode} Section or dictionary node providing the candidate fields.
- @param token {str} Exact canonical field token to resolve.
- @return {Optional[SchemaNode]} Matching field node, or None when the token is unknown.

### fn `def canonical_path(tokens: tuple[str, ...]) -> str` (L680-688)
- @brief Join canonical path tokens with the colon separator.
- @details Empty tokens are rejected by the resolver, so joining never produces an ambiguous empty path segment (SRS-520).
- @param tokens {tuple[str, ...]} Ordered canonical path tokens without the virtual root.
- @return {str} Canonical colon-separated configuration path.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`KIND_SECTION`|var|pub|28||
|`KIND_STRING`|var|pub|31||
|`KIND_BOOLEAN`|var|pub|34||
|`KIND_ARRAY`|var|pub|37||
|`KIND_MAP`|var|pub|40||
|`KIND_DICTIONARY`|var|pub|43||
|`SCOPE_GLOBAL`|var|pub|46||
|`SCOPE_PROJECT`|var|pub|49||
|`PROJECT_CONFIG_FILENAME`|var|pub|52||
|`DEFAULT_DOCS_DIR`|var|pub|58||
|`DEFAULT_TESTS_DIR`|var|pub|61||
|`DEFAULT_SRC_DIRS`|var|pub|64||
|`DEFAULT_AUTO_INSTALL`|var|pub|67||
|`VALID_PROVIDER_NAMES`|var|pub|70||
|`STATIC_CHECK_LANGUAGES`|var|pub|92||
|`STATIC_CHECK_MODULES`|var|pub|116||
|`normalize_relative_dir`|fn|pub|146-165|def normalize_relative_dir(value: str) -> str|
|`normalize_static_check_cmd_basename`|fn|pub|166-183|def normalize_static_check_cmd_basename(cmd: Any) -> str|
|`static_check_dir_scan_default`|fn|pub|184-201|def static_check_dir_scan_default(module: Any, cmd: Any =...|
|`static_check_crate_scan_default`|fn|pub|202-218|def static_check_crate_scan_default(module: Any, cmd: Any...|
|`static_check_config_scan_default`|fn|pub|219-234|def static_check_config_scan_default(module: Any, cmd: An...|
|`DEFAULT_STATIC_CHECK_CONFIG_FILENAME`|var|pub|235||
|`load_default_static_check_config`|fn|pub|246-247|def load_default_static_check_config(|
|`default_static_check_map`|fn|pub|345-360|def default_static_check_map() -> dict[str, dict[str, Any]]|
|`SchemaNode`|class|pub|362-395|class SchemaNode|
|`SchemaNode.has_default`|fn|pub|391-395|def has_default(self) -> bool|
|`_entry_fields`|fn|priv|396-500|def _entry_fields() -> tuple[SchemaNode, ...]|
|`CONFIG_SECTION`|var|pub|541||
|`ROOT_LABEL`|var|pub|622||
|`schema_parameter`|fn|pub|639-650|def schema_parameter(token: str) -> SchemaNode | None|
|`parameter_scope`|fn|pub|651-664|def parameter_scope(token: str) -> str | None|
|`find_field`|fn|pub|665-679|def find_field(node: SchemaNode, token: str) -> SchemaNod...|
|`canonical_path`|fn|pub|680-688|def canonical_path(tokens: tuple[str, ...]) -> str|


---

# doxygen_parser.py | Python | 170L | 6 symbols | 1 imports | 19 comments
> Path: `src/usereq/doxygen_parser.py`
- @brief Doxygen comment parser for extracting structured documentation fields.
- @brief ,
- @details Parses Doxygen-formatted documentation comments and extracts recognized tags (
- @param ,
- @return , etc.) into structured dictionaries for downstream LLM-optimized markdown rendering.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import re
```

## Definitions

- var `DOXYGEN_TAGS = [` (L13)
- var `DOXYGEN_TAG_PATTERN = re.compile(` (L42)
- @brief Regex alternation for non-param tags ordered by descending length."""
### fn `def parse_doxygen_comment(comment_text: str) -> dict[str, list[str]]` (L49-97)
- @brief Compiled regex that matches supported @tag / \\tag tokens."""
- @brief Extract Doxygen fields from a documentation comment block.
- @details Parses both @tag and \\tag syntax. Each tag's content extends until the next tag or end of comment. Multiple occurrences of the same tag accumulate in the returned list. Whitespace is normalized.
- @param comment_text Raw comment string potentially containing Doxygen tags.
- @return Dictionary mapping normalized tag names to lists of extracted content strings.
- @note Returns empty dict if no Doxygen tags are found.
- @see DOXYGEN_TAGS for recognized tag list.

### fn `def _strip_comment_delimiters(text: str) -> str` `priv` (L98-126)
- @brief Remove common comment delimiters from text block.
- @details Strips leading/trailing /**, */, //, #, triple quotes, and intermediate * column markers. Preserves content while removing comment syntax artifacts.
- @param text Raw comment block possibly containing comment delimiters.
- @return Cleaned text with delimiters removed.

### fn `def _normalize_whitespace(text: str) -> str` `priv` (L127-152)
- @brief Normalize internal whitespace in extracted tag content.
- @details Collapses multiple spaces to single space, preserves single newlines, removes redundant blank lines.
- @param text Tag content with potentially irregular whitespace.
- @return Whitespace-normalized content.

### fn `def format_doxygen_fields_as_markdown(doxygen_fields: dict[str, list[str]]) -> list[str]` (L153-170)
- @brief Format extracted Doxygen fields as Markdown bulleted list.
- @details Emits fields in fixed order (DOXYGEN_TAGS) preserving original Doxygen tag tokens with `@` prefix and no `:` suffix. Skips tags not present in input. Each extracted field occurrence is emitted as an independent markdown bullet.
- @param doxygen_fields Dictionary of tag -> content list from parse_doxygen_comment().
- @return List of Markdown lines (each starting with '- ').
- @note Output order matches DOXYGEN_TAGS sequence.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`DOXYGEN_TAGS`|var|pub|13||
|`DOXYGEN_TAG_PATTERN`|var|pub|42||
|`parse_doxygen_comment`|fn|pub|49-97|def parse_doxygen_comment(comment_text: str) -> dict[str,...|
|`_strip_comment_delimiters`|fn|priv|98-126|def _strip_comment_delimiters(text: str) -> str|
|`_normalize_whitespace`|fn|priv|127-152|def _normalize_whitespace(text: str) -> str|
|`format_doxygen_fields_as_markdown`|fn|pub|153-170|def format_doxygen_fields_as_markdown(doxygen_fields: dic...|


---

# find_constructs.py | Python | 334L | 11 symbols | 7 imports | 18 comments
> Path: `src/usereq/find_constructs.py`
- @brief Find and extract specific constructs from source files.
- @details Filters source code constructs (CLASS, FUNCTION, etc.) by type tag and name regex pattern, generating markdown output with complete code extracts.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import os
import re
import sys
from .compress import detect_language
from .doxygen_parser import format_doxygen_fields_as_markdown, parse_doxygen_comment
from .source_analyzer import SourceAnalyzer
import argparse
```

## Definitions

- var `LANGUAGE_TAGS = {` (L19)
### fn `def format_available_tags() -> str` (L43-56)
- @brief Generate formatted list of available TAGs per language.
- @details Iterates LANGUAGE_TAGS dictionary, formats each entry as "- Language: TAG1, TAG2, ..." with language capitalized and tags alphabetically sorted and comma-separated.
- @return Multi-line string listing each language with its supported TAGs.

### fn `def parse_tag_filter(tag_string: str) -> set[str]` (L57-65)
- @brief Parse pipe-separated tag filter into a normalized set.
- @details Splits the input string by pipe character `|` and strips whitespace from each component.
- @param tag_string Raw tag filter string (e.g., "CLASS|FUNCTION").
- @return Set of uppercase tag identifiers.

### fn `def language_supports_tags(lang: str, tag_set: set[str]) -> bool` (L66-76)
- @brief Check if the language supports at least one of the requested tags.
- @details Lookups the language in `LANGUAGE_TAGS` and checks if any of `tag_set` exists in the supported tags.
- @param lang Normalized language identifier.
- @param tag_set Set of requested TAG identifiers.
- @return True if intersection is non-empty, False otherwise.

### fn `def construct_matches(element, tag_set: set[str], pattern: str) -> bool` (L77-94)
- @brief Check if a source element matches tag filter and regex pattern.
- @details Validates the element type and then applies the regex search on the element name.
- @param element SourceElement instance from analyzer.
- @param tag_set Set of requested TAG identifiers.
- @param pattern Regex pattern string to test against element name.
- @return True if element type is in tag_set and name matches pattern.

### fn `def _merge_doxygen_fields(` `priv` (L95-97)

### fn `def _extract_construct_doxygen_fields(element) -> dict[str, list[str]]` `priv` (L112-135)
- @brief Merge Doxygen fields preserving per-tag content order.
- @brief Build aggregate Doxygen fields for one construct.
- @details Appends extra field values to base field lists for matching tags and initializes missing tags. Mutates and returns base_fields.
- @details Uses canonical `element.doxygen_fields` from `SourceAnalyzer.enrich()` and merges only body comments located at construct start (first 3 lines) to retain docstring-style Doxygen blocks while preventing internal-body duplication.
- @param base_fields Canonical field dictionary to update.
- @param extra_fields Additional parsed fields to append.
- @param element SourceElement instance potentially enriched with doxygen_fields and body_comments.
- @return Updated base_fields dictionary.
- @return Dictionary tag->list preserving tag content insertion order.

### fn `def _extract_file_level_doxygen_fields(elements: list) -> dict[str, list[str]]` `priv` (L136-160)
- @brief Extract file-level Doxygen fields from the first comment containing `@file`.
- @details Scans non-inline comment elements in source order and parses the first block containing `@file` or `\\file` markers.
- @param elements SourceAnalyzer output for one source file.
- @return Parsed Doxygen fields from the file-level comment; empty dictionary if absent.

### fn `def format_construct(` (L161-163)

### fn `def find_constructs_in_files(` (L198-202)
- @brief Format a single matched construct for markdown output with complete code extraction.
- @details Copies matched source lines verbatim: comments, docstrings, indentation, and whitespace are preserved (SRS-609); only each line's terminating newline is dropped so one source line maps to exactly one prefixed output line. Inserts Doxygen metadata bullets before the code fence when available.
- @param element SourceElement instance containing line range indices.
- @param source_lines {List[str]} Complete source file content as list of lines.
- @return {str} Formatted markdown block reproducing source lines element.line_start..element.line_end as-is, each prefixed with its absolute `<n>:` line number (SRS-605, SRS-609).

### fn `def main()` (L301-332)
- @brief Find and extract constructs matching tag filter and regex pattern from multiple files, emitting as-is line-numbered code.
- @brief Execute the construct finding CLI command.
- @details Analyzes each file with SourceAnalyzer, filters elements by tag and name pattern, formats results as markdown with file headers. No line-number toggle parameter exists (SRS-607); no comment stripping is performed (SRS-609).
- @details Parses arguments and calls find_constructs_in_files. Handles exceptions by printing errors to stderr.
- @param filepaths {List[str]} List of source file paths.
- @param tag_filter {str} Pipe-separated TAG identifiers (e.g., "CLASS|FUNCTION").
- @param pattern {str} Regex pattern for construct name matching.
- @param verbose {bool} If True, emits progress status messages on stderr.
- @return {str} Concatenated markdown output string with `<n>:` line-numbered as-is construct extracts (SRS-605, SRS-609).
- @return {None} Function return value.
- @throws ValueError If no files could be processed or no constructs found.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`LANGUAGE_TAGS`|var|pub|19||
|`format_available_tags`|fn|pub|43-56|def format_available_tags() -> str|
|`parse_tag_filter`|fn|pub|57-65|def parse_tag_filter(tag_string: str) -> set[str]|
|`language_supports_tags`|fn|pub|66-76|def language_supports_tags(lang: str, tag_set: set[str]) ...|
|`construct_matches`|fn|pub|77-94|def construct_matches(element, tag_set: set[str], pattern...|
|`_merge_doxygen_fields`|fn|priv|95-97|def _merge_doxygen_fields(|
|`_extract_construct_doxygen_fields`|fn|priv|112-135|def _extract_construct_doxygen_fields(element) -> dict[st...|
|`_extract_file_level_doxygen_fields`|fn|priv|136-160|def _extract_file_level_doxygen_fields(elements: list) ->...|
|`format_construct`|fn|pub|161-163|def format_construct(|
|`find_constructs_in_files`|fn|pub|198-202|def find_constructs_in_files(|
|`main`|fn|pub|301-332|def main()|


---

# generate_markdown.py | Python | 158L | 5 symbols | 4 imports | 8 comments
> Path: `src/usereq/generate_markdown.py`
- @brief Generate concatenated markdown from arbitrary source files.
- @details Analyzes each input file with source_analyzer and produces a single markdown output concatenating all results. Prints pack summary to stderr.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import os
import sys
from pathlib import Path
from .source_analyzer import SourceAnalyzer, format_markdown
```

## Definitions

- var `EXT_LANG_MAP = {` (L17)
### fn `def detect_language(filepath: str) -> str | None` (L45-54)
- @brief Extension-to-language normalization map for markdown generation."""
- @brief Detect language from file extension.
- @details Uses EXT_LANG_MAP for extension lookup (case-insensitive).
- @param filepath Path to the source file.
- @return Language identifier string or None if unknown.

### fn `def _format_output_path(filepath: str, output_base: Path | None) -> str` `priv` (L55-68)
- @brief Build the markdown-visible path for one source file.
- @details Implements the _format_output_path function behavior with deterministic control flow.
- @param filepath Absolute or relative source file path.
- @param output_base Project-home base used to relativize output paths.
- @return Original filepath when output_base is None; otherwise POSIX relative path from output_base.

### fn `def generate_markdown(` (L69-72)

### fn `def main()` (L138-156)
- @brief Analyze source files and return concatenated markdown.
- @brief Execute the standalone markdown generation CLI command.
- @details Iterates through files, detecting language, analyzing constructs, and formatting output. Disables legacy comment/exit annotation traces in rendered markdown, emitting only construct references plus Doxygen field bullets when available.
- @details Expects file paths as command-line arguments. Prints generated markdown to stdout.
- @param filepaths List of source file paths to analyze.
- @param verbose If True, emits progress status messages on stderr.
- @param output_base Project-home base used to render file paths in markdown as relative paths.
- @return Concatenated markdown string with all file analyses.
- @return {None} Function return value.
- @throws ValueError If no valid source files are found.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`EXT_LANG_MAP`|var|pub|17||
|`detect_language`|fn|pub|45-54|def detect_language(filepath: str) -> str | None|
|`_format_output_path`|fn|priv|55-68|def _format_output_path(filepath: str, output_base: Path ...|
|`generate_markdown`|fn|pub|69-72|def generate_markdown(|
|`main`|fn|pub|138-156|def main()|


---

# source_analyzer.py | Python | 2280L | 62 symbols | 10 imports | 135 comments
> Path: `src/usereq/source_analyzer.py`
- @brief Multi-language source code analyzer.
- @details Inspired by tree-sitter, this module analyzes source files across multiple programming languages, extracting: - Definitions of functions, methods, classes, structs, enums, traits, interfaces, modules, components and other constructs - Comments (single-line and multi-line) in language-specific syntax - A structured listing of the entire file with line number prefixes
@author GitHub Copilot
@version 0.0.70

## Imports
```
import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from enum import Enum, auto
from .doxygen_parser import parse_doxygen_comment
from usereq.doxygen_parser import parse_doxygen_comment
from .doxygen_parser import format_doxygen_fields_as_markdown
from usereq.doxygen_parser import format_doxygen_fields_as_markdown
```

## Definitions

### class `class ElementType(Enum)` : Enum (L23-53)
- @brief Element types recognized in source code.
- @details Enumeration of all supported syntactic constructs across languages.
- var `FUNCTION = auto()` (L27)
  - @brief Element types recognized in source code.
  - @details Enumeration of all supported syntactic constructs across languages.
- var `METHOD = auto()` (L28)
- var `CLASS = auto()` (L29)
- var `STRUCT = auto()` (L30)
- var `ENUM = auto()` (L31)
- var `TRAIT = auto()` (L32)
- var `INTERFACE = auto()` (L33)
- var `MODULE = auto()` (L34)
- var `IMPL = auto()` (L35)
- var `MACRO = auto()` (L36)
- var `CONSTANT = auto()` (L37)
- var `VARIABLE = auto()` (L38)
- var `TYPE_ALIAS = auto()` (L39)
- var `IMPORT = auto()` (L40)
- var `DECORATOR = auto()` (L41)
- var `COMMENT_SINGLE = auto()` (L42)
- var `COMMENT_MULTI = auto()` (L43)
- var `COMPONENT = auto()` (L44)
- var `PROTOCOL = auto()` (L45)
- var `EXTENSION = auto()` (L46)
- var `UNION = auto()` (L47)
- var `NAMESPACE = auto()` (L48)
- var `PROPERTY = auto()` (L49)
- var `SIGNAL = auto()` (L50)
- var `TYPEDEF = auto()` (L51)

### class `class SourceElement` `@dataclass` (L55-115)
- @brief Element found in source file.
- @details Data class representing a single extracted code construct with its metadata.
- fn `def type_label(self) -> str` (L81-115)
  - @brief Return the normalized printable label for element_type.
  - @details Maps internal ElementType enum to a string representation for reporting.
  - @return Stable uppercase label used in markdown rendering output.

### class `class LanguageSpec` `@dataclass` (L117-128)
- @brief Language recognition pattern specification.
- @details Holds regex patterns and configuration for parsing a specific programming language.

### fn `def build_language_specs() -> dict` (L129-328)
- @brief Build specifications for all supported languages.
- @details Implements the build_language_specs function behavior with deterministic control flow.
- @return {dict} Function return value.

### class `class SourceAnalyzer` (L685-884)
- @brief Multi-language source file analyzer.
- @details Analyzes a source file identifying definitions, comments and constructs for the specified language. Produces structured output with line numbers, inspired by tree-sitter tags functionality.
- fn `def __init__(self)` `priv` (L690-697)
  - @brief Multi-language source file analyzer.
  - @brief Initialize analyzer state with language specifications.
  - @details Analyzes a source file identifying definitions, comments and constructs for the specified language. Produces structured output with line numbers, inspired by tree-sitter tags functionality.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @return {None} Function return value.
- fn `def get_supported_languages(self) -> list` (L698-711)
  - @brief Return list of supported languages (without aliases).
  - @details Implements the get_supported_languages function behavior with deterministic control flow.
  - @return Sorted list of unique language identifiers.
- fn `def analyze(self, filepath: str, language: str) -> list` (L712-867)
  - @brief Analyze a source file and return the list of SourceElement found.
  - @details Reads file content, detects single/multi-line comments, and matches regex patterns for definitions.
  - @param filepath Path to the source file.
  - @param language Language identifier.
  - @return List of SourceElement instances.
  - @throws ValueError If language is not supported.

### fn `def _in_string_context(self, line: str, pos: int, spec: LanguageSpec) -> bool` `priv` (L868-903)
- @brief Check if position pos is inside a string literal.
- @details Implements the _in_string_context function behavior with deterministic control flow.
- @param line The line of code.
- @param pos The column index.
- @param spec The LanguageSpec instance.
- @return True if pos is within a string.

### fn `def _find_comment(self, line: str, spec: LanguageSpec) -> int | None` `priv` (L904-943)
- @brief Find position of single-line comment, ignoring strings.
- @details Implements the _find_comment function behavior with deterministic control flow.
- @param line The line of code.
- @param spec The LanguageSpec instance.
- @return Column index of comment start, or None.

### fn `def _find_block_end(self, lines: list, start_idx: int,` `priv` (L944-1022)
- @brief Find the end of a block (function, class, struct, etc.).
- @details Returns the index (1-based) of the final line of the block. Limits search for performance.
- @param lines List of all file lines.
- @param start_idx Index of the start line.
- @param language Language identifier.
- @param first_line Content of the start line.
- @return 1-based index of the end line.

### fn `def enrich(self, elements: list, language: str,` (L1025-1045)
- @brief Enrich elements with signatures, hierarchy, visibility, inheritance.
- @details Call after analyze() to add metadata for LLM-optimized markdown output. Modifies elements in-place and returns them. If filepath is provided, also extracts body comments and exit points.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @param filepath Input parameter `filepath`.
- @return {list} Function return value.

### fn `def _clean_names(self, elements: list, language: str)` `priv` (L1046-1074)
- @brief Extract clean identifiers from name fields.
- @details Due to regex group nesting, name may contain the full match expression (e.g. 'class MyClass:' instead of 'MyClass'). This method extracts the actual identifier.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @return {None} Function return value.

### fn `def _extract_signatures(self, elements: list, language: str)` `priv` (L1075-1095)
- @brief Extract clean signatures from element extracts.
- @details Implements the _extract_signatures function behavior with deterministic control flow.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @return {None} Function return value.

### fn `def _detect_hierarchy(self, elements: list)` `priv` (L1096-1136)
- @brief Detect parent-child relationships between elements.
- @details Containers (class, struct, module, etc.) remain at depth=0. Non-container elements inside containers get depth=1 and parent_name set.
- @param elements Input parameter `elements`.
- @return {None} Function return value.

### fn `def _extract_visibility(self, elements: list, language: str)` `priv` (L1137-1154)
- @brief Extract visibility/access modifiers from elements.
- @details Implements the _extract_visibility function behavior with deterministic control flow.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @return {None} Function return value.

### fn `def _parse_visibility(self, sig: str, name: str | None,` `priv` (L1155-1206)
- @brief Parse visibility modifier from a signature line.
- @details Implements the _parse_visibility function behavior with deterministic control flow.
- @param sig Input parameter `sig`.
- @param name Input parameter `name`.
- @param language Input parameter `language`.
- @return {Optional[str]} Function return value.

### fn `def _extract_inheritance(self, elements: list, language: str)` `priv` (L1207-1223)
- @brief Extract inheritance/implementation info from class-like elements.
- @details Implements the _extract_inheritance function behavior with deterministic control flow.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @return {None} Function return value.

### fn `def _parse_inheritance(self, first_line: str,` `priv` (L1224-1258)
- @brief Parse inheritance info from a class/struct declaration line.
- @details Implements the _parse_inheritance function behavior with deterministic control flow.
- @param first_line Input parameter `first_line`.
- @param language Input parameter `language`.
- @return {Optional[str]} Function return value.

### fn `def _extract_body_annotations(self, elements: list,` `priv` (L1266-1391)
- @brief Extract comments and exit points from within function/class bodies.
- @details Reads the source file and scans each definition's line range for: - Single-line comments (# or // etc.) - Multi-line comments (docstrings, /* */ blocks) - Exit points (return, yield, raise, throw, panic!, sys.exit) Populates body_comments and exit_points on each element.
- @param elements Input parameter `elements`.
- @param language Input parameter `language`.
- @param filepath Input parameter `filepath`.
- @return {None} Function return value.

### fn `def _extract_doxygen_fields(self, elements: list)` `priv` (L1392-1541)
- @brief Extract Doxygen tag fields from associated documentation comments.
- @details For each non-comment element, resolves the nearest associated documentation comment using language-agnostic adjacency rules: same-line postfix comment (`//!<`, `#!<`, `/**<`), nearest preceding standalone comment block within two lines, or nearest following postfix standalone comment within two lines. When the nearest preceding match is a standalone comment, contiguous preceding standalone comments are merged into one logical block before parsing so multi-line tag sets split across `#`/`//` lines are preserved. Parsed fields are stored in element.doxygen_fields.
- @param elements Input parameter `elements`.
- @return {None} Function return value.

### fn `def _is_file_level_comment(comment) -> bool` `priv` (L1413-1423)
- @brief Extract Doxygen tag fields from associated documentation comments.
- @brief Detect whether a comment block is file-scoped Doxygen metadata.
- @details For each non-comment element, resolves the nearest associated documentation comment using language-agnostic adjacency rules: same-line postfix comment (`//!<`, `#!<`, `/**<`), nearest preceding standalone comment block within two lines, or nearest following postfix standalone comment within two lines. When the nearest preceding match is a standalone comment, contiguous preceding standalone comments are merged into one logical block before parsing so multi-line tag sets split across `#`/`//` lines are preserved. Parsed fields are stored in element.doxygen_fields.
- @details Resolves canonical text from `comment_source` or fallback `extract` and checks for a standalone `@file` or `\\file` tag token; empty comment payloads are treated as non file-level.
- @param elements Input parameter `elements`.
- @param comment {SourceElement} Candidate comment element.
- @return {None} Function return value.
- @return {bool} True when the comment declares file-level metadata and must not be bound to a symbol.

### fn `def _has_blocking_element(comment, elem=elem) -> bool` `priv` (L1447-1469)
- @brief Validate that no non-comment construct exists between comment and target symbol.
- @details Evaluates direct-span and overlap-span blockers in `non_comment_elements`; returns True when any unrelated construct occupies the interval between `comment.line_end` and `elem.line_start`.
- @param comment {SourceElement} Candidate preceding comment element.
- @param elem {SourceElement} Target construct bound at definition time via default argument so the closure never reads a stale loop variable.
- @return {bool} True when association must be rejected due to an intervening non-comment element.

### fn `def _is_postfix_doxygen_comment(comment_text: str) -> bool` `priv` `@staticmethod` (L1543-1552)
- @brief Detect whether a comment uses postfix Doxygen association markers.
- @details Returns True for comment prefixes that explicitly bind documentation to a preceding construct, including variants like `#!<`, `//!<`, `///<`, `/*!<`, and `/**<`.
- @param comment_text Raw extracted comment text.
- @return True when the comment text starts with a supported postfix marker; otherwise False.

### fn `def _clean_comment_line(text: str, spec) -> str` `priv` `@staticmethod` (L1554-1570)
- @brief Strip comment markers from a single line of comment text.
- @details Implements the _clean_comment_line function behavior with deterministic control flow.
- @param text Input parameter `text`.
- @param spec Input parameter `spec`.
- @return {str} Function return value.

### fn `def _md_loc(elem) -> str` `priv` (L1571-1582)
- @brief Format element location compactly for markdown.
- @details Implements the _md_loc function behavior with deterministic control flow.
- @param elem Input parameter `elem`.
- @return {str} Function return value.

### fn `def _md_kind(elem) -> str` `priv` (L1583-1614)
- @brief Short kind label for markdown output.
- @details Implements the _md_kind function behavior with deterministic control flow.
- @param elem Input parameter `elem`.
- @return {str} Function return value.

### fn `def _extract_comment_text(comment_elem, max_length: int = 0) -> str` `priv` (L1615-1641)
- @brief Extract clean text content from a comment element.
- @details Args: comment_elem: SourceElement with comment content max_length: if >0, truncate to this length. 0 = no truncation.
- @param comment_elem Input parameter `comment_elem`.
- @param max_length Input parameter `max_length`.
- @return {str} Function return value.

### fn `def _extract_comment_lines(comment_elem) -> list` `priv` (L1642-1662)
- @brief Extract clean text lines from a multi-line comment (preserving structure).
- @details Implements the _extract_comment_lines function behavior with deterministic control flow.
- @param comment_elem Input parameter `comment_elem`.
- @return {list} Function return value.

### fn `def _build_comment_maps(elements: list) -> tuple` `priv` (L1663-1726)
- @brief Build maps that associate comments with their adjacent definitions.
- @details Returns: - doc_for_def: dict mapping def line_start -> list of comment texts (comments immediately preceding a definition) - standalone_comments: list of comment elements not attached to defs - file_description: text from the first comment block (file-level docs)
- @param elements Input parameter `elements`.
- @return {tuple} Function return value.

### fn `def _render_body_annotations(out: list, elem, indent: str = "",` `priv` (L1727-1784)
- @brief Render body comments and exit points for a definition element.
- @details Merges body_comments and exit_points in line-number order, outputting each as L<N>> text. When both a comment and exit point exist on the same line, merges them as: L<N>> `return` — comment text. Skips annotations within exclude_ranges.
- @param out Input parameter `out`.
- @param elem Input parameter `elem`.
- @param indent Input parameter `indent`.
- @param exclude_ranges Input parameter `exclude_ranges`.
- @return {None} Function return value.

### fn `def _merge_doxygen_fields(` `priv` (L1785-1787)

### fn `def _collect_element_doxygen_fields(elem) -> dict[str, list[str]]` `priv` (L1803-1826)
- @brief Merge Doxygen field dictionaries preserving per-tag value order.
- @brief Aggregate construct Doxygen fields from associated and body comments.
- @details Implements the _merge_doxygen_fields function behavior with deterministic control flow.
- @details Uses canonical `elem.doxygen_fields` from `SourceAnalyzer.enrich()` and merges only body comments located at construct start (first 3 lines) to retain docstring-style Doxygen blocks while avoiding internal-body duplication.
- @param base_fields Destination dictionary mutated in place.
- @param extra_fields Source dictionary containing additional tag values.
- @param elem SourceElement containing optional `doxygen_fields` and `body_comments`.
- @return Updated destination dictionary.
- @return Dictionary of normalized Doxygen tags to ordered value lists.

### fn `def _collect_file_level_doxygen_fields(elements: list) -> dict[str, list[str]]` `priv` (L1827-1851)
- @brief Extract file-level Doxygen fields from the first `@file` documentation block.
- @details Scans non-inline comment elements in source order and selects the first comment containing `@file` or `\\file`, then parses the full comment text through `parse_doxygen_comment()`.
- @param elements Parsed SourceElement list for one source file.
- @return Parsed Doxygen fields from the file-level documentation block; empty dictionary if not found.

### fn `def format_markdown(` (L1852-1858)

### fn `def main()` (L2151-2278)
- @brief Execute the standalone source analyzer CLI command.
- @details Implements the main function behavior with deterministic control flow.
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`ElementType`|class|pub|23-53|class ElementType(Enum)|
|`ElementType.FUNCTION`|var|pub|27||
|`ElementType.METHOD`|var|pub|28||
|`ElementType.CLASS`|var|pub|29||
|`ElementType.STRUCT`|var|pub|30||
|`ElementType.ENUM`|var|pub|31||
|`ElementType.TRAIT`|var|pub|32||
|`ElementType.INTERFACE`|var|pub|33||
|`ElementType.MODULE`|var|pub|34||
|`ElementType.IMPL`|var|pub|35||
|`ElementType.MACRO`|var|pub|36||
|`ElementType.CONSTANT`|var|pub|37||
|`ElementType.VARIABLE`|var|pub|38||
|`ElementType.TYPE_ALIAS`|var|pub|39||
|`ElementType.IMPORT`|var|pub|40||
|`ElementType.DECORATOR`|var|pub|41||
|`ElementType.COMMENT_SINGLE`|var|pub|42||
|`ElementType.COMMENT_MULTI`|var|pub|43||
|`ElementType.COMPONENT`|var|pub|44||
|`ElementType.PROTOCOL`|var|pub|45||
|`ElementType.EXTENSION`|var|pub|46||
|`ElementType.UNION`|var|pub|47||
|`ElementType.NAMESPACE`|var|pub|48||
|`ElementType.PROPERTY`|var|pub|49||
|`ElementType.SIGNAL`|var|pub|50||
|`ElementType.TYPEDEF`|var|pub|51||
|`SourceElement`|class|pub|55-115|class SourceElement|
|`SourceElement.type_label`|fn|pub|81-115|def type_label(self) -> str|
|`LanguageSpec`|class|pub|117-128|class LanguageSpec|
|`build_language_specs`|fn|pub|129-328|def build_language_specs() -> dict|
|`SourceAnalyzer`|class|pub|685-884|class SourceAnalyzer|
|`SourceAnalyzer.__init__`|fn|priv|690-697|def __init__(self)|
|`SourceAnalyzer.get_supported_languages`|fn|pub|698-711|def get_supported_languages(self) -> list|
|`SourceAnalyzer.analyze`|fn|pub|712-867|def analyze(self, filepath: str, language: str) -> list|
|`_in_string_context`|fn|priv|868-903|def _in_string_context(self, line: str, pos: int, spec: L...|
|`_find_comment`|fn|priv|904-943|def _find_comment(self, line: str, spec: LanguageSpec) ->...|
|`_find_block_end`|fn|priv|944-1022|def _find_block_end(self, lines: list, start_idx: int,|
|`enrich`|fn|pub|1025-1045|def enrich(self, elements: list, language: str,|
|`_clean_names`|fn|priv|1046-1074|def _clean_names(self, elements: list, language: str)|
|`_extract_signatures`|fn|priv|1075-1095|def _extract_signatures(self, elements: list, language: str)|
|`_detect_hierarchy`|fn|priv|1096-1136|def _detect_hierarchy(self, elements: list)|
|`_extract_visibility`|fn|priv|1137-1154|def _extract_visibility(self, elements: list, language: str)|
|`_parse_visibility`|fn|priv|1155-1206|def _parse_visibility(self, sig: str, name: str | None,|
|`_extract_inheritance`|fn|priv|1207-1223|def _extract_inheritance(self, elements: list, language: ...|
|`_parse_inheritance`|fn|priv|1224-1258|def _parse_inheritance(self, first_line: str,|
|`_extract_body_annotations`|fn|priv|1266-1391|def _extract_body_annotations(self, elements: list,|
|`_extract_doxygen_fields`|fn|priv|1392-1541|def _extract_doxygen_fields(self, elements: list)|
|`_is_file_level_comment`|fn|priv|1413-1423|def _is_file_level_comment(comment) -> bool|
|`_has_blocking_element`|fn|priv|1447-1469|def _has_blocking_element(comment, elem=elem) -> bool|
|`_is_postfix_doxygen_comment`|fn|priv|1543-1552|def _is_postfix_doxygen_comment(comment_text: str) -> bool|
|`_clean_comment_line`|fn|priv|1554-1570|def _clean_comment_line(text: str, spec) -> str|
|`_md_loc`|fn|priv|1571-1582|def _md_loc(elem) -> str|
|`_md_kind`|fn|priv|1583-1614|def _md_kind(elem) -> str|
|`_extract_comment_text`|fn|priv|1615-1641|def _extract_comment_text(comment_elem, max_length: int =...|
|`_extract_comment_lines`|fn|priv|1642-1662|def _extract_comment_lines(comment_elem) -> list|
|`_build_comment_maps`|fn|priv|1663-1726|def _build_comment_maps(elements: list) -> tuple|
|`_render_body_annotations`|fn|priv|1727-1784|def _render_body_annotations(out: list, elem, indent: str...|
|`_merge_doxygen_fields`|fn|priv|1785-1787|def _merge_doxygen_fields(|
|`_collect_element_doxygen_fields`|fn|priv|1803-1826|def _collect_element_doxygen_fields(elem) -> dict[str, li...|
|`_collect_file_level_doxygen_fields`|fn|priv|1827-1851|def _collect_file_level_doxygen_fields(elements: list) ->...|
|`format_markdown`|fn|pub|1852-1858|def format_markdown(|
|`main`|fn|pub|2151-2278|def main()|


---

# static_check.py | Python | 1979L | 52 symbols | 12 imports | 123 comments
> Path: `src/usereq/static_check.py`
- @brief Static code analysis dispatch module implementing the Command checker class.
- @details Provides `StaticCheckCommand`, the only static-check module, derived from the
abstract `StaticCheckBase`, for running external static analysis tools resolved on the
user `PATH` (with project-local `node_modules/.bin` fallback) against resolved file
lists, directory roots, crates, and project configuration files.
Exposes `run_static_check(argv)` as the primary entry point for `test-static-check` called
from cli.py. Also exposes `parse_enable_static_check`, `dispatch_static_check_for_file`,
`dispatch_static_check_for_directory`, `dispatch_static_check_for_directories`,
`dispatch_static_check_for_crate`, `dispatch_static_check_fallback_files`,
`dispatch_static_check_config_file`, `validate_static_check_config`,
`is_static_check_entry_available`, `filter_crate_evidence_lines`, `entry_scan_by_dir`,
`entry_scan_by_crate`, `entry_scan_by_config`, `entry_config_scan_spec`,
`entry_config_scan_file`, `entry_config_scan_allows`, `entry_multi_path_capable`,
`STATIC_CHECK_CONFIG_SCAN_CONTRACTS`, `STATIC_CHECK_LANG_CANONICAL`, and
`STATIC_CHECK_EXT_TO_LANG` for static-check subcommands and `audit_static_check_installation`
for the `audit` subcommand (SRS-621..SRS-628, SRS-643).
Class hierarchy: StaticCheckBase (abstract) -> StaticCheckCommand.
Checker output modes selected per instance (mutually exclusive):
- verbose (`fail_only=False`, `report_commands=False`): SRS-244 header and result block
with one trailing blank line per checker block.
- fail-only (`fail_only=True`): passing checks produce no output; failing checks emit the
SRS-244 failure block (SRS-244).
- command-report (`report_commands=True`): every executed checker invocation prints the
markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <executed argv
joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699
(`scan-by-config`, `scan-by-dir`, `scan-by-crate`, `scan-by-file`), then the checker
stdout+stderr wrapped between opening and closing ``` fence lines when non-empty
(SRS-689, SRS-700), followed by `Result: OK`/`Result: ERROR` (SRS-688) and one trailing
blank line (SRS-701), on pass and on fail; drives `static-check` and `files-static-check`.
Directory-scan execution (`scan-by-dir`) supports `{cppcheck, eslint, gosec, ruff}`
(omitted flag defaults `true` for capable basenames, SRS-584, SRS-585, SRS-784) as one
multi-root invocation executed from `--prj-base` (SRS-588, SRS-589, SRS-702, SRS-703)
with project-relative fixture exclusion flags (SRS-590).
Config-file scan execution (`scan-by-config`) supports the `tsc` command contract
(`tsconfig.json`, default `config-scan-args` and `config-fallback-args` overridden by
entry-declared fields, omitted flag defaults `true`, SRS-649, SRS-786, SRS-793), falling
back to one batched per-file invocation from `--prj-base` with `--ignoreConfig` stripped
for basename-normalized `tsc` (SRS-653, SRS-654, SRS-794).
Crate-scan execution (`scan-by-crate`) supports `{cargo, dotnet}` (omitted flag defaults
`true`, SRS-785) executed once per run from `--prj-base` with fixture-root evidence line
filtering (SRS-632, SRS-792).
Shell execution triggers `/bin/sh -c` whenever any argument token carries a shell control
operator (`[|;&<>]`), quote (`'`, `"`), or whitespace, keeping quote-bearing and
whitespace-free tokens verbatim and double-quoting other whitespace-bearing tokens
(SRS-713, SRS-739, SRS-748, SRS-749).
The stored `"static-check"` schema is validated by `validate_static_check_config`:
language values MUST be JSON objects accepting optional `"enabled"` (`enable`/`disable`)
and optional `"checkers"` arrays (possibly empty), rejecting legacy arrays and legacy keys
`config-file`/`config-args`/`file-args` with `ReqError` exit code 1 (SRS-781, SRS-782).
@author useReq
@version 0.76.0

## Imports
```
from __future__ import annotations
import abc
import glob
import os
import re
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from .cli import ReqError
from .config_schema import (
```

## Definitions

### fn `def _arguments_require_shell(args: Sequence[str]) -> bool` `priv` (L260-279)
- @brief Pattern matching shell control operator characters triggering `/bin/sh -c` mode.
- @brief Report whether a checker argument vector requires `/bin/sh -c` execution.
- @details Matches any argument token carrying `|`, `;`, `&`, `<`, or `>` (SRS-713).
- @details Returns True when at least one token contains a shell control operator (`[|;&<>]`), a single or double quote character, or whitespace; returns False for completely plain vectors executed directly without shell interpretation (SRS-713, SRS-739). Complexity: O(n) in total token characters. Side effects: none.
- @param args {Sequence[str]} Argument tokens passed after the executable.
- @return {bool} True when shell-mode execution is required; False for direct argv.
- @satisfies SRS-713
- @satisfies SRS-713, SRS-739

### fn `def _render_shell_command_line(command: str, args: Sequence[str]) -> str` `priv` (L280-304)
- @brief Render one `/bin/sh -c` command line from an executable and its argument vector.
- @details Emits every quote-bearing token verbatim (preserving protective shell quotes, SRS-749), emits every whitespace-free token verbatim (keeping shell operators such as `2>&1` and `|` shell-interpreted), wraps every other whitespace-bearing token in double quotes so paths with spaces survive shell word splitting, and joins all tokens with single spaces (SRS-748). Complexity: O(n) in total token length. Side effects: none.
- @param command {str} Resolved executable name or path.
- @param args {Sequence[str]} Complete argument vector following `command`.
- @return {str} Single-space-joined POSIX shell command line.
- @satisfies SRS-713, SRS-748, SRS-749

### fn `def _filter_tsc_ignore_config_args(cmd: str, args: Sequence[str]) -> list[str]` `priv` (L305-321)
- @brief Strip the recognized `tsc` `--ignoreConfig` pseudo-parameter from an arg vector.
- @details Normalizes `cmd` through `normalize_static_check_cmd_basename`; filters `--ignoreConfig` only when the basename equals `tsc` so it never reaches the `tsc` executable in either per-file or batched fallback invocations while leaving all other commands unchanged (SRS-654). Complexity: O(a) in argument count. Side effects: none.
- @param cmd {str} Configured checker executable name or path.
- @param args {Sequence[str]} Candidate argument vector.
- @return {list[str]} Argument list without `--ignoreConfig` for `tsc`.
- @satisfies SRS-654

### fn `def filter_crate_evidence_lines(` (L322-325)

### fn `def validate_static_check_config(sc_config: object) -> None` (L424-489)
- @brief Crate-scan execution scan-type token of the SRS-673 command-report header.
- @brief Validate the stored `"static-check"` section against the SRS-781 object schema.
- @details Rendered as `(<scan-type>)` in every command-report header emitted by a
`run_crate()` execution path (SRS-785 crate-level dispatch of `scan-by-crate`
Command `cargo`/`dotnet` entries). Value is part of the SRS-699 token set.
- @details Single schema gate shared by configuration loading and writes (SRS-781, SRS-782, SRS-791). Requires a JSON object keyed by non-empty language names whose values are JSON objects accepting optional `"enabled"` (`"enable"`/`"disable"`) and optional `"checkers"` arrays of checker objects (possibly empty `[]`). Rejects non-object language values (including legacy JSON arrays) and legacy checker keys (`config-file`, `config-args`, `file-args`) with `ReqError` exit code 1. Complexity: O(L * C) over languages and checkers. Side effects: none.
- @param sc_config {object} Raw parsed value of the `"static-check"` configuration key.
- @return {None} Function return value.
- @throws {ReqError} With exit code 1 on any SRS-781 or SRS-782 schema violation.
- @see SRS-673, SRS-699, SRS-785, StaticCheckCommand.run_crate
- @see STATIC_CHECK_ENABLED_VALUES, _LEGACY_ENTRY_KEYS
- @satisfies SRS-673, SRS-699, SRS-785
- @satisfies SRS-781, SRS-782, SRS-791

### fn `def entry_scan_by_config(lang_config: Mapping[str, object]) -> bool` (L490-512)
- @brief Resolve the effective config-file scan mode of one static-check entry.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` (`tsc`, SRS-649). Explicit boolean `"scan-by-config"` overrides the default; an omitted or non-boolean flag defaults to `True` for contract-capable commands and `False` otherwise (SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-config"` keys.
- @return {bool} True when config-file scan mode is active; False otherwise.
- @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
- @satisfies SRS-649, SRS-784

### fn `def entry_scan_by_crate(lang_config: Mapping[str, object]) -> bool` (L513-535)
- @brief Resolve the effective crate-scan mode of one static-check entry.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `_CRATE_LEVEL_COMMANDS` (`cargo`, `dotnet`, SRS-785). Explicit boolean `"scan-by-crate"` overrides the default; an omitted or non-boolean flag defaults to `True` for capable commands and `False` otherwise (SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-crate"` keys.
- @return {bool} True when crate-level scan mode is active; False otherwise.
- @see _CRATE_LEVEL_COMMANDS, dispatch_static_check_for_crate
- @satisfies SRS-784, SRS-785

### fn `def entry_config_scan_file(lang_config: Mapping[str, object]) -> str | None` (L536-565)
- @brief Resolve the scan-by-config target file from `config-scan-args` or contract.
- @details Inspects `"config-scan-args"` for the token immediately following `-p` or `--project`; when absent or non-array, falls back to the `config_file` declared by `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` for the lowercased basename of `cmd` (SRS-786, SRS-793). Complexity: O(a) in argument count. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"cmd"` and `"config-scan-args"` keys.
- @return {Optional[str]} Target config filename, or `None` when undiscoverable.
- @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
- @satisfies SRS-786, SRS-793

### fn `def entry_config_scan_spec(lang_config: Mapping[str, object]) -> dict | None` (L566-609)
- @brief Resolve the effective config-file scan specification of one static-check entry.
- @details Returns `None` when `entry_scan_by_config` is False. Otherwise resolves `"config-scan-args"` and `"config-fallback-args"` from entry-declared arrays when present or from `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` defaults when omitted (SRS-786), and resolves `"config-file"` via `entry_config_scan_file` (SRS-793). Complexity: O(a) in argument count. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`, `"cmd"`, `"scan-by-config"`, `"config-scan-args"`, and `"config-fallback-args"` keys.
- @return {Optional[dict]} Specification dict `{"config-file": str | None, config-scan-args": list[str], "config-fallback-args": list[str]}` or `None`.
- @see entry_config_scan_allows, dispatch_static_check_config_file
- @satisfies SRS-649, SRS-786, SRS-793

### fn `def entry_config_scan_allows(` (L610-611)

### fn `def entry_scan_by_dir(lang_config: Mapping[str, object]) -> bool` (L635-656)
- @brief Resolve whether one config-file-scan-capable entry may dispatch its project scan.
- @brief Resolve the effective directory-scan mode of one static-check entry.
- @details Probes regular-file existence of `<project_base>/<config-file>` where
`<config-file>` resolves via `entry_config_scan_spec` (SRS-650, SRS-653, SRS-793).
Complexity: O(1). Side effects: one filesystem stat.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `STATIC_CHECK_DIR_SCAN_COMMANDS` (`cppcheck`, `eslint`, `gosec`, `ruff`, SRS-584). Explicit boolean `"scan-by-dir"` overrides the default; an omitted or non-boolean flag defaults to `True` for capable commands and `False` otherwise (SRS-585, SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and
optional `"scan-by-config"` / `"config-scan-args"` keys.
- @param project_base {Optional[Path]} Absolute project base directory.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-dir"` keys.
- @return {bool} True when the target config file exists as a regular file under
`project_base`; False otherwise.
- @return {bool} True when directory-scan mode is active; False otherwise.
- @see entry_config_scan_spec, dispatch_static_check_config_file
- @satisfies SRS-650, SRS-653, SRS-793
- @satisfies SRS-584, SRS-585, SRS-784

### fn `def entry_multi_path_capable(lang_config: Mapping[str, object]) -> bool` (L657-673)
- @brief Resolve whether one static-check entry dispatches all scan roots in one invocation.
- @details Matches lowercased `cmd` basename against `_MULTI_PATH_COMMANDS` (`cppcheck`, `eslint`, `gosec`, `ruff`, SRS-702). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and `"cmd"` keys.
- @return {bool} True for every SRS-584/SRS-702 directory-scan-capable Command entry.
- @see _MULTI_PATH_COMMANDS, dispatch_static_check_for_directories
- @satisfies SRS-702, SRS-703

### fn `def is_static_check_entry_available(` (L674-676)

### fn `def _split_csv_like_tokens(spec_rhs: str) -> list[str]` `priv` (L708-742)
- @brief Probe whether one configured static-check entry's executable is available.
- @brief Split a comma-separated SPEC right-hand side with quote-aware token boundaries.
- @details Gates `Command` entries carrying a non-empty `cmd` through
`_resolve_command_installation` (`PATH` plus `<prj-base>/node_modules/.bin` fallback,
SRS-427, SRS-643). Non-Command modules and entries without `cmd` return True so
configuration errors surface at dispatch rather than silently skipping (SRS-428,
SRS-795). Complexity: O(1) plus PATH probe. Side effects: filesystem stat checks.
- @details - Supported quote delimiters: single quote `'` and double quote `"`. - Commas split tokens only when parser is outside a quoted segment. - Quote delimiters are not included in output tokens. - Leading and trailing whitespace for each token is stripped.
- @param lang_config {Mapping[str, object]} Static-check entry mapping.
- @param project_base {Optional[Path]} Optional project base for local bin fallback.
- @param spec_rhs Text after `LANG=` in `--enable-static-check`.
- @return {bool} True when available or non-Command; False when executable is missing.
- @return Token list where commas inside `'...'` or `"..."` do not split tokens.
- @see SRS-260, SRS-250, SRS-672
- @satisfies SRS-427, SRS-428, SRS-643, SRS-795

### fn `def parse_enable_static_check(spec: str) -> tuple[str, dict]` (L743-814)
- @brief Parse a single `--enable-static-check` SPEC string into a (lang, config_dict) pair.
- @details Parse steps: 1. Split on the first `=`; left side is LANG token, right side is the module tokens. 2. Normalize LANG via `STATIC_CHECK_LANG_CANONICAL` (case-insensitive). 3. Parse right side as comma-separated tokens; first token is MODULE (case-insensitive, validated against `_CANONICAL_MODULES`; `Command` is the only valid module, SRS-250). 4. The next token is the mandatory `cmd` binary. 5. All subsequent tokens are `params`; the `params` key is omitted when the list is empty. 6. Surrounding quote delimiters (`'` or `"`) are stripped from parsed tokens. Note: PARAM values containing `,` must be wrapped with `'` or `"` in SPEC.
- @param spec Raw SPEC string in the format `LANG=Command,CMD[,PARAM...]`.
- @return Tuple `(canonical_lang, config_dict)` where `config_dict` contains `"module"`, `"cmd"`, and optionally `"params"` (non-empty list only).
- @throws ReqError If `=` separator is absent, language is unknown, module is unknown, or the Command `cmd` token is missing.
- @see SRS-260, SRS-248, SRS-249, SRS-250, SRS-672

### fn `def _build_command_checker(` `priv` (L820-828)

### fn `def dispatch_static_check_for_file(` (L872-878)
- @brief Build the `StaticCheckCommand` checker described by one static-check entry.
- @details Module dispatch table: `"Command"` (case-insensitive) is the only valid module;
every other module token raises `ReqError` exit code 1 (SRS-250). Complexity: O(1).
Side effects: none beyond checker construction (no subprocess, no availability probe).
- @param lang_config {dict} Entry mapping with `"module"`, mandatory `"cmd"` for Command
entries, and optional `"params"`.
- @param inputs {Sequence[str]} Raw path/pattern/directory entries resolved by the checker.
- @param extra_args {Sequence[str]} Argument vector forwarded after the executable.
- @param target {str} File or directory path named in the English error diagnostic.
- @param fail_only {bool} When True, suppress all stdout output for passing checks.
- @param project_base {Optional[Path]} Project base enabling the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` availability fallback.
- @param report_commands {bool} When True, render SRS-673 command-report blocks.
- @return {StaticCheckCommand} Initialized checker; the SRS-427 pre-flight runs on execution.
- @throws ReqError If the entry module is not `Command` or the `"cmd"` key is missing.
- @see dispatch_static_check_for_file, dispatch_static_check_for_directory,
dispatch_static_check_config_file
- @satisfies SRS-244, SRS-250, SRS-261

### fn `def dispatch_static_check_for_directory(` (L922-929)
- @brief Dispatch static-check for a single file based on a language config dict.
- @details Entries with effective SRS-785 scan-by-crate mode route to
`dispatch_static_check_for_crate`; all other entries forward `params` unchanged,
instantiate the checker with `inputs=[filepath]`, `fail_only`, and
`report_commands`, and forward `project_base` for the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` availability fallback (SRS-645).
Delegates the actual check to `checker.run()`.
Run-level dispatchers MUST collect scan-by-crate entries and dispatch them exactly
once per run (SRS-785), so this routing serves single-entry API callers.
- @param filepath Absolute path of the file to analyse.
- @param lang_config Dict with keys `"module"` (str), `"cmd"` (str), optional
`"params"` (list[str]).
- @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
- @param project_base Absolute project root used for checker runtime context (SRS-643).
- @param report_commands When True, render SRS-673 command-report blocks instead of the
SRS-244 header and result block (SRS-253, SRS-256).
- @return Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see SRS-261, SRS-253, SRS-256, SRS-645, SRS-785, SRS-673

### fn `def dispatch_static_check_for_directories(` (L968-975)
- @brief Dispatch one recursive directory-scan static check for a language config dict.
- @details Mirrors `dispatch_static_check_for_file` checker construction, then executes
exactly one `run_directories((dirpath,), ...)` invocation with the single root as
target (SRS-588). Directory-scan eligibility is decided by the caller through
`entry_scan_by_dir` (SRS-584, SRS-585, SRS-588); multi-path-capable entries are
dispatched through `dispatch_static_check_for_directories` instead (SRS-702, SRS-703);
crate-level target-less entries are anchored by the caller at the first qualifying
root so the whole run executes exactly one invocation (SRS-633).
- @param dirpath {str} Absolute root directory path passed as the checker target.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, optional `"params"`,
and `"scan-by-dir"` keys.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project root forwarded to the checker for
the SRS-643 availability fallback (SRS-645).
- @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive scan
through module-native exclusion flags (SRS-590).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
the SRS-244 header and result block (SRS-256).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see dispatch_static_check_for_file, entry_scan_by_dir, dispatch_static_check_for_directories, entry_single_dispatch
- @satisfies SRS-588, SRS-589, SRS-590, SRS-633, SRS-645, SRS-673

### fn `def dispatch_static_check_config_file(` (L1015-1020)
- @brief Dispatch one recursive multi-root directory-scan static check for a Command entry.
- @details Mirrors `dispatch_static_check_for_directory` checker construction, then
executes exactly one `run_directories(...)` invocation carrying every root as
consecutive command arguments (SRS-703; e.g. `ruff check <src-roots...> <tests-dir>`),
replacing the SRS-588 one-invocation-per-root dispatch for multi-path-capable
entries (SRS-702). Single-root sequences are equivalent to
`dispatch_static_check_for_directory`.
- @param dirpaths {Sequence[str]} Non-empty sequence of absolute root directory paths
passed as consecutive checker targets in configured root order (SRS-703).
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and optional
`"params"` keys; callers MUST pass more than one root only for multi-path-capable
entries resolved through `entry_multi_path_capable` (SRS-702).
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project root forwarded to the checker for
the SRS-643 availability fallback (SRS-645).
- @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive
scan through module-native exclusion flags (SRS-590).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
the SRS-244 header and result block (SRS-256).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see entry_multi_path_capable, dispatch_static_check_for_directory, StaticCheckBase.run_directories
- @satisfies SRS-589, SRS-590, SRS-645, SRS-673, SRS-702, SRS-703

### fn `def dispatch_static_check_for_crate(` (L1071-1077)
- @brief Dispatch one project-scoped config-file static-check invocation for a Command entry.
- @details Executes exactly one `run_config_file(...)` invocation composed as
`<cmd> [params...] <config-scan-args>` (SRS-650) with the subprocess working
directory anchored at `project_base`; `<config-scan-args>` resolves from the
entry's `"config-scan-args"` field and the target file from the SRS-786 discovery.
Eligibility is decided by the caller through `entry_config_scan_spec` and
`entry_config_scan_allows` (SRS-650, SRS-653); when this dispatch executes, the
caller MUST NOT dispatch the same entry per selected file, per scanned root, or as
crate scan (SRS-651, SRS-655).
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and `"params"` keys;
the entry MUST be config-file-scan capable per SRS-649.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as the subprocess working
directory (SRS-650) and forwarded to the checker for the SRS-643 availability
fallback (SRS-645).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of
the SRS-244 header and result block (SRS-256).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
missing `"cmd"`.
- @see entry_config_scan_spec, entry_config_scan_allows, StaticCheckCommand.run_config_file
- @satisfies SRS-650, SRS-651, SRS-652, SRS-645, SRS-673, SRS-786

### fn `def dispatch_static_check_fallback_files(` (L1116-1122)
- @brief Dispatch one crate-level static-check invocation for a Command entry.
- @details Executes exactly one `run_crate(exclude_dirs=exclude_dirs)` invocation
composed as `<cmd> [params...]` with no input target and subprocess working directory
anchored at `project_base` (SRS-632, SRS-785). Captured stdout+stderr lines
referencing `exclude_dirs` are filtered before rendering (SRS-792). Complexity: O(1)
plus external tool execution. Side effects: subprocess execution and stdout output.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and
optional `"scan-by-crate"` keys; MUST satisfy `entry_scan_by_crate`.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as subprocess cwd.
- @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from crate output.
- @param report_commands {bool} When True, render SRS-673 command-report blocks.
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws {ReqError} If the entry does not satisfy `entry_scan_by_crate` or lacks `cmd`.
- @see entry_scan_by_crate, StaticCheckCommand.run_crate, filter_crate_evidence_lines
- @satisfies SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792

### fn `def _resolve_command_installation(` `priv` (L1172-1173)
- @brief Dispatch one batched per-file fallback invocation for a config-file-scan entry.
- @details Executes exactly one `run_fallback_files()` invocation composed as
`<cmd> [params...] <config-fallback-args> <files...>` executed from the project
base, replacing one-process-per-file dispatch when the SRS-786 target
configuration file is absent (SRS-653, SRS-654); the rendered SRS-673 scan-type
token is `scan-by-file` (SRS-699).
- @param file_paths {Sequence[str]} Absolute file targets collected for the checker
language; at least one target is required.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and
`"scan-by-config"` keys; the entry MUST be config-file-scan capable per SRS-649.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as the subprocess
working directory (SRS-654) and forwarded to the checker for the SRS-643
availability fallback (SRS-645).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead
of the SRS-244 header and result block (SRS-256).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the entry is not a config-file-scan-capable Command entry or is
missing `"cmd"`.
- @see entry_config_scan_spec, StaticCheckCommand.run_fallback_files
- @satisfies SRS-645, SRS-653, SRS-654, SRS-673, SRS-699

### fn `def _audit_command_entry_installation(` `priv` (L1201-1202)
- @brief Resolve one external command binary through `PATH` with the project-local fallback.
- @details `PATH` resolution stays authoritative and drives both the audit verdict and the
SRS-427 `Command` checker pre-flight; the SRS-643 fallback runs only when `prj_base`
is provided and accepts the candidate only when `os.path.isfile` and
`os.access(..., os.X_OK)` hold. No subprocess executes. Complexity: O(1).
Side effects: none.
- @param cmd {str} External command name to resolve.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @return {Optional[str]} Resolved executable path: the `shutil.which(cmd)` match when
the command resolves on `PATH`, otherwise the project-local bin path when it exists
as a regular file with execute permission, otherwise `None`.
- @see _audit_command_entry_installation, StaticCheckCommand.is_available
- @satisfies SRS-427, SRS-624, SRS-643

### fn `def audit_static_check_installation(` (L1235-1237)
- @brief Resolve the installation state and the complete audit command of one `Command` static-check entry.
- @details Delegates availability resolution to `_resolve_command_installation` so the
audit verdict keeps the SRS-427 `PATH` semantics and adds the SRS-643 fallback only
when `prj_base` is provided. A `Command` entry without a non-empty string `cmd`
resolves as not installed with an empty label. `params` entries render through their
string form in stored order so the label stays deterministic; a non-list `params`
contributes no tokens. No checker subprocess executes.
Complexity: O(P) over P params. Side effects: none.
- @param entry {Mapping[str, object]} Raw `Command` entry mapping holding `"cmd"` and the optional `"params"` list.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @return {tuple[bool, str]} Tuple `(installed, command_label)` where `installed` resolves
through `_resolve_command_installation` (`shutil.which(cmd)` `PATH` lookup with the
SRS-643 project-local fallback) and `command_label` is the complete checker command:
the `cmd` token followed by every `params` element in stored order, each separated by
one space (SRS-627), or the empty string when `cmd` is absent or not a non-empty string.
- @see audit_static_check_installation, _resolve_command_installation
- @satisfies SRS-624, SRS-627, SRS-643

### fn `def _resolve_files(inputs: Sequence[str]) -> list[str]` `priv` (L1277-1319)
- @brief Resolve the installation audit rows of the configured `Command` static-check entries.
- @brief Resolve a mixed list of paths, glob patterns, and directories into regular files.
- @details Non-mapping entries and every non-`Command` module token are skipped: only
`Command` entries are audited through `_resolve_command_installation` (SRS-624,
SRS-643), which resolves each `cmd` through `shutil.which` on the user `PATH` with
the optional project-local bin fallback. No checker subprocess executes.
Complexity: O(L log L + E) over L languages and E entries. Side effects: none.
- @details Resolution order per element: 1. If the element contains a glob wildcard character (`*`, `?`, `[`) expand via `glob.glob(entry, recursive=True)`, enabling full `**` recursive expansion (e.g., `src/**/*.py` matches all `.py` files under `src/` at any depth). 2. If the element is an existing directory, iterate direct children only (flat traversal). 3. Otherwise treat as a literal file path; include if it is a regular file. Symlinks to regular files are included. Non-existent paths that do not match a glob produce a warning on stderr and are skipped.
- @param static_check_config {Mapping[str, Sequence[Mapping[str, object]]]} Static-check
configuration keyed by canonical language name with per-language entry lists.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @param inputs Sequence of raw path strings (file, directory, or glob pattern).
- @return {list[tuple[str, str, bool]]} One `(canonical_language, complete_command, installed)` tuple per
configured `Command` entry, where `complete_command` renders the entry `cmd` token
followed by every `params` element in stored order separated by one space (SRS-627);
tuples group by canonical language in ascending alphabetical order and preserve
persisted entry insertion order within each language (SRS-626).
- @return Sorted deduplicated list of resolved absolute file paths (regular files only).
- @see _audit_command_entry_installation
- @satisfies SRS-623, SRS-624, SRS-626, SRS-627, SRS-643, SRS-675

### class `class StaticCheckBase(abc.ABC)` : abc.ABC (L1325-1524)
- @brief Abstract base of the static-check class hierarchy (SRS-669).
- @details Owns input resolution (`_resolve_files`), the output-mode contract, the SRS-427 availability pre-flight, the per-file `run()` loop, the recursive `run_directory()` invocation, and the result-block renderer shared by every execution path. Subclasses MUST implement `is_available`, `_check_file`, and `_directory_command`; the base cannot be instantiated and provides no default checker label, default availability, or default pass result. Output modes (exactly one active per instance): - verbose: `fail_only=False` and `report_commands=False`; emits the SRS-244 header, `Result: OK` or the `Result: FAIL`/`Evidence:` block, and one trailing blank line per checker block. - fail-only: `fail_only=True`; a passing check emits nothing, a failing check emits the SRS-244 failure block (SRS-244). - command-report: `report_commands=True`; every executed invocation emits the markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <argv joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699, the checker stdout+stderr wrapped between opening and closing ``` fence lines when non-empty (SRS-689, SRS-700), then the `Result: OK`/`Result: ERROR` line resolved from the checker exit code (SRS-688), then exactly one trailing blank line (SRS-701), on pass and on fail. Configured-but-unavailable checkers are skipped silently with exit code 0 and no output in every mode (SRS-427, SRS-428).
- @see StaticCheckCommand
- @satisfies SRS-427, SRS-428, SRS-669
- fn `def __init__(` `priv` (L1358-1364)
  - @brief Tool label rendered in the verbose header line; assigned by subclasses.
- fn `def is_available(self) -> tuple[bool, str]` (L1393-1400)
  - @brief Probe checker availability before execution (SRS-427).
  - @details Called before every execution path; an unavailable checker is skipped silently with exit code 0 (SRS-428).
  - @return {tuple[bool, str]} Tuple `(available, reason)`; `(True, "")` when available.
- fn `def _check_file(self, filepath: str) -> int` `priv` (L1402-1408)
  - @brief Perform the static analysis for a single file.
  - @param filepath Absolute path of the file to check.
  - @return 0 on pass, non-zero on failure.
- fn `def _directory_command(` `priv` (L1410-1411)
- fn `def run(self) -> int` (L1426-1461)
  - @brief Execute the static check for all resolved files.
  - @details If the resolved file list is empty a warning is printed to stderr and 0 is returned. Before any file is checked the SRS-427 pre-flight availability probe runs; when the checker is unavailable the checker instance is skipped silently: no output in any mode, exit code 0, no exception raised, and the caller continues with the next configured static-check entry (SRS-428). For each file `_check_file` is called; the overall return code is the maximum of all per-file return codes (0 = all OK, 1 = at least one FAIL). Each checker block carries its own trailing blank line in verbose and command-report modes.
  - @return Exit code: 0 if all files pass (or file list is empty), 1 if any file fails.
  - @satisfies SRS-245, SRS-427, SRS-428, SRS-673
- fn `def run_directory(self, target: str, exclude_dirs: Sequence[str] = ()) -> int` (L1462-1475)
  - @brief Execute one recursive single-root directory-scan checker invocation (SRS-588).
  - @details Delegates to `run_directories` with the single-root target sequence; multi-path-capable entries are dispatched through `run_directories` with every qualifying root instead (SRS-702, SRS-703).
  - @param target {str} Absolute root directory path scanned recursively by the checker.
  - @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through module-native flags (SRS-590).
  - @return {int} Exit code: 0 on pass, 1 on fail.
  - @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699
- fn `def run_directories(` (L1476-1477)

### fn `def _directory_cwd(self, target: str) -> str | None` `priv` (L1514-1527)
- @brief Execute one recursive directory-scan invocation over one or more scan roots.
- @brief Resolve the subprocess working directory for one directory-scan invocation.
- @details Runs the SRS-427 availability pre-flight once; an unavailable checker is
skipped silently with no output and exit code 0 while dispatch continues with the
next configured entry (SRS-428). Otherwise executes `_directory_command(targets, ...)`
exactly once, resolving the subprocess working directory through
`_directory_cwd(targets[0])` (SRS-589, SRS-633), and renders one result block per
the active output mode with the root paths in place of the filename (SRS-592,
SRS-673) and the command-report scan-type token `scan-by-dir` (SRS-699).
- @details Base implementation: always None, so directory commands keep the process working directory (SRS-588, SRS-589). Overridden for working-directory-targeted checkers such as Command `cargo` (SRS-633).
- @param targets {Sequence[str]} Non-empty sequence of absolute root directory paths
scanned recursively; multi-path-capable commands receive every qualifying root as
consecutive command arguments in one invocation (SRS-703), single-root sequences
drive the SRS-588 per-root dispatch.
- @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through
module-native flags (SRS-590).
- @param target {str} Absolute root directory path passed as the checker target.
- @return {int} Exit code: 0 on pass, 1 on fail.
- @return {Optional[str]} Working directory passed to `subprocess.run`; None inherits the process working directory.
- @see run_directory, _directory_command
- @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699, SRS-703
- @satisfies SRS-589

### fn `def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]` `priv` (L1528-1538)
- @brief Build the module-native exclusion tokens for one excluded directory.
- @details Base implementation: no exclusion tokens; `StaticCheckCommand` resolves cmd-native flags per SRS-590.
- @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
- @return {list[str]} Exclusion flag and path tokens appended before the target.
- @satisfies SRS-590

### fn `def _header_line(self, filepath: str) -> str` `priv` (L1543-1553)
- @brief Build the per-file header line for output.
- @details Format: `# Static-Check(<LABEL>): <filepath> [<extra_args>]`. When `extra_args` is empty the bracket section is omitted.
- @param filepath Absolute path of the file being checked.
- @return Formatted header string including label, filename, and extra args.

### fn `def _execute(` `priv` (L1554-1561)

### fn `def _render_block(` `priv` (L1616-1617)
- @brief Execute one checker argv and render its result block per the active output mode.
- @details Runs one subprocess per invocation with `check=False`, `capture_output=True`,
`text=True`, and `cwd=cwd`. When `_arguments_require_shell(cmd[1:])` holds (any
argument token carries a shell control operator `[|;&<>]`, quote `'`/`"`, or
whitespace), executes `_render_shell_command_line(cmd[0], cmd[1:])` through
`/bin/sh -c` with quote-bearing and whitespace-free tokens verbatim and other
whitespace-bearing tokens double-quoted (SRS-713, SRS-748, SRS-749). Otherwise
executes `list(cmd)` directly without shell interpretation (SRS-739). Applies
optional `evidence_filter` before rendering (SRS-792). Complexity: O(1) plus
subprocess execution. Side effects: stdout emission and one OS subprocess.
- @param cmd {Sequence[str]} Full subprocess argument vector.
- @param cwd {Optional[str]} Subprocess working directory; None inherits process cwd.
- @param target {str} File, directory, or config-file path rendered in verbose header.
- @param scan_type {str} SRS-699 scan-type token (`scan-by-file`, `scan-by-dir`,
`scan-by-config`, `scan-by-crate`).
- @param evidence_filter {Optional[Callable[[str], str]]} Optional transform applied
to captured stdout+stderr before block rendering.
- @return {int} Checker exit code; 1 when the checker executable is missing.
- @warning Shell-mode execution passes quote-bearing tokens verbatim; configured
entries are trusted input whose quoted tokens must be shell-balanced.
- @satisfies SRS-244, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701, SRS-713, SRS-739, SRS-748, SRS-749, SRS-792

### fn `def _emit_line(self, line: str) -> None` `priv` (L1665-1674)
- @brief Render one checker result block per the active output mode.
- @brief Emit one markdown output line.
- @details - command-report: `"# Static-Check(<LABEL> (<scan-type>)): <argv joined by
single spaces>"` markdown comment header (SRS-673, SRS-699), then `evidence`
when non-empty wrapped between ``` fence lines (SRS-689, SRS-700), then
`"Result: OK"` when `rc` is 0 or
`"Result: ERROR"` otherwise (SRS-688), then exactly one empty line as the
final line of the block (SRS-701).
- verbose pass: header, `Result: OK`, one empty line; verbose failure: header,
`Result: FAIL`, `Evidence:`, evidence, one empty line (SRS-244, SRS-592).
- fail-only pass: no output; fail-only failure: the verbose failure block (SRS-244).
Complexity: O(1). Side effects: stdout emission.
- @details Emits `line` followed by a newline.
- @param cmd {list[str]} Executed subprocess argument vector.
- @param target {str} File, directory, or configuration-file path for the verbose header.
- @param rc {int} Checker exit code.
- @param evidence {str} Right-stripped checker stdout+stderr, or the English
missing-executable diagnostic.
- @param scan_type {str} SRS-699 scan-type token rendered in the command-report
header; ignored by the verbose and fail-only modes.
- @param line Line content to emit on stdout.
- @return {None} Function return value.
- @return {None} Function return value.
- @satisfies SRS-244, SRS-592, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701

### class `class StaticCheckCommand(StaticCheckBase)` : StaticCheckBase (L1675-1874)
- @brief Command static-check class; runs an external command on each resolved file.
- @details The only static-check module (SRS-244), derived from the abstract `StaticCheckBase`; overrides `_check_file` to invoke the user-supplied `cmd` as a subprocess resolved on the user `PATH`. Header label: `Command[<cmd>]`. `cmd` availability is resolved by the SRS-427 pre-flight through `_resolve_command_installation`: `shutil.which(cmd)` on `PATH` first, then the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` executable-regular-file fallback when a project base is supplied. PATH-resolved commands keep the literal `<cmd>` subprocess `argv[0]` form (SRS-244); fallback-resolved commands execute the resolved binary path (SRS-645). An unavailable `cmd` skips this checker silently with no output and no failure contribution while dispatch continues with the next configured entry (SRS-428); the constructor does not raise. Directory-scan execution runs through `run_directory` (SRS-588, SRS-590); config-file scan execution runs through `run_config_file`, which dispatches one project-scoped invocation from a project-managed configuration file (SRS-650, SRS-652).
- @see StaticCheckBase
- @satisfies SRS-244, SRS-427, SRS-428, SRS-650, SRS-652
- fn `def __init__(` `priv` (L1696-1704)
  - @brief Command static-check class; runs an external command on each resolved file.
  - @details The only static-check module (SRS-244), derived from the abstract
`StaticCheckBase`; overrides `_check_file` to invoke the user-supplied `cmd` as a
subprocess resolved on the user `PATH`. Header label: `Command[<cmd>]`.
`cmd` availability is resolved by the SRS-427 pre-flight through
`_resolve_command_installation`: `shutil.which(cmd)` on `PATH` first, then the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` executable-regular-file fallback when a project
base is supplied. PATH-resolved commands keep the literal `<cmd>` subprocess `argv[0]`
form (SRS-244); fallback-resolved commands execute the resolved binary path (SRS-645).
An unavailable `cmd` skips this checker silently with no output and no failure
contribution while dispatch continues with the next configured entry (SRS-428); the
constructor does not raise. Directory-scan execution runs through `run_directory`
(SRS-588, SRS-590); config-file scan execution runs through `run_config_file`, which
dispatches one project-scoped invocation from a project-managed configuration file
(SRS-650, SRS-652).
  - @see StaticCheckBase
  - @satisfies SRS-244, SRS-427, SRS-428, SRS-650, SRS-652
- fn `def is_available(self) -> tuple[bool, str]` (L1742-1769)
  - @brief Initialize the command checker with optional project-local resolution context.
  - @brief Probe the external command binary through the SRS-643 resolution.
  - @details Stores `cmd`, resolves and stores the project base, sets `LABEL` dynamically
to `Command[<cmd>]`, and initializes `self._resolved_cmd` to `None`; the fallback
binary path is filled by `is_available()` when availability resolves through the
SRS-643 project-local fallback and consumed as subprocess `argv[0]`.
  - @details Delegates to `_resolve_command_installation` (SRS-643): `PATH` resolution first, then the project-local bin probe when a project base is supplied. When availability resolves through the project-local fallback, the resolved executable path is cached in `self._resolved_cmd` and consumed as subprocess `argv[0]` so per-file and directory invocations execute the resolved binary (SRS-645); PATH-resolved commands keep `self._resolved_cmd` as `None` and the literal `<cmd>` `argv[0]` form (SRS-244). On failure `run()`/`run_directory()`/`run_config_file()` skip this checker silently (SRS-427, SRS-428).
  - @param cmd {str} External command name (availability resolved by the SRS-427 pre-flight).
  - @param inputs {Sequence[str]} Raw path/pattern/directory entries from the CLI.
  - @param extra_args {Optional[Sequence[str]} Additional CLI arguments forwarded to the
external command.
  - @param fail_only {bool} When True, suppress all stdout output for passing checks (SRS-244).
  - @param project_base {Optional[Path]} Project base enabling the SRS-643
`<prj-base>/node_modules/.bin/<cmd>` availability fallback.
  - @param report_commands {bool} When True, render SRS-673 command-report blocks.
  - @return {None} Function return value.
  - @return {tuple[bool, str]} `(False, reason)` when neither `shutil.which(self._cmd)` nor the `<prj-base>/node_modules/.bin/<cmd>` fallback resolves an executable regular file; `(True, "")` otherwise.
  - @throws ValueError When `fail_only` and `report_commands` are both True.
  - @see _resolve_command_installation
  - @satisfies SRS-427, SRS-645
  - @satisfies SRS-427, SRS-428, SRS-643, SRS-645
- fn `def _executable(self) -> str` `priv` (L1770-1780)
  - @brief Resolve the subprocess `argv[0]` for the next invocation.
  - @details Mirrors the SRS-645 execution contract: the fallback binary path is cached by `is_available()` only when `shutil.which(cmd)` misses. Complexity: O(1).
  - @return {str} `self._resolved_cmd` (SRS-643 project-local fallback binary path) when set, otherwise the literal `cmd` token (SRS-244).
  - @satisfies SRS-645
- fn `def _check_file(self, filepath: str) -> int` `priv` (L1781-1801)
  - @brief Run the external command on `filepath` and emit the result block.
  - @details Commands invoke `<cmd> [extra_args...] <filepath>`; entries with effective SRS-785 scan-by-crate mode never reach this path (they dispatch through `dispatch_static_check_for_crate`). Executes `self._resolved_cmd` as `argv[0]` when availability resolved through the SRS-643 project-local fallback, keeping the literal `cmd` `argv[0]` form otherwise (SRS-645, SRS-244). Result rendering follows the active output mode (`StaticCheckBase._execute`).
  - @details Renders the SRS-673 command-report header scan-type token `scan-by-file` (SRS-699).
  - @param filepath Absolute path of the file to analyse.
  - @return 0 when the command exits 0, 1 otherwise.
  - @satisfies SRS-244, SRS-253, SRS-256, SRS-673, SRS-699
- fn `def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]` `priv` (L1802-1818)
  - @brief Build the cmd-native exclusion tokens for one excluded fixture root.
  - @details Dispatches through `_DIR_SCAN_EXCLUDE_BUILDERS` keyed by lowercased `cmd` basename: `cppcheck` -> `["-i", root]`, `eslint` -> `["--ignore-pattern", f"{root}/**"]`, `gosec` -> `["-exclude-dir", root]`, `ruff` -> `["--exclude", root]`; unknown basenames emit no tokens (SRS-590). Complexity: O(1). Side effects: none.
  - @param exclude_dir {str} Project-relative or absolute fixture root path.
  - @return {list[str]} Checker-native exclusion tokens.
  - @satisfies SRS-584, SRS-590
- fn `def _directory_command(` `priv` (L1819-1820)
- fn `def _directory_cwd(self, target: str) -> str | None` `priv` (L1835-1848)
  - @brief Build the external command for one recursive directory-scan invocation.
  - @brief Resolve the subprocess working directory for one directory-scan invocation.
  - @details Composes `[<resolved-cmd>, <extra_args>..., <exclude_args>..., <targets...>]`
where `<resolved-cmd>` uses the SRS-643 local-bin fallback path when resolved
there or the literal `cmd` otherwise (SRS-588, SRS-589, SRS-703). Complexity:
O(a + t). Side effects: none.
  - @details Returns `str(self._project_base)` when a project base is supplied so project-relative fixture exclusions and checker config files resolve against `--prj-base` regardless of caller cwd (SRS-589, SRS-590). Complexity: O(1). Side effects: none.
  - @param targets {Sequence[str]} Qualifying scan root paths in configured order.
  - @param exclude_args {Sequence[str]} SRS-590 exclusion tokens for this `cmd`.
  - @param target {str} First qualifying scan root path (unused).
  - @return {list[str]} Complete subprocess argument vector.
  - @return {Optional[str]} Absolute project base string, or None if unavailable.
  - @satisfies SRS-588, SRS-589, SRS-703
  - @satisfies SRS-589, SRS-590

### fn `def run_config_file(self, config_path: str, config_args: Sequence[str]) -> int` (L1849-1878)
- @brief Execute one project-scoped config-file static-check invocation.
- @details Runs the SRS-427 availability pre-flight; an unavailable checker is skipped silently with no output and exit code 0 while dispatch continues with the next configured entry (SRS-428). Composes `<resolved-cmd> [params...] [config_args...]` (SRS-650), resolving `argv[0]` through the SRS-643 project-local fallback when availability resolved there (SRS-645), and executes it once with the subprocess working directory set to the stored project base (SRS-650). Renders the result block per the active output mode with `config_path` in place of the filename (SRS-244, SRS-673) and the command-report scan-type token `scan-by-config` (SRS-699).
- @param config_path {str} Absolute project-managed configuration file path rendered in the verbose header in place of the filename (SRS-652).
- @param config_args {Sequence[str]} Configuration-file syntax tokens resolved from the entry's `"config-args"` field and appended after the stored `params` (SRS-650).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @see dispatch_static_check_config_file
- @satisfies SRS-427, SRS-428, SRS-645, SRS-650, SRS-652, SRS-673, SRS-699

### fn `def run_crate(self, exclude_dirs: Sequence[str] = ()) -> int` (L1879-1910)
- @brief Execute one crate-level static-check invocation from the project base.
- @details Runs the SRS-427 availability pre-flight; composes `<resolved-cmd> [params...]` with no input target (SRS-632) and cwd anchored at `self._project_base` (SRS-785). Filters captured stdout+stderr through `filter_crate_evidence_lines` when `exclude_dirs` is non-empty so fixture-root lines are excluded (SRS-792). Complexity: O(1) plus external command execution. Side effects: subprocess execution and stdout emission.
- @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from evidence.
- @return {int} Exit code: 0 on pass, 1 on fail.
- @see dispatch_static_check_for_crate, filter_crate_evidence_lines
- @satisfies SRS-427, SRS-428, SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792

### fn `def run_fallback_files(self) -> int` (L1911-1936)
- @brief Execute one batched per-file fallback invocation from the project base.
- @details Runs the SRS-427 availability pre-flight; composes `<resolved-cmd> [<params...> <config-fallback-args...>] <files...>` from `self._project_base` (SRS-653, SRS-654), with `--ignoreConfig` already stripped for basename-normalized `tsc` during initialization (SRS-654). Complexity: O(f) plus external command execution. Side effects: subprocess execution and stdout.
- @return {int} Exit code: 0 on pass or empty files, 1 on fail.
- @see dispatch_static_check_fallback_files, _filter_tsc_ignore_config_args
- @satisfies SRS-427, SRS-428, SRS-645, SRS-653, SRS-654, SRS-673, SRS-699

### fn `def run_static_check(argv: Sequence[str]) -> int` (L1942-1979)
- @brief Parse `test-static-check` sub-argv and dispatch to the Command checker.
- @details Expected argument format: `command <cmd> [FILES...]` (SRS-668). The token after `command` is `<cmd>`; all remaining tokens are FILES. Any other first token raises `ReqError` exit code 1. No custom `--recursive` flag is parsed; recursive traversal is expressed via `**` glob patterns in `[FILES]` (e.g., `src/**/*.py`). Dispatches to `StaticCheckCommand(cmd, inputs=FILES)` in verbose output mode (SRS-244).
- @param argv Remaining argument tokens after `test-static-check` (i.e. [subcommand, ...]).
- @return Process exit code from the checker's `run()` method.
- @throws ReqError If the subcommand is missing, is not `command`, or `command` is missing the `<cmd>` argument.
- @satisfies SRS-240, SRS-668

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_arguments_require_shell`|fn|priv|260-279|def _arguments_require_shell(args: Sequence[str]) -> bool|
|`_render_shell_command_line`|fn|priv|280-304|def _render_shell_command_line(command: str, args: Sequen...|
|`_filter_tsc_ignore_config_args`|fn|priv|305-321|def _filter_tsc_ignore_config_args(cmd: str, args: Sequen...|
|`filter_crate_evidence_lines`|fn|pub|322-325|def filter_crate_evidence_lines(|
|`validate_static_check_config`|fn|pub|424-489|def validate_static_check_config(sc_config: object) -> None|
|`entry_scan_by_config`|fn|pub|490-512|def entry_scan_by_config(lang_config: Mapping[str, object...|
|`entry_scan_by_crate`|fn|pub|513-535|def entry_scan_by_crate(lang_config: Mapping[str, object]...|
|`entry_config_scan_file`|fn|pub|536-565|def entry_config_scan_file(lang_config: Mapping[str, obje...|
|`entry_config_scan_spec`|fn|pub|566-609|def entry_config_scan_spec(lang_config: Mapping[str, obje...|
|`entry_config_scan_allows`|fn|pub|610-611|def entry_config_scan_allows(|
|`entry_scan_by_dir`|fn|pub|635-656|def entry_scan_by_dir(lang_config: Mapping[str, object]) ...|
|`entry_multi_path_capable`|fn|pub|657-673|def entry_multi_path_capable(lang_config: Mapping[str, ob...|
|`is_static_check_entry_available`|fn|pub|674-676|def is_static_check_entry_available(|
|`_split_csv_like_tokens`|fn|priv|708-742|def _split_csv_like_tokens(spec_rhs: str) -> list[str]|
|`parse_enable_static_check`|fn|pub|743-814|def parse_enable_static_check(spec: str) -> tuple[str, dict]|
|`_build_command_checker`|fn|priv|820-828|def _build_command_checker(|
|`dispatch_static_check_for_file`|fn|pub|872-878|def dispatch_static_check_for_file(|
|`dispatch_static_check_for_directory`|fn|pub|922-929|def dispatch_static_check_for_directory(|
|`dispatch_static_check_for_directories`|fn|pub|968-975|def dispatch_static_check_for_directories(|
|`dispatch_static_check_config_file`|fn|pub|1015-1020|def dispatch_static_check_config_file(|
|`dispatch_static_check_for_crate`|fn|pub|1071-1077|def dispatch_static_check_for_crate(|
|`dispatch_static_check_fallback_files`|fn|pub|1116-1122|def dispatch_static_check_fallback_files(|
|`_resolve_command_installation`|fn|priv|1172-1173|def _resolve_command_installation(|
|`_audit_command_entry_installation`|fn|priv|1201-1202|def _audit_command_entry_installation(|
|`audit_static_check_installation`|fn|pub|1235-1237|def audit_static_check_installation(|
|`_resolve_files`|fn|priv|1277-1319|def _resolve_files(inputs: Sequence[str]) -> list[str]|
|`StaticCheckBase`|class|pub|1325-1524|class StaticCheckBase(abc.ABC)|
|`StaticCheckBase.__init__`|fn|priv|1358-1364|def __init__(|
|`StaticCheckBase.is_available`|fn|pub|1393-1400|def is_available(self) -> tuple[bool, str]|
|`StaticCheckBase._check_file`|fn|priv|1402-1408|def _check_file(self, filepath: str) -> int|
|`StaticCheckBase._directory_command`|fn|priv|1410-1411|def _directory_command(|
|`StaticCheckBase.run`|fn|pub|1426-1461|def run(self) -> int|
|`StaticCheckBase.run_directory`|fn|pub|1462-1475|def run_directory(self, target: str, exclude_dirs: Sequen...|
|`StaticCheckBase.run_directories`|fn|pub|1476-1477|def run_directories(|
|`_directory_cwd`|fn|priv|1514-1527|def _directory_cwd(self, target: str) -> str | None|
|`_dir_exclude_tokens`|fn|priv|1528-1538|def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]|
|`_header_line`|fn|priv|1543-1553|def _header_line(self, filepath: str) -> str|
|`_execute`|fn|priv|1554-1561|def _execute(|
|`_render_block`|fn|priv|1616-1617|def _render_block(|
|`_emit_line`|fn|priv|1665-1674|def _emit_line(self, line: str) -> None|
|`StaticCheckCommand`|class|pub|1675-1874|class StaticCheckCommand(StaticCheckBase)|
|`StaticCheckCommand.__init__`|fn|priv|1696-1704|def __init__(|
|`StaticCheckCommand.is_available`|fn|pub|1742-1769|def is_available(self) -> tuple[bool, str]|
|`StaticCheckCommand._executable`|fn|priv|1770-1780|def _executable(self) -> str|
|`StaticCheckCommand._check_file`|fn|priv|1781-1801|def _check_file(self, filepath: str) -> int|
|`StaticCheckCommand._dir_exclude_tokens`|fn|priv|1802-1818|def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]|
|`StaticCheckCommand._directory_command`|fn|priv|1819-1820|def _directory_command(|
|`StaticCheckCommand._directory_cwd`|fn|priv|1835-1848|def _directory_cwd(self, target: str) -> str | None|
|`run_config_file`|fn|pub|1849-1878|def run_config_file(self, config_path: str, config_args: ...|
|`run_crate`|fn|pub|1879-1910|def run_crate(self, exclude_dirs: Sequence[str] = ()) -> int|
|`run_fallback_files`|fn|pub|1911-1936|def run_fallback_files(self) -> int|
|`run_static_check`|fn|pub|1942-1979|def run_static_check(argv: Sequence[str]) -> int|


---

# table_style.py | Python | 199L | 25 symbols | 2 imports | 26 comments
> Path: `src/usereq/table_style.py`
- @brief Canonical glyph set and border composers for every CLI-generated table.
- @details Single authoritative definition of the CLI table rendering style (SRS-636,
SRS-637, SRS-638): rounded corner borders, single-line content and inter-row
separators, and the double-line header-to-content separator. Pure formatting module
with no I/O and no intra-package dependencies so `usereq.config_cli` and `usereq.cli`
can both consume it.
@author useReq
@version 0.75.3

## Imports
```
from __future__ import annotations
from collections.abc import Sequence
```

## Definitions

- var `TABLE_TOP_LEFT = "╭"` (L17)
- var `TABLE_TOP_RIGHT = "╮"` (L20)
- @brief Rounded top-left corner glyph of the top border (SRS-636)."""
- var `TABLE_BOTTOM_LEFT = "╰"` (L23)
- @brief Rounded top-right corner glyph of the top border (SRS-636)."""
- var `TABLE_BOTTOM_RIGHT = "╯"` (L26)
- @brief Rounded bottom-left corner glyph of the bottom border (SRS-636)."""
- var `TABLE_HORIZONTAL = "─"` (L29)
- @brief Rounded bottom-right corner glyph of the bottom border (SRS-636)."""
- var `TABLE_VERTICAL = "│"` (L32)
- @brief Single-line horizontal filler glyph of content borders (SRS-636)."""
- var `TABLE_TOP_JUNCTION = "┬"` (L35)
- @brief Single-line vertical separator glyph of content rows (SRS-636)."""
- var `TABLE_BOTTOM_JUNCTION = "┴"` (L38)
- @brief Single-line column junction glyph of the top border (SRS-636)."""
- var `TABLE_ROW_LEFT = "├"` (L41)
- @brief Single-line column junction glyph of the bottom border (SRS-636)."""
- var `TABLE_ROW_JUNCTION = "┼"` (L44)
- @brief Single-line left junction glyph of an inter-row separator (SRS-638)."""
- var `TABLE_ROW_RIGHT = "┤"` (L47)
- @brief Single-line column junction glyph of an inter-row separator (SRS-638)."""
- var `TABLE_HEADER_FILL = "═"` (L50)
- @brief Single-line right junction glyph of an inter-row separator (SRS-638)."""
- var `TABLE_HEADER_LEFT = "╞"` (L53)
- @brief Double-line horizontal filler glyph of the header separator (SRS-637)."""
- var `TABLE_HEADER_JUNCTION = "╪"` (L56)
- @brief Double-line left junction glyph of the header separator (SRS-637)."""
- var `TABLE_HEADER_RIGHT = "╡"` (L59)
- @brief Double-line column junction glyph of the header separator (SRS-637)."""
- var `TABLE_BORDER_GLYPHS = frozenset(` (L62)
- @brief Double-line right junction glyph of the header separator (SRS-637)."""
- var `TABLE_HEADER_DOWN_JUNCTION = "╤"` (L84)
- @brief Every structural table glyph subject to ANSI border colorization (SRS-049).
- @details Cell payload characters never appear in this set, so colorization preserves payload text.
- var `TABLE_HEADER_UP_JUNCTION = "╧"` (L87)
- @brief Downward single-vertical double-horizontal junction glyph reserved by the SRS-641 separator vocabulary."""
- var `TABLE_BASE_GLYPHS = frozenset(` (L90)
- @brief Upward single-vertical double-horizontal junction glyph reserved by the SRS-641 separator vocabulary."""
- var `TABLE_SEPARATOR_GLYPHS = frozenset(` (L109)
- @brief Single-line base glyph set permitted in every CLI-generated table (SRS-641).
- @details Rounded corners `╭╮╰╯`, content separator `│`, horizontal filler `─`, top and bottom column junctions `┬┴`, and inter-row separator junctions `├┼┤`; table cell payload characters never belong to this set.
- @satisfies SRS-641
- var `TABLE_STRUCTURAL_GLYPHS = TABLE_BASE_GLYPHS | TABLE_SEPARATOR_GLYPHS` (L123)
- @brief Double-line separator glyph set permitted in every CLI-generated table (SRS-641).
- @details Header-separator glyphs `═╞╪╡` emitted by `header_separator` plus the vocabulary-reserved junctions `╤` and `╧`; no composer emits the reserved junctions today.
- @satisfies SRS-641
### fn `def top_border(widths: Sequence[int]) -> str` (L131-147)
- @brief Complete structural glyph vocabulary of every CLI-generated table (SRS-641).
- @brief Render the rounded top border line of one table.
- @details Union of `TABLE_BASE_GLYPHS` and `TABLE_SEPARATOR_GLYPHS`; every structural character of every CLI-generated table MUST belong to this 17-glyph set (SRS-641), while cell content colors and fonts stay unconstrained (SRS-642).
- @details Composes TABLE_TOP_LEFT, one TABLE_HORIZONTAL filler segment of `width + 2` cells per column (one padding space per cell side), TABLE_TOP_JUNCTION between adjacent columns, and TABLE_TOP_RIGHT (SRS-636).
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Top border line such as `╭─────┬───────╮`.
- @satisfies SRS-641, SRS-642
- @satisfies SRS-636

### fn `def header_separator(widths: Sequence[int]) -> str` (L148-167)
- @brief Render the double-line separator between the header row and the content rows.
- @details Composes TABLE_HEADER_LEFT, one TABLE_HEADER_FILL segment of `width + 2` cells per column, TABLE_HEADER_JUNCTION between adjacent columns, and TABLE_HEADER_RIGHT (SRS-637). Rendered exactly once per table, directly below the header row, so it stays the only double line of the table.
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Header separator line such as `╞═════╪═══════╡`.
- @satisfies SRS-637

### fn `def row_separator(widths: Sequence[int]) -> str` (L168-184)
- @brief Render the single-line separator between two content rows.
- @details Composes TABLE_ROW_LEFT, one TABLE_HORIZONTAL filler segment of `width + 2` cells per column, TABLE_ROW_JUNCTION between adjacent columns, and TABLE_ROW_RIGHT (SRS-638). Emitted only by tables that separate content rows.
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Inter-row separator line such as `├─────┼───────┤`.
- @satisfies SRS-638

### fn `def bottom_border(widths: Sequence[int]) -> str` (L185-199)
- @brief Render the rounded bottom border line of one table.
- @details Composes TABLE_BOTTOM_LEFT, one TABLE_HORIZONTAL filler segment of `width + 2` cells per column, TABLE_BOTTOM_JUNCTION between adjacent columns, and TABLE_BOTTOM_RIGHT (SRS-636).
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Bottom border line such as `╰─────┴───────╯`.
- @satisfies SRS-636

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`TABLE_TOP_LEFT`|var|pub|17||
|`TABLE_TOP_RIGHT`|var|pub|20||
|`TABLE_BOTTOM_LEFT`|var|pub|23||
|`TABLE_BOTTOM_RIGHT`|var|pub|26||
|`TABLE_HORIZONTAL`|var|pub|29||
|`TABLE_VERTICAL`|var|pub|32||
|`TABLE_TOP_JUNCTION`|var|pub|35||
|`TABLE_BOTTOM_JUNCTION`|var|pub|38||
|`TABLE_ROW_LEFT`|var|pub|41||
|`TABLE_ROW_JUNCTION`|var|pub|44||
|`TABLE_ROW_RIGHT`|var|pub|47||
|`TABLE_HEADER_FILL`|var|pub|50||
|`TABLE_HEADER_LEFT`|var|pub|53||
|`TABLE_HEADER_JUNCTION`|var|pub|56||
|`TABLE_HEADER_RIGHT`|var|pub|59||
|`TABLE_BORDER_GLYPHS`|var|pub|62||
|`TABLE_HEADER_DOWN_JUNCTION`|var|pub|84||
|`TABLE_HEADER_UP_JUNCTION`|var|pub|87||
|`TABLE_BASE_GLYPHS`|var|pub|90||
|`TABLE_SEPARATOR_GLYPHS`|var|pub|109||
|`TABLE_STRUCTURAL_GLYPHS`|var|pub|123||
|`top_border`|fn|pub|131-147|def top_border(widths: Sequence[int]) -> str|
|`header_separator`|fn|pub|148-167|def header_separator(widths: Sequence[int]) -> str|
|`row_separator`|fn|pub|168-184|def row_separator(widths: Sequence[int]) -> str|
|`bottom_border`|fn|pub|185-199|def bottom_border(widths: Sequence[int]) -> str|


---

# token_counter.py | Python | 123L | 7 symbols | 2 imports | 8 comments
> Path: `src/usereq/token_counter.py`
- @brief Token and character counting for generated output.
- @details Uses tiktoken for accurate token counting compatible with OpenAI/Claude models.
@author GitHub Copilot
@version 0.0.70

## Imports
```
import os
import tiktoken  # pyright: ignore[reportMissingImports]
```

## Definitions

### class `class TokenCounter` (L14-49)
- @brief Count tokens using tiktoken encoding (cl100k_base by default).
- @details Wrapper around tiktoken encoding to simplify token counting operations.
- fn `def __init__(self, encoding_name: str = "cl100k_base")` `priv` (L19-27)
  - @brief Count tokens using tiktoken encoding (cl100k_base by default).
  - @brief Initialize token counter with a specific tiktoken encoding.
  - @details Wrapper around tiktoken encoding to simplify token counting operations.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @param encoding_name Name of tiktoken encoding used for tokenization.
  - @return {None} Function return value.
- fn `def count_tokens(self, content: str) -> int` (L28-38)
  - @brief Count tokens in content string.
  - @details Uses `disallowed_special=()` to allow special tokens in input without raising errors. Returns 0 on failure.
  - @param content The text content to tokenize.
  - @return Integer count of tokens.
- fn `def count_chars(content: str) -> int` (L40-49)
  - @brief Count characters in content string.
  - @details Implements the count_chars function behavior with deterministic control flow.
  - @param content The text string.
  - @return Integer count of characters.

### fn `def count_file_metrics(content: str,` (L50-65)
- @brief Count tokens and chars for a content string.
- @details Implements the count_file_metrics function behavior with deterministic control flow.
- @param content The text content to measure.
- @param encoding_name The tiktoken encoding name (default: "cl100k_base").
- @return Dictionary with keys 'tokens' (int) and 'chars' (int).

### fn `def count_files_metrics(file_paths: list,` (L66-94)
- @brief Count tokens and chars for a list of files.
- @details Iterates through files, reading content and counting metrics. Gracefully handles read errors.
- @param file_paths List of file paths to process.
- @param encoding_name The tiktoken encoding name.
- @return List of dictionaries, each containing 'file', 'tokens', 'chars', and optionally 'error'.

### fn `def format_pack_summary(results: list) -> str` (L95-123)
- @brief Format a pack summary string from a list of file metrics.
- @details Generates a human-readable report including icons, per-file stats, and aggregate totals.
- @param results List of metrics dictionaries from count_files_metrics().
- @return Formatted summary string with per-file details and totals.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`TokenCounter`|class|pub|14-49|class TokenCounter|
|`TokenCounter.__init__`|fn|priv|19-27|def __init__(self, encoding_name: str = "cl100k_base")|
|`TokenCounter.count_tokens`|fn|pub|28-38|def count_tokens(self, content: str) -> int|
|`TokenCounter.count_chars`|fn|pub|40-49|def count_chars(content: str) -> int|
|`count_file_metrics`|fn|pub|50-65|def count_file_metrics(content: str,|
|`count_files_metrics`|fn|pub|66-94|def count_files_metrics(file_paths: list,|
|`format_pack_summary`|fn|pub|95-123|def format_pack_summary(results: list) -> str|

