"""!
@file cli.py
@brief CLI entry point implementing the useReq initialization flow.
@details Handles argument parsing, configuration management, and execution of useReq commands.
@author GitHub Copilot
@version 0.0.70
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import platform
import re
import secrets
import shutil
import subprocess  # nosec B404
import sys
import tempfile
import textwrap
import time
import tomllib
import urllib.error
import urllib.request
from argparse import Namespace
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import yaml

from . import config_cli
from .archive_check import CANONICAL_SKILL_NAMES
from .config_schema import (
    CONFIG_KEYS,
    DEFAULT_AUTO_INSTALL,
    DEFAULT_DOCS_DIR,
    DEFAULT_SRC_DIRS,
    DEFAULT_STATIC_CHECK,
    DEFAULT_TESTS_DIR,
    GLOBAL_CONFIG_KEYS,
    PROJECT_CONFIG_FILENAME,
    PROJECT_CONFIG_KEYS,
    SCOPE_GLOBAL,
    SCOPE_PROJECT,
    VALID_PROVIDER_NAMES,
    default_static_check_map,
    normalize_relative_dir,
    parameter_scope,
)
from .project_files import (
    ProjectScanError,
    collect_project_files,
    resolve_contained_path,
)
from .table_style import (
    TABLE_BORDER_GLYPHS,
    bottom_border,
    header_separator,
    row_separator,
    top_border,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
"""! @brief The absolute path to the repository root."""

RESOURCE_ROOT = Path(os.path.abspath(__file__)).parent / "resources"
"""! @brief The absolute lexical path of the packaged resources directory; never resolves symbolic links (SRS-505)."""

VERBOSE = False
"""! @brief Whether verbose output is enabled."""

DEBUG = False
"""! @brief Whether debug output is enabled."""

REQUIREMENTS_TEMPLATE_NAME = "Requirements_Template.md"
"""! @brief Name of the packaged requirements template file."""

CLI_USEREQ_VERSION_PLACEHOLDER = "%%CLIUSEREQVERSION%%"
"""! @brief Prompt document placeholder substituted with the running cli-usereq version at skill installation (SRS-751, SRS-095)."""

AUTO_INSTALL_CONFIG_KEY = "auto-install"
"""! @brief Configuration key storing the auto-install enabled flag (SRS-420)."""

VALID_PROVIDERS = frozenset(VALID_PROVIDER_NAMES)
"""! @brief Valid provider names accepted by ``--enable PROVIDER`` and ``--disable PROVIDER`` (SRS-275, SRS-364)."""

GLOBAL_CONFIG_DIRNAME = ".config"
"""! @brief Root configuration directory name located under the user HOME (SRS-387)."""

GLOBAL_CONFIG_APP_DIRNAME = "cli-usereq"
"""! @brief Application subdirectory name under ``~/.config`` (SRS-387)."""

GLOBAL_CONFIG_FILENAME = "config.json"
"""! @brief Canonical user-global configuration JSON filename holding `providers` and `auto-install` (SRS-288, SRS-387)."""

INSTALLED_SKILLS_MANIFEST_FILENAME = "installed-skills.json"
"""! @brief Sibling JSON manifest filename tracking cli-usereq-managed skills per provider (SRS-822)."""

INSTALLED_SKILLS_MANIFEST_SCHEMA_VERSION = 1
"""! @brief Schema version stored inside `installed-skills.json` (SRS-822)."""

_TEMPLATE_REF_RE = re.compile(r"%%TEMPLATE_PATH%%/([A-Za-z0-9_.\-]+\.md)")
"""! @brief Pattern matching packaged template filenames referenced by prompt documents (SRS-825)."""


def home_dir() -> Path:
    """!
    @brief Resolve the user HOME directory used for user-level CLI configuration.
    @details Single indirection point over ``Path.home()`` so tests and embedders can
    redirect all user-level provider and configuration paths deterministically. Complexity: O(1).
    @return {Path} Absolute user HOME directory path.
    @satisfies SRS-381, SRS-387
    """
    return Path.home()


def get_global_config_path() -> Path:
    """!
    @brief Resolve the user-global configuration file path.
    @details Builds ``~/.config/cli-usereq/config.json`` from the effective home directory
    returned by :func:`home_dir`; the file persists only the global-scoped keys `providers`
    and `auto-install` (SRS-288, SRS-774). Complexity: O(1).
    @return {Path} Absolute path of the user-global configuration file.
    @satisfies SRS-288, SRS-387
    """
    return (
        home_dir()
        / GLOBAL_CONFIG_DIRNAME
        / GLOBAL_CONFIG_APP_DIRNAME
        / GLOBAL_CONFIG_FILENAME
    )


def get_installed_skills_manifest_path() -> Path:
    """!
    @brief Resolve the sibling managed-skills manifest file path under user configuration.
    @details Composes `<global_config_dir>/installed-skills.json` beside `config.json`
    so managed skill ownership tracking never mutates `config.json` or `.usereq.conf`
    (SRS-418, SRS-419, SRS-822). Complexity: O(1). Side effects: none.
    @return {Path} Absolute path of `installed-skills.json`.
    @satisfies SRS-418, SRS-419, SRS-822
    """
    return get_global_config_path().parent / INSTALLED_SKILLS_MANIFEST_FILENAME


def get_project_config_path(project_base: Path) -> Path:
    """!
    @brief Resolve the project-local configuration file path.
    @details Composes `<project_base>/.usereq.conf` lexically from the validated
    `--prj-base` project base; existence is never tested here. The file persists all
    project-scoped keys `docs-dir`, `tests-dir`, `src-dir`, and `static-check`, saving
    missing defaults automatically on read and write while preserving pre-existing values
    (SRS-768, SRS-769, SRS-770, SRS-798).
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @return {Path} Absolute path of the project-local configuration file.
    @satisfies SRS-768, SRS-769, SRS-770, SRS-798
    """
    return project_base / PROJECT_CONFIG_FILENAME


def guidelines_dir() -> Path:
    """!
    @brief Resolve the packaged guidelines directory of the running installation.
    @details Composes the packaged resources root of the running installation with the
    non-configurable ``guidelines`` suffix so installed skills reference the resources
    shipped with this installation instead of any external copy (SRS-360, SRS-497);
    composition is lexical and never resolves symbolic links (SRS-505).
    @return {Path} Absolute path of the packaged guidelines directory.
    @satisfies SRS-360, SRS-497, SRS-505
    """
    return RESOURCE_ROOT / "guidelines"


def templates_dir() -> Path:
    """!
    @brief Resolve the packaged document-template directory of the running installation.
    @details Composes the packaged resources root of the running installation with the
    non-configurable ``templates`` suffix feeding the ``%%TEMPLATE_PATH%%`` substitution
    so installed skills reference the templates shipped with this installation (SRS-498);
    composition is lexical and never resolves symbolic links (SRS-505).
    @return {Path} Absolute path of the packaged templates directory.
    @satisfies SRS-495, SRS-498, SRS-505
    """
    return RESOURCE_ROOT / "templates"


def format_home_relative_path(path: Path) -> str:
    """!
    @brief Render an absolute path in ``~/`` home-relative form.
    @details Returns ``~`` for the HOME directory, ``~/<rel>`` with POSIX separators for any
    path under HOME, and the absolute string for paths outside HOME. Normalization is
    strictly lexical via ``os.path.abspath``: symbolic links are never resolved, so a
    symlinked ``~/.config`` or packaged resources directory still renders lexically and the
    hardcoded provider skills roots of SRS-382..SRS-386, SRS-486, and SRS-493 render verbatim
    (SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515). No filesystem access
    occurs beyond path composition. Complexity: O(1). Side effects: none.
    @param path {Path} Absolute path to render.
    @return {str} Home-relative rendering when the path is under HOME, otherwise absolute.
    @satisfies SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515
    """
    resolved_home = Path(os.path.abspath(home_dir()))
    resolved_path = Path(os.path.abspath(path))
    if resolved_path == resolved_home:
        return "~"
    try:
        relative = resolved_path.relative_to(resolved_home).as_posix()
    except ValueError:
        return str(resolved_path)
    return f"~/{relative}"


def provider_skills_root(provider: str) -> Path:
    """!
    @brief Resolve the user-level skills installation root for one provider.
    @details Maps ``provider`` to its hardcoded user-level skills directory under the
    user HOME (antigravity -> ``~/.gemini/config/skills``, claude -> ``~/.claude/skills``,
    codex -> ``~/.codex/skills``, copilot -> ``~/.copilot/skills``, openclaw ->
    ``~/.openclaw/workspace/skills``, opencode -> ``~/.config/opencode/skills``, pi ->
    ``~/.pi/agent/skills``). Paths are computed lazily from :func:`home_dir` so HOME
    redirection stays consistent across a single process run. Skills are the only
    supported artifact type (SRS-381). Complexity: O(1). Side effects: none.
    @param provider {str} Provider selector from ``{antigravity, claude, codex, copilot, openclaw, opencode, pi}``.
    @return {Path} Absolute user-level skills target directory for the provider.
    @throws {ReqError} Raised with exit code 1 when the provider defines no user-level skills root.
    @satisfies SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-354, SRS-486, SRS-493
    """
    home = home_dir()
    roots: dict[str, Path] = {
        "antigravity": home / ".gemini" / "config" / "skills",
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "copilot": home / ".copilot" / "skills",
        "openclaw": home / ".openclaw" / "workspace" / "skills",
        "opencode": home / ".config" / "opencode" / "skills",
        "pi": home / ".pi" / "agent" / "skills",
    }
    root = roots.get(provider)
    if root is None:
        raise ReqError(
            f"Error: provider '{provider}' does not define a user-level skills root",
            1,
        )
    return root


def provider_skills_path(provider: str) -> str:
    """!
    @brief Render the home-relative hardcoded skills root shown in the `show` Providers table.
    @details Joins the effective user HOME with the hardcoded provider skills root from
    :func:`provider_skills_root` (SRS-382..SRS-386, SRS-486, SRS-493) and renders the result
    through :func:`format_home_relative_path` as a `~/`-prefixed POSIX path without resolving
    symbolic links. Complexity: O(1). Side effects: none.
    @param provider {str} Provider selector from ``{antigravity, claude, codex, copilot, openclaw, opencode, pi}``.
    @return {str} Home-relative skills installation root such as ``~/.pi/agent/skills``.
    @throws {ReqError} Raised with exit code 1 when the provider is unknown.
    @satisfies SRS-462, SRS-463, SRS-485
    """
    return format_home_relative_path(provider_skills_root(provider))


INVALID_WT_NAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f\s]')
"""! @brief Regex matching characters invalid in both Linux and Windows directory names."""


def validate_provider_name(name: str) -> str:
    """!
    @brief Validate one provider name token supplied via ``--enable`` or ``--disable``.
    @details Normalizes the token to lowercase and validates membership in
    :data:`VALID_PROVIDERS`; unknown tokens raise a deterministic English `ReqError`
    payload identifying the invalid token (SRS-278, SRS-422). Complexity: O(1).
    No side effects.
    @param name {str} Raw provider name token as supplied on the command line or read
    from the persisted `"providers"` array.
    @return {str} Normalized lowercase provider name.
    @throws {ReqError} Raised with exit code 1 when the token is not a valid provider.
    @satisfies SRS-275, SRS-278, SRS-364, SRS-422
    """
    normalized = (name or "").strip().lower()
    if normalized not in VALID_PROVIDERS:
        raise ReqError(
            f"Error: unknown provider '{name}'; "
            f"valid providers: {', '.join(sorted(VALID_PROVIDERS))}",
            1,
        )
    return normalized


def resolve_provider_configs(
    provider_names: list[str],
) -> dict[str, bool]:
    """!
    @brief Resolve per-provider enablement from ``--enable PROVIDER`` names only.
    @details Initializes every provider as disabled, validates each supplied name
    through :func:`validate_provider_name`, and marks validated providers as enabled;
    enabling a provider implicitly enables its skills, the only supported artifact
    (SRS-035, SRS-464). Complexity: O(N) in provider-name token count. No external
    side effects.
    @param provider_names {list[str]} Raw provider name strings from ``--enable`` or the
    persisted `"providers"` array.
    @return {dict[str, bool]} Mapping provider -> enabled flag covering every valid provider.
    @throws {ReqError} Raised when a provider name is unknown (SRS-278).
    @satisfies SRS-275, SRS-279, SRS-364
    @see validate_provider_name
    """
    configs: dict[str, bool] = {name: False for name in sorted(VALID_PROVIDERS)}
    for raw_name in provider_names:
        provider = validate_provider_name(raw_name)
        configs[provider] = True
    return configs


ANSI_BRIGHT_RED = "\033[91m"
"""! @brief ANSI escape prefix for bright red terminal output."""

ANSI_BRIGHT_GREEN = "\033[92m"
"""! @brief ANSI escape prefix for bright green terminal output."""

ANSI_RESET = "\033[0m"
"""! @brief ANSI escape sequence that resets terminal style."""

RELEASE_CHECK_TIMEOUT_SECONDS = 2.0
"""! @brief Hardcoded default timeout for startup release-check HTTP calls."""

RELEASE_CHECK_IDLE_DELAY_SECONDS = 3600
"""! @brief Hardcoded startup release-check idle-delay in seconds."""

RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS = 86400
"""! @brief Hardcoded startup release-check idle-delay in seconds for API rate limiting."""

TOOL_PROGRAM_NAME = "cli-usereq"
"""! @brief Hardcoded uv tool requirement name matching the PyPI distribution name of this package (SRS-435).
@details Used as the target of `uv tool install`/`uv tool uninstall` commands; it matches the
`[project].name` distribution name registered in the PyPI trusted publisher for repository
`Ogekuri/CLI-useReq` (SRS-343, SRS-344, SRS-433, SRS-435)."""

TOOL_RECEIPT_FILENAME = "uv-receipt.toml"
"""! @brief Canonical uv tool receipt filename recording the installed requirement source (SRS-343, SRS-440)."""

NON_REGISTRY_REQUIREMENT_KEYS = (
    "git",
    "url",
    "path",
    "editable",
    "rev",
    "tag",
    "branch",
)
"""! @brief Receipt requirement keys marking a uv tool source other than the PyPI index (SRS-440).
@details `uv` records the resolved source of every installed tool requirement in its receipt;
any of these keys means the requirement does not resolve from the PyPI index, so the plain
`--upgrade` form cannot replace the installed distribution (SRS-343, SRS-440)."""

RELEASE_CHECK_PROGRAM_NAME = "usereq"
"""! @brief Program identifier used in release-check idle-state cache directory.
@details Fixes the idle-state cache path to `~/.cache/usereq/check_version_idle-time.json`
independently of the PyPI distribution name `cli-usereq` (SRS-345, SRS-346)."""

GITHUB_REPOSITORY_OWNER = "Ogekuri"
"""! @brief Hardcoded GitHub owner used by upgrade and release-check endpoints."""

GITHUB_REPOSITORY_NAME = "CLI-useReq"
"""! @brief Hardcoded GitHub repository used by upgrade and release-check endpoints."""

RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME = ".cache"
"""! @brief Root cache directory name located under `$HOME`."""

RELEASE_CHECK_IDLE_FILENAME = "check_version_idle-time.json"
"""! @brief Canonical release-check idle-state JSON filename."""

GITHUB_RELEASES_LATEST_URL = (
    f"https://api.github.com/repos/{GITHUB_REPOSITORY_OWNER}/"
    f"{GITHUB_REPOSITORY_NAME}/releases/latest"
)
"""! @brief Hardcoded GitHub API endpoint queried by `--ver`/`--version` and `--upgrade --develop` (SRS-442, SRS-451).
@details Intermediate and test releases are published on GitHub; this endpoint resolves the
latest tagged release independently of the branch holding the tag. The default `--upgrade`
path never queries it and installs from the PyPI index (SRS-343, SRS-440)."""

GITHUB_UPGRADE_SOURCE = (
    f"git+https://github.com/{GITHUB_REPOSITORY_OWNER}/{GITHUB_REPOSITORY_NAME}.git"
)
"""! @brief Hardcoded git source base used only by `--upgrade --develop` (alias `--dev`) installs (SRS-440, SRS-445).
@details The uv `--from` reference appends `@<TAG>` with the raw SRS-451 release tag so the
install pins the latest tagged release regardless of the branch holding the tag (SRS-452)."""

PYPI_PROJECT_JSON_URL = "https://pypi.org/pypi/cli-usereq/json"
"""! @brief Hardcoded PyPI JSON API endpoint for latest-version resolution (SRS-430).
@details The startup release-check and `--ver`/`--version` read `info.version` from this
endpoint; PyPI is the sole source for version verification and default self-upgrade
(SRS-343, SRS-441, SRS-442)."""

UNKNOWN_VERSION_LABEL = "unknown"
"""! @brief Label printed by `--ver`/`--version` when a remote latest version cannot be fetched (SRS-442)."""

VERSION_REPORT_LABEL_WIDTH = 18
"""! @brief Left-justified label-field width aligning the `: <version>` column of every `--ver`/`--version` line (SRS-518)."""

FORCE_ONLINE_RELEASE_CHECK = False
"""! @brief Startup-scoped override that bypasses release-check idle-state gating when enabled."""


class ReqError(Exception):
    """! @brief Dedicated exception for expected CLI errors.
    @details This exception is used to bubble up known error conditions that should be reported to the user without a stack trace.
    """

    def __init__(self, message: str, code: int = 1) -> None:
        """!
        @brief Initialize an expected CLI failure payload.
                @param message Human-readable error message.
                @param code Process exit code bound to the failure category.
        @details Implements the __init__ function behavior with deterministic control flow.
        @return {None} Function return value.
        """
        super().__init__(message)
        self.message = message
        self.code = code


def log(msg: str) -> None:
    """!
    @brief Prints an informational message.
        @param msg The message string to print.
    @details Implements the log function behavior with deterministic control flow.
    @return {None} Function return value.
    """
    print(msg)


def dlog(msg: str) -> None:
    """!
    @brief Prints a debug message if debugging is active.
        @param msg The debug message string to print.
    @details Implements the dlog function behavior with deterministic control flow.
    @return {None} Function return value.
    """
    if DEBUG:
        print("DEBUG:", msg)


def vlog(msg: str) -> None:
    """!
    @brief Prints a verbose message if verbose mode is active.
        @param msg The verbose message string to print.
    @details Implements the vlog function behavior with deterministic control flow.
    @return {None} Function return value.
    """
    if VERBOSE:
        print(msg)


def build_parser() -> argparse.ArgumentParser:
    """! @brief Builds the CLI argument parser.
    @return Configured ArgumentParser instance.
    @details Defines all supported CLI arguments, flags, and help texts. Provider enablement
    is configured exclusively via the repeatable ``--enable PROVIDER`` argument, which
    accepts only the provider CLI name exactly like ``--disable PROVIDER`` (SRS-275,
    SRS-034); skills are the only supported artifact type. Every SRS-408 analysis subcommand
    accepts the
    global base arguments ``--prj-base`` and ``--git-base`` both before and after the subcommand
    token; ``--prj-base`` is mandatory only for the SRS-396 project-scan subcommands (enforced by
    ``_require_prj_base``) and ``--git-base`` is never mandatory for any SRS-408 subcommand
    (SRS-392, SRS-393, SRS-396, SRS-397, SRS-410). The SRS-657 commands (``set-docs-dir``,
    ``set-src-dir``, ``set-tests-dir``, ``test-static-check``, ``git-check``, ``docs-check``,
    ``git-wt-name``, ``git-wt-create``, ``git-wt-delete``) are bare subcommand tokens without
    the ``--`` prefix (SRS-657); legacy ``--``-prefixed forms are not parsed (SRS-658) and the
    global base arguments are accepted before and after each of these tokens (SRS-659). The
    ``--force`` auxiliary argument is
    accepted by ``--upgrade`` (with or without ``--develop``/``--dev``) and forces full
    package download and complete reinstallation (SRS-508, SRS-511). The ``audit``
    subcommand accepts optional ``--prj-base`` context, audits every configured
    static-check entry installation, and never requires ``--prj-base`` (SRS-621..SRS-628).
    Directory and static-check configuration is project-scoped: ``set-*-dir`` and the
    static-check configuration flags require ``--prj-base`` and persist in
    ``<prj-base>/.usereq.conf`` (SRS-769, SRS-772); ``show`` accepts optional
    ``--prj-base`` (SRS-773), while ``install``, ``uninstall``, and ``check`` operate
    exclusively on user-level CLI skills directories under HOME (SRS-381, SRS-447, SRS-755).
    """
    usage = (
        "req [-h] [--upgrade] [--develop] [--dev] [--force] [--uninstall] [--prj-base PRJ_BASE] [--git-base GIT_BASE] "
        "[--verbose] [--debug] "
        "[--print [PATH]] [--info [PATH]] [--print-raw] [--write-config] [--get PATH] [--set PATH VALUE] [--unset PATH] "
        "[--enable PROVIDER] [--disable PROVIDER] [--enable-auto-install] [--disable-auto-install] "
        "[--enable-static-check SPEC] [--disable-static-check SPEC] [--reset-static-check] "
        "{set-docs-dir,set-src-dir,set-tests-dir,test-static-check,git-check,docs-check,git-wt-name,git-wt-create,"
        "git-wt-delete,files-tokens,files-summarize,files-compress,files-find,tokens,summarize,compress,find,"
        "files-static-check,static-check,references,context,init,srs-lint,trace,srs-diff,impact,srs-renumber,"
        "install,audit,uninstall,show,check} ..."
    )
    parser = argparse.ArgumentParser(
        description="Initialize a project with useReq resources.",
        prog="req",
        usage=usage,
    )
    parser.add_argument(
        "--prj-base",
        type=Path,
        default=None,
        dest="prj_base",
        help=(
            "Absolute project base directory holding the project-local .usereq.conf "
            "file (docs-dir, tests-dir, src-dir, static-check). Required for docs-check, "
            "git-wt-create, set-*-dir, --enable/--disable/--reset-static-check, "
            "--set/--unset on project-scoped paths, the project-scan analysis "
            "subcommands (tokens, summarize, references, compress, find, static-check, "
            "files-static-check), and the deterministic SRS subcommands (context, init, "
            "srs-lint, trace, srs-diff, impact, srs-renumber); optional for show, audit, "
            "--print, --info, and --get."
        ),
    )
    parser.add_argument(
        "--git-base",
        type=Path,
        default=None,
        dest="git_base",
        help=(
            "Absolute git repository base directory used as working directory "
            "for every git operation. Required by git-check, git-wt-name, "
            "git-wt-create, and git-wt-delete."
        ),
    )
    parser.add_argument(
        "--print",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        dest="config_print",
        help=(
            "Print the current configuration tree; with PATH, print only that "
            "canonical subtree or parameter. Project-scoped parameters resolve "
            "from --prj-base/.usereq.conf when --prj-base is supplied."
        ),
    )
    parser.add_argument(
        "--info",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        dest="config_info",
        help=(
            "Print the configuration schema documentation with defaults and "
            "copyable commands; with PATH, document only that subtree."
        ),
    )
    parser.add_argument(
        "--print-raw",
        action="store_true",
        default=False,
        dest="config_print_raw",
        help=(
            "Print the raw bytes of ~/.config/cli-usereq/config.json without tree "
            "formatting or headings."
        ),
    )
    parser.add_argument(
        "--write-config",
        action="store_true",
        default=False,
        dest="config_write",
        help=(
            "Write the schema default of every global-scoped configuration "
            "parameter (providers, auto-install) missing from "
            "~/.config/cli-usereq/config.json without altering stored values."
        ),
    )
    parser.add_argument(
        "--get",
        metavar="PATH",
        default=None,
        dest="config_get",
        help=(
            "Print the JSON value stored at the canonical configuration PATH; "
            "project-scoped parameters resolve from --prj-base/.usereq.conf "
            "when --prj-base is supplied."
        ),
    )
    parser.add_argument(
        "--set",
        nargs=2,
        metavar=("PATH", "VALUE"),
        default=None,
        dest="config_set",
        help=(
            "Validate and store VALUE at the canonical configuration PATH; "
            "project-scoped paths require --prj-base and persist in "
            "<prj-base>/.usereq.conf."
        ),
    )
    parser.add_argument(
        "--unset",
        metavar="PATH",
        default=None,
        dest="config_unset",
        help=(
            "Restore the schema default at the canonical configuration PATH or "
            "remove the addressed collection element; project-scoped paths "
            "require --prj-base."
        ),
    )
    parser.add_argument(
        "--upgrade", action="store_true", help="Upgrade the tool with uv from PyPI."
    )
    parser.add_argument(
        "--develop",
        "--dev",
        action="store_true",
        help=(
            "With --upgrade: install the latest tagged GitHub release "
            "(git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>, resolved via the "
            "GitHub releases API regardless of branch) instead of PyPI. "
            "--dev is an equivalent alias of --develop."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        dest="force",
        help=(
            "With --upgrade: force full package download and complete "
            "reinstallation (uv tool install ... --force --reinstall "
            "--refresh). Without --force the standard install/update "
            "process runs without any forcing option."
        ),
    )
    parser.add_argument(
        "--uninstall", action="store_true", help="Uninstall the tool with uv."
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Show verbose progress messages."
    )
    parser.add_argument(
        "--debug", action="store_true", help="Show debug logs for diagnostics."
    )
    parser.add_argument(
        "--enable",
        action="append",
        metavar="PROVIDER",
        dest="enable_provider",
        help=(
            "Enable a provider without installing (repeatable); run the "
            "'install' subcommand to install its skills. "
            "PROVIDER: one of antigravity|claude|codex|copilot|openclaw|opencode|pi."
        ),
    )
    parser.add_argument(
        "--disable",
        action="append",
        metavar="PROVIDER",
        dest="disable_provider",
        help=(
            "Disable a provider (repeatable); one of "
            "antigravity|claude|codex|copilot|openclaw|opencode|pi."
        ),
    )
    parser.add_argument(
        "--enable-auto-install",
        action="store_true",
        dest="enable_auto_install",
        help=(
            "Reinstall the configured providers automatically after a "
            "successful --upgrade."
        ),
    )
    parser.add_argument(
        "--disable-auto-install",
        action="store_true",
        dest="disable_auto_install",
        help="Skip automatic provider reinstallation after a successful --upgrade.",
    )
    parser.add_argument(
        "--enable-static-check",
        action="append",
        metavar="SPEC",
        dest="enable_static_check",
        default=None,
        help=(
            "Configure a static-check tool for a language in "
            "<prj-base>/.usereq.conf; requires --prj-base. "
            "SPEC format: LANG=MODULE[,CMD[,PARAM...]]. "
            "MODULE: Command (the only module; case-insensitive). "
            "LANG: Python, C, C++, C#, Rust, JavaScript, TypeScript, Java, Go, Ruby, "
            "PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir (case-insensitive). "
            "CMD is the binary resolved on PATH and subsequent tokens are params; "
            "tokens containing commas must be wrapped in double quotes. "
            "Repeatable: multiple flags per language append multiple entries. "
            "Example: --enable-static-check Python=Command,pyright,--outputjson "
            "--enable-static-check C=Command,/usr/bin/cppcheck,--check-library"
        ),
    )
    parser.add_argument(
        "--disable-static-check",
        action="append",
        metavar="SPEC",
        dest="disable_static_check",
        help=(
            "Disable configured static-check entries in "
            "<prj-base>/.usereq.conf; requires --prj-base. "
            "SPEC format: LANG=MODULE[,CMD[,PARAM...]] removes the exact matching "
            "entry; bare LANG sets enabled to disable with an empty checkers list."
        ),
    )
    parser.add_argument(
        "--reset-static-check",
        action="store_true",
        default=False,
        dest="reset_static_check",
        help=(
            "Reset the static-check configuration for all canonical languages in "
            "<prj-base>/.usereq.conf to the packaged default configuration; "
            "requires --prj-base."
        ),
    )
    # Bare analysis subcommands (SRS-408). Legacy --prefixed forms are not parsed
    # (SRS-409); --prj-base is mandatory exactly per SRS-396/SRS-410 and --git-base is
    # never mandatory for SRS-408 subcommands (SRS-410).
    # SUPPRESS defaults prevent subparser defaults from clobbering values parsed
    # by the main parser before the subcommand token.
    base_options = argparse.ArgumentParser(add_help=False)
    base_options.add_argument(
        "--prj-base",
        type=Path,
        default=argparse.SUPPRESS,
        dest="prj_base",
        help="Absolute project base directory; required by project-scan analysis subcommands.",
    )
    base_options.add_argument(
        "--git-base",
        type=Path,
        default=argparse.SUPPRESS,
        dest="git_base",
        help="Absolute git repository base directory; optional runtime context for analysis subcommands.",
    )
    # SRS-447: the install subparser does not define or consume --prj-base; install
    # is fully user-level and performs no project-side operations (SRS-448).
    install_options = argparse.ArgumentParser(add_help=False)
    subparsers = parser.add_subparsers(
        dest="command",
        title="subcommands",
        description=(
            "Directory configuration, static-check testbed, git, and docs "
            "subcommands (set-docs-dir, set-src-dir, set-tests-dir, "
            "test-static-check, git-check, docs-check, git-wt-name, "
            "git-wt-create, git-wt-delete) and project-scan analysis "
            "subcommands (tokens, summarize, references, compress, find, "
            "static-check, files-static-check) run with the global base "
            "arguments accepted before and after the subcommand token; "
            "--prj-base and --git-base are mandatory where required by each "
            "subcommand. Legacy --prefixed forms are not accepted."
        ),
        metavar=(
            "{set-docs-dir,set-src-dir,set-tests-dir,test-static-check,"
            "git-check,docs-check,git-wt-name,git-wt-create,git-wt-delete,"
            "files-tokens,files-summarize,files-compress,files-find,tokens,"
            "summarize,compress,find,files-static-check,static-check,references,"
            "context,init,srs-lint,trace,srs-diff,impact,srs-renumber,"
            "install,audit,uninstall,show,check}"
        ),
    )

    # Directory configuration subcommands (SRS-657): bare tokens without the legacy
    # -- prefix (SRS-658); --prj-base and --git-base are accepted before and after
    # each token (SRS-659) and --prj-base stays mandatory for set-*-dir (SRS-396).
    sub = subparsers.add_parser(
        "set-docs-dir",
        parents=[base_options],
        usage="req set-docs-dir DOCS_DIR [--prj-base PRJ_BASE]",
        help=(
            "Configure DOCS_DIR as the project-relative documentation directory "
            "(requires --prj-base)."
        ),
    )
    sub.add_argument("set_docs_dir", metavar="DOCS_DIR")

    sub = subparsers.add_parser(
        "set-src-dir",
        parents=[base_options],
        usage="req set-src-dir SRC_DIR [SRC_DIR ...] [--prj-base PRJ_BASE]",
        help=(
            "Configure the ordered project-relative source directories; the "
            "given SRC_DIR entries replace the stored list (requires --prj-base)."
        ),
    )
    sub.add_argument("set_src_dir", nargs="+", metavar="SRC_DIR")

    sub = subparsers.add_parser(
        "set-tests-dir",
        parents=[base_options],
        usage="req set-tests-dir TESTS_DIR [--prj-base PRJ_BASE]",
        help=(
            "Configure TESTS_DIR as the project-relative test directory "
            "(requires --prj-base)."
        ),
    )
    sub.add_argument("set_tests_dir", metavar="TESTS_DIR")

    # Standalone static-check testbed subcommand (SRS-240, SRS-657, SRS-668): REMAINDER keeps
    # the historical behavior of consuming every following token, including tokens
    # starting with '-'; no base argument is defined or required.
    sub = subparsers.add_parser(
        "test-static-check",
        usage="req test-static-check command <cmd> [ARG ...]",
        help=(
            "Run static analysis: test-static-check command <cmd> [FILES...]. "
            "Subcommand: command <cmd> (the only checker form). "
            "[FILES] may be files, directories, or glob patterns including ** "
            "(standalone, no --prj-base required)."
        ),
    )
    sub.add_argument("test_static_check", nargs=argparse.REMAINDER, metavar="ARG")

    # Git and docs subcommands (SRS-657): --git-base is mandatory for git-check,
    # git-wt-name, git-wt-create, and git-wt-delete (SRS-397); --prj-base is
    # mandatory for docs-check (SRS-396) and for git-wt-create (SRS-320).
    sub = subparsers.add_parser(
        "git-check",
        parents=[base_options],
        usage="req git-check --git-base GIT_BASE",
        help=(
            "Check git repository status: clean work tree and valid HEAD "
            "(requires --git-base)."
        ),
    )

    sub = subparsers.add_parser(
        "docs-check",
        parents=[base_options],
        usage="req docs-check --prj-base PRJ_BASE",
        help=(
            "Check existence of REQUIREMENTS.md, WORKFLOW.md, and REFERENCES.md "
            "in docs-dir (requires --prj-base)."
        ),
    )

    sub = subparsers.add_parser(
        "git-wt-name",
        parents=[base_options],
        usage="req git-wt-name --git-base GIT_BASE",
        help=(
            "Print a standardized worktree name: "
            "useReq-<PROJECT>-<BRANCH>-<TIMESTAMP>-<6HEX> (requires --git-base)."
        ),
    )

    sub = subparsers.add_parser(
        "git-wt-create",
        parents=[base_options],
        usage="req git-wt-create WT_NAME --git-base GIT_BASE --prj-base PRJ_BASE [--json]",
        help=(
            "Create a git worktree and branch with the given name, copying .venv "
            "and node_modules from --prj-base when present (requires --git-base "
            "and --prj-base)."
        ),
    )
    sub.add_argument("git_wt_create", metavar="WT_NAME")
    sub.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        default=False,
        help="Emit schema-version-1 JSON metadata for the created worktree.",
    )

    sub = subparsers.add_parser(
        "git-wt-delete",
        parents=[base_options],
        usage="req git-wt-delete WT_NAME --git-base GIT_BASE",
        help=("Remove a git worktree and branch by name (requires --git-base)."),
    )
    sub.add_argument("git_wt_delete", metavar="WT_NAME")

    sub = subparsers.add_parser(
        "files-tokens",
        parents=[base_options],
        usage="req files-tokens FILE [FILE ...]",
        help="Count tokens and chars for the given files.",
    )
    sub.add_argument("files_tokens", nargs="+", metavar="FILE")

    sub = subparsers.add_parser(
        "files-summarize",
        parents=[base_options],
        usage="req files-summarize FILE [FILE ...]",
        help="Generate LLM reference markdown for the given files.",
    )
    sub.add_argument("files_summarize", nargs="+", metavar="FILE")

    sub = subparsers.add_parser(
        "files-compress",
        parents=[base_options],
        usage="req files-compress FILE [FILE ...]",
        help=(
            "Generate compressed output for the given files; code lines carry "
            "`<n>:` source line-number prefixes by default."
        ),
    )
    sub.add_argument("files_compress", nargs="+", metavar="FILE")

    sub = subparsers.add_parser(
        "files-find",
        parents=[base_options],
        usage="req files-find TAG PATTERN FILE [FILE ...]",
        help=(
            "Find and extract specific constructs: files-find TAG PATTERN FILE ... "
            "TAG accepts pipe-separated tags; the per-language tag catalog is "
            "printed on invalid TAG or non-matching filter errors. Extracted code "
            "is emitted as-is with `<n>:` source line-number prefixes."
        ),
    )
    sub.add_argument("files_find", nargs="+", metavar="ARG")

    sub = subparsers.add_parser(
        "tokens",
        parents=[base_options],
        usage="req tokens --prj-base PRJ_BASE",
        help=(
            "Count tokens/chars for REQUIREMENTS.md, WORKFLOW.md, and REFERENCES.md "
            "in the configured docs-dir."
        ),
    )

    sub = subparsers.add_parser(
        "summarize",
        parents=[base_options],
        usage="req summarize --prj-base PRJ_BASE [--detail full|compact] [--trace-index]",
        help=(
            "Generate LLM reference markdown for all source files in the configured "
            "src-dir directories."
        ),
    )
    sub.add_argument(
        "--detail",
        choices=("full", "compact"),
        default="full",
        help="Markdown rendering density: full (default) or compact (~75%% fewer tokens).",
    )
    sub.add_argument(
        "--trace-index",
        action="store_true",
        default=False,
        help="Append a reverse Traceability Index (SRS -> Symbols) section.",
    )

    sub = subparsers.add_parser(
        "references",
        parents=[base_options],
        usage="req references --prj-base PRJ_BASE [--detail full|compact] [--trace-index]",
        help=(
            "Execute summarize and overwrite REFERENCES.md in the configured "
            "docs-dir with its captured output (requires --prj-base)."
        ),
    )
    sub.add_argument(
        "--detail",
        choices=("full", "compact"),
        default="full",
        help="Markdown rendering density: full (default) or compact (~75%% fewer tokens).",
    )
    sub.add_argument(
        "--trace-index",
        action="store_true",
        default=False,
        help="Append a reverse Traceability Index (SRS -> Symbols) section.",
    )

    sub = subparsers.add_parser(
        "compress",
        parents=[base_options],
        usage="req compress --prj-base PRJ_BASE",
        help=(
            "Generate compressed output for all source files in the configured "
            "src-dir directories; code lines carry `<n>:` source line-number "
            "prefixes by default."
        ),
    )

    sub = subparsers.add_parser(
        "find",
        parents=[base_options],
        usage="req find --prj-base PRJ_BASE TAG PATTERN",
        help=(
            "Find and extract specific constructs from the configured src-dir: "
            "find TAG PATTERN. TAG accepts pipe-separated tags; the per-language "
            "tag catalog is printed on invalid TAG or non-matching filter errors. "
            "Extracted code is emitted as-is with `<n>:` source line-number "
            "prefixes."
        ),
    )
    sub.add_argument("find", nargs=2, metavar=("TAG", "PATTERN"))

    sub = subparsers.add_parser(
        "files-static-check",
        parents=[base_options],
        usage="req files-static-check --prj-base PRJ_BASE [--json] FILE [FILE ...]",
        help=(
            "Run static analysis on explicit files using the configured tools. "
            "Detects language from file extension; skips files with no configured "
            "tool. Requires --prj-base as the checker dispatch context."
        ),
    )
    sub.add_argument("files_static_check", nargs="+", metavar="FILE")
    sub.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        default=False,
        help="Emit structured JSON output.",
    )

    sub = subparsers.add_parser(
        "static-check",
        parents=[base_options],
        usage="req static-check --prj-base PRJ_BASE [--changed] [--since REF] [--lang LANG] [--json]",
        help=(
            "Run static analysis on source and test files selected from the "
            "configured src-dir and tests-dir directories."
        ),
    )
    sub.add_argument(
        "--changed",
        action="store_true",
        default=False,
        help="Check only files modified relative to HEAD (staged, unstaged, and untracked).",
    )
    sub.add_argument(
        "--since",
        default=None,
        metavar="REF",
        help="Check only files modified since git REF.",
    )
    sub.add_argument(
        "--lang",
        action="append",
        default=None,
        metavar="LANG",
        help="Restrict static-check to the specified language(s) (repeatable).",
    )
    sub.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        default=False,
        help="Emit structured JSON output.",
    )

    sub = subparsers.add_parser(
        "install",
        parents=[install_options],
        usage="req install",
        help=(
            "Install or update the skills of the configured providers into "
            "user-level directories and print the installation report."
        ),
    )

    sub = subparsers.add_parser(
        "uninstall",
        usage="req uninstall [--all]",
        help="Remove req-* skill artifacts of the configured providers (or all providers with --all).",
    )
    sub.add_argument(
        "--all",
        dest="uninstall_all",
        action="store_true",
        default=False,
        help="Remove req-* skill artifacts across all supported providers, including disabled ones.",
    )

    # show (SRS-416, SRS-773): --prj-base is optional context selecting the
    # project-local configuration file; it is never mandatory.
    sub = subparsers.add_parser(
        "show",
        parents=[base_options],
        usage="req show [--prj-base PRJ_BASE]",
        help=(
            "Print the active configuration, enabled providers in alphabetical "
            "order with their hardcoded skills path and installation status, "
            "and enabled static-check entries as tables; --prj-base is optional "
            "and selects the project-local .usereq.conf values."
        ),
    )

    # audit (SRS-621..SRS-628): audits the installation of every configured
    # static-check entry; --prj-base is optional context and is never mandatory.
    sub = subparsers.add_parser(
        "audit",
        parents=[base_options],
        usage="req audit",
        help=(
            "Audit the installation of every configured static-check tool and "
            "print one table with Language, Static-Check, and Installed columns; "
            "--prj-base is optional context."
        ),
    )

    # check (SRS-755..SRS-763, SRS-825): reports missing and non-conforming installed skills
    # against the packaged prompts and the running cli-usereq version; no base argument.
    sub = subparsers.add_parser(
        "check",
        usage="req check",
        help=(
            "Check the skills of the configured providers against the packaged "
            "prompts and the running cli-usereq version; prints one Skills Check "
            "table with Type, Name, CLI, Status, Installed, and Expected columns "
            "listing MISSING, VERSION MISMATCH, MISSING TEMPLATE, and CONTENT "
            "MISMATCH skills (or (none)); exits 1 when at least one anomaly is "
            "reported."
        ),
    )

    # Deterministic SRS workflow subcommands
    sub = subparsers.add_parser(
        "context",
        parents=[base_options],
        usage="req context --prj-base PRJ_BASE [--git-base GIT_BASE] [--json]",
        help=(
            "Emit resolved project context (prj_base, git_base, docs_dir, src_dirs, "
            "tests_dir, templates_dir, guidelines_dir, detected languages, docs status)."
        ),
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "init",
        parents=[base_options],
        usage="req init --prj-base PRJ_BASE [--docs-dir DIR] [--src-dir DIR ...] [--tests-dir DIR] [--force] [--json]",
        help=(
            "Bootstrap a project with a minimal .usereq.conf and REQUIREMENTS.md template."
        ),
    )
    sub.add_argument("--docs-dir", dest="init_docs_dir", default=None, help="Docs directory override.")
    sub.add_argument("--src-dir", dest="init_src_dirs", nargs="+", default=None, help="Source directories override.")
    sub.add_argument("--tests-dir", dest="init_tests_dir", default=None, help="Tests directory override.")
    sub.add_argument("--force", dest="init_force", action="store_true", default=False, help="Overwrite existing .usereq.conf and REQUIREMENTS.md.")
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "srs-lint",
        parents=[base_options],
        usage="req srs-lint --prj-base PRJ_BASE [--max-words N] [--json]",
        help=(
            "Deterministically validate REQUIREMENTS.md (IDs, RFC 2119, cross-references, word counts, empty sections)."
        ),
    )
    sub.add_argument("--max-words", type=int, default=35, help="Recommended max words per active requirement (default: 35).")
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "trace",
        parents=[base_options],
        usage="req trace --prj-base PRJ_BASE [--summary] [--include-file PATH]... [--json]",
        help=(
            "Build a bidirectional SRS traceability matrix mapping REQUIREMENTS.md IDs to @satisfies tags in src-dir, tests-dir, and explicit included files."
        ),
    )
    sub.add_argument("--summary", action="store_true", default=False, help="Print compact summary without full table.")
    sub.add_argument(
        "--include-file",
        dest="include_files",
        action="append",
        default=[],
        metavar="PATH",
        help="Repeatable project-relative supported file to include alongside src-dir and tests-dir.",
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "srs-diff",
        parents=[base_options],
        usage="req srs-diff --prj-base PRJ_BASE [--base REF] [--include-file PATH]... [--json]",
        help=(
            "Diff REQUIREMENTS.md against a git ref and list impacted source files, symbols, tests, and included files."
        ),
    )
    sub.add_argument("--base", dest="base_ref", default="HEAD", metavar="REF", help="Git ref to compare against (default: HEAD).")
    sub.add_argument(
        "--include-file",
        dest="include_files",
        action="append",
        default=[],
        metavar="PATH",
        help="Repeatable project-relative supported file to include alongside src-dir and tests-dir.",
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "impact",
        parents=[base_options],
        usage="req impact --prj-base PRJ_BASE REQ_ID [REQ_ID ...] [--include-file PATH]... [--json]",
        help=(
            "Report requirement details and all linked source/test/included-file symbols for one or more requirement IDs."
        ),
    )
    sub.add_argument("impact_ids", nargs="+", metavar="REQ_ID", help="Requirement ID(s) to analyze.")
    sub.add_argument(
        "--include-file",
        dest="include_files",
        action="append",
        default=[],
        metavar="PATH",
        help="Repeatable project-relative supported file to include alongside src-dir and tests-dir.",
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "srs-renumber",
        parents=[base_options],
        usage="req srs-renumber --prj-base PRJ_BASE [--apply] [--update-code] [--include-file PATH]... [--preserve-prefixes | --no-preserve-prefixes] [--json]",
        help=(
            "Deterministically renumber REQUIREMENTS.md IDs and internal cross-references, optionally synchronizing @satisfies tags in code/tests/included files."
        ),
    )
    sub.add_argument("--apply", action="store_true", default=False, help="Write updated REQUIREMENTS.md to disk (default: dry-run).")
    sub.add_argument("--update-code", action="store_true", default=False, help="Also update @satisfies tags in src-dir, tests-dir, and included files (requires --apply).")
    sub.add_argument(
        "--include-file",
        dest="include_files",
        action="append",
        default=[],
        metavar="PATH",
        help="Repeatable project-relative supported file to include alongside src-dir and tests-dir.",
    )
    sub.add_argument(
        "--preserve-prefixes",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Preserve per-prefix numbering sequences (default: enabled; pass --no-preserve-prefixes to unify under the dominant prefix).",
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "workflow-state",
        parents=[base_options],
        usage="req workflow-state --prj-base PRJ_BASE [--json]",
        help=(
            "Emit strictly read-only Git workflow state (branch, HEAD commit, "
            "porcelain status buckets, and deterministic working-tree content hash)."
        ),
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")

    sub = subparsers.add_parser(
        "catalog-check",
        usage="req catalog-check --source DIR [--tag TAG] [--json]",
        help=(
            "Validate a prompt and template catalog directory offline without writing "
            "to disk or requiring --prj-base."
        ),
    )
    sub.add_argument(
        "--source",
        required=True,
        metavar="DIR",
        help="Catalog root directory containing prompts/ and templates/.",
    )
    sub.add_argument(
        "--tag",
        default=None,
        metavar="TAG",
        help="Optional expected catalog version tag (e.g. v0.41.1).",
    )
    sub.add_argument("--json", dest="as_json", action="store_true", default=False, help="Emit JSON output.")
    return parser


def parse_args(argv: list[str] | None = None) -> Namespace:
    """!
    @brief Parses command-line arguments into a namespace.
        @param argv List of arguments (defaults to sys.argv).
        @return Namespace containing parsed arguments.
    @details Implements the parse_args function behavior with deterministic control flow.
    """
    return build_parser().parse_args(argv)


def load_package_version() -> str:
    """!
    @brief Reads the package version from __init__.py.
        @return Version string extracted from the package.
        @throws ReqError If version cannot be determined.
    @details Implements the load_package_version function behavior with deterministic control flow.
    """
    init_path = Path(__file__).resolve().parent / "__init__.py"
    text = init_path.read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"\s*$', text, re.MULTILINE)
    if not match:
        raise ReqError("Error: unable to determine package version", 6)
    return match.group(1)


def maybe_print_version(argv: list[str], pypi_latest: str | None = None) -> bool:
    """!
    @brief Handles --ver/--version by printing installed, PyPI latest, and GitHub latest versions in aligned columns.
        @param argv Command line arguments to check.
        @param pypi_latest {Optional[str]} PyPI latest version already fetched by the startup
        release-check; when None, a direct PyPI JSON API fetch is attempted (SRS-441, SRS-442).
    @details When `--ver`/`--version` is present, prints exactly three stdout lines in order:
    installed version, PyPI latest version, GitHub latest version. Each line renders
    `<LABEL>` left-justified in :data:`VERSION_REPORT_LABEL_WIDTH` characters followed by
    `: <version>` so the version numbers align in one column (SRS-441, SRS-518); the labels
    are `Current Installed`, `Latest @ PyPI`, and `Latest @ GitHub`; fetch failures degrade
    to the `unknown` label without raising (SRS-442).
    @return {bool} True if version output was printed, False otherwise.
    @satisfies SRS-441, SRS-442, SRS-518
    """
    if "--ver" in argv or "--version" in argv:
        installed_version = load_package_version()
        if pypi_latest is None:
            try:
                pypi_latest = fetch_pypi_latest_version(RELEASE_CHECK_TIMEOUT_SECONDS)
            except (
                urllib.error.HTTPError,
                urllib.error.URLError,
                TimeoutError,
                json.JSONDecodeError,
                ValueError,
            ):
                pypi_latest = None
        try:
            github_latest: str | None = fetch_github_latest_version(
                RELEASE_CHECK_TIMEOUT_SECONDS
            )
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            ValueError,
        ):
            github_latest = None
        pypi_value = pypi_latest if pypi_latest else UNKNOWN_VERSION_LABEL
        github_value = github_latest if github_latest else UNKNOWN_VERSION_LABEL
        print(
            f"{'Current Installed':<{VERSION_REPORT_LABEL_WIDTH}}: {installed_version}"
        )
        print(f"{'Latest @ PyPI':<{VERSION_REPORT_LABEL_WIDTH}}: {pypi_value}")
        print(f"{'Latest @ GitHub':<{VERSION_REPORT_LABEL_WIDTH}}: {github_value}")
        return True
    return False


def _resolve_github_upgrade_tag() -> str:
    """!
    @brief Resolve the raw latest GitHub release tag for `--upgrade --develop` installations.
    @details Queries `GITHUB_RELEASES_LATEST_URL` through
    `fetch_github_latest_version(raw_tag=True)` and returns the raw `tag_name` value with the
    optional `v` prefix preserved so the uv `--from` reference targets an existing git tag
    regardless of the branch holding it (SRS-451). Maps fetch exceptions and empty payloads to
    one English `ReqError` so no uv process is spawned (SRS-453). Complexity: O(1).
    Side effects: one HTTP request.
    @return {str} Raw latest release tag, e.g. `v0.0.76`.
    @throws {ReqError} Raised with exit code 1 when the GitHub query fails or returns no tag (SRS-453).
    @satisfies SRS-451, SRS-453
    """
    failure_message = (
        "Error: unable to resolve the latest GitHub release tag for "
        f"--upgrade --develop from {GITHUB_RELEASES_LATEST_URL}"
    )
    try:
        resolved_tag = fetch_github_latest_version(raw_tag=True)
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        ValueError,
    ) as exc:
        raise ReqError(f"{failure_message} ({exc})", 1) from exc
    if not resolved_tag:
        raise ReqError(failure_message, 1)
    return resolved_tag


def _installed_tool_uses_registry_source() -> bool:
    """!
    @brief Detect whether the installed `cli-usereq` uv tool requirement resolves from the PyPI index.
    @details Resolves the effective uv tool root through `uv tool dir` and reads the canonical
    `TOOL_RECEIPT_FILENAME` requirement record of `TOOL_PROGRAM_NAME`. A record declaring any
    `NON_REGISTRY_REQUIREMENT_KEYS` entry (`git`, `url`, `path`, `editable`, `rev`, `tag`,
    `branch`) reports a non-registry source: `uv tool install <name> --upgrade` then re-resolves
    that non-registry source instead of the PyPI index, so a `--develop` installation would never
    return to the production channel (SRS-440). Missing `uv`, a failing `uv tool dir`, an absent
    receipt, an unparsable receipt, and non-mapping payloads all report the registry assumption so
    the documented SRS-343 command stays byte-identical when the source cannot be proven
    non-registry. Complexity: O(1) plus one `uv tool dir` subprocess. Side effects: one read-only
    subprocess and one read-only file read.
    @return {bool} True when the installed requirement is registry-sourced or undeterminable;
    False when the receipt records a non-PyPI source.
    @note Command construction only: this helper never mutates the tool environment.
    @see run_upgrade
    @satisfies SRS-343, SRS-440
    """
    try:
        result = subprocess.run(  # nosec B603 B607
            ["uv", "tool", "dir"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return True
    if result.returncode != 0:
        return True
    receipt = (
        Path(str(result.stdout).strip()) / TOOL_PROGRAM_NAME / TOOL_RECEIPT_FILENAME
    )
    try:
        with receipt.open("rb") as handle:
            payload = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return True
    tool_section = payload.get("tool")
    if not isinstance(tool_section, dict):
        return True
    requirements = tool_section.get("requirements")
    if not isinstance(requirements, list):
        return True
    for requirement in requirements:
        if not isinstance(requirement, dict):
            continue
        if str(requirement.get("name", "")).lower() != TOOL_PROGRAM_NAME:
            continue
        if any(key in requirement for key in NON_REGISTRY_REQUIREMENT_KEYS):
            return False
    return True


def run_upgrade(use_github: bool = False, force: bool = False) -> bool:
    """!
    @brief Executes the upgrade using uv from the PyPI index or the latest GitHub release tag.
        @param use_github {bool} When True, install the latest tagged GitHub release instead of
        the PyPI index (`--upgrade --develop` or equivalent alias `--dev`, SRS-440, SRS-445).
    @param force {bool} When True, append `--force --reinstall --refresh` so uv re-downloads
        the package and fully reinstalls it (`--upgrade --force`, SRS-508, SRS-509, SRS-510).
    @details Builds the standard `uv tool install cli-usereq` command against the PyPI index
    by default (SRS-343); without `force` no forcing option (`--force`, `--reinstall`) is
    passed so the standard install/update process runs unchanged, and `--upgrade --refresh` is
    appended so uv revalidates cached index data, resolves and
    installs the latest PyPI version instead of reusing the already-installed tool version;
    without `--refresh` the resolution could be served from cached simple-index HTTP data and
    the first invocation would reinstall the stale resolved version instead of the latest
    published release (SRS-343, SRS-440). When the installed tool requirement does not resolve
    from the PyPI index (for example an installation produced by
    `--upgrade --develop`), `--upgrade` alone re-resolves that
    non-registry source and never installs the production release, so
    `_installed_tool_uses_registry_source()` decides whether the single uv option `--force`
    must be appended: forcing makes uv discard the recorded git/URL/path requirement and
    install the PyPI distribution, which restores the production channel and downgrades when
    the production version is older (SRS-440). On a registry-sourced installation the command
    keeps the SRS-343 base form `uv tool install cli-usereq` plus only the upgrade and cache
    freshness options `--upgrade --refresh`. When `force` is True the command becomes the
    forced reinstallation form `uv tool install cli-usereq --force --reinstall --refresh`
    (SRS-509). When `use_github` is True, resolves the latest GitHub release tag through
    `_resolve_github_upgrade_tag()` (SRS-451) and appends
    `--from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` regardless of the branch
    holding that tag (SRS-440, SRS-452, SRS-510); the git source spec re-resolves the
    requested tag on every invocation, so no additional upgrade option is needed. Executes
    the command only on Linux; on non-Linux platforms prints the manual command, skips uv
    execution, and returns False.
    @throws {ReqError} When the SRS-451 GitHub tag resolution fails (exit code 1, SRS-453) or
    when the uv process fails.
    @return {bool} True when Linux `uv` upgrade completed successfully; False when skipped on non-Linux.
    @note Tag resolution and the installed-source probe precede the platform gate so the
    non-Linux manual command embeds the resolved tag and the effective source switch
    (SRS-452).
    @note The `--develop`/`--dev` argv alias mapping to `use_github=True` and the `--force`
    argv token mapping to `force=True` are resolved by `main(...)` before calling this
    function.
    @satisfies SRS-343, SRS-440, SRS-445, SRS-451, SRS-452, SRS-453, SRS-508, SRS-509, SRS-510
    """
    command = [
        "uv",
        "tool",
        "install",
        TOOL_PROGRAM_NAME,
    ]
    if force:
        command += ["--force", "--reinstall", "--refresh"]
    elif not use_github:
        command += ["--upgrade", "--refresh"]
        if not _installed_tool_uses_registry_source():
            command += ["--force"]
    if use_github:
        resolved_tag = _resolve_github_upgrade_tag()
        command += ["--from", f"{GITHUB_UPGRADE_SOURCE}@{resolved_tag}"]
    detected_system = platform.system() or "Unknown"
    if detected_system != "Linux":
        print(
            "Warning: --upgrade automatic execution is supported only on Linux "
            f"(detected: {detected_system}). Run manually: {' '.join(command)}"
        )
        return False
    try:
        result = subprocess.run(command, check=False)  # nosec B603
    except FileNotFoundError as exc:
        raise ReqError("Error: 'uv' command not found in PATH", 12) from exc
    if result.returncode != 0:
        raise ReqError(
            f"Error: auto-upgrade failed (code {result.returncode})",
            result.returncode,
        )
    return True


def run_uninstall() -> None:
    """!
    @brief Executes the uninstallation using uv.
        @throws ReqError If uninstall fails.
    @details Implements the run_uninstall function behavior with deterministic control flow.
    @return {None} Function return value.
    @satisfies SRS-344, SRS-346
    """
    command = [
        "uv",
        "tool",
        "uninstall",
        TOOL_PROGRAM_NAME,
    ]
    detected_system = platform.system() or "Unknown"
    if detected_system != "Linux":
        print(
            "Warning: --uninstall automatic execution is supported only on Linux "
            f"(detected: {detected_system}). Run manually: {' '.join(command)}"
        )
        return
    try:
        result = subprocess.run(command, check=False)  # nosec B603
    except FileNotFoundError as exc:
        raise ReqError("Error: 'uv' command not found in PATH", 12) from exc
    if result.returncode != 0:
        raise ReqError(
            f"Error: uninstall failed (code {result.returncode})",
            result.returncode,
        )
    cleanup_release_check_idle_state_cache()


def normalize_release_tag(tag: str) -> str:
    """!
    @brief Normalizes the release tag by removing a 'v' prefix if present.
        @param tag The raw tag string.
        @return The normalized version string.
    @details Implements the normalize_release_tag function behavior with deterministic control flow.
    """
    value = (tag or "").strip()
    if value.lower().startswith("v") and len(value) > 1:
        value = value[1:]
    return value.strip()


def parse_version_tuple(version: str) -> tuple[int, ...] | None:
    """! @brief Converts a version into a numeric tuple for comparison.
    @param version The version string to parse.
    @return Tuple of integers or None if parsing fails.
    @details Accepts versions in 'X.Y.Z' format (ignoring any non-numeric suffixes).
    """

    cleaned = (version or "").strip()
    if not cleaned:
        return None

    parts = cleaned.split(".")
    numbers: list[int] = []
    for part in parts:
        match = re.match(r"^(\d+)", part)
        if not match:
            break
        try:
            numbers.append(int(match.group(1)))
        except ValueError:
            return None

    return tuple(numbers) if numbers else None


def is_newer_version(current: str, latest: str) -> bool:
    """!
    @brief Returns True if latest is greater than current.
        @param current The current installed version string.
        @param latest The latest available version string.
        @return True if update is available, False otherwise.
    @details Implements the is_newer_version function behavior with deterministic control flow.
    """
    current_tuple = parse_version_tuple(current)
    latest_tuple = parse_version_tuple(latest)
    if not current_tuple or not latest_tuple:
        return False

    max_len = max(len(current_tuple), len(latest_tuple))
    current_norm = current_tuple + (0,) * (max_len - len(current_tuple))
    latest_norm = latest_tuple + (0,) * (max_len - len(latest_tuple))
    return latest_norm > current_norm


def parse_github_owner_repository(remote_url: str) -> tuple[str, str] | None:
    """!
    @brief Extract GitHub owner/repository from a git remote URL.
        @param remote_url Remote URL string from `git remote -v`.
        @return Tuple `(owner, repository)` when URL targets github.com; otherwise None.
    @details Supports SSH (`git@github.com:owner/repo.git`), HTTPS (`https://github.com/owner/repo.git`), and SSH-scheme (`ssh://git@github.com/owner/repo.git`) forms. Removes optional `.git` suffix.
    """
    value = (remote_url or "").strip()
    if not value:
        return None

    patterns = (
        r"^git@github\.com:(?P<owner>[^/\s]+)/(?P<repository>[^/\s]+?)(?:\.git)?$",
        r"^https?://github\.com/(?P<owner>[^/\s]+)/(?P<repository>[^/\s]+?)(?:\.git)?/?$",
        r"^ssh://git@github\.com/(?P<owner>[^/\s]+)/(?P<repository>[^/\s]+?)(?:\.git)?/?$",
    )
    for pattern in patterns:
        match = re.match(pattern, value)
        if not match:
            continue
        owner = match.group("owner").strip()
        repository = match.group("repository").strip()
        if owner and repository:
            return owner, repository
    return None


def read_git_remote_verbose(cwd: str | None = None) -> str:
    """!
    @brief Read git remote definitions using `git remote -v`.
        @param cwd Optional working directory override for git execution context.
        @return Raw stdout output generated by `git remote -v`.
        @throws subprocess.CalledProcessError If git returns a non-zero status.
    @details Executes `git remote -v` with deterministic stderr capture and text decoding. When `cwd` is omitted, the current process working directory is used.
    """
    command_kwargs: dict[str, Any] = {
        "stderr": subprocess.PIPE,
        "text": True,
    }
    if cwd is not None:
        command_kwargs["cwd"] = cwd
    return subprocess.check_output(  # nosec B603 B607
        ["git", "remote", "-v"],
        **command_kwargs,
    )


def resolve_github_owner_repository_from_active_remotes() -> tuple[str, str]:
    """!
    @brief Resolve GitHub owner/repository from active repository remotes.
        @return Tuple `(owner, repository)` resolved from active remotes.
        @throws ValueError If no github.com remote URL can be parsed from `git remote -v`.
        @throws ReqError If git remote inspection cannot execute successfully.
    @details Reads `git remote -v`, prioritizes `origin` fetch URL, then other fetch remotes, then non-fetch entries, and returns the first parseable github.com owner/repository pair. If the first inspection fails outside the repository root context, retries once from `REPO_ROOT`.
    """
    try:
        output = read_git_remote_verbose()
    except subprocess.CalledProcessError as exc:
        try:
            current_directory = Path.cwd().resolve()
            repo_root_directory = REPO_ROOT.resolve()
        except OSError:
            current_directory = Path.cwd()
            repo_root_directory = REPO_ROOT
        if current_directory != repo_root_directory:
            try:
                output = read_git_remote_verbose(cwd=str(REPO_ROOT))
            except subprocess.CalledProcessError as repo_exc:
                raise ReqError(
                    "Error: unable to inspect git remotes for GitHub owner/repository",
                    1,
                ) from repo_exc
        else:
            raise ReqError(
                "Error: unable to inspect git remotes for GitHub owner/repository",
                1,
            ) from exc
    except FileNotFoundError as exc:
        raise ReqError(
            "Error: unable to inspect git remotes for GitHub owner/repository",
            1,
        ) from exc

    ranked_remotes: list[tuple[int, str]] = []
    fallback_remotes: list[str] = []
    for raw_line in output.splitlines():
        parts = raw_line.strip().split()
        if len(parts) < 3:
            continue
        remote_name, remote_url, remote_kind = parts[0], parts[1], parts[2]
        if remote_kind == "(fetch)":
            rank = 0 if remote_name == "origin" else 1
            ranked_remotes.append((rank, remote_url))
        else:
            fallback_remotes.append(remote_url)

    ranked_remotes.sort(key=lambda item: item[0])
    candidate_urls = [url for _, url in ranked_remotes] + fallback_remotes
    for candidate_url in candidate_urls:
        parsed = parse_github_owner_repository(candidate_url)
        if parsed:
            return parsed

    raise ValueError(
        "unable to resolve GitHub owner/repository from active git remotes"
    )


def resolve_pypi_latest_version_url() -> str:
    """!
    @brief Resolve the PyPI JSON API URL for latest-version resolution.
    @details Returns the static endpoint derived from the PyPI project `cli-usereq`.
    @return {str} Fully-qualified URL `https://pypi.org/pypi/cli-usereq/json`.
    @satisfies SRS-430
    """
    return PYPI_PROJECT_JSON_URL


def fetch_pypi_latest_version(
    timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS,
) -> str | None:
    """!
    @brief Fetch the latest published version of `cli-usereq` from the PyPI JSON API.
        @param timeout_seconds {float} Timeout for the HTTP GET request.
    @details Issues `GET https://pypi.org/pypi/cli-usereq/json` with JSON `Accept` headers,
    parses `info.version`, and normalizes the value through `normalize_release_tag`.
    Complexity: O(1). Side effects: one HTTP request.
    @return {Optional[str]} Normalized latest version string; None when `info.version` is
    absent or not a non-empty string.
    @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
    @throws {urllib.error.URLError} On network-level failures.
    @throws {TimeoutError} When the request exceeds `timeout_seconds`.
    @throws {json.JSONDecodeError} When the response body is not valid JSON.
    @satisfies SRS-430, SRS-442
    """
    request = urllib.request.Request(
        resolve_pypi_latest_version_url(),
        headers={
            "Accept": "application/json",
            "User-Agent": f"usereq/{load_package_version()}",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:  # nosec B310
        body = response.read().decode("utf-8", errors="replace")
    payload = json.loads(body)
    info = payload.get("info")
    if not isinstance(info, dict):
        return None
    version = info.get("version")
    if not isinstance(version, str) or not version.strip():
        return None
    return normalize_release_tag(version)


def fetch_github_latest_version(
    timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS,
    *,
    raw_tag: bool = False,
) -> str | None:
    """!
    @brief Fetch the latest GitHub release version from the GitHub latest-release API.
        @param timeout_seconds {float} Timeout for the HTTP GET request.
        @param raw_tag {bool} When True, return the raw `tag_name` value with its optional
        `v` prefix preserved; when False, normalize through `normalize_release_tag`.
    @details Issues `GET https://api.github.com/repos/Ogekuri/CLI-useReq/releases/latest` with
    GitHub JSON `Accept` headers and parses `tag_name`. The endpoint answers with the latest
    tagged release independently of the branch holding the tag. Normalized output feeds the
    `--ver`/`--version` display (SRS-441, SRS-442); raw output feeds the `--upgrade --develop`
    tag resolution (SRS-451). The startup release-check never calls this function (SRS-430).
    Complexity: O(1). Side effects: one HTTP request.
    @return {Optional[str]} Latest GitHub release tag: raw whitespace-stripped `tag_name` when
    `raw_tag` is True, `v`-prefix-stripped otherwise; None when `tag_name` is absent or not a
    non-empty string.
    @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
    @throws {urllib.error.URLError} On network-level failures.
    @throws {TimeoutError} When the request exceeds `timeout_seconds`.
    @throws {json.JSONDecodeError} When the response body is not valid JSON.
    @satisfies SRS-442, SRS-451
    """
    request = urllib.request.Request(
        GITHUB_RELEASES_LATEST_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"usereq/{load_package_version()}",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:  # nosec B310
        body = response.read().decode("utf-8", errors="replace")
    payload = json.loads(body)
    tag = payload.get("tag_name")
    if not isinstance(tag, str) or not tag.strip():
        return None
    return tag.strip() if raw_tag else normalize_release_tag(tag)


def format_unix_timestamp_utc(timestamp_seconds: int) -> str:
    """!
    @brief Convert a Unix timestamp into a UTC human-readable string.
        @param timestamp_seconds Unix timestamp in seconds.
        @return UTC datetime string in ISO-like `YYYY-MM-DDTHH:MM:SSZ` format.
    @details Implements deterministic UTC conversion for release-check idle-state persistence.
    """
    return datetime.fromtimestamp(
        timestamp_seconds,
        tz=UTC,
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_release_check_idle_file_path(
    program_name: str = RELEASE_CHECK_PROGRAM_NAME,
) -> Path:
    """!
    @brief Resolve idle-state file path for startup release-check throttling.
        @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
        @return Absolute path `$HOME/.cache/<program_name>/check_version_idle-time.json`.
    @details Builds the path using the effective home directory returned by `Path.home()`.
    @satisfies SRS-345
    """
    return (
        home_dir()
        / RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME
        / program_name
        / RELEASE_CHECK_IDLE_FILENAME
    )


def cleanup_release_check_idle_state_cache(
    program_name: str = RELEASE_CHECK_PROGRAM_NAME,
) -> None:
    """!
    @brief Delete release-check idle-state file and remove empty cache directory.
        @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
        @throws OSError If filesystem operations fail.
    @details Deletes `$HOME/.cache/<program_name>/check_version_idle-time.json` when present; removes `$HOME/.cache/<program_name>` only when it exists and has no remaining entries.
    @satisfies SRS-346
    """
    idle_state_file_path = get_release_check_idle_file_path(program_name=program_name)
    idle_state_cache_dir = idle_state_file_path.parent

    if idle_state_file_path.exists():
        idle_state_file_path.unlink()

    if (
        idle_state_cache_dir.exists()
        and idle_state_cache_dir.is_dir()
        and not any(idle_state_cache_dir.iterdir())
    ):
        idle_state_cache_dir.rmdir()


def read_release_check_idle_state(file_path: Path) -> dict[str, int | str] | None:
    """!
    @brief Read and validate release-check idle-state JSON.
        @param file_path Absolute idle-state JSON path under `$HOME`.
        @return Normalized idle-state dictionary or None when file does not exist.
        @throws OSError If file read fails.
        @throws json.JSONDecodeError If file content is not valid JSON.
        @throws ValueError If required keys are missing or value types are invalid.
    @details Validates required keys `last_success_timestamp`, `last_success_human_readable_timestamp`, `idle_until_timestamp`, and `idle_until_human_readable_timestamp`; timestamps are normalized to integers.
    """
    if not file_path.exists():
        return None

    payload = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("idle-state JSON root must be an object")  # noqa: TRY004

    required_keys = (
        "last_success_timestamp",
        "last_success_human_readable_timestamp",
        "idle_until_timestamp",
        "idle_until_human_readable_timestamp",
    )
    for key in required_keys:
        if key not in payload:
            raise ValueError(f"idle-state JSON missing key '{key}'")

    last_success_timestamp = payload["last_success_timestamp"]
    idle_until_timestamp = payload["idle_until_timestamp"]
    last_success_human_readable_timestamp = payload[
        "last_success_human_readable_timestamp"
    ]
    idle_until_human_readable_timestamp = payload["idle_until_human_readable_timestamp"]

    if not isinstance(last_success_timestamp, (int, float)):
        raise ValueError("idle-state key 'last_success_timestamp' must be numeric")  # noqa: TRY004
    if not isinstance(idle_until_timestamp, (int, float)):
        raise ValueError("idle-state key 'idle_until_timestamp' must be numeric")  # noqa: TRY004
    if (
        not isinstance(last_success_human_readable_timestamp, str)
        or not last_success_human_readable_timestamp.strip()
    ):
        raise ValueError(
            "idle-state key 'last_success_human_readable_timestamp' must be a non-empty string"
        )
    if (
        not isinstance(idle_until_human_readable_timestamp, str)
        or not idle_until_human_readable_timestamp.strip()
    ):
        raise ValueError(
            "idle-state key 'idle_until_human_readable_timestamp' must be a non-empty string"
        )

    return {
        "last_success_timestamp": int(last_success_timestamp),
        "last_success_human_readable_timestamp": (
            last_success_human_readable_timestamp.strip()
        ),
        "idle_until_timestamp": int(idle_until_timestamp),
        "idle_until_human_readable_timestamp": (
            idle_until_human_readable_timestamp.strip()
        ),
    }


def should_execute_release_check(
    idle_state: Mapping[str, Any] | None,
    now_timestamp: int,
) -> bool:
    """!
    @brief Decide whether startup release-check should execute in current invocation.
        @param idle_state Parsed idle-state payload or None when unavailable.
        @param now_timestamp Current Unix timestamp in seconds.
        @return True when release-check must execute; False when still in idle window.
    @details Executes release-check when state is missing and skips only while the persisted `idle_until_timestamp` is greater than the current timestamp.
    @satisfies SRS-348
    """
    if idle_state is None:
        return True

    idle_until_timestamp = idle_state.get("idle_until_timestamp")
    if not isinstance(idle_until_timestamp, (int, float)):
        return True
    return now_timestamp >= int(idle_until_timestamp)


def parse_retry_after_seconds(
    retry_after_header: str | None,
    now_timestamp: int,
) -> int | None:
    """!
    @brief Parse an HTTP `Retry-After` header value into non-negative seconds.
        @param retry_after_header Raw `Retry-After` header value.
        @param now_timestamp Current Unix timestamp in seconds.
        @return Retry delay in seconds when parsing succeeds; otherwise None.
    @details Supports integer-second values and HTTP-date values; HTTP-date values are converted to a delta from `now_timestamp`.
    """
    if retry_after_header is None:
        return None

    raw_value = retry_after_header.strip()
    if not raw_value:
        return None

    if re.fullmatch(r"[0-9]+", raw_value):
        return max(0, int(raw_value))

    try:
        parsed_datetime = parsedate_to_datetime(raw_value)
    except (TypeError, ValueError):
        return None
    if parsed_datetime is None:
        return None
    if parsed_datetime.tzinfo is None:
        parsed_datetime = parsed_datetime.replace(tzinfo=UTC)
    return max(0, int(parsed_datetime.timestamp()) - now_timestamp)


def write_release_check_idle_state_payload(
    file_path: Path,
    last_success_timestamp: int,
    idle_until_timestamp: int,
) -> None:
    """!
    @brief Persist canonical release-check idle-state payload to disk.
        @param file_path Absolute idle-state JSON path.
        @param last_success_timestamp Unix timestamp of the last successful release-check.
        @param idle_until_timestamp Unix timestamp until startup release-check remains disabled.
        @throws OSError If file write fails.
    @details Serializes both numeric and UTC human-readable timestamps for the success instant and the idle-until instant.
    """
    payload = {
        "last_success_timestamp": last_success_timestamp,
        "last_success_human_readable_timestamp": format_unix_timestamp_utc(
            last_success_timestamp
        ),
        "idle_until_timestamp": idle_until_timestamp,
        "idle_until_human_readable_timestamp": format_unix_timestamp_utc(
            idle_until_timestamp
        ),
    }
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        f"{json.dumps(payload, indent=2, sort_keys=True)}\n",
        encoding="utf-8",
    )


def write_release_check_idle_state(
    file_path: Path,
    now_timestamp: int,
    idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,
) -> None:
    """!
    @brief Persist release-check idle-state after a successful remote check.
        @param file_path Absolute idle-state JSON path.
        @param now_timestamp Successful check timestamp in seconds.
        @param idle_delay_seconds Fixed idle-delay length in seconds.
        @throws OSError If file write fails.
    @details Computes `idle_until_timestamp = now_timestamp + idle_delay_seconds` and persists canonical idle-state keys.
    @satisfies SRS-349
    """
    idle_until_timestamp = now_timestamp + int(idle_delay_seconds)
    write_release_check_idle_state_payload(
        file_path=file_path,
        last_success_timestamp=now_timestamp,
        idle_until_timestamp=idle_until_timestamp,
    )


def write_failed_release_check_idle_state(
    file_path: Path,
    now_timestamp: int,
    idle_state: Mapping[str, Any] | None,
    idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,
) -> None:
    """!
    @brief Persist idle-state after a startup release-check failure.
        @param file_path Absolute idle-state JSON path.
        @param now_timestamp Current Unix timestamp in seconds.
        @param idle_state Existing parsed idle-state payload or None.
        @param idle_delay_seconds Fixed failure idle-delay length in seconds.
        @throws OSError If file write fails.
    @details Computes `idle_until_timestamp = now + idle_delay_seconds`, rewrites the canonical idle-state payload on every failure, and preserves the previous successful timestamp when available.
    @satisfies SRS-350, SRS-351
    """
    effective_idle_delay = max(0, int(idle_delay_seconds))
    idle_until_timestamp = now_timestamp + effective_idle_delay

    last_success_timestamp = now_timestamp
    if isinstance(idle_state, Mapping):
        current_last_success = idle_state.get("last_success_timestamp")
        if isinstance(current_last_success, (int, float)):
            last_success_timestamp = int(current_last_success)

    write_release_check_idle_state_payload(
        file_path=file_path,
        last_success_timestamp=last_success_timestamp,
        idle_until_timestamp=idle_until_timestamp,
    )


def persist_failed_release_check_idle_state(
    file_path: Path,
    now_timestamp: int,
    idle_state: Mapping[str, Any] | None,
    idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,
) -> None:
    """!
    @brief Persist failure idle-state and report write failures.
        @param file_path Absolute idle-state JSON path.
        @param now_timestamp Current Unix timestamp in seconds.
        @param idle_state Existing parsed idle-state payload or None.
        @param idle_delay_seconds Fixed failure idle-delay length in seconds.
        @return {None} Function return value.
    @details Delegates failure idle-state persistence to `write_failed_release_check_idle_state(...)`; converts `OSError` into the standard bright-red stderr diagnostic without swallowing the original release-check failure.
    @satisfies SRS-350, SRS-351
    """
    try:
        write_failed_release_check_idle_state(
            file_path=file_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
            idle_delay_seconds=idle_delay_seconds,
        )
    except OSError as idle_state_error:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: idle-state write failure ({idle_state_error}){ANSI_RESET}",
            file=sys.stderr,
        )


def maybe_notify_newer_version(
    timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS,
) -> str | None:
    """!
    @brief Executes idle-gated online PyPI version check and prints bright colored status messages.
        @param timeout_seconds Time to wait for the version check response.
        @details Reads idle-state from `$HOME/.cache/usereq/check_version_idle-time.json`, skips remote requests when idle window is active unless startup context enables `FORCE_ONLINE_RELEASE_CHECK`, fetches the latest version from the PyPI JSON API (SRS-430) when due, compares versions, prints a bright-green update message only for newer versions, persists a 3600-second idle-delay after successful HTTP/JSON validation, prints bright-red diagnostics on every failure, rewrites idle-state JSON on every failure, uses an 86400-second idle-delay for `HTTPError`, `URLError`, and `TimeoutError`, and uses the default 3600-second idle-delay for other release-check failures.
    @return {Optional[str]} The fetched PyPI latest version on successful validation; None when the check is idle-gated or fails.
    @satisfies SRS-345, SRS-348, SRS-349, SRS-350, SRS-351, SRS-430
    """

    if os.environ.get("USEREQ_NO_UPDATE_CHECK", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }:
        return None

    current_version = load_package_version()
    idle_state_path = get_release_check_idle_file_path()
    now_timestamp = int(time.time())

    idle_state: Mapping[str, Any] | None = None
    try:
        idle_state = read_release_check_idle_state(idle_state_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: invalid idle-state ({exc}){ANSI_RESET}",
            file=sys.stderr,
        )
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
        )
    if not FORCE_ONLINE_RELEASE_CHECK and not should_execute_release_check(
        idle_state,
        now_timestamp,
    ):
        return None

    try:
        latest_version = fetch_pypi_latest_version(timeout_seconds)
    except urllib.error.HTTPError as exc:
        error_details = f"HTTP {exc.code}"
        raw_error_payload = exc.read().decode("utf-8", errors="replace")
        payload: Any = None
        try:
            payload = json.loads(raw_error_payload) if raw_error_payload else None
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            message = payload.get("message")
            if isinstance(message, str) and message.strip():
                error_details = f"{error_details}: {message.strip()}"
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
            idle_delay_seconds=RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS,
        )
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: {error_details}{ANSI_RESET}",
            file=sys.stderr,
        )
        return None
    except urllib.error.URLError as exc:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: network failure ({exc.reason}){ANSI_RESET}",
            file=sys.stderr,
        )
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
            idle_delay_seconds=RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS,
        )
        return None
    except TimeoutError:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: timeout exceeded{ANSI_RESET}",
            file=sys.stderr,
        )
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
            idle_delay_seconds=RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS,
        )
        return None
    except (json.JSONDecodeError, ValueError) as exc:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: invalid release payload ({exc}){ANSI_RESET}",
            file=sys.stderr,
        )
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
        )
        return None

    if latest_version is None:
        print(
            (
                f"{ANSI_BRIGHT_RED}Release-check error: invalid response payload "
                "(missing 'info.version')."
                f"{ANSI_RESET}"
            ),
            file=sys.stderr,
        )
        persist_failed_release_check_idle_state(
            file_path=idle_state_path,
            now_timestamp=now_timestamp,
            idle_state=idle_state,
        )
        return None

    if is_newer_version(current_version, latest_version):
        print(
            (
                f"{ANSI_BRIGHT_GREEN}New version available: "
                f"installed {current_version}, latest {latest_version}."
                f"{ANSI_RESET}"
            ),
            file=sys.stderr,
        )
    try:
        write_release_check_idle_state(idle_state_path, now_timestamp)
    except OSError as exc:
        print(
            f"{ANSI_BRIGHT_RED}Release-check error: idle-state write failure ({exc}){ANSI_RESET}",
            file=sys.stderr,
        )
    return latest_version


def ensure_doc_directory(
    path: str, project_base: Path, *, create_missing: bool = False
) -> None:
    """!
    @brief Resolve and validate docs directory path under project base.
    @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting
      absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates
      directory shape. When `create_missing` is true, creates missing directory and all
      missing parent directories.
    @param path {str} Candidate docs directory path.
    @param project_base {Path} Absolute project base path.
    @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
    @return {None} Function return value.
    @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
    @satisfies SRS-359, SRS-392
    """
    try:
        doc_path = resolve_contained_path(
            project_base,
            path,
            label="--docs-dir",
            allow_project_root=True,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 5) from exc
    if doc_path.exists() and not doc_path.is_dir():
        raise ReqError("Error: --docs-dir must specify a directory, not a file", 5)
    if not doc_path.exists():
        if create_missing:
            doc_path.mkdir(parents=True, exist_ok=True)
        else:
            raise ReqError(
                f"Error: the --docs-dir directory '{path}' does not exist under {project_base}",
                5,
            )


def ensure_test_directory(
    path: str, project_base: Path, *, create_missing: bool = False
) -> None:
    """!
    @brief Resolve and validate tests directory path under project base.
    @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting
      absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates
      directory shape. When `create_missing` is true, creates missing directory and all
      missing parent directories.
    @param path {str} Candidate tests directory path.
    @param project_base {Path} Absolute project base path.
    @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
    @return {None} Function return value.
    @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
    @satisfies SRS-361, SRS-392
    """
    try:
        test_path = resolve_contained_path(
            project_base,
            path,
            label="--tests-dir",
            allow_project_root=True,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 5) from exc
    if test_path.exists() and not test_path.is_dir():
        raise ReqError("Error: --tests-dir must specify a directory, not a file", 5)
    if not test_path.exists():
        if create_missing:
            test_path.mkdir(parents=True, exist_ok=True)
        else:
            raise ReqError(
                f"Error: the --tests-dir directory '{path}' does not exist under {project_base}",
                5,
            )


def ensure_src_directory(
    path: str, project_base: Path, *, create_missing: bool = False
) -> None:
    """!
    @brief Resolve and validate source directory path under project base.
    @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting
      absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates
      directory shape. When `create_missing` is true, creates missing directory and all
      missing parent directories.
    @param path {str} Candidate source directory path.
    @param project_base {Path} Absolute project base path.
    @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
    @return {None} Function return value.
    @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
    @satisfies SRS-362, SRS-392
    """
    try:
        src_path = resolve_contained_path(
            project_base,
            path,
            label="--src-dir",
            allow_project_root=True,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 5) from exc
    if src_path.exists() and not src_path.is_dir():
        raise ReqError("Error: --src-dir must specify a directory, not a file", 5)
    if not src_path.exists():
        if create_missing:
            src_path.mkdir(parents=True, exist_ok=True)
        else:
            raise ReqError(
                f"Error: the --src-dir directory '{path}' does not exist under {project_base}",
                5,
            )


def make_relative_if_contains_project(path_value: str, project_base: Path) -> str:
    """! @brief Normalizes the path relative to the project root when safely contained.
    @param path_value The input path string.
    @param project_base The base path of the project.
    @return The normalized relative path string when strictly contained under project_base;
      otherwise returns the original uncontained path string so containment checks reject it.
    @details Uses `Path.relative_to` against the resolved `project_base` without unsafe string
      prefix trimming, preventing sibling-prefix escapes (SRS-392).
    @satisfies SRS-392
    """
    if not path_value:
        return ""
    resolved_base = project_base.resolve(strict=False)
    candidate = Path(path_value)
    if candidate.is_absolute():
        resolved_candidate = candidate.resolve(strict=False)
        try:
            return resolved_candidate.relative_to(resolved_base).as_posix()
        except ValueError:
            return str(candidate)
    if ".." in candidate.parts:
        return path_value
    parts = candidate.parts
    if parts and parts[0] == resolved_base.name and len(parts) > 1:
        candidate = Path(*parts[1:])
    elif resolved_base.name in parts:
        project_name_index = max(
            idx for idx, part in enumerate(parts) if part == resolved_base.name
        )
        if project_name_index + 1 < len(parts):
            suffix_candidate = Path(*parts[project_name_index + 1 :])
            suffix_resolved = (resolved_base / suffix_candidate).resolve(strict=False)
            if suffix_resolved.is_relative_to(resolved_base) and suffix_resolved.exists():
                candidate = suffix_candidate
    resolved = (resolved_base / candidate).resolve(strict=False)
    try:
        return resolved.relative_to(resolved_base).as_posix()
    except ValueError:
        return path_value


def resolve_absolute(normalized: str, project_base: Path) -> Path | None:
    """!
    @brief Resolves the absolute path starting from a normalized value.
        @param normalized The normalized relative path string.
        @param project_base The project root path.
        @return Absolute Path object or None if normalized is empty.
    @details Implements the resolve_absolute function behavior with deterministic control flow.
    """
    if not normalized:
        return None
    candidate = Path(normalized)
    if candidate.is_absolute():
        return candidate
    return (project_base / candidate).resolve(strict=False)


def resolve_git_root(target_path: Path) -> Path:
    """!
    @brief Resolve the git repository root for a given path.
    @param target_path Absolute path that must be inside a git repository.
    @return Absolute path to the git repository root.
    @throws ReqError If the path is not inside a git repository.
    @satisfies SRS-391, SRS-397
    """
    try:
        result = subprocess.run(  # nosec B603 B607
            ["git", "rev-parse", "--show-toplevel"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(target_path),
            timeout=10,
        )
        if result.returncode != 0:
            raise ReqError(
                f"Error: '{target_path}' is not inside a git repository.",
                3,
            )
        return Path(result.stdout.strip()).resolve()
    except FileNotFoundError:
        raise ReqError("Error: git is not available on PATH.", 3)
    except subprocess.TimeoutExpired:
        raise ReqError("Error: git command timed out.", 3)


def sanitize_branch_name(branch: str) -> str:
    """!
    @brief Replace characters incompatible with Linux or Windows paths in a branch name.
    @param branch Raw git branch name.
    @return Sanitized string with incompatible characters replaced by `-`.
    @satisfies SRS-319
    """
    return re.sub(r'[<>:"/\\|?*\x00-\x1f\s~^{}\[\]]', "-", branch)


def validate_wt_name(wt_name: str) -> bool:
    """!
    @brief Validate that a worktree/branch name is safe for paths and Git refs.
    @details Rejects empty strings, `.`, `..`, leading `-` (option injection), internal `..`
      (path/refspec traversal), trailing `.` (Windows/ref hazard), and characters matched by
      `INVALID_WT_NAME_RE`. Complexity: O(N). Side effects: none.
    @param wt_name {str} Candidate worktree/branch name.
    @return {bool} True if valid, False otherwise.
    @satisfies SRS-321, SRS-326
    """
    if (
        not wt_name
        or wt_name in (".", "..")
        or wt_name.startswith("-")
        or ".." in wt_name
        or wt_name.endswith(".")
    ):
        return False
    return INVALID_WT_NAME_RE.search(wt_name) is None


def _project_payload_missing_defaults(raw: Mapping[str, Any]) -> bool:
    """!
    @brief Detect whether a project-local raw payload omits any canonical hardcoded default.
    @details Checks `PROJECT_CONFIG_KEYS` (`docs-dir`, `tests-dir`, `src-dir`, `static-check`)
      and verifies that every canonical language in `DEFAULT_STATIC_CHECK` exists inside
      `"static-check"` as a mapping with both `"enabled"` and `"checkers"` (SRS-771, SRS-791,
      SRS-798, SRS-799). Complexity: O(L) over 20 canonical languages. Side effects: none.
    @param raw {Mapping[str, Any]} Raw JSON object read from `<prj-base>/.usereq.conf`.
    @return {bool} True when at least one canonical project parameter or language field is absent.
    @satisfies SRS-771, SRS-791, SRS-798, SRS-799
    """
    for key in PROJECT_CONFIG_KEYS:
        if key not in raw:
            return True
    sc_raw = raw.get("static-check")
    if not isinstance(sc_raw, Mapping):
        return True
    for lang in DEFAULT_STATIC_CHECK:
        if lang not in sc_raw:
            return True
        lang_obj = sc_raw[lang]
        if (
            not isinstance(lang_obj, Mapping)
            or "enabled" not in lang_obj
            or "checkers" not in lang_obj
        ):
            return True
    return False


def _merge_project_static_check(
    raw_sc: Mapping[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    """!
    @brief Merge validated stored `"static-check"` language entries onto packaged defaults.
    @details Seeds from `default_static_check_map()` (all 20 canonical languages, SRS-424)
      and overlays each stored language object in `raw_sc`: omitted `"checkers"` inherits the
      language's packaged default and omitted `"enabled"` derives `"enable"` when non-empty
      else `"disable"` (SRS-791). Complexity: O(L + E). Side effects: none.
    @param raw_sc {Optional[Mapping[str, Any]]} Validated stored `"static-check"` mapping or None.
    @return {dict[str, dict[str, Any]]} Complete per-language static-check mapping.
    @satisfies SRS-424, SRS-781, SRS-791
    """
    merged = default_static_check_map()
    if raw_sc is None:
        return merged
    for lang, value in raw_sc.items():
        default_checkers = copy.deepcopy(merged.get(lang, {}).get("checkers", []))
        checkers = (
            copy.deepcopy(value["checkers"])
            if "checkers" in value
            else default_checkers
        )
        enabled = value.get("enabled", "enable" if checkers else "disable")
        merged[lang] = {"enabled": enabled, "checkers": checkers}
    return merged


def _sync_project_payload(
    project_base: Path,
    *,
    raw: dict[str, Any] | None = None,
    persist: bool = False,
) -> dict[str, Any]:
    """!
    @brief Resolve `<prj-base>/.usereq.conf` with missing defaults strictly in memory by default.
    @details Validates existing JSON/object structure via `_read_project_payload` (exit 11 on
      malformed JSON or non-object root, SRS-790, SRS-799) and validates any stored
      `"static-check"` section via `validate_static_check_config` (exit 1 on SRS-781/SRS-782
      violations) BEFORE resolving or writing so invalid files are never mutated (SRS-799).
      Resolves missing canonical defaults strictly in memory while preserving pre-existing
      values and unknown top-level keys (SRS-771, SRS-789, SRS-798). Only when `persist` is
      explicitly True and the file is absent or missing canonical defaults does it write
      atomically with trailing `\n` (SRS-387, SRS-531, SRS-787).
      Complexity: O(K + L + E). Side effects: none when `persist` is False; at most one
      atomic write when `persist` is True.
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @param raw {Optional[dict[str, Any]]} Pre-read raw payload when already loaded by caller.
    @param persist {bool} When True, persist missing defaults back to disk (default False).
    @return {dict[str, Any]} Complete project payload including all canonical keys.
    @throws {ReqError} Exit 11 on invalid JSON/non-object/write error; exit 1 on
      `static-check` schema error.
    @satisfies SRS-310, SRS-387, SRS-531, SRS-768, SRS-771, SRS-781, SRS-782, SRS-787, SRS-789, SRS-790, SRS-791, SRS-798, SRS-799
    """
    from .static_check import validate_static_check_config

    config_path = get_project_config_path(project_base)
    exists = config_path.is_file()
    stored = _read_project_payload(project_base) if raw is None else raw
    if "static-check" in stored:
        validate_static_check_config(stored["static-check"])
    if exists and not _project_payload_missing_defaults(stored):
        return stored
    completed: dict[str, Any] = {
        "docs-dir": (
            copy.deepcopy(stored["docs-dir"])
            if "docs-dir" in stored
            else DEFAULT_DOCS_DIR
        ),
        "tests-dir": (
            copy.deepcopy(stored["tests-dir"])
            if "tests-dir" in stored
            else DEFAULT_TESTS_DIR
        ),
        "src-dir": (
            copy.deepcopy(stored["src-dir"])
            if "src-dir" in stored
            else list(DEFAULT_SRC_DIRS)
        ),
        "static-check": _merge_project_static_check(stored.get("static-check")),
    }
    for key, value in stored.items():
        if key not in CONFIG_KEYS:
            completed[key] = copy.deepcopy(value)
    if persist:
        try:
            config_cli.write_config(
                config_path, completed, PROJECT_CONFIG_KEYS, preserve_unknown=True
            )
        except config_cli.ConfigError as exc:
            raise ReqError(exc.message, 11) from exc
    return completed


def load_full_config(project_base: Path) -> dict:
    """!
    @brief Load ALL parameters from `<prj-base>/.usereq.conf` strictly read-only in memory.
    @details Reads `<project_base>/.usereq.conf`, validates JSON/object structure and any
      stored `static-check` section, resolves missing hardcoded project defaults in memory
      without creating or rewriting `<prj-base>/.usereq.conf` (SRS-771, SRS-798, SRS-799),
      and returns the full dictionary including unknown keys (SRS-310, SRS-789).
      Complexity: O(K + L + E). Side effects: none (read-only).
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @return {dict} Full dictionary of resolved project parameters and unknown keys.
    @throws {ReqError} Exit 11 on invalid JSON/non-object; exit 1 on `static-check` schema error.
    @satisfies SRS-310, SRS-768, SRS-771, SRS-789, SRS-798, SRS-799
    """
    return _sync_project_payload(project_base, persist=False)


def save_config(
    project_base: Path,
    doc_dir_value: str,
    test_dir_value: str,
    src_dir_values: list[str],
    static_check_config: dict | None = None,
    providers: list[str] | None = None,
) -> None:
    """!
    @brief Persist directory and static-check parameters in the project-local configuration file.
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @param doc_dir_value Project-relative docs directory value.
    @param test_dir_value Project-relative tests directory value.
    @param src_dir_values Ordered project-relative source directory values.
    @param static_check_config Optional dict of static-check config to persist under key
      `"static-check"`; preserved unchanged when falsy (or filled from packaged defaults when absent).
    @param providers Optional list of provider names to persist under the `"providers"`
      key of the user-global file (SRS-279).
    @details Read-modify-write of `<prj-base>/.usereq.conf`: replaces `docs-dir`, `tests-dir`,
      `src-dir`, and `static-check` (when supplied), preserves every other stored
      project-scoped key and unknown key, and persists all canonical project defaults
      including all 20 `static-check` languages without omitting default-equal values
      (SRS-768, SRS-769, SRS-770, SRS-798). `providers` (when truthy) is written to
      `~/.config/cli-usereq/config.json`. `--prj-base` and `--git-base` are never written
      (SRS-394). Complexity: O(K + L + E). Side effects: atomic configuration file write(s).
    @return {None} Function return value.
    @throws ReqError If a configuration file holds invalid JSON or the atomic write fails.
    @satisfies SRS-279, SRS-288, SRS-394, SRS-768, SRS-769, SRS-770, SRS-798
    """
    payload = _read_project_payload(project_base)
    payload["docs-dir"] = doc_dir_value
    payload["tests-dir"] = test_dir_value
    payload["src-dir"] = list(src_dir_values)
    if static_check_config:
        payload["static-check"] = static_check_config
    _write_project_payload(project_base, payload)
    if providers:
        global_payload = _read_config_payload()
        global_payload["providers"] = providers
        _write_config_payload(global_payload)


def update_directory_config(
    project_base: Path,
    docs_dir_value: str | None = None,
    tests_dir_value: str | None = None,
    src_dir_values: list[str] | None = None,
) -> None:
    """!
    @brief Persist one or more directory configuration keys while preserving unrelated keys.
    @details Loads the existing raw payload of `<prj-base>/.usereq.conf` when present,
      replaces only the supplied directory keys, fills missing canonical project defaults,
      and atomically writes the complete project configuration without omitting default-equal
      values (SRS-394, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-798).
      Complexity: O(K + L + E). Side effects: atomic project-local file write.
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @param docs_dir_value Project-relative docs directory value, or None to keep current.
    @param tests_dir_value Project-relative tests directory value, or None to keep current.
    @param src_dir_values Ordered project-relative source directory values, or None to keep current.
    @return {None} Function return value.
    @throws ReqError If the project-local configuration file holds invalid JSON or the atomic
      write fails.
    @satisfies SRS-394, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-798
    """
    payload = _read_project_payload(project_base)
    if docs_dir_value is not None:
        payload["docs-dir"] = docs_dir_value
    if tests_dir_value is not None:
        payload["tests-dir"] = tests_dir_value
    if src_dir_values is not None:
        payload["src-dir"] = list(src_dir_values)
    _write_project_payload(project_base, payload)


def load_config(project_base: Path | None) -> dict[str, str | list[str]]:
    """!
    @brief Load directory parameters from `<prj-base>/.usereq.conf` strictly read-only in memory.
    @details Reads `<prj-base>/.usereq.conf`; when `project_base` is None or the file/keys
      are absent, resolves missing keys strictly in memory to defaults (`usereq/docs`,
      `tests`, `src`) without creating or mutating `<prj-base>/.usereq.conf` (SRS-359,
      SRS-361, SRS-362, SRS-771, SRS-798, SRS-799). Rejects invalid JSON, non-object root
      payloads, or invalid directory values with `ReqError` exit 11 without mutating disk.
      Present values are normalized via `normalize_relative_dir` (SRS-788). Project-scoped
      keys are never read from the user-global file (SRS-388) and `--prj-base`/`--git-base`
      are never read from any file (SRS-394). Complexity: O(K + L + E + s). Side effects:
      none (read-only).
    @param project_base {Optional[Path]} Absolute project base resolved from `--prj-base`, or
      None when the caller carries no project context.
    @return {dict[str, str | list[str]]} Normalized `docs-dir`, `tests-dir`, and `src-dir`.
    @throws {ReqError} Exit 11 if the project-local file or any directory value is invalid.
    @satisfies SRS-359, SRS-361, SRS-362, SRS-388, SRS-394, SRS-771, SRS-788, SRS-798, SRS-799
    """
    payload: dict[str, Any] = (
        _read_project_payload(project_base) if project_base is not None else {}
    )
    doc_dir_raw = payload.get("docs-dir", DEFAULT_DOCS_DIR)
    test_dir_raw = payload.get("tests-dir", DEFAULT_TESTS_DIR)
    src_dir_raw = payload.get("src-dir", list(DEFAULT_SRC_DIRS))
    if not isinstance(doc_dir_raw, str) or not normalize_relative_dir(doc_dir_raw):
        raise ReqError(
            "Error: missing or invalid 'docs-dir' field in the project configuration file",
            11,
        )
    if not isinstance(test_dir_raw, str) or not normalize_relative_dir(test_dir_raw):
        raise ReqError(
            "Error: missing or invalid 'tests-dir' field in the project configuration file",
            11,
        )
    if (
        not isinstance(src_dir_raw, list)
        or not src_dir_raw
        or not all(
            isinstance(item, str) and normalize_relative_dir(item)
            for item in src_dir_raw
        )
    ):
        raise ReqError(
            "Error: missing or invalid 'src-dir' field in the project configuration file",
            11,
        )
    if project_base is not None:
        try:
            resolve_contained_path(
                project_base,
                doc_dir_raw,
                label="docs-dir",
                allow_project_root=True,
                reject_target_symlink=False,
            )
            resolve_contained_path(
                project_base,
                test_dir_raw,
                label="tests-dir",
                allow_project_root=True,
                reject_target_symlink=False,
            )
            for item in src_dir_raw:
                resolve_contained_path(
                    project_base,
                    item,
                    label="src-dir",
                    allow_project_root=True,
                    reject_target_symlink=False,
                )
        except ProjectScanError as exc:
            raise ReqError(
                f"Error: invalid directory in the project configuration file: {exc}",
                11,
            ) from exc
        _sync_project_payload(project_base, raw=payload, persist=False)
    return {
        "docs-dir": normalize_relative_dir(doc_dir_raw),
        "tests-dir": normalize_relative_dir(test_dir_raw),
        "src-dir": [normalize_relative_dir(item) for item in src_dir_raw],
    }


def load_static_check_from_config(
    project_base: Path | None = None,
    *,
    persist_missing: bool = False,
) -> dict:
    """!
    @brief Load the effective `"static-check"` overlay merged over packaged defaults in memory.
    @details Reads `<prj-base>/.usereq.conf` through `_read_project_payload` so malformed
      JSON or non-object files raise `ReqError` with exit code 11 without mutation (SRS-790,
      SRS-799). Seeds from `default_static_check_map()` (all 20 packaged defaults, SRS-424)
      and overlays each stored per-language entry validated through
      `validate_static_check_config` (SRS-781, SRS-782): an omitted `"checkers"` inherits
      the language's packaged default and an omitted `"enabled"` derives `"enable"` if
      non-empty else `"disable"` (SRS-791). Strictly read-only by default (`persist_missing=False`,
      SRS-771, SRS-798, SRS-799); never creates or rewrites `<prj-base>/.usereq.conf` unless
      a caller explicitly passes `persist_missing=True`. The user-global file is never
      consulted (SRS-388). Complexity: O(L + E). Side effects: none by default.
    @param project_base {Optional[Path]} Absolute project base resolved from `--prj-base`, or
      None when no project context exists (`audit` without `--prj-base`).
    @param persist_missing {bool} When True and `project_base` is provided, explicitly persist
      missing project defaults back to `<prj-base>/.usereq.conf` (default False).
    @return {dict} Effective mapping of canonical language name to
      `{"enabled": "enable"|"disable", "checkers": list[dict]}`.
    @throws {ReqError} Exit 11 on invalid JSON/non-object file (SRS-790); exit 1 on
      SRS-781/SRS-782 schema violations.
    @satisfies SRS-388, SRS-424, SRS-771, SRS-781, SRS-782, SRS-790, SRS-791, SRS-798, SRS-799
    """
    from .static_check import validate_static_check_config

    if project_base is None:
        return default_static_check_map()
    payload = _read_project_payload(project_base)
    if "static-check" in payload:
        validate_static_check_config(payload["static-check"])
    if persist_missing:
        completed = _sync_project_payload(project_base, raw=payload, persist=True)
        return copy.deepcopy(completed["static-check"])
    return _merge_project_static_check(payload.get("static-check"))


def _static_check_entry_identity(
    canonical_lang: str, entry: Mapping[str, Any]
) -> tuple[str, str, str | None, tuple[str, ...]]:
    """!
    @brief Build the canonical identity tuple for one static-check entry.
    @param canonical_lang Canonical language key that owns the entry.
    @param entry Static-check entry mapping loaded from config or parsed from CLI.
    @return Tuple ``(canonical_lang, module, cmd, params_tuple)``.
    @details Identity is defined strictly by language, module, cmd, and params.
      Unknown/additional keys in ``entry`` are ignored; ``params`` is normalized
      to a tuple preserving order, and non-list params are treated as empty.
    @satisfies SRS-301
    """
    module_raw = entry.get("module")
    cmd_raw = entry.get("cmd")
    params_raw = entry.get("params")
    module = module_raw if isinstance(module_raw, str) else ""
    cmd = cmd_raw if isinstance(cmd_raw, str) else None
    params: tuple[str, ...] = ()
    if isinstance(params_raw, list):
        params = tuple(item for item in params_raw if isinstance(item, str))
    return (canonical_lang, module, cmd, params)


def load_persisted_providers() -> list[str]:
    """!
    @brief Load persisted provider names from `~/.config/cli-usereq/config.json` strictly read-only.
    @return {list[str]} List of valid provider names; empty list if file or key is missing,
      config is unreadable/invalid, or no persisted entry is a valid provider name.
    @details Reads the ``"providers"`` key from `~/.config/cli-usereq/config.json` strictly
      in memory without ever creating or rewriting the global configuration file (SRS-064,
      SRS-279, SRS-529, SRS-798, SRS-799). Foreign entries (non-string values or unknown
      provider names) are dropped with one English stderr warning each; returns `[]` on any
      read or parse error rather than raising. Complexity: O(P) over P stored provider tokens.
      Side effects: none (read-only; optional stderr warnings for invalid entries).
    @see SRS-279, SRS-064, SRS-416, SRS-419
    @satisfies SRS-064, SRS-279, SRS-529, SRS-798, SRS-799
    """
    config_path = get_global_config_path()
    if not config_path.is_file():
        return []
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        return []
    if not isinstance(payload, dict):
        return []
    if "providers" not in payload:
        return []
    providers = payload["providers"]
    if not isinstance(providers, list):
        return []
    valid_providers: list[str] = []
    for entry in providers:
        if not isinstance(entry, str):
            continue
        normalized = entry.strip().lower()
        if normalized in VALID_PROVIDERS:
            valid_providers.append(normalized)
        else:
            print(
                f"Warning: ignoring invalid persisted provider entry '{entry}'.",
                file=sys.stderr,
            )
    return valid_providers


def _read_config_payload() -> dict:
    """!
    @brief Read the raw user-global configuration payload without key filtering.
    @return {dict} Raw JSON dictionary; empty dict when the file is absent.
    @throws {ReqError} Raised when the file exists but holds invalid JSON or a non-object
      root payload (exit code 11, SRS-799).
    @details Single read path for global-scoped configuration commands performing
      read-modify-write updates (SRS-279, SRS-288, SRS-387, SRS-413, SRS-420, SRS-799).
      Only `providers` and `auto-install` are global-scoped (SRS-774).
    @satisfies SRS-288, SRS-387, SRS-799
    """
    config_path = get_global_config_path()
    if not config_path.is_file():
        return {}
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ReqError(
            f"Error: global configuration file {config_path} is not valid", 11
        ) from exc
    if not isinstance(payload, dict):
        raise ReqError(
            f"Error: global configuration file {config_path} must contain a JSON object",
            11,
        )
    return payload


def _write_config_payload(payload: dict) -> None:
    """!
    @brief Write the user-global configuration payload filtered to global-scoped keys.
    @details Creates missing parent directories on first write (SRS-387), always persists
      all canonical global keys (`providers` defaulting to `[]` and `auto-install` defaulting
      to `DEFAULT_AUTO_INSTALL` when absent), writes atomically with trailing `\n` via
      `config_cli.write_config` (SRS-531, SRS-787), never writes `--prj-base`/`--git-base`
      (SRS-394), and drops every project-scoped key (SRS-288, SRS-769, SRS-798). Complexity:
      O(P) over P providers. Side effects: atomic user-global config file write.
    @param payload {dict} Full payload; only `GLOBAL_CONFIG_KEYS` entries are written.
    @return {None} Function return value.
    @throws {ReqError} Exit 11 if the atomic write fails.
    @satisfies SRS-288, SRS-387, SRS-394, SRS-420, SRS-531, SRS-769, SRS-787, SRS-798
    """
    config_path = get_global_config_path()
    filtered = {
        "providers": payload.get("providers", []),
        AUTO_INSTALL_CONFIG_KEY: payload.get(
            AUTO_INSTALL_CONFIG_KEY, DEFAULT_AUTO_INSTALL
        ),
    }
    try:
        config_cli.write_config(config_path, filtered, GLOBAL_CONFIG_KEYS)
    except config_cli.ConfigError as exc:
        raise ReqError(exc.message, 11) from exc


def _read_project_payload(project_base: Path) -> dict:
    """!
    @brief Read the raw project-local configuration payload without key filtering.
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @return {dict} Raw JSON dictionary stored in `<project_base>/.usereq.conf`; empty dict
      when the file is absent (SRS-771).
    @throws {ReqError} Raised when the file holds invalid JSON or is not a JSON object
      (exit code 11).
    @details Single read path for project-scoped configuration commands performing
    read-modify-write updates (SRS-310, SRS-398, SRS-399, SRS-400, SRS-401, SRS-414).
    @satisfies SRS-310, SRS-768, SRS-771
    """
    try:
        config_path = resolve_contained_path(
            project_base,
            PROJECT_CONFIG_FILENAME,
            label=PROJECT_CONFIG_FILENAME,
            allow_project_root=False,
            reject_target_symlink=False,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 11) from exc
    if not config_path.is_file():
        return {}
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ReqError(
            f"Error: project configuration file {config_path} is not valid", 11
        ) from exc
    if not isinstance(payload, dict):
        raise ReqError(
            f"Error: project configuration file {config_path} must contain a JSON object",
            11,
        )
    return payload


def _write_project_payload(project_base: Path, payload: dict) -> None:
    """!
    @brief Write the complete project-local configuration payload with all canonical defaults.
    @param project_base {Path} Absolute project base resolved from `--prj-base`.
    @param payload {dict} Resulting payload; all `PROJECT_CONFIG_KEYS` entries (including
      default-equal values and all 20 `static-check` languages) plus preserved unknown keys
      are persisted.
    @return {None} Function return value.
    @throws {ReqError} Raised when the existing file is unreadable, a symlink, or the atomic write fails
      (exit code 11); the original file is preserved.
    @details Delegates to `config_cli.write_project_config`: persists all canonical project
      defaults without omitting default-equal values or deleting the file (SRS-768, SRS-770,
      SRS-798), preserves unknown keys (SRS-789), and never persists `--prj-base`/`--git-base`
      (SRS-394). Rejects symlink targets via `resolve_contained_path` (SRS-392).
    @satisfies SRS-392, SRS-394, SRS-768, SRS-769, SRS-770, SRS-789, SRS-798
    """
    try:
        config_path = resolve_contained_path(
            project_base,
            PROJECT_CONFIG_FILENAME,
            label=PROJECT_CONFIG_FILENAME,
            allow_project_root=False,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 11) from exc
    try:
        config_cli.write_project_config(config_path, payload)
    except config_cli.ConfigError as exc:
        raise ReqError(exc.message, 11) from exc


def load_auto_install_enabled() -> bool:
    """!
    @brief Resolve the persisted auto-install flag strictly read-only with enabled default.
    @return {bool} True unless the configuration stores exactly `false`.
    @details `auto-install` defaults to enabled; absent, unreadable, or invalid configuration
      falls back to the in-memory default without ever creating or mutating
      `~/.config/cli-usereq/config.json` (SRS-420, SRS-421, SRS-529, SRS-798, SRS-799).
      Complexity: O(1). Side effects: none (read-only).
    @satisfies SRS-420, SRS-421, SRS-529, SRS-798, SRS-799
    """
    config_path = get_global_config_path()
    if not config_path.is_file():
        return DEFAULT_AUTO_INSTALL
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        return DEFAULT_AUTO_INSTALL
    if not isinstance(payload, dict):
        return DEFAULT_AUTO_INSTALL
    return payload.get(AUTO_INSTALL_CONFIG_KEY, DEFAULT_AUTO_INSTALL) is not False


def apply_enabled_providers(names: list[str]) -> None:
    """!
    @brief Persist ``--enable PROVIDER`` names replacing the named providers' entries.
    @param names {list[str]} Raw provider name tokens in CLI order.
    @return {None} Function return value.
    @details Validates every token through `validate_provider_name` (SRS-275, SRS-278),
    removes all previously persisted entries of the named providers, appends the new
    names deduplicated in CLI order, and preserves every other provider (SRS-279).
    No artifact is installed (SRS-276).
    @throws {ReqError} Raised on invalid provider tokens with exit code 1 (SRS-278).
    @satisfies SRS-275, SRS-276, SRS-278, SRS-279
    """
    validated: list[str] = []
    for raw_name in names:
        provider_name = validate_provider_name(raw_name)
        if provider_name not in validated:
            validated.append(provider_name)
    payload = _read_config_payload()
    persisted = payload.get("providers", [])
    persisted_names = (
        persisted
        if isinstance(persisted, list) and all(isinstance(p, str) for p in persisted)
        else []
    )
    named = set(validated)
    kept = [provider for provider in persisted_names if provider not in named]
    payload["providers"] = kept + validated
    _write_config_payload(payload)


def apply_disabled_providers(names: list[str]) -> None:
    """!
    @brief Remove the named providers from the persisted `"providers"` array.
    @param names {list[str]} Provider names supplied via `--disable`.
    @return {None} Function return value.
    @details Removes every persisted entry of each named provider; absent entries leave
      the stored list unchanged; when emptied, persists `"providers": []` rather than
      removing the key (SRS-413, SRS-798). Complexity: O(P). Side effects: atomic user-global
      config write.
    @throws {ReqError} Raised on unknown provider tokens with exit code 1 (SRS-422).
    @satisfies SRS-413, SRS-422, SRS-798
    """
    for raw_name in names:
        validate_provider_name(raw_name)
    payload = _read_config_payload()
    persisted = payload.get("providers", [])
    persisted_names = (
        persisted
        if isinstance(persisted, list) and all(isinstance(p, str) for p in persisted)
        else []
    )
    disabled = {name.strip().lower() for name in names}
    remaining = [provider for provider in persisted_names if provider not in disabled]
    payload["providers"] = remaining
    _write_config_payload(payload)


def apply_enable_static_check_specs(project_base: Path, specs: list[str]) -> None:
    """!
    @brief Persist `--enable-static-check` entries merged onto effective defaults and overrides.
    @details Parses each SPEC (SRS-260), deduplicates within the invocation (SRS-251),
      validates Command executables (SRS-250, SRS-671), loads effective merged defaults
      plus stored overrides via `load_static_check_from_config(..., persist_missing=False)`
      (SRS-424, SRS-781, SRS-782), forces each target language `"enabled"` to `"enable"`,
      appends only non-duplicate `(language, module, cmd, params)` tuples (SRS-301), preserves
      unrelated keys (SRS-401, SRS-789), and persists the complete project configuration
      (including all 20 canonical languages and missing project defaults) to
      `<prj-base>/.usereq.conf` in one atomic write (SRS-248, SRS-768, SRS-770, SRS-798).
      Complexity: O(S + L + E). Side effects: one atomic project-local config write.
    @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
    @param specs {list[str]} Raw SPEC strings in CLI order.
    @return {None} Function return value.
    @throws {ReqError} Exit 1 on invalid language/module, missing executable, or schema
      error; exit 11 on malformed `.usereq.conf`.
    @satisfies SRS-248, SRS-250, SRS-251, SRS-301, SRS-415, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798
    """
    from .static_check import parse_enable_static_check as _parse_sc

    new_entries: dict[str, list[dict[str, Any]]] = {}
    for spec in specs:
        canonical_lang, lang_cfg = _parse_sc(spec)
        identity = _static_check_entry_identity(canonical_lang, lang_cfg)
        existing = new_entries.get(canonical_lang, [])
        if not any(
            _static_check_entry_identity(canonical_lang, entry) == identity
            for entry in existing
        ):
            new_entries.setdefault(canonical_lang, []).append(lang_cfg)
    _validate_enable_static_check_command_executables(new_entries, enforce=True)
    payload = _read_project_payload(project_base)
    merged = load_static_check_from_config(project_base, persist_missing=False)
    for lang, entries in new_entries.items():
        lang_obj = merged.setdefault(lang, {"enabled": "enable", "checkers": []})
        lang_obj["enabled"] = "enable"
        identities = {
            _static_check_entry_identity(lang, entry)
            for entry in lang_obj["checkers"]
            if isinstance(entry, dict)
        }
        for entry in entries:
            identity = _static_check_entry_identity(lang, entry)
            if identity not in identities:
                lang_obj["checkers"].append(entry)
                identities.add(identity)
    payload["static-check"] = merged
    _write_project_payload(project_base, payload)


def apply_disable_static_check_specs(project_base: Path, specs: list[str]) -> None:
    """!
    @brief Disable static-check languages or remove specific checker entries.
    @details Validates every SPEC before mutating storage (SRS-422). Loads effective merged
      defaults plus stored overrides via `load_static_check_from_config(..., persist_missing=False)`
      (SRS-424, SRS-781). Bare `LANG` sets the language object to
      `{"enabled": "disable", "checkers": []}`; `LANG=SPEC` removes matching identity tuples
      and sets `"enabled"` to `"disable"` when the language's `"checkers"` list becomes empty
      (SRS-414). Writes through `_write_project_payload` so the complete project configuration
      (all 20 languages, missing project defaults, and preserved unrelated/unknown keys) is
      persisted atomically (SRS-401, SRS-768, SRS-769, SRS-770, SRS-789, SRS-798).
      Complexity: O(S + L + E). Side effects: one atomic project-local config write.
    @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
    @param specs {list[str]} SPEC strings (`LANG` or `LANG=MODULE[,CMD[,PARAM...]]`).
    @return {None} Function return value.
    @throws {ReqError} Exit 1 on unknown language/module or schema violation; exit 11 on
      malformed `.usereq.conf`.
    @satisfies SRS-414, SRS-415, SRS-422, SRS-424, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798
    """
    from .static_check import (
        STATIC_CHECK_LANG_CANONICAL,
    )
    from .static_check import (
        parse_enable_static_check as _parse_sc,
    )

    operations: list[tuple[str, dict[str, Any] | None]] = []
    for spec in specs:
        if "=" in spec:
            canonical_lang, lang_cfg = _parse_sc(spec)
            operations.append((canonical_lang, lang_cfg))
        else:
            canonical_lang = STATIC_CHECK_LANG_CANONICAL.get(spec.strip().lower())
            if canonical_lang is None:
                raise ReqError(f"Error: unknown static-check language '{spec}'.", 1)
            operations.append((canonical_lang, None))

    payload = _read_project_payload(project_base)
    merged = load_static_check_from_config(project_base, persist_missing=False)
    for canonical_lang, lang_cfg in operations:
        if lang_cfg is None:
            merged[canonical_lang] = {"enabled": "disable", "checkers": []}
            continue
        identity = _static_check_entry_identity(canonical_lang, lang_cfg)
        lang_obj = merged.get(canonical_lang)
        if lang_obj is not None:
            remaining = [
                entry
                for entry in lang_obj["checkers"]
                if not (
                    isinstance(entry, dict)
                    and _static_check_entry_identity(canonical_lang, entry) == identity
                )
            ]
            lang_obj["checkers"] = remaining
            if not remaining:
                lang_obj["enabled"] = "disable"
    payload["static-check"] = merged
    _write_project_payload(project_base, payload)


def apply_reset_static_check(project_base: Path) -> None:
    """!
    @brief Reset all static-check language configurations in `<prj-base>/.usereq.conf` to packaged defaults.
    @details Reads `<prj-base>/.usereq.conf` (empty dict if absent; exit 11 on malformed
      JSON without mutation, SRS-790, SRS-799), replaces the entire `"static-check"` section
      with `default_static_check_map()` covering all 20 canonical languages with
      `"enabled": "enable"` and packaged default `"checkers"` (SRS-424, SRS-742), preserves
      pre-existing non-`static-check` keys (`docs-dir`, `tests-dir`, `src-dir`, and unknown
      keys, SRS-743, SRS-789), and persists the complete project configuration including
      missing canonical project defaults atomically with trailing `\n` (SRS-744, SRS-768,
      SRS-770, SRS-787, SRS-798). Complexity: O(K + L + E). Side effects: one atomic
      project-local config write.
    @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
    @return {None} Function return value.
    @throws {ReqError} Exit 11 on malformed `.usereq.conf` or atomic write failure.
    @satisfies SRS-415, SRS-424, SRS-741, SRS-742, SRS-743, SRS-744, SRS-768, SRS-769, SRS-770, SRS-772, SRS-787, SRS-789, SRS-798
    """
    payload = _read_project_payload(project_base)
    payload["static-check"] = default_static_check_map()
    _write_project_payload(project_base, payload)


def apply_auto_install_config(enabled: bool) -> None:
    """!
    @brief Persist the auto-install enabled flag in the user-global configuration file.
    @param enabled {bool} Value persisted under `"auto-install"`.
    @return {None} Function return value.
    @details Read-modify-write of `~/.config/cli-usereq/config.json` preserving all unrelated
      global-scoped keys and persisting missing canonical global defaults (SRS-288, SRS-420,
      SRS-798). Complexity: O(P) over P stored providers. Side effects: one atomic global
      configuration write.
    @throws {ReqError} Exit 11 if the global config is invalid JSON or cannot be written.
    @satisfies SRS-288, SRS-420, SRS-798
    """
    payload = _read_config_payload()
    payload[AUTO_INSTALL_CONFIG_KEY] = enabled
    _write_config_payload(payload)


def _is_provider_config_command(args: Namespace) -> bool:
    """!
    @brief Check if args request a provider, static-check, or auto-install configuration command.
    @param args {Namespace} Parsed CLI namespace.
    @return {bool} True when any configuration flag is present.
    @details Provider and auto-install configuration commands only update
      `~/.config/cli-usereq/config.json`; static-check configuration commands update
      `<prj-base>/.usereq.conf` and never install artifacts (SRS-276, SRS-413, SRS-414,
      SRS-415, SRS-420, SRS-741..SRS-744, SRS-769). Complexity: O(1). Side effects: none.
    """
    return bool(
        getattr(args, "enable_provider", None)
        or getattr(args, "disable_provider", None)
        or getattr(args, "enable_static_check", None)
        or getattr(args, "disable_static_check", None)
        or getattr(args, "reset_static_check", False)
        or getattr(args, "enable_auto_install", False)
        or getattr(args, "disable_auto_install", False)
    )


def run_config_commands(args: Namespace) -> None:
    """!
    @brief Apply every provider, static-check, and auto-install configuration command.
    @param args {Namespace} Parsed CLI namespace carrying the configuration flag values.
    @return {None} Function return value.
    @details Application order: `--enable`, `--disable`, `--enable-static-check`,
      `--disable-static-check`, `--reset-static-check`, `--enable-auto-install`,
      `--disable-auto-install`; each step persists immediately (SRS-275, SRS-413, SRS-414,
      SRS-420, SRS-741..SRS-744). The static-check steps resolve the mandatory `--prj-base`
      before any mutation and write `<prj-base>/.usereq.conf` (SRS-415, SRS-772).
      Complexity: O(P + S + L + E). Side effects: updates global or project config.
    @throws {ReqError} If a static-check flag is present and `--prj-base` is absent or invalid.
    @satisfies SRS-275, SRS-276, SRS-413, SRS-414, SRS-415, SRS-420, SRS-741, SRS-742, SRS-743, SRS-744, SRS-772
    """
    enable_provider = getattr(args, "enable_provider", None) or []
    if enable_provider:
        apply_enabled_providers(enable_provider)
    disable_provider = getattr(args, "disable_provider", None) or []
    if disable_provider:
        apply_disabled_providers(disable_provider)
    enable_sc = getattr(args, "enable_static_check", None) or []
    disable_sc = getattr(args, "disable_static_check", None) or []
    reset_sc = bool(getattr(args, "reset_static_check", False))
    if enable_sc or disable_sc or reset_sc:
        project_base = _require_prj_base(args)
        if enable_sc:
            apply_enable_static_check_specs(project_base, enable_sc)
        if disable_sc:
            apply_disable_static_check_specs(project_base, disable_sc)
        if reset_sc:
            apply_reset_static_check(project_base)
    if getattr(args, "enable_auto_install", False):
        apply_auto_install_config(True)
    if getattr(args, "disable_auto_install", False):
        apply_auto_install_config(False)


def _non_symlink_regular_files(directory: Path) -> list[Path]:
    """!
    @brief List non-hidden regular files in one directory without following symbolic links.
    @details Scans ``directory`` with ``os.scandir`` and ``follow_symlinks=False`` so
    symbolic-link entries are never followed or resolved: symlinked files, symlinked
    subdirectories, and broken links are excluded, and only entries whose own inode is
    a regular file are kept (SRS-504). Hidden names starting with ``.`` are excluded.
    When ``directory`` is itself a symbolic link or is absent, returns an empty list so
    callers apply their absent-directory fallback instead of reading through the link.
    @param directory {Path} Absolute directory to enumerate.
    @return {list[Path]} Sorted paths of non-symlink regular files.
    @satisfies SRS-504
    """
    if directory.is_symlink() or not directory.is_dir():
        return []
    entries = [
        Path(entry.path)
        for entry in os.scandir(directory)
        if entry.is_file(follow_symlinks=False) and not entry.name.startswith(".")
    ]
    return sorted(entries)


def generate_guidelines_file_list() -> str:
    """!
    @brief Build the `%%GUIDELINES_FILES%%` substitution payload from GUIDELINES_DIR.
    @details Enumerates non-hidden non-symlink regular files in :func:`guidelines_dir`
    (packaged `resources/guidelines` of the running installation, SRS-360) in deterministic
    sorted order without following symbolic links (SRS-504) and renders each as a backticked
    home-relative path (SRS-402). When the directory is absent, symlinked, or empty, renders
    the home-relative directory itself with a trailing slash.
    @return {str} Comma-separated backticked home-relative paths, or the directory fallback.
    @satisfies SRS-403, SRS-504
    """
    source_dir = guidelines_dir()
    files = [
        f"`{format_home_relative_path(file_path)}`"
        for file_path in _non_symlink_regular_files(source_dir)
    ]
    if not files:
        return f"`{format_home_relative_path(source_dir)}/`"
    return ", ".join(files)


def generate_guidelines_file_names() -> list[str]:
    """!
    @brief List the bare guideline file names reported after installation.
    @details Returns one bare file name per non-hidden non-symlink regular file in
    :func:`guidelines_dir` (packaged `resources/guidelines` of the running installation)
    without following symbolic links (SRS-504, SRS-516); names carry no directory
    components, and an absent, symlinked, or empty directory yields an empty list.
    @return {list[str]} Bare guideline file names in deterministic sorted order.
    @satisfies SRS-360, SRS-513, SRS-516
    """
    return [
        file_path.name for file_path in _non_symlink_regular_files(guidelines_dir())
    ]


def generate_templates_file_names() -> list[str]:
    """!
    @brief List the bare template file names reported after installation.
    @details Returns one bare file name per non-hidden non-symlink regular file in
    :func:`templates_dir` (packaged `resources/templates` of the running installation)
    without following symbolic links (SRS-516); names carry no directory components,
    and an absent, symlinked, or empty directory yields an empty list.
    @return {list[str]} Bare template file names in deterministic sorted order.
    @satisfies SRS-498, SRS-514, SRS-516
    """
    return [file_path.name for file_path in _non_symlink_regular_files(templates_dir())]


def _print_resource_report() -> None:
    """!
    @brief Print the compact post-installation packaged-resource report.
    @details Prints the home-relative lexical guidelines directory path ending with
    `/`, then one comma-separated line of bare guideline file names (SRS-513), then
    the home-relative lexical templates directory path ending with `/`, then one
    comma-separated line of bare template file names (SRS-514). Every printed path
    is composed lexically without resolving symbolic links (SRS-515); an empty
    enumeration emits no file-name line (SRS-516).
    @return {None} Function return value.
    @satisfies SRS-513, SRS-514, SRS-515, SRS-516
    """
    print(f"Guidelines: {format_home_relative_path(guidelines_dir())}/")
    guideline_names = generate_guidelines_file_names()
    if guideline_names:
        print(", ".join(guideline_names))
    print(f"Templates: {format_home_relative_path(templates_dir())}/")
    template_names = generate_templates_file_names()
    if template_names:
        print(", ".join(template_names))


def ensure_relative(value: str, name: str, code: int) -> None:
    """!
    @brief Validates that the path is not absolute and raises an error otherwise.
    @details Implements the ensure_relative function behavior with deterministic control flow.
    @param value Input parameter `value`.
    @param name Input parameter `name`.
    @param code Input parameter `code`.
    @return {None} Function return value.
    """
    if Path(value).is_absolute():
        raise ReqError(
            f"Error: {name} must be a relative path under PROJECT_BASE",
            code,
        )


def apply_replacements(text: str, replacements: Mapping[str, str]) -> str:
    """!
    @brief Returns text with token replacements applied.
    @details Implements the apply_replacements function behavior with deterministic control flow.
    @param text Input parameter `text`.
    @param replacements Input parameter `replacements`.
    @return {str} Function return value.
    """
    for token, replacement in replacements.items():
        text = text.replace(token, replacement)
    return text


def write_text_file(dst: Path, text: str) -> None:
    """!
    @brief Writes text to disk, ensuring the destination folder exists.
    @details Implements the write_text_file function behavior with deterministic control flow.
    @param dst Input parameter `dst`.
    @param text Input parameter `text`.
    @return {None} Function return value.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")


def _write_text_atomic(dst: Path, text: str) -> None:
    """!
    @brief Atomically write UTF-8 text via same-directory temp file, fsync, and replace.
    @details Refuses symbolic-link destination files, symbolic-link parent directories,
    and existing directory targets before creating a sibling temporary file, writing
    UTF-8 bytes, flushing and calling `os.fsync(...)`, and atomically replacing `dst`
    with `os.replace(...)`. Cleans up the temp file on any failure (SRS-464, SRS-822).
    Complexity: O(N) in text bytes. Side effects: atomic filesystem write.
    @param dst {Path} Target file path to write atomically.
    @param text {str} UTF-8 text payload to persist.
    @return {None} Function return value.
    @throws {ReqError} Raised with exit code 1 when destination is a symlink, directory, or I/O fails.
    @satisfies SRS-464, SRS-822
    """
    if dst.is_symlink():
        raise ReqError(f"Error: refusing to write through symbolic link: {dst}", 1)
    if dst.parent.is_symlink():
        raise ReqError(
            f"Error: refusing to write inside symbolic link directory: {dst.parent}", 1
        )
    if dst.exists() and dst.is_dir():
        raise ReqError(f"Error: refusing to overwrite directory as file: {dst}", 1)

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=dst.parent,
            prefix=f".{dst.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, dst)
        tmp_path = None
    except OSError as exc:
        raise ReqError(f"Error: failed to write file atomically at {dst}: {exc}", 1) from exc
    finally:
        if tmp_path is not None:
            with contextlib.suppress(OSError):
                tmp_path.unlink()


def _read_installed_skills_manifest() -> dict[str, list[str]]:
    """!
    @brief Load per-provider managed skill names from `installed-skills.json`.
    @details Refuses symbolic-link manifest paths. Returns an empty mapping when the
    manifest file does not yet exist; otherwise validates the JSON object and its
    `providers` map and returns sorted unique skill directory names per provider
    (SRS-418, SRS-419, SRS-822). Complexity: O(S) over recorded skills. Side effects:
    read-only filesystem access.
    @return {dict[str, list[str]]} Mapping from provider name to sorted managed skill names.
    @throws {ReqError} Raised with exit code 1 on symlink manifest or invalid JSON structure.
    @satisfies SRS-418, SRS-419, SRS-822
    """
    manifest_path = get_installed_skills_manifest_path()
    if manifest_path.is_symlink():
        raise ReqError(
            f"Error: refusing to read symbolic link manifest: {manifest_path}", 1
        )
    if not manifest_path.exists():
        return {}
    if not manifest_path.is_file():
        raise ReqError(
            f"Error: installed-skills manifest is not a regular file: {manifest_path}", 1
        )
    try:
        raw_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReqError(
            f"Error: invalid installed-skills manifest at {manifest_path}: {exc}", 1
        ) from exc
    if not isinstance(raw_data, dict):
        raise ReqError(
            f"Error: installed-skills manifest at {manifest_path} must be a JSON object",
            1,
        )
    providers_raw = raw_data.get("providers", {})
    if not isinstance(providers_raw, dict):
        raise ReqError(
            f"Error: installed-skills manifest 'providers' must be an object at {manifest_path}",
            1,
        )
    normalized: dict[str, list[str]] = {}
    for provider_name, skill_list in providers_raw.items():
        if not isinstance(provider_name, str) or not isinstance(skill_list, list):
            raise ReqError(
                f"Error: malformed provider entry in installed-skills manifest at {manifest_path}",
                1,
            )
        skills: list[str] = []
        for item in skill_list:
            if not isinstance(item, str) or not item.startswith("req-"):
                raise ReqError(
                    f"Error: invalid skill name in installed-skills manifest at {manifest_path}",
                    1,
                )
            skills.append(item)
        if skills:
            normalized[provider_name] = sorted(set(skills))
    return normalized


def _write_installed_skills_manifest(
    providers_map: Mapping[str, Sequence[str]],
) -> None:
    """!
    @brief Atomically persist per-provider managed skill names to `installed-skills.json`.
    @details Refuses symlink targets and writes sorted schema-v1 JSON via
    `_write_text_atomic(...)` without touching `config.json` or `.usereq.conf`
    (SRS-418, SRS-419, SRS-822). Complexity: O(S log S). Side effects: atomic write to
    `installed-skills.json`.
    @param providers_map {Mapping[str, Sequence[str]]} Provider-to-managed-skills mapping.
    @return {None} Function return value.
    @throws {ReqError} Raised on symlink destination or atomic write failure.
    @satisfies SRS-418, SRS-419, SRS-822
    """
    manifest_path = get_installed_skills_manifest_path()
    cleaned = {
        provider_name: sorted(set(skill_names))
        for provider_name, skill_names in sorted(providers_map.items())
        if skill_names
    }
    payload = {
        "schema_version": INSTALLED_SKILLS_MANIFEST_SCHEMA_VERSION,
        "providers": cleaned,
    }
    _write_text_atomic(manifest_path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _extract_referenced_templates(prompt_text: str) -> list[str]:
    """!
    @brief Extract sorted unique packaged template filenames referenced by a prompt.
    @details Scans raw prompt text for `%%TEMPLATE_PATH%%/<name>.md` references used
    by pre-install validation and `check` `MISSING TEMPLATE` verification (SRS-824,
    SRS-825). Complexity: O(N) in prompt length. Side effects: none.
    @param prompt_text {str} Raw UTF-8 prompt file text.
    @return {list[str]} Sorted unique template filenames referenced by the prompt.
    @satisfies SRS-824, SRS-825
    """
    return sorted(set(_TEMPLATE_REF_RE.findall(prompt_text)))


def _build_skill_replacements() -> dict[str, str]:
    """!
    @brief Build the deterministic install-time token substitution map for skill rendering.
    @details Resolves home-relative lexical guidelines/templates paths and schema default
    project directory tokens via `load_config(None)` without following symlinks or reading
    any project config (SRS-359..SRS-362, SRS-402, SRS-403, SRS-498, SRS-500..SRS-506,
    SRS-809). Complexity: O(G log G) over guideline files. Side effects: read-only probes.
    @return {dict[str, str]} Token-to-value replacement dictionary.
    @satisfies SRS-359, SRS-360, SRS-361, SRS-362, SRS-402, SRS-403, SRS-498, SRS-500, SRS-501, SRS-502, SRS-504, SRS-505, SRS-506, SRS-809
    """
    guidelines_file_list = generate_guidelines_file_list()
    guidelines_path_value = format_home_relative_path(guidelines_dir()).rstrip("/")
    templates_path_value = format_home_relative_path(templates_dir()).rstrip("/")
    directory_config = load_config(None)
    doc_path_value = str(directory_config["docs-dir"])
    src_paths_value = ", ".join(
        f"{src_entry}/" for src_entry in directory_config["src-dir"]
    )
    test_path_value = f"{directory_config['tests-dir']}/"
    return {
        "%%GUIDELINES_FILES%%": guidelines_file_list,
        "%%GUIDELINES_PATH%%": guidelines_path_value,
        "%%TEMPLATE_PATH%%": templates_path_value,
        "%%DOC_PATH%%": doc_path_value,
        "%%SRC_PATHS%%": src_paths_value,
        "%%TEST_PATH%%": test_path_value,
        "%%ARGS%%": "$ARGUMENTS",
    }


def _render_skill_document(
    prompt_name: str,
    raw_prompt_text: str,
    cli_version: str,
    replacements: Mapping[str, str],
) -> str:
    """!
    @brief Render one packaged prompt into its canonical `SKILL.md` UTF-8 text in memory.
    @details Substitutes `%%CLIUSEREQVERSION%%` prior to frontmatter extraction (SRS-751),
    validates that leading YAML frontmatter parses to a mapping, emits `name: req-<stem>`
    and escaped single-line `description` (preferring `description` over `usage`, SRS-809),
    copies `version`, `compatibility`, and `metadata` entries verbatim (SRS-752..SRS-754),
    and applies `replacements` to the body. Shared by `run()` and `check` content parity
    verification (SRS-464, SRS-824, SRS-825). Complexity: O(N) in prompt bytes. Side effects:
    none (pure in-memory rendering).
    @param prompt_name {str} Prompt stem name (e.g. `analyze`).
    @param raw_prompt_text {str} Raw UTF-8 prompt file contents.
    @param cli_version {str} Running cli-usereq version string.
    @param replacements {Mapping[str, str]} Body token substitution mapping.
    @return {str} Rendered `SKILL.md` document ending with a newline.
    @throws {ReqError} Raised when frontmatter delimiters are missing or YAML is invalid.
    @satisfies SRS-464, SRS-751, SRS-752, SRS-753, SRS-754, SRS-809, SRS-824, SRS-825
    """
    content = apply_replacements(
        raw_prompt_text,
        {CLI_USEREQ_VERSION_PLACEHOLDER: cli_version},
    )
    frontmatter, prompt_body = extract_frontmatter(content)
    try:
        parsed_fm = yaml.safe_load(frontmatter)
    except yaml.YAMLError as exc:
        raise ReqError(
            f"Error: invalid YAML frontmatter in prompt '{prompt_name}.md': {exc}", 7
        ) from exc
    if not isinstance(parsed_fm, dict):
        raise ReqError(
            f"Error: frontmatter in prompt '{prompt_name}.md' must be a YAML mapping",
            7,
        )
    prompt_body = prompt_body if prompt_body.endswith("\n") else prompt_body + "\n"
    skill_desc_yaml = yaml_double_quote_escape(extract_skill_description(frontmatter))
    skill_body = apply_replacements(prompt_body, replacements)
    if not skill_body.endswith("\n"):
        skill_body += "\n"
    skill_frontmatter_lines = [
        "---",
        f"name: req-{prompt_name}",
        f'description: "{skill_desc_yaml}"',
    ]
    for entry_key in ("version", "compatibility", "metadata"):
        entry_block = extract_frontmatter_entry(frontmatter, entry_key)
        if entry_block:
            skill_frontmatter_lines.extend(entry_block.splitlines())
    skill_frontmatter_lines.append("---")
    return "\n".join(skill_frontmatter_lines) + "\n\n" + skill_body


def _is_managed_skill_dir(
    skill_dir: Path,
    provider: str,
    manifest_providers: Mapping[str, Sequence[str]],
) -> bool:
    """!
    @brief Determine whether a skill directory is owned and managed by `cli-usereq`.
    @details Returns True iff `skill_dir` is a non-symlink `req-*` directory that is either
    (1) explicitly recorded for `provider` in `installed-skills.json`, or (2) a legacy
    canonical skill directory whose name belongs to the 17-skill catalog
    (`CANONICAL_SKILL_NAMES`), containing a regular non-symlink `SKILL.md` whose YAML
    frontmatter declares `name == skill_dir.name` and a `compatibility` entry referencing
    `cli-usereq` (SRS-419, SRS-809, SRS-810, SRS-823). User-owned directories such as
    `req-local` return False and are never pruned or deleted. Complexity: O(L) over
    frontmatter lines. Side effects: read-only filesystem probe.
    @param skill_dir {Path} Candidate skill directory under a provider skills root.
    @param provider {str} Provider identifier.
    @param manifest_providers {Mapping[str, Sequence[str]]} Parsed `installed-skills.json` providers map.
    @return {bool} True when `skill_dir` is managed by `cli-usereq`; False otherwise.
    @satisfies SRS-419, SRS-809, SRS-810, SRS-823
    """
    if not skill_dir.name.startswith("req-"):
        return False
    if skill_dir.is_symlink() or not skill_dir.is_dir():
        return False
    if skill_dir.name in manifest_providers.get(provider, ()):
        return True
    if skill_dir.name not in CANONICAL_SKILL_NAMES:
        return False
    skill_file = skill_dir / "SKILL.md"
    if skill_file.is_symlink() or not skill_file.is_file():
        return False
    try:
        content = skill_file.read_text(encoding="utf-8")
        frontmatter, _ = extract_frontmatter(content)
        data = yaml.safe_load(frontmatter)
    except (OSError, UnicodeDecodeError, ReqError, yaml.YAMLError):
        return False
    if not isinstance(data, dict):
        return False
    if str(data.get("name", "")).strip() != skill_dir.name:
        return False
    compatibility = data.get("compatibility")
    if isinstance(compatibility, str):
        return "cli-usereq" in compatibility
    if isinstance(compatibility, dict):
        return "cli-usereq" in compatibility
    return False


def copy_with_replacements(
    src: Path, dst: Path, replacements: Mapping[str, str]
) -> None:
    """!
    @brief Copies a file substituting the indicated tokens with their values.
    @details Implements the copy_with_replacements function behavior with deterministic control flow.
    @param src Input parameter `src`.
    @param dst Input parameter `dst`.
    @param replacements Input parameter `replacements`.
    @return {None} Function return value.
    """
    text = src.read_text(encoding="utf-8")
    updated = apply_replacements(text, replacements)
    write_text_file(dst, updated)


def extract_frontmatter(content: str) -> tuple[str, str]:
    """!
    @brief Extracts front matter and body from Markdown.
    @details Implements the extract_frontmatter function behavior with deterministic control flow.
    @param content Input parameter `content`.
    @return {tuple[str, str]} Function return value.
    """
    match = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
    if not match:
        raise ReqError("No leading '---' block found at start of Markdown file.", 4)
    # Explicitly return two strings to satisfy type annotation.
    return match.group(1), match.group(2)


def extract_frontmatter_entry(frontmatter: str, key: str) -> str:
    """!
    @brief Extract the verbatim text block of one top-level front matter entry.
    @details Scans `frontmatter` line by line for the first line whose leading token equals
    `key` at column zero (`^<key>\\s*:`), so a key nested inside another mapping never matches.
    The block spans the matched line plus every following line that is blank or
    indentation-prefixed (the nested mapping body); trailing blank lines are dropped, so a
    `version: "0.39.0"` scalar and a `compatibility:` mapping block both return as written in
    the prompt (SRS-752, SRS-753). Complexity: O(L) over L front matter lines.
    Side effects: none (pure text extraction).
    @param frontmatter {str} YAML front matter text without the `---` delimiters.
    @param key {str} Top-level entry key such as `version` or `compatibility`.
    @return {str} Verbatim entry block without a trailing newline; empty string when the
    top-level key is absent (SRS-754).
    @satisfies SRS-752, SRS-753, SRS-754
    """
    lines = frontmatter.splitlines()
    key_pattern = re.compile(rf"^{re.escape(key)}\s*:")
    for index, line in enumerate(lines):
        if not key_pattern.match(line):
            continue
        block = [line]
        for nested in lines[index + 1 :]:
            if nested.strip() and not nested[0].isspace():
                break
            block.append(nested)
        while block and not block[-1].strip():
            block.pop()
        return "\n".join(block)
    return ""


def _version_text(value: object) -> str:
    """!
    @brief Normalize one parsed YAML version scalar to a stripped string.
    @details None resolves to an empty string and every other value resolves to its
    whitespace-stripped string form (SRS-759). Complexity: O(1). Side effects: none.
    @param value {object} Parsed YAML scalar or None.
    @return {str} Stripped version text; empty string when the value is absent.
    """
    return "" if value is None else str(value).strip()


def read_skill_version_pair(frontmatter: str) -> tuple[str, str]:
    """!
    @brief Read the `version` and `compatibility.cli-usereq` string values of one front matter.
    @details Parses `frontmatter` with `yaml.safe_load`; a YAML error or a non-mapping
    payload resolves to an empty pair, a non-mapping `compatibility` value resolves the
    cli-usereq element to an empty string, and absent keys resolve the affected element to an
    empty string, so absent installed and expected values compare equal (SRS-759).
    Complexity: O(L) over L front matter lines. Side effects: none.
    @param frontmatter {str} YAML front matter text without the `---` delimiters.
    @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair holding the stripped
    `version` and `compatibility.cli-usereq` values; each element is empty when absent.
    @satisfies SRS-759, SRS-809
    """
    try:
        data = yaml.safe_load(frontmatter)
    except yaml.YAMLError:
        return "", ""
    if not isinstance(data, dict):
        return "", ""
    compatibility = data.get("compatibility")
    cli_version: Any = None
    if isinstance(compatibility, dict):
        cli_version = compatibility.get("cli-usereq")
    elif isinstance(compatibility, str):
        compat_match = re.search(r"cli-usereq\s+([^\s,;]+)", compatibility)
        if compat_match:
            cli_version = compat_match.group(1)
    prompt_version = data.get("version")
    if prompt_version is None and isinstance(data.get("metadata"), dict):
        prompt_version = data["metadata"].get("version")
    return _version_text(prompt_version), _version_text(cli_version)


def format_skill_version_pair(prompt_version: str, cli_version: str) -> str:
    """!
    @brief Render one `<version> (cli-usereq <version>)` cell of the `check` table.
    @details Each empty value renders as `-` (SRS-761). Complexity: O(1). Side effects: none.
    @param prompt_version {str} Prompt `version` value; empty when absent.
    @param cli_version {str} `compatibility.cli-usereq` value; empty when absent.
    @return {str} Rendered pair such as `0.39.0 (cli-usereq 0.76.12)`.
    @satisfies SRS-761
    """
    return f"{prompt_version or '-'} (cli-usereq {cli_version or '-'})"


def extract_purpose_first_bullet(body: str) -> str:
    """!
    @brief Returns the first bullet of the Purpose section.
    @details Implements the extract_purpose_first_bullet function behavior with deterministic control flow.
    @param body Input parameter `body`.
    @return {str} Function return value.
    """
    lines = body.splitlines()
    start_idx = None
    for idx, line in enumerate(lines):
        if line.strip().lower() == "## purpose":
            start_idx = idx + 1
            break
    if start_idx is None:
        raise ReqError("Error: missing '## Purpose' section in prompt.", 7)
    for line in lines[start_idx:]:
        stripped = line.strip()
        if stripped.startswith("#"):
            break
        match = re.match(r"^\s*-\s+(.*)$", line)
        if match:
            return match.group(1).strip()
    raise ReqError("Error: no bullet found under the '## Purpose' section.", 7)


def _extract_section_text(body: str, section_name: str) -> str:
    """! @brief Extracts and collapses the text content of a named ## section.
    @details Scans `body` line by line for a heading matching `## <section_name>`
    (case-insensitive). Collects all subsequent non-empty lines until the next
    `##`-level heading (or end of string). Strips each line, joins with a single
    space, and returns the collapsed single-line result.
    @param[in] body str -- Full prompt body text (after front matter removal).
    @param[in] section_name str -- Target section name without `##` prefix (case-insensitive match).
    @return str -- Single-line collapsed text of the section; empty string if section absent or empty.
    """
    lines = body.splitlines()
    start_idx = None
    for idx, line in enumerate(lines):
        if line.strip().lower() == f"## {section_name.lower()}":
            start_idx = idx + 1
            break
    if start_idx is None:
        return ""
    parts: list[str] = []
    for line in lines[start_idx:]:
        stripped = line.strip()
        if stripped.startswith("##"):
            break
        if stripped:
            parts.append(" ".join(stripped.split()))
    return " ".join(parts)


def extract_skill_description(frontmatter: str) -> str:
    """! @brief Extracts the skill description from YAML front matter as a single YAML-safe line.
    @details Parses the YAML front matter and prefers the `description` field (which carries
    the `.usereq.conf` activation guard), falling back to `usage` when `description` is absent.
    All whitespace is normalized to a single line. Returns an empty string if neither is present.
    @param[in] frontmatter str -- YAML front matter text (without the leading/trailing `---` delimiters).
    @return str -- Single-line description text; empty string if absent.
    @satisfies SRS-809
    """
    try:
        data = yaml.safe_load(frontmatter)
    except yaml.YAMLError:
        return ""
    if not isinstance(data, dict):
        return ""
    desc = data.get("description") or data.get("usage") or ""
    if not desc:
        return ""
    return " ".join(str(desc).split())


def yaml_double_quote_escape(value: str) -> str:
    """!
    @brief Minimal escape for a double-quoted string in YAML.
    @details Implements the yaml_double_quote_escape function behavior with deterministic control flow.
    @param value Input parameter `value`.
    @return {str} Function return value.
    """
    return value.replace("\\", "\\\\").replace('"', '\\"')


def list_docs_templates() -> list[Path]:
    """!
    @brief Returns non-hidden files available in resources/templates.
        @return Sorted list of file paths under resources/templates.
        @throws ReqError If resources/templates does not exist or has no non-hidden files.
    @details Implements the list_docs_templates function behavior with deterministic control flow.
    @satisfies SRS-495
    """
    candidate = RESOURCE_ROOT / "templates"
    if not candidate.is_dir():
        raise ReqError("Error: no templates directory found in resources", 9)
    templates = sorted(
        path
        for path in candidate.iterdir()
        if path.is_file() and not path.name.startswith(".")
    )
    if not templates:
        raise ReqError("Error: no templates found in resources/templates", 9)
    return templates


def find_requirements_template(docs_templates: list[Path]) -> Path:
    """!
    @brief Returns the packaged Requirements template file.
        @param docs_templates Runtime template file list from resources/templates.
        @return Path to `Requirements_Template.md`.
        @throws ReqError If `Requirements_Template.md` is not present.
    @details Implements the find_requirements_template function behavior with deterministic control flow.
    @satisfies SRS-495
    """
    for template_path in docs_templates:
        if template_path.name == REQUIREMENTS_TEMPLATE_NAME:
            return template_path
    raise ReqError(
        f"Error: no {REQUIREMENTS_TEMPLATE_NAME} template found in templates",
        9,
    )


def ensure_wrapped(target: Path, project_base: Path, code: int) -> None:
    """!
    @brief Verifies that the path is under the project root.
    @details Implements the ensure_wrapped function behavior with deterministic control flow.
    @param target Input parameter `target`.
    @param project_base Input parameter `project_base`.
    @param code Input parameter `code`.
    @return {None} Function return value.
    """
    if not target.resolve().is_relative_to(project_base):
        raise ReqError(
            f"Error: safe removal of {target} refused (not under PROJECT_BASE)",
            code,
        )


def prune_empty_dirs(root: Path) -> None:
    """!
    @brief Removes empty directories under the specified root.
    @details Implements the prune_empty_dirs function behavior with deterministic control flow.
    @param root Input parameter `root`.
    @return {None} Function return value.
    """
    if not root.is_dir():
        return
    for current, _dirs, _files in os.walk(root, topdown=False):
        current_path = Path(current)
        try:
            if not any(current_path.iterdir()):
                current_path.rmdir()
        except OSError:
            continue


def remove_generated_resources(*, all_providers: bool = False) -> None:
    """!
    @brief Removes only cli-usereq-managed `req-*` skill directories from user-level provider roots.
    @details Loads persisted `providers` (or iterates all supported providers when
    `all_providers=True`) and `installed-skills.json`, removes ONLY directories classified as
    managed by :func:`_is_managed_skill_dir` (preserving user-owned skills such as `req-local`
    and never deleting symbolic links), prunes empty non-symlink provider skill roots, and
    atomically updates `installed-skills.json` (SRS-381, SRS-419, SRS-810, SRS-822, SRS-823).
    @param all_providers {bool} When True, removes managed skills across all supported providers.
    @return {None} Function return value.
    @throws {ReqError} Raised if a persisted provider name or manifest is invalid.
    @satisfies SRS-381, SRS-419, SRS-810, SRS-822, SRS-823
    """
    manifest_path = get_installed_skills_manifest_path()
    manifest_existed = manifest_path.exists()
    manifest_providers = _read_installed_skills_manifest()

    if all_providers:
        target_providers = sorted(VALID_PROVIDERS)
    else:
        providers = load_persisted_providers()
        configs = resolve_provider_configs(providers)
        target_providers = [p for p, enabled in configs.items() if enabled]

    for provider in target_providers:
        root = provider_skills_root(provider)
        if not root.is_symlink() and root.is_dir():
            for path in sorted(root.iterdir()):
                if _is_managed_skill_dir(path, provider, manifest_providers):
                    shutil.rmtree(path)
        manifest_providers.pop(provider, None)

    for provider in target_providers:
        root = provider_skills_root(provider)
        if not root.is_symlink() and root.is_dir():
            prune_empty_dirs(root)

    if manifest_existed or manifest_providers:
        _write_installed_skills_manifest(manifest_providers)


def _render_simple_table(headers: list[str], rows: list[list[str]]) -> str:
    """!
    @brief Render one Unicode box-drawing table from headers and rows.
    @param headers {list[str]} Column header labels.
    @param rows {list[list[str]]} Cell values per row; every row matches the header count.
    @return {str} Multi-line table with rounded `╭`/`╮`/`╰`/`╯` borders, `│` separators, and the double-line `╞`/`═`/`╪`/`╡` header separator (SRS-636, SRS-637), no ANSI styling.
    @details Pure deterministic formatting used by the `show` subcommand (SRS-416, SRS-417).
    """
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def _line(cells: list[str]) -> str:
        return (
            "│ "
            + " │ ".join(cell.ljust(widths[index]) for index, cell in enumerate(cells))
            + " │"
        )

    lines = [top_border(widths), _line(headers), header_separator(widths)]
    lines.extend(_line(row) for row in rows)
    lines.append(bottom_border(widths))
    return "\n".join(lines)


AUDIT_STATIC_CHECK_WRAP_WIDTH = 120


def _wrap_audit_static_check_cell(value: str) -> list[str]:
    """!
    @brief Wrap one audit-table Static-Check cell payload into physical cell lines.
    @details Splits on explicit newlines first, then wraps every segment at
    AUDIT_STATIC_CHECK_WRAP_WIDTH display characters with ``break_long_words=True`` and
    ``break_on_hyphens=False`` so very long checker command lines split onto two or more
    physical cell lines while no physical line exceeds the width limit (SRS-734). Empty
    payloads resolve to one empty line. Complexity: O(n) over the payload length.
    Side effects: none (pure formatting).
    @param value {str} Complete checker command label rendered per SRS-627.
    @return {list[str]} Physical cell lines, each at most AUDIT_STATIC_CHECK_WRAP_WIDTH characters.
    @satisfies SRS-734
    """
    lines: list[str] = []
    for segment in value.splitlines() or [""]:
        wrapped = textwrap.wrap(
            segment,
            width=AUDIT_STATIC_CHECK_WRAP_WIDTH,
            break_long_words=True,
            break_on_hyphens=False,
        )
        lines.extend(wrapped if wrapped else [""])
    return lines if lines else [""]


def _render_wrapped_table(
    headers: list[str], rows: list[list[list[str]]]
) -> str:
    """!
    @brief Render one Unicode box-drawing table whose cells span multiple physical lines.
    @details Column widths derive from the maximum line length of every header and wrapped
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
    @param headers {list[str]} Column header labels; every header renders on one line.
    @param rows {list[list[list[str]]]} One entry per logical row holding one line list per cell.
    @return {str} Multi-line table ready for printing.
    @satisfies SRS-625, SRS-734, SRS-636, SRS-637
    """
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            for line in cell:
                widths[index] = max(widths[index], len(line))

    def _physical_lines(cells: list[list[str]], height: int) -> list[str]:
        rendered: list[str] = []
        for offset in range(height):
            parts = [
                (cell[offset] if offset < len(cell) else "").ljust(widths[index])
                for index, cell in enumerate(cells)
            ]
            rendered.append("│ " + " │ ".join(parts) + " │")
        return rendered

    lines = [top_border(widths)]
    lines.extend(_physical_lines([[header] for header in headers], 1))
    lines.append(header_separator(widths))
    for row in rows:
        lines.extend(_physical_lines(row, max(len(cell) for cell in row)))
    lines.append(bottom_border(widths))
    return "\n".join(lines)


def _provider_skill_installed(provider: str, skill_name: str) -> bool:
    """!
    @brief Detect whether one named skill artifact exists for a provider under HOME.
    @param provider {str} Provider selector from `{antigravity, claude, codex, copilot, openclaw, opencode, pi}`.
    @param skill_name {str} Skill directory name such as `req-<prompt_name>`.
    @return {bool} True when the skill path exists under the user-level provider skills root.
    @details Per-skill installation-status detection for the `show` `Installation Status`
    table (SRS-381, SRS-417, SRS-490); unknown providers and absent roots report `False`.
    Complexity: O(1). Side effects: none (read-only filesystem probe).
    @satisfies SRS-381, SRS-417, SRS-490
    """
    try:
        root = provider_skills_root(provider)
    except ReqError:
        return False
    return (root / skill_name).exists()


def _packaged_prompt_names() -> list[str]:
    """!
    @brief List the packaged prompt stem names defining installable skills.
    @return {list[str]} Sorted prompt file stems under the packaged `resources/prompts` directory.
    @details Enumeration source for the `show` `Installation Status` rows (SRS-489);
    returns an empty list when the packaged prompts directory is absent.
    Complexity: O(P log P) over P packaged prompts. Side effects: none (read-only).
    @satisfies SRS-489
    """
    prompts_dir = RESOURCE_ROOT / "prompts"
    if not prompts_dir.is_dir():
        return []
    return sorted(path.stem for path in prompts_dir.glob("*.md"))


def _read_installed_skill_version_pair(skill_file: Path) -> tuple[str, str]:
    """!
    @brief Read the version pair recorded in one installed `SKILL.md` front matter.
    @details Reads `skill_file` as UTF-8 and parses its leading front matter; an I/O error, a
    missing `---` block (`ReqError` from `extract_frontmatter`), or a YAML defect resolves to
    an empty pair, which never equals a declared expected pair and therefore reports as a
    version mismatch (SRS-759). Complexity: O(S) over S file bytes. Side effects: none
    (read-only filesystem probe).
    @param skill_file {Path} Absolute `{skills_root}/req-<prompt_name>/SKILL.md` path.
    @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair; both elements are
    empty strings when the file or its front matter is unreadable.
    @see read_skill_version_pair
    @satisfies SRS-759
    """
    try:
        content = skill_file.read_text(encoding="utf-8")
    except OSError:
        return "", ""
    try:
        frontmatter, _ = extract_frontmatter(content)
    except ReqError:
        return "", ""
    return read_skill_version_pair(frontmatter)


def collect_skill_check_anomalies(
    prompt_names: list[str],
    enabled_providers: list[str],
    cli_version: str,
) -> list[list[str]]:
    """!
    @brief Build the `check` anomaly rows of every packaged prompt and enabled provider pair.
    @details Resolves the expected prompt `version`, referenced template filenames, and
    expected rendered `SKILL.md` SHA-256 digest of each packaged prompt from
    `resources/prompts/<prompt_name>.md`, then evaluates every pair in prompt-name then
    provider-name order (SRS-757) with strict anomaly precedence:
    1. `MISSING`: `SKILL.md` is missing, non-regular, or a symlink (SRS-758).
    2. `VERSION MISMATCH`: installed `version` or `cli-usereq` compatibility differs from
       expected prompt version or `cli_version` (SRS-759).
    3. `MISSING TEMPLATE`: any prompt-referenced template under `templates_dir()` is absent,
       non-regular, or a symlink (SRS-825).
    4. `CONTENT MISMATCH`: installed `SKILL.md` SHA-256 differs from expected rendered bytes
       produced by `_render_skill_document(...)` (SRS-825).
    Every row renders the 6 columns `Type`, `Name`, `CLI`, `Status`, `Installed`, and
    `Expected` (SRS-760, SRS-761). Complexity: O(P * V) over P prompts and V providers.
    Side effects: read-only filesystem probes; no write.
    @param prompt_names {list[str]} Sorted packaged prompt stem names.
    @param enabled_providers {list[str]} Sorted enabled provider names.
    @param cli_version {str} Running cli-usereq version resolved by `load_package_version()`.
    @return {list[list[str]]} Anomaly rows in evaluation order; empty when conforming.
    @see read_skill_version_pair, format_skill_version_pair, _render_skill_document
    @satisfies SRS-381, SRS-757, SRS-758, SRS-759, SRS-761, SRS-825
    """
    skill_replacements = _build_skill_replacements()
    expected_versions: dict[str, str] = {}
    expected_templates: dict[str, list[str]] = {}
    expected_hashes: dict[str, str | None] = {}

    for prompt_name in prompt_names:
        prompt_file = RESOURCE_ROOT / "prompts" / f"{prompt_name}.md"
        try:
            raw_text = prompt_file.read_text(encoding="utf-8")
            frontmatter, _ = extract_frontmatter(raw_text)
        except (OSError, UnicodeDecodeError, ReqError):
            raw_text = ""
            frontmatter = ""
        expected_versions[prompt_name] = read_skill_version_pair(frontmatter)[0]
        expected_templates[prompt_name] = _extract_referenced_templates(raw_text)
        if raw_text:
            try:
                rendered_text = _render_skill_document(
                    prompt_name, raw_text, cli_version, skill_replacements
                )
                expected_hashes[prompt_name] = hashlib.sha256(
                    rendered_text.encode("utf-8")
                ).hexdigest()
            except ReqError:
                expected_hashes[prompt_name] = None
        else:
            expected_hashes[prompt_name] = None

    tpl_root = templates_dir()
    rows: list[list[str]] = []
    for prompt_name in prompt_names:
        expected_prompt_version = expected_versions[prompt_name]
        expected_cell = format_skill_version_pair(expected_prompt_version, cli_version)
        missing_templates = [
            tpl_name
            for tpl_name in expected_templates[prompt_name]
            if (tpl_root / tpl_name).is_symlink() or not (tpl_root / tpl_name).is_file()
        ]
        expected_sha = expected_hashes[prompt_name]

        for provider_name in enabled_providers:
            skill_name = f"req-{prompt_name}"
            skill_dir = provider_skills_root(provider_name) / skill_name
            skill_file = skill_dir / "SKILL.md"
            if skill_dir.is_symlink() or skill_file.is_symlink() or not skill_file.is_file():
                rows.append(
                    ["Skill", skill_name, provider_name, "MISSING", "-", expected_cell]
                )
                continue
            installed_pair = _read_installed_skill_version_pair(skill_file)
            if installed_pair != (expected_prompt_version, cli_version):
                rows.append(
                    [
                        "Skill",
                        skill_name,
                        provider_name,
                        "VERSION MISMATCH",
                        format_skill_version_pair(*installed_pair),
                        expected_cell,
                    ]
                )
                continue
            if missing_templates:
                rows.append(
                    [
                        "Skill",
                        skill_name,
                        provider_name,
                        "MISSING TEMPLATE",
                        "-",
                        ", ".join(missing_templates),
                    ]
                )
                continue
            if expected_sha is not None:
                try:
                    installed_sha = hashlib.sha256(skill_file.read_bytes()).hexdigest()
                except OSError:
                    installed_sha = ""
                if installed_sha != expected_sha:
                    installed_digest = f"sha256:{installed_sha[:12]}" if installed_sha else "-"
                    rows.append(
                        [
                            "Skill",
                            skill_name,
                            provider_name,
                            "CONTENT MISMATCH",
                            installed_digest,
                            f"sha256:{expected_sha[:12]}",
                        ]
                    )
    return rows


SKILL_CHECK_TABLE_TITLE = "Skills Check"
"""! @brief Title of the single table printed by the `check` subcommand (SRS-760)."""

SKILL_CHECK_TABLE_COLUMNS = ("Type", "Name", "CLI", "Status", "Installed", "Expected")
"""! @brief Column headers of the `Skills Check` table in rendering order (SRS-760)."""


def run_check(args: Namespace) -> int:
    """!
    @brief Execute check: report missing and non-conforming installed skills as one table.
    @details Loads the persisted `"providers"` names (SRS-064) and requires at least one
    enabled provider, raising `ReqError` exit code 4 otherwise (SRS-756); resolves the running
    cli-usereq version through `load_package_version()` and delegates evaluation to
    `collect_skill_check_anomalies` over every packaged prompt and enabled provider pair
    under user HOME (SRS-381, SRS-757, SRS-758, SRS-759); prints one blank line, the
    `Skills Check` title, then either the anomaly table rendered by `_render_simple_table` or
    `(none)` (SRS-760, SRS-636, SRS-637). Returns 0 when no anomaly is reported and 1
    otherwise (SRS-762). No file is written and no base argument is consumed (SRS-755).
    Complexity: O(P * V) filesystem probes over P packaged prompts and V enabled providers.
    Side effects: one stdout report emission.
    @param args {Namespace} Parsed CLI namespace; `check` defines no positional and no base argument (SRS-755).
    @return {int} Process exit code: 0 when every skill is present and conforming, 1 when at
    least one anomaly is reported.
    @throws {ReqError} If no provider is enabled (exit code 4) or the package version is
    undeterminable (exit code 6).
    @see collect_skill_check_anomalies, _render_simple_table
    @satisfies SRS-381, SRS-636, SRS-637, SRS-755, SRS-756, SRS-757, SRS-758, SRS-759, SRS-760, SRS-761, SRS-762, SRS-825
    """
    _ = args
    provider_configs = resolve_provider_configs(load_persisted_providers())
    enabled_providers = sorted(
        name for name, enabled in provider_configs.items() if enabled
    )
    if not enabled_providers:
        raise ReqError(
            "Error: at least one enabled provider is required in "
            "~/.config/cli-usereq/config.json (configure it with --enable PROVIDER)",
            4,
        )
    anomaly_rows = collect_skill_check_anomalies(
        _packaged_prompt_names(), enabled_providers, load_package_version()
    )
    print()
    print(SKILL_CHECK_TABLE_TITLE)
    if anomaly_rows:
        print(_render_simple_table(list(SKILL_CHECK_TABLE_COLUMNS), anomaly_rows))
    else:
        print("(none)")
    return 1 if anomaly_rows else 0


def run_install(args: Namespace) -> None:
    """!
    @brief Execute install: install or update the persisted providers globally under HOME.
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @details Delegates to :func:`run` (SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448)
    which requires at least one enabled provider, installs skills strictly under user HOME,
    and prints the installation summary report (SRS-049). Install performs no project-side
    operations and does not consume `--prj-base` (SRS-447, SRS-448).
    Complexity: O(P * V). Side effects: writes user-level skill files and stdout.
    @throws {ReqError} If no provider is enabled.
    @satisfies SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448
    """
    run(args)


def run_uninstall_providers(args: Namespace) -> None:
    """!
    @brief Execute uninstall: remove user-level skill artifacts of configured providers under HOME.
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @details Requires the user-global configuration file for persisted `"providers"` (unless
    `--all` is passed) and removes `req-*` skill artifacts under user HOME (SRS-381, SRS-419).
    @throws {ReqError} If the global configuration file is missing (code 11) and `--all` is not set.
    @satisfies SRS-381, SRS-419, SRS-810
    """
    uninstall_all = bool(getattr(args, "uninstall_all", False))
    if not uninstall_all and not get_global_config_path().is_file():
        raise ReqError(
            f"Error: global configuration file not found at {get_global_config_path()}",
            11,
        )
    remove_generated_resources(all_providers=uninstall_all)


def run_show(args: Namespace) -> None:
    """!
    @brief Execute show: print active global/project configuration and user-level skill status tables.
    @param args {Namespace} Parsed CLI namespace carrying optional `prj_base`.
    @return {None} Function return value.
    @details Resolves optional `--prj-base` via :func:`_optional_prj_base` (SRS-773), then
    prints the `Active Configuration` table (`docs-dir`, `tests-dir`, `src-dir`,
    `auto-install`), the `Providers` table listing every configurable provider with `CLI`,
    `Enabled`, and home-relative `Skills Path` columns in alphabetical order (SRS-462,
    SRS-463, SRS-485, SRS-488), exactly one `Installation Status` table with `Type`, `Name`,
    `CLI`, `Enabled`, and `Installed` columns probing user HOME per packaged prompt and
    enabled provider pair ordered by prompt name then provider name (SRS-381, SRS-417,
    SRS-489, SRS-490, SRS-491), and the enabled `Static Checks` table from
    `<prj-base>/.usereq.conf` when `--prj-base` is supplied or schema defaults otherwise
    (SRS-416, SRS-773). Complexity: O(P * V + E). Side effects: stdout table emission.
    @throws {ReqError} If a supplied `--prj-base` is invalid (code 2) or persisted providers/config are invalid.
    @satisfies SRS-381, SRS-416, SRS-417, SRS-462, SRS-463, SRS-485, SRS-488, SRS-489, SRS-490, SRS-491, SRS-773
    """
    project_base = _optional_prj_base(args)
    config = load_config(project_base)
    doc_dir_value = str(config["docs-dir"])
    test_dir_value = str(config["tests-dir"])
    src_dir_value = ", ".join(str(item) for item in config["src-dir"])
    auto_install_state = "enabled" if load_auto_install_enabled() else "disabled"
    print("Active Configuration")
    print(
        _render_simple_table(
            ["Setting", "Value"],
            [
                ["docs-dir", doc_dir_value],
                ["tests-dir", test_dir_value],
                ["src-dir", src_dir_value],
                ["auto-install", auto_install_state],
            ],
        )
    )

    persisted_providers = load_persisted_providers()
    provider_configs = resolve_provider_configs(persisted_providers)
    provider_names = sorted(provider_configs)
    print()
    print("Providers")
    print(
        _render_simple_table(
            ["CLI", "Enabled", "Skills Path"],
            [
                [
                    name,
                    "yes" if provider_configs[name] else "no",
                    provider_skills_path(name),
                ]
                for name in provider_names
            ],
        )
    )

    prompt_names = _packaged_prompt_names()
    enabled_providers = sorted(
        name for name, enabled in provider_configs.items() if enabled
    )
    status_rows = [
        [
            "Skill",
            f"req-{prompt_name}",
            name,
            "yes" if provider_configs[name] else "no",
            (
                "OK"
                if _provider_skill_installed(name, f"req-{prompt_name}")
                else "MISSING"
            ),
        ]
        for prompt_name in prompt_names
        for name in enabled_providers
    ]
    print()
    print("Installation Status")
    if status_rows:
        print(
            _render_simple_table(
                ["Type", "Name", "CLI", "Enabled", "Installed"], status_rows
            )
        )
    else:
        print("(none)")

    sc_config = load_static_check_from_config(project_base)
    sc_rows = [
        [
            lang,
            str(entry.get("module", "")),
            str(entry.get("cmd", "")),
            " ".join(str(param) for param in entry.get("params", [])),
        ]
        for lang in sorted(sc_config)
        if sc_config[lang].get("enabled") == "enable"
        for entry in sc_config[lang].get("checkers", [])
        if isinstance(entry, dict)
    ]
    print()
    print("Static Checks")
    if sc_rows:
        print(_render_simple_table(["Language", "Module", "Cmd", "Params"], sc_rows))
    else:
        print("(none)")


def run_audit(args: Namespace) -> None:
    """!
    @brief Execute audit: audit configured static-check tool installation as a table.
    @param args Parsed CLI namespace carrying the optional `--prj-base` value.
    @return {None} Function return value.
    @details Resolves the optional `--prj-base` through the SRS-395 existence validation
    when provided and never requires it (SRS-621, SRS-622); loads the static-check entries
    from `<prj-base>/.usereq.conf` when `--prj-base` is supplied and the SRS-424 default
    configuration otherwise (SRS-623, SRS-771); audits only `Command` entries through
    `shutil.which(cmd)` with the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback
    (SRS-624) and prints exactly one audit table with `Language`,
    `Static-Check`, and `Installed` columns whose `Static-Check` cells render the complete
    checker command (`cmd` followed by every `params` element in stored order, SRS-627)
    wrapped onto subsequent table lines at a maximum display width of 120 characters
    (SRS-734) and whose `Installed` cells render `yes`/`no` per SRS-643 resolution (SRS-640);
    the audit table body emits no inter-row separator lines between content rows (SRS-625)
    (SRS-625, SRS-626). Every configured entry is a `Command` entry resolved through
    `shutil.which(cmd)` on the user `PATH`; no checker subprocess executes, so individual
    unavailable binaries never change the exit code (SRS-628). Complexity: O(E) over E
    configured entries.
    Side effects: one stdout audit-table emission.
    @throws ReqError If a provided `--prj-base` is absent or does not exist (SRS-395).
    @satisfies SRS-621, SRS-622, SRS-623, SRS-624, SRS-625, SRS-626, SRS-627, SRS-628, SRS-640, SRS-643, SRS-675, SRS-734
    """
    from .static_check import audit_static_check_installation

    prj_base = getattr(args, "prj_base", None)
    if prj_base is not None:
        _require_prj_base(args)
    static_check_config = load_static_check_from_config(
        Path(prj_base).resolve() if prj_base is not None else None
    )
    audit_rows = audit_static_check_installation(
        {lang: obj["checkers"] for lang, obj in static_check_config.items()},
        prj_base,
    )
    table_rows = [
        [language, label, "yes" if installed else "no"]
        for language, label, installed in audit_rows
    ]
    print()
    print("Static Checks Installation Audit")
    if table_rows:
        wrapped_rows = [
            [
                _wrap_audit_static_check_cell(cell) if index == 1 else [cell]
                for index, cell in enumerate(row)
            ]
            for row in table_rows
        ]
        print(
            _render_wrapped_table(
                ["Language", "Static-Check", "Installed"], wrapped_rows
            )
        )
    else:
        print("(none)")


def _maybe_auto_install_after_upgrade(argv_list: list[str]) -> None:
    """!
    @brief Spawn the newly upgraded `cli-usereq install` subprocess after a successful `--upgrade`.
    @param argv_list {list[str]} Raw CLI argument vector of the `--upgrade` invocation.
    @return {None} Function return value.
    @throws {ReqError} When neither `cli-usereq` nor `req` is found in PATH or the subprocess exits non-zero.
    @details Spawns the newly upgraded `cli-usereq` (or fallback `req`) executable with
      `install` (forwarding `--verbose` and `--debug` before `install` when present in
      `argv_list`, and setting `USEREQ_NO_UPDATE_CHECK=1`) when `auto-install` is enabled
      (SRS-420, SRS-421) regardless of `--prj-base` presence so the freshly upgraded
      package resources are installed instead of the stale in-process installation; prints
      an English stderr warning and skips when no provider is enabled (SRS-450).
      Complexity: O(P * V) in the spawned process. Side effects: spawns subprocess to install
      user-level skills or prints a stderr warning.
    @satisfies SRS-420, SRS-421, SRS-450
    """
    if not load_auto_install_enabled():
        return
    if not load_persisted_providers():
        print(
            "Warning: no enabled providers in ~/.config/cli-usereq/config.json; skipping auto-install after upgrade.",
            file=sys.stderr,
        )
        return
    executable = shutil.which(TOOL_PROGRAM_NAME) or shutil.which("req")
    if not executable:
        raise ReqError(
            f"Error: '{TOOL_PROGRAM_NAME}' command not found in PATH for post-upgrade auto-install",
            12,
        )
    command = [executable]
    if "--verbose" in argv_list:
        command.append("--verbose")
    if "--debug" in argv_list:
        command.append("--debug")
    command.append("install")
    env = os.environ.copy()
    env["USEREQ_NO_UPDATE_CHECK"] = "1"
    try:
        result = subprocess.run(command, env=env, check=False)  # nosec B603
    except FileNotFoundError as exc:
        raise ReqError(
            f"Error: '{TOOL_PROGRAM_NAME}' command not found in PATH for post-upgrade auto-install",
            12,
        ) from exc
    if result.returncode != 0:
        raise ReqError(
            f"Error: post-upgrade auto-install failed (code {result.returncode})",
            result.returncode,
        )


def run_set_directories(args: Namespace) -> None:
    """!
    @brief Persist `set-docs-dir`, `set-src-dir`, and `set-tests-dir` positional values.
    @details Requires `--prj-base` (SRS-396), normalizes each supplied path against the
      project base, rejects absolute or escaping paths, and writes the supplied keys plus
      any missing canonical project defaults to `<prj-base>/.usereq.conf` while preserving
      pre-existing unrelated and unknown keys and retaining default-equal values (SRS-398,
      SRS-399, SRS-400, SRS-401, SRS-768, SRS-770, SRS-789, SRS-798). No project directory is
      created and no provider artifact is generated.
    @param args Parsed CLI namespace carrying the `set_docs_dir`, `set_src_dir`, and
      `set_tests_dir` values.
    @return {None} Function return value.
    @throws ReqError If `--prj-base` is absent or a supplied path escapes the project base.
    @satisfies SRS-396, SRS-398, SRS-399, SRS-400, SRS-401, SRS-768, SRS-769, SRS-770, SRS-772, SRS-798
    """
    project_base = _require_prj_base(args)
    resolved_base = project_base.resolve()

    docs_value = getattr(args, "set_docs_dir", None)
    tests_value = getattr(args, "set_tests_dir", None)
    src_values = getattr(args, "set_src_dir", None)

    normalized_docs: str | None = None
    if docs_value is not None:
        try:
            resolved_docs = resolve_contained_path(
                resolved_base,
                docs_value,
                label="docs-dir",
                allow_project_root=True,
                reject_target_symlink=True,
            )
        except ProjectScanError as exc:
            raise ReqError(f"Error: {exc}", 4) from exc
        normalized_docs = resolved_docs.relative_to(resolved_base).as_posix()

    normalized_tests: str | None = None
    if tests_value is not None:
        try:
            resolved_tests = resolve_contained_path(
                resolved_base,
                tests_value,
                label="tests-dir",
                allow_project_root=True,
                reject_target_symlink=True,
            )
        except ProjectScanError as exc:
            raise ReqError(f"Error: {exc}", 4) from exc
        normalized_tests = resolved_tests.relative_to(resolved_base).as_posix()

    normalized_srcs: list[str] | None = None
    if src_values:
        normalized_srcs = []
        for src_value in src_values:
            try:
                resolved_src = resolve_contained_path(
                    resolved_base,
                    src_value,
                    label="src-dir",
                    allow_project_root=True,
                    reject_target_symlink=True,
                )
            except ProjectScanError as exc:
                raise ReqError(f"Error: {exc}", 4) from exc
            normalized_srcs.append(resolved_src.relative_to(resolved_base).as_posix())

    update_directory_config(
        project_base,
        docs_dir_value=normalized_docs,
        tests_dir_value=normalized_tests,
        src_dir_values=normalized_srcs,
    )
    if docs_value is not None:
        log(f"OK: docs-dir set to {normalized_docs}")
    if tests_value is not None:
        log(f"OK: tests-dir set to {normalized_tests}")
    if normalized_srcs is not None:
        log(f"OK: src-dir set to {', '.join(normalized_srcs)}")


def _validate_enable_static_check_command_executables(
    static_check_config: Mapping[str, list[dict[str, Any]]],
    *,
    enforce: bool,
) -> None:
    """!
        @brief Validate Command-module executables in `--enable-static-check` parsed entries.
        @param static_check_config Parsed static-check entries grouped by canonical language.
        @param enforce When false, skip validation and return immediately.
        @throws ReqError If a Command entry references a non-executable `cmd` on this system.
        @details
          Validation scope is limited to Command entries coming from CLI specs.
          Each Command `cmd` is resolved with `shutil.which`; on miss, raises `ReqError(code=1)`
          before any configuration persistence.
        @see SRS-250
    @return {None} Function return value.
    """
    if not enforce:
        return
    for entries in static_check_config.values():
        for entry in entries:
            if entry.get("module") != "Command":
                continue
            cmd_raw = entry.get("cmd")
            cmd = cmd_raw.strip() if isinstance(cmd_raw, str) else ""
            if not cmd or shutil.which(cmd) is None:
                raise ReqError(
                    f"Error: --enable-static-check Command cmd '{cmd or '<missing>'}' is not an executable program on this system.",
                    1,
                )


def run(args: Namespace) -> None:
    """!
    @brief Handles the main installation flow installing user-level skills for persisted providers.
    @details Loads the persisted `"providers"` names from `~/.config/cli-usereq/config.json`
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
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @throws {ReqError} If no provider is enabled (code 4) or packaged prompts are missing (code 9).
    @satisfies SRS-035, SRS-064, SRS-279, SRS-354, SRS-359, SRS-360, SRS-361, SRS-362, SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-387, SRS-388, SRS-402, SRS-403, SRS-418, SRS-447, SRS-448, SRS-464, SRS-486, SRS-493, SRS-498, SRS-500, SRS-501, SRS-502, SRS-504, SRS-505, SRS-506, SRS-513, SRS-514, SRS-515, SRS-516, SRS-751, SRS-752, SRS-753, SRS-754, SRS-809, SRS-822, SRS-823, SRS-824
    """
    global VERBOSE, DEBUG
    VERBOSE = getattr(args, "verbose", False)
    DEBUG = getattr(args, "debug", False)

    # Main flow: validates persisted providers and generates user-level skills only.
    # SRS-447/SRS-448: install never consumes --prj-base and performs no project-side
    # operations; SRS-363/SRS-407/SRS-449 are removed legacy behaviors.

    # Resolve persisted providers (SRS-064, SRS-279); installation is config-driven.
    persisted_providers = load_persisted_providers()
    # Resolve per-provider enablement; raises ReqError on unknown names (SRS-278).
    provider_configs = resolve_provider_configs(persisted_providers)
    enabled_providers = sorted(
        provider_name for provider_name, enabled in provider_configs.items() if enabled
    )

    if not enabled_providers:
        parser = build_parser()
        parser.print_help()
        raise ReqError(
            "Error: at least one enabled provider is required in ~/.config/cli-usereq/config.json (configure it with --enable PROVIDER)",
            4,
        )

    # Resolve the packaged-resource and directory substitution values (SRS-359..SRS-362,
    # SRS-402, SRS-403, SRS-498, SRS-500..SRS-506, SRS-809).
    skill_replacements = _build_skill_replacements()
    dlog(f"GUIDELINES_DIR={skill_replacements['%%GUIDELINES_PATH%%']}")
    dlog(f"GUIDELINES_FILE_LIST={skill_replacements['%%GUIDELINES_FILES%%']}")
    dlog(f"TEMPLATE_PATH={skill_replacements['%%TEMPLATE_PATH%%']}")
    dlog(f"DOC_PATH={skill_replacements['%%DOC_PATH%%']}")
    dlog(f"SRC_PATHS={skill_replacements['%%SRC_PATHS%%']}")
    dlog(f"TEST_PATH={skill_replacements['%%TEST_PATH%%']}")

    # Resolve the running cli-usereq version for the %%CLIUSEREQVERSION%% substitution
    # (SRS-751).
    cli_version = load_package_version()
    dlog(f"CLIUSEREQVERSION={cli_version}")

    prompts_dir = RESOURCE_ROOT / "prompts"
    if not prompts_dir.is_dir():
        raise ReqError(
            f"Error: prompts directory not found at {prompts_dir} (RESOURCE_ROOT/prompts required)",
            9,
        )

    # Read existing ownership manifest before any disk mutation (SRS-822).
    manifest_path = get_installed_skills_manifest_path()
    if manifest_path.is_symlink():
        raise ReqError(
            f"Error: refusing to write through symbolic link manifest: {manifest_path}", 1
        )
    if manifest_path.parent.is_symlink():
        raise ReqError(
            f"Error: refusing to write manifest inside symbolic link directory: {manifest_path.parent}",
            1,
        )
    manifest_providers = _read_installed_skills_manifest()

    # Phase 1: pre-render and validate ALL discovered prompts strictly in memory before
    # creating or modifying any skill directory or file on disk (SRS-464, SRS-824).
    tpl_root = templates_dir()
    rendered_skills: list[tuple[str, str]] = []
    for prompt_path in sorted(prompts_dir.glob("*.md")):
        prompt_name = prompt_path.stem
        try:
            raw_prompt_text = prompt_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ReqError(
                f"Error: failed to read prompt '{prompt_path}': {exc}", 9
            ) from exc
        for tpl_name in _extract_referenced_templates(raw_prompt_text):
            tpl_path = tpl_root / tpl_name
            if tpl_path.is_symlink() or not tpl_path.is_file():
                raise ReqError(
                    f"Error: required template '{tpl_name}' referenced by '{prompt_path.name}' "
                    f"is missing or a symbolic link at {tpl_path}",
                    9,
                )
        skill_text = _render_skill_document(
            prompt_name, raw_prompt_text, cli_version, skill_replacements
        )
        rendered_skills.append((prompt_name, skill_text))

    # Phase 2: resolve and validate ALL destination paths before touching disk, refusing
    # symlinks and pre-existing unmanaged colliding directories (SRS-464, SRS-823, SRS-824).
    skills_roots: dict[str, Path] = {
        provider_name: provider_skills_root(provider_name)
        for provider_name in enabled_providers
    }
    for provider_name, skills_root in skills_roots.items():
        if skills_root.is_symlink():
            raise ReqError(
                f"Error: refusing to install skills into symbolic link root: {skills_root}",
                1,
            )
        if skills_root.exists() and not skills_root.is_dir():
            raise ReqError(
                f"Error: skills root is not a directory: {skills_root}", 1
            )
        for prompt_name, _ in rendered_skills:
            skill_dir = skills_root / f"req-{prompt_name}"
            skill_file = skill_dir / "SKILL.md"
            if skill_dir.is_symlink():
                raise ReqError(
                    f"Error: refusing to write through symbolic link directory: {skill_dir}",
                    1,
                )
            if skill_dir.exists():
                if not skill_dir.is_dir():
                    raise ReqError(
                        f"Error: skill destination exists and is not a directory: {skill_dir}",
                        1,
                    )
                if skill_file.is_symlink():
                    raise ReqError(
                        f"Error: refusing to write through symbolic link file: {skill_file}",
                        1,
                    )
                if skill_file.exists() and not skill_file.is_file():
                    raise ReqError(
                        f"Error: skill file destination is not a regular file: {skill_file}",
                        1,
                    )
                if not _is_managed_skill_dir(skill_dir, provider_name, manifest_providers):
                    raise ReqError(
                        f"Error: refusing to overwrite unmanaged skill directory: {skill_dir}",
                        1,
                    )

    # Phase 3: atomically materialize skills, prune only obsolete managed skills, and
    # atomically update installed-skills.json without mutating config.json or .usereq.conf
    # (SRS-418, SRS-464, SRS-809, SRS-822, SRS-823).
    for skills_root in skills_roots.values():
        skills_root.mkdir(parents=True, exist_ok=True)
    if VERBOSE:
        log(
            "OK: ensured user-level skills folders for the requested target CLIs under "
            f"{home_dir()}"
        )

    skills_installed: dict[str, set[str]] = {
        provider_name: set() for provider_name in enabled_providers
    }
    for prompt_name, skill_text in rendered_skills:
        for provider_name in enabled_providers:
            skill_dir = skills_roots[provider_name] / f"req-{prompt_name}"
            skill_dir.mkdir(parents=True, exist_ok=True)
            skill_file = skill_dir / "SKILL.md"
            _write_text_atomic(skill_file, skill_text)
            if VERBOSE:
                log(f"COPIED: {skill_file}")
            skills_installed[provider_name].add(prompt_name)

    expected_skill_dirs = {f"req-{prompt_name}" for prompt_name, _ in rendered_skills}
    for provider_name in enabled_providers:
        root = skills_roots[provider_name]
        if not root.is_dir():
            continue
        for entry in sorted(root.iterdir()):
            if entry.name not in expected_skill_dirs and _is_managed_skill_dir(
                entry, provider_name, manifest_providers
            ):
                shutil.rmtree(entry)
                if VERBOSE:
                    log(f"PRUNED: {entry}")

    updated_manifest = dict(manifest_providers)
    for provider_name in enabled_providers:
        installed_names = sorted(
            f"req-{prompt_name}" for prompt_name in skills_installed[provider_name]
        )
        if installed_names:
            updated_manifest[provider_name] = installed_names
        else:
            updated_manifest.pop(provider_name, None)
    _write_installed_skills_manifest(updated_manifest)

    # Final success notification: printed only when the command completed all
    # intended filesystem modifications without raising an exception.
    # SRS-513..SRS-516: compact packaged-resource report; SRS-515 keeps every
    # reported path lexical, so symbolic links are never resolved here.
    home_value = format_home_relative_path(home_dir())
    print(f"Installation completed successfully in {home_value}")
    _print_resource_report()

    # Build and print installation report table with per-provider skills details.
    def _format_install_table(
        skills_map: dict[str, set[str]],
    ) -> list[str]:
        """!
        @brief Format the Unicode installation summary table.
        @details Builds a deterministic box-drawing table with exactly the `Provider`
        and `Skills Installed` columns (SRS-291). Rows are rendered only for providers
        whose skills were installed during the current invocation (SRS-036), in
        alphabetical order. `Skills Installed` wraps overflowing content onto
        subsequent lines at a maximum width of 50 characters (SRS-290). Borders use
        rounded corner glyphs, the double-line header separator, single-line inter-row
        separators, and bright-red ANSI styling (SRS-049, SRS-636, SRS-637, SRS-638).
        @note Complexity: O(C * (S log S)) where C is provider count and S is installed skills per provider.
        @note Side effects: None (pure formatting).
        @param skills_map {dict[str, set[str]]} Mapping: provider name -> installed skill identifiers.
        @return {list[str]} Fully formatted table lines (including separators) ready for printing.
        @satisfies SRS-036, SRS-049, SRS-290, SRS-291, SRS-636, SRS-637, SRS-638
        """
        columns = ("Provider", "Skills Installed")
        rows: list[tuple[str, str]] = []
        for provider_name in sorted(skills_map.keys()):
            skills = sorted(skills_map.get(provider_name, ()))
            if not skills:
                continue
            rows.append((provider_name, ", ".join(skills)))

        if not rows:
            rows = [("-", "-")]

        provider_width = max(len(columns[0]), max(len(row[0]) for row in rows))
        skill_cells = [columns[1], *[row[1] for row in rows]]
        skills_width = min(50, max(len(cell) for cell in skill_cells))

        def _wrap_cell(value: str, width: int, allow_wrap: bool) -> list[str]:
            """! @brief Normalize one table cell to printable lines.
            @details Preserves explicit newline-separated segments. When wrapping is enabled, wraps each segment to the target width; otherwise keeps each segment as-is.
            @param value {str} Cell text payload.
            @param width {int} Maximum cell width.
            @param allow_wrap {bool} Whether to apply line wrapping.
            @return {list[str]} Normalized printable lines for the cell.
            """
            raw_lines = value.splitlines() or [""]
            lines: list[str] = []
            for raw_line in raw_lines:
                if allow_wrap:
                    wrapped = textwrap.wrap(
                        raw_line,
                        width=width,
                        break_long_words=True,
                        break_on_hyphens=False,
                    )
                    lines.extend(wrapped if wrapped else [""])
                else:
                    lines.append(raw_line)
            return lines if lines else [""]

        def _render_row(provider: str, skills: str) -> list[str]:
            """!
            @brief Render one logical table row into one or more physical lines.
            @details Applies per-cell wrapping and left alignment, then expands the row height to the maximum wrapped cell line count.
            @param provider {str} Provider cell text.
            @param skills {str} Skills Installed cell text.
            @return {list[str]} Physical row lines encoded with box-drawing separators.
            """
            provider_lines = _wrap_cell(provider, provider_width, allow_wrap=False)
            skill_lines = _wrap_cell(skills, skills_width, allow_wrap=True)
            row_height = max(len(provider_lines), len(skill_lines))
            lines: list[str] = []
            for idx in range(row_height):
                provider_part = (
                    provider_lines[idx] if idx < len(provider_lines) else ""
                ).ljust(provider_width)
                skill_part = (skill_lines[idx] if idx < len(skill_lines) else "").ljust(
                    skills_width
                )
                lines.append(f"\u2502 {provider_part} \u2502 {skill_part} \u2502")
            return lines

        column_widths = [provider_width, skills_width]
        top = top_border(column_widths)
        header_sep = header_separator(column_widths)
        row_sep = row_separator(column_widths)
        bottom = bottom_border(column_widths)

        lines: list[str] = [top]
        lines.extend(_render_row(*columns))
        lines.append(header_sep)
        for index, row in enumerate(rows):
            lines.extend(_render_row(*row))
            if index != len(rows) - 1:
                lines.append(row_sep)
        lines.append(bottom)
        return lines

    def _colorize_table_border(line: str) -> str:
        """!
        @brief Colorize box-drawing border glyphs with bright-red ANSI style.
        @details Applies color to border characters while preserving cell payload text color.
        @param line {str} One already-rendered table line.
        @return {str} Line with border glyphs wrapped in ANSI bright-red and reset sequences.
        """
        border_chars = TABLE_BORDER_GLYPHS
        return "".join(
            f"{ANSI_BRIGHT_RED}{char}{ANSI_RESET}" if char in border_chars else char
            for char in line
        )

    table_lines = _format_install_table(skills_installed)
    for table_line in table_lines:
        print(_colorize_table_border(table_line))


# ── Excluded directories for project-scan file selection ──────────────────

EXCLUDED_DIRS: frozenset[str] = frozenset()
"""Directories additionally excluded from project scan after `.gitignore` filtering."""

# ── Supported source file extensions ──────────────────────────────────────

SUPPORTED_EXTENSIONS = frozenset(
    {
        ".c",
        ".cc",
        ".cjs",
        ".cpp",
        ".cs",
        ".cts",
        ".cxx",
        ".ex",
        ".exs",
        ".go",
        ".h",
        ".hh",
        ".hpp",
        ".hs",
        ".java",
        ".js",
        ".jsx",
        ".kt",
        ".lua",
        ".mjs",
        ".mts",
        ".php",
        ".pl",
        ".pm",
        ".py",
        ".rb",
        ".rs",
        ".scala",
        ".sh",
        ".sv",
        ".sva",
        ".svh",
        ".swift",
        ".ts",
        ".tsx",
        ".v",
        ".vh",
        ".zig",
    }
)
"""File extensions considered during source directory scanning.
@satisfies SRS-131, SRS-831, SRS-832
"""

EMPTY_REFERENCES_DIRECTIVE = (
    "[STATUS]: NO_SOURCE_CODE_DETECTED\n"
    "[FILE_CONTENT]: EMPTY_REFERENCES\n"
    "No supported source files were detected in the configured project directories."
)
"""Canonical neutral empty-references plain-text status payload emitted when no supported source file is selected (SRS-581, SRS-582)."""

EMPTY_STATIC_CHECK_DIRECTIVE = (
    "[STATUS]: SUCCESS\n"
    "[STATIC_CHECK_RESULT]: NO_SOURCE_CODE_DETECTED\n"
    "No supported source files were detected in the configured project directories."
)
"""Canonical neutral empty-static-check plain-text status payload emitted when the unfiltered project has zero supported source or test files (SRS-614..SRS-616)."""


def _collect_source_files(src_dirs: list[str], project_base: Path) -> list[str]:
    """!
    @brief Collect strictly contained source files via shared `project_files.collect_project_files`.
    @details Delegates to `project_files.collect_project_files`, preserving `EXCLUDED_DIRS`
      (empty by default per SRS-180) and enforcing strict Git versus non-Git enumeration
      (SRS-181, SRS-814) plus strict `project_base` containment (SRS-392). Maps any
      `ProjectScanError` to `ReqError(..., 1)`.
    @param src_dirs {list[str]} Project-relative source directory entries.
    @param project_base {Path} Resolved project base directory.
    @return {list[str]} Sorted absolute paths of matching contained source files.
    @throws {ReqError} Exit 1 on containment violations or `git ls-files` errors inside Git repos.
    @satisfies SRS-180, SRS-181, SRS-392, SRS-814
    """
    try:
        collected_paths = collect_project_files(
            project_base,
            src_dirs,
            extensions=SUPPORTED_EXTENSIONS,
            excluded_dirs=EXCLUDED_DIRS,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    return [str(path) for path in collected_paths]


def _build_ascii_tree(paths: list[str]) -> str:
    """!
    @brief Build a deterministic tree string from project-relative paths.
        @param paths Project-relative file paths.
        @return Rendered tree rooted at '.'.
    @details Implements the _build_ascii_tree function behavior with deterministic control flow.
    """
    tree: dict[str, dict[str, Any] | None] = {}
    for rel_path in sorted(paths):
        node = tree
        parts = Path(rel_path).parts
        for index, part in enumerate(parts):
            is_leaf = index == len(parts) - 1
            if is_leaf:
                node.setdefault(part, None)
            else:
                child = node.setdefault(part, {})
                if child is None:
                    child = {}
                    node[part] = child
                node = child

    lines = ["."]

    def _emit(
        branch: dict[str, dict[str, Any] | None],
        prefix: str = "",
    ) -> None:
        """! @brief Emit one subtree in deterministic ASCII-tree order.
        @details Traverses child entries sorted lexicographically, appends connector glyphs (`├──`, `└──`) to `lines`, and recursively emits nested directories while preserving tree indentation state in `prefix`.
        @param branch {dict[str, dict[str, Any] | None]} Current subtree mapping where `None` denotes file leaf and `dict` denotes directory node.
        @param prefix {str} Prefix containing indentation and vertical-branch markers for current depth.
        @return {None} This helper mutates closure variable `lines` with formatted rows.
        """
        entries = sorted(branch.items(), key=lambda item: item[0])
        for idx, (name, child) in enumerate(entries):
            last = idx == len(entries) - 1
            connector = "└── " if last else "├── "
            lines.append(f"{prefix}{connector}{name}")
            if isinstance(child, dict) and child:
                _emit(child, prefix + ("    " if last else "│   "))

    _emit(tree)
    return "\n".join(lines)


def _format_files_structure_markdown(files: list[str], project_base: Path) -> str:
    """!
    @brief Format markdown section containing the scanned files tree.
        @param files Absolute file paths selected for references processing.
        @param project_base Project root used to normalize relative paths.
        @return Markdown section with heading and fenced tree.
    @details Implements the _format_files_structure_markdown function behavior with deterministic control flow.
    """
    rel_paths = [
        Path(path).resolve().relative_to(project_base).as_posix() for path in files
    ]
    tree = _build_ascii_tree(rel_paths)
    return f"# Files Structure\n```\n{tree}\n```"


def _is_standalone_command(args: Namespace) -> bool:
    """!
    @brief Check if the parsed args select the standalone static-check testbed command.
    @param args Parsed CLI namespace.
    @return True when the bare `test-static-check` subcommand token is selected.
    @details The standalone group contains only the bare `test-static-check` subcommand
      (SRS-240, SRS-657); the legacy `--test-static-check` flag form is not parsed
      (SRS-658). The former `--files-*` and project-scan analysis flags were converted
      to bare subcommands (SRS-408) whose base requirements follow SRS-396 and SRS-410.
    """
    return getattr(args, "command", None) == "test-static-check"


def _is_project_scan_command(args: Namespace) -> bool:
    """!
    @brief Check if the parsed args select a project-scan command.
    @param args Parsed CLI namespace.
    @return True when any project-scan subcommand token is selected.
    @details Project-scan bare subcommands: `git-check`, `docs-check`, `git-wt-name`,
      `git-wt-create`, and `git-wt-delete` (SRS-657); the legacy `--`-prefixed flag forms
      are not parsed (SRS-658). The analysis commands were converted
      to bare subcommands (SRS-408) and `--git-path` was removed (SRS-333, SRS-334).
    """
    return getattr(args, "command", None) in {
        "git-check",
        "docs-check",
        "git-wt-name",
        "git-wt-create",
        "git-wt-delete",
    }


def _is_directory_config_command(args: Namespace) -> bool:
    """!
    @brief Check if args select a directory configuration subcommand.
    @param args Parsed CLI namespace.
    @return True when any bare `set-*-dir` subcommand token is selected.
    @details Configuration subcommands persist project-relative directories and therefore
      require `--prj-base` without activating the installation flow (SRS-396, SRS-398,
      SRS-399, SRS-400, SRS-657); the legacy `--`-prefixed flag forms are not parsed
      (SRS-658).
    """
    return getattr(args, "command", None) in {
        "set-docs-dir",
        "set-src-dir",
        "set-tests-dir",
    }


def _require_prj_base(args: Namespace) -> Path:
    """!
    @brief Return the mandatory absolute project base directory for the current command.
    @param args {Namespace} Parsed CLI namespace.
    @return {Path} Absolute project base directory path.
    @throws {ReqError} Exit code 1 if `--prj-base` is absent; exit code 2 if missing or not a directory.
    @details `--prj-base` is command-line only and is never loaded from configuration
    (SRS-392, SRS-394, SRS-395, SRS-396). It locates `<prj-base>/.usereq.conf`, the sole
    source of `docs-dir`, `tests-dir`, `src-dir`, and `static-check` (SRS-388, SRS-768).
    Complexity: O(1).
    @satisfies SRS-392, SRS-394, SRS-395, SRS-396, SRS-768
    """
    prj_base = getattr(args, "prj_base", None)
    if prj_base is None:
        raise ReqError("Error: --prj-base is required for this command.", 1)
    project_base = Path(prj_base).resolve()
    if not project_base.exists():
        raise ReqError(f"Error: --prj-base '{project_base}' does not exist", 2)
    if not project_base.is_dir():
        raise ReqError(f"Error: --prj-base '{project_base}' is not a directory", 2)
    return project_base


def _optional_prj_base(args: Namespace) -> Path | None:
    """!
    @brief Return the validated optional project base of a display command.
    @param args Parsed CLI namespace carrying an optional `prj_base` value.
    @return {Optional[Path]} Absolute project base, or None when `--prj-base` is absent so
    project-scoped parameters resolve to schema defaults (SRS-773, SRS-775).
    @throws ReqError If a supplied `--prj-base` does not exist (exit code 2, SRS-395).
    @details Absence never raises; a supplied value is validated exactly like
    :func:`_require_prj_base`.
    @satisfies SRS-395, SRS-773, SRS-775
    """
    if getattr(args, "prj_base", None) is None:
        return None
    return _require_prj_base(args)


def _require_git_base_value(args: Namespace) -> Path:
    """!
    @brief Validate and return the `--git-base` argument value without repository resolution.
    @param args Parsed CLI namespace.
    @return {Path} Absolute `--git-base` path.
    @throws ReqError If `--git-base` is absent or does not exist.
    @details Performs presence and existence validation only (SRS-395); git-integration
      commands reach this level through `_require_git_base` because they are the only
      commands that execute git operations through `--git-base` (SRS-397).
    @satisfies SRS-393, SRS-394, SRS-395, SRS-397
    """
    git_base = getattr(args, "git_base", None)
    if git_base is None:
        raise ReqError("Error: --git-base is required for this command.", 1)
    git_path = Path(git_base).resolve()
    if not git_path.exists():
        raise ReqError(f"Error: --git-base '{git_path}' does not exist", 2)
    return git_path


def _require_git_base(args: Namespace) -> Path:
    """!
    @brief Return the mandatory absolute git repository base for the current command.
    @param args Parsed CLI namespace.
    @return {Path} Absolute git repository root resolved from `--git-base`.
    @throws ReqError If `--git-base` is absent, does not exist, or is not inside a git work tree.
    @details `--git-base` is command-line only and is never loaded from configuration; the
      returned path is the repository root reported by `git rev-parse --show-toplevel`
      executed in `--git-base` (SRS-393, SRS-394, SRS-395, SRS-397).
    @satisfies SRS-393, SRS-394, SRS-395, SRS-397
    """
    return resolve_git_root(_require_git_base_value(args))


def run_git_check(args: Namespace) -> None:
    """!
    @brief Execute git-check: verify clean git status and valid HEAD.
    @param args Parsed CLI namespace.
    @return {None} Function return value.
    @throws ReqError On git status unclear or when `--git-base` is outside a git repository.
    @details On failure prints `ERROR: Git status unclear!` to stdout per SRS-312 before
      raising; `main()` additionally forwards the message to stderr via ReqError handling.
    @satisfies SRS-311, SRS-312, SRS-391, SRS-397, SRS-814
    """
    git_path = _require_git_base(args)
    try:
        in_tree = subprocess.run(  # nosec B603 B607
            ["git", "rev-parse", "--is-inside-work-tree"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=15,
        )
        if in_tree.returncode != 0 or in_tree.stdout.strip().lower() != "true":
            print("ERROR: Git status unclear!")
            raise ReqError("ERROR: Git status unclear!", 1)

        porcelain = subprocess.run(  # nosec B603 B607
            ["git", "status", "--porcelain"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=15,
        )
        if porcelain.returncode != 0 or porcelain.stdout.strip():
            print("ERROR: Git status unclear!")
            raise ReqError("ERROR: Git status unclear!", 1)

        sym_head = subprocess.run(  # nosec B603 B607
            ["git", "symbolic-ref", "-q", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=15,
        )
        if sym_head.returncode != 0:
            rev_head = subprocess.run(  # nosec B603 B607
                ["git", "rev-parse", "--verify", "HEAD"],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(git_path),
                timeout=15,
            )
            if rev_head.returncode != 0:
                print("ERROR: Git status unclear!")
                raise ReqError("ERROR: Git status unclear!", 1)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        print("ERROR: Git status unclear!")
        raise ReqError("ERROR: Git status unclear!", 1)


def run_docs_check(args: Namespace) -> None:
    """!
    @brief Execute docs-check: verify existence of REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md.
    @param args Parsed CLI namespace.
    @return {None} Function return value.
    @throws ReqError If docs-dir or any canonical doc target escapes project base or is missing.
    @satisfies SRS-313, SRS-314, SRS-315, SRS-316, SRS-317, SRS-392, SRS-396
    """
    project_base = _require_prj_base(args)
    resolved_base = project_base.resolve()
    full_cfg = load_full_config(project_base)
    docs_dir_raw = full_cfg.get("docs-dir", DEFAULT_DOCS_DIR)
    if not isinstance(docs_dir_raw, str):
        raise ReqError(
            "Error: missing or invalid 'docs-dir' field in the project configuration file",
            11,
        )
    try:
        doc_path = resolve_contained_path(
            resolved_base,
            docs_dir_raw,
            label="docs-dir",
            allow_project_root=True,
            reject_target_symlink=False,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    rel_docs = doc_path.relative_to(resolved_base).as_posix()
    for filename, prompt_cmd in [
        ("REQUIREMENTS.md", "/req-write"),
        ("WORKFLOW.md", "/req-workflow"),
        ("REFERENCES.md", "/req-references"),
    ]:
        rel_doc = filename if rel_docs in {"", "."} else f"{rel_docs}/{filename}"
        try:
            full_path = resolve_contained_path(
                resolved_base,
                rel_doc,
                label=filename,
                allow_project_root=False,
                reject_target_symlink=False,
            )
        except ProjectScanError as exc:
            raise ReqError(f"Error: {exc}", 1) from exc
        if not full_path.is_file():
            msg = (
                f"ERROR: File {doc_path}/{filename} does not exist, "
                f"generate it with the {prompt_cmd} prompt!"
            )
            print(msg)
            raise ReqError(msg, 1)


def _list_git_worktrees(git_path: Path) -> list[dict[str, Any]]:
    """!
    @brief Parse `git worktree list --porcelain` into structured worktree records.
    @details Executes `git worktree list --porcelain` in `git_path` and parses each stanza
      into `{path, head, branch, bare, detached}`. Fails closed with `ReqError(..., 3)` on
      any subprocess or non-zero git exit error without swallowing failures.
      Complexity: O(W) over W listed worktrees. Side effects: spawns `git`.
    @param git_path {Path} Resolved git repository root used as command cwd.
    @return {list[dict[str, Any]]} Ordered list of parsed worktree records (main worktree first).
    @throws {ReqError} Exit 3 when `git worktree list --porcelain` fails or times out.
    @satisfies SRS-319, SRS-322, SRS-327, SRS-814
    """
    try:
        wt_list = subprocess.run(  # nosec B603 B607
            ["git", "worktree", "list", "--porcelain"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        raise ReqError("Error: unable to query git worktree list.", 3) from exc
    if wt_list.returncode != 0:
        raise ReqError("Error: unable to query git worktree list.", 3)

    records: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw_line in wt_list.stdout.splitlines():
        line = raw_line.strip()
        if not line:
            if current is not None:
                records.append(current)
                current = None
            continue
        if line.startswith("worktree "):
            if current is not None:
                records.append(current)
            listed_path = line[len("worktree ") :].strip()
            current = {
                "path": Path(listed_path).resolve(),
                "head": None,
                "branch": None,
                "bare": False,
                "detached": False,
            }
        elif current is not None:
            if line.startswith("HEAD "):
                current["head"] = line[len("HEAD ") :].strip()
            elif line.startswith("branch "):
                current["branch"] = line[len("branch ") :].strip()
            elif line == "bare":
                current["bare"] = True
            elif line == "detached":
                current["detached"] = True
    if current is not None:
        records.append(current)
    return records


def _git_branch_exists(git_path: Path, branch_name: str) -> bool:
    """!
    @brief Probe exact local branch existence via `git show-ref --verify --quiet`.
    @details Distinguishes exit 0 (branch exists), exit 1 (branch absent), and any other
      exit code or subprocess failure (fail closed with `ReqError(..., 3)`).
      Complexity: O(1) process spawn. Side effects: spawns `git`.
    @param git_path {Path} Resolved git repository root used as command cwd.
    @param branch_name {str} Local branch name (without `refs/heads/` prefix).
    @return {bool} True when `refs/heads/<branch_name>` exists, False when absent.
    @throws {ReqError} Exit 3 on unexpected git exit status or subprocess error.
    @satisfies SRS-319, SRS-322, SRS-327, SRS-332
    """
    ref = f"refs/heads/{branch_name}"
    try:
        proc = subprocess.run(  # nosec B603 B607
            ["git", "show-ref", "--verify", "--quiet", ref],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        raise ReqError(f"Error: unable to verify git branch {ref}.", 3) from exc
    if proc.returncode == 0:
        return True
    if proc.returncode == 1:
        return False
    raise ReqError(f"Error: unable to verify git branch {ref}.", 3)


def run_git_wt_name(args: Namespace) -> None:
    """!
    @brief Execute git-wt-name: print a collision-probed standardized worktree name.
    @details Generates `useReq-<PROJECT_NAME>-<ORIGINAL_BRANCH>-<YYYYMMDDHHmmss>-<6HEX>`
      using a 6-hex random suffix (`secrets.token_hex(3)`) and bounded collision probing
      against local branches (`git show-ref --verify --quiet`), sibling filesystem paths,
      and parsed git worktree paths. Complexity: O(W) bounded retries. Side effects: spawns `git`, prints to stdout.
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @throws {ReqError} On invalid `--git-base`, git query failure, or exhausted collision retries.
    @satisfies SRS-318, SRS-319, SRS-391, SRS-397, SRS-814
    """
    git_path = _require_git_base(args)
    project_name = git_path.name
    try:
        branch_result = subprocess.run(  # nosec B603 B607
            ["git", "branch", "--show-current"],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=10,
        )
        branch = branch_result.stdout.strip()
        if not branch:
            sha_result = subprocess.run(  # nosec B603 B607
                ["git", "rev-parse", "--short", "HEAD"],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(git_path),
                timeout=10,
            )
            short_sha = sha_result.stdout.strip() if sha_result.returncode == 0 else ""
            branch = f"detached-{short_sha}" if short_sha else "detached"
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        branch = "unknown"
    sanitized_branch = sanitize_branch_name(branch)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    listed_paths = {rec["path"] for rec in _list_git_worktrees(git_path)}
    for _ in range(32):
        suffix = secrets.token_hex(3)
        candidate = f"useReq-{project_name}-{sanitized_branch}-{timestamp}-{suffix}"
        candidate_path = git_path.parent / candidate
        if (
            not _git_branch_exists(git_path, candidate)
            and not candidate_path.exists()
            and not candidate_path.is_symlink()
            and candidate_path.resolve() not in listed_paths
        ):
            print(candidate)
            return
    raise ReqError("Error: unable to generate a unique worktree name.", 1)


def _worktree_path_exists_exact(git_path: Path, target_path: Path) -> bool:
    """!
    @brief Check whether a git worktree exists at the exact target path.
    @param git_path {Path} Absolute git root path used as command cwd.
    @param target_path {Path} Absolute worktree path expected for WT_NAME.
    @return {bool} True only when target_path is listed as an exact worktree path.
    @throws {ReqError} On git command execution errors.
    @details Delegates to `_list_git_worktrees` and performs exact resolved-path comparison
      to prevent partial-name or substring matches.
    @satisfies SRS-327, SRS-814
    """
    target_norm = target_path.resolve()
    return any(rec["path"] == target_norm for rec in _list_git_worktrees(git_path))


def _rollback_worktree_create(
    git_path: Path,
    wt_path: Path,
    wt_name: str,
    *,
    remove_worktree: bool = True,
    delete_branch: bool = True,
) -> None:
    """!
    @brief Roll back only objects created by git-wt-create on post-create failure.
    @param git_path {Path} Absolute git root path used as command cwd.
    @param wt_path {Path} Absolute worktree path to remove.
    @param wt_name {str} Exact branch name to delete.
    @param remove_worktree {bool} When True, remove the created worktree via `git worktree remove --force`.
    @param delete_branch {bool} When True, delete the created branch via `git branch -D` only after worktree removal succeeds.
    @return {None} Function return value.
    @throws {ReqError} If rollback cannot remove the created worktree or branch.
    @details Removes only objects created during the current invocation and NEVER executes
      `git branch -D` when `git worktree remove` fails.
    @satisfies SRS-331
    """
    if remove_worktree:
        try:
            remove_result = subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", str(wt_path), "--force"],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(git_path),
                timeout=30,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            raise ReqError(
                f"ERROR: Rollback failed for worktree or branch {wt_name}.",
                1,
            ) from exc
        if remove_result.returncode != 0:
            raise ReqError(
                f"ERROR: Rollback failed for worktree or branch {wt_name}.",
                1,
            )
    if delete_branch:
        try:
            branch_result = subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", wt_name],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(git_path),
                timeout=10,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            raise ReqError(
                f"ERROR: Rollback failed for worktree or branch {wt_name}.",
                1,
            ) from exc
        if branch_result.returncode != 0:
            raise ReqError(
                f"ERROR: Rollback failed for worktree or branch {wt_name}.",
                1,
            )


def run_git_wt_create(args: Namespace) -> None:
    """!
    @brief Execute git-wt-create: create a git worktree, branch, and .venv/node_modules seeding from --prj-base.
    @details Validates `WT_NAME`, enforces that resolved `--prj-base` lies inside resolved
      `--git-base` before creating any worktree, pre-checks that branch/path/worktree entry
      do not already exist, runs `git worktree add`, seeds `.venv`/`node_modules` preserving
      relative project path, rolls back only objects created in this call on failure, and
      optionally emits schema-version-1 JSON when `--json` is passed.
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @throws {ReqError} On invalid name, missing/out-of-repo `--prj-base`, pre-existing branch/path, or git failure.
    @satisfies SRS-320, SRS-321, SRS-322, SRS-331, SRS-335, SRS-664, SRS-391, SRS-395, SRS-397, SRS-460, SRS-814
    """
    wt_name: str = args.git_wt_create
    if not validate_wt_name(wt_name):
        msg = f"ERROR: Invalid worktree/branch name: {wt_name}."
        print(msg)
        raise ReqError(msg, 1)
    git_path = _require_git_base(args)
    # SRS-320/SRS-395: --prj-base is mandatory and must lie inside --git-base.
    prj_base = _require_prj_base(args)
    try:
        rel_prj = prj_base.relative_to(git_path)
    except ValueError as exc:
        raise ReqError(
            f"Error: --prj-base '{prj_base}' must be inside --git-base '{git_path}'.",
            1,
        ) from exc

    parent_path = git_path.parent
    wt_dest = parent_path / wt_name
    wt_dest_resolved = wt_dest.resolve()

    # SRS-322: pre-check that branch, destination path, and worktree entry do not already exist.
    if _git_branch_exists(git_path, wt_name):
        msg = f"ERROR: Branch already exists: {wt_name}."
        print(msg)
        raise ReqError(msg, 1)
    if wt_dest.exists() or wt_dest.is_symlink():
        msg = f"ERROR: Worktree destination path already exists: {wt_dest}."
        print(msg)
        raise ReqError(msg, 1)
    if any(rec["path"] == wt_dest_resolved for rec in _list_git_worktrees(git_path)):
        msg = f"ERROR: Worktree already registered at path: {wt_dest}."
        print(msg)
        raise ReqError(msg, 1)

    # SRS-322: create worktree + branch.
    created_worktree = False
    created_branch = False
    try:
        result = subprocess.run(  # nosec B603 B607
            ["git", "worktree", "add", str(wt_dest), "-b", wt_name],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(git_path),
            timeout=30,
        )
        if result.returncode != 0:
            raise ReqError(
                f"Error: git worktree add failed: {result.stderr.strip()}", 1
            )
    except FileNotFoundError as exc:
        raise ReqError("Error: git is not available on PATH.", 3) from exc
    except subprocess.TimeoutExpired as exc:
        raise ReqError("Error: git worktree add timed out.", 3) from exc
    created_worktree = True
    created_branch = True

    try:
        # SRS-335/SRS-664: copy only contained --prj-base/.venv and
        # --prj-base/node_modules into the worktree preserving relative path.
        for seed_name in (".venv", "node_modules"):
            prj_seed = prj_base / seed_name
            if prj_seed.is_dir():
                rel_seed = rel_prj / seed_name
                dst_seed = wt_dest / rel_seed
                if not dst_seed.is_dir():
                    dst_seed.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(
                        str(prj_seed),
                        str(dst_seed),
                        symlinks=True,
                        ignore_dangling_symlinks=True,
                    )
    except (OSError, ReqError) as exc:
        _rollback_worktree_create(
            git_path,
            wt_dest,
            wt_name,
            remove_worktree=created_worktree,
            delete_branch=created_branch,
        )
        raise ReqError(
            f"ERROR: Unable to finalize worktree creation for {wt_name}.",
            1,
        ) from exc

    if getattr(args, "as_json", False):
        try:
            head_proc = subprocess.run(  # nosec B603 B607
                ["git", "rev-parse", "HEAD"],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(wt_dest),
                timeout=10,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            raise ReqError("Error: unable to resolve created worktree HEAD.", 3) from exc
        if head_proc.returncode != 0:
            raise ReqError("Error: unable to resolve created worktree HEAD.", 3)
        wt_git_resolved = wt_dest.resolve()
        wt_prj_resolved = (wt_git_resolved / rel_prj).resolve()
        payload = {
            "schema_version": 1,
            "wt_name": wt_name,
            "git_base": str(git_path),
            "prj_base": str(prj_base),
            "wt_git_base": str(wt_git_resolved),
            "wt_prj_base": str(wt_prj_resolved),
            "rel_prj_path": rel_prj.as_posix(),
            "branch": wt_name,
            "base_commit": head_proc.stdout.strip(),
        }
        print(json.dumps(payload, indent=2))


def run_git_wt_delete(args: Namespace) -> None:
    """!
    @brief Execute git-wt-delete: remove a validated git worktree and branch by exact name.
    @details Validates `WT_NAME` first, queries parsed porcelain worktree records without
      swallowing errors, resolves the main worktree root from record 0 (preserving linked-
      worktree invocation), refuses deleting the main worktree, requires checked-out branch
      `refs/heads/<WT_NAME>` when removing a worktree, verifies branch existence fail-closed
      via `git show-ref`, and never executes `git branch -D` if `git worktree remove` fails.
    @param args {Namespace} Parsed CLI namespace.
    @return {None} Function return value.
    @throws {ReqError} On invalid name, branch mismatch, main-worktree target, or git failure.
    @satisfies SRS-326, SRS-327, SRS-328, SRS-332, SRS-391, SRS-397, SRS-814
    """
    wt_name: str = args.git_wt_delete
    if not validate_wt_name(wt_name):
        msg = f"ERROR: Invalid worktree/branch name: {wt_name}."
        print(msg)
        raise ReqError(msg, 1)
    git_path = _require_git_base(args)
    worktrees = _list_git_worktrees(git_path)
    if not worktrees:
        raise ReqError("Error: unable to query git worktree list.", 3)
    main_git_path: Path = worktrees[0]["path"]
    parent_path = main_git_path.parent
    wt_path = (parent_path / wt_name).resolve()

    if wt_path == main_git_path:
        msg = f"ERROR: Refusing to delete main worktree: {wt_name}."
        print(msg)
        raise ReqError(msg, 1)

    wt_record = next((rec for rec in worktrees if rec["path"] == wt_path), None)
    wt_exists = wt_record is not None
    expected_branch_ref = f"refs/heads/{wt_name}"
    if wt_record is not None and wt_record.get("branch") != expected_branch_ref:
        actual_ref = wt_record.get("branch") or "detached HEAD"
        msg = (
            f"ERROR: Worktree '{wt_path}' is checked out on '{actual_ref}', "
            f"expected '{expected_branch_ref}'."
        )
        print(msg)
        raise ReqError(msg, 1)

    branch_exists = _git_branch_exists(main_git_path, wt_name)
    if not branch_exists and not wt_exists:
        msg = f"ERROR: Invalid worktree or branch name: {wt_name}."
        print(msg)
        raise ReqError(msg, 1)

    # SRS-328/SRS-332: force-remove exact worktree first; NEVER run `git branch -D` if removal fails.
    if wt_exists:
        try:
            r1 = subprocess.run(  # nosec B603 B607
                ["git", "worktree", "remove", str(wt_path), "--force"],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(main_git_path),
                timeout=30,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            msg = f"ERROR: Unable to remove worktree or branch {wt_name}."
            print(msg)
            raise ReqError(msg, 1) from exc
        if r1.returncode != 0:
            msg = f"ERROR: Unable to remove worktree or branch {wt_name}."
            print(msg)
            raise ReqError(msg, 1)

    if branch_exists:
        try:
            r2 = subprocess.run(  # nosec B603 B607
                ["git", "branch", "-D", wt_name],
                check=False,
                capture_output=True,
                text=True,
                cwd=str(main_git_path),
                timeout=10,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
            msg = f"ERROR: Unable to remove worktree or branch {wt_name}."
            print(msg)
            raise ReqError(msg, 1) from exc
        if r2.returncode != 0:
            msg = f"ERROR: Unable to remove worktree or branch {wt_name}."
            print(msg)
            raise ReqError(msg, 1)


def run_files_tokens(files: list[str]) -> None:
    """!
    @brief Execute files-tokens: count tokens for arbitrary files.
    @details Implements the run_files_tokens function behavior with deterministic control flow.
    @param files Input parameter `files`.
    @return {None} Function return value.
    @satisfies SRS-408
    """
    from .token_counter import count_files_metrics, format_pack_summary

    valid_files = []
    for f in files:
        if not os.path.isfile(f):
            print(f"  Warning: skipping (not found): {f}", file=sys.stderr)
        else:
            valid_files.append(f)

    if not valid_files:
        raise ReqError("Error: no valid files provided.", 1)

    results = count_files_metrics(valid_files)
    print(format_pack_summary(results))


def run_files_summarize(files: list[str]) -> None:
    """!
    @brief Execute files-summarize: generate markdown for arbitrary files.
    @details Implements the run_files_summarize function behavior with fail-closed error
      mapping from `generate_markdown` to `ReqError(..., 1)` (SRS-709).
    @param files Input parameter `files`.
    @return {None} Function return value.
    @throws {ReqError} Exit 1 when no valid files are processed or any source file fails read/analysis.
    @satisfies SRS-234, SRS-408, SRS-709
    """
    from .generate_markdown import generate_markdown

    try:
        md = generate_markdown(
            files,
            verbose=VERBOSE,
            output_base=Path.cwd().resolve(),
        )
    except ValueError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    print(md)


def run_files_compress(files: list[str]) -> None:
    """!
    @brief Execute files-compress: compress arbitrary files with line-numbered output.
        @param files {List[str]} List of source file paths to compress.
        @details Renders output header paths relative to current working directory. Line numbers are always emitted (SRS-605); no line-number option exists (SRS-606).
    @return {None} Function return value.
    @satisfies SRS-408, SRS-605, SRS-606
    """
    from .compress_files import compress_files

    output = compress_files(
        files,
        verbose=VERBOSE,
        output_base=Path.cwd().resolve(),
    )
    print(output)


def run_files_find(args_list: list[str]) -> None:
    """!
    @brief Execute files-find: find constructs in arbitrary files with as-is line-numbered extracts.
        @param args_list {List[str]} Combined list: [TAG, PATTERN, FILE1, FILE2, ...].
    @details Line numbers are always emitted (SRS-605); extracted code is copied as-is without comment stripping (SRS-609).
    @return {None} Function return value.
    @satisfies SRS-236, SRS-408, SRS-605, SRS-609
    """
    from .find_constructs import find_constructs_in_files

    if len(args_list) < 3:
        raise ReqError(
            "Error: files-find requires at least TAG, PATTERN, and one FILE.", 1
        )

    tag_filter = args_list[0]
    pattern = args_list[1]
    files = args_list[2:]

    output = find_constructs_in_files(
        files,
        tag_filter,
        pattern,
        verbose=VERBOSE,
    )
    print(output)


def run_summarize(args: Namespace) -> None:
    """!
    @brief Execute summarize: generate markdown for project source files.
    @details Resolves the mandatory ``--prj-base`` project base and the configured ``src-dir``
    entries, selects strictly contained supported source files via `project_files`, and prints
    the files-structure section followed by generated references markdown. When the selection is
    empty, prints the canonical neutral :data:`EMPTY_REFERENCES_DIRECTIVE` status payload
    without system-directive override wrappers and exits 0 (SRS-581, SRS-582). Fails closed with
    `ReqError(..., 1)` when any source file fails read/analysis (SRS-709). Complexity: O(F)
    file analysis over F selected files. Side effects: stdout writes.
    @param args {Namespace} Parsed CLI namespace carrying the mandatory ``--prj-base`` value.
    @return {None} Function return value.
    @throws {ReqError} Raised when ``--prj-base`` is absent, a configured directory value is
      invalid/uncontained, Git scanning fails, or any selected source file fails read/analysis.
    @satisfies SRS-177, SRS-180, SRS-181, SRS-235, SRS-392, SRS-396, SRS-408, SRS-581, SRS-582, SRS-709
    """
    from .generate_markdown import generate_markdown

    project_base, src_dirs = _resolve_project_src_dirs(args)
    files = _collect_source_files(src_dirs, project_base)
    if not files:
        print(EMPTY_REFERENCES_DIRECTIVE)
        return
    detail_mode = getattr(args, "detail", "full") or "full"
    trace_index = bool(getattr(args, "trace_index", False))
    try:
        md = generate_markdown(
            files,
            verbose=VERBOSE,
            output_base=project_base,
            detail=detail_mode,
            include_traceability_index=trace_index,
        )
    except ValueError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    files_structure = _format_files_structure_markdown(files, project_base)
    print(f"{files_structure}\n\n{md}")


def run_references(args: Namespace) -> None:
    """!
    @brief Execute references: run summarize and atomically replace REFERENCES.md with its output.
    @details Validates `--prj-base`, configured `docs-dir` containment and existence (exit 5
      on invalid/escaping/missing/symlink/file `docs-dir`), and rejects symlink or directory
      `REFERENCES.md` targets (SRS-392, SRS-706). Completes the fail-closed `summarize`
      pipeline via :func:`run_summarize` before touching disk (SRS-705, SRS-709), then writes
      atomically to a temporary file inside the target `docs-dir`, flushes and `os.fsync`s,
      and atomically replaces `REFERENCES.md` via `os.replace` with temporary-file cleanup on
      any error (SRS-706, SRS-709). Prints literal `success` only after atomic replacement
      succeeds (SRS-707, SRS-708). Complexity: O(F) file analysis plus O(P) atomic write.
      Side effects: atomic `REFERENCES.md` replacement and one stdout line on success.
    @param args {Namespace} Parsed CLI namespace carrying the mandatory `--prj-base` value.
    @return {None} Function return value.
    @throws {ReqError} Exit 5 on invalid/escaping/missing `docs-dir`; exit 1/11 on symlink or
      directory target, invalid config, scan failure, unreadable source file, or write failure.
    @satisfies SRS-392, SRS-705, SRS-706, SRS-707, SRS-708, SRS-709
    """
    project_base = _resolve_project_base(args)
    resolved_base = project_base.resolve()
    raw_payload = _read_project_payload(project_base)
    docs_dir_raw = raw_payload.get("docs-dir", DEFAULT_DOCS_DIR)
    if not isinstance(docs_dir_raw, str):
        load_config(project_base)
    ensure_doc_directory(str(docs_dir_raw), project_base)
    try:
        docs_root = resolve_contained_path(
            resolved_base,
            str(docs_dir_raw),
            label="--docs-dir",
            allow_project_root=True,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 5) from exc
    rel_docs = docs_root.relative_to(resolved_base).as_posix()
    references_rel = (
        "REFERENCES.md" if rel_docs in {"", "."} else f"{rel_docs}/REFERENCES.md"
    )
    try:
        references_path = resolve_contained_path(
            resolved_base,
            references_rel,
            label="REFERENCES.md",
            allow_project_root=False,
            reject_target_symlink=True,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if references_path.exists() and references_path.is_dir():
        raise ReqError(
            f"Error: REFERENCES.md target '{references_path}' is a directory, not a file.",
            1,
        )

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_summarize(args)
    payload = buffer.getvalue()

    if references_path.is_symlink():
        raise ReqError(
            f"Error: REFERENCES.md target '{references_path}' must not be a symlink.",
            1,
        )
    if references_path.exists() and references_path.is_dir():
        raise ReqError(
            f"Error: REFERENCES.md target '{references_path}' is a directory, not a file.",
            1,
        )

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=references_path.parent,
            prefix=".REFERENCES.md.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(payload)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, references_path)
        tmp_path = None
    except OSError as e:
        raise ReqError(f"Error: failed to write REFERENCES.md: {e}", 1) from e
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
    print("success")


def run_compress_cmd(args: Namespace) -> None:
    """!
    @brief Execute compress: compress project source files.
        @param args Parsed CLI arguments namespace.
    @details Implements the run_compress_cmd function behavior with deterministic control flow.
    @return {None} Function return value.
    @satisfies SRS-179, SRS-180, SRS-181, SRS-396, SRS-408
    """
    from .compress_files import compress_files

    project_base, src_dirs = _resolve_project_src_dirs(args)
    files = _collect_source_files(src_dirs, project_base)
    if not files:
        raise ReqError("Error: no source files found in configured directories.", 1)
    output = compress_files(
        files,
        verbose=VERBOSE,
        output_base=project_base,
    )
    print(output)


def run_find(args: Namespace) -> None:
    """!
    @brief Execute find: find constructs in project source files.
        @param args Parsed CLI arguments namespace.
        @throws ReqError If no source files found or no constructs match criteria with available TAGs listing.
    @details Implements the run_find function behavior with deterministic control flow.
    @return {None} Function return value.
    @satisfies SRS-180, SRS-237, SRS-396, SRS-408
    """
    from .find_constructs import find_constructs_in_files

    project_base, src_dirs = _resolve_project_src_dirs(args)
    files = _collect_source_files(src_dirs, project_base)
    if not files:
        raise ReqError("Error: no source files found in configured directories.", 1)

    # args.find is a list [TAG, PATTERN]
    tag_filter, pattern = args.find
    try:
        output = find_constructs_in_files(
            files,
            tag_filter,
            pattern,
            verbose=VERBOSE,
            output_base=project_base,
        )
        print(output)
    except ValueError as e:
        raise ReqError(str(e), 1)


def run_tokens(args: Namespace) -> None:
    """! @brief Execute tokens on the canonical documentation files in --docs-dir.
    @param args Parsed CLI arguments namespace.
    @return None.
    @exception ReqError Raised when no canonical documentation file exists in configured docs-dir.
    @details Uses the mandatory `--prj-base` project base joined with the docs-dir value
      from `<prj-base>/.usereq.conf` (SRS-359 default when absent), selects only
      REQUIREMENTS.md/WORKFLOW.md/REFERENCES.md as direct regular files in fixed order, and
      delegates summary rendering to run_files_tokens.
    @satisfies SRS-387, SRS-392, SRS-396, SRS-408, SRS-388, SRS-771
    """
    project_base = _resolve_project_base(args)
    resolved_base = project_base.resolve()
    config = load_config(project_base)
    docs_dir_value = str(config["docs-dir"])
    ensure_doc_directory(docs_dir_value, project_base)
    try:
        docs_dir = resolve_contained_path(
            resolved_base,
            docs_dir_value,
            label="--docs-dir",
            allow_project_root=True,
            reject_target_symlink=False,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 5) from exc
    rel_docs = docs_dir.relative_to(resolved_base).as_posix()
    canonical_names = ("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md")
    files: list[str] = []
    for name in canonical_names:
        rel_doc = name if rel_docs in {"", "."} else f"{rel_docs}/{name}"
        try:
            candidate_path = resolve_contained_path(
                resolved_base,
                rel_doc,
                label=name,
                allow_project_root=False,
                reject_target_symlink=False,
            )
        except ProjectScanError as exc:
            raise ReqError(f"Error: {exc}", 1) from exc
        if candidate_path.is_file():
            files.append(str(candidate_path))
    if not files:
        raise ReqError("Error: no canonical docs files found in --docs-dir.", 1)
    run_files_tokens(files)


def _format_static_check_entry_spec(entry: Mapping[str, Any]) -> str:
    """!
    @brief Format one static-check entry into a disambiguated command specification string.
    @details Combines the `cmd` token with all stored `params` tokens separated by spaces
      so repeated `cmd` entries within the same language (e.g. `cargo clippy ...` vs
      `cargo geiger ...`) remain uniquely identifiable in structured JSON output.
      Complexity: O(P) over P params. Side effects: none.
    @param entry {Mapping[str, Any]} Static-check entry mapping (`cmd`, optional `params`).
    @return {str} Disambiguated checker specification string.
    @satisfies SRS-815
    """
    cmd_name = str(entry.get("cmd", "")).strip()
    params = entry.get("params")
    if isinstance(params, list) and params:
        return " ".join([cmd_name, *(str(p) for p in params)])
    return cmd_name


def _ensure_language_state(
    lang_states: dict[str, dict[str, Any]],
    lang: str,
    lang_cfg: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """!
    @brief Initialize or return the structured per-language tracking record for JSON output.
    @param lang_states {dict[str, dict[str, Any]]} Mutable map keyed by canonical language.
    @param lang {str} Canonical language name.
    @param lang_cfg {Mapping[str, Any] | None} Effective per-language static-check config.
    @return {dict[str, Any]} Mutable tracking state for `lang`.
    @satisfies SRS-815, SRS-816
    """
    state = lang_states.get(lang)
    if state is not None:
        return state
    enabled = bool(lang_cfg and lang_cfg.get("enabled") == "enable")
    configured: list[str] = []
    if lang_cfg:
        for entry in lang_cfg.get("checkers", []):
            spec = _format_static_check_entry_spec(entry)
            if spec and spec not in configured:
                configured.append(spec)
    state = {
        "enabled": enabled,
        "selected_file_count": 0,
        "configured_checkers": configured,
        "available_checkers": [],
        "unavailable_checkers": [],
        "executed_checker_count": 0,
        "invocations": [],
    }
    lang_states[lang] = state
    return state


def _append_unique(items: list[str], value: str) -> None:
    """!
    @brief Append `value` to `items` if non-empty and not already present.
    @param items {list[str]} Target list.
    @param value {str} Value to append.
    @return {None} Function return value.
    @satisfies SRS-815
    """
    if value and value not in items:
        items.append(value)


def _record_checker_invocations(
    lang_states: dict[str, dict[str, Any]],
    lang: str,
    entry: Mapping[str, Any],
    entry_records: list[dict[str, Any]],
) -> None:
    """!
    @brief Tag structured execution records with disambiguated checker spec and attach to language state.
    @param lang_states {dict[str, dict[str, Any]]} Per-language state map.
    @param lang {str} Canonical language name.
    @param entry {Mapping[str, Any]} Static-check entry that produced `entry_records`.
    @param entry_records {list[dict[str, Any]]} Records populated by `StaticCheckBase._execute`.
    @return {None} Function return value.
    @satisfies SRS-815
    """
    checker_spec = _format_static_check_entry_spec(entry)
    state = lang_states[lang]
    for rec in entry_records:
        enriched = dict(rec)
        enriched["checker"] = checker_spec
        state["invocations"].append(enriched)
    state["executed_checker_count"] = len(state["invocations"])


def _build_static_check_json_payload(
    *,
    command: str,
    project_base: Path,
    filters: dict[str, Any],
    candidate_file_count: int,
    selected_file_count: int,
    lang_states: dict[str, dict[str, Any]],
    reasons: list[str],
) -> tuple[dict[str, Any], int]:
    """!
    @brief Assemble schema-v1 static-check JSON payload and enforce the 5-state exit matrix.
    @details Enforces `NO_SOURCE_CODE_DETECTED` (exit 0), `EMPTY_SELECTION` (exit 0),
      `FAIL` (exit 1), `INCOMPLETE` (exit 2 whenever selected files exist and any selected
      language runs zero checkers), and `PASS` (exit 0). Complexity: O(L log L + I).
      Side effects: none.
    @param command {str} Invoked command name (`static-check` or `files-static-check`).
    @param project_base {Path} Resolved project base path.
    @param filters {dict[str, Any]} Applied filter metadata (`changed`, `since`, `lang`, `explicit_files`).
    @param candidate_file_count {int} Unfiltered candidate file count.
    @param selected_file_count {int} Selected source/test file count after filters.
    @param lang_states {dict[str, dict[str, Any]]} Per-language execution states.
    @param reasons {list[str]} Diagnostic reason messages.
    @return {tuple[dict[str, Any], int]} Tuple `(payload, effective_exit_code)`.
    @satisfies SRS-815, SRS-816
    """
    ordered_languages = {lang: lang_states[lang] for lang in sorted(lang_states)}
    all_invocations: list[dict[str, Any]] = []
    for state in ordered_languages.values():
        state["executed_checker_count"] = len(state["invocations"])
        all_invocations.extend(state["invocations"])

    executed_checker_count = len(all_invocations)
    final_reasons = list(reasons)

    if command == "static-check" and candidate_file_count == 0:
        status = "NO_SOURCE_CODE_DETECTED"
        raw_exit_code = 0
        effective_exit_code = 0
        if not final_reasons:
            final_reasons.append("No supported source or test files detected in project.")
    elif selected_file_count == 0:
        status = "EMPTY_SELECTION"
        raw_exit_code = 0
        effective_exit_code = 0
        if not final_reasons:
            final_reasons.append("No supported source files matched static-check selection.")
    else:
        failed_invocations = [inv for inv in all_invocations if not inv["passed"]]
        nonzero_raw_codes = [
            int(inv["raw_exit_code"])
            for inv in all_invocations
            if int(inv["raw_exit_code"]) != 0
        ]
        incomplete_langs: list[str] = []
        for lang, state in ordered_languages.items():
            if state["selected_file_count"] > 0 and state["executed_checker_count"] == 0:
                incomplete_langs.append(lang)
                if not state["enabled"]:
                    _append_unique(
                        final_reasons,
                        f"Language '{lang}' is disabled for static-check.",
                    )
                elif not state["configured_checkers"]:
                    _append_unique(
                        final_reasons,
                        f"Language '{lang}' has no configured static checkers.",
                    )
                else:
                    _append_unique(
                        final_reasons,
                        f"Language '{lang}' ran zero available static checkers.",
                    )

        if failed_invocations:
            status = "FAIL"
            raw_exit_code = nonzero_raw_codes[0] if nonzero_raw_codes else 1
            effective_exit_code = 1
        elif incomplete_langs:
            status = "INCOMPLETE"
            raw_exit_code = 0
            effective_exit_code = 2
        else:
            status = "PASS"
            raw_exit_code = nonzero_raw_codes[0] if nonzero_raw_codes else 0
            effective_exit_code = 0

    payload: dict[str, Any] = {
        "schema_version": 1,
        "command": command,
        "status": status,
        "prj_base": str(project_base.resolve()),
        "filters": filters,
        "candidate_file_count": candidate_file_count,
        "selected_file_count": selected_file_count,
        "executed_checker_count": executed_checker_count,
        "languages": ordered_languages,
        "reasons": final_reasons,
        "raw_exit_code": raw_exit_code,
        "effective_exit_code": effective_exit_code,
    }
    return payload, effective_exit_code


def run_files_static_check_cmd(
    files: list[str],
    args: Namespace,
    *,
    _command_name: str = "files-static-check",
    _candidate_file_count: int | None = None,
    _filters_override: dict[str, Any] | None = None,
) -> int:
    """!
    @brief Execute `files-static-check`: run static analysis on an explicit file list.
    @details Loads effective static-check configuration from `<prj-base>/.usereq.conf`
      merged over packaged SRS-424 defaults (SRS-254, SRS-424, SRS-771). For each valid
      file, resolves language via `STATIC_CHECK_EXT_TO_LANG`, skips disabled languages
      silently (SRS-783), probes executable availability before dispatch-mode selection
      (emitting at most one stderr skip warning per unavailable checker per run, SRS-428,
      SRS-795), deduplicates `scan-by-crate` entries once per run from `--prj-base`
      (SRS-632, SRS-785), batches `scan-by-config` entries into one SRS-654 fallback
      invocation carrying effective `config-fallback-args` (SRS-591, SRS-653, SRS-654),
      and dispatches remaining entries (ignoring `scan-by-dir`) per explicit file
      (SRS-253, SRS-591). When `--json` is set, emits one `schema_version: 1` JSON object
      enforcing the 5-state status/exit-code contract (`SRS-815`, `SRS-816`) while leaving
      text mode unchanged. Complexity: O(F * C) plus external checker execution. Side
      effects: stdout blocks or JSON, stderr warnings, external subprocesses.
    @param files {list[str]} Raw file paths supplied by the caller.
    @param args {Namespace} Parsed CLI namespace with mandatory `--prj-base`.
    @param _command_name {str} Internal command label preserved when delegated from `static-check`.
    @param _candidate_file_count {int | None} Internal unfiltered candidate count preserved on delegation.
    @param _filters_override {dict[str, Any] | None} Internal filters dict preserved on delegation.
    @return {int} Exit code: 0 on pass/empty, 1 on fail, 2 on INCOMPLETE in `--json` mode.
    @satisfies SRS-253, SRS-254, SRS-255, SRS-396, SRS-408, SRS-428, SRS-591, SRS-632, SRS-653, SRS-654, SRS-673, SRS-674, SRS-783, SRS-785, SRS-795, SRS-815, SRS-816
    """
    from .static_check import (
        STATIC_CHECK_EXT_TO_LANG,
        dispatch_static_check_fallback_files,
        dispatch_static_check_for_crate,
        dispatch_static_check_for_file,
        entry_config_scan_spec,
        entry_scan_by_crate,
        is_static_check_entry_available,
    )

    project_base = _require_prj_base(args)
    as_json = bool(getattr(args, "as_json", False))
    sc_config = load_static_check_from_config(project_base)

    fixture_roots: list[str] = ["tests/fixtures"]
    try:
        full_cfg = load_full_config(project_base)
        tests_dir_val = full_cfg.get("tests-dir", DEFAULT_TESTS_DIR)
        if isinstance(tests_dir_val, str) and normalize_relative_dir(tests_dir_val):
            normalized_tests = normalize_relative_dir(tests_dir_val)
            tests_dir_rel = normalize_relative_dir(
                make_relative_if_contains_project(normalized_tests, project_base)
            )
            configured_root = (
                "fixtures" if tests_dir_rel in {"", "."} else f"{tests_dir_rel}/fixtures"
            )
            if configured_root not in fixture_roots:
                fixture_roots.append(configured_root)
    except ReqError:
        pass
    existing_fixture_roots: list[str] = [
        fixture_root
        for fixture_root in fixture_roots
        if (project_base / fixture_root).is_dir()
    ]

    overall = 0
    warned_unavailable: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    crate_entries: list[tuple[str, dict[str, Any]]] = []
    seen_crate_identities: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    fallback_buckets: dict[
        tuple[str, str, str | None, tuple[str, ...]], dict[str, Any]
    ] = {}
    fallback_order: list[tuple[str, str, str | None, tuple[str, ...]]] = []

    lang_states: dict[str, dict[str, Any]] = {}
    reasons: list[str] = []
    selected_file_count = 0

    for raw_path in files:
        p = Path(raw_path)
        if not p.is_file():
            if as_json:
                _append_unique(
                    reasons,
                    f"Skipping (not found or not a file): {raw_path}",
                )
            else:
                print(
                    f"  Warning: skipping (not found or not a file): {raw_path}",
                    file=sys.stderr,
                )
            continue
        filepath = str(p.resolve())
        ext = p.suffix.lower()
        lang = STATIC_CHECK_EXT_TO_LANG.get(ext)
        if not lang:
            vlog(f"Skipping {raw_path}: no language mapping for extension '{ext}'")
            continue
        selected_file_count += 1
        lang_cfg = sc_config.get(lang)
        lang_state = _ensure_language_state(lang_states, lang, lang_cfg)
        lang_state["selected_file_count"] += 1
        if not lang_cfg:
            vlog(f"Skipping {raw_path}: no static-check config for language '{lang}'")
            continue
        if lang_cfg.get("enabled") != "enable":
            vlog(f"Skipping {raw_path}: static-check disabled for language '{lang}'")
            continue
        for lang_config in lang_cfg.get("checkers", []):
            identity = _static_check_entry_identity(lang, lang_config)
            checker_spec = _format_static_check_entry_spec(lang_config)
            if not is_static_check_entry_available(lang_config, project_base):
                _append_unique(lang_state["unavailable_checkers"], checker_spec)
                if identity not in warned_unavailable:
                    warned_unavailable.add(identity)
                    cmd_name = str(lang_config.get("cmd", "")).strip()
                    if as_json:
                        _append_unique(
                            reasons,
                            f"Unavailable static checker '{checker_spec or cmd_name}' for language '{lang}'.",
                        )
                    else:
                        print(
                            f"  Warning: skipping unavailable static checker '{cmd_name}' "
                            f"for language '{lang}'.",
                            file=sys.stderr,
                        )
                continue
            _append_unique(lang_state["available_checkers"], checker_spec)
            if entry_scan_by_crate(lang_config):
                if identity not in seen_crate_identities:
                    seen_crate_identities.add(identity)
                    crate_entries.append((lang, lang_config))
                continue
            if entry_config_scan_spec(lang_config) is not None:
                bucket = fallback_buckets.get(identity)
                if bucket is None:
                    fallback_buckets[identity] = {
                        "language": lang,
                        "entry": lang_config,
                        "files": [filepath],
                    }
                    fallback_order.append(identity)
                else:
                    bucket["files"].append(filepath)
                continue
            entry_records: list[dict[str, Any]] | None = [] if as_json else None
            rc = dispatch_static_check_for_file(
                filepath,
                lang_config,
                report_commands=True,
                project_base=project_base,
                records=entry_records,
            )
            if entry_records is not None:
                _record_checker_invocations(lang_states, lang, lang_config, entry_records)
            if rc != 0:
                overall = 1
    for lang, lang_config in crate_entries:
        entry_records = [] if as_json else None
        rc = dispatch_static_check_for_crate(
            lang_config,
            report_commands=True,
            project_base=project_base,
            exclude_dirs=existing_fixture_roots,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(lang_states, lang, lang_config, entry_records)
        if rc != 0:
            overall = 1
    for entry_identity in fallback_order:
        bucket = fallback_buckets[entry_identity]
        entry_records = [] if as_json else None
        rc = dispatch_static_check_fallback_files(
            bucket["files"],
            bucket["entry"],
            report_commands=True,
            project_base=project_base,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(
                lang_states, str(bucket["language"]), bucket["entry"], entry_records
            )
        if rc != 0:
            overall = 1

    if as_json:
        filters_payload = (
            _filters_override
            if _filters_override is not None
            else {
                "changed": False,
                "since": None,
                "lang": [],
                "explicit_files": list(files),
            }
        )
        candidate_count = (
            _candidate_file_count if _candidate_file_count is not None else len(files)
        )
        payload, effective_exit = _build_static_check_json_payload(
            command=_command_name,
            project_base=project_base,
            filters=filters_payload,
            candidate_file_count=candidate_count,
            selected_file_count=selected_file_count,
            lang_states=lang_states,
            reasons=reasons,
        )
        print(json.dumps(payload, indent=2))
        return effective_exit
    return overall


def run_project_static_check_cmd(args: Namespace) -> int:
    """!
    @brief Execute `static-check`: run static analysis on project source and test files.
    @details Collects files from configured `src-dir` directories plus `tests-dir`
      (SRS-256, SRS-336), excludes `tests/fixtures` and `<tests-dir>/fixtures`, and emits
      `EMPTY_STATIC_CHECK_DIRECTIVE` with exit 0 when zero supported files remain
      (SRS-614..SRS-617). Probes executable availability before mode selection (emitting at
      most one stderr skip warning per unavailable checker per run, SRS-428, SRS-795),
      routes each available checker by descending priority `scan-by-config` >
      `scan-by-crate` > `scan-by-dir` > `scan-by-file` (SRS-655), and executes blocks in
      order: per-file, `scan-by-dir` (one multi-root invocation from `--prj-base` with
      project-relative fixture exclusions, SRS-588..SRS-590, SRS-702, SRS-703),
      `scan-by-crate` (from `--prj-base` with fixture-root evidence filtering, SRS-632,
      SRS-785, SRS-792), `scan-by-config` (from `--prj-base`, SRS-649..SRS-652, SRS-786,
      SRS-793), and `scan-by-config` batched fallbacks (with availability-gated stderr
      warning, SRS-653, SRS-654, SRS-794, SRS-796). When `--json` is set, emits one
      `schema_version: 1` JSON object enforcing the 5-state status/exit-code contract
      (`SRS-815`, `SRS-816`) while leaving text mode unchanged. Complexity: O(F * C + D)
      plus external checker cost. Side effects: stdout blocks or JSON, stderr warnings,
      external subprocesses.
    @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
    @return {int} Exit code: 0 on pass/empty, 1 on fail, 2 on INCOMPLETE in `--json` mode.
    @throws {ReqError} Raised when `--prj-base` or configuration is invalid.
    @satisfies SRS-256, SRS-257, SRS-336, SRS-396, SRS-408, SRS-428, SRS-584, SRS-585, SRS-587, SRS-588, SRS-589, SRS-590, SRS-592, SRS-614, SRS-615, SRS-616, SRS-617, SRS-632, SRS-634, SRS-646, SRS-647, SRS-649, SRS-650, SRS-651, SRS-652, SRS-653, SRS-654, SRS-655, SRS-673, SRS-674, SRS-702, SRS-703, SRS-783, SRS-785, SRS-786, SRS-792, SRS-793, SRS-794, SRS-795, SRS-796, SRS-812, SRS-815, SRS-816
    """
    from .static_check import (
        STATIC_CHECK_EXT_TO_LANG,
        dispatch_static_check_config_file,
        dispatch_static_check_fallback_files,
        dispatch_static_check_for_crate,
        dispatch_static_check_for_directories,
        dispatch_static_check_for_file,
        entry_config_scan_allows,
        entry_config_scan_spec,
        entry_scan_by_crate,
        entry_scan_by_dir,
        is_static_check_entry_available,
    )

    project_base, src_dirs = _resolve_project_src_dirs(args)
    as_json = bool(getattr(args, "as_json", False))
    sc_config = load_static_check_from_config(project_base)
    selection_dirs = list(src_dirs)
    tests_dir_rel: str | None = None

    # SRS-336: append tests-dir to file selection; skip silently if missing/invalid
    try:
        full_cfg = load_full_config(project_base)
        tests_dir_val = full_cfg.get("tests-dir", DEFAULT_TESTS_DIR)
        if isinstance(tests_dir_val, str) and normalize_relative_dir(tests_dir_val):
            normalized_tests = normalize_relative_dir(tests_dir_val)
            selection_dirs.append(normalized_tests)
            tests_dir_rel = normalize_relative_dir(
                make_relative_if_contains_project(normalized_tests, project_base)
            )
    except ReqError:
        pass

    fixture_roots: list[str] = ["tests/fixtures"]
    if tests_dir_rel is not None:
        configured_root = (
            "fixtures" if tests_dir_rel in {"", "."} else f"{tests_dir_rel}/fixtures"
        )
        if configured_root not in fixture_roots:
            fixture_roots.append(configured_root)

    files = _collect_source_files(selection_dirs, project_base)
    resolved_base = project_base.resolve()
    filtered_files: list[str] = []
    for filepath in files:
        try:
            rel_posix = Path(filepath).resolve().relative_to(resolved_base).as_posix()
        except ValueError:
            continue
        should_skip = False
        for fixture_root in fixture_roots:
            fixture_prefix = f"{fixture_root}/"
            if rel_posix == fixture_root or rel_posix.startswith(fixture_prefix):
                should_skip = True
                break
        if should_skip:
            continue
        filtered_files.append(filepath)
    files = filtered_files
    candidate_file_count = len(files)

    # Optional incremental filtering: --changed / --since <ref> and --lang <LANG>
    changed_only = bool(getattr(args, "changed", False))
    since_ref = getattr(args, "since", None)
    requested_langs_raw = getattr(args, "lang", None) or []

    # Validate --lang up front so invalid language names fail consistently even when
    # no candidate files exist, while keeping SRS-614 empty-project behavior intact.
    allowed_langs_sorted: list[str] = []

    # SRS-614..SRS-616: emit neutral NO_SOURCE_CODE_DETECTED payload ONLY when the
    # unfiltered project contains zero supported source/test files.
    if not files:
        if as_json:
            filters_payload = {
                "changed": changed_only,
                "since": since_ref,
                "lang": [str(tok) for tok in requested_langs_raw],
                "explicit_files": [],
            }
            payload, effective_exit = _build_static_check_json_payload(
                command="static-check",
                project_base=project_base,
                filters=filters_payload,
                candidate_file_count=0,
                selected_file_count=0,
                lang_states={},
                reasons=["No supported source or test files detected in project."],
            )
            print(json.dumps(payload, indent=2))
            return effective_exit
        print(EMPTY_STATIC_CHECK_DIRECTIVE)
        return 0

    if requested_langs_raw:
        from .static_check import STATIC_CHECK_LANG_CANONICAL

        allowed_langs: set[str] = set()
        for tok in requested_langs_raw:
            canonical = STATIC_CHECK_LANG_CANONICAL.get(str(tok).strip().lower())
            if canonical is None:
                raise ReqError(f"Error: unknown language '{tok}' for --lang.", 1)
            allowed_langs.add(canonical)
        allowed_langs_sorted = sorted(allowed_langs)
        files = [
            fp
            for fp in files
            if STATIC_CHECK_EXT_TO_LANG.get(Path(fp).suffix.lower()) in allowed_langs
        ]
        if not files:
            langs_display = ", ".join(allowed_langs_sorted)
            if as_json:
                filters_payload = {
                    "changed": changed_only,
                    "since": since_ref,
                    "lang": allowed_langs_sorted,
                    "explicit_files": [],
                }
                payload, effective_exit = _build_static_check_json_payload(
                    command="static-check",
                    project_base=project_base,
                    filters=filters_payload,
                    candidate_file_count=candidate_file_count,
                    selected_file_count=0,
                    lang_states={},
                    reasons=[f"No source files matched --lang filter ({langs_display})."],
                )
                print(json.dumps(payload, indent=2))
                return effective_exit
            print(f"No source files matched --lang filter ({langs_display}).")
            return 0

    filters_payload = {
        "changed": changed_only,
        "since": since_ref,
        "lang": allowed_langs_sorted,
        "explicit_files": [],
    }

    incremental_mode = changed_only or (since_ref is not None)
    if incremental_mode:
        changed_paths = _collect_git_changed_files(project_base, since_ref=since_ref)
        files = [fp for fp in files if str(Path(fp).resolve()) in changed_paths]
        if not files:
            if as_json:
                payload, effective_exit = _build_static_check_json_payload(
                    command="static-check",
                    project_base=project_base,
                    filters=filters_payload,
                    candidate_file_count=candidate_file_count,
                    selected_file_count=0,
                    lang_states={},
                    reasons=["No changed source files matched static-check selection."],
                )
                print(json.dumps(payload, indent=2))
                return effective_exit
            print("No changed source files matched static-check selection.")
            return 0
        return run_files_static_check_cmd(
            files,
            args,
            _command_name="static-check",
            _candidate_file_count=candidate_file_count,
            _filters_override=filters_payload,
        )

    # SRS-588: ordered, deduplicated qualifying scan roots (src-dir entries plus tests-dir).
    scan_roots: list[Path] = []
    for rel_dir in selection_dirs:
        root = (project_base / rel_dir).resolve()
        if root not in scan_roots:
            scan_roots.append(root)
    qualifying_roots: list[Path] = [
        root
        for root in scan_roots
        if root.is_dir()
        and any(
            Path(filepath) == root or root in Path(filepath).parents
            for filepath in files
        )
    ]

    # SRS-590/SRS-792: existing fixture roots in project-relative POSIX form.
    existing_fixture_roots: list[str] = [
        fixture_root
        for fixture_root in fixture_roots
        if (project_base / fixture_root).is_dir()
    ]

    overall = 0
    warned_unavailable: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    dir_scan_entries: list[tuple[str, dict[str, Any]]] = []
    seen_dir_identities: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    crate_scan_entries: list[tuple[str, dict[str, Any]]] = []
    seen_crate_identities: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    config_scan_entries: list[tuple[str, dict[str, Any]]] = []
    seen_config_identities: set[tuple[str, str, str | None, tuple[str, ...]]] = set()
    config_scan_presence: dict[
        tuple[str, str, str | None, tuple[str, ...]], bool
    ] = {}
    fallback_buckets: dict[
        tuple[str, str, str | None, tuple[str, ...]], dict[str, Any]
    ] = {}
    fallback_order: list[tuple[str, str, str | None, tuple[str, ...]]] = []

    lang_states: dict[str, dict[str, Any]] = {}
    reasons: list[str] = []
    selected_file_count = 0

    for filepath in files:
        lang = STATIC_CHECK_EXT_TO_LANG.get(Path(filepath).suffix.lower())
        if not lang:
            continue
        selected_file_count += 1
        lang_cfg = sc_config.get(lang)
        lang_state = _ensure_language_state(lang_states, lang, lang_cfg)
        lang_state["selected_file_count"] += 1
        if not lang_cfg or lang_cfg.get("enabled") != "enable":
            vlog(f"Skipping {filepath}: static-check disabled for language '{lang}'")
            continue
        for lang_config in lang_cfg.get("checkers", []):
            identity = _static_check_entry_identity(lang, lang_config)
            checker_spec = _format_static_check_entry_spec(lang_config)
            if not is_static_check_entry_available(lang_config, project_base):
                _append_unique(lang_state["unavailable_checkers"], checker_spec)
                if identity not in warned_unavailable:
                    warned_unavailable.add(identity)
                    cmd_name = str(lang_config.get("cmd", "")).strip()
                    if as_json:
                        _append_unique(
                            reasons,
                            f"Unavailable static checker '{checker_spec or cmd_name}' for language '{lang}'.",
                        )
                    else:
                        print(
                            f"  Warning: skipping unavailable static checker '{cmd_name}' "
                            f"for language '{lang}'.",
                            file=sys.stderr,
                        )
                continue
            _append_unique(lang_state["available_checkers"], checker_spec)
            # SRS-655 priority 1: scan-by-config (with missing-config batched fallback).
            if entry_config_scan_spec(lang_config) is not None:
                if identity not in config_scan_presence:
                    config_scan_presence[identity] = entry_config_scan_allows(
                        lang_config, project_base
                    )
                if config_scan_presence[identity]:
                    if identity not in seen_config_identities:
                        seen_config_identities.add(identity)
                        config_scan_entries.append((lang, lang_config))
                else:
                    bucket = fallback_buckets.get(identity)
                    if bucket is None:
                        fallback_buckets[identity] = {
                            "language": lang,
                            "entry": lang_config,
                            "files": [filepath],
                        }
                        fallback_order.append(identity)
                    else:
                        bucket["files"].append(filepath)
                continue
            # SRS-655 priority 2: scan-by-crate.
            if entry_scan_by_crate(lang_config):
                if identity not in seen_crate_identities:
                    seen_crate_identities.add(identity)
                    crate_scan_entries.append((lang, lang_config))
                continue
            # SRS-655 priority 3: scan-by-dir.
            if entry_scan_by_dir(lang_config) and qualifying_roots:
                if identity not in seen_dir_identities:
                    seen_dir_identities.add(identity)
                    dir_scan_entries.append((lang, lang_config))
                continue
            # SRS-655 priority 4: per-file dispatch.
            entry_records: list[dict[str, Any]] | None = [] if as_json else None
            rc = dispatch_static_check_for_file(
                filepath,
                lang_config,
                report_commands=True,
                project_base=project_base,
                records=entry_records,
            )
            if entry_records is not None:
                _record_checker_invocations(lang_states, lang, lang_config, entry_records)
            if rc != 0:
                overall = 1

    # SRS-796 execution order: per-file (above), then dir, crate, config, fallback.
    for lang, lang_config in dir_scan_entries:
        entry_records = [] if as_json else None
        rc = dispatch_static_check_for_directories(
            [str(root) for root in qualifying_roots],
            lang_config,
            report_commands=True,
            project_base=project_base,
            exclude_dirs=existing_fixture_roots,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(lang_states, lang, lang_config, entry_records)
        if rc != 0:
            overall = 1

    for lang, lang_config in crate_scan_entries:
        entry_records = [] if as_json else None
        rc = dispatch_static_check_for_crate(
            lang_config,
            report_commands=True,
            project_base=project_base,
            exclude_dirs=existing_fixture_roots,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(lang_states, lang, lang_config, entry_records)
        if rc != 0:
            overall = 1

    for lang, lang_config in config_scan_entries:
        entry_records = [] if as_json else None
        rc = dispatch_static_check_config_file(
            lang_config,
            report_commands=True,
            project_base=project_base,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(lang_states, lang, lang_config, entry_records)
        if rc != 0:
            overall = 1

    for entry_identity in fallback_order:
        bucket = fallback_buckets[entry_identity]
        if not bucket["files"]:
            continue
        lang = str(bucket["language"])
        lang_config = bucket["entry"]
        spec = entry_config_scan_spec(lang_config)
        config_file = str((spec or {}).get("config-file") or "tsconfig.json")
        cmd_name = str(lang_config.get("cmd", "")).strip()
        if as_json:
            _append_unique(
                reasons,
                f"Config file '{config_file}' not found for '{cmd_name}' in language '{lang}'; fell back to per-file scan.",
            )
        else:
            print(
                f"  Warning: static-check config file '{config_file}' not found for "
                f"checker '{cmd_name}' in language '{lang}'; falling back to per-file scan.",
                file=sys.stderr,
            )
        entry_records = [] if as_json else None
        rc = dispatch_static_check_fallback_files(
            bucket["files"],
            lang_config,
            report_commands=True,
            project_base=project_base,
            records=entry_records,
        )
        if entry_records is not None:
            _record_checker_invocations(lang_states, lang, lang_config, entry_records)
        if rc != 0:
            overall = 1

    if as_json:
        payload, effective_exit = _build_static_check_json_payload(
            command="static-check",
            project_base=project_base,
            filters=filters_payload,
            candidate_file_count=candidate_file_count,
            selected_file_count=selected_file_count,
            lang_states=lang_states,
            reasons=reasons,
        )
        print(json.dumps(payload, indent=2))
        return effective_exit
    return overall


def _resolve_project_base(args: Namespace) -> Path:
    """!
    @brief Resolve the mandatory project base path for project-level commands.
    @param args Parsed CLI arguments namespace.
    @return Absolute path of the project base supplied by `--prj-base`.
    @throws ReqError If `--prj-base` is missing or the resolved path does not exist.
    @details The project base is never derived from the current working directory and is
      never loaded from configuration (SRS-392, SRS-394, SRS-395, SRS-396).
    @satisfies SRS-392, SRS-394, SRS-395, SRS-396
    """
    return _require_prj_base(args)


def _resolve_project_src_dirs(args: Namespace) -> tuple[Path, list[str]]:
    """!
    @brief Resolve project base and src-dirs for project source commands.
    @details Loads the `src-dir` list from the project-local configuration file
    (`<prj-base>/.usereq.conf`; SRS-362 default when absent) and resolves it against the
    mandatory `--prj-base` project base (SRS-392, SRS-396, SRS-388, SRS-771).
    @param args Input parameter `args`.
    @return {tuple[Path, list[str]]} Tuple `(project_base, src_dirs)`.
    @throws ReqError If `--prj-base` is missing or `src-dir` is invalid.
    @satisfies SRS-392, SRS-396
    """
    project_base = _resolve_project_base(args)

    src_dirs: list[str]
    config = load_config(project_base)
    raw_src_dirs = config.get("src-dir", [])
    if not isinstance(raw_src_dirs, list) or not all(
        isinstance(item, str) for item in raw_src_dirs
    ):
        raise ReqError(
            "Error: missing or invalid 'src-dir' field in the project configuration file",
            11,
        )
    src_dirs = raw_src_dirs

    if not src_dirs:
        raise ReqError("Error: no source directories configured.", 1)

    return project_base, src_dirs


def _is_config_schema_command(args: Namespace) -> bool:
    """!
    @brief Detect the canonical configuration CLI command path.
    @param args {Namespace} Parsed CLI namespace.
    @return {bool} True when any configuration schema command flag is present.
    @details Configuration schema commands are `--print`, `--info`, `--print-raw`,
    `--write-config`, `--get`, `--set`, and `--unset` (SRS-519, SRS-593); they never
    trigger provider installation.
    """
    return (
        getattr(args, "config_print", None) is not None
        or getattr(args, "config_info", None) is not None
        or bool(getattr(args, "config_print_raw", False))
        or bool(getattr(args, "config_write", False))
        or getattr(args, "config_get", None) is not None
        or getattr(args, "config_set", None) is not None
        or getattr(args, "config_unset", None) is not None
    )


def _config_path_scope(path: str) -> str:
    """!
    @brief Resolve the storage scope addressed by one canonical configuration path.
    @param path {str} Canonical colon-separated configuration path; empty for the full tree.
    @return {str} `SCOPE_PROJECT` when the addressed top-level parameter is project-scoped,
    `SCOPE_GLOBAL` when it is global-scoped or unknown, `"root"` for the root section.
    @details The second path token names the top-level parameter whose schema scope selects
    the persisted file (SRS-774, SRS-776); an unknown token resolves as global so the schema
    resolver reports it with its own diagnostic. Complexity: O(K). No side effects.
    @satisfies SRS-774, SRS-776
    """
    tokens = path.split(":") if path else []
    if len(tokens) < 2:
        return "root"
    return parameter_scope(tokens[1]) or SCOPE_GLOBAL


def _config_write_store(
    args: Namespace, path: str, config_path: Path, project_path: Path | None
) -> tuple[Path, tuple[str, ...]]:
    """!
    @brief Resolve the write target of one `--set` or `--unset` path.
    @param args {Namespace} Parsed CLI namespace carrying the optional `prj_base` value.
    @param path {str} Canonical configuration path being written.
    @param config_path {Path} Absolute user-global configuration file path.
    @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None
      when `--prj-base` is absent.
    @return {tuple[Path, tuple[str, ...]]} `(file, keys)` of the addressed storage scope.
    @throws ReqError When a project-scoped path is written without a valid `--prj-base`
      (SRS-395, SRS-772).
    @details Project-scoped paths address `<prj-base>/.usereq.conf` and require `--prj-base`;
      root-section paths address `<prj-base>/.usereq.conf` when `--prj-base` is supplied
      and `~/.config/cli-usereq/config.json` otherwise; global-scoped paths address
      `~/.config/cli-usereq/config.json` (SRS-529, SRS-772, SRS-776, SRS-777). Complexity:
      O(K). No side effects beyond the `--prj-base` validation.
    @satisfies SRS-529, SRS-772, SRS-776, SRS-777
    """
    scope = _config_path_scope(path)
    if scope == SCOPE_PROJECT:
        _require_prj_base(args)
    if scope == SCOPE_PROJECT or (scope == "root" and project_path is not None):
        assert project_path is not None  # nosec B101
        return project_path, PROJECT_CONFIG_KEYS
    return config_path, GLOBAL_CONFIG_KEYS


def run_config_schema_command(args: Namespace) -> int:
    """!
    @brief Execute one configuration schema command.
    @param args {Namespace} Parsed CLI namespace carrying the configuration flag values and
      the optional `--prj-base` value.
    @return {int} Process exit code: 0 on success, 1 on any configuration failure.
    @details Dispatches `--print`, `--info`, `--print-raw`, `--write-config`, `--get`,
      `--set`, and `--unset`, writes payloads to stdout, and reports every diagnostic on
      stderr (SRS-519, SRS-532, SRS-597). Storage routing (SRS-776): `--print-raw` and
      `--write-config` address only `~/.config/cli-usereq/config.json` and ignore `--prj-base`
      (SRS-778); `--print`, `--info`, `--print-raw`, and `--get` are strictly read-only,
      resolving missing defaults in memory without creating or rewriting either configuration
      file (SRS-529, SRS-771, SRS-775, SRS-798, SRS-799); `--set` and `--unset` write
      global-scoped paths to `~/.config/cli-usereq/config.json` and project-scoped paths to
      `<prj-base>/.usereq.conf`, requiring `--prj-base` exactly for project-scoped paths
      through the SRS-395 error (SRS-772) and persisting all canonical keys of the addressed
      scope (SRS-768, SRS-770); a root-section write addresses the project-local file when
      `--prj-base` is supplied and the user-global file otherwise, persisting only
      addressed-scope keys (SRS-777). `--write-config` persists the global-scoped schema
      default of every canonical top-level parameter missing from the stored payload without
      altering stored values (SRS-593, SRS-594) through the validated atomic writer (SRS-595,
      SRS-596).
    @satisfies SRS-519, SRS-527, SRS-528, SRS-529, SRS-530, SRS-531, SRS-532, SRS-593,
      SRS-594, SRS-595, SRS-596, SRS-597, SRS-768, SRS-770, SRS-771, SRS-772, SRS-775,
      SRS-776, SRS-777, SRS-778, SRS-798, SRS-799
    """
    enabled = [
        getattr(args, "config_print", None) is not None,
        getattr(args, "config_info", None) is not None,
        bool(getattr(args, "config_print_raw", False)),
        bool(getattr(args, "config_write", False)),
        getattr(args, "config_get", None) is not None,
        getattr(args, "config_set", None) is not None,
        getattr(args, "config_unset", None) is not None,
    ]
    if sum(1 for flag in enabled if flag) > 1:
        print(
            "Error: use exactly one of --print, --info, --print-raw, "
            "--write-config, --get, --set, or --unset.",
            file=sys.stderr,
        )
        return 1
    config_path = get_global_config_path()
    project_base = _optional_prj_base(args)
    project_path = (
        get_project_config_path(project_base) if project_base is not None else None
    )

    try:
        if getattr(args, "config_print_raw", False):
            payload = config_cli.handle_print_raw(config_path)
            raw_stream = getattr(sys.stdout, "buffer", None)
            if raw_stream is not None:
                raw_stream.write(payload)
                raw_stream.flush()
            else:
                sys.stdout.write(payload.decode("utf-8"))
            return 0
        if getattr(args, "config_write", False):
            config_cli.handle_write_config(config_path)
            return 0
        get_path = getattr(args, "config_get", None)
        if get_path is not None:
            merged = config_cli.load_merged_effective_config(
                config_path,
                project_path,
                sync_global=False,
                sync_project=False,
            )
            print(config_cli.handle_get(config_path, get_path, config=merged))
            return 0
        set_arguments = getattr(args, "config_set", None)
        if set_arguments is not None:
            target, keys = _config_write_store(
                args, set_arguments[0], config_path, project_path
            )
            if project_base is not None and project_path is not None and target == project_path:
                try:
                    resolve_contained_path(
                        project_base,
                        PROJECT_CONFIG_FILENAME,
                        label=PROJECT_CONFIG_FILENAME,
                        allow_project_root=False,
                        reject_target_symlink=True,
                    )
                except ProjectScanError as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    return 1
                current = config_cli.load_effective_config(
                    target, keys, persist_missing=False
                )
                updated = config_cli.apply_set(
                    current, set_arguments[0], set_arguments[1]
                )
                try:
                    for dir_key in ("docs-dir", "tests-dir"):
                        if dir_key in updated:
                            resolve_contained_path(
                                project_base,
                                str(updated[dir_key]),
                                label=dir_key,
                                allow_project_root=True,
                                reject_target_symlink=True,
                            )
                    for src_entry in updated.get("src-dir", []):
                        resolve_contained_path(
                            project_base,
                            str(src_entry),
                            label="src-dir",
                            allow_project_root=True,
                            reject_target_symlink=True,
                        )
                except ProjectScanError as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    return 1
                config_cli.persist_config(target, updated, keys)
                return 0
            config_cli.handle_set(
                target,
                set_arguments[0],
                set_arguments[1],
                keys=keys,
            )
            return 0
        unset_path = getattr(args, "config_unset", None)
        if unset_path is not None:
            target, keys = _config_write_store(
                args, unset_path, config_path, project_path
            )
            if project_base is not None and project_path is not None and target == project_path:
                try:
                    resolve_contained_path(
                        project_base,
                        PROJECT_CONFIG_FILENAME,
                        label=PROJECT_CONFIG_FILENAME,
                        allow_project_root=False,
                        reject_target_symlink=True,
                    )
                except ProjectScanError as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    return 1
            config_cli.handle_unset(
                target,
                unset_path,
                keys=keys,
            )
            return 0
        info = getattr(args, "config_info", None) is not None
        requested = args.config_info if info else args.config_print
        requested = requested or ""
        merged = config_cli.load_merged_effective_config(
            config_path,
            project_path,
            sync_global=False,
            sync_project=False,
        )
        print(
            config_cli.handle_display(
                config_path, requested or None, info, config=merged
            )
        )
        return 0
    except config_cli.ConfigError as exc:
        print(exc.message, file=sys.stderr)
        return exc.code


def _collect_git_changed_files(
    project_base: Path,
    *,
    since_ref: str | None = None,
) -> set[str]:
    """!
    @brief Collect absolute paths of files modified in git relative to HEAD or `since_ref`.
    @param project_base Project root directory inside a git repository.
    @param since_ref Optional git ref (e.g. `HEAD~1`, `main`); when None, inspects working tree + index vs HEAD plus untracked files.
    @return {set[str]} Set of resolved absolute file paths.
    @throws ReqError When git cannot resolve the repository or ref.
    """
    git_root_proc = subprocess.run(  # nosec B603 B607
        ["git", "-C", str(project_base), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    if git_root_proc.returncode != 0:
        raise ReqError(
            f"Error: --changed/--since requires a git repository ({project_base}).",
            1,
        )
    git_root = Path(git_root_proc.stdout.strip()).resolve()
    changed: set[str] = set()
    ref_target = since_ref if since_ref is not None else "HEAD"
    diff_proc = subprocess.run(  # nosec B603 B607
        ["git", "-C", str(git_root), "diff", "--name-only", "-z", ref_target],
        capture_output=True,
        check=False,
        timeout=15,
    )
    if diff_proc.returncode != 0:
        raise ReqError(
            f"Error: git diff failed for ref '{ref_target}'.",
            1,
        )
    for raw in diff_proc.stdout.split(b"\x00"):
        if raw:
            rel = raw.decode("utf-8", errors="surrogateescape")
            changed.add(str((git_root / rel).resolve()))

    if since_ref is None:
        untracked_proc = subprocess.run(  # nosec B603 B607
            ["git", "-C", str(git_root), "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True,
            check=False,
            timeout=15,
        )
        if untracked_proc.returncode == 0:
            for raw in untracked_proc.stdout.split(b"\x00"):
                if raw:
                    rel = raw.decode("utf-8", errors="surrogateescape")
                    changed.add(str((git_root / rel).resolve()))
    return changed


def _load_project_config_readonly(project_base: Path) -> dict[str, Any]:
    """!
    @brief Read project directory configuration from `<prj-base>/.usereq.conf` without mutating disk.
    @details Resolves absent file or missing directory keys strictly in memory to defaults
      (`usereq/docs`, `["src"]`, `tests`) while normalizing present relative paths and
      enforcing strict `project_base` containment (SRS-392, SRS-771, SRS-788, SRS-798).
      Rejects invalid JSON, unreadable files, non-object root JSON payloads, or escaping
      configured roots with `ReqError` exit 11 without mutating disk (SRS-799, SRS-803).
      Complexity: O(S) over `src-dir` entries. Side effects: none (read-only).
    @param project_base {Path} Resolved project base directory.
    @return {dict[str, Any]} Effective `docs-dir`, `src-dir`, and `tests-dir` mapping.
    @throws {ReqError} Exit 11 on unreadable file, invalid JSON, non-object payload, or escaping paths.
    @satisfies SRS-392, SRS-771, SRS-788, SRS-798, SRS-799, SRS-803
    """
    effective: dict[str, Any] = {
        "docs-dir": DEFAULT_DOCS_DIR,
        "src-dir": list(DEFAULT_SRC_DIRS),
        "tests-dir": DEFAULT_TESTS_DIR,
    }
    try:
        conf_path = resolve_contained_path(
            project_base,
            PROJECT_CONFIG_FILENAME,
            label=PROJECT_CONFIG_FILENAME,
            allow_project_root=False,
            reject_target_symlink=False,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 11) from exc
    if conf_path.is_file():
        try:
            raw = json.loads(conf_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ReqError(
                f"Error: invalid project config {conf_path}: {exc}", 11
            ) from exc
        if not isinstance(raw, dict):
            raise ReqError(
                f"Error: project configuration file {conf_path} must contain a JSON object",
                11,
            )
        if isinstance(raw.get("docs-dir"), str) and raw["docs-dir"].strip():
            normalized_docs = normalize_relative_dir(raw["docs-dir"])
            if normalized_docs:
                effective["docs-dir"] = normalized_docs
        if isinstance(raw.get("src-dir"), list) and raw["src-dir"]:
            normalized_srcs = [
                normalize_relative_dir(str(s))
                for s in raw["src-dir"]
                if str(s).strip()
            ]
            cleaned_srcs = [s for s in normalized_srcs if s]
            if cleaned_srcs:
                effective["src-dir"] = cleaned_srcs
        elif isinstance(raw.get("src-dir"), str) and raw["src-dir"].strip():
            normalized_src = normalize_relative_dir(raw["src-dir"])
            if normalized_src:
                effective["src-dir"] = [normalized_src]
        if isinstance(raw.get("tests-dir"), str) and raw["tests-dir"].strip():
            normalized_tests = normalize_relative_dir(raw["tests-dir"])
            if normalized_tests:
                effective["tests-dir"] = normalized_tests
    try:
        resolve_contained_path(
            project_base,
            str(effective["docs-dir"]),
            label="docs-dir",
            allow_project_root=True,
            reject_target_symlink=False,
        )
        for src_entry in effective["src-dir"]:
            resolve_contained_path(
                project_base,
                str(src_entry),
                label="src-dir",
                allow_project_root=True,
                reject_target_symlink=False,
            )
        resolve_contained_path(
            project_base,
            str(effective["tests-dir"]),
            label="tests-dir",
            allow_project_root=True,
            reject_target_symlink=False,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 11) from exc
    return effective


def run_context(args: Namespace) -> int:
    """!
    @brief Execute `context`: print resolved dynamic project context without writing config.
    @details Resolves project/git roots, configured directories, detected languages,
      guidelines, canonical docs, CLI version, normalized bundled prompts version, and
      supported workflow protocol versions strictly read-only.
    @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
    @return {int} Process exit code 0.
    @satisfies SRS-392, SRS-803, SRS-819
    """
    from .srs_tools import (
        SUPPORTED_WORKFLOW_PROTOCOLS,
        build_project_context,
        load_prompts_version,
    )

    project_base = _require_prj_base(args)
    git_base_raw = getattr(args, "git_base", None)
    git_base = Path(git_base_raw).expanduser().resolve() if git_base_raw else None
    cfg = _load_project_config_readonly(project_base)
    try:
        payload = build_project_context(
            project_base,
            git_base,
            cfg,
            templates_dir(),
            guidelines_dir(),
            cli_version=load_package_version(),
            prompts_version=load_prompts_version(),
            workflow_protocols=SUPPORTED_WORKFLOW_PROTOCOLS,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if getattr(args, "as_json", False):
        print(json.dumps(payload, indent=2))
    else:
        for key in (
            "prj_base",
            "git_base",
            "docs_dir",
            "src_dirs",
            "tests_dir",
            "templates_dir",
            "guidelines_dir",
            "languages",
            "source_file_count",
            "cli_version",
            "prompts_version",
            "workflow_protocols",
        ):
            print(f"{key}: {payload[key]}")
    return 0


def run_workflow_state(args: Namespace) -> int:
    """!
    @brief Execute `workflow-state`: print read-only Git workflow state and content hash.
    @details Requires `--prj-base`, runs strictly read-only NUL-delimited Git porcelain
      and HEAD probes plus deterministic length/NUL-framed SHA-256 content hashing over
      contained non-ignored working-tree files, and fails closed outside Git.
    @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
    @return {int} Exit code 0 on success.
    @throws {ReqError} Raised with exit code 1 when `--prj-base` is invalid or outside Git.
    @satisfies SRS-396, SRS-817, SRS-818
    """
    from .workflow_state import collect_workflow_state, format_workflow_state_text

    project_base = _require_prj_base(args)
    try:
        report = collect_workflow_state(project_base)
    except ValueError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        print(format_workflow_state_text(report))
    return 0


def run_catalog_check(args: Namespace) -> int:
    """!
    @brief Execute `catalog-check`: validate a prompt/template catalog offline without writes.
    @details Does not require `--prj-base`. Validates canonical prompts and templates,
      dry-renders across all 7 providers in memory, emits schema-v1 JSON or text summary,
      and returns exit code 0 when valid or 1 on validation errors.
    @param args {Namespace} Parsed CLI namespace carrying `--source`, optional `--tag`, `--json`.
    @return {int} Exit code 0 if `report['ok']` is True, 1 otherwise.
    @satisfies SRS-820, SRS-821
    """
    from .catalog_check import format_catalog_check_text, validate_catalog

    source_dir = Path(str(args.source)).expanduser()
    tag = getattr(args, "tag", None)
    report = validate_catalog(
        source_dir,
        tag=str(tag) if tag is not None else None,
        cli_version=load_package_version(),
    )
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        print(format_catalog_check_text(report))
    return 0 if report["ok"] else 1


def run_init(args: Namespace) -> int:
    """!
    @brief Execute `init`: bootstrap `.usereq.conf`, docs directory, and `REQUIREMENTS.md`.
    @satisfies SRS-392, SRS-804
    """
    from .srs_tools import init_project

    project_base = _require_prj_base(args)
    try:
        result = init_project(
            project_base,
            templates_dir(),
            docs_dir=getattr(args, "init_docs_dir", None),
            src_dirs=getattr(args, "init_src_dirs", None),
            tests_dir=getattr(args, "init_tests_dir", None),
            force=bool(getattr(args, "init_force", False)),
        )
    except (ValueError, OSError) as exc:
        raise ReqError(f"Error: {exc}", 1)
    if getattr(args, "as_json", False):
        print(json.dumps(result, indent=2))
    else:
        print(f"Initialized useReq project at {result['prj_base']}")
        for path in result["created"]:
            print(f"  created: {path}")
        for path in result["skipped"]:
            print(f"  kept:    {path}")
    return 0


def _resolve_srs_file_for_cli(
    project_base: Path, docs_dir: str, *, reject_target_symlink: bool = False
) -> Path:
    """!
    @brief Resolve strictly contained `REQUIREMENTS.md` path for SRS CLI subcommands.
    @param project_base {Path} Resolved project base directory.
    @param docs_dir {str} Project-relative documentation directory.
    @param reject_target_symlink {bool} When True, reject symlink targets/ancestors.
    @return {Path} Strictly contained path to `REQUIREMENTS.md`.
    @throws {ReqError} Exit 1 when containment fails or `REQUIREMENTS.md` is missing.
    @satisfies SRS-392, SRS-805, SRS-806, SRS-807, SRS-808
    """
    docs_prefix = normalize_relative_dir(docs_dir)
    srs_rel = (
        "REQUIREMENTS.md"
        if docs_prefix in {"", "."}
        else f"{docs_prefix}/REQUIREMENTS.md"
    )
    try:
        srs_path = resolve_contained_path(
            project_base,
            srs_rel,
            label="REQUIREMENTS.md",
            allow_project_root=False,
            reject_target_symlink=reject_target_symlink,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if not srs_path.is_file():
        raise ReqError(f"Error: REQUIREMENTS.md not found at {srs_path}", 1)
    return srs_path


def run_srs_lint(args: Namespace) -> int:
    """!
    @brief Execute `srs-lint`: deterministically validate REQUIREMENTS.md.
    @satisfies SRS-392, SRS-805
    """
    from .srs_tools import format_lint_text, lint_srs_document

    project_base = _require_prj_base(args)
    cfg = _load_project_config_readonly(project_base)
    srs_path = _resolve_srs_file_for_cli(project_base, str(cfg["docs-dir"]))
    report = lint_srs_document(srs_path, max_words=int(getattr(args, "max_words", 35)))
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        print(format_lint_text(report))
    return 0 if report["ok"] else 1


def run_trace(args: Namespace) -> int:
    """!
    @brief Execute `trace`: build bidirectional SRS-to-code/tests/included-files traceability matrix.
    @satisfies SRS-392, SRS-806
    """
    from .srs_tools import build_traceability_matrix, format_trace_text

    project_base = _require_prj_base(args)
    cfg = _load_project_config_readonly(project_base)
    _resolve_srs_file_for_cli(project_base, str(cfg["docs-dir"]))
    include_files = list(getattr(args, "include_files", []) or [])
    try:
        report = build_traceability_matrix(
            project_base,
            str(cfg["docs-dir"]),
            list(cfg["src-dir"]),
            str(cfg["tests-dir"]),
            include_files=include_files,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    summary_only = bool(getattr(args, "summary", False))
    if getattr(args, "as_json", False):
        out = (
            {k: v for k, v in report.items() if k != "requirements"}
            if summary_only
            else report
        )
        print(json.dumps(out, indent=2))
    else:
        print(format_trace_text(report, summary_only=summary_only))
    return 0


def run_srs_diff(args: Namespace) -> int:
    """!
    @brief Execute `srs-diff`: diff REQUIREMENTS.md against git ref and show impacted code/tests/included files.
    @satisfies SRS-392, SRS-807
    """
    from .srs_tools import diff_srs_against_git

    project_base = _require_prj_base(args)
    cfg = _load_project_config_readonly(project_base)
    _resolve_srs_file_for_cli(project_base, str(cfg["docs-dir"]))
    include_files = list(getattr(args, "include_files", []) or [])
    try:
        report = diff_srs_against_git(
            project_base,
            str(cfg["docs-dir"]),
            list(cfg["src-dir"]),
            str(cfg["tests-dir"]),
            base_ref=str(getattr(args, "base_ref", "HEAD")),
            include_files=include_files,
        )
    except (ProjectScanError, ValueError) as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        print(f"SRS Diff vs {report['base_ref']}: {report['srs_file']}")
        print(f"  Added ({len(report['added'])}): {', '.join(report['added']) or '(none)'}")
        print(f"  Modified ({len(report['modified'])}): {', '.join(report['modified']) or '(none)'}")
        print(f"  Removed ({len(report['removed'])}): {', '.join(report['removed']) or '(none)'}")
        print(f"  Impacted src files: {', '.join(report['impacted_src_files']) or '(none)'}")
        print(f"  Impacted test files: {', '.join(report['impacted_test_files']) or '(none)'}")
        if report.get("included_files") or report.get("impacted_included_files"):
            print(
                f"  Impacted included files: {', '.join(report['impacted_included_files']) or '(none)'}"
            )
    return 0


def run_impact(args: Namespace) -> int:
    """!
    @brief Execute `impact`: resolve impacted source, test, and included-file symbols for requirement IDs.
    @satisfies SRS-392, SRS-807
    """
    from .srs_tools import compute_impact

    project_base = _require_prj_base(args)
    cfg = _load_project_config_readonly(project_base)
    _resolve_srs_file_for_cli(project_base, str(cfg["docs-dir"]))
    req_ids = list(getattr(args, "impact_ids", []) or [])
    include_files = list(getattr(args, "include_files", []) or [])
    try:
        report = compute_impact(
            project_base,
            str(cfg["docs-dir"]),
            list(cfg["src-dir"]),
            str(cfg["tests-dir"]),
            req_ids,
            include_files=include_files,
        )
    except ProjectScanError as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        if report["unknown_ids"]:
            print(f"Unknown IDs: {', '.join(report['unknown_ids'])}")
        for item in report["items"]:
            print(f"- **{item['id']}** (L{item['line']}, {item['status']}): {item['text']}")
            print(f"  src:   {', '.join(item['src_symbols']) or '(none)'}")
            print(f"  tests: {', '.join(item['test_symbols']) or '(none)'}")
            if report.get("included_files") or item.get("included_symbols"):
                print(
                    f"  included: {', '.join(item.get('included_symbols', [])) or '(none)'}"
                )
        print(f"Impacted src files: {', '.join(report['impacted_src_files']) or '(none)'}")
        print(f"Impacted test files: {', '.join(report['impacted_test_files']) or '(none)'}")
        if report.get("included_files") or report.get("impacted_included_files"):
            print(
                f"Impacted included files: {', '.join(report['impacted_included_files']) or '(none)'}"
            )
    return 0 if not report["unknown_ids"] else 1


def run_srs_renumber(args: Namespace) -> int:
    """!
    @brief Execute `srs-renumber`: deterministically renumber REQUIREMENTS.md and optional `@satisfies` tags.
    @satisfies SRS-392, SRS-808
    """
    from .srs_tools import renumber_srs

    project_base = _require_prj_base(args)
    cfg = _load_project_config_readonly(project_base)
    apply_flag = bool(getattr(args, "apply", False))
    _resolve_srs_file_for_cli(
        project_base, str(cfg["docs-dir"]), reject_target_symlink=apply_flag
    )
    include_files = list(getattr(args, "include_files", []) or [])
    try:
        report = renumber_srs(
            project_base,
            str(cfg["docs-dir"]),
            list(cfg["src-dir"]),
            str(cfg["tests-dir"]),
            apply=apply_flag,
            update_code=bool(getattr(args, "update_code", False)),
            preserve_prefixes=bool(getattr(args, "preserve_prefixes", True)),
            include_files=include_files,
        )
    except (ProjectScanError, ValueError, OSError, RuntimeError) as exc:
        raise ReqError(f"Error: {exc}", 1) from exc
    if getattr(args, "as_json", False):
        print(json.dumps(report, indent=2))
    else:
        mode = "APPLIED" if report["applied"] else "DRY-RUN"
        print(
            f"SRS Renumber ({mode}): {report['changed_count']}/{report['total_requirements']} IDs changed"
        )
        for old_id, new_id in report["mapping"].items():
            if old_id != new_id:
                print(f"  {old_id} -> {new_id}")
        if report["updated_files"]:
            print("Updated files:")
            for ufile in report["updated_files"]:
                print(f"  - {ufile}")
    return 0


_KNOWN_SUBCOMMAND_TOKENS = frozenset(
    {
        "set-docs-dir",
        "set-src-dir",
        "set-tests-dir",
        "test-static-check",
        "git-check",
        "docs-check",
        "git-wt-name",
        "git-wt-create",
        "git-wt-delete",
        "files-tokens",
        "files-summarize",
        "files-compress",
        "files-find",
        "files-static-check",
        "tokens",
        "summarize",
        "references",
        "compress",
        "find",
        "static-check",
        "install",
        "uninstall",
        "show",
        "audit",
        "check",
        "context",
        "init",
        "srs-lint",
        "trace",
        "srs-diff",
        "impact",
        "srs-renumber",
        "workflow-state",
        "catalog-check",
    }
)


def _top_level_flags_before_subcommand(argv_list: list[str]) -> list[str]:
    """!
    @brief Extract leading top-level option tokens appearing before any subcommand or `--set`/`--get` value.
    @details Prevents positional values such as `req find FUNCTION --upgrade` or
      `req test-static-check command echo --version` from hijacking execution via pre-parse substring checks.
    @param argv_list Raw CLI argument tokens.
    @return {list[str]} Leading top-level tokens eligible for early `--upgrade`/`--uninstall`/`--ver` handling.
    @satisfies SRS-811
    """
    value_flags = {
        "--prj-base",
        "--git-base",
        "--enable",
        "--disable",
        "--enable-static-check",
        "--disable-static-check",
        "--get",
        "--unset",
        "--print",
        "--info",
    }
    two_value_flags = {"--set"}
    leading: list[str] = []
    idx = 0
    while idx < len(argv_list):
        arg = argv_list[idx]
        if arg == "--" or arg in _KNOWN_SUBCOMMAND_TOKENS:
            break
        if arg in two_value_flags:
            idx += 3
            continue
        if arg in value_flags:
            idx += 2
            continue
        leading.append(arg)
        idx += 1
    return leading


def main(argv: list[str] | None = None) -> int:
    """!
    @brief CLI entry point for console_scripts and `-m` execution.
        @details Returns an exit code (0 success, non-zero on error).
    @param argv Input parameter `argv`.
    @return {int} Function return value.
    """
    try:
        global VERBOSE, DEBUG
        argv_list = sys.argv[1:] if argv is None else argv
        top_level_flags = _top_level_flags_before_subcommand(argv_list)
        force_online_release_check = (
            "--ver" in top_level_flags or "--version" in top_level_flags
        )
        # Run release-check at startup before argument parsing/validation.
        global FORCE_ONLINE_RELEASE_CHECK
        previous_force_online_release_check = FORCE_ONLINE_RELEASE_CHECK
        FORCE_ONLINE_RELEASE_CHECK = force_online_release_check
        pypi_latest_from_check: str | None = None
        try:
            pypi_latest_from_check = maybe_notify_newer_version(
                timeout_seconds=RELEASE_CHECK_TIMEOUT_SECONDS
            )
        finally:
            FORCE_ONLINE_RELEASE_CHECK = previous_force_online_release_check
        if not argv_list:
            build_parser().print_help()
            return 0
        if "--uninstall" in top_level_flags:
            run_uninstall()
            return 0
        if "--upgrade" in top_level_flags:
            upgraded = run_upgrade(
                use_github=("--develop" in top_level_flags or "--dev" in top_level_flags),
                force=("--force" in top_level_flags),
            )
            if upgraded:
                _maybe_auto_install_after_upgrade(argv_list)
            return 0
        if maybe_print_version(top_level_flags, pypi_latest=pypi_latest_from_check):
            return 0
        args = parse_args(argv_list)
        VERBOSE = getattr(args, "verbose", False)
        DEBUG = getattr(args, "debug", False)
        # Configuration schema commands are the canonical configuration interface and
        # never trigger provider installation (SRS-519).
        if _is_config_schema_command(args):
            return run_config_schema_command(args)
        # Directory configuration commands require --prj-base only (SRS-396, SRS-398..SRS-401).
        if _is_directory_config_command(args):
            run_set_directories(args)
            return 0
        # Provider/auto-install configuration commands persist to
        # ~/.config/cli-usereq/config.json; static-check configuration commands persist to
        # <prj-base>/.usereq.conf; none installs by itself (SRS-276, SRS-413, SRS-414,
        # SRS-415, SRS-420, SRS-769); when combined with the install subcommand they are
        # applied first and installation proceeds afterwards.
        if _is_provider_config_command(args):
            run_config_commands(args)
            if getattr(args, "command", None) is None:
                return 0
        # Bare subcommands (SRS-408, SRS-280) plus the SRS-657 git, docs, directory
        # configuration, and static-check testbed subcommands.
        command = getattr(args, "command", None)
        # Standalone static-check testbed command (SRS-240)
        if _is_standalone_command(args):
            from .static_check import run_static_check

            rc = run_static_check(args.test_static_check)
            return rc
        # Project scan commands (git and docs); bare subcommand tokens per SRS-657.
        if _is_project_scan_command(args):
            if command == "git-check":
                run_git_check(args)
            elif command == "docs-check":
                run_docs_check(args)
            elif command == "git-wt-name":
                run_git_wt_name(args)
            elif command == "git-wt-create":
                run_git_wt_create(args)
            elif command == "git-wt-delete":
                run_git_wt_delete(args)
            return 0
        if command == "install":
            run_install(args)
            return 0
        if command == "uninstall":
            run_uninstall_providers(args)
            return 0
        if command == "show":
            run_show(args)
            return 0
        if command == "audit":
            run_audit(args)
            return 0
        if command == "check":
            return run_check(args)
        # Bare analysis subcommands (SRS-408); --prj-base is enforced by the handlers
        # that consume it (SRS-396, SRS-410) and no subcommand requires --git-base.
        if command is not None:
            if command == "files-tokens":
                run_files_tokens(args.files_tokens)
            elif command == "files-summarize":
                run_files_summarize(args.files_summarize)
            elif command == "files-compress":
                run_files_compress(args.files_compress)
            elif command == "files-find":
                run_files_find(args.files_find)
            elif command == "files-static-check":
                return run_files_static_check_cmd(args.files_static_check, args)
            elif command == "summarize":
                run_summarize(args)
            elif command == "references":
                run_references(args)
            elif command == "compress":
                run_compress_cmd(args)
            elif command == "tokens":
                run_tokens(args)
            elif command == "find":
                run_find(args)
            elif command == "static-check":
                return run_project_static_check_cmd(args)
            elif command == "context":
                return run_context(args)
            elif command == "init":
                return run_init(args)
            elif command == "srs-lint":
                return run_srs_lint(args)
            elif command == "trace":
                return run_trace(args)
            elif command == "srs-diff":
                return run_srs_diff(args)
            elif command == "impact":
                return run_impact(args)
            elif command == "srs-renumber":
                return run_srs_renumber(args)
            elif command == "workflow-state":
                return run_workflow_state(args)
            elif command == "catalog-check":
                return run_catalog_check(args)
            return 0
        # Implicit install flow: user-level only, never requires --prj-base (SRS-381, SRS-447).
        run(args)
    except ReqError as e:
        print(e.message, file=sys.stderr)
        return e.code
    # Intentional top-level guard: any unexpected error must degrade to an English
    # one-line diagnostic and exit code 1 without leaking a stack trace in normal mode.
    except Exception as e:  # noqa: BLE001
        print(f"Unexpected error: {e}", file=sys.stderr)
        if DEBUG:
            import traceback

            traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
