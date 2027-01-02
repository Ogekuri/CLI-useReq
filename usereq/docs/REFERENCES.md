# Files Structure
```
.
└── src
    └── usereq
        ├── __init__.py
        ├── __main__.py
        ├── archive_check.py
        ├── catalog_check.py
        ├── cli.py
        ├── compress.py
        ├── compress_files.py
        ├── config_cli.py
        ├── config_schema.py
        ├── doxygen_parser.py
        ├── find_constructs.py
        ├── generate_markdown.py
        ├── project_files.py
        ├── release.py
        ├── skill_render.py
        ├── source_analyzer.py
        ├── srs_tools.py
        ├── static_check.py
        ├── table_style.py
        ├── token_counter.py
        └── workflow_state.py
```

# __init__.py | Python | 74L | 2 symbols | 6 imports | 5 comments
> Path: `src/usereq/__init__.py`
- @brief Initialization module for the `usereq` package.
- @details Exposes package metadata and lazily-resolved CLI entrypoints while avoiding eager
import of `usereq.cli` during package initialization.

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

### fn `def main(argv: list[str] | None = None) -> int` (L31-44)
- @brief Semantic version string of the package.
- @brief Execute the package CLI entrypoint without eager module import side effects.
- @details Lazily imports `usereq.cli.main` on call to avoid pre-loading `usereq.cli` during package initialization, preventing runpy module-execution RuntimeWarning for `python -m usereq.cli`.
- @param argv {list[str] | None} Optional CLI arguments list forwarded to `usereq.cli.main`.
- @return {int} CLI process exit code produced by `usereq.cli.main`.
- @satisfies SRS-056

### fn `def __getattr__(name: str) -> Any` `priv` (L47-60)
- @brief Lazily resolve deferred public package attributes.
- @details Resolves `cli` on first access to preserve backward-compatible attribute access (`usereq.cli`) while keeping package initialization free from eager CLI import.
- @param name {str} Requested attribute name.
- @return {Any} Resolved attribute object.
- @throws {AttributeError} Raised when the attribute is not a supported deferred symbol.
- @satisfies SRS-056

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`main`|fn|pub|31-44|def main(argv: list[str] | None = None) -> int|
|`__getattr__`|fn|priv|47-60|def __getattr__(name: str) -> Any|


---

# __main__.py | Python | 17L | 0 symbols | 2 imports | 2 comments
> Path: `src/usereq/__main__.py`
- @brief Package entry point for execution as a module.
- @details Enables running the package via `python -m usereq`. Delegates execution to the CLI main function.

## Imports
```
import sys
from .cli import main
```


---

# archive_check.py | Python | 729L | 14 symbols | 12 imports | 21 comments
> Path: `src/usereq/archive_check.py`
- @brief Stdlib-only distribution archive inventory and bundled-resource parity verifier.
- @details Verifies that a distribution directory contains exactly one wheel (`*.whl`) and
one source distribution (`*.tar.gz`) matching the expected project version, and that
both archives contain the exact canonical inventory of 18 prompts, 4 templates, 1 protocol, and
`prompts-version.txt` with byte-for-byte SHA-256 parity against
`<source-root>/src/usereq/resources/`. Uses Python standard library modules only with
zero relative imports so it executes cleanly both as `python3 -m usereq.archive_check`
and as bare `python3 src/usereq/archive_check.py` without virtual-environment
dependencies.
- @satisfies SRS-274, SRS-477, SRS-550, SRS-572, SRS-828, SRS-829

## Imports
```
from __future__ import annotations
import argparse
import hashlib
import json
import re
import stat
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path
from typing import Any
```

## Definitions

### fn `def _normalize_version(raw: str) -> str` `priv` (L76-86)
- @brief Filename of the bundled prompts release version marker.
- @brief Strip surrounding whitespace and one optional leading `v` from a version string.
- @param raw {str} Raw version or tag string.
- @return {str} Normalized version string.
- @satisfies SRS-829

### fn `def _normalize_dist_name(project_name: str) -> str` `priv` (L89-96)
- @brief Normalize a distribution name per PEP 625 / PEP 427 (`[-_.]+` -> `_`, lowercase).
- @param project_name {str} Raw `[project].name` value.
- @return {str} Normalized archive filename prefix.
- @satisfies SRS-829

### fn `def _add_error(errors: list[dict[str, str]], code: str, target: str, message: str,) -> None` `priv` (L99-114)
- @brief Append one structured error entry to the archive-check error accumulator.
- @param errors {list[dict[str, str]]} Mutable list of structured error dicts.
- @param code {str} Stable machine-readable error code.
- @param target {str} Archive name, resource path, or scope where the defect occurred.
- @param message {str} Human-readable diagnostic message.
- @return {None} Function return value.
- @satisfies SRS-829

### fn `def _read_pyproject_metadata(source_root: Path) -> tuple[str | None, str | None]` `priv` (L117-144)
- @brief Read `[project].name` and `[project].version` from `<source_root>/pyproject.toml`.
- @details Uses stdlib `tomllib` to parse `pyproject.toml` without external dependencies. Complexity: O(F) over file size. Side effects: read-only file read.
- @param source_root {Path} Repository root directory containing `pyproject.toml`.
- @return {tuple[str | None, str | None]} `(project_name, project_version)` tuple.
- @satisfies SRS-828, SRS-829

### fn `def _sha256_bytes(payload: bytes) -> str` `priv` (L147-154)
- @brief Compute lowercase hexadecimal SHA-256 digest of raw bytes.
- @param payload {bytes} Input byte buffer.
- @return {str} 64-character hex SHA-256 digest.
- @satisfies SRS-829

### fn `def _collect_source_resources(source_root: Path, errors: list[dict[str, str]],) -> dict[str, str]` `priv` (L157-301)
- @brief Collect expected SHA-256 digests for all canonical resources in the source tree.
- @details Validates exact non-symlink regular file inventory for the 18 canonical prompts, 4 canonical templates, one protocol, and `prompts-version.txt` under `<source_root>/src/usereq/resources/`. Complexity: O(R) over resource bytes. Side effects: read-only filesystem reads.
- @param source_root {Path} Repository root directory.
- @param errors {list[dict[str, str]]} Mutable error accumulator.
- @return {dict[str, str]} Mapping from resource-relative POSIX path to SHA-256 hex digest.
- @satisfies SRS-274, SRS-829

### fn `def _verify_archive_resource_map(archive_label: str, archive_digests: dict[str, str], expected_digests: dict[str, str], errors: list[dict[str, str]],) -> None` `priv` (L304-346)
- @brief Compare extracted archive resource digests against expected source digests.
- @param archive_label {str} Archive filename label for diagnostics.
- @param archive_digests {dict[str, str]} Resource-relative paths to SHA-256 in archive.
- @param expected_digests {dict[str, str]} Expected resource-relative paths to SHA-256.
- @param errors {list[dict[str, str]]} Mutable error accumulator.
- @return {None} Function return value.
- @satisfies SRS-274, SRS-829

### fn `def _is_tracked_resource_subpath(rel_resource: str) -> bool` `priv` (L349-361)
- @brief Check whether a resource-relative path falls under prompts/, templates/, protocols/, or prompts-version.txt.
- @param rel_resource {str} Path relative to `usereq/resources/`.
- @return {bool} True if the path belongs to the verified resource inventory.
- @satisfies SRS-829

### fn `def _verify_wheel(wheel_path: Path, expected_digests: dict[str, str], errors: list[dict[str, str]],) -> None` `priv` (L364-421)
- @brief Verify canonical resource inventory and SHA-256 parity inside a `.whl` archive.
- @details Reads matching zip entries strictly in memory without extracting to disk, rejecting duplicate members and zip symlinks. Complexity: O(M) over archive bytes. Side effects: read-only file read.
- @param wheel_path {Path} Wheel archive path.
- @param expected_digests {dict[str, str]} Expected resource-relative SHA-256 map.
- @param errors {list[dict[str, str]]} Mutable error accumulator.
- @return {None} Function return value.
- @satisfies SRS-274, SRS-829

### fn `def _verify_sdist(sdist_path: Path, expected_digests: dict[str, str], errors: list[dict[str, str]],) -> None` `priv` (L424-489)
- @brief Verify canonical resource inventory and SHA-256 parity inside a `.tar.gz` sdist.
- @details Reads matching tar members strictly in memory via `extractfile()` without extracting to disk, rejecting non-regular links and duplicate resource members. Complexity: O(M) over archive bytes. Side effects: read-only file read.
- @param sdist_path {Path} Source distribution archive path.
- @param expected_digests {dict[str, str]} Expected resource-relative SHA-256 map.
- @param errors {list[dict[str, str]]} Mutable error accumulator.
- @return {None} Function return value.
- @satisfies SRS-274, SRS-829

### fn `def verify_distribution_archives(dist_dir: Path, source_root: Path, *, expected_version: str | None = None,) -> dict[str, Any]` (L492-633)
- @brief Verify wheel and sdist inventory, version match, and bundled-resource byte parity.
- @details Validates that `dist_dir` contains exactly one `*.whl` and one `*.tar.gz` matching `expected_version` (explicit `--version` or `[project].version` from `<source_root>/pyproject.toml`), rejects stale, duplicate, missing, or wrong-version archives, and verifies exact inventory and SHA-256 parity of all 18 canonical prompts, 4 canonical templates, one protocol, and `prompts-version.txt` inside both archives against `<source_root>/src/usereq/resources/`. Complexity: O(M) over archive and resource bytes. Side effects: strictly read-only filesystem reads.
- @param dist_dir {Path} Directory containing the built distribution archives.
- @param source_root {Path} Repository root containing `pyproject.toml` and `src/usereq/resources/`.
- @param expected_version {str | None} Optional explicit expected version string (leading `v` tolerated).
- @return {dict[str, Any]} Schema-v1 structured verification report (`ok`, `errors`, `manifest`, etc.).
- @satisfies SRS-274, SRS-477, SRS-550, SRS-572, SRS-828, SRS-829

### fn `def format_archive_check_text(report: dict[str, Any]) -> str` (L636-662)
- @brief Render an `archive_check` report dictionary as human-readable text.
- @details Formats pass/fail verdict, expected version, verified wheel/sdist filenames, checked resource count, and every structured error. Complexity: O(E) over error count. Side effects: none.
- @param report {dict[str, Any]} Verification report returned by `verify_distribution_archives`.
- @return {str} Multi-line plain-text summary.
- @satisfies SRS-828, SRS-829

### fn `def _build_arg_parser() -> argparse.ArgumentParser` `priv` (L665-700)
- @brief Build the CLI argument parser for standalone and module execution.
- @return {argparse.ArgumentParser} Configured parser accepting `--dist-dir`, `--source-root`, optional `--version`, and `--json`.
- @satisfies SRS-828, SRS-829

### fn `def main(argv: list[str] | None = None) -> int` (L703-725)
- @brief CLI entrypoint for `python3 -m usereq.archive_check` and bare script execution.
- @details Parses CLI arguments, executes `verify_distribution_archives(...)`, writes either JSON (`--json`) or plain-text summary to stdout, and returns exit code `0` when `report['ok']` is True or `1` otherwise. Complexity: O(M) over archive bytes. Side effects: writes report to stdout.
- @param argv {list[str] | None} Optional CLI argument list; defaults to `sys.argv[1:]`.
- @return {int} Exit code (`0` pass, `1` verification failure).
- @satisfies SRS-828, SRS-829

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_normalize_version`|fn|priv|76-86|def _normalize_version(raw: str) -> str|
|`_normalize_dist_name`|fn|priv|89-96|def _normalize_dist_name(project_name: str) -> str|
|`_add_error`|fn|priv|99-114|def _add_error(errors: list[dict[str, str]], code: str, t...|
|`_read_pyproject_metadata`|fn|priv|117-144|def _read_pyproject_metadata(source_root: Path) -> tuple[...|
|`_sha256_bytes`|fn|priv|147-154|def _sha256_bytes(payload: bytes) -> str|
|`_collect_source_resources`|fn|priv|157-301|def _collect_source_resources(source_root: Path, errors: ...|
|`_verify_archive_resource_map`|fn|priv|304-346|def _verify_archive_resource_map(archive_label: str, arch...|
|`_is_tracked_resource_subpath`|fn|priv|349-361|def _is_tracked_resource_subpath(rel_resource: str) -> bool|
|`_verify_wheel`|fn|priv|364-421|def _verify_wheel(wheel_path: Path, expected_digests: dic...|
|`_verify_sdist`|fn|priv|424-489|def _verify_sdist(sdist_path: Path, expected_digests: dic...|
|`verify_distribution_archives`|fn|pub|492-633|def verify_distribution_archives(dist_dir: Path, source_r...|
|`format_archive_check_text`|fn|pub|636-662|def format_archive_check_text(report: dict[str, Any]) -> str|
|`_build_arg_parser`|fn|priv|665-700|def _build_arg_parser() -> argparse.ArgumentParser|
|`main`|fn|pub|703-725|def main(argv: list[str] | None = None) -> int|


---

# catalog_check.py | Python | 658L | 6 symbols | 11 imports | 19 comments
> Path: `src/usereq/catalog_check.py`
- @brief Offline, zero-write structural validator and multi-provider dry-renderer for prompt catalogs.
- @details Implements `catalog-check --source DIR [--tag TAG] [--json]` without requiring
`--prj-base`, network access, or disk writes. Validates the 18 canonical prompts and
4 canonical templates plus one protocol as non-symlink regular files, checks YAML frontmatter fields,
uniform normalized versions matching optional `--tag`, single trailing `%%ARGS%%`,
canonical install tokens only, zero `%%...%%` in templates, and dry-renders every
prompt in memory across all supported providers verifying `name == req-<stem>`,
zero leftover `%%...%%`, and preserved `$ARGUMENTS` and `{{...}}` placeholders.
- @satisfies SRS-820, SRS-821

## Imports
```
from __future__ import annotations
import hashlib
import re
from collections import Counter
from pathlib import Path
from typing import Any
import yaml
from usereq import skill_render
from .archive_check import (
from .config_schema import VALID_PROVIDER_NAMES
from .srs_tools import SUPPORTED_WORKFLOW_PROTOCOLS
```

## Definitions

### fn `def _normalize_version(raw: str) -> str` `priv` (L54-64)
- @brief Sorted tuple of all supported providers exercised during in-memory dry-rendering.
- @brief Normalize a version or release tag string by trimming whitespace and optional leading `v`.
- @param raw {str} Raw version or tag string.
- @return {str} Normalized version string without leading `v`/`V`.
- @satisfies SRS-820

### fn `def _add_error(errors: list[dict[str, str]], code: str, file_ref: str, message: str) -> None` `priv` (L67-79)
- @brief Append one structured error record to the catalog-check error list.
- @param errors {list[dict[str, str]]} Mutable list of error records.
- @param code {str} Stable machine-readable error code.
- @param file_ref {str} Relative path or scope associated with the error.
- @param message {str} Human-readable diagnostic message.
- @return {None} Function return value.
- @satisfies SRS-820, SRS-821

### fn `def _validate_directory_entries(subdir: Path, subdir_label: str, expected_files: tuple[str, ...], missing_code: str, extra_code: str, errors: list[dict[str, str]],) -> list[tuple[str, Path]]` `priv` (L82-158)
- @brief Validate exact non-symlink regular file inventory inside one catalog subdirectory.
- @param subdir {Path} Subdirectory (`prompts` or `templates`) under source root.
- @param subdir_label {str} Relative subdirectory label (`prompts` or `templates`).
- @param expected_files {tuple[str, ...]} Canonical expected filenames.
- @param missing_code {str} Error code for missing canonical files.
- @param extra_code {str} Error code for unexpected entries.
- @param errors {list[dict[str, str]]} Accumulator for validation errors.
- @return {list[tuple[str, Path]]} Sorted list of `(rel_posix, path)` for valid regular files.
- @satisfies SRS-820

### fn `def _validate_prompt_source_and_render(rel_posix: str, prompt_path: Path, raw_text: str, protocol: str | None, *, errors: list[dict[str, str]],) -> str | None` `priv` (L161-435)
- @brief Validate one prompt's frontmatter, tokens, and dry-rendering for every provider.
- @param rel_posix {str} Catalog-relative POSIX path (`prompts/<name>.md`).
- @param prompt_path {Path} Prompt file path.
- @param raw_text {str} UTF-8 prompt file text.
- @param protocol {str | None} Validated nested rules, absent after a protocol error.
- @param errors {list[dict[str, str]]} Accumulator for validation errors.
- @return {str | None} Normalized `metadata.version` when valid, else None.
- @satisfies SRS-820, SRS-821

### fn `def validate_catalog(source_dir: Path, *, tag: str | None = None,) -> dict[str, Any]` (L438-627)
- @brief Validate a prompt and template catalog directory offline without writing to disk.
- @details Verifies exact presence of the 18 canonical prompts and 4 canonical templates plus one protocol as non-symlink regular UTF-8 files, validates YAML frontmatter, uniform normalized version matching optional `--tag`, single trailing `%%ARGS%%`, canonical install tokens only, zero `%%...%%` tokens in templates, and in-memory dry-rendering across all supported providers verifying `name == req-<stem>`, zero leftover `%%...%%`, and preserved `$ARGUMENTS` and `{{...}}`. Builds a sorted SHA-256 `manifest` over all validated catalog files. Complexity: O(P * V * L) over P prompts, V providers, and content size L. Side effects: none (strictly read-only).
- @param source_dir {Path} Catalog root directory containing `prompts/`, `protocols/` and `templates/`.
- @param tag {str | None} Optional expected release tag (normalized before comparison).
- @return {dict[str, Any]} Schema-v1 catalog-check report dictionary (`ok`, `manifest`, `errors`, `warnings`, version metadata, and counts).
- @satisfies SRS-820, SRS-821

### fn `def format_catalog_check_text(report: dict[str, Any]) -> str` (L630-658)
- @brief Render a `catalog-check` report as concise human-readable text.
- @details Formats catalog source path, OK/FAIL verdict, version, counts, providers, and all structured errors and warnings. Complexity: O(E + W). Side effects: none.
- @param report {dict[str, Any]} Report dictionary produced by `validate_catalog`.
- @return {str} Multi-line plain-text summary.
- @satisfies SRS-820, SRS-821

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_normalize_version`|fn|priv|54-64|def _normalize_version(raw: str) -> str|
|`_add_error`|fn|priv|67-79|def _add_error(errors: list[dict[str, str]], code: str, f...|
|`_validate_directory_entries`|fn|priv|82-158|def _validate_directory_entries(subdir: Path, subdir_labe...|
|`_validate_prompt_source_and_render`|fn|priv|161-435|def _validate_prompt_source_and_render(rel_posix: str, pr...|
|`validate_catalog`|fn|pub|438-627|def validate_catalog(source_dir: Path, *, tag: str | None...|
|`format_catalog_check_text`|fn|pub|630-658|def format_catalog_check_text(report: dict[str, Any]) -> str|


---

# cli.py | Python | 7722L | 225 symbols | 62 imports | 298 comments
> Path: `src/usereq/cli.py`
- @brief CLI entry point implementing the useReq initialization flow.
- @details Handles argument parsing, configuration management, and execution of useReq commands.

## Imports
```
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
from . import config_cli, skill_render
from .archive_check import CANONICAL_SKILL_NAMES
from .config_schema import (
from .project_files import (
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
from .static_check import STATIC_CHECK_LANG_CANONICAL
from .srs_tools import (
from .workflow_state import collect_workflow_state, format_workflow_state_text
from .catalog_check import format_catalog_check_text, validate_catalog
from .release import ReleaseError, resolve_release_context, run_ver
from .release import ReleaseError, resolve_release_context, run_chver
from .release import (
from .srs_tools import init_project
from .srs_tools import format_lint_text, lint_srs_document
from .srs_tools import build_traceability_matrix, format_trace_text
from .srs_tools import diff_srs_against_git
from .srs_tools import compute_impact
from .srs_tools import renumber_srs
from .static_check import run_static_check
import traceback
```

## Definitions

- var `REPO_ROOT = Path(__file__).resolve().parents[2]` (L80)
- var `RESOURCE_ROOT = Path(os.path.abspath(__file__)).parent / "resources"` (L83)
- @brief The absolute path to the repository root.
- var `VERBOSE = False` (L86)
- @brief The absolute lexical path of the packaged resources directory; never resolves symbolic links (SRS-505).
- var `DEBUG = False` (L89)
- @brief Whether verbose output is enabled.
- var `REQUIREMENTS_TEMPLATE_NAME = "Requirements_Template.md"` (L92)
- @brief Whether debug output is enabled.
- var `AUTO_INSTALL_CONFIG_KEY = "auto-install"` (L95)
- @brief Name of the packaged requirements template file.
- var `VALID_PROVIDERS = frozenset(VALID_PROVIDER_NAMES)` (L98)
- @brief Configuration key storing the auto-install enabled flag (SRS-420).
- var `GLOBAL_CONFIG_DIRNAME = ".config"` (L101)
- @brief Valid provider names accepted by ``--enable PROVIDER`` and ``--disable PROVIDER`` (SRS-275, SRS-364).
- var `GLOBAL_CONFIG_APP_DIRNAME = "cli-usereq"` (L104)
- @brief Root configuration directory name located under the user HOME (SRS-387).
- var `GLOBAL_CONFIG_FILENAME = "config.json"` (L107)
- @brief Application subdirectory name under ``~/.config`` (SRS-387).
- var `INSTALLED_SKILLS_MANIFEST_FILENAME = "installed-skills.json"` (L110)
- @brief Canonical user-global configuration JSON filename holding `providers` and `auto-install` (SRS-288, SRS-387).
- var `INSTALLED_SKILLS_MANIFEST_SCHEMA_VERSION = 1` (L113)
- @brief Sibling JSON manifest filename tracking cli-usereq-managed skills per provider (SRS-822).
### fn `def home_dir() -> Path` (L116-124)
- @brief Schema version stored inside `installed-skills.json` (SRS-822).
- @brief Resolve the user HOME directory used for user-level CLI configuration.
- @details Single indirection point over ``Path.home()`` so tests and embedders can redirect all user-level provider and configuration paths deterministically. Complexity: O(1).
- @return {Path} Absolute user HOME directory path.
- @satisfies SRS-381, SRS-387

### fn `def get_global_config_path() -> Path` (L127-141)
- @brief Resolve the user-global configuration file path.
- @details Builds ``~/.config/cli-usereq/config.json`` from the effective home directory returned by :func:`home_dir`; the file persists only the global-scoped keys `providers` and `auto-install` (SRS-288, SRS-774). Complexity: O(1).
- @return {Path} Absolute path of the user-global configuration file.
- @satisfies SRS-288, SRS-387

### fn `def get_installed_skills_manifest_path() -> Path` (L144-153)
- @brief Resolve the sibling managed-skills manifest file path under user configuration.
- @details Composes `<global_config_dir>/installed-skills.json` beside `config.json` so managed skill ownership tracking never mutates `config.json` or `.usereq.conf` (SRS-418, SRS-419, SRS-822). Complexity: O(1). Side effects: none.
- @return {Path} Absolute path of `installed-skills.json`.
- @satisfies SRS-418, SRS-419, SRS-822

### fn `def get_project_config_path(project_base: Path) -> Path` (L156-168)
- @brief Resolve the project-local configuration file path.
- @details Composes `<project_base>/.usereq.conf` lexically from the validated `--prj-base` project base; existence is never tested here. The file persists only `static-check` as a canonical key (project directories are hardcoded to `usereq/docs`, `tests`, and `src`), saving missing defaults on explicit write while preserving unknown third-party keys (SRS-768, SRS-769, SRS-770, SRS-788, SRS-789, SRS-798).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {Path} Absolute path of the project-local configuration file.
- @satisfies SRS-768, SRS-769, SRS-770, SRS-798

### fn `def guidelines_dir() -> Path` (L171-181)
- @brief Resolve the packaged guidelines directory of the running installation.
- @details Composes the packaged resources root of the running installation with the non-configurable ``guidelines`` suffix so installed skills reference the resources shipped with this installation instead of any external copy (SRS-360, SRS-497); composition is lexical and never resolves symbolic links (SRS-505).
- @return {Path} Absolute path of the packaged guidelines directory.
- @satisfies SRS-360, SRS-497, SRS-505

### fn `def templates_dir() -> Path` (L184-194)
- @brief Resolve the packaged document-template directory of the running installation.
- @details Composes the packaged resources root of the running installation with the non-configurable ``templates`` suffix feeding the ``%%TEMPLATE_PATH%%`` substitution so installed skills reference the templates shipped with this installation (SRS-498); composition is lexical and never resolves symbolic links (SRS-505).
- @return {Path} Absolute path of the packaged templates directory.
- @satisfies SRS-495, SRS-498, SRS-505

### fn `def format_home_relative_path(path: Path) -> str` (L197-219)
- @brief Render an absolute path in ``~/`` home-relative form.
- @details Returns ``~`` for the HOME directory, ``~/<rel>`` with POSIX separators for any path under HOME, and the absolute string for paths outside HOME. Normalization is strictly lexical via ``os.path.abspath``: symbolic links are never resolved, so a symlinked ``~/.config`` or packaged resources directory still renders lexically and the hardcoded provider skills roots of SRS-382..SRS-386, SRS-486, and SRS-493 render verbatim (SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515). No filesystem access occurs beyond path composition. Complexity: O(1). Side effects: none.
- @param path {Path} Absolute path to render.
- @return {str} Home-relative rendering when the path is under HOME, otherwise absolute.
- @satisfies SRS-385, SRS-402, SRS-403, SRS-463, SRS-498, SRS-505, SRS-515

### fn `def provider_skills_root(provider: str) -> Path` (L222-252)
- @brief Resolve the user-level skills installation root for one provider.
- @details Maps each supported provider to its hardcoded directory under the effective user HOME, including ``~/.vibe/skills`` for Mistral Vibe. Paths are computed lazily from :func:`home_dir` so HOME redirection stays consistent across a single process run. Skills are the only supported artifact type (SRS-381). Complexity: O(1). Side effects: none.
- @param provider {str} Provider selector from ``VALID_PROVIDER_NAMES``.
- @return {Path} Absolute user-level skills target directory for the provider.
- @throws {ReqError} Raised with exit code 1 when the provider defines no user-level skills root.
- @satisfies SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-354, SRS-486, SRS-493, SRS-837

### fn `def provider_skills_path(provider: str) -> str` (L255-266)
- @brief Render the home-relative hardcoded skills root shown in the `show` Providers table.
- @details Formats the path from :func:`provider_skills_root` through :func:`format_home_relative_path` as a `~/`-prefixed POSIX path without resolving symbolic links. Complexity: O(1). Side effects: none.
- @param provider {str} Provider selector from ``VALID_PROVIDER_NAMES``.
- @return {str} Home-relative skills installation root such as ``~/.pi/agent/skills``.
- @throws {ReqError} Raised with exit code 1 when the provider is unknown.
- @satisfies SRS-462, SRS-463, SRS-485

- var `INVALID_WT_NAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f\s]')` (L269)
### fn `def validate_provider_name(name: str) -> str` (L273-293)
- @brief Regex matching characters invalid in both Linux and Windows directory names.
- @brief Validate one provider name token supplied via ``--enable`` or ``--disable``.
- @details Normalizes the token to lowercase and validates membership in :data:`VALID_PROVIDERS`; unknown tokens raise a deterministic English `ReqError` payload identifying the invalid token (SRS-278, SRS-422). Complexity: O(1). No side effects.
- @param name {str} Raw provider name token as supplied on the command line or read from the persisted `"providers"` array.
- @return {str} Normalized lowercase provider name.
- @throws {ReqError} Raised with exit code 1 when the token is not a valid provider.
- @satisfies SRS-275, SRS-278, SRS-364, SRS-422

### fn `def resolve_provider_configs(provider_names: list[str],) -> dict[str, bool]` (L296-317)
- @brief Resolve per-provider enablement from ``--enable PROVIDER`` names only.
- @details Initializes every provider as disabled, validates each supplied name through :func:`validate_provider_name`, and marks validated providers as enabled; enabling a provider implicitly enables its skills, the only supported artifact (SRS-035, SRS-464). Complexity: O(N) in provider-name token count. No external side effects.
- @param provider_names {list[str]} Raw provider name strings from ``--enable`` or the persisted `"providers"` array.
- @return {dict[str, bool]} Mapping provider -> enabled flag covering every valid provider.
- @throws {ReqError} Raised when a provider name is unknown (SRS-278).
- @see validate_provider_name
- @satisfies SRS-275, SRS-279, SRS-364

- var `ANSI_BRIGHT_RED = "\033[91m"` (L320)
- var `ANSI_BRIGHT_GREEN = "\033[92m"` (L323)
- @brief ANSI escape prefix for bright red terminal output.
- var `ANSI_RESET = "\033[0m"` (L326)
- @brief ANSI escape prefix for bright green terminal output.
- var `RELEASE_CHECK_TIMEOUT_SECONDS = 2.0` (L329)
- @brief ANSI escape sequence that resets terminal style.
- var `RELEASE_CHECK_IDLE_DELAY_SECONDS = 3600` (L332)
- @brief Hardcoded default timeout for startup release-check HTTP calls.
- var `RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS = 86400` (L335)
- @brief Hardcoded startup release-check idle-delay in seconds.
- var `TOOL_PROGRAM_NAME = "cli-usereq"` (L338)
- @brief Hardcoded startup release-check idle-delay in seconds for API rate limiting.
- var `TOOL_RECEIPT_FILENAME = "uv-receipt.toml"` (L344)
- @brief Hardcoded uv tool requirement name matching the PyPI distribution name of this package (SRS-435).
- @details Used as the target of `uv tool install`/`uv tool uninstall` commands; it matches the
`[project].name` distribution name registered in the PyPI trusted publisher for repository
`Ogekuri/CLI-useReq` (SRS-343, SRS-344, SRS-433, SRS-435).
- var `NON_REGISTRY_REQUIREMENT_KEYS = (` (L347)
- @brief Canonical uv tool receipt filename recording the installed requirement source (SRS-343, SRS-440).
- var `RELEASE_CHECK_PROGRAM_NAME = "usereq"` (L361)
- @brief Receipt requirement keys marking a uv tool source other than the PyPI index (SRS-440).
- @details `uv` records the resolved source of every installed tool requirement in its receipt;
any of these keys means the requirement does not resolve from the PyPI index, so the plain
`--upgrade` form cannot replace the installed distribution (SRS-343, SRS-440).
- var `GITHUB_REPOSITORY_OWNER = "Ogekuri"` (L366)
- @brief Program identifier used in release-check idle-state cache directory.
- @details Fixes the idle-state cache path to `~/.cache/usereq/check_version_idle-time.json`
independently of the PyPI distribution name `cli-usereq` (SRS-345, SRS-346).
- var `GITHUB_REPOSITORY_NAME = "CLI-useReq"` (L369)
- @brief Hardcoded GitHub owner used by upgrade and release-check endpoints.
- var `RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME = ".cache"` (L372)
- @brief Hardcoded GitHub repository used by upgrade and release-check endpoints.
- var `RELEASE_CHECK_IDLE_FILENAME = "check_version_idle-time.json"` (L375)
- @brief Root cache directory name located under `$HOME`.
- var `GITHUB_RELEASES_LATEST_URL = (` (L378)
- @brief Canonical release-check idle-state JSON filename.
- var `GITHUB_UPGRADE_SOURCE = (` (L387)
- @brief Hardcoded GitHub API endpoint queried by `--ver`/`--version` and `--upgrade --develop` (SRS-442, SRS-451).
- @details Intermediate and test releases are published on GitHub; this endpoint resolves the
latest tagged release independently of the branch holding the tag. The default `--upgrade`
path never queries it and installs from the PyPI index (SRS-343, SRS-440).
- var `PYPI_PROJECT_JSON_URL = "https://pypi.org/pypi/cli-usereq/json"` (L394)
- @brief Hardcoded git source base used only by `--upgrade --develop` (alias `--dev`) installs (SRS-440, SRS-445).
- @details The uv `--from` reference appends `@<TAG>` with the raw SRS-451 release tag so the
install pins the latest tagged release regardless of the branch holding the tag (SRS-452).
- var `UNKNOWN_VERSION_LABEL = "unknown"` (L400)
- @brief Hardcoded PyPI JSON API endpoint for latest-version resolution (SRS-430).
- @details The startup release-check and `--ver`/`--version` read `info.version` from this
endpoint; PyPI is the sole source for version verification and default self-upgrade
(SRS-343, SRS-441, SRS-442).
- var `VERSION_REPORT_LABEL_WIDTH = 18` (L403)
- @brief Label printed by `--ver`/`--version` when a remote latest version cannot be fetched (SRS-442).
- var `FORCE_ONLINE_RELEASE_CHECK = False` (L406)
- @brief Left-justified label-field width aligning the `: <version>` column of every `--ver`/`--version` line (SRS-518).
### class `class ReqError(Exception)` : Exception (L410-425)
- @brief Startup-scoped override that bypasses release-check idle-state gating when enabled.
- @brief Dedicated exception for expected CLI errors.
- @details This exception is used to bubble up known error conditions that should be reported to the user without a stack trace.
- fn `def __init__(self, message: str, code: int = 1) -> None` `priv` (L415-425)
  - @brief Dedicated exception for expected CLI errors.
  - @brief Initialize an expected CLI failure payload.
  - @details This exception is used to bubble up known error conditions that should be reported to the user without a stack trace.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @param message Human-readable error message.
  - @param code Process exit code bound to the failure category.
  - @return {None} Function return value.

### fn `def log(msg: str) -> None` (L428-435)
- @brief Prints an informational message.
- @details Implements the log function behavior with deterministic control flow.
- @param msg The message string to print.
- @return {None} Function return value.

### fn `def dlog(msg: str) -> None` (L438-446)
- @brief Prints a debug message if debugging is active.
- @details Implements the dlog function behavior with deterministic control flow.
- @param msg The debug message string to print.
- @return {None} Function return value.

### fn `def vlog(msg: str) -> None` (L449-457)
- @brief Prints a verbose message if verbose mode is active.
- @details Implements the vlog function behavior with deterministic control flow.
- @param msg The verbose message string to print.
- @return {None} Function return value.

### fn `def build_parser() -> argparse.ArgumentParser` (L460-1310)
- @brief Builds the CLI argument parser.
- @details Defines all supported CLI arguments, flags, and help texts. Provider enablement is configured exclusively via the repeatable ``--enable PROVIDER`` argument, which accepts only the provider CLI name exactly like ``--disable PROVIDER`` (SRS-275, SRS-034); skills are the only supported artifact type. Every SRS-408 analysis subcommand accepts the global base arguments ``--prj-base`` and ``--git-base`` both before and after the subcommand token; ``--prj-base`` is mandatory only for the SRS-396 project-scan subcommands (enforced by ``_require_prj_base``) and ``--git-base`` is never mandatory for any SRS-408 subcommand (SRS-392, SRS-393, SRS-396, SRS-397, SRS-410). The SRS-657 commands (``test-static-check``, ``git-check``, ``docs-check``, ``git-wt-name``, ``git-wt-create``, ``git-wt-delete``) are bare subcommand tokens without the ``--`` prefix (SRS-657); removed directory commands (``set-docs-dir``, ``set-src-dir``, ``set-tests-dir``) and legacy ``--``-prefixed forms are not parsed (SRS-658) and the global base arguments are accepted before and after each of these tokens (SRS-659). The ``--force`` auxiliary argument is accepted by ``--upgrade`` (with or without ``--develop``/``--dev``) and forces full package download and complete reinstallation (SRS-508, SRS-511). The ``audit`` subcommand accepts optional ``--prj-base`` context, audits every configured static-check entry installation, and never requires ``--prj-base`` (SRS-621..SRS-628). Static-check configuration is project-scoped: the static-check configuration flags require ``--prj-base`` and persist in ``<prj-base>/.usereq.conf`` (SRS-769, SRS-772); project directories are hardcoded to ``usereq/docs``, ``tests``, and ``src`` (SRS-359, SRS-361, SRS-362); ``show`` accepts optional ``--prj-base`` (SRS-773), while ``install``, ``uninstall``, and ``check`` operate exclusively on user-level CLI skills directories under HOME (SRS-381, SRS-447, SRS-755).
- @return Configured ArgumentParser instance.
- @satisfies SRS-275, SRS-364

### fn `def parse_args(argv: list[str] | None = None) -> Namespace` (L1313-1320)
- @brief Parses command-line arguments into a namespace.
- @details Implements the parse_args function behavior with deterministic control flow.
- @param argv List of arguments (defaults to sys.argv).
- @return Namespace containing parsed arguments.

### fn `def load_package_version() -> str` (L1323-1335)
- @brief Reads the package version from __init__.py.
- @details Implements the load_package_version function behavior with deterministic control flow.
- @return Version string extracted from the package.
- @throws ReqError If version cannot be determined.

### fn `def maybe_print_version(argv: list[str], pypi_latest: str | None = None) -> bool` (L1338-1386)
- @brief Handles --ver/--version by printing installed, PyPI latest, and GitHub latest versions in aligned columns.
- @details When `--ver`/`--version` is present, prints exactly three stdout lines in order: installed version, PyPI latest version, GitHub latest version. Each line renders `<LABEL>` left-justified in :data:`VERSION_REPORT_LABEL_WIDTH` characters followed by `: <version>` so the version numbers align in one column (SRS-441, SRS-518); the labels are `Current Installed`, `Latest @ PyPI`, and `Latest @ GitHub`; fetch failures degrade to the `unknown` label without raising (SRS-442).
- @param argv Command line arguments to check.
- @param pypi_latest {Optional[str]} PyPI latest version already fetched by the startup release-check; when None, a direct PyPI JSON API fetch is attempted (SRS-441, SRS-442).
- @return {bool} True if version output was printed, False otherwise.
- @satisfies SRS-441, SRS-442, SRS-518

### fn `def _resolve_github_upgrade_tag() -> str` `priv` (L1389-1417)
- @brief Resolve the raw latest GitHub release tag for `--upgrade --develop` installations.
- @details Queries `GITHUB_RELEASES_LATEST_URL` through `fetch_github_latest_version(raw_tag=True)` and returns the raw `tag_name` value with the optional `v` prefix preserved so the uv `--from` reference targets an existing git tag regardless of the branch holding it (SRS-451). Maps fetch exceptions and empty payloads to one English `ReqError` so no uv process is spawned (SRS-453). Complexity: O(1). Side effects: one HTTP request.
- @return {str} Raw latest release tag, e.g. `v0.0.76`.
- @throws {ReqError} Raised with exit code 1 when the GitHub query fails or returns no tag (SRS-453).
- @satisfies SRS-451, SRS-453

### fn `def _installed_tool_uses_registry_source() -> bool` `priv` (L1420-1471)
- @brief Detect whether the installed `cli-usereq` uv tool requirement resolves from the PyPI index.
- @details Resolves the effective uv tool root through `uv tool dir` and reads the canonical `TOOL_RECEIPT_FILENAME` requirement record of `TOOL_PROGRAM_NAME`. A record declaring any `NON_REGISTRY_REQUIREMENT_KEYS` entry (`git`, `url`, `path`, `editable`, `rev`, `tag`, `branch`) reports a non-registry source: `uv tool install <name> --upgrade` then re-resolves that non-registry source instead of the PyPI index, so a `--develop` installation would never return to the production channel (SRS-440). Missing `uv`, a failing `uv tool dir`, an absent receipt, an unparsable receipt, and non-mapping payloads all report the registry assumption so the documented SRS-343 command stays byte-identical when the source cannot be proven non-registry. Complexity: O(1) plus one `uv tool dir` subprocess. Side effects: one read-only subprocess and one read-only file read.
- @return {bool} True when the installed requirement is registry-sourced or undeterminable; False when the receipt records a non-PyPI source.
- @note Command construction only: this helper never mutates the tool environment.
- @see run_upgrade
- @satisfies SRS-343, SRS-440

### fn `def run_upgrade(use_github: bool = False, force: bool = False) -> bool` (L1474-1548)
- @brief Executes the upgrade using uv from the PyPI index or the latest GitHub release tag.
- @details Builds the standard `uv tool install cli-usereq` command against the PyPI index by default (SRS-343); without `force` no forcing option (`--force`, `--reinstall`) is passed so the standard install/update process runs unchanged, and `--upgrade --refresh` is appended so uv revalidates cached index data, resolves and installs the latest PyPI version instead of reusing the already-installed tool version; without `--refresh` the resolution could be served from cached simple-index HTTP data and the first invocation would reinstall the stale resolved version instead of the latest published release (SRS-343, SRS-440). When the installed tool requirement does not resolve from the PyPI index (for example an installation produced by `--upgrade --develop`), `--upgrade` alone re-resolves that non-registry source and never installs the production release, so `_installed_tool_uses_registry_source()` decides whether the single uv option `--force` must be appended: forcing makes uv discard the recorded git/URL/path requirement and install the PyPI distribution, which restores the production channel and downgrades when the production version is older (SRS-440). On a registry-sourced installation the command keeps the SRS-343 base form `uv tool install cli-usereq` plus only the upgrade and cache freshness options `--upgrade --refresh`. When `force` is True the command becomes the forced reinstallation form `uv tool install cli-usereq --force --reinstall --refresh` (SRS-509). When `use_github` is True, resolves the latest GitHub release tag through `_resolve_github_upgrade_tag()` (SRS-451) and appends `--from git+https://github.com/Ogekuri/CLI-useReq.git@<TAG>` regardless of the branch holding that tag (SRS-440, SRS-452, SRS-510); the git source spec re-resolves the requested tag on every invocation, so no additional upgrade option is needed. Executes the command only on Linux; on non-Linux platforms prints the manual command, skips uv execution, and returns False.
- @param use_github {bool} When True, install the latest tagged GitHub release instead of the PyPI index (`--upgrade --develop` or equivalent alias `--dev`, SRS-440, SRS-445).
- @param force {bool} When True, append `--force --reinstall --refresh` so uv re-downloads the package and fully reinstalls it (`--upgrade --force`, SRS-508, SRS-509, SRS-510).
- @return {bool} True when Linux `uv` upgrade completed successfully; False when skipped on non-Linux.
- @throws {ReqError} When the SRS-451 GitHub tag resolution fails (exit code 1, SRS-453) or when the uv process fails.
- @note Tag resolution and the installed-source probe precede the platform gate so the non-Linux manual command embeds the resolved tag and the effective source switch (SRS-452).
- @note The `--develop`/`--dev` argv alias mapping to `use_github=True` and the `--force` argv token mapping to `force=True` are resolved by `main(...)` before calling this function.
- @satisfies SRS-343, SRS-440, SRS-445, SRS-451, SRS-452, SRS-453, SRS-508, SRS-509, SRS-510

### fn `def run_uninstall() -> None` (L1551-1581)
- @brief Executes the uninstallation using uv.
- @details Implements the run_uninstall function behavior with deterministic control flow.
- @return {None} Function return value.
- @throws ReqError If uninstall fails.
- @satisfies SRS-344, SRS-346

### fn `def normalize_release_tag(tag: str) -> str` (L1584-1594)
- @brief Normalizes the release tag by removing a 'v' prefix if present.
- @details Implements the normalize_release_tag function behavior with deterministic control flow.
- @param tag The raw tag string.
- @return The normalized version string.

### fn `def parse_version_tuple(version: str) -> tuple[int, ...] | None` (L1597-1619)
- @brief Converts a version into a numeric tuple for comparison.
- @details Accepts versions in 'X.Y.Z' format (ignoring any non-numeric suffixes).
- @param version The version string to parse.
- @return Tuple of integers or None if parsing fails.

### fn `def is_newer_version(current: str, latest: str) -> bool` (L1622-1638)
- @brief Returns True if latest is greater than current.
- @details Implements the is_newer_version function behavior with deterministic control flow.
- @param current The current installed version string.
- @param latest The latest available version string.
- @return True if update is available, False otherwise.

### fn `def parse_github_owner_repository(remote_url: str) -> tuple[str, str] | None` (L1641-1665)
- @brief Extract GitHub owner/repository from a git remote URL.
- @details Supports SSH (`git@github.com:owner/repo.git`), HTTPS (`https://github.com/owner/repo.git`), and SSH-scheme (`ssh://git@github.com/owner/repo.git`) forms. Removes optional `.git` suffix.
- @param remote_url Remote URL string from `git remote -v`.
- @return Tuple `(owner, repository)` when URL targets github.com; otherwise None.

### fn `def read_git_remote_verbose(cwd: str | None = None) -> str` (L1668-1685)
- @brief Read git remote definitions using `git remote -v`.
- @details Executes `git remote -v` with deterministic stderr capture and text decoding. When `cwd` is omitted, the current process working directory is used.
- @param cwd Optional working directory override for git execution context.
- @return Raw stdout output generated by `git remote -v`.
- @throws subprocess.CalledProcessError If git returns a non-zero status.

### fn `def resolve_github_owner_repository_from_active_remotes() -> tuple[str, str]` (L1688-1746)
- @brief Resolve GitHub owner/repository from active repository remotes.
- @details Reads `git remote -v`, prioritizes `origin` fetch URL, then other fetch remotes, then non-fetch entries, and returns the first parseable github.com owner/repository pair. If the first inspection fails outside the repository root context, retries once from `REPO_ROOT`.
- @return Tuple `(owner, repository)` resolved from active remotes.
- @throws ValueError If no github.com remote URL can be parsed from `git remote -v`.
- @throws ReqError If git remote inspection cannot execute successfully.

### fn `def resolve_pypi_latest_version_url() -> str` (L1749-1756)
- @brief Resolve the PyPI JSON API URL for latest-version resolution.
- @details Returns the static endpoint derived from the PyPI project `cli-usereq`.
- @return {str} Fully-qualified URL `https://pypi.org/pypi/cli-usereq/json`.
- @satisfies SRS-430

### fn `def fetch_pypi_latest_version(timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS,) -> str | None` (L1759-1793)
- @brief Fetch the latest published version of `cli-usereq` from the PyPI JSON API.
- @details Issues `GET https://pypi.org/pypi/cli-usereq/json` with JSON `Accept` headers, parses `info.version`, and normalizes the value through `normalize_release_tag`. Complexity: O(1). Side effects: one HTTP request.
- @param timeout_seconds {float} Timeout for the HTTP GET request.
- @return {Optional[str]} Normalized latest version string; None when `info.version` is absent or not a non-empty string.
- @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
- @throws {urllib.error.URLError} On network-level failures.
- @throws {TimeoutError} When the request exceeds `timeout_seconds`.
- @throws {json.JSONDecodeError} When the response body is not valid JSON.
- @satisfies SRS-430, SRS-442

### fn `def fetch_github_latest_version(timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS, *, raw_tag: bool = False,) -> str | None` (L1796-1835)
- @brief Fetch the latest GitHub release version from the GitHub latest-release API.
- @details Issues `GET https://api.github.com/repos/Ogekuri/CLI-useReq/releases/latest` with GitHub JSON `Accept` headers and parses `tag_name`. The endpoint answers with the latest tagged release independently of the branch holding the tag. Normalized output feeds the `--ver`/`--version` display (SRS-441, SRS-442); raw output feeds the `--upgrade --develop` tag resolution (SRS-451). The startup release-check never calls this function (SRS-430). Complexity: O(1). Side effects: one HTTP request.
- @param timeout_seconds {float} Timeout for the HTTP GET request.
- @param raw_tag {bool} When True, return the raw `tag_name` value with its optional `v` prefix preserved; when False, normalize through `normalize_release_tag`.
- @return {Optional[str]} Latest GitHub release tag: raw whitespace-stripped `tag_name` when `raw_tag` is True, `v`-prefix-stripped otherwise; None when `tag_name` is absent or not a non-empty string.
- @throws {urllib.error.HTTPError} When the endpoint answers with an HTTP error status.
- @throws {urllib.error.URLError} On network-level failures.
- @throws {TimeoutError} When the request exceeds `timeout_seconds`.
- @throws {json.JSONDecodeError} When the response body is not valid JSON.
- @satisfies SRS-442, SRS-451

### fn `def format_unix_timestamp_utc(timestamp_seconds: int) -> str` (L1838-1848)
- @brief Convert a Unix timestamp into a UTC human-readable string.
- @details Implements deterministic UTC conversion for release-check idle-state persistence.
- @param timestamp_seconds Unix timestamp in seconds.
- @return UTC datetime string in ISO-like `YYYY-MM-DDTHH:MM:SSZ` format.

### fn `def get_release_check_idle_file_path(program_name: str = RELEASE_CHECK_PROGRAM_NAME,) -> Path` (L1851-1866)
- @brief Resolve idle-state file path for startup release-check throttling.
- @details Builds the path using the effective home directory returned by `Path.home()`.
- @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
- @return Absolute path `$HOME/.cache/<program_name>/check_version_idle-time.json`.
- @satisfies SRS-345

### fn `def cleanup_release_check_idle_state_cache(program_name: str = RELEASE_CHECK_PROGRAM_NAME,) -> None` (L1869-1890)
- @brief Delete release-check idle-state file and remove empty cache directory.
- @details Deletes `$HOME/.cache/<program_name>/check_version_idle-time.json` when present; removes `$HOME/.cache/<program_name>` only when it exists and has no remaining entries.
- @param program_name Program identifier used as cache subdirectory under `$HOME/.cache`.
- @throws OSError If filesystem operations fail.
- @satisfies SRS-346

### fn `def read_release_check_idle_state(file_path: Path) -> dict[str, int | str] | None` (L1893-1955)
- @brief Read and validate release-check idle-state JSON.
- @details Validates required keys `last_success_timestamp`, `last_success_human_readable_timestamp`, `idle_until_timestamp`, and `idle_until_human_readable_timestamp`; timestamps are normalized to integers.
- @param file_path Absolute idle-state JSON path under `$HOME`.
- @return Normalized idle-state dictionary or None when file does not exist.
- @throws OSError If file read fails.
- @throws json.JSONDecodeError If file content is not valid JSON.
- @throws ValueError If required keys are missing or value types are invalid.

### fn `def should_execute_release_check(idle_state: Mapping[str, Any] | None, now_timestamp: int,) -> bool` (L1958-1976)
- @brief Decide whether startup release-check should execute in current invocation.
- @details Executes release-check when state is missing and skips only while the persisted `idle_until_timestamp` is greater than the current timestamp.
- @param idle_state Parsed idle-state payload or None when unavailable.
- @param now_timestamp Current Unix timestamp in seconds.
- @return True when release-check must execute; False when still in idle window.
- @satisfies SRS-348

### fn `def parse_retry_after_seconds(retry_after_header: str | None, now_timestamp: int,) -> int | None` (L1979-2008)
- @brief Parse an HTTP `Retry-After` header value into non-negative seconds.
- @details Supports integer-second values and HTTP-date values; HTTP-date values are converted to a delta from `now_timestamp`.
- @param retry_after_header Raw `Retry-After` header value.
- @param now_timestamp Current Unix timestamp in seconds.
- @return Retry delay in seconds when parsing succeeds; otherwise None.

### fn `def write_release_check_idle_state_payload(file_path: Path, last_success_timestamp: int, idle_until_timestamp: int,) -> None` (L2011-2038)
- @brief Persist canonical release-check idle-state payload to disk.
- @details Serializes both numeric and UTC human-readable timestamps for the success instant and the idle-until instant.
- @param file_path Absolute idle-state JSON path.
- @param last_success_timestamp Unix timestamp of the last successful release-check.
- @param idle_until_timestamp Unix timestamp until startup release-check remains disabled.
- @throws OSError If file write fails.

### fn `def write_release_check_idle_state(file_path: Path, now_timestamp: int, idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,) -> None` (L2041-2060)
- @brief Persist release-check idle-state after a successful remote check.
- @details Computes `idle_until_timestamp = now_timestamp + idle_delay_seconds` and persists canonical idle-state keys.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Successful check timestamp in seconds.
- @param idle_delay_seconds Fixed idle-delay length in seconds.
- @throws OSError If file write fails.
- @satisfies SRS-349

### fn `def write_failed_release_check_idle_state(file_path: Path, now_timestamp: int, idle_state: Mapping[str, Any] | None, idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,) -> None` (L2063-2092)
- @brief Persist idle-state after a startup release-check failure.
- @details Computes `idle_until_timestamp = now + idle_delay_seconds`, rewrites the canonical idle-state payload on every failure, and preserves the previous successful timestamp when available.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Current Unix timestamp in seconds.
- @param idle_state Existing parsed idle-state payload or None.
- @param idle_delay_seconds Fixed failure idle-delay length in seconds.
- @throws OSError If file write fails.
- @satisfies SRS-350, SRS-351

### fn `def persist_failed_release_check_idle_state(file_path: Path, now_timestamp: int, idle_state: Mapping[str, Any] | None, idle_delay_seconds: int = RELEASE_CHECK_IDLE_DELAY_SECONDS,) -> None` (L2095-2122)
- @brief Persist failure idle-state and report write failures.
- @details Delegates failure idle-state persistence to `write_failed_release_check_idle_state(...)`; converts `OSError` into the standard bright-red stderr diagnostic without swallowing the original release-check failure.
- @param file_path Absolute idle-state JSON path.
- @param now_timestamp Current Unix timestamp in seconds.
- @param idle_state Existing parsed idle-state payload or None.
- @param idle_delay_seconds Fixed failure idle-delay length in seconds.
- @return {None} Function return value.
- @satisfies SRS-350, SRS-351

### fn `def maybe_notify_newer_version(timeout_seconds: float = RELEASE_CHECK_TIMEOUT_SECONDS,) -> str | None` (L2125-2259)
- @brief Executes idle-gated online PyPI version check and prints bright colored status messages.
- @details Reads idle-state from `$HOME/.cache/usereq/check_version_idle-time.json`, skips remote requests when idle window is active unless startup context enables `FORCE_ONLINE_RELEASE_CHECK`, fetches the latest version from the PyPI JSON API (SRS-430) when due, compares versions, prints a bright-green update message only for newer versions, persists a 3600-second idle-delay after successful HTTP/JSON validation, prints bright-red diagnostics on every failure, rewrites idle-state JSON on every failure, uses an 86400-second idle-delay for `HTTPError`, `URLError`, and `TimeoutError`, and uses the default 3600-second idle-delay for other release-check failures.
- @param timeout_seconds Time to wait for the version check response.
- @return {Optional[str]} The fetched PyPI latest version on successful validation; None when the check is idle-gated or fails.
- @satisfies SRS-345, SRS-348, SRS-349, SRS-350, SRS-351, SRS-430

### fn `def ensure_doc_directory(path: str, project_base: Path, *, create_missing: bool = False) -> None` (L2262-2297)
- @brief Resolve and validate docs directory path under project base.
- @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @param path {str} Candidate docs directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @return {None} Function return value.
- @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
- @satisfies SRS-359, SRS-392

### fn `def ensure_test_directory(path: str, project_base: Path, *, create_missing: bool = False) -> None` (L2300-2335)
- @brief Resolve and validate tests directory path under project base.
- @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @param path {str} Candidate tests directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @return {None} Function return value.
- @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
- @satisfies SRS-361, SRS-392

### fn `def ensure_src_directory(path: str, project_base: Path, *, create_missing: bool = False) -> None` (L2338-2373)
- @brief Resolve and validate source directory path under project base.
- @details Enforces strict `project_base` containment via `resolve_contained_path` (rejecting absolute paths, `..` traversal, sibling-prefix escapes, and symlinks) and validates directory shape. When `create_missing` is true, creates missing directory and all missing parent directories.
- @param path {str} Candidate source directory path.
- @param project_base {Path} Absolute project base path.
- @param create_missing {bool} Installation-mode flag enabling recursive directory creation.
- @return {None} Function return value.
- @throws {ReqError} Raised with code 5 when path escapes project base, is a symlink, or resolves to a file.
- @satisfies SRS-362, SRS-392

### fn `def make_relative_if_contains_project(path_value: str, project_base: Path) -> str` (L2376-2414)
- @brief Normalizes the path relative to the project root when safely contained.
- @details Uses `Path.relative_to` against the resolved `project_base` without unsafe string prefix trimming, preventing sibling-prefix escapes (SRS-392).
- @param path_value The input path string.
- @param project_base The base path of the project.
- @return The normalized relative path string when strictly contained under project_base; otherwise returns the original uncontained path string so containment checks reject it.
- @satisfies SRS-392

### fn `def resolve_absolute(normalized: str, project_base: Path) -> Path | None` (L2417-2430)
- @brief Resolves the absolute path starting from a normalized value.
- @details Implements the resolve_absolute function behavior with deterministic control flow.
- @param normalized The normalized relative path string.
- @param project_base The project root path.
- @return Absolute Path object or None if normalized is empty.

### fn `def resolve_git_root(target_path: Path) -> Path` (L2433-2459)
- @brief Resolve the git repository root for a given path.
- @param target_path Absolute path that must be inside a git repository.
- @return Absolute path to the git repository root.
- @throws ReqError If the path is not inside a git repository.
- @satisfies SRS-391, SRS-397

### fn `def sanitize_branch_name(branch: str) -> str` (L2462-2469)
- @brief Replace characters incompatible with Linux or Windows paths in a branch name.
- @param branch Raw git branch name.
- @return Sanitized string with incompatible characters replaced by `-`.
- @satisfies SRS-319

### fn `def validate_wt_name(wt_name: str) -> bool` (L2472-2490)
- @brief Validate that a worktree/branch name is safe for paths and Git refs.
- @details Rejects empty strings, `.`, `..`, leading `-` (option injection), internal `..` (path/refspec traversal), trailing `.` (Windows/ref hazard), and characters matched by `INVALID_WT_NAME_RE`. Complexity: O(N). Side effects: none.
- @param wt_name {str} Candidate worktree/branch name.
- @return {bool} True if valid, False otherwise.
- @satisfies SRS-321, SRS-326

### fn `def _project_payload_missing_defaults(raw: Mapping[str, Any]) -> bool` `priv` (L2493-2520)
- @brief Detect whether a project-local raw payload omits any canonical hardcoded default.
- @details Checks `PROJECT_CONFIG_KEYS` (`static-check`) and verifies that every canonical language in `DEFAULT_STATIC_CHECK` exists inside `"static-check"` as a mapping with both `"enabled"` and `"checkers"` (SRS-771, SRS-791, SRS-798, SRS-799). Complexity: O(L) over canonical languages. Side effects: none.
- @param raw {Mapping[str, Any]} Raw JSON object read from `<prj-base>/.usereq.conf`.
- @return {bool} True when at least one canonical project parameter or language field is absent.
- @satisfies SRS-771, SRS-791, SRS-798, SRS-799

### fn `def _merge_project_static_check(raw_sc: Mapping[str, Any] | None,) -> dict[str, dict[str, Any]]` `priv` (L2523-2548)
- @brief Merge validated stored `"static-check"` language entries onto packaged defaults.
- @details Seeds from `default_static_check_map()` (all 20 canonical languages, SRS-424) and overlays each stored language object in `raw_sc`: omitted `"checkers"` inherits the language's packaged default and omitted `"enabled"` derives `"enable"` when non-empty else `"disable"` (SRS-791). Complexity: O(L + E). Side effects: none.
- @param raw_sc {Optional[Mapping[str, Any]]} Validated stored `"static-check"` mapping or None.
- @return {dict[str, dict[str, Any]]} Complete per-language static-check mapping.
- @satisfies SRS-424, SRS-781, SRS-791

### fn `def _sync_project_payload(project_base: Path, *, raw: dict[str, Any] | None = None, persist: bool = False,) -> dict[str, Any]` `priv` (L2551-2619)
- @brief Resolve `<prj-base>/.usereq.conf` with missing defaults strictly in memory by default.
- @details Validates existing JSON/object structure via `_read_project_payload` (exit 11 on malformed JSON or non-object root, SRS-790, SRS-799) and validates any stored `"static-check"` section via `validate_static_check_config` (exit 1 on SRS-781/SRS-782 violations) BEFORE resolving or writing so invalid files are never mutated (SRS-799). Resolves missing canonical defaults strictly in memory while preserving pre-existing values and unknown top-level keys (SRS-771, SRS-789, SRS-798). Only when `persist` is explicitly True and the file is absent or missing canonical defaults does it write atomically with trailing `\n` (SRS-387, SRS-531, SRS-787). Complexity: O(K + L + E). Side effects: none when `persist` is False; at most one atomic write when `persist` is True.
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param raw {Optional[dict[str, Any]]} Pre-read raw payload when already loaded by caller.
- @param persist {bool} When True, persist missing defaults back to disk (default False).
- @return {dict[str, Any]} Complete project payload including all canonical keys.
- @throws {ReqError} Exit 11 on invalid JSON/non-object/write error; exit 1 on `static-check` schema error.
- @satisfies SRS-310, SRS-387, SRS-531, SRS-768, SRS-771, SRS-781, SRS-782, SRS-787, SRS-789, SRS-790, SRS-791, SRS-798, SRS-799

### fn `def load_full_config(project_base: Path) -> dict` (L2622-2635)
- @brief Load ALL parameters from `<prj-base>/.usereq.conf` strictly read-only in memory.
- @details Reads `<project_base>/.usereq.conf`, validates JSON/object structure and any stored `static-check` section, resolves missing hardcoded project defaults in memory without creating or rewriting `<prj-base>/.usereq.conf` (SRS-771, SRS-798, SRS-799), and returns the full dictionary including unknown keys (SRS-310, SRS-789). Complexity: O(K + L + E). Side effects: none (read-only).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {dict} Full dictionary of resolved project parameters and unknown keys.
- @throws {ReqError} Exit 11 on invalid JSON/non-object; exit 1 on `static-check` schema error.
- @satisfies SRS-310, SRS-768, SRS-771, SRS-789, SRS-798, SRS-799

### fn `def save_config(project_base: Path, static_check_config: dict | None = None, providers: list[str] | None = None,) -> None` (L2638-2666)
- @brief Persist static-check parameters in the project-local configuration file.
- @details Read-modify-write of `<prj-base>/.usereq.conf`: updates `static-check` (when supplied), preserves unknown third-party keys, and persists all canonical `static-check` languages without omitting default-equal values (SRS-768, SRS-769, SRS-770, SRS-789, SRS-798). Rejects removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788). `providers` (when truthy) is written to `~/.config/cli-usereq/config.json`.
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param static_check_config Optional dict of static-check config to persist under key `"static-check"`; preserved unchanged when falsy (or filled from packaged defaults when absent).
- @param providers Optional list of provider names to persist under the `"providers"` key of the user-global file (SRS-279).
- @return {None} Function return value.
- @throws ReqError If a configuration file holds invalid JSON, removed keys, or write fails.
- @satisfies SRS-279, SRS-288, SRS-394, SRS-768, SRS-769, SRS-770, SRS-788, SRS-798

### fn `def load_config(project_base: Path | None) -> dict[str, str]` (L2669-2690)
- @brief Return hardcoded project directories after validating `<prj-base>/.usereq.conf` when given.
- @details Project directories are hardcoded to `DOCS_DIR = "usereq/docs"`, `TESTS_DIR = "tests"`, and `SRC_DIR = "src"` (single folder, SRS-359, SRS-361, SRS-362). When `project_base` is provided, reads `<prj-base>/.usereq.conf` strictly read-only to reject invalid JSON, non-object roots, or removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788, SRS-799). Side effects: none (read-only).
- @param project_base {Optional[Path]} Absolute project base resolved from `--prj-base`, or None when the caller carries no project context.
- @return {dict[str, str]} Hardcoded `{"docs-dir": DOCS_DIR, "tests-dir": TESTS_DIR, "src-dir": SRC_DIR}`.
- @throws {ReqError} Exit 11 if `.usereq.conf` is invalid or contains removed directory keys.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-388, SRS-394, SRS-771, SRS-788, SRS-798, SRS-799

### fn `def load_static_check_from_config(project_base: Path | None = None, *, persist_missing: bool = False,) -> dict` (L2693-2730)
- @brief Load the effective `"static-check"` overlay merged over packaged defaults in memory.
- @details Reads `<prj-base>/.usereq.conf` through `_read_project_payload` so malformed JSON or non-object files raise `ReqError` with exit code 11 without mutation (SRS-790, SRS-799). Seeds from `default_static_check_map()` (all 20 packaged defaults, SRS-424) and overlays each stored per-language entry validated through `validate_static_check_config` (SRS-781, SRS-782): an omitted `"checkers"` inherits the language's packaged default and an omitted `"enabled"` derives `"enable"` if non-empty else `"disable"` (SRS-791). Strictly read-only by default (`persist_missing=False`, SRS-771, SRS-798, SRS-799); never creates or rewrites `<prj-base>/.usereq.conf` unless a caller explicitly passes `persist_missing=True`. The user-global file is never consulted (SRS-388). Complexity: O(L + E). Side effects: none by default.
- @param project_base {Optional[Path]} Absolute project base resolved from `--prj-base`, or None when no project context exists (`audit` without `--prj-base`).
- @param persist_missing {bool} When True and `project_base` is provided, explicitly persist missing project defaults back to `<prj-base>/.usereq.conf` (default False).
- @return {dict} Effective mapping of canonical language name to `{"enabled": "enable"|"disable", "checkers": list[dict]}`.
- @throws {ReqError} Exit 11 on invalid JSON/non-object file (SRS-790); exit 1 on SRS-781/SRS-782 schema violations.
- @satisfies SRS-388, SRS-424, SRS-771, SRS-781, SRS-782, SRS-790, SRS-791, SRS-798, SRS-799

### fn `def _static_check_entry_identity(canonical_lang: str, entry: Mapping[str, Any]) -> tuple[str, str, str | None, tuple[str, ...]]` `priv` (L2733-2754)
- @brief Build the canonical identity tuple for one static-check entry.
- @details Identity is defined strictly by language, module, cmd, and params. Unknown/additional keys in ``entry`` are ignored; ``params`` is normalized to a tuple preserving order, and non-list params are treated as empty.
- @param canonical_lang Canonical language key that owns the entry.
- @param entry Static-check entry mapping loaded from config or parsed from CLI.
- @return Tuple ``(canonical_lang, module, cmd, params_tuple)``.
- @satisfies SRS-301

### fn `def load_persisted_providers() -> list[str]` (L2757-2797)
- @brief Load persisted provider names from `~/.config/cli-usereq/config.json` strictly read-only.
- @details Reads the ``"providers"`` key from `~/.config/cli-usereq/config.json` strictly in memory without ever creating or rewriting the global configuration file (SRS-064, SRS-279, SRS-529, SRS-798, SRS-799). Foreign entries (non-string values or unknown provider names) are dropped with one English stderr warning each; returns `[]` on any read or parse error rather than raising. Complexity: O(P) over P stored provider tokens. Side effects: none (read-only; optional stderr warnings for invalid entries).
- @return {list[str]} List of valid provider names; empty list if file or key is missing, config is unreadable/invalid, or no persisted entry is a valid provider name.
- @see SRS-279, SRS-064, SRS-416, SRS-419
- @satisfies SRS-064, SRS-279, SRS-529, SRS-798, SRS-799

### fn `def _read_config_payload() -> dict` `priv` (L2800-2825)
- @brief Read the raw user-global configuration payload without key filtering.
- @details Single read path for global-scoped configuration commands performing read-modify-write updates (SRS-279, SRS-288, SRS-387, SRS-413, SRS-420, SRS-799). Only `providers` and `auto-install` are global-scoped (SRS-774).
- @return {dict} Raw JSON dictionary; empty dict when the file is absent.
- @throws {ReqError} Raised when the file exists but holds invalid JSON or a non-object root payload (exit code 11, SRS-799).
- @satisfies SRS-288, SRS-387, SRS-799

### fn `def _write_config_payload(payload: dict) -> None` `priv` (L2828-2852)
- @brief Write the user-global configuration payload filtered to global-scoped keys.
- @details Creates missing parent directories on first write (SRS-387), always persists all canonical global keys (`providers` defaulting to `[]` and `auto-install` defaulting to `DEFAULT_AUTO_INSTALL` when absent), writes atomically with trailing `\n` via `config_cli.write_config` (SRS-531, SRS-787), never writes `--prj-base`/`--git-base` (SRS-394), and drops every project-scoped key (SRS-288, SRS-769, SRS-798). Complexity: O(P) over P providers. Side effects: atomic user-global config file write.
- @param payload {dict} Full payload; only `GLOBAL_CONFIG_KEYS` entries are written.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 if the atomic write fails.
- @satisfies SRS-288, SRS-387, SRS-394, SRS-420, SRS-531, SRS-769, SRS-787, SRS-798

### fn `def _read_project_payload(project_base: Path) -> dict` `priv` (L2855-2895)
- @brief Read the raw project-local configuration payload without key filtering.
- @details Single read path for project-scoped configuration commands performing read-modify-write updates (SRS-310, SRS-398, SRS-399, SRS-400, SRS-401, SRS-414).
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @return {dict} Raw JSON dictionary stored in `<project_base>/.usereq.conf`; empty dict when the file is absent (SRS-771).
- @throws {ReqError} Raised when the file holds invalid JSON or is not a JSON object (exit code 11).
- @satisfies SRS-310, SRS-768, SRS-771

### fn `def _write_project_payload(project_base: Path, payload: dict) -> None` `priv` (L2898-2926)
- @brief Write the complete project-local configuration payload with all canonical defaults.
- @param project_base {Path} Absolute project base resolved from `--prj-base`.
- @param payload {dict} Resulting payload; all `PROJECT_CONFIG_KEYS` entries (including default-equal values and all canonical `static-check` languages) plus preserved unknown third-party keys are persisted.
- @return {None} Function return value.
- @throws {ReqError} Raised when removed directory keys are present, the existing file is unreadable, a symlink, or the atomic write fails (exit code 11).
- @satisfies SRS-392, SRS-394, SRS-768, SRS-769, SRS-770, SRS-788, SRS-789, SRS-798

### fn `def load_auto_install_enabled() -> bool` (L2929-2948)
- @brief Resolve the persisted auto-install flag strictly read-only with enabled default.
- @details `auto-install` defaults to enabled; absent, unreadable, or invalid configuration falls back to the in-memory default without ever creating or mutating `~/.config/cli-usereq/config.json` (SRS-420, SRS-421, SRS-529, SRS-798, SRS-799). Complexity: O(1). Side effects: none (read-only).
- @return {bool} True unless the configuration stores exactly `false`.
- @satisfies SRS-420, SRS-421, SRS-529, SRS-798, SRS-799

### fn `def apply_enabled_providers(names: list[str]) -> None` (L2951-2978)
- @brief Persist ``--enable PROVIDER`` names replacing the named providers' entries.
- @details Validates every token through `validate_provider_name` (SRS-275, SRS-278), removes all previously persisted entries of the named providers, appends the new names deduplicated in CLI order, and preserves every other provider (SRS-279). No artifact is installed (SRS-276).
- @param names {list[str]} Raw provider name tokens in CLI order.
- @return {None} Function return value.
- @throws {ReqError} Raised on invalid provider tokens with exit code 1 (SRS-278).
- @satisfies SRS-275, SRS-276, SRS-278, SRS-279

### fn `def apply_disabled_providers(names: list[str]) -> None` (L2981-3005)
- @brief Remove the named providers from the persisted `"providers"` array.
- @details Removes every persisted entry of each named provider; absent entries leave the stored list unchanged; when emptied, persists `"providers": []` rather than removing the key (SRS-413, SRS-798). Complexity: O(P). Side effects: atomic user-global config write.
- @param names {list[str]} Provider names supplied via `--disable`.
- @return {None} Function return value.
- @throws {ReqError} Raised on unknown provider tokens with exit code 1 (SRS-422).
- @satisfies SRS-413, SRS-422, SRS-798

### fn `def apply_enable_static_check_specs(project_base: Path, specs: list[str]) -> None` (L3008-3056)
- @brief Persist `--enable-static-check` entries merged onto effective defaults and overrides.
- @details Parses each SPEC (SRS-260), deduplicates within the invocation (SRS-251), validates Command executables (SRS-250, SRS-671), loads effective merged defaults plus stored overrides via `load_static_check_from_config(..., persist_missing=False)` (SRS-424, SRS-781, SRS-782), forces each target language `"enabled"` to `"enable"`, appends only non-duplicate `(language, module, cmd, params)` tuples (SRS-301), preserves unrelated keys (SRS-401, SRS-789), and persists the complete project configuration (including all 20 canonical languages and missing project defaults) to `<prj-base>/.usereq.conf` in one atomic write (SRS-248, SRS-768, SRS-770, SRS-798). Complexity: O(S + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @param specs {list[str]} Raw SPEC strings in CLI order.
- @return {None} Function return value.
- @throws {ReqError} Exit 1 on invalid language/module, missing executable, or schema error; exit 11 on malformed `.usereq.conf`.
- @satisfies SRS-248, SRS-250, SRS-251, SRS-301, SRS-415, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798

### fn `def apply_disable_static_check_specs(project_base: Path, specs: list[str]) -> None` (L3059-3117)
- @brief Disable static-check languages or remove specific checker entries.
- @details Validates every SPEC before mutating storage (SRS-422). Loads effective merged defaults plus stored overrides via `load_static_check_from_config(..., persist_missing=False)` (SRS-424, SRS-781). Bare `LANG` sets the language object to `{"enabled": "disable", "checkers": []}`; `LANG=SPEC` removes matching identity tuples and sets `"enabled"` to `"disable"` when the language's `"checkers"` list becomes empty (SRS-414). Writes through `_write_project_payload` so the complete project configuration (all 20 languages, missing project defaults, and preserved unrelated/unknown keys) is persisted atomically (SRS-401, SRS-768, SRS-769, SRS-770, SRS-789, SRS-798). Complexity: O(S + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @param specs {list[str]} SPEC strings (`LANG` or `LANG=MODULE[,CMD[,PARAM...]]`).
- @return {None} Function return value.
- @throws {ReqError} Exit 1 on unknown language/module or schema violation; exit 11 on malformed `.usereq.conf`.
- @satisfies SRS-414, SRS-415, SRS-422, SRS-424, SRS-768, SRS-769, SRS-770, SRS-772, SRS-781, SRS-798

### fn `def apply_reset_static_check(project_base: Path) -> None` (L3120-3138)
- @brief Reset all static-check language configurations in `<prj-base>/.usereq.conf` to packaged defaults.
- @details Reads `<prj-base>/.usereq.conf` (empty dict if absent; exit 11 on malformed JSON without mutation, SRS-790, SRS-799), replaces the entire `"static-check"` section with `default_static_check_map()` covering all 20 canonical languages with `"enabled": "enable"` and packaged default `"checkers"` (SRS-424, SRS-742), preserves pre-existing unknown third-party keys (SRS-743, SRS-789), rejects removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788), and persists the complete project configuration atomically with trailing `\n` (SRS-744, SRS-768, SRS-770, SRS-787, SRS-798). Complexity: O(K + L + E). Side effects: one atomic project-local config write.
- @param project_base {Path} Absolute project base resolved from mandatory `--prj-base`.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 on malformed `.usereq.conf` or atomic write failure.
- @satisfies SRS-415, SRS-424, SRS-741, SRS-742, SRS-743, SRS-744, SRS-768, SRS-769, SRS-770, SRS-772, SRS-787, SRS-789, SRS-798

### fn `def apply_auto_install_config(enabled: bool) -> None` (L3141-3155)
- @brief Persist the auto-install enabled flag in the user-global configuration file.
- @details Read-modify-write of `~/.config/cli-usereq/config.json` preserving all unrelated global-scoped keys and persisting missing canonical global defaults (SRS-288, SRS-420, SRS-798). Complexity: O(P) over P stored providers. Side effects: one atomic global configuration write.
- @param enabled {bool} Value persisted under `"auto-install"`.
- @return {None} Function return value.
- @throws {ReqError} Exit 11 if the global config is invalid JSON or cannot be written.
- @satisfies SRS-288, SRS-420, SRS-798

### fn `def _is_provider_config_command(args: Namespace) -> bool` `priv` (L3158-3176)
- @brief Check if args request a provider, static-check, or auto-install configuration command.
- @details Provider and auto-install configuration commands only update `~/.config/cli-usereq/config.json`; static-check configuration commands update `<prj-base>/.usereq.conf` and never install artifacts (SRS-276, SRS-413, SRS-414, SRS-415, SRS-420, SRS-741..SRS-744, SRS-769). Complexity: O(1). Side effects: none.
- @param args {Namespace} Parsed CLI namespace.
- @return {bool} True when any configuration flag is present.

### fn `def run_config_commands(args: Namespace) -> None` (L3179-3213)
- @brief Apply every provider, static-check, and auto-install configuration command.
- @details Application order: `--enable`, `--disable`, `--enable-static-check`, `--disable-static-check`, `--reset-static-check`, `--enable-auto-install`, `--disable-auto-install`; each step persists immediately (SRS-275, SRS-413, SRS-414, SRS-420, SRS-741..SRS-744). The static-check steps resolve the mandatory `--prj-base` before any mutation and write `<prj-base>/.usereq.conf` (SRS-415, SRS-772). Complexity: O(P + S + L + E). Side effects: updates global or project config.
- @param args {Namespace} Parsed CLI namespace carrying the configuration flag values.
- @return {None} Function return value.
- @throws {ReqError} If a static-check flag is present and `--prj-base` is absent or invalid.
- @satisfies SRS-275, SRS-276, SRS-413, SRS-414, SRS-415, SRS-420, SRS-741, SRS-742, SRS-743, SRS-744, SRS-772

### fn `def _non_symlink_regular_files(directory: Path) -> list[Path]` `priv` (L3216-3236)
- @brief List non-hidden regular files in one directory without following symbolic links.
- @details Scans ``directory`` with ``os.scandir`` and ``follow_symlinks=False`` so symbolic-link entries are never followed or resolved: symlinked files, symlinked subdirectories, and broken links are excluded, and only entries whose own inode is a regular file are kept (SRS-504). Hidden names starting with ``.`` are excluded. When ``directory`` is itself a symbolic link or is absent, returns an empty list so callers apply their absent-directory fallback instead of reading through the link.
- @param directory {Path} Absolute directory to enumerate.
- @return {list[Path]} Sorted paths of non-symlink regular files.
- @satisfies SRS-504

### fn `def generate_guidelines_file_list() -> str` (L3239-3257)
- @brief Build the `%%GUIDELINES_FILES%%` substitution payload from GUIDELINES_DIR.
- @details Enumerates non-hidden non-symlink regular files in :func:`guidelines_dir` (packaged `resources/guidelines` of the running installation, SRS-360) in deterministic sorted order without following symbolic links (SRS-504) and renders each as a backticked home-relative path (SRS-402). When the directory is absent, symlinked, or empty, renders the home-relative directory itself with a trailing slash.
- @return {str} Comma-separated backticked home-relative paths, or the directory fallback.
- @satisfies SRS-403, SRS-504

### fn `def generate_guidelines_file_names() -> list[str]` (L3260-3272)
- @brief List the bare guideline file names reported after installation.
- @details Returns one bare file name per non-hidden non-symlink regular file in :func:`guidelines_dir` (packaged `resources/guidelines` of the running installation) without following symbolic links (SRS-504, SRS-516); names carry no directory components, and an absent, symlinked, or empty directory yields an empty list.
- @return {list[str]} Bare guideline file names in deterministic sorted order.
- @satisfies SRS-360, SRS-513, SRS-516

### fn `def generate_templates_file_names() -> list[str]` (L3275-3285)
- @brief List the bare template file names reported after installation.
- @details Returns one bare file name per non-hidden non-symlink regular file in :func:`templates_dir` (packaged `resources/templates` of the running installation) without following symbolic links (SRS-516); names carry no directory components, and an absent, symlinked, or empty directory yields an empty list.
- @return {list[str]} Bare template file names in deterministic sorted order.
- @satisfies SRS-498, SRS-514, SRS-516

### fn `def _print_resource_report() -> None` `priv` (L3288-3307)
- @brief Print the compact post-installation packaged-resource report.
- @details Prints the home-relative lexical guidelines directory path ending with `/`, then one comma-separated line of bare guideline file names (SRS-513), then the home-relative lexical templates directory path ending with `/`, then one comma-separated line of bare template file names (SRS-514). Every printed path is composed lexically without resolving symbolic links (SRS-515); an empty enumeration emits no file-name line (SRS-516).
- @return {None} Function return value.
- @satisfies SRS-513, SRS-514, SRS-515, SRS-516

### fn `def ensure_relative(value: str, name: str, code: int) -> None` (L3310-3323)
- @brief Validates that the path is not absolute and raises an error otherwise.
- @details Implements the ensure_relative function behavior with deterministic control flow.
- @param value Input parameter `value`.
- @param name Input parameter `name`.
- @param code Input parameter `code`.
- @return {None} Function return value.

### fn `def write_text_file(dst: Path, text: str) -> None` (L3326-3335)
- @brief Writes text to disk, ensuring the destination folder exists.
- @details Implements the write_text_file function behavior with deterministic control flow.
- @param dst Input parameter `dst`.
- @param text Input parameter `text`.
- @return {None} Function return value.

### fn `def _write_text_atomic(dst: Path, text: str) -> None` `priv` (L3338-3383)
- @brief Atomically write UTF-8 text via same-directory temp file, fsync, and replace.
- @details Refuses symbolic-link destination files, symbolic-link parent directories, and existing directory targets before creating a sibling temporary file, writing UTF-8 bytes, flushing and calling `os.fsync(...)`, and atomically replacing `dst` with `os.replace(...)`. Cleans up the temp file on any failure (SRS-464, SRS-822). Complexity: O(N) in text bytes. Side effects: atomic filesystem write.
- @param dst {Path} Target file path to write atomically.
- @param text {str} UTF-8 text payload to persist.
- @return {None} Function return value.
- @throws {ReqError} Raised with exit code 1 when destination is a symlink, directory, or I/O fails.
- @satisfies SRS-464, SRS-822

### fn `def _read_installed_skills_manifest() -> dict[str, list[str]]` `priv` (L3386-3443)
- @brief Load per-provider managed skill names from `installed-skills.json`.
- @details Refuses symbolic-link manifest paths. Returns an empty mapping when the manifest file does not yet exist; otherwise validates the JSON object and its `providers` map and returns sorted unique skill directory names per provider (SRS-418, SRS-419, SRS-822). Complexity: O(S) over recorded skills. Side effects: read-only filesystem access.
- @return {dict[str, list[str]]} Mapping from provider name to sorted managed skill names.
- @throws {ReqError} Raised with exit code 1 on symlink manifest or invalid JSON structure.
- @satisfies SRS-418, SRS-419, SRS-822

### fn `def _write_installed_skills_manifest(providers_map: Mapping[str, Sequence[str]],) -> None` `priv` (L3446-3470)
- @brief Atomically persist per-provider managed skill names to `installed-skills.json`.
- @details Refuses symlink targets and writes sorted schema-v1 JSON via `_write_text_atomic(...)` without touching `config.json` or `.usereq.conf` (SRS-418, SRS-419, SRS-822). Complexity: O(S log S). Side effects: atomic write to `installed-skills.json`.
- @param providers_map {Mapping[str, Sequence[str]]} Provider-to-managed-skills mapping.
- @return {None} Function return value.
- @throws {ReqError} Raised on symlink destination or atomic write failure.
- @satisfies SRS-418, SRS-419, SRS-822

### fn `def _build_skill_replacements() -> dict[str, str]` `priv` (L3473-3492)
- @brief Build the deterministic install-time token substitution map for skill rendering.
- @details Resolves home-relative lexical guidelines/templates paths without following symlinks or reading any project config (SRS-095, SRS-360, SRS-402, SRS-403, SRS-498, SRS-504, SRS-505, SRS-809). Does not substitute removed project directory tokens (`%%DOC_PATH%%`, `%%SRC_PATHS%%`, `%%TEST_PATH%%`). Complexity: O(G log G) over guideline files. Side effects: read-only probes.
- @return {dict[str, str]} Token-to-value replacement dictionary.
- @satisfies SRS-095, SRS-360, SRS-402, SRS-403, SRS-498, SRS-504, SRS-505, SRS-809

### fn `def _read_packaged_prompt(path: Path) -> str` `priv` (L3495-3508)
- @brief Refuse prompt symlinks, non-files and unreadable content.
- @param path {Path} Packaged prompt location.
- @return {str} Decoded prompt.
- @throws ReqError If the prompt is unsafe or unreadable.
- @satisfies SRS-824, SRS-825

### fn `def _packaged_protocol() -> str` `priv` (L3511-3528)
- @brief Load and validate the shared protocol once per installation or check.
- @return {str} Protocol with headings nested for embedding.
- @throws ReqError On unreadable or invalid protocol resources.
- @satisfies SRS-824, SRS-825, SRS-857

### fn `def _render_skill_document(prompt_name: str, raw_prompt_text: str, replacements: Mapping[str, str], protocol: str, cli_version: str,) -> str` `priv` (L3531-3555)
- @brief Apply the shared renderer against the running CLI version.
- @param prompt_name {str} Packaged prompt stem.
- @param raw_prompt_text {str} UTF-8 prompt content.
- @param replacements {Mapping[str, str]} Lexical install substitutions.
- @param protocol {str} Validated nested contract.
- @param cli_version {str} Running package version.
- @return {str} Expected installed document.
- @throws ReqError On invalid composition or metadata.
- @satisfies SRS-464, SRS-824, SRS-825, SRS-857

### fn `def _is_managed_skill_dir(skill_dir: Path, provider: str, manifest_providers: Mapping[str, Sequence[str]],) -> bool` `priv` (L3558-3605)
- @brief Determine whether a skill directory is owned and managed by `cli-usereq`.
- @details Returns True iff `skill_dir` is a non-symlink `req-*` directory that is either (1) explicitly recorded for `provider` in `installed-skills.json`, or (2) a legacy canonical skill directory whose name belongs to the 17-skill catalog (`CANONICAL_SKILL_NAMES`), containing a regular non-symlink `SKILL.md` whose YAML frontmatter declares `name == skill_dir.name` and a `compatibility` entry referencing `cli-usereq` (SRS-419, SRS-809, SRS-810, SRS-823). User-owned directories such as `req-local` return False and are never pruned or deleted. Complexity: O(L) over frontmatter lines. Side effects: read-only filesystem probe.
- @param skill_dir {Path} Candidate skill directory under a provider skills root.
- @param provider {str} Provider identifier.
- @param manifest_providers {Mapping[str, Sequence[str]]} Parsed `installed-skills.json` providers map.
- @return {bool} True when `skill_dir` is managed by `cli-usereq`; False otherwise.
- @satisfies SRS-419, SRS-809, SRS-810, SRS-823

### fn `def copy_with_replacements(src: Path, dst: Path, replacements: Mapping[str, str]) -> None` (L3608-3621)
- @brief Copies a file substituting the indicated tokens with their values.
- @details Implements the copy_with_replacements function behavior with deterministic control flow.
- @param src Input parameter `src`.
- @param dst Input parameter `dst`.
- @param replacements Input parameter `replacements`.
- @return {None} Function return value.

### fn `def extract_frontmatter(content: str) -> tuple[str, str]` (L3624-3635)
- @brief Extracts front matter and body from Markdown.
- @details Implements the extract_frontmatter function behavior with deterministic control flow.
- @param content Input parameter `content`.
- @return {tuple[str, str]} Function return value.

### fn `def _version_text(value: object) -> str` `priv` (L3638-3646)
- @brief Normalize one parsed YAML version scalar to a stripped string.
- @details None resolves to an empty string and every other value resolves to its whitespace-stripped string form (SRS-759). Complexity: O(1). Side effects: none.
- @param value {object} Parsed YAML scalar or None.
- @return {str} Stripped version text; empty string when the value is absent.

### fn `def read_skill_version_pair(frontmatter: str) -> tuple[str, str]` (L3649-3679)
- @brief Read the `version` and `compatibility.cli-usereq` string values of one front matter.
- @details Parses `frontmatter` with `yaml.safe_load`; a YAML error or a non-mapping payload resolves to an empty pair, a non-mapping `compatibility` value resolves the cli-usereq element to an empty string, and absent keys resolve the affected element to an empty string, so absent installed and expected values compare equal (SRS-759). Complexity: O(L) over L front matter lines. Side effects: none.
- @param frontmatter {str} YAML front matter text without the `---` delimiters.
- @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair holding the stripped `version` and `compatibility.cli-usereq` values; each element is empty when absent.
- @satisfies SRS-759, SRS-809

### fn `def format_skill_version_pair(prompt_version: str, cli_version: str) -> str` (L3682-3691)
- @brief Render one `<version> (cli-usereq <version>)` cell of the `check` table.
- @details Each empty value renders as `-` (SRS-761). Complexity: O(1). Side effects: none.
- @param prompt_version {str} Prompt `version` value; empty when absent.
- @param cli_version {str} `compatibility.cli-usereq` value; empty when absent.
- @return {str} Rendered pair such as `0.39.0 (cli-usereq 0.76.12)`.
- @satisfies SRS-761

### fn `def extract_purpose_first_bullet(body: str) -> str` (L3694-3716)
- @brief Returns the first bullet of the Purpose section.
- @details Implements the extract_purpose_first_bullet function behavior with deterministic control flow.
- @param body Input parameter `body`.
- @return {str} Function return value.

### fn `def _extract_section_text(body: str, section_name: str) -> str` `priv` (L3719-3744)
- @brief Extracts and collapses the text content of a named ## section.
- @details Scans `body` line by line for a heading matching `## <section_name>` (case-insensitive). Collects all subsequent non-empty lines until the next `##`-level heading (or end of string). Strips each line, joins with a single space, and returns the collapsed single-line result.
- @param[in] body str -- Full prompt body text (after front matter removal).
- @param[in] section_name str -- Target section name without `##` prefix (case-insensitive match).
- @return str -- Single-line collapsed text of the section; empty string if section absent or empty.

### fn `def list_docs_templates() -> list[Path]` (L3747-3765)
- @brief Returns non-hidden files available in resources/templates.
- @details Implements the list_docs_templates function behavior with deterministic control flow.
- @return Sorted list of file paths under resources/templates.
- @throws ReqError If resources/templates does not exist or has no non-hidden files.
- @satisfies SRS-495

### fn `def find_requirements_template(docs_templates: list[Path]) -> Path` (L3768-3783)
- @brief Returns the packaged Requirements template file.
- @details Implements the find_requirements_template function behavior with deterministic control flow.
- @param docs_templates Runtime template file list from resources/templates.
- @return Path to `Requirements_Template.md`.
- @throws ReqError If `Requirements_Template.md` is not present.
- @satisfies SRS-495

### fn `def ensure_wrapped(target: Path, project_base: Path, code: int) -> None` (L3786-3799)
- @brief Verifies that the path is under the project root.
- @details Implements the ensure_wrapped function behavior with deterministic control flow.
- @param target Input parameter `target`.
- @param project_base Input parameter `project_base`.
- @param code Input parameter `code`.
- @return {None} Function return value.

### fn `def prune_empty_dirs(root: Path) -> None` (L3802-3817)
- @brief Removes empty directories under the specified root.
- @details Implements the prune_empty_dirs function behavior with deterministic control flow.
- @param root Input parameter `root`.
- @return {None} Function return value.

### fn `def remove_generated_resources(*, all_providers: bool = False) -> None` (L3820-3858)
- @brief Removes only cli-usereq-managed `req-*` skill directories from user-level provider roots.
- @details Loads persisted `providers` (or iterates all supported providers when `all_providers=True`) and `installed-skills.json`, removes ONLY directories classified as managed by :func:`_is_managed_skill_dir` (preserving user-owned skills such as `req-local` and never deleting symbolic links), prunes empty non-symlink provider skill roots, and atomically updates `installed-skills.json` (SRS-381, SRS-419, SRS-810, SRS-822, SRS-823).
- @param all_providers {bool} When True, removes managed skills across all supported providers.
- @return {None} Function return value.
- @throws {ReqError} Raised if a persisted provider name or manifest is invalid.
- @satisfies SRS-381, SRS-419, SRS-810, SRS-822, SRS-823

### fn `def _render_simple_table(headers: list[str], rows: list[list[str]]) -> str` `priv` (L3861-3884)
- @brief Render one Unicode box-drawing table from headers and rows.
- @details Pure deterministic formatting used by the `show` subcommand (SRS-416, SRS-417).
- @param headers {list[str]} Column header labels.
- @param rows {list[list[str]]} Cell values per row; every row matches the header count.
- @return {str} Multi-line table with rounded `╭`/`╮`/`╰`/`╯` borders, `│` separators, and the double-line `╞`/`═`/`╪`/`╡` header separator (SRS-636, SRS-637), no ANSI styling.

### fn `def _line(cells: list[str]) -> str` `priv` (L3874-3879)
- @brief Render one Unicode box-drawing table from headers and rows.
- @details Pure deterministic formatting used by the `show` subcommand (SRS-416, SRS-417).
- @param headers {list[str]} Column header labels.
- @param rows {list[list[str]]} Cell values per row; every row matches the header count.
- @return {str} Multi-line table with rounded `╭`/`╮`/`╰`/`╯` borders, `│` separators, and the double-line `╞`/`═`/`╪`/`╡` header separator (SRS-636, SRS-637), no ANSI styling.

- var `AUDIT_STATIC_CHECK_WRAP_WIDTH = 120` (L3887)
### fn `def _wrap_audit_static_check_cell(value: str) -> list[str]` `priv` (L3890-3912)
- @brief Wrap one audit-table Static-Check cell payload into physical cell lines.
- @details Splits on explicit newlines first, then wraps every segment at AUDIT_STATIC_CHECK_WRAP_WIDTH display characters with ``break_long_words=True`` and ``break_on_hyphens=False`` so very long checker command lines split onto two or more physical cell lines while no physical line exceeds the width limit (SRS-734). Empty payloads resolve to one empty line. Complexity: O(n) over the payload length. Side effects: none (pure formatting).
- @param value {str} Complete checker command label rendered per SRS-627.
- @return {list[str]} Physical cell lines, each at most AUDIT_STATIC_CHECK_WRAP_WIDTH characters.
- @satisfies SRS-734

### fn `def _render_wrapped_table(headers: list[str], rows: list[list[list[str]]]) -> str` `priv` (L3915-3958)
- @brief Render one Unicode box-drawing table whose cells span multiple physical lines.
- @details Column widths derive from the maximum line length of every header and wrapped cell; each logical row expands to the maximum wrapped cell line count with left-aligned padding and empty filler lines for shorter cells, and borders use the rounded-corner plus double-line header separator style (SRS-636, SRS-637). The table body emits no inter-row separator lines between content rows: content rows are separated only by the header separator above the first row and the bottom border below the last row (SRS-625). Used by the `audit` subcommand so wrapped `Static-Check` command lines keep the `Language` and `Installed` cells vertically aligned on the first physical line of their logical row (SRS-734). Complexity: O(R * (C + W)) over R logical rows, C columns, and W wrapped cell lines. Side effects: none (pure formatting).
- @param headers {list[str]} Column header labels; every header renders on one line.
- @param rows {list[list[list[str]]]} One entry per logical row holding one line list per cell.
- @return {str} Multi-line table ready for printing.
- @satisfies SRS-625, SRS-734, SRS-636, SRS-637

### fn `def _physical_lines(cells: list[list[str]], height: int) -> list[str]` `priv` (L3942-3950)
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

### fn `def _provider_skill_installed(provider: str, skill_name: str) -> bool` `priv` (L3961-3976)
- @brief Detect whether one named skill artifact exists for a provider under HOME.
- @details Per-skill installation-status detection for the `show` `Installation Status` table (SRS-381, SRS-417, SRS-490); unknown providers and absent roots report `False`. Complexity: O(1). Side effects: none (read-only filesystem probe).
- @param provider {str} Provider selector from `VALID_PROVIDER_NAMES`.
- @param skill_name {str} Skill directory name such as `req-<prompt_name>`.
- @return {bool} True when the skill path exists under the user-level provider skills root.
- @satisfies SRS-381, SRS-417, SRS-490

### fn `def _packaged_prompt_names() -> list[str]` `priv` (L3979-3991)
- @brief List the packaged prompt stem names defining installable skills.
- @details Enumeration source for the `show` `Installation Status` rows (SRS-489); returns an empty list when the packaged prompts directory is absent. Complexity: O(P log P) over P packaged prompts. Side effects: none (read-only).
- @return {list[str]} Sorted prompt file stems under the packaged `resources/prompts` directory.
- @satisfies SRS-489

### fn `def _read_installed_skill_version_pair(skill_file: Path) -> tuple[str, str]` `priv` (L3994-4016)
- @brief Read the version pair recorded in one installed `SKILL.md` front matter.
- @details Reads `skill_file` as UTF-8 and parses its leading front matter; an I/O error, a missing `---` block (`ReqError` from `extract_frontmatter`), or a YAML defect resolves to an empty pair, which never equals a declared expected pair and therefore reports as a version mismatch (SRS-759). Complexity: O(S) over S file bytes. Side effects: none (read-only filesystem probe).
- @param skill_file {Path} Absolute `{skills_root}/req-<prompt_name>/SKILL.md` path.
- @return {tuple[str, str]} `(prompt_version, cli_usereq_version)` pair; both elements are empty strings when the file or its front matter is unreadable.
- @see read_skill_version_pair
- @satisfies SRS-759

### fn `def collect_skill_check_anomalies(prompt_names: list[str], enabled_providers: list[str], cli_version: str,) -> list[list[str]]` (L4019-4130)
- @brief Build the `check` anomaly rows of every packaged prompt and enabled provider pair.
- @details Resolves the expected prompt `version`, referenced template filenames, and expected rendered `SKILL.md` SHA-256 digest of each packaged prompt from `resources/prompts/<prompt_name>.md`, then evaluates every pair in prompt-name then provider-name order (SRS-757) with strict anomaly precedence: 1. `MISSING`: `SKILL.md` is missing, non-regular, or a symlink (SRS-758). 2. `VERSION MISMATCH`: installed `version` or `cli-usereq` compatibility differs from expected prompt version or `cli_version` (SRS-759). 3. `MISSING TEMPLATE`: any prompt-referenced template under `templates_dir()` is absent, non-regular, or a symlink (SRS-825). 4. `CONTENT MISMATCH`: installed `SKILL.md` SHA-256 differs from expected rendered bytes produced by `_render_skill_document(...)` (SRS-825). Every row renders the 6 columns `Type`, `Name`, `CLI`, `Status`, `Installed`, and `Expected` (SRS-760, SRS-761). Complexity: O(P * V) over P prompts and V providers. Side effects: read-only filesystem probes; no write.
- @param prompt_names {list[str]} Sorted packaged prompt stem names.
- @param enabled_providers {list[str]} Sorted enabled provider names.
- @param cli_version {str} Running cli-usereq version resolved by `load_package_version()`.
- @return {list[list[str]]} Anomaly rows in evaluation order; empty when conforming.
- @see read_skill_version_pair, format_skill_version_pair, _render_skill_document
- @satisfies SRS-381, SRS-757, SRS-758, SRS-759, SRS-761, SRS-825

- var `SKILL_CHECK_TABLE_TITLE = "Skills Check"` (L4133)
- var `SKILL_CHECK_TABLE_COLUMNS = ("Type", "Name", "CLI", "Status", "Installed", "Expected")` (L4136)
- @brief Title of the single table printed by the `check` subcommand (SRS-760).
### fn `def run_check(args: Namespace) -> int` (L4140-4181)
- @brief Column headers of the `Skills Check` table in rendering order (SRS-760).
- @brief Execute check: report missing and non-conforming installed skills as one table.
- @details Loads the persisted `"providers"` names (SRS-064) and requires at least one enabled provider, raising `ReqError` exit code 4 otherwise (SRS-756); resolves the running cli-usereq version through `load_package_version()` and delegates evaluation to `collect_skill_check_anomalies` over every packaged prompt and enabled provider pair under user HOME (SRS-381, SRS-757, SRS-758, SRS-759); prints one blank line, the `Skills Check` title, then either the anomaly table rendered by `_render_simple_table` or `(none)` (SRS-760, SRS-636, SRS-637). Returns 0 when no anomaly is reported and 1 otherwise (SRS-762). No file is written and no base argument is consumed (SRS-755). Complexity: O(P * V) filesystem probes over P packaged prompts and V enabled providers. Side effects: one stdout report emission.
- @param args {Namespace} Parsed CLI namespace; `check` defines no positional and no base argument (SRS-755).
- @return {int} Process exit code: 0 when every skill is present and conforming, 1 when at least one anomaly is reported.
- @throws {ReqError} If no provider is enabled (exit code 4) or the package version is undeterminable (exit code 6).
- @see collect_skill_check_anomalies, _render_simple_table
- @satisfies SRS-381, SRS-636, SRS-637, SRS-755, SRS-756, SRS-757, SRS-758, SRS-759, SRS-760, SRS-761, SRS-762, SRS-825

### fn `def run_install(args: Namespace) -> None` (L4184-4197)
- @brief Execute install: install or update the persisted providers globally under HOME.
- @details Delegates to :func:`run` (SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448) which requires at least one enabled provider, installs skills strictly under user HOME, and prints the installation summary report (SRS-049). Install performs no project-side operations and does not consume `--prj-base` (SRS-447, SRS-448). Complexity: O(P * V). Side effects: writes user-level skill files and stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If no provider is enabled.
- @satisfies SRS-035, SRS-064, SRS-381, SRS-418, SRS-447, SRS-448

### fn `def run_uninstall_providers(args: Namespace) -> None` (L4200-4216)
- @brief Execute uninstall: remove user-level skill artifacts of configured providers under HOME.
- @details Requires the user-global configuration file for persisted `"providers"` (unless `--all` is passed) and removes `req-*` skill artifacts under user HOME (SRS-381, SRS-419).
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If the global configuration file is missing (code 11) and `--all` is not set.
- @satisfies SRS-381, SRS-419, SRS-810

### fn `def run_show(args: Namespace) -> None` (L4219-4321)
- @brief Execute show: print active global/project configuration and user-level skill status tables.
- @details Resolves optional `--prj-base` via :func:`_optional_prj_base` (SRS-773), then prints the `Active Configuration` table (`docs-dir`, `tests-dir`, `src-dir`, `auto-install`), the `Providers` table listing every configurable provider with `CLI`, `Enabled`, and home-relative `Skills Path` columns in alphabetical order (SRS-462, SRS-463, SRS-485, SRS-488), exactly one `Installation Status` table with `Type`, `Name`, `CLI`, `Enabled`, and `Installed` columns probing user HOME per packaged prompt and enabled provider pair ordered by prompt name then provider name (SRS-381, SRS-417, SRS-489, SRS-490, SRS-491), and the enabled `Static Checks` table from `<prj-base>/.usereq.conf` when `--prj-base` is supplied or schema defaults otherwise (SRS-416, SRS-773). Complexity: O(P * V + E). Side effects: stdout table emission.
- @param args {Namespace} Parsed CLI namespace carrying optional `prj_base`.
- @return {None} Function return value.
- @throws {ReqError} If a supplied `--prj-base` is invalid (code 2) or persisted providers/config are invalid.
- @satisfies SRS-381, SRS-416, SRS-417, SRS-462, SRS-463, SRS-485, SRS-488, SRS-489, SRS-490, SRS-491, SRS-773

### fn `def run_audit(args: Namespace) -> None` (L4324-4380)
- @brief Execute audit: audit configured static-check tool installation as a table.
- @details Resolves the optional `--prj-base` through the SRS-395 existence validation when provided and never requires it (SRS-621, SRS-622); loads the static-check entries from `<prj-base>/.usereq.conf` when `--prj-base` is supplied and the SRS-424 default configuration otherwise (SRS-623, SRS-771); audits only `Command` entries through `shutil.which(cmd)` with the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback (SRS-624) and prints exactly one audit table with `Language`, `Static-Check`, and `Installed` columns whose `Static-Check` cells render the complete checker command (`cmd` followed by every `params` element in stored order, SRS-627) wrapped onto subsequent table lines at a maximum display width of 120 characters (SRS-734) and whose `Installed` cells render `yes`/`no` per SRS-643 resolution (SRS-640); the audit table body emits no inter-row separator lines between content rows (SRS-625) (SRS-625, SRS-626). Every configured entry is a `Command` entry resolved through `shutil.which(cmd)` on the user `PATH`; no checker subprocess executes, so individual unavailable binaries never change the exit code (SRS-628). Complexity: O(E) over E configured entries. Side effects: one stdout audit-table emission.
- @param args Parsed CLI namespace carrying the optional `--prj-base` value.
- @return {None} Function return value.
- @throws ReqError If a provided `--prj-base` is absent or does not exist (SRS-395).
- @satisfies SRS-621, SRS-622, SRS-623, SRS-624, SRS-625, SRS-626, SRS-627, SRS-628, SRS-640, SRS-643, SRS-675, SRS-734

### fn `def _maybe_auto_install_after_upgrade(argv_list: list[str]) -> None` `priv` (L4383-4432)
- @brief Spawn the newly upgraded `cli-usereq install` subprocess after a successful `--upgrade`.
- @details Spawns the newly upgraded `cli-usereq` (or fallback `req`) executable with `install` (forwarding `--verbose` and `--debug` before `install` when present in `argv_list`, and setting `USEREQ_NO_UPDATE_CHECK=1`) when `auto-install` is enabled (SRS-420, SRS-421) regardless of `--prj-base` presence so the freshly upgraded package resources are installed instead of the stale in-process installation; prints an English stderr warning and skips when no provider is enabled (SRS-450). Complexity: O(P * V) in the spawned process. Side effects: spawns subprocess to install user-level skills or prints a stderr warning.
- @param argv_list {list[str]} Raw CLI argument vector of the `--upgrade` invocation.
- @return {None} Function return value.
- @throws {ReqError} When neither `cli-usereq` nor `req` is found in PATH or the subprocess exits non-zero.
- @satisfies SRS-420, SRS-421, SRS-450

### fn `def _validate_enable_static_check_command_executables(static_check_config: Mapping[str, list[dict[str, Any]]], *, enforce: bool,) -> None` `priv` (L4435-4464)
- @brief Validate Command-module executables in `--enable-static-check` parsed entries.
- @details Validation scope is limited to Command entries coming from CLI specs. Each Command `cmd` is resolved with `shutil.which`; on miss, raises `ReqError(code=1)` before any configuration persistence.
- @param static_check_config Parsed static-check entries grouped by canonical language.
- @param enforce When false, skip validation and return immediately.
- @return {None} Function return value.
- @throws ReqError If a Command entry references a non-executable `cmd` on this system.
- @see SRS-250

### fn `def run(args: Namespace) -> None` (L4467-4774)
- @brief Handles the main installation flow installing user-level skills for persisted providers.
- @details Loads the persisted `"providers"` names from `~/.config/cli-usereq/config.json` (SRS-064, SRS-279) requiring at least one enabled provider (SRS-035), never consumes `--prj-base` (SRS-447), and installs `req-<prompt_name>/SKILL.md` skill artifacts exclusively into user-level CLI configuration directories under user HOME (SRS-381..SRS-386, SRS-354, SRS-464, SRS-486, SRS-493) without ever touching project or git-repository directories. Copies top-level `version` and `compatibility` front matter entries verbatim (SRS-752..SRS-754), renders packaged guidelines/templates paths lexically without following symlinks (SRS-095, SRS-360, SRS-402, SRS-403, SRS-498, SRS-504, SRS-505), never substitutes or logs removed project directory or version tokens, never creates project directories or persists project directory values (SRS-448), and prints the home-relative completion path, resource report, and installation summary table (SRS-036, SRS-049, SRS-290, SRS-291, SRS-513..SRS-516). Complexity: O(P * V) over P packaged prompts and V enabled providers. Side effects: creates user-level skills directories/files under HOME and writes stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If no provider is enabled (code 4) or packaged prompts are missing (code 9).
- @satisfies SRS-035, SRS-064, SRS-095, SRS-279, SRS-354, SRS-360, SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-387, SRS-388, SRS-402, SRS-403, SRS-418, SRS-447, SRS-448, SRS-464, SRS-486, SRS-493, SRS-498, SRS-504, SRS-505, SRS-513, SRS-514, SRS-515, SRS-516, SRS-752, SRS-753, SRS-754, SRS-809, SRS-822, SRS-823, SRS-824

- var `VERBOSE = getattr(args, "verbose", False)` (L4490)
- @brief Handles the main installation flow installing user-level skills for persisted providers.
- @details Loads the persisted `"providers"` names from `~/.config/cli-usereq/config.json`
(SRS-064, SRS-279) requiring at least one enabled provider (SRS-035), never consumes
`--prj-base` (SRS-447), and installs `req-<prompt_name>/SKILL.md` skill artifacts
exclusively into user-level CLI configuration directories under user HOME
(SRS-381..SRS-386, SRS-354, SRS-464, SRS-486, SRS-493) without ever touching project
or git-repository directories. Copies top-level `version` and `compatibility`
front matter entries verbatim (SRS-752..SRS-754), renders packaged guidelines/templates
paths lexically without following symlinks (SRS-095, SRS-360, SRS-402, SRS-403, SRS-498,
SRS-504, SRS-505), never substitutes or logs removed project directory or version
tokens, never creates project directories or persists project directory values
(SRS-448), and prints the home-relative completion path, resource report, and
installation summary table (SRS-036, SRS-049, SRS-290, SRS-291, SRS-513..SRS-516).
Complexity: O(P * V) over P packaged prompts and V enabled providers.
Side effects: creates user-level skills directories/files under HOME and writes stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} If no provider is enabled (code 4) or packaged prompts are missing (code 9).
- @satisfies SRS-035, SRS-064, SRS-095, SRS-279, SRS-354, SRS-360, SRS-381, SRS-382, SRS-383, SRS-384, SRS-385, SRS-386, SRS-387, SRS-388, SRS-402, SRS-403, SRS-418, SRS-447, SRS-448, SRS-464, SRS-486, SRS-493, SRS-498, SRS-504, SRS-505, SRS-513, SRS-514, SRS-515, SRS-516, SRS-752, SRS-753, SRS-754, SRS-809, SRS-822, SRS-823, SRS-824
- var `DEBUG = getattr(args, "debug", False)` (L4491)
### fn `def _format_install_table(skills_map: dict[str, set[str]],) -> list[str]` `priv` (L4665-4757)
- @brief Format the Unicode installation summary table.
- @details Builds a deterministic box-drawing table with exactly the `Provider` and `Skills Installed` columns (SRS-291). Rows are rendered only for providers whose skills were installed during the current invocation (SRS-036), in alphabetical order. `Skills Installed` wraps overflowing content onto subsequent lines at a maximum width of 50 characters (SRS-290). Borders use rounded corner glyphs, the double-line header separator, single-line inter-row separators, and bright-red ANSI styling (SRS-049, SRS-636, SRS-637, SRS-638).
- @param skills_map {dict[str, set[str]]} Mapping: provider name -> installed skill identifiers.
- @return {list[str]} Fully formatted table lines (including separators) ready for printing.
- @note Complexity: O(C * (S log S)) where C is provider count and S is installed skills per provider.
- @note Side effects: None (pure formatting).
- @satisfies SRS-036, SRS-049, SRS-290, SRS-291, SRS-636, SRS-637, SRS-638

### fn `def _wrap_cell(value: str, width: int, allow_wrap: bool) -> list[str]` `priv` (L4698-4719)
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

### fn `def _render_row(provider: str, skills: str) -> list[str]` `priv` (L4721-4741)
- @brief Render one logical table row into one or more physical lines.
- @details Applies per-cell wrapping and left alignment, then expands the row height to the maximum wrapped cell line count.
- @param provider {str} Provider cell text.
- @param skills {str} Skills Installed cell text.
- @return {list[str]} Physical row lines encoded with box-drawing separators.

### fn `def _colorize_table_border(line: str) -> str` `priv` (L4759-4770)
- @brief Colorize box-drawing border glyphs with bright-red ANSI style.
- @details Applies color to border characters while preserving cell payload text color.
- @param line {str} One already-rendered table line.
- @return {str} Line with border glyphs wrapped in ANSI bright-red and reset sequences.

- var `SUPPORTED_EXTENSIONS = frozenset(` (L4784)
- var `EMPTY_REFERENCES_DIRECTIVE = (` (L4832)
- @satisfies SRS-131, SRS-831, SRS-832, SRS-852
- var `EMPTY_STATIC_CHECK_DIRECTIVE = (` (L4839)
### fn `def _collect_source_files(src_dirs: list[str], project_base: Path) -> list[str]` `priv` (L4847-4869)
- @brief Collect strictly contained source files via shared `project_files.collect_project_files`.
- @details Delegates to `project_files.collect_project_files`, preserving `EXCLUDED_DIRS` (empty by default per SRS-180) and enforcing strict Git versus non-Git enumeration (SRS-181, SRS-814) plus strict `project_base` containment (SRS-392). Maps any `ProjectScanError` to `ReqError(..., 1)`.
- @param src_dirs {list[str]} Project-relative source directory entries.
- @param project_base {Path} Resolved project base directory.
- @return {list[str]} Sorted absolute paths of matching contained source files.
- @throws {ReqError} Exit 1 on containment violations or `git ls-files` errors inside Git repos.
- @satisfies SRS-180, SRS-181, SRS-392, SRS-814

### fn `def _build_ascii_tree(paths: list[str]) -> str` `priv` (L4872-4915)
- @brief Build a deterministic tree string from project-relative paths.
- @details Implements the _build_ascii_tree function behavior with deterministic control flow.
- @param paths Project-relative file paths.
- @return Rendered tree rooted at '.'.

### fn `def _emit(branch: dict[str, dict[str, Any] | None], prefix: str = "",) -> None` `priv` (L4896-4912)
- @brief Build a deterministic tree string from project-relative paths.
- @brief Emit one subtree in deterministic ASCII-tree order.
- @details Implements the _build_ascii_tree function behavior with deterministic control flow.
- @details Traverses child entries sorted lexicographically, appends connector glyphs (`├──`, `└──`) to `lines`, and recursively emits nested directories while preserving tree indentation state in `prefix`.
- @param paths Project-relative file paths.
- @param branch {dict[str, dict[str, Any] | None]} Current subtree mapping where `None` denotes file leaf and `dict` denotes directory node.
- @param prefix {str} Prefix containing indentation and vertical-branch markers for current depth.
- @return Rendered tree rooted at '.'.
- @return {None} This helper mutates closure variable `lines` with formatted rows.

### fn `def _format_files_structure_markdown(files: list[str], project_base: Path) -> str` `priv` (L4918-4930)
- @brief Format markdown section containing the scanned files tree.
- @details Implements the _format_files_structure_markdown function behavior with deterministic control flow.
- @param files Absolute file paths selected for references processing.
- @param project_base Project root used to normalize relative paths.
- @return Markdown section with heading and fenced tree.

### fn `def _is_standalone_command(args: Namespace) -> bool` `priv` (L4933-4943)
- @brief Check if the parsed args select the standalone static-check testbed command.
- @details The standalone group contains only the bare `test-static-check` subcommand (SRS-240, SRS-657); the legacy `--test-static-check` flag form is not parsed (SRS-658). The former `--files-*` and project-scan analysis flags were converted to bare subcommands (SRS-408) whose base requirements follow SRS-396 and SRS-410.
- @param args Parsed CLI namespace.
- @return True when the bare `test-static-check` subcommand token is selected.

### fn `def _is_project_scan_command(args: Namespace) -> bool` `priv` (L4946-4962)
- @brief Check if the parsed args select a project-scan command.
- @details Project-scan bare subcommands: `git-check`, `docs-check`, `git-wt-name`, `git-wt-create`, and `git-wt-delete` (SRS-657); the legacy `--`-prefixed flag forms are not parsed (SRS-658). The analysis commands were converted to bare subcommands (SRS-408) and `--git-path` was removed (SRS-333, SRS-334).
- @param args Parsed CLI namespace.
- @return True when any project-scan subcommand token is selected.

### fn `def _require_prj_base(args: Namespace) -> Path` `priv` (L4965-4985)
- @brief Return the mandatory absolute project base directory for the current command.
- @details `--prj-base` is command-line only and is never loaded from configuration (SRS-392, SRS-394, SRS-395, SRS-396). It locates `<prj-base>/.usereq.conf`, the sole source of `static-check` (SRS-388, SRS-768). Complexity: O(1).
- @param args {Namespace} Parsed CLI namespace.
- @return {Path} Absolute project base directory path.
- @throws {ReqError} Exit code 1 if `--prj-base` is absent; exit code 2 if missing or not a directory.
- @satisfies SRS-392, SRS-394, SRS-395, SRS-396, SRS-768

### fn `def _optional_prj_base(args: Namespace) -> Path | None` `priv` (L4988-5001)
- @brief Return the validated optional project base of a display command.
- @details Absence never raises; a supplied value is validated exactly like :func:`_require_prj_base`.
- @param args Parsed CLI namespace carrying an optional `prj_base` value.
- @return {Optional[Path]} Absolute project base, or None when `--prj-base` is absent so project-scoped parameters resolve to schema defaults (SRS-773, SRS-775).
- @throws ReqError If a supplied `--prj-base` does not exist (exit code 2, SRS-395).
- @satisfies SRS-395, SRS-773, SRS-775

### fn `def _require_git_base_value(args: Namespace) -> Path` `priv` (L5004-5021)
- @brief Validate and return the `--git-base` argument value without repository resolution.
- @details Performs presence and existence validation only (SRS-395); git-integration commands reach this level through `_require_git_base` because they are the only commands that execute git operations through `--git-base` (SRS-397).
- @param args Parsed CLI namespace.
- @return {Path} Absolute `--git-base` path.
- @throws ReqError If `--git-base` is absent or does not exist.
- @satisfies SRS-393, SRS-394, SRS-395, SRS-397

### fn `def _require_git_base(args: Namespace) -> Path` `priv` (L5024-5035)
- @brief Return the mandatory absolute git repository base for the current command.
- @details `--git-base` is command-line only and is never loaded from configuration; the returned path is the repository root reported by `git rev-parse --show-toplevel` executed in `--git-base` (SRS-393, SRS-394, SRS-395, SRS-397).
- @param args Parsed CLI namespace.
- @return {Path} Absolute git repository root resolved from `--git-base`.
- @throws ReqError If `--git-base` is absent, does not exist, or is not inside a git work tree.
- @satisfies SRS-393, SRS-394, SRS-395, SRS-397

### fn `def run_git_check(args: Namespace) -> None` (L5038-5096)
- @brief Execute git-check: verify clean git status and valid HEAD.
- @details On failure prints `ERROR: Git status unclear!` to stdout per SRS-312 before raising; `main()` additionally forwards the message to stderr via ReqError handling.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError On git status unclear or when `--git-base` is outside a git repository.
- @satisfies SRS-311, SRS-312, SRS-391, SRS-397, SRS-814

### fn `def run_docs_check(args: Namespace) -> None` (L5099-5143)
- @brief Execute docs-check: verify existence of REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md.
- @param args Parsed CLI namespace.
- @return {None} Function return value.
- @throws ReqError If docs-dir or any canonical doc target escapes project base or is missing.
- @satisfies SRS-313, SRS-314, SRS-315, SRS-316, SRS-317, SRS-392, SRS-396

### fn `def _list_git_worktrees(git_path: Path) -> list[dict[str, Any]]` `priv` (L5146-5203)
- @brief Parse `git worktree list --porcelain` into structured worktree records.
- @details Executes `git worktree list --porcelain` in `git_path` and parses each stanza into `{path, head, branch, bare, detached}`. Fails closed with `ReqError(..., 3)` on any subprocess or non-zero git exit error without swallowing failures. Complexity: O(W) over W listed worktrees. Side effects: spawns `git`.
- @param git_path {Path} Resolved git repository root used as command cwd.
- @return {list[dict[str, Any]]} Ordered list of parsed worktree records (main worktree first).
- @throws {ReqError} Exit 3 when `git worktree list --porcelain` fails or times out.
- @satisfies SRS-319, SRS-322, SRS-327, SRS-814

### fn `def _git_branch_exists(git_path: Path, branch_name: str) -> bool` `priv` (L5206-5234)
- @brief Probe exact local branch existence via `git show-ref --verify --quiet`.
- @details Distinguishes exit 0 (branch exists), exit 1 (branch absent), and any other exit code or subprocess failure (fail closed with `ReqError(..., 3)`). Complexity: O(1) process spawn. Side effects: spawns `git`.
- @param git_path {Path} Resolved git repository root used as command cwd.
- @param branch_name {str} Local branch name (without `refs/heads/` prefix).
- @return {bool} True when `refs/heads/<branch_name>` exists, False when absent.
- @throws {ReqError} Exit 3 on unexpected git exit status or subprocess error.
- @satisfies SRS-319, SRS-322, SRS-327, SRS-332

### fn `def run_git_wt_name(args: Namespace) -> None` (L5237-5289)
- @brief Execute git-wt-name: print a collision-probed standardized worktree name.
- @details Generates `useReq-<PROJECT_NAME>-<ORIGINAL_BRANCH>-<YYYYMMDDHHmmss>-<6HEX>` using a 6-hex random suffix (`secrets.token_hex(3)`) and bounded collision probing against local branches (`git show-ref --verify --quiet`), sibling filesystem paths, and parsed git worktree paths. Complexity: O(W) bounded retries. Side effects: spawns `git`, prints to stdout.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} On invalid `--git-base`, git query failure, or exhausted collision retries.
- @satisfies SRS-318, SRS-319, SRS-391, SRS-397, SRS-814

### fn `def _worktree_path_exists_exact(git_path: Path, target_path: Path) -> bool` `priv` (L5292-5304)
- @brief Check whether a git worktree exists at the exact target path.
- @details Delegates to `_list_git_worktrees` and performs exact resolved-path comparison to prevent partial-name or substring matches.
- @param git_path {Path} Absolute git root path used as command cwd.
- @param target_path {Path} Absolute worktree path expected for WT_NAME.
- @return {bool} True only when target_path is listed as an exact worktree path.
- @throws {ReqError} On git command execution errors.
- @satisfies SRS-327, SRS-814

### fn `def _rollback_worktree_create(git_path: Path, wt_path: Path, wt_name: str, *, remove_worktree: bool = True, delete_branch: bool = True,) -> None` `priv` (L5307-5367)
- @brief Roll back only objects created by git-wt-create on post-create failure.
- @details Removes only objects created during the current invocation and NEVER executes `git branch -D` when `git worktree remove` fails.
- @param git_path {Path} Absolute git root path used as command cwd.
- @param wt_path {Path} Absolute worktree path to remove.
- @param wt_name {str} Exact branch name to delete.
- @param remove_worktree {bool} When True, remove the created worktree via `git worktree remove --force`.
- @param delete_branch {bool} When True, delete the created branch via `git branch -D` only after worktree removal succeeds.
- @return {None} Function return value.
- @throws {ReqError} If rollback cannot remove the created worktree or branch.
- @satisfies SRS-331

### fn `def run_git_wt_create(args: Namespace) -> None` (L5370-5496)
- @brief Execute git-wt-create: create a git worktree, branch, and .venv/node_modules seeding from --prj-base.
- @details Validates `WT_NAME`, enforces that resolved `--prj-base` lies inside resolved `--git-base` before creating any worktree, pre-checks that branch/path/worktree entry do not already exist, runs `git worktree add`, seeds `.venv`/`node_modules` preserving relative project path, rolls back only objects created in this call on failure, and optionally emits schema-version-1 JSON when `--json` is passed.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} On invalid name, missing/out-of-repo `--prj-base`, pre-existing branch/path, or git failure.
- @satisfies SRS-320, SRS-321, SRS-322, SRS-331, SRS-335, SRS-664, SRS-391, SRS-395, SRS-397, SRS-460, SRS-814

### fn `def run_git_wt_delete(args: Namespace) -> None` (L5499-5585)
- @brief Execute git-wt-delete: remove a validated git worktree and branch by exact name.
- @details Validates `WT_NAME` first, queries parsed porcelain worktree records without swallowing errors, resolves the main worktree root from record 0 (preserving linked- worktree invocation), refuses deleting the main worktree, requires checked-out branch `refs/heads/<WT_NAME>` when removing a worktree, verifies branch existence fail-closed via `git show-ref`, and never executes `git branch -D` if `git worktree remove` fails.
- @param args {Namespace} Parsed CLI namespace.
- @return {None} Function return value.
- @throws {ReqError} On invalid name, branch mismatch, main-worktree target, or git failure.
- @satisfies SRS-326, SRS-327, SRS-328, SRS-332, SRS-391, SRS-397, SRS-814

### fn `def run_files_tokens(files: list[str]) -> None` (L5588-5609)
- @brief Execute files-tokens: count tokens for arbitrary files.
- @details Implements the run_files_tokens function behavior with deterministic control flow.
- @param files Input parameter `files`.
- @return {None} Function return value.
- @satisfies SRS-408

### fn `def run_files_summarize(files: list[str]) -> None` (L5612-5632)
- @brief Execute files-summarize: generate markdown for arbitrary files.
- @details Implements the run_files_summarize function behavior with fail-closed error mapping from `generate_markdown` to `ReqError(..., 1)` (SRS-709).
- @param files Input parameter `files`.
- @return {None} Function return value.
- @throws {ReqError} Exit 1 when no valid files are processed or any source file fails read/analysis.
- @satisfies SRS-234, SRS-408, SRS-709

### fn `def run_files_compress(files: list[str]) -> None` (L5635-5650)
- @brief Execute files-compress: compress arbitrary files with line-numbered output.
- @details Renders output header paths relative to current working directory. Line numbers are always emitted (SRS-605); no line-number option exists (SRS-606).
- @param files {List[str]} List of source file paths to compress.
- @return {None} Function return value.
- @satisfies SRS-408, SRS-605, SRS-606

### fn `def run_files_find(args_list: list[str]) -> None` (L5653-5678)
- @brief Execute files-find: find constructs in arbitrary files with as-is line-numbered extracts.
- @details Line numbers are always emitted (SRS-605); extracted code is copied as-is without comment stripping (SRS-609).
- @param args_list {List[str]} Combined list: [TAG, PATTERN, FILE1, FILE2, ...].
- @return {None} Function return value.
- @satisfies SRS-236, SRS-408, SRS-605, SRS-609

### fn `def run_summarize(args: Namespace) -> None` (L5681-5717)
- @brief Execute summarize: generate markdown for project source files.
- @details Resolves the mandatory ``--prj-base`` project base and the configured ``src-dir`` entries, selects strictly contained supported source files via `project_files`, and prints the files-structure section followed by generated references markdown. When the selection is empty, prints the canonical neutral :data:`EMPTY_REFERENCES_DIRECTIVE` status payload without system-directive override wrappers and exits 0 (SRS-581, SRS-582). Fails closed with `ReqError(..., 1)` when any source file fails read/analysis (SRS-709). Complexity: O(F) file analysis over F selected files. Side effects: stdout writes.
- @param args {Namespace} Parsed CLI namespace carrying the mandatory ``--prj-base`` value.
- @return {None} Function return value.
- @throws {ReqError} Raised when ``--prj-base`` is absent, a configured directory value is invalid/uncontained, Git scanning fails, or any selected source file fails read/analysis.
- @satisfies SRS-177, SRS-180, SRS-181, SRS-235, SRS-392, SRS-396, SRS-408, SRS-581, SRS-582, SRS-709

### fn `def run_references(args: Namespace) -> None` (L5720-5812)
- @brief Execute references: run summarize and atomically replace REFERENCES.md with its output.
- @details Validates `--prj-base`, configured `docs-dir` containment and existence (exit 5 on invalid/escaping/missing/symlink/file `docs-dir`), and rejects symlink or directory `REFERENCES.md` targets (SRS-392, SRS-706). Completes the fail-closed `summarize` pipeline via :func:`run_summarize` before touching disk (SRS-705, SRS-709), then writes atomically to a temporary file inside the target `docs-dir`, flushes and `os.fsync`s, and atomically replaces `REFERENCES.md` via `os.replace` with temporary-file cleanup on any error (SRS-706, SRS-709). Prints literal `success` only after atomic replacement succeeds (SRS-707, SRS-708). Complexity: O(F) file analysis plus O(P) atomic write. Side effects: atomic `REFERENCES.md` replacement and one stdout line on success.
- @param args {Namespace} Parsed CLI namespace carrying the mandatory `--prj-base` value.
- @return {None} Function return value.
- @throws {ReqError} Exit 5 on invalid/escaping/missing `docs-dir`; exit 1/11 on symlink or directory target, invalid config, scan failure, unreadable source file, or write failure.
- @satisfies SRS-392, SRS-705, SRS-706, SRS-707, SRS-708, SRS-709

### fn `def run_compress_cmd(args: Namespace) -> None` (L5815-5834)
- @brief Execute compress: compress project source files.
- @details Implements the run_compress_cmd function behavior with deterministic control flow.
- @param args Parsed CLI arguments namespace.
- @return {None} Function return value.
- @satisfies SRS-179, SRS-180, SRS-181, SRS-396, SRS-408

### fn `def run_find(args: Namespace) -> None` (L5837-5865)
- @brief Execute find: find constructs in project source files.
- @details Implements the run_find function behavior with deterministic control flow.
- @param args Parsed CLI arguments namespace.
- @return {None} Function return value.
- @throws ReqError If no source files found or no constructs match criteria with available TAGs listing.
- @satisfies SRS-180, SRS-237, SRS-396, SRS-408

### fn `def run_tokens(args: Namespace) -> None` (L5868-5912)
- @brief Execute tokens on the canonical documentation files in --docs-dir.
- @details Uses the mandatory `--prj-base` project base joined with the docs-dir value from `<prj-base>/.usereq.conf` (SRS-359 default when absent), selects only REQUIREMENTS.md/WORKFLOW.md/REFERENCES.md as direct regular files in fixed order, and delegates summary rendering to run_files_tokens.
- @param args Parsed CLI arguments namespace.
- @return None.
- @exception ReqError Raised when no canonical documentation file exists in configured docs-dir.
- @satisfies SRS-387, SRS-392, SRS-396, SRS-408, SRS-388, SRS-771

### fn `def _format_static_check_entry_spec(entry: Mapping[str, Any]) -> str` `priv` (L5915-5930)
- @brief Format one static-check entry into a disambiguated command specification string.
- @details Combines the `cmd` token with all stored `params` tokens separated by spaces so repeated `cmd` entries within the same language (e.g. `cargo clippy ...` vs `cargo geiger ...`) remain uniquely identifiable in structured JSON output. Complexity: O(P) over P params. Side effects: none.
- @param entry {Mapping[str, Any]} Static-check entry mapping (`cmd`, optional `params`).
- @return {str} Disambiguated checker specification string.
- @satisfies SRS-815

### fn `def _ensure_language_state(lang_states: dict[str, dict[str, Any]], lang: str, lang_cfg: Mapping[str, Any] | None,) -> dict[str, Any]` `priv` (L5933-5966)
- @brief Initialize or return the structured per-language tracking record for JSON output.
- @param lang_states {dict[str, dict[str, Any]]} Mutable map keyed by canonical language.
- @param lang {str} Canonical language name.
- @param lang_cfg {Mapping[str, Any] | None} Effective per-language static-check config.
- @return {dict[str, Any]} Mutable tracking state for `lang`.
- @satisfies SRS-815, SRS-816

### fn `def _append_unique(items: list[str], value: str) -> None` `priv` (L5969-5978)
- @brief Append `value` to `items` if non-empty and not already present.
- @param items {list[str]} Target list.
- @param value {str} Value to append.
- @return {None} Function return value.
- @satisfies SRS-815

### fn `def _record_checker_invocations(lang_states: dict[str, dict[str, Any]], lang: str, entry: Mapping[str, Any], entry_records: list[dict[str, Any]],) -> None` `priv` (L5981-6002)
- @brief Tag structured execution records with disambiguated checker spec and attach to language state.
- @param lang_states {dict[str, dict[str, Any]]} Per-language state map.
- @param lang {str} Canonical language name.
- @param entry {Mapping[str, Any]} Static-check entry that produced `entry_records`.
- @param entry_records {list[dict[str, Any]]} Records populated by `StaticCheckBase._execute`.
- @return {None} Function return value.
- @satisfies SRS-815

### fn `def _build_static_check_json_payload(*, command: str, project_base: Path, filters: dict[str, Any], candidate_file_count: int, selected_file_count: int, lang_states: dict[str, dict[str, Any]], reasons: list[str],) -> tuple[dict[str, Any], int]` `priv` (L6005-6106)
- @brief Assemble schema-v1 static-check JSON payload and enforce the 5-state exit matrix.
- @details Enforces `NO_SOURCE_CODE_DETECTED` (exit 0), `EMPTY_SELECTION` (exit 0), `FAIL` (exit 1), `INCOMPLETE` (exit 2 whenever selected files exist and any selected language runs zero checkers), and `PASS` (exit 0). Complexity: O(L log L + I). Side effects: none.
- @param command {str} Invoked command name (`static-check` or `files-static-check`).
- @param project_base {Path} Resolved project base path.
- @param filters {dict[str, Any]} Applied filter metadata (`changed`, `since`, `lang`, `explicit_files`).
- @param candidate_file_count {int} Unfiltered candidate file count.
- @param selected_file_count {int} Selected source/test file count after filters.
- @param lang_states {dict[str, dict[str, Any]]} Per-language execution states.
- @param reasons {list[str]} Diagnostic reason messages.
- @return {tuple[dict[str, Any], int]} Tuple `(payload, effective_exit_code)`.
- @satisfies SRS-815, SRS-816

### fn `def run_files_static_check_cmd(files: list[str], args: Namespace, *, _command_name: str = "files-static-check", _candidate_file_count: int | None = None, _filters_override: dict[str, Any] | None = None,) -> int` (L6109-6309)
- @brief Execute `files-static-check`: run static analysis on an explicit file list.
- @details Loads effective static-check configuration from `<prj-base>/.usereq.conf` merged over packaged SRS-424 defaults (SRS-254, SRS-424, SRS-771). For each valid file, resolves language via `STATIC_CHECK_EXT_TO_LANG`, skips disabled languages silently (SRS-783), probes executable availability before dispatch-mode selection (emitting at most one stderr skip warning per unavailable checker per run, SRS-428, SRS-795), deduplicates `scan-by-crate` entries once per run from `--prj-base` (SRS-632, SRS-785), batches `scan-by-config` entries into one SRS-654 fallback invocation carrying effective `config-fallback-args` (SRS-591, SRS-653, SRS-654), and dispatches remaining entries (ignoring `scan-by-dir`) per explicit file (SRS-253, SRS-591). When `--json` is set, emits one `schema_version: 1` JSON object enforcing the 5-state status/exit-code contract (`SRS-815`, `SRS-816`) while leaving text mode unchanged. Complexity: O(F * C) plus external checker execution. Side effects: stdout blocks or JSON, stderr warnings, external subprocesses.
- @param files {list[str]} Raw file paths supplied by the caller.
- @param args {Namespace} Parsed CLI namespace with mandatory `--prj-base`.
- @param _command_name {str} Internal command label preserved when delegated from `static-check`.
- @param _candidate_file_count {int | None} Internal unfiltered candidate count preserved on delegation.
- @param _filters_override {dict[str, Any] | None} Internal filters dict preserved on delegation.
- @return {int} Exit code: 0 on pass/empty, 1 on fail, 2 on INCOMPLETE in `--json` mode.
- @satisfies SRS-253, SRS-254, SRS-255, SRS-396, SRS-408, SRS-428, SRS-591, SRS-632, SRS-653, SRS-654, SRS-673, SRS-674, SRS-783, SRS-785, SRS-795, SRS-815, SRS-816

### fn `def run_project_static_check_cmd(args: Namespace) -> int` (L6312-6694)
- @brief Execute `static-check`: run static analysis on project source and test files.
- @details Collects files from configured `src-dir` directories plus `tests-dir` (SRS-256, SRS-336), excludes `tests/fixtures` and `<tests-dir>/fixtures`, and emits `EMPTY_STATIC_CHECK_DIRECTIVE` with exit 0 when zero supported files remain (SRS-614..SRS-617). Probes executable availability before mode selection (emitting at most one stderr skip warning per unavailable checker per run, SRS-428, SRS-795), routes each available checker by descending priority `scan-by-config` > `scan-by-crate` > `scan-by-dir` > `scan-by-file` (SRS-655), and executes blocks in order: per-file, `scan-by-dir` (one multi-root invocation from `--prj-base` with project-relative fixture exclusions, SRS-588..SRS-590, SRS-702, SRS-703), `scan-by-crate` (from `--prj-base` with fixture-root evidence filtering, SRS-632, SRS-785, SRS-792), `scan-by-config` (from `--prj-base`, SRS-649..SRS-652, SRS-786, SRS-793), and `scan-by-config` batched fallbacks (with availability-gated stderr warning, SRS-653, SRS-654, SRS-794, SRS-796). When `--json` is set, emits one `schema_version: 1` JSON object enforcing the 5-state status/exit-code contract (`SRS-815`, `SRS-816`) while leaving text mode unchanged. Complexity: O(F * C + D) plus external checker cost. Side effects: stdout blocks or JSON, stderr warnings, external subprocesses.
- @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
- @return {int} Exit code: 0 on pass/empty, 1 on fail, 2 on INCOMPLETE in `--json` mode.
- @throws {ReqError} Raised when `--prj-base` or configuration is invalid.
- @satisfies SRS-256, SRS-257, SRS-336, SRS-396, SRS-408, SRS-428, SRS-584, SRS-585, SRS-587, SRS-588, SRS-589, SRS-590, SRS-592, SRS-614, SRS-615, SRS-616, SRS-617, SRS-632, SRS-634, SRS-646, SRS-647, SRS-649, SRS-650, SRS-651, SRS-652, SRS-653, SRS-654, SRS-655, SRS-673, SRS-674, SRS-702, SRS-703, SRS-783, SRS-785, SRS-786, SRS-792, SRS-793, SRS-794, SRS-795, SRS-796, SRS-812, SRS-815, SRS-816

### fn `def _resolve_project_base(args: Namespace) -> Path` `priv` (L6697-6707)
- @brief Resolve the mandatory project base path for project-level commands.
- @details The project base is never derived from the current working directory and is never loaded from configuration (SRS-392, SRS-394, SRS-395, SRS-396).
- @param args Parsed CLI arguments namespace.
- @return Absolute path of the project base supplied by `--prj-base`.
- @throws ReqError If `--prj-base` is missing or the resolved path does not exist.
- @satisfies SRS-392, SRS-394, SRS-395, SRS-396

### fn `def _resolve_project_src_dirs(args: Namespace) -> tuple[Path, list[str]]` `priv` (L6710-6722)
- @brief Resolve project base and hardcoded single source directory (`SRC_DIR`).
- @details Validates `<prj-base>/.usereq.conf` strictly read-only (rejecting invalid JSON, non-object roots, or removed directory keys per SRS-788) and returns `(project_base, [SRC_DIR])`.
- @param args Input parameter `args`.
- @return {tuple[Path, list[str]]} Tuple `(project_base, [SRC_DIR])`.
- @throws ReqError If `--prj-base` is missing or `.usereq.conf` is invalid or has removed keys.
- @satisfies SRS-362, SRS-392, SRS-396, SRS-788

### fn `def _is_config_schema_command(args: Namespace) -> bool` `priv` (L6725-6742)
- @brief Detect the canonical configuration CLI command path.
- @details Configuration schema commands are `--print`, `--info`, `--print-raw`, `--write-config`, `--get`, `--set`, and `--unset` (SRS-519, SRS-593); they never trigger provider installation.
- @param args {Namespace} Parsed CLI namespace.
- @return {bool} True when any configuration schema command flag is present.

### fn `def _config_path_scope(path: str) -> str` `priv` (L6745-6759)
- @brief Resolve the storage scope addressed by one canonical configuration path.
- @details The second path token names the top-level parameter whose schema scope selects the persisted file (SRS-774, SRS-776); an unknown token resolves as global so the schema resolver reports it with its own diagnostic. Complexity: O(K). No side effects.
- @param path {str} Canonical colon-separated configuration path; empty for the full tree.
- @return {str} `SCOPE_PROJECT` when the addressed top-level parameter is project-scoped, `SCOPE_GLOBAL` when it is global-scoped or unknown, `"root"` for the root section.
- @satisfies SRS-774, SRS-776

### fn `def _config_write_store(args: Namespace, path: str, config_path: Path, project_path: Path | None) -> tuple[Path, tuple[str, ...]]` `priv` (L6762-6788)
- @brief Resolve the write target of one `--set` or `--unset` path.
- @details Project-scoped paths address `<prj-base>/.usereq.conf` and require `--prj-base`; root-section paths address `<prj-base>/.usereq.conf` when `--prj-base` is supplied and `~/.config/cli-usereq/config.json` otherwise; global-scoped paths address `~/.config/cli-usereq/config.json` (SRS-529, SRS-772, SRS-776, SRS-777). Complexity: O(K). No side effects beyond the `--prj-base` validation.
- @param args {Namespace} Parsed CLI namespace carrying the optional `prj_base` value.
- @param path {str} Canonical configuration path being written.
- @param config_path {Path} Absolute user-global configuration file path.
- @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None when `--prj-base` is absent.
- @return {tuple[Path, tuple[str, ...]]} `(file, keys)` of the addressed storage scope.
- @throws ReqError When a project-scoped path is written without a valid `--prj-base` (SRS-395, SRS-772).
- @satisfies SRS-529, SRS-772, SRS-776, SRS-777

### fn `def run_config_schema_command(args: Namespace) -> int` (L6791-6934)
- @brief Execute one configuration schema command.
- @details Dispatches `--print`, `--info`, `--print-raw`, `--write-config`, `--get`, `--set`, and `--unset`, writes payloads to stdout, and reports every diagnostic on stderr (SRS-519, SRS-532, SRS-597). Storage routing (SRS-776): `--print-raw` and `--write-config` address only `~/.config/cli-usereq/config.json` and ignore `--prj-base` (SRS-778); `--print`, `--info`, `--print-raw`, and `--get` are strictly read-only, resolving missing defaults in memory without creating or rewriting either configuration file (SRS-529, SRS-771, SRS-775, SRS-798, SRS-799); `--set` and `--unset` write global-scoped paths to `~/.config/cli-usereq/config.json` and project-scoped paths to `<prj-base>/.usereq.conf`, requiring `--prj-base` exactly for project-scoped paths through the SRS-395 error (SRS-772) and persisting all canonical keys of the addressed scope (SRS-768, SRS-770); a root-section write addresses the project-local file when `--prj-base` is supplied and the user-global file otherwise, persisting only addressed-scope keys (SRS-777). `--write-config` persists the global-scoped schema default of every canonical top-level parameter missing from the stored payload without altering stored values (SRS-593, SRS-594) through the validated atomic writer (SRS-595, SRS-596).
- @param args {Namespace} Parsed CLI namespace carrying the configuration flag values and the optional `--prj-base` value.
- @return {int} Process exit code: 0 on success, 1 on any configuration failure.
- @satisfies SRS-519, SRS-527, SRS-528, SRS-529, SRS-530, SRS-531, SRS-532, SRS-593, SRS-594, SRS-595, SRS-596, SRS-597, SRS-768, SRS-770, SRS-771, SRS-772, SRS-775, SRS-776, SRS-777, SRS-778, SRS-798, SRS-799

### fn `def _collect_git_changed_files(project_base: Path, *, since_ref: str | None = None,) -> set[str]` `priv` (L6937-6992)
- @brief Collect absolute paths of files modified in git relative to HEAD or `since_ref`.
- @param project_base Project root directory inside a git repository.
- @param since_ref Optional git ref (e.g. `HEAD~1`, `main`); when None, inspects working tree + index vs HEAD plus untracked files.
- @return {set[str]} Set of resolved absolute file paths.
- @throws ReqError When git cannot resolve the repository or ref.

### fn `def _load_project_config_readonly(project_base: Path) -> dict[str, Any]` `priv` (L6995-7060)
- @brief Read `<prj-base>/.usereq.conf` strictly read-only and reject removed directory keys.
- @details Validates that `<prj-base>/.usereq.conf` (when present) is a valid JSON object and does not contain removed keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788). Also verifies hardcoded directories stay contained within `project_base` (SRS-392). Side effects: none (read-only).
- @param project_base {Path} Resolved project base directory.
- @return {dict[str, Any]} Parsed JSON object (or `{}` when absent).
- @throws {ReqError} Exit 11 on unreadable file, invalid JSON, non-object payload, removed keys, or escaping paths.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-392, SRS-788, SRS-798, SRS-799, SRS-803

### fn `def run_context(args: Namespace) -> int` (L7063-7113)
- @brief Execute `context`: print resolved dynamic project context without writing config.
- @details Resolves project/git roots, packaged templates/guidelines directories, detected languages, guidelines, canonical docs, CLI version, normalized bundled prompts version, and supported workflow protocol versions strictly read-only, omitting `docs_dir`, `src_dir`, `tests_dir`, and `src_dirs` in both JSON and text output.
- @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
- @return {int} Process exit code 0.
- @satisfies SRS-392, SRS-803, SRS-819

### fn `def run_workflow_state(args: Namespace) -> int` (L7116-7138)
- @brief Execute `workflow-state`: print read-only Git workflow state and content hash.
- @details Requires `--prj-base`, runs strictly read-only NUL-delimited Git porcelain and HEAD probes plus deterministic length/NUL-framed SHA-256 content hashing over contained non-ignored working-tree files, and fails closed outside Git.
- @param args {Namespace} Parsed CLI namespace requiring `--prj-base`.
- @return {int} Exit code 0 on success.
- @throws {ReqError} Raised with exit code 1 when `--prj-base` is invalid or outside Git.
- @satisfies SRS-396, SRS-817, SRS-818

### fn `def run_catalog_check(args: Namespace) -> int` (L7141-7163)
- @brief Execute `catalog-check`: validate a prompt/template catalog offline without writes.
- @details Does not require `--prj-base`. Validates canonical prompts and templates, dry-renders across all supported providers in memory, emits schema-v1 JSON or a text summary, and returns exit code 0 when valid or 1 on validation errors.
- @param args {Namespace} Parsed CLI namespace carrying `--source`, optional `--tag`, `--json`.
- @return {int} Exit code 0 if `report['ok']` is True, 1 otherwise.
- @satisfies SRS-820, SRS-821

### fn `def run_ver_cmd(args: Namespace) -> int` (L7166-7191)
- @brief Execute `ver`: detect and print canonical semantic version from `.usereq.conf`.
- @details Resolves the git repository root and read-only `.usereq.conf` from optional `--git-base`/`--prj-base` or `cwd` and delegates to `usereq.release.run_ver`.
- @param args {Namespace} Parsed CLI namespace.
- @return {int} Exit code 0 on success.
- @throws {ReqError} Raised on version detection or configuration errors.
- @satisfies SRS-841, SRS-842, SRS-843, SRS-844

### fn `def run_chver_cmd(args: Namespace) -> int` (L7194-7214)
- @brief Execute `chver`: rewrite matched version files to `<major.minor.patch>`.
- @details Resolves the git repository root and read-only `.usereq.conf` from optional `--git-base`/`--prj-base` or `cwd` and delegates to `usereq.release.run_chver`.
- @param args {Namespace} Parsed CLI namespace carrying `chver_version`.
- @return {int} Exit code 0 on success.
- @throws {ReqError} Raised on invalid version, detection error, or write error.
- @satisfies SRS-841, SRS-842, SRS-843, SRS-845

### fn `def run_release_cmd(args: Namespace) -> int` (L7217-7252)
- @brief Execute `release`: run GAlias-compatible release pipeline or `--resume`.
- @details Validates release operands fail-closed via `parse_release_args`, resolves git root and read-only `.usereq.conf`, and delegates to `usereq.release.run_release`.
- @param args {Namespace} Parsed CLI namespace for `release`.
- @return {int} Exit code 0 on success.
- @throws {ReqError} Raised on invalid operands, failed hooks, unmet prerequisites, or git error.
- @satisfies SRS-841, SRS-842, SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851

### fn `def run_init(args: Namespace) -> int` (L7255-7279)
- @brief Execute `init`: bootstrap `.usereq.conf`, docs directory, and `REQUIREMENTS.md`.
- @satisfies SRS-392, SRS-804

### fn `def _resolve_srs_file_for_cli(project_base: Path, docs_dir: str, *, reject_target_symlink: bool = False) -> Path` `priv` (L7282-7312)
- @brief Resolve strictly contained `REQUIREMENTS.md` path for SRS CLI subcommands.
- @param project_base {Path} Resolved project base directory.
- @param docs_dir {str} Project-relative documentation directory.
- @param reject_target_symlink {bool} When True, reject symlink targets/ancestors.
- @return {Path} Strictly contained path to `REQUIREMENTS.md`.
- @throws {ReqError} Exit 1 when containment fails or `REQUIREMENTS.md` is missing.
- @satisfies SRS-392, SRS-805, SRS-806, SRS-807, SRS-808

### fn `def run_srs_lint(args: Namespace) -> int` (L7315-7330)
- @brief Execute `srs-lint`: deterministically validate REQUIREMENTS.md.
- @satisfies SRS-392, SRS-805

### fn `def run_trace(args: Namespace) -> int` (L7333-7361)
- @brief Execute `trace`: build bidirectional SRS-to-code/tests/included-files traceability matrix.
- @satisfies SRS-392, SRS-806

### fn `def run_srs_diff(args: Namespace) -> int` (L7364-7396)
- @brief Execute `srs-diff`: diff REQUIREMENTS.md against git ref and show impacted code/tests/included files.
- @satisfies SRS-392, SRS-807

### fn `def run_impact(args: Namespace) -> int` (L7399-7438)
- @brief Execute `impact`: resolve impacted source, test, and included-file symbols for requirement IDs.
- @satisfies SRS-392, SRS-807

### fn `def run_srs_renumber(args: Namespace) -> int` (L7441-7479)
- @brief Execute `srs-renumber`: deterministically renumber REQUIREMENTS.md and optional `
- @satisfies ` tags.
- @satisfies SRS-392, SRS-808

### fn `def _top_level_flags_before_subcommand(argv_list: list[str]) -> list[str]` `priv` (L7522-7558)
- @brief Extract leading top-level option tokens appearing before any subcommand or `--set`/`--get` value.
- @details Prevents positional values such as `req find FUNCTION --upgrade` or `req test-static-check command echo --version` from hijacking execution via pre-parse substring checks.
- @param argv_list Raw CLI argument tokens.
- @return {list[str]} Leading top-level tokens eligible for early `--upgrade`/`--uninstall`/`--ver` handling.
- @satisfies SRS-811

### fn `def main(argv: list[str] | None = None) -> int` (L7561-7718)
- @brief CLI entry point for console_scripts and `-m` execution.
- @details Returns an exit code (0 success, non-zero on error).
- @param argv Input parameter `argv`.
- @return {int} Function return value.

- var `FORCE_ONLINE_RELEASE_CHECK = force_online_release_check` (L7578)
- @brief CLI entry point for console_scripts and `-m` execution.
- @details Returns an exit code (0 success, non-zero on error).
- @param argv Input parameter `argv`.
- @return {int} Function return value.
- var `FORCE_ONLINE_RELEASE_CHECK = previous_force_online_release_check` (L7585)
- var `VERBOSE = getattr(args, "verbose", False)` (L7603)
- var `DEBUG = getattr(args, "debug", False)` (L7604)
## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`REPO_ROOT`|var|pub|80||
|`RESOURCE_ROOT`|var|pub|83||
|`VERBOSE`|var|pub|86||
|`DEBUG`|var|pub|89||
|`REQUIREMENTS_TEMPLATE_NAME`|var|pub|92||
|`AUTO_INSTALL_CONFIG_KEY`|var|pub|95||
|`VALID_PROVIDERS`|var|pub|98||
|`GLOBAL_CONFIG_DIRNAME`|var|pub|101||
|`GLOBAL_CONFIG_APP_DIRNAME`|var|pub|104||
|`GLOBAL_CONFIG_FILENAME`|var|pub|107||
|`INSTALLED_SKILLS_MANIFEST_FILENAME`|var|pub|110||
|`INSTALLED_SKILLS_MANIFEST_SCHEMA_VERSION`|var|pub|113||
|`home_dir`|fn|pub|116-124|def home_dir() -> Path|
|`get_global_config_path`|fn|pub|127-141|def get_global_config_path() -> Path|
|`get_installed_skills_manifest_path`|fn|pub|144-153|def get_installed_skills_manifest_path() -> Path|
|`get_project_config_path`|fn|pub|156-168|def get_project_config_path(project_base: Path) -> Path|
|`guidelines_dir`|fn|pub|171-181|def guidelines_dir() -> Path|
|`templates_dir`|fn|pub|184-194|def templates_dir() -> Path|
|`format_home_relative_path`|fn|pub|197-219|def format_home_relative_path(path: Path) -> str|
|`provider_skills_root`|fn|pub|222-252|def provider_skills_root(provider: str) -> Path|
|`provider_skills_path`|fn|pub|255-266|def provider_skills_path(provider: str) -> str|
|`INVALID_WT_NAME_RE`|var|pub|269||
|`validate_provider_name`|fn|pub|273-293|def validate_provider_name(name: str) -> str|
|`resolve_provider_configs`|fn|pub|296-317|def resolve_provider_configs(provider_names: list[str],) ...|
|`ANSI_BRIGHT_RED`|var|pub|320||
|`ANSI_BRIGHT_GREEN`|var|pub|323||
|`ANSI_RESET`|var|pub|326||
|`RELEASE_CHECK_TIMEOUT_SECONDS`|var|pub|329||
|`RELEASE_CHECK_IDLE_DELAY_SECONDS`|var|pub|332||
|`RELEASE_CHECK_RATE_LIMIT_IDLE_DELAY_SECONDS`|var|pub|335||
|`TOOL_PROGRAM_NAME`|var|pub|338||
|`TOOL_RECEIPT_FILENAME`|var|pub|344||
|`NON_REGISTRY_REQUIREMENT_KEYS`|var|pub|347||
|`RELEASE_CHECK_PROGRAM_NAME`|var|pub|361||
|`GITHUB_REPOSITORY_OWNER`|var|pub|366||
|`GITHUB_REPOSITORY_NAME`|var|pub|369||
|`RELEASE_CHECK_IDLE_CACHE_ROOT_DIRNAME`|var|pub|372||
|`RELEASE_CHECK_IDLE_FILENAME`|var|pub|375||
|`GITHUB_RELEASES_LATEST_URL`|var|pub|378||
|`GITHUB_UPGRADE_SOURCE`|var|pub|387||
|`PYPI_PROJECT_JSON_URL`|var|pub|394||
|`UNKNOWN_VERSION_LABEL`|var|pub|400||
|`VERSION_REPORT_LABEL_WIDTH`|var|pub|403||
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|406||
|`ReqError`|class|pub|410-425|class ReqError(Exception)|
|`ReqError.__init__`|fn|priv|415-425|def __init__(self, message: str, code: int = 1) -> None|
|`log`|fn|pub|428-435|def log(msg: str) -> None|
|`dlog`|fn|pub|438-446|def dlog(msg: str) -> None|
|`vlog`|fn|pub|449-457|def vlog(msg: str) -> None|
|`build_parser`|fn|pub|460-1310|def build_parser() -> argparse.ArgumentParser|
|`parse_args`|fn|pub|1313-1320|def parse_args(argv: list[str] | None = None) -> Namespace|
|`load_package_version`|fn|pub|1323-1335|def load_package_version() -> str|
|`maybe_print_version`|fn|pub|1338-1386|def maybe_print_version(argv: list[str], pypi_latest: str...|
|`_resolve_github_upgrade_tag`|fn|priv|1389-1417|def _resolve_github_upgrade_tag() -> str|
|`_installed_tool_uses_registry_source`|fn|priv|1420-1471|def _installed_tool_uses_registry_source() -> bool|
|`run_upgrade`|fn|pub|1474-1548|def run_upgrade(use_github: bool = False, force: bool = F...|
|`run_uninstall`|fn|pub|1551-1581|def run_uninstall() -> None|
|`normalize_release_tag`|fn|pub|1584-1594|def normalize_release_tag(tag: str) -> str|
|`parse_version_tuple`|fn|pub|1597-1619|def parse_version_tuple(version: str) -> tuple[int, ...] ...|
|`is_newer_version`|fn|pub|1622-1638|def is_newer_version(current: str, latest: str) -> bool|
|`parse_github_owner_repository`|fn|pub|1641-1665|def parse_github_owner_repository(remote_url: str) -> tup...|
|`read_git_remote_verbose`|fn|pub|1668-1685|def read_git_remote_verbose(cwd: str | None = None) -> str|
|`resolve_github_owner_repository_from_active_remotes`|fn|pub|1688-1746|def resolve_github_owner_repository_from_active_remotes()...|
|`resolve_pypi_latest_version_url`|fn|pub|1749-1756|def resolve_pypi_latest_version_url() -> str|
|`fetch_pypi_latest_version`|fn|pub|1759-1793|def fetch_pypi_latest_version(timeout_seconds: float = RE...|
|`fetch_github_latest_version`|fn|pub|1796-1835|def fetch_github_latest_version(timeout_seconds: float = ...|
|`format_unix_timestamp_utc`|fn|pub|1838-1848|def format_unix_timestamp_utc(timestamp_seconds: int) -> str|
|`get_release_check_idle_file_path`|fn|pub|1851-1866|def get_release_check_idle_file_path(program_name: str = ...|
|`cleanup_release_check_idle_state_cache`|fn|pub|1869-1890|def cleanup_release_check_idle_state_cache(program_name: ...|
|`read_release_check_idle_state`|fn|pub|1893-1955|def read_release_check_idle_state(file_path: Path) -> dic...|
|`should_execute_release_check`|fn|pub|1958-1976|def should_execute_release_check(idle_state: Mapping[str,...|
|`parse_retry_after_seconds`|fn|pub|1979-2008|def parse_retry_after_seconds(retry_after_header: str | N...|
|`write_release_check_idle_state_payload`|fn|pub|2011-2038|def write_release_check_idle_state_payload(file_path: Pat...|
|`write_release_check_idle_state`|fn|pub|2041-2060|def write_release_check_idle_state(file_path: Path, now_t...|
|`write_failed_release_check_idle_state`|fn|pub|2063-2092|def write_failed_release_check_idle_state(file_path: Path...|
|`persist_failed_release_check_idle_state`|fn|pub|2095-2122|def persist_failed_release_check_idle_state(file_path: Pa...|
|`maybe_notify_newer_version`|fn|pub|2125-2259|def maybe_notify_newer_version(timeout_seconds: float = R...|
|`ensure_doc_directory`|fn|pub|2262-2297|def ensure_doc_directory(path: str, project_base: Path, *...|
|`ensure_test_directory`|fn|pub|2300-2335|def ensure_test_directory(path: str, project_base: Path, ...|
|`ensure_src_directory`|fn|pub|2338-2373|def ensure_src_directory(path: str, project_base: Path, *...|
|`make_relative_if_contains_project`|fn|pub|2376-2414|def make_relative_if_contains_project(path_value: str, pr...|
|`resolve_absolute`|fn|pub|2417-2430|def resolve_absolute(normalized: str, project_base: Path)...|
|`resolve_git_root`|fn|pub|2433-2459|def resolve_git_root(target_path: Path) -> Path|
|`sanitize_branch_name`|fn|pub|2462-2469|def sanitize_branch_name(branch: str) -> str|
|`validate_wt_name`|fn|pub|2472-2490|def validate_wt_name(wt_name: str) -> bool|
|`_project_payload_missing_defaults`|fn|priv|2493-2520|def _project_payload_missing_defaults(raw: Mapping[str, A...|
|`_merge_project_static_check`|fn|priv|2523-2548|def _merge_project_static_check(raw_sc: Mapping[str, Any]...|
|`_sync_project_payload`|fn|priv|2551-2619|def _sync_project_payload(project_base: Path, *, raw: dic...|
|`load_full_config`|fn|pub|2622-2635|def load_full_config(project_base: Path) -> dict|
|`save_config`|fn|pub|2638-2666|def save_config(project_base: Path, static_check_config: ...|
|`load_config`|fn|pub|2669-2690|def load_config(project_base: Path | None) -> dict[str, str]|
|`load_static_check_from_config`|fn|pub|2693-2730|def load_static_check_from_config(project_base: Path | No...|
|`_static_check_entry_identity`|fn|priv|2733-2754|def _static_check_entry_identity(canonical_lang: str, ent...|
|`load_persisted_providers`|fn|pub|2757-2797|def load_persisted_providers() -> list[str]|
|`_read_config_payload`|fn|priv|2800-2825|def _read_config_payload() -> dict|
|`_write_config_payload`|fn|priv|2828-2852|def _write_config_payload(payload: dict) -> None|
|`_read_project_payload`|fn|priv|2855-2895|def _read_project_payload(project_base: Path) -> dict|
|`_write_project_payload`|fn|priv|2898-2926|def _write_project_payload(project_base: Path, payload: d...|
|`load_auto_install_enabled`|fn|pub|2929-2948|def load_auto_install_enabled() -> bool|
|`apply_enabled_providers`|fn|pub|2951-2978|def apply_enabled_providers(names: list[str]) -> None|
|`apply_disabled_providers`|fn|pub|2981-3005|def apply_disabled_providers(names: list[str]) -> None|
|`apply_enable_static_check_specs`|fn|pub|3008-3056|def apply_enable_static_check_specs(project_base: Path, s...|
|`apply_disable_static_check_specs`|fn|pub|3059-3117|def apply_disable_static_check_specs(project_base: Path, ...|
|`apply_reset_static_check`|fn|pub|3120-3138|def apply_reset_static_check(project_base: Path) -> None|
|`apply_auto_install_config`|fn|pub|3141-3155|def apply_auto_install_config(enabled: bool) -> None|
|`_is_provider_config_command`|fn|priv|3158-3176|def _is_provider_config_command(args: Namespace) -> bool|
|`run_config_commands`|fn|pub|3179-3213|def run_config_commands(args: Namespace) -> None|
|`_non_symlink_regular_files`|fn|priv|3216-3236|def _non_symlink_regular_files(directory: Path) -> list[P...|
|`generate_guidelines_file_list`|fn|pub|3239-3257|def generate_guidelines_file_list() -> str|
|`generate_guidelines_file_names`|fn|pub|3260-3272|def generate_guidelines_file_names() -> list[str]|
|`generate_templates_file_names`|fn|pub|3275-3285|def generate_templates_file_names() -> list[str]|
|`_print_resource_report`|fn|priv|3288-3307|def _print_resource_report() -> None|
|`ensure_relative`|fn|pub|3310-3323|def ensure_relative(value: str, name: str, code: int) -> ...|
|`write_text_file`|fn|pub|3326-3335|def write_text_file(dst: Path, text: str) -> None|
|`_write_text_atomic`|fn|priv|3338-3383|def _write_text_atomic(dst: Path, text: str) -> None|
|`_read_installed_skills_manifest`|fn|priv|3386-3443|def _read_installed_skills_manifest() -> dict[str, list[s...|
|`_write_installed_skills_manifest`|fn|priv|3446-3470|def _write_installed_skills_manifest(providers_map: Mappi...|
|`_build_skill_replacements`|fn|priv|3473-3492|def _build_skill_replacements() -> dict[str, str]|
|`_read_packaged_prompt`|fn|priv|3495-3508|def _read_packaged_prompt(path: Path) -> str|
|`_packaged_protocol`|fn|priv|3511-3528|def _packaged_protocol() -> str|
|`_render_skill_document`|fn|priv|3531-3555|def _render_skill_document(prompt_name: str, raw_prompt_t...|
|`_is_managed_skill_dir`|fn|priv|3558-3605|def _is_managed_skill_dir(skill_dir: Path, provider: str,...|
|`copy_with_replacements`|fn|pub|3608-3621|def copy_with_replacements(src: Path, dst: Path, replacem...|
|`extract_frontmatter`|fn|pub|3624-3635|def extract_frontmatter(content: str) -> tuple[str, str]|
|`_version_text`|fn|priv|3638-3646|def _version_text(value: object) -> str|
|`read_skill_version_pair`|fn|pub|3649-3679|def read_skill_version_pair(frontmatter: str) -> tuple[st...|
|`format_skill_version_pair`|fn|pub|3682-3691|def format_skill_version_pair(prompt_version: str, cli_ve...|
|`extract_purpose_first_bullet`|fn|pub|3694-3716|def extract_purpose_first_bullet(body: str) -> str|
|`_extract_section_text`|fn|priv|3719-3744|def _extract_section_text(body: str, section_name: str) -...|
|`list_docs_templates`|fn|pub|3747-3765|def list_docs_templates() -> list[Path]|
|`find_requirements_template`|fn|pub|3768-3783|def find_requirements_template(docs_templates: list[Path]...|
|`ensure_wrapped`|fn|pub|3786-3799|def ensure_wrapped(target: Path, project_base: Path, code...|
|`prune_empty_dirs`|fn|pub|3802-3817|def prune_empty_dirs(root: Path) -> None|
|`remove_generated_resources`|fn|pub|3820-3858|def remove_generated_resources(*, all_providers: bool = F...|
|`_render_simple_table`|fn|priv|3861-3884|def _render_simple_table(headers: list[str], rows: list[l...|
|`_line`|fn|priv|3874-3879|def _line(cells: list[str]) -> str|
|`AUDIT_STATIC_CHECK_WRAP_WIDTH`|var|pub|3887||
|`_wrap_audit_static_check_cell`|fn|priv|3890-3912|def _wrap_audit_static_check_cell(value: str) -> list[str]|
|`_render_wrapped_table`|fn|priv|3915-3958|def _render_wrapped_table(headers: list[str], rows: list[...|
|`_physical_lines`|fn|priv|3942-3950|def _physical_lines(cells: list[list[str]], height: int) ...|
|`_provider_skill_installed`|fn|priv|3961-3976|def _provider_skill_installed(provider: str, skill_name: ...|
|`_packaged_prompt_names`|fn|priv|3979-3991|def _packaged_prompt_names() -> list[str]|
|`_read_installed_skill_version_pair`|fn|priv|3994-4016|def _read_installed_skill_version_pair(skill_file: Path) ...|
|`collect_skill_check_anomalies`|fn|pub|4019-4130|def collect_skill_check_anomalies(prompt_names: list[str]...|
|`SKILL_CHECK_TABLE_TITLE`|var|pub|4133||
|`SKILL_CHECK_TABLE_COLUMNS`|var|pub|4136||
|`run_check`|fn|pub|4140-4181|def run_check(args: Namespace) -> int|
|`run_install`|fn|pub|4184-4197|def run_install(args: Namespace) -> None|
|`run_uninstall_providers`|fn|pub|4200-4216|def run_uninstall_providers(args: Namespace) -> None|
|`run_show`|fn|pub|4219-4321|def run_show(args: Namespace) -> None|
|`run_audit`|fn|pub|4324-4380|def run_audit(args: Namespace) -> None|
|`_maybe_auto_install_after_upgrade`|fn|priv|4383-4432|def _maybe_auto_install_after_upgrade(argv_list: list[str...|
|`_validate_enable_static_check_command_executables`|fn|priv|4435-4464|def _validate_enable_static_check_command_executables(sta...|
|`run`|fn|pub|4467-4774|def run(args: Namespace) -> None|
|`VERBOSE`|var|pub|4490||
|`DEBUG`|var|pub|4491||
|`_format_install_table`|fn|priv|4665-4757|def _format_install_table(skills_map: dict[str, set[str]]...|
|`_wrap_cell`|fn|priv|4698-4719|def _wrap_cell(value: str, width: int, allow_wrap: bool) ...|
|`_render_row`|fn|priv|4721-4741|def _render_row(provider: str, skills: str) -> list[str]|
|`_colorize_table_border`|fn|priv|4759-4770|def _colorize_table_border(line: str) -> str|
|`SUPPORTED_EXTENSIONS`|var|pub|4784||
|`EMPTY_REFERENCES_DIRECTIVE`|var|pub|4832||
|`EMPTY_STATIC_CHECK_DIRECTIVE`|var|pub|4839||
|`_collect_source_files`|fn|priv|4847-4869|def _collect_source_files(src_dirs: list[str], project_ba...|
|`_build_ascii_tree`|fn|priv|4872-4915|def _build_ascii_tree(paths: list[str]) -> str|
|`_emit`|fn|priv|4896-4912|def _emit(branch: dict[str, dict[str, Any] | None], prefi...|
|`_format_files_structure_markdown`|fn|priv|4918-4930|def _format_files_structure_markdown(files: list[str], pr...|
|`_is_standalone_command`|fn|priv|4933-4943|def _is_standalone_command(args: Namespace) -> bool|
|`_is_project_scan_command`|fn|priv|4946-4962|def _is_project_scan_command(args: Namespace) -> bool|
|`_require_prj_base`|fn|priv|4965-4985|def _require_prj_base(args: Namespace) -> Path|
|`_optional_prj_base`|fn|priv|4988-5001|def _optional_prj_base(args: Namespace) -> Path | None|
|`_require_git_base_value`|fn|priv|5004-5021|def _require_git_base_value(args: Namespace) -> Path|
|`_require_git_base`|fn|priv|5024-5035|def _require_git_base(args: Namespace) -> Path|
|`run_git_check`|fn|pub|5038-5096|def run_git_check(args: Namespace) -> None|
|`run_docs_check`|fn|pub|5099-5143|def run_docs_check(args: Namespace) -> None|
|`_list_git_worktrees`|fn|priv|5146-5203|def _list_git_worktrees(git_path: Path) -> list[dict[str,...|
|`_git_branch_exists`|fn|priv|5206-5234|def _git_branch_exists(git_path: Path, branch_name: str) ...|
|`run_git_wt_name`|fn|pub|5237-5289|def run_git_wt_name(args: Namespace) -> None|
|`_worktree_path_exists_exact`|fn|priv|5292-5304|def _worktree_path_exists_exact(git_path: Path, target_pa...|
|`_rollback_worktree_create`|fn|priv|5307-5367|def _rollback_worktree_create(git_path: Path, wt_path: Pa...|
|`run_git_wt_create`|fn|pub|5370-5496|def run_git_wt_create(args: Namespace) -> None|
|`run_git_wt_delete`|fn|pub|5499-5585|def run_git_wt_delete(args: Namespace) -> None|
|`run_files_tokens`|fn|pub|5588-5609|def run_files_tokens(files: list[str]) -> None|
|`run_files_summarize`|fn|pub|5612-5632|def run_files_summarize(files: list[str]) -> None|
|`run_files_compress`|fn|pub|5635-5650|def run_files_compress(files: list[str]) -> None|
|`run_files_find`|fn|pub|5653-5678|def run_files_find(args_list: list[str]) -> None|
|`run_summarize`|fn|pub|5681-5717|def run_summarize(args: Namespace) -> None|
|`run_references`|fn|pub|5720-5812|def run_references(args: Namespace) -> None|
|`run_compress_cmd`|fn|pub|5815-5834|def run_compress_cmd(args: Namespace) -> None|
|`run_find`|fn|pub|5837-5865|def run_find(args: Namespace) -> None|
|`run_tokens`|fn|pub|5868-5912|def run_tokens(args: Namespace) -> None|
|`_format_static_check_entry_spec`|fn|priv|5915-5930|def _format_static_check_entry_spec(entry: Mapping[str, A...|
|`_ensure_language_state`|fn|priv|5933-5966|def _ensure_language_state(lang_states: dict[str, dict[st...|
|`_append_unique`|fn|priv|5969-5978|def _append_unique(items: list[str], value: str) -> None|
|`_record_checker_invocations`|fn|priv|5981-6002|def _record_checker_invocations(lang_states: dict[str, di...|
|`_build_static_check_json_payload`|fn|priv|6005-6106|def _build_static_check_json_payload(*, command: str, pro...|
|`run_files_static_check_cmd`|fn|pub|6109-6309|def run_files_static_check_cmd(files: list[str], args: Na...|
|`run_project_static_check_cmd`|fn|pub|6312-6694|def run_project_static_check_cmd(args: Namespace) -> int|
|`_resolve_project_base`|fn|priv|6697-6707|def _resolve_project_base(args: Namespace) -> Path|
|`_resolve_project_src_dirs`|fn|priv|6710-6722|def _resolve_project_src_dirs(args: Namespace) -> tuple[P...|
|`_is_config_schema_command`|fn|priv|6725-6742|def _is_config_schema_command(args: Namespace) -> bool|
|`_config_path_scope`|fn|priv|6745-6759|def _config_path_scope(path: str) -> str|
|`_config_write_store`|fn|priv|6762-6788|def _config_write_store(args: Namespace, path: str, confi...|
|`run_config_schema_command`|fn|pub|6791-6934|def run_config_schema_command(args: Namespace) -> int|
|`_collect_git_changed_files`|fn|priv|6937-6992|def _collect_git_changed_files(project_base: Path, *, sin...|
|`_load_project_config_readonly`|fn|priv|6995-7060|def _load_project_config_readonly(project_base: Path) -> ...|
|`run_context`|fn|pub|7063-7113|def run_context(args: Namespace) -> int|
|`run_workflow_state`|fn|pub|7116-7138|def run_workflow_state(args: Namespace) -> int|
|`run_catalog_check`|fn|pub|7141-7163|def run_catalog_check(args: Namespace) -> int|
|`run_ver_cmd`|fn|pub|7166-7191|def run_ver_cmd(args: Namespace) -> int|
|`run_chver_cmd`|fn|pub|7194-7214|def run_chver_cmd(args: Namespace) -> int|
|`run_release_cmd`|fn|pub|7217-7252|def run_release_cmd(args: Namespace) -> int|
|`run_init`|fn|pub|7255-7279|def run_init(args: Namespace) -> int|
|`_resolve_srs_file_for_cli`|fn|priv|7282-7312|def _resolve_srs_file_for_cli(project_base: Path, docs_di...|
|`run_srs_lint`|fn|pub|7315-7330|def run_srs_lint(args: Namespace) -> int|
|`run_trace`|fn|pub|7333-7361|def run_trace(args: Namespace) -> int|
|`run_srs_diff`|fn|pub|7364-7396|def run_srs_diff(args: Namespace) -> int|
|`run_impact`|fn|pub|7399-7438|def run_impact(args: Namespace) -> int|
|`run_srs_renumber`|fn|pub|7441-7479|def run_srs_renumber(args: Namespace) -> int|
|`_top_level_flags_before_subcommand`|fn|priv|7522-7558|def _top_level_flags_before_subcommand(argv_list: list[st...|
|`main`|fn|pub|7561-7718|def main(argv: list[str] | None = None) -> int|
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|7578||
|`FORCE_ONLINE_RELEASE_CHECK`|var|pub|7585||
|`VERBOSE`|var|pub|7603||
|`DEBUG`|var|pub|7604||


---

# compress.py | Python | 556L | 14 symbols | 7 imports | 52 comments
> Path: `src/usereq/compress.py`
- @brief Source code compressor for LLM context optimization.
- @details Parses a source file and removes all comments (inline, single-line, multi-line), blank lines, trailing whitespace, and redundant spacing while preserving language semantics (e.g. Python indentation). Leverages LanguageSpec from source_analyzer to correctly identify comment syntax for each supported language.

## Imports
```
import ast
import io
import os
import sys
import tokenize
from .source_analyzer import build_language_specs
import argparse
```

## Definitions

- var `EXT_LANG_MAP = {` (L19)
- var `INDENT_SIGNIFICANT = {"python", "haskell", "elixir"}` (L38)
### fn `def _get_specs()` `priv` (L45-53)
- @brief Cached language specification dictionary initialized lazily.
- @brief Return cached language specifications, initializing once.
- @details If cache is empty, calls `build_language_specs()` to populate it.
- @return Dictionary mapping normalized language keys to language specs.

### fn `def detect_language(filepath: str) -> str | None` (L56-63)
- @brief Detect language key from file extension.
- @details Uses `EXT_LANG_MAP` for lookup. Case-insensitive extension matching.
- @param filepath Source file path.
- @return Normalized language key, or None when extension is unsupported.

### fn `def _is_in_string(line: str, pos: int, string_delimiters: tuple) -> bool` `priv` (L66-105)
- @brief Check if position `pos` in `line` is inside a string literal.
- @details iterates through the line handling escaped delimiters.
- @param line The code line string.
- @param pos The character index to check.
- @param string_delimiters Tuple of string delimiter characters/sequences.
- @return True if `pos` is inside a string, False otherwise.

### fn `def _remove_inline_comment(line: str, single_comment: str, string_delimiters: tuple) -> str` `priv` (L108-149)
- @brief Remove trailing single-line comment from a code line.
- @details Respects string literals; does not remove comments inside strings.
- @param line The code line string.
- @param single_comment The single-line comment marker (e.g., "//", "#").
- @param string_delimiters Tuple of string delimiters to respect.
- @return The line content before the comment starts.

### fn `def _is_python_docstring_line(line: str) -> bool` `priv` (L152-163)
- @brief Check if a line is a standalone Python docstring (triple-quote only).
- @details Implements the _is_python_docstring_line function behavior with deterministic control flow.
- @param line The code line string.
- @return True if the line appears to be a standalone triple-quoted string.

### fn `def _strip_vhdl_comments_from_line(line: str, in_block_comment: bool) -> tuple[str, bool]` `priv` (L166-226)
- @brief Strip `--` and VHDL-2008 `/* ... */` comments from one VHDL line while preserving strings, extended identifiers, character literals, and tick attributes.
- @details Recognizes doubled `""` escapes inside double-quoted strings and `\\...\\` extended identifiers without treating `'` as a string delimiter so `'0'` and `clk'event` remain intact (SRS-853).
- @param line {str} Raw VHDL source line without trailing newline.
- @param in_block_comment {bool} True when entering this line inside a `/* ... */` comment.
- @return {tuple[str, bool]} Tuple `(code_without_comments, next_in_block_comment)`.
- @satisfies SRS-853

### fn `def _format_result(entries: list[tuple[int, str]]) -> str` `priv` (L229-236)
- @brief Format compressed entries with unconditional original line-number prefixes.
- @details Deterministic one-to-one mapping; no line-number branch exists because numbering is unconditional (SRS-605, SRS-607).
- @param entries {List[Tuple[int, str]]} Tuples of (original_line_number, compressed_text).
- @return {str} Compressed payload where every line is `<n>: <text>` with the original source line number.

### fn `def _compress_python_ast(source: str) -> str | None` `priv` (L239-317)
- @brief AST- and tokenize-safe Python compressor preserving syntactic validity.
- @details Removes Python comments and standalone string-literal docstrings using `ast` and `tokenize` so assigned multiline strings containing `#` are never corrupted, and replaces docstring-only class/function bodies with `...` to prevent empty-body SyntaxErrors. Returns None when `source` cannot be parsed so callers fall back to the line-based compressor.
- @param source {str} Raw Python source text.
- @return {str | None} Compressed `<n>: <line>` text, or None on parse/tokenize errors.

### fn `def _is_str_expr(stmt: ast.stmt) -> bool` `priv` (L258-263)
- @brief AST- and tokenize-safe Python compressor preserving syntactic validity.
- @details Removes Python comments and standalone string-literal docstrings using `ast` and `tokenize` so assigned multiline strings containing `#` are never corrupted, and replaces docstring-only class/function bodies with `...` to prevent empty-body SyntaxErrors. Returns None when `source` cannot be parsed so callers fall back to the line-based compressor.
- @param source {str} Raw Python source text.
- @return {str | None} Compressed `<n>: <line>` text, or None on parse/tokenize errors.

### fn `def compress_source(source: str, language: str) -> str` (L320-504)
- @brief Compress source code by removing comments, blank lines, and extra whitespace.
- @details Preserves indentation for indent-significant languages (Python, Haskell, Elixir). Uses AST/tokenize-safe compression for valid Python files so multiline strings and docstring-only bodies remain valid Python. Comment, docstring, blank-line, and whitespace removal are unconditional (SRS-608); line-number prefixes reference pre-compression source positions.
- @param source The source code string.
- @param language {str} Language identifier (e.g. "python", "javascript").
- @return {str} Compressed payload with every line prefixed as `<n>:` carrying the original source line number (SRS-605, SRS-607).
- @throws ValueError If language is unsupported.

### fn `def compress_file(filepath: str, language: str | None = None) -> str` (L507-526)
- @brief Compress a source file by removing comments and extra whitespace, always emitting line numbers.
- @details Delegates to compress_source; line-number prefixes are unconditional (SRS-607).
- @param filepath {str} Path to the source file.
- @param language {str | None} Optional language override. Auto-detected from extension when None.
- @return {str} Compressed source code string with `<n>:` original line-number prefixes (SRS-605, SRS-607).
- @throws ValueError If language cannot be detected or is unsupported.

### fn `def main()` (L529-552)
- @brief Execute the standalone compression CLI.
- @details Parses command-line arguments and invokes `compress_file`, printing the line-numbered result to stdout or errors to stderr. No line-number option is defined (SRS-606); output is always line-numbered (SRS-605).
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`EXT_LANG_MAP`|var|pub|19||
|`INDENT_SIGNIFICANT`|var|pub|38||
|`_get_specs`|fn|priv|45-53|def _get_specs()|
|`detect_language`|fn|pub|56-63|def detect_language(filepath: str) -> str | None|
|`_is_in_string`|fn|priv|66-105|def _is_in_string(line: str, pos: int, string_delimiters:...|
|`_remove_inline_comment`|fn|priv|108-149|def _remove_inline_comment(line: str, single_comment: str...|
|`_is_python_docstring_line`|fn|priv|152-163|def _is_python_docstring_line(line: str) -> bool|
|`_strip_vhdl_comments_from_line`|fn|priv|166-226|def _strip_vhdl_comments_from_line(line: str, in_block_co...|
|`_format_result`|fn|priv|229-236|def _format_result(entries: list[tuple[int, str]]) -> str|
|`_compress_python_ast`|fn|priv|239-317|def _compress_python_ast(source: str) -> str | None|
|`_is_str_expr`|fn|priv|258-263|def _is_str_expr(stmt: ast.stmt) -> bool|
|`compress_source`|fn|pub|320-504|def compress_source(source: str, language: str) -> str|
|`compress_file`|fn|pub|507-526|def compress_file(filepath: str, language: str | None = N...|
|`main`|fn|pub|529-552|def main()|


---

# compress_files.py | Python | 124L | 4 symbols | 5 imports | 6 comments
> Path: `src/usereq/compress_files.py`
- @brief Compress and concatenate multiple source files.
- @details Uses the compress module to strip comments and whitespace from each input file, then concatenates results with a compact header per file for unique identification by an LLM agent.

## Imports
```
import os
import sys
from pathlib import Path
from .compress import compress_file, detect_language
import argparse
```

## Definitions

### fn `def _extract_line_range(compressed_with_line_numbers: str) -> tuple[int, int]` `priv` (L17-32)
- @brief Extract source line interval from compressed output with <n>: prefixes.
- @details Parses the first token of each line as an integer line number.
- @param compressed_with_line_numbers {str} Line-numbered compressed payload emitted by compress_file (SRS-605).
- @return {Tuple[int, int]} Tuple (line_start, line_end) derived from preserved `<n>:` prefixes; returns (0, 0) when no prefixed lines exist.

### fn `def _format_output_path(filepath: str, output_base: Path | None) -> str` `priv` (L35-46)
- @brief Build the header-visible path for one compressed source file.
- @details Implements the _format_output_path function behavior with deterministic control flow.
- @param filepath Absolute or relative source file path.
- @param output_base Project-home base used to relativize output paths.
- @return Original filepath when output_base is None; otherwise POSIX relative path from output_base.

### fn `def compress_files(filepaths: list[str], verbose: bool = False, output_base: Path | None = None) -> str` (L49-100)
- @brief Compress multiple source files and concatenate with identifying headers, always emitting line numbers.
- @details Each file is compressed with unconditional comment removal (SRS-608) and emitted as: header line `@@@ <path> | <lang>`, line-range metadata `> Lines: <start>-<end>`, and a fenced code block whose lines carry `<n>:` original line-number prefixes. No line-number toggle parameter exists (SRS-607). Files are separated by a blank line.
- @param filepaths {List[str]} List of source file paths.
- @param verbose {bool} If True, emits progress status messages on stderr.
- @param output_base {Path | None} Project-home base used to render header paths as relative paths.
- @return {str} Concatenated line-numbered compressed output string (SRS-605, SRS-607).
- @throws ValueError If no files could be processed.

### fn `def main()` (L103-120)
- @brief Execute the multi-file compression CLI command.
- @details Parses command-line arguments, calls `compress_files`, and prints the line-numbered output or errors. No line-number option is defined (SRS-606); output is always line-numbered (SRS-605).
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_extract_line_range`|fn|priv|17-32|def _extract_line_range(compressed_with_line_numbers: str...|
|`_format_output_path`|fn|priv|35-46|def _format_output_path(filepath: str, output_base: Path ...|
|`compress_files`|fn|pub|49-100|def compress_files(filepaths: list[str], verbose: bool = ...|
|`main`|fn|pub|103-120|def main()|


---

# config_cli.py | Python | 1926L | 66 symbols | 15 imports | 69 comments
> Path: `src/usereq/config_cli.py`
- @brief Configuration CLI operations and deterministic tree rendering.
- @details Implements the canonical configuration interface of the useReq CLI:
typed path resolution, strict schema validation, atomic persistence, JSON reads, and the
single recursive tree renderer shared by `--print` and `--info` (SRS-519..SRS-545).
The module never imports `usereq.cli`; callers pass the resolved configuration file path
of the addressed storage scope and translate `ConfigError` into the CLI error channel.
Storage scopes (SRS-774): global-scoped keys (`providers`, `auto-install`) persist in
`~/.config/cli-usereq/config.json`; project-scoped keys (`static-check`, `master`,
`develop`, `work`, `ver_rules`, `build_script`, `pre_release_check`) persist in
`<prj-base>/.usereq.conf`. Removed directory keys (`docs-dir`, `tests-dir`, `src-dir`) are
rejected fail-closed (SRS-788). Missing defaults resolve in memory on read and persist only
on explicit write while preserving unknown third-party keys (SRS-768..SRS-771, SRS-789,
SRS-798, SRS-799).

## Imports
```
from __future__ import annotations
import copy
import json
import os
import re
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

- var `BRANCH = "├── "` (L63)
- var `LAST = "└── "` (L66)
- @brief Structural marker for a configuration node with a later sibling (SRS-524).
- var `INDENT = "    "` (L69)
- @brief Structural marker for the final configuration sibling at its depth (SRS-524).
- var `CONTINUE = "│   "` (L72)
- @brief Exact four-ASCII-space ancestor prefix segment (SRS-524).
- var `PROJECT_BASE_ARG = " --prj-base <path>"` (L78)
- @brief Sentinel marking an absent optional configuration value (SRS-527).
### class `class ConfigError(Exception)` : Exception (L82-97)
- @brief Argument suffix appended to published write examples of project-scoped parameters (SRS-779).
- @brief Expected configuration CLI failure with an English diagnostic.
- @details Carries the diagnostic text and the process exit code consumed by the CLI dispatcher so configuration failures never leak stack traces (SRS-532).
- fn `def __init__(self, message: str, code: int = 1) -> None` `priv` (L89-97)
  - @brief Expected configuration CLI failure with an English diagnostic.
  - @brief Initialize one configuration failure payload.
  - @details Carries the diagnostic text and the process exit code consumed by the CLI
dispatcher so configuration failures never leak stack traces (SRS-532).
  - @param message {str} English diagnostic text written to stderr.
  - @param code {int} Process exit code bound to the failure category.

### class `class RenderNode` `@dataclass` (L101-114)
- @brief One real configuration node of the rendered tree.
- @details Holds the canonical token, canonical path, node kind, the finalized heading line, attached detail blocks, and real child nodes. Tree topology derives exclusively from `children`; details never create structural depth (SRS-524, SRS-525).

### class `class Target` `@dataclass` (L118-130)
- @brief Resolved configuration path describing the operation target.
- @details `op` is one of `node`, `array_item`, `append`, `insert`, `dict_field`, or `map_key`. `container` is the mutable parent list/dictionary, `key` the list index or dictionary key, and `spec` the schema node governing the target value (SRS-533, SRS-534).

### fn `def default_config(keys: Sequence[str] = CONFIG_KEYS) -> dict[str, Any]` (L133-150)
- @brief Build the default configuration of the requested canonical keys from the schema.
- @details Defaults are deep-copied so callers never mutate the shared schema objects (SRS-521, SRS-529). A key subset selects one storage scope: `GLOBAL_CONFIG_KEYS` for `~/.config/cli-usereq/config.json` and `PROJECT_CONFIG_KEYS` for `<prj-base>/.usereq.conf` (SRS-774). Complexity: O(K) over K requested keys.
- @param keys {Sequence[str]} Canonical top-level keys to materialize; defaults to every key.
- @return {dict[str, Any]} Configuration payload holding the default of each requested key.

### fn `def read_raw_payload(config_path: Path) -> dict[str, Any]` (L153-187)
- @brief Read the raw configuration JSON payload without applying defaults.
- @details Only the raw stored payload is returned; unknown keys are preserved here and dropped by the canonical writer (SRS-528, SRS-530).
- @param config_path {Path} Absolute global configuration file path.
- @return {dict[str, Any]} Parsed JSON object; empty dictionary when the file is absent.
- @throws {ConfigError} Raised when the file is unreadable, not JSON, or not a JSON object.

### fn `def _type_name(value: Any) -> str` `priv` (L190-206)
- @brief Return a stable English type name for one JSON value.
- @param value {Any} Parsed JSON value.
- @return {str} JSON type name used inside diagnostics.

### fn `def validate_node(node: SchemaNode, value: Any, path: str) -> None` (L209-327)
- @brief Validate one value against its schema node, including nested values.
- @details Covers primitives, enums, arrays, map keys, fixed-field dictionaries, required fields, the Command `cmd` cross-field constraint, and the `scan-by-dir` capability cross-field constraint (SRS-530, SRS-536, SRS-586).
- @param node {SchemaNode} Schema node governing the value.
- @param value {Any} Parsed JSON value to validate.
- @param path {str} Canonical path used inside diagnostics.
- @return {None} Function return value.
- @throws {ConfigError} Raised with an English diagnostic on any schema violation.

### fn `def _normalize_static_check_map(raw_map: Mapping[str, Any],) -> dict[str, dict[str, Any]]` `priv` (L330-360)
- @brief Merge validated per-language static-check overrides over packaged defaults.
- @details Starts from `default_static_check_map()` (all 20 packaged defaults) and overlays each stored language entry: omitted `"checkers"` inherits the language's packaged default list and omitted `"enabled"` derives `"enable"` when non-empty else `"disable"` (SRS-424, SRS-781, SRS-791). Complexity: O(L + E) over languages and checker entries. Side effects: none.
- @param raw_map {Mapping[str, Any]} Validated raw `"static-check"` object from storage.
- @return {dict[str, dict[str, Any]]} Effective merged per-language static-check map.
- @satisfies SRS-424, SRS-781, SRS-791

### fn `def _normalize_effective_values(config: dict[str, Any]) -> dict[str, Any]` `priv` (L363-378)
- @brief Complete partial static-check language objects and strip release script values in place.
- @details Normalizes `static-check` language objects per SRS-791 and strips surrounding whitespace from `build_script` and `pre_release_check` per SRS-840. Complexity: O(L + E). Side effects: mutates `config`.
- @param config {dict[str, Any]} Validated configuration dictionary.
- @return {dict[str, Any]} The normalized configuration dictionary.
- @satisfies SRS-791, SRS-840

### fn `def normalize_config(payload: dict[str, Any], keys: Sequence[str] = CONFIG_KEYS) -> dict[str, Any]` (L381-414)
- @brief Merge a raw payload over the schema defaults and validate stored values.
- @details Rejects removed project directory keys (`docs-dir`, `tests-dir`, `src-dir`) when targeting `PROJECT_CONFIG_KEYS` (SRS-788). Keys outside `keys` are outside the addressed storage scope and are ignored here (SRS-288, SRS-530, SRS-769). `static-check` merges stored per-language overrides over `default_static_check_map()` (SRS-424, SRS-781, SRS-791). Complexity: O(K + L + E). Side effects: none.
- @param payload {dict[str, Any]} Raw stored JSON payload.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope; every other key of `payload` is ignored.
- @return {dict[str, Any]} Effective configuration holding every requested key.
- @throws {ConfigError} Raised when a stored canonical value violates the schema or removed project directory keys are present.
- @satisfies SRS-288, SRS-424, SRS-530, SRS-769, SRS-781, SRS-788, SRS-791

### fn `def _has_missing_defaults(raw: Mapping[str, Any], keys: Sequence[str]) -> bool` `priv` (L417-448)
- @brief Detect whether a raw stored configuration payload omits any hardcoded default.
- @details Checks top-level canonical keys in `keys` and, when `"static-check"` belongs to `keys`, verifies that every canonical language in `STATIC_CHECK_LANGUAGES` is present as a mapping declaring both `"enabled"` and `"checkers"` (SRS-771, SRS-791, SRS-798, SRS-799). Complexity: O(K + L) over K keys and L canonical languages. Side effects: none.
- @param raw {Mapping[str, Any]} Raw stored JSON object loaded from disk (empty when absent).
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {bool} True when at least one canonical key or `static-check` language/field is absent; False when every parameter is already persisted.
- @satisfies SRS-771, SRS-791, SRS-798, SRS-799

### fn `def _build_complete_payload(raw: Mapping[str, Any], keys: Sequence[str], *, preserve_unknown: bool = False,) -> dict[str, Any]` `priv` (L451-496)
- @brief Materialize a complete scope payload filling only absent canonical defaults.
- @details Preserves every pre-existing canonical value in `raw`, fills missing top-level keys from schema defaults, and merges `"static-check"` over `default_static_check_map()` so all canonical languages declare `"enabled"` and `"checkers"` (SRS-424, SRS-770, SRS-771, SRS-791, SRS-798). When `preserve_unknown` is True, retains unknown third-party keys outside `CONFIG_KEYS` while always rejecting removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788, SRS-789). Complexity: O(K + L + E). Side effects: none.
- @param raw {Mapping[str, Any]} Stored or merged input mapping.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param preserve_unknown {bool} True to keep third-party keys outside `CONFIG_KEYS`.
- @return {dict[str, Any]} Complete payload ready for atomic persistence.
- @throws {ConfigError} Raised if removed project directory keys appear in `raw`.
- @satisfies SRS-424, SRS-770, SRS-771, SRS-788, SRS-789, SRS-791, SRS-798

### fn `def sync_missing_defaults(config_path: Path, keys: Sequence[str] = CONFIG_KEYS, *, preserve_unknown: bool = False,) -> dict[str, Any]` (L499-533)
- @brief Read, validate, and explicitly persist missing hardcoded defaults into one configuration file.
- @details Invoked ONLY by explicit persistence commands (such as `--write-config`). Reads raw JSON from `config_path` (empty dict when absent), validates every stored canonical parameter of `keys` via `normalize_config` before any write so malformed or schema-invalid files are never mutated (SRS-530, SRS-799), skips disk writes when the file exists and every canonical key and `static-check` language field is already present, and otherwise atomically persists missing defaults while preserving pre-existing stored values and optional unknown keys (SRS-387, SRS-531, SRS-593, SRS-594, SRS-787, SRS-789). Complexity: O(K + L + E) plus optional file write. Side effects: at most one atomic configuration file write when defaults are missing.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
- @return {dict[str, Any]} Validated effective configuration holding every key in `keys`.
- @throws {ConfigError} Raised when the file is unreadable, invalid JSON, schema-invalid, or cannot be written; no mutation occurs on validation failure.
- @satisfies SRS-387, SRS-530, SRS-531, SRS-593, SRS-594, SRS-595, SRS-596, SRS-787, SRS-789, SRS-799

### fn `def load_effective_config(config_path: Path, keys: Sequence[str] = CONFIG_KEYS, *, persist_missing: bool = False, preserve_unknown: bool | None = None,) -> dict[str, Any]` (L536-568)
- @brief Load and validate the effective configuration strictly in memory by default.
- @details Resolves absent keys and absent files strictly in memory without creating or rewriting `config_path` when `persist_missing` is False (default, SRS-771, SRS-798, SRS-799). Invalid JSON or non-object root payloads raise `ConfigError` without mutating disk (SRS-530, SRS-799). Only explicit callers passing `persist_missing=True` delegate to `sync_missing_defaults`. Complexity: O(K + L + E). Side effects: none by default; at most one atomic write when `persist_missing` is explicitly True.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param persist_missing {bool} When True, explicitly persist missing defaults back to `config_path` (default False for read-only resolution).
- @param preserve_unknown {Optional[bool]} Whether to keep non-canonical keys; defaults to True for `PROJECT_CONFIG_KEYS` and False otherwise.
- @return {dict[str, Any]} Effective configuration with defaults applied in memory.
- @throws {ConfigError} Raised when the file is unreadable, schema-invalid, or unwritable.
- @satisfies SRS-530, SRS-771, SRS-798, SRS-799

### fn `def load_merged_effective_config(global_path: Path, project_path: Path | None = None, *, sync_global: bool = False, sync_project: bool = False,) -> dict[str, Any]` (L571-617)
- @brief Load the effective configuration merged over both storage scopes in memory.
- @details Resolution order: schema defaults of every canonical key, then global-scoped keys of `global_path`, then project-scoped keys of `project_path` when supplied; project-scoped keys keep in-memory defaults when `project_path` is None (SRS-771, SRS-773, SRS-775). Global-scoped keys are never read from `project_path` and project-scoped keys are never read from `global_path` (SRS-388, SRS-776). Missing hardcoded defaults are resolved strictly in memory by default without creating or rewriting either file (SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: none by default.
- @param global_path {Path} Absolute user-global configuration file path.
- @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None when no `--prj-base` was supplied.
- @param sync_global {bool} When True, explicitly persist missing global defaults into `global_path` (default False).
- @param sync_project {bool} When True and `project_path` is not None, explicitly persist missing project defaults into `project_path` (default False).
- @return {dict[str, Any]} Effective configuration holding every canonical key.
- @throws {ConfigError} Raised when either file is unreadable, schema-invalid, or unwritable.
- @satisfies SRS-388, SRS-771, SRS-773, SRS-775, SRS-776, SRS-798, SRS-799

### fn `def write_config(config_path: Path, config: dict[str, Any], keys: Sequence[str] = CONFIG_KEYS, *, preserve_unknown: bool = False,) -> None` (L620-687)
- @brief Atomically persist the configuration payload of one storage scope.
- @details Creates missing parent directories, writes a same-directory temporary file formatted with two-space indentation and a trailing newline (`\n`, SRS-787), flushes and fsyncs it, preserves the existing file mode, atomically replaces the target, and fsyncs the parent directory (SRS-387, SRS-529, SRS-531). Canonical keys are filtered to `keys` so cross-scope canonical keys are never leaked (SRS-288, SRS-769); when `preserve_unknown` is True, non-canonical unknown keys outside `CONFIG_KEYS` are appended after canonical keys (SRS-789). Complexity: O(n) in serialized payload size. Side effects: filesystem directory creation and atomic file replacement.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param config {dict[str, Any]} Fully validated effective configuration.
- @param keys {Sequence[str]} Canonical keys owned by that storage scope.
- @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
- @return {None} Function return value.
- @throws {ConfigError} Raised when the write fails; the original file is preserved.
- @satisfies SRS-288, SRS-387, SRS-529, SRS-531, SRS-769, SRS-787, SRS-789

### fn `def ensure_config_file(config_path: Path, keys: Sequence[str] = CONFIG_KEYS) -> None` (L690-711)
- @brief Bootstrap an absent configuration file from the schema defaults of `keys`.
- @details Missing parent directories are created and the file is initialized from the canonical schema defaults of `keys`; an existing file is never overwritten (SRS-529). Complexity: O(K + L + E) on creation, O(1) when already present. Side effects: creates file and parent directories when absent.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param keys {Sequence[str]} Canonical keys materialized by the bootstrap write.
- @return {None} Function return value.
- @throws {ConfigError} Raised when the path is a directory or the bootstrap write fails.
- @satisfies SRS-387, SRS-529, SRS-531, SRS-787

### fn `def write_project_config(config_path: Path, payload: Mapping[str, Any]) -> bool` (L714-753)
- @brief Persist the complete project-local configuration payload with all canonical defaults.
- @details Rejects removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788). Merges `payload` over any existing stored keys in `config_path`, materializes every missing canonical key in `PROJECT_CONFIG_KEYS` and every missing canonical language in `static-check` from packaged defaults (SRS-768, SRS-770, SRS-798), preserves pre-existing values and unknown third-party keys outside `CONFIG_KEYS` (SRS-288, SRS-789), and never omits default-equal values or deletes the file. Skips redundant disk rewrites when the existing file already holds the identical complete payload; otherwise persists atomically with trailing `\n` (SRS-531, SRS-787). `--prj-base` and `--git-base` are never persisted (SRS-394). Complexity: O(K + L + E). Side effects: at most one atomic file write.
- @param config_path {Path} Absolute `<prj-base>/.usereq.conf` path.
- @param payload {Mapping[str, Any]} Resulting project-scoped payload.
- @return {bool} True when the file was written; False when already identical on disk.
- @throws {ConfigError} Raised when removed keys are present, the existing file is unreadable, or the atomic write fails; the original file is preserved on write failure.
- @satisfies SRS-288, SRS-387, SRS-394, SRS-531, SRS-768, SRS-769, SRS-770, SRS-787, SRS-788, SRS-789, SRS-798

### fn `def scope_argument_suffix(path: str) -> str` (L756-769)
- @brief Resolve the mandatory `--prj-base` suffix of one published write example path.
- @details The second path token names the top-level parameter; its storage scope decides the suffix (SRS-772, SRS-779). Root-section paths carry no suffix because their scope depends on `--prj-base` presence (SRS-777). Complexity: O(K). No side effects.
- @param path {str} Canonical colon-separated configuration path.
- @return {str} ` --prj-base <path>` when the addressed top-level parameter is project-scoped; empty text otherwise.

### fn `def _parse_index(token: str, path: str) -> int` `priv` (L772-785)
- @brief Parse one non-negative decimal array index token.
- @param token {str} Raw path token.
- @param path {str} Canonical path used inside diagnostics.
- @return {int} Parsed zero-based index.
- @throws {ConfigError} Raised for negative, signed, or non-decimal tokens.

### fn `def _out_of_range(owner_path: str, index: int, length: int) -> ConfigError` `priv` (L788-800)
- @brief Build the out-of-range diagnostic for an array access.
- @param owner_path {str} Canonical path of the owning array parameter.
- @param index {int} Rejected index.
- @param length {int} Current array length.
- @return {ConfigError} English diagnostic describing the valid range and append option.

### fn `def _child_of_section(spec: SchemaNode, token: str, path: str) -> SchemaNode` `priv` (L803-820)
- @brief Resolve one section/dictionary field token or raise an unknown/removed-token error.
- @param spec {SchemaNode} Section or dictionary node holding candidate fields.
- @param token {str} Exact canonical field token.
- @param path {str} Canonical path used inside diagnostics.
- @return {SchemaNode} Matching field node.
- @throws {ConfigError} Raised when the token is removed (`docs-dir`, `tests-dir`, `src-dir`) or not a canonical schema token.

### fn `def resolve_target(config: dict[str, Any], path: str) -> Target` (L823-951)
- @brief Resolve a canonical colon-separated path against the configuration schema.
- @details Paths are resolved token by token against the schema, never against displayed strings; `append`, `+`, and `insert:<Idx>` are recognized only inside array paths (SRS-520, SRS-533, SRS-534).
- @param config {dict[str, Any]} Effective configuration used as the resolution root.
- @param path {str} Canonical colon-separated configuration path.
- @return {Target} Resolved operation target.
- @throws {ConfigError} Raised for empty tokens, unknown tokens, invalid indices, out-of-range indices, and missing dynamic map keys.

### fn `def parse_cli_value(spec: SchemaNode, text: str, path: str, reject_collections: bool = False) -> Any` (L954-1000)
- @brief Parse one CLI value into the schema type of the target node.
- @details Plain strings are taken verbatim; booleans, arrays, maps, dictionaries, and sections require JSON text so numbers and booleans stay typed (SRS-530, SRS-535).
- @param spec {SchemaNode} Schema node governing the target value.
- @param text {str} Raw CLI value text.
- @param path {str} Canonical path used inside diagnostics.
- @param reject_collections {bool} True for single-item array writes; rejects JSON arrays and objects supplied where exactly one item is required.
- @return {Any} Parsed and validated typed value.
- @throws {ConfigError} Raised for malformed JSON, invalid types, or schema violations.

### fn `def get_value(config: dict[str, Any], path: str) -> Any` (L1003-1022)
- @brief Read the effective value addressed by one canonical path.
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @return {Any} JSON-serializable value addressed by the path.
- @throws {ConfigError} Raised for invalid paths, absent values, and write-only operations.

### fn `def apply_set(config: dict[str, Any], path: str, text: str) -> dict[str, Any]` (L1025-1067)
- @brief Apply one `--set` operation to a copy of the effective configuration.
- @details Supports primitives, whole branches, whole arrays/maps, single array items, append and insert operations, dictionary fields, and dynamic map keys (SRS-530, SRS-533, SRS-534, SRS-535).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @param text {str} Raw CLI value text.
- @return {dict[str, Any]} New validated configuration payload.
- @throws {ConfigError} Raised before mutation when the path or value is invalid.

### fn `def apply_unset(config: dict[str, Any], path: str) -> dict[str, Any]` (L1070-1112)
- @brief Apply one `--unset` operation to a copy of the effective configuration.
- @details Restores declared schema defaults, deletes optional fields and map keys (restoring packaged per-language defaults for `static-check` language keys), and removes array elements while keeping indices contiguous (SRS-530, SRS-533, SRS-536, SRS-770).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @return {dict[str, Any]} New validated configuration payload.
- @throws {ConfigError} Raised for write-only operations, absent keys, and required fields.

### fn `def _display_width(text: str) -> int` `priv` (L1115-1126)
- @brief Measure the terminal display width of one table cell.
- @param text {str} Sanitized cell text.
- @return {int} Display column count honoring wide and combining characters.

### fn `def _sanitize_cell(text: str) -> str` `priv` (L1129-1147)
- @brief Escape control characters so one cell stays on one physical line.
- @param text {str} Raw cell payload.
- @return {str} Printable single-line cell text.

### fn `def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]` (L1150-1181)
- @brief Render one rectangular Unicode box-drawing table.
- @details Column widths derive from the maximum display width of the header and every formatted cell; all borders share the same column boundaries (SRS-539). Borders use the rounded-corner and double-line header separator style (SRS-636, SRS-637).
- @param headers {Sequence[str]} Column header labels.
- @param rows {Sequence[Sequence[str]]} Cell values matching the header count.
- @return {list[str]} Physical table lines without structural tree prefixes.

### fn `def line(cells: Sequence[str]) -> str` (L1170-1176)
- @brief Render one rectangular Unicode box-drawing table.
- @brief Build one padded table content line.
- @details Column widths derive from the maximum display width of the header and every
formatted cell; all borders share the same column boundaries (SRS-539). Borders use
the rounded-corner and double-line header separator style (SRS-636, SRS-637).
- @param headers {Sequence[str]} Column header labels.
- @param rows {Sequence[Sequence[str]]} Cell values matching the header count.
- @return {list[str]} Physical table lines without structural tree prefixes.

### fn `def render_tree(root: RenderNode) -> list[str]` (L1184-1197)
- @brief Render one configuration tree with the mandatory prefix algorithm.
- @details The display root has no structural marker and attached root details use a four-space indent; every real child is emitted by `_emit_node` (SRS-524, SRS-525).
- @param root {RenderNode} Display root of the requested tree.
- @return {list[str]} Complete physical output lines.

### fn `def _emit_node(node: RenderNode, ancestor_has_next: list[bool], is_last: bool, lines: list[str],) -> None` `priv` (L1200-1229)
- @brief Emit one real configuration node and its attached details recursively.
- @details Heading prefix and detail prefix derive only from real sibling topology; details never receive a structural marker or additional depth (SRS-524, SRS-525).
- @param node {RenderNode} Node to emit.
- @param ancestor_has_next {list[bool]} Per-ancestor later-sibling flags.
- @param is_last {bool} True when the node is the final sibling at its depth.
- @param lines {list[str]} Accumulated output lines.
- @return {None} Function return value.

### fn `def render_text(root: RenderNode) -> str` (L1232-1238)
- @brief Render one configuration tree as newline-terminated text.
- @param root {RenderNode} Display root of the requested tree.
- @return {str} Complete output text without a trailing newline.

### fn `def _json_value(value: Any) -> str` `priv` (L1241-1247)
- @brief Encode one value as JSON text for display.
- @param value {Any} JSON-serializable value.
- @return {str} JSON-encoded text with non-ASCII characters preserved.

### fn `def _shell(value: str) -> str` `priv` (L1250-1256)
- @brief Shell-quote one literal value for a copyable command example.
- @param value {str} Literal value.
- @return {str} POSIX shell-quoted value.

### fn `def _example_item(node: SchemaNode) -> str` `priv` (L1259-1272)
- @brief Choose a schema-valid example value for one collection item.
- @param node {SchemaNode} Item schema node.
- @return {str} Example value text.

### fn `def _example_key(map_node: SchemaNode) -> str` `priv` (L1275-1283)
- @brief Choose a schema-valid example key for one dynamic map.
- @param map_node {SchemaNode} Map schema node.
- @return {str} Example key text.

### fn `def _print_marker(spec: SchemaNode, value: Any) -> str` `priv` (L1296-1307)
- @brief Schema-valid alternative example values for string parameters (SRS-541, SRS-838).
- @brief Build the default/custom status marker of one primitive parameter.
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @return {str} Empty text for nodes without defaults, otherwise the status marker.

### fn `def _collection_summary(spec: SchemaNode, value: Any, path: str) -> str` `priv` (L1310-1343)
- @brief Build the `--print` value summary of one collection parameter.
- @details Empty collections emit a complete-path action hint instead of an empty table (SRS-537, SRS-539).
- @param spec {SchemaNode} Collection schema node.
- @param value {Any} Current collection value.
- @param path {str} Canonical parameter path.
- @return {str} Collection summary text.

### fn `def _example_map_value(item: SchemaNode) -> str` `priv` (L1346-1358)
- @brief Build one schema-valid example JSON text for a map value.
- @param item {SchemaNode} Map value schema node.
- @return {str} JSON text accepted by the map value schema.

### fn `def _value_cell(spec: SchemaNode, value: Any) -> str` `priv` (L1361-1373)
- @brief Render one table cell value for a configuration value.
- @param spec {SchemaNode} Schema node of the value.
- @param value {Any} JSON-serializable value.
- @return {str} Single-line cell text.

### fn `def _print_parameter_details(spec: SchemaNode, value: Any, path: str) -> list[list[str]]` `priv` (L1376-1418)
- @brief Build the attached `--print` details of one parameter node.
- @details Non-empty collections attach measured rectangular tables; scalars attach no details (SRS-537, SRS-539).
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @param path {str} Canonical parameter path.
- @return {list[list[str]]} Attached detail blocks rendered with the owner prefix.

### fn `def _dictionary_fields(spec: SchemaNode) -> tuple[SchemaNode, ...]` `priv` (L1421-1431)
- @brief Resolve the fixed field set documented by an `Item Schema` table.
- @param spec {SchemaNode} Array or dictionary schema node.
- @return {tuple[SchemaNode, ...]} Fixed fields, or an empty tuple for primitives.

### fn `def _item_schema_table(fields: Sequence[SchemaNode]) -> list[str]` `priv` (L1434-1461)
- @brief Render the `Item Schema` table of one fixed-field dictionary.
- @param fields {Sequence[SchemaNode]} Fixed field schema nodes.
- @return {list[str]} Table lines.

### fn `def _array_examples(spec: SchemaNode, path: str) -> list[list[str]]` `priv` (L1464-1504)
- @brief Build the attached `--info` command examples of one array parameter.
- @details Single-item operations receive exactly one JSON item; the whole-array overwrite receives a JSON array (SRS-535, SRS-541). Every command addressing a project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
- @param spec {SchemaNode} Array schema node.
- @param path {str} Canonical array path.
- @return {list[list[str]]} Detail blocks with complete copyable commands.

### fn `def _info_parameter_details(spec: SchemaNode, path: str) -> list[list[str]]` `priv` (L1507-1590)
- @brief Build the attached `--info` details of one parameter node.
- @details Required dictionary fields without defaults never advertise a reset command (SRS-536, SRS-538, SRS-541). Every published `--set` or `--unset` command addressing a project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
- @param spec {SchemaNode} Parameter schema node.
- @param path {str} Canonical parameter path.
- @return {list[list[str]]} Attached detail blocks with defaults, commands, and tables.

### fn `def _print_parameter_heading(spec: SchemaNode, value: Any, token: str, path: str) -> str` `priv` (L1593-1607)
- @brief Build the `--print` heading of one parameter node.
- @param spec {SchemaNode} Parameter schema node.
- @param value {Any} Current typed value.
- @param token {str} Exact canonical node token.
- @param path {str} Canonical node path.
- @return {str} Heading text without structural prefix.

### fn `def _info_parameter_heading(spec: SchemaNode, token: str) -> str` `priv` (L1610-1620)
- @brief Build the `--info` heading of one parameter node.
- @param spec {SchemaNode} Parameter schema node.
- @param token {str} Exact canonical node token.
- @return {str} `Token - [Type: constraints] Description` heading text.

### fn `def _build_node(spec: SchemaNode, value: Any, token: str, path: str, info: bool,) -> RenderNode` `priv` (L1623-1672)
- @brief Build one real configuration node for the requested display mode.
- @details Only sections expose real child nodes; metadata and tables stay attached details (SRS-522, SRS-525, SRS-540).
- @param spec {SchemaNode} Schema node of the configuration value.
- @param value {Any} Current effective value.
- @param token {str} Exact canonical node token.
- @param path {str} Canonical node path.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Renderable node with attached details and real children.

### fn `def _section_heading(path: str, info: bool) -> str` `priv` (L1675-1685)
- @brief Build the section heading carrying the canonical path badge.
- @param path {str} Canonical section path.
- @param info {bool} True for `--info`; False for `--print`.
- @return {str} `Token - [Path: <full canonical path>]` heading text.

### fn `def build_full_tree(config: dict[str, Any], info: bool) -> RenderNode` (L1688-1706)
- @brief Build the complete configuration tree for `--print` or `--info`.
- @param config {dict[str, Any]} Effective configuration.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Virtual display root holding the `Configuration` section.

### fn `def build_subtree(config: dict[str, Any], path: str, info: bool) -> RenderNode` (L1709-1730)
- @brief Build the requested subtree or parameter display.
- @details No ancestors are invented; the requested node becomes the display root with four-space-indented details and normally rendered real children (SRS-526).
- @param config {dict[str, Any]} Effective configuration.
- @param path {str} Canonical colon-separated configuration path.
- @param info {bool} True for `--info`; False for `--print`.
- @return {RenderNode} Requested node as the unconnected display root.
- @throws {ConfigError} Raised for unknown paths and non-displayable collection elements.

### fn `def persist_config(config_path: Path, config: dict[str, Any], keys: Sequence[str],) -> None` (L1733-1755)
- @brief Persist one mutated effective configuration into its storage scope.
- @details Global scope writes the scope-filtered payload with materialized defaults (SRS-529, SRS-531); project scope writes through `write_project_config` persisting all canonical project keys and all 20 static-check languages plus preserved unknown keys (SRS-768, SRS-770, SRS-789, SRS-798). Complexity: O(K + L + E). Side effects: one atomic configuration file write.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param config {dict[str, Any]} Validated configuration produced by `apply_set` or `apply_unset`.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {None} Function return value.
- @throws {ConfigError} Raised when the atomic write fails; the original file is preserved.
- @satisfies SRS-529, SRS-531, SRS-768, SRS-770, SRS-789, SRS-798

### fn `def handle_get(config_path: Path, path: str, *, config: dict[str, Any] | None = None, keys: Sequence[str] = CONFIG_KEYS, persist_missing: bool = False,) -> str` (L1758-1786)
- @brief Execute one `--get` read and return JSON text without mutating disk.
- @details Uses `config` when preloaded by the scope-merging CLI dispatcher; otherwise loads `config_path` through `load_effective_config` strictly in memory by default (SRS-527, SRS-775, SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: none by default.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param config {Optional[dict[str, Any]]} Preloaded effective configuration, e.g. the SRS-775 merge of both scopes; None loads `config_path`.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param persist_missing {bool} When True, persist missing defaults when `config` is None (default False).
- @return {str} JSON-encoded value text.
- @throws {ConfigError} Raised for invalid paths or schema-invalid stored values.
- @satisfies SRS-527, SRS-775, SRS-798, SRS-799

### fn `def handle_set(config_path: Path, path: str, text: str, *, keys: Sequence[str] = CONFIG_KEYS,) -> None` (L1789-1813)
- @brief Execute one `--set` write with validate-before-write atomicity.
- @details Loads the current effective configuration without disk mutation (`persist_missing=False`), validates the full resulting configuration via `apply_set` so rejected writes never mutate the stored file (SRS-530), and atomically persists the complete scope payload including all missing canonical defaults through `persist_config` (SRS-531, SRS-768, SRS-770, SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param text {str} Raw CLI value text.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {None} Function return value.
- @throws {ConfigError} Raised before mutation when the operation is invalid.
- @satisfies SRS-530, SRS-531, SRS-768, SRS-770, SRS-776, SRS-798

### fn `def handle_unset(config_path: Path, path: str, *, keys: Sequence[str] = CONFIG_KEYS,) -> None` (L1816-1838)
- @brief Execute one `--unset` write with validate-before-write atomicity.
- @details Loads the current effective configuration without disk mutation (`persist_missing=False`), validates the reset/removal via `apply_unset` so rejected operations never mutate the stored file (SRS-530, SRS-536), and atomically persists the complete scope payload including restored schema defaults through `persist_config` (SRS-531, SRS-768, SRS-770, SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {str} Canonical configuration path.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @return {None} Function return value.
- @throws {ConfigError} Raised before mutation when the operation is invalid.
- @satisfies SRS-530, SRS-531, SRS-536, SRS-768, SRS-770, SRS-776, SRS-798

### fn `def handle_write_config(config_path: Path) -> None` (L1841-1860)
- @brief Persist schema defaults for global-scoped parameters missing from the stored payload.
- @details Delegates to `sync_missing_defaults(config_path, GLOBAL_CONFIG_KEYS)` which bootstraps an absent user-global configuration file from global-scoped schema defaults (SRS-529), validates the complete resulting global-scoped configuration before any write (SRS-530), writes the merged payload through the SRS-531 atomic writer only when at least one global-scoped canonical top-level parameter is missing from the stored payload, and never alters the stored value of any parameter already present (SRS-593, SRS-594, SRS-595, SRS-596, SRS-597). Addresses only `~/.config/cli-usereq/config.json` and ignores `--prj-base`; project-scoped keys are never written (SRS-778). Complexity: O(K) over K global-scoped top-level keys. Side effects: at most one atomic configuration write; no write occurs when every global-scoped key is already present.
- @param config_path {Path} Absolute user-global configuration file path.
- @return {None} Function return value.
- @throws {ConfigError} Raised when the file is unreadable, a stored canonical value violates the schema, or the atomic write fails; the stored file is preserved.
- @satisfies SRS-529, SRS-530, SRS-531, SRS-593, SRS-594, SRS-595, SRS-596, SRS-597, SRS-778

### fn `def handle_print_raw(config_path: Path) -> bytes` (L1863-1891)
- @brief Return the unmodified on-disk user-global configuration file bytes strictly read-only.
- @details Never reformats, prepends a heading, or appends explanatory text (SRS-528); never creates or mutates `~/.config/cli-usereq/config.json` (SRS-529, SRS-798); addresses only `~/.config/cli-usereq/config.json` and ignores `--prj-base` (SRS-778). Complexity: O(N) in file size. Side effects: none (read-only).
- @param config_path {Path} Absolute user-global configuration file path.
- @return {bytes} Raw file bytes as stored, or serialized global defaults in memory if absent.
- @throws {ConfigError} Raised when the path is a directory or cannot be read.
- @satisfies SRS-528, SRS-529, SRS-778, SRS-798

### fn `def handle_display(config_path: Path, path: str | None, info: bool, *, config: dict[str, Any] | None = None, keys: Sequence[str] = CONFIG_KEYS, persist_missing: bool = False,) -> str` (L1894-1926)
- @brief Execute one `--print` or `--info` display request strictly read-only by default.
- @details Uses `config` when preloaded by the scope-merging CLI dispatcher; otherwise loads `config_path` through `load_effective_config` strictly in memory by default (SRS-526, SRS-775, SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: none by default.
- @param config_path {Path} Absolute configuration file path of the addressed storage scope.
- @param path {Optional[str]} Requested canonical path; None renders the full tree.
- @param info {bool} True for `--info`; False for `--print`.
- @param config {Optional[dict[str, Any]]} Preloaded effective configuration, e.g. the SRS-775 merge of both scopes; None loads `config_path`.
- @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
- @param persist_missing {bool} When True, persist missing defaults when `config` is None (default False).
- @return {str} Rendered tree text without a trailing newline.
- @throws {ConfigError} Raised for invalid paths or schema-invalid stored values.
- @satisfies SRS-526, SRS-775, SRS-798, SRS-799

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`BRANCH`|var|pub|63||
|`LAST`|var|pub|66||
|`INDENT`|var|pub|69||
|`CONTINUE`|var|pub|72||
|`PROJECT_BASE_ARG`|var|pub|78||
|`ConfigError`|class|pub|82-97|class ConfigError(Exception)|
|`ConfigError.__init__`|fn|priv|89-97|def __init__(self, message: str, code: int = 1) -> None|
|`RenderNode`|class|pub|101-114|class RenderNode|
|`Target`|class|pub|118-130|class Target|
|`default_config`|fn|pub|133-150|def default_config(keys: Sequence[str] = CONFIG_KEYS) -> ...|
|`read_raw_payload`|fn|pub|153-187|def read_raw_payload(config_path: Path) -> dict[str, Any]|
|`_type_name`|fn|priv|190-206|def _type_name(value: Any) -> str|
|`validate_node`|fn|pub|209-327|def validate_node(node: SchemaNode, value: Any, path: str...|
|`_normalize_static_check_map`|fn|priv|330-360|def _normalize_static_check_map(raw_map: Mapping[str, Any...|
|`_normalize_effective_values`|fn|priv|363-378|def _normalize_effective_values(config: dict[str, Any]) -...|
|`normalize_config`|fn|pub|381-414|def normalize_config(payload: dict[str, Any], keys: Seque...|
|`_has_missing_defaults`|fn|priv|417-448|def _has_missing_defaults(raw: Mapping[str, Any], keys: S...|
|`_build_complete_payload`|fn|priv|451-496|def _build_complete_payload(raw: Mapping[str, Any], keys:...|
|`sync_missing_defaults`|fn|pub|499-533|def sync_missing_defaults(config_path: Path, keys: Sequen...|
|`load_effective_config`|fn|pub|536-568|def load_effective_config(config_path: Path, keys: Sequen...|
|`load_merged_effective_config`|fn|pub|571-617|def load_merged_effective_config(global_path: Path, proje...|
|`write_config`|fn|pub|620-687|def write_config(config_path: Path, config: dict[str, Any...|
|`ensure_config_file`|fn|pub|690-711|def ensure_config_file(config_path: Path, keys: Sequence[...|
|`write_project_config`|fn|pub|714-753|def write_project_config(config_path: Path, payload: Mapp...|
|`scope_argument_suffix`|fn|pub|756-769|def scope_argument_suffix(path: str) -> str|
|`_parse_index`|fn|priv|772-785|def _parse_index(token: str, path: str) -> int|
|`_out_of_range`|fn|priv|788-800|def _out_of_range(owner_path: str, index: int, length: in...|
|`_child_of_section`|fn|priv|803-820|def _child_of_section(spec: SchemaNode, token: str, path:...|
|`resolve_target`|fn|pub|823-951|def resolve_target(config: dict[str, Any], path: str) -> ...|
|`parse_cli_value`|fn|pub|954-1000|def parse_cli_value(spec: SchemaNode, text: str, path: st...|
|`get_value`|fn|pub|1003-1022|def get_value(config: dict[str, Any], path: str) -> Any|
|`apply_set`|fn|pub|1025-1067|def apply_set(config: dict[str, Any], path: str, text: st...|
|`apply_unset`|fn|pub|1070-1112|def apply_unset(config: dict[str, Any], path: str) -> dic...|
|`_display_width`|fn|priv|1115-1126|def _display_width(text: str) -> int|
|`_sanitize_cell`|fn|priv|1129-1147|def _sanitize_cell(text: str) -> str|
|`format_table`|fn|pub|1150-1181|def format_table(headers: Sequence[str], rows: Sequence[S...|
|`line`|fn|pub|1170-1176|def line(cells: Sequence[str]) -> str|
|`render_tree`|fn|pub|1184-1197|def render_tree(root: RenderNode) -> list[str]|
|`_emit_node`|fn|priv|1200-1229|def _emit_node(node: RenderNode, ancestor_has_next: list[...|
|`render_text`|fn|pub|1232-1238|def render_text(root: RenderNode) -> str|
|`_json_value`|fn|priv|1241-1247|def _json_value(value: Any) -> str|
|`_shell`|fn|priv|1250-1256|def _shell(value: str) -> str|
|`_example_item`|fn|priv|1259-1272|def _example_item(node: SchemaNode) -> str|
|`_example_key`|fn|priv|1275-1283|def _example_key(map_node: SchemaNode) -> str|
|`_print_marker`|fn|priv|1296-1307|def _print_marker(spec: SchemaNode, value: Any) -> str|
|`_collection_summary`|fn|priv|1310-1343|def _collection_summary(spec: SchemaNode, value: Any, pat...|
|`_example_map_value`|fn|priv|1346-1358|def _example_map_value(item: SchemaNode) -> str|
|`_value_cell`|fn|priv|1361-1373|def _value_cell(spec: SchemaNode, value: Any) -> str|
|`_print_parameter_details`|fn|priv|1376-1418|def _print_parameter_details(spec: SchemaNode, value: Any...|
|`_dictionary_fields`|fn|priv|1421-1431|def _dictionary_fields(spec: SchemaNode) -> tuple[SchemaN...|
|`_item_schema_table`|fn|priv|1434-1461|def _item_schema_table(fields: Sequence[SchemaNode]) -> l...|
|`_array_examples`|fn|priv|1464-1504|def _array_examples(spec: SchemaNode, path: str) -> list[...|
|`_info_parameter_details`|fn|priv|1507-1590|def _info_parameter_details(spec: SchemaNode, path: str) ...|
|`_print_parameter_heading`|fn|priv|1593-1607|def _print_parameter_heading(spec: SchemaNode, value: Any...|
|`_info_parameter_heading`|fn|priv|1610-1620|def _info_parameter_heading(spec: SchemaNode, token: str)...|
|`_build_node`|fn|priv|1623-1672|def _build_node(spec: SchemaNode, value: Any, token: str,...|
|`_section_heading`|fn|priv|1675-1685|def _section_heading(path: str, info: bool) -> str|
|`build_full_tree`|fn|pub|1688-1706|def build_full_tree(config: dict[str, Any], info: bool) -...|
|`build_subtree`|fn|pub|1709-1730|def build_subtree(config: dict[str, Any], path: str, info...|
|`persist_config`|fn|pub|1733-1755|def persist_config(config_path: Path, config: dict[str, A...|
|`handle_get`|fn|pub|1758-1786|def handle_get(config_path: Path, path: str, *, config: d...|
|`handle_set`|fn|pub|1789-1813|def handle_set(config_path: Path, path: str, text: str, *...|
|`handle_unset`|fn|pub|1816-1838|def handle_unset(config_path: Path, path: str, *, keys: S...|
|`handle_write_config`|fn|pub|1841-1860|def handle_write_config(config_path: Path) -> None|
|`handle_print_raw`|fn|pub|1863-1891|def handle_print_raw(config_path: Path) -> bytes|
|`handle_display`|fn|pub|1894-1926|def handle_display(config_path: Path, path: str | None, i...|


---

# config_schema.py | Python | 859L | 43 symbols | 7 imports | 58 comments
> Path: `src/usereq/config_schema.py`
- @brief Canonical configuration schema for the user-global and project-local useReq configuration files.
- @details Single source of truth for the persisted configuration parameter set: section and
parameter tokens, node kinds, defaults, constraints, canonical paths, and storage scope. The
path resolver, typed value parser, tree renderer, and help generator of `usereq.config_cli`
consume this schema, so `--print`, `--info`, `--get`, `--set`, and `--unset` never maintain
duplicated parameter lists (SRS-521, SRS-542, SRS-774). Storage scopes: `providers` and
`auto-install` are global-scoped and persist in `~/.config/cli-usereq/config.json`;
`static-check`, `master`, `develop`, `work`, `ver_rules`, `build_script`, and
`pre_release_check` are project-scoped and persist in `<prj-base>/.usereq.conf`, saving
missing defaults on explicit write while preserving unknown third-party keys
(SRS-288, SRS-769, SRS-770, SRS-789, SRS-798, SRS-838, SRS-839, SRS-840). Project directories are hardcoded to
`DOCS_DIR = "usereq/docs"`, `TESTS_DIR = "tests"`, and `SRC_DIR = "src"`; removed keys
(`docs-dir`, `tests-dir`, `src-dir`) are rejected fail-closed (SRS-359, SRS-361, SRS-362,
SRS-788).
The default `static-check` map is not declared in code:
it is loaded once at application bootstrap from the packaged resource
`static-check-default-config.json` beside this module (SRS-728, SRS-729).

## Imports
```
from __future__ import annotations
import copy
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
```

## Definitions

- var `KIND_SECTION = "section"` (L33)
- var `KIND_STRING = "string"` (L36)
- @brief Schema node kind for a named configuration section (SRS-523).
- var `KIND_BOOLEAN = "boolean"` (L39)
- @brief Schema node kind for a plain text value (SRS-521).
- var `KIND_ARRAY = "array"` (L42)
- @brief Schema node kind for a JSON boolean value (SRS-521).
- var `KIND_MAP = "map"` (L45)
- @brief Schema node kind for an ordered list value (SRS-533, SRS-534).
- var `KIND_DICTIONARY = "dictionary"` (L48)
- @brief Schema node kind for a dynamic string-keyed dictionary value (SRS-521).
- var `SCOPE_GLOBAL = "global"` (L51)
- @brief Schema node kind for a fixed-field dictionary value (SRS-540).
- var `SCOPE_PROJECT = "project"` (L54)
- @brief Storage scope of parameters persisted in `~/.config/cli-usereq/config.json` (SRS-774).
- var `PROJECT_CONFIG_FILENAME = ".usereq.conf"` (L57)
- @brief Storage scope of parameters persisted in `<prj-base>/.usereq.conf` (SRS-774).
- var `DOCS_DIR = "usereq/docs"` (L63)
- @brief Sentinel marking a schema node without a declared default value (SRS-536).
- var `TESTS_DIR = "tests"` (L66)
- @brief Hardcoded project-relative documentation directory (SRS-359).
- var `SRC_DIR = "src"` (L69)
- @brief Hardcoded project-relative unit-test directory (SRS-361).
- var `DEFAULT_AUTO_INSTALL = True` (L75)
- @brief Removed project configuration keys rejected fail-closed in `.usereq.conf` and CLI (SRS-788).
- var `DEFAULT_MASTER_BRANCH = "master"` (L78)
- @brief Default auto-install state when the configuration stores no entry (SRS-420).
- var `DEFAULT_DEVELOP_BRANCH = "develop"` (L81)
- @brief Default primary release branch name persisted in `.usereq.conf` (SRS-839).
- var `DEFAULT_WORK_BRANCH = "work"` (L84)
- @brief Default integration branch name persisted in `.usereq.conf` (SRS-839).
- var `DEFAULT_BUILD_SCRIPT = ""` (L87)
- @brief Default working branch name persisted in `.usereq.conf` (SRS-839).
- var `DEFAULT_PRE_RELEASE_CHECK = ""` (L90)
- @brief Default release build command persisted in `.usereq.conf`; empty skips the step (SRS-839).
### fn `def default_ver_rules() -> list[dict[str, str]]` (L104-112)
- @brief Default GAlias/PI-useReq-interoperable `ver_rules` entries persisted in `.usereq.conf` (SRS-838, SRS-839).
- @brief Build a fresh copy of the default `ver_rules` array.
- @details Deep-copies `DEFAULT_VER_RULES` so callers never mutate module constants. Complexity: O(R) over default rules. Side effects: none.
- @return {list[dict[str, str]]} Fresh list of default `{pattern, regex}` rule objects.
- @satisfies SRS-838, SRS-839

### fn `def find_removed_project_config_keys(payload: Mapping[str, Any]) -> list[str]` (L115-122)
- @brief Return any removed directory keys present in a `.usereq.conf` payload.
- @param payload {Mapping[str, Any]} Parsed JSON object from `<prj-base>/.usereq.conf`.
- @return {list[str]} Ordered list of removed keys found in `payload`.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-788

### fn `def format_removed_project_config_keys_error(keys: Sequence[str], config_path: Path | str | None = None) -> str` (L125-142)
- @brief Build the canonical fail-closed error message for removed `.usereq.conf` directory keys.
- @param keys {Sequence[str]} Removed configuration keys detected.
- @param config_path {Path | str | None} Optional path to the offending `.usereq.conf`.
- @return {str} Explicit English error message naming hardcoded directory paths.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-788

### fn `def format_removed_project_config_key_path_error(token: str, path: str) -> str` (L145-157)
- @brief Build the canonical fail-closed error message for removed directory keys in CLI config paths.
- @param token {str} Removed key token (`docs-dir`, `tests-dir`, or `src-dir`).
- @param path {str} Full canonical CLI path supplied by the user.
- @return {str} Explicit English error message naming hardcoded directory paths.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-788

- var `VALID_PROVIDER_NAMES = (` (L159)
- var `STATIC_CHECK_LANGUAGES = (` (L183)
- @brief Short English meaning rendered by the providers `Allowed Values` table (SRS-538).
- var `STATIC_CHECK_MODULES = ("Command",)` (L212)
- @brief Canonical static-check language keys usable as `static-check` map keys (SRS-249, SRS-540, SRS-852).
- @satisfies SRS-249, SRS-540, SRS-852
### fn `def normalize_relative_dir(value: str) -> str` (L242-259)
- @brief Command `cmd` basenames with a project config-file scan contract (SRS-649, SRS-786).
- @brief Normalize a project-relative directory string into trailing-slash-free POSIX form.
- @details Members resolve omitted `scan-by-config` to `True` and supply contract default
arguments when `config-scan-args`/`config-fallback-args` are omitted.
- @details Trims whitespace, rewrites backslashes to `/`, strips leading `./` segments, collapses consecutive `/`, and strips trailing `/` while preserving root `/` and `.`. Complexity: O(n) in path length. Side effects: none.
- @param value {str} Raw relative directory string.
- @return {str} Normalized trailing-slash-free POSIX relative directory string.
- @satisfies SRS-649, SRS-786
- @satisfies SRS-788

### fn `def normalize_static_check_cmd_basename(cmd: Any) -> str` (L262-277)
- @brief Normalize a static-check Command `cmd` value to its lowercased executable basename.
- @details Rewrites backslashes to `/`, extracts the final path segment, and lowercases it so bare names and explicit paths compare identically. Complexity: O(n) in command length. Side effects: none.
- @param cmd {Any} Candidate Command executable name or path.
- @return {str} Lowercased executable basename, or empty string for non-string/blank input.
- @satisfies SRS-584, SRS-649, SRS-785

### fn `def static_check_dir_scan_default(module: Any, cmd: Any = None) -> bool` (L280-295)
- @brief Resolve the default directory-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` is `cppcheck`, `eslint`, `gosec`, or `ruff`; every other module token and non-string tokens are never capable (SRS-584). Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_DIR_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-584 directory-scan-capable entries, False otherwise.
- @satisfies SRS-584, SRS-585, SRS-784

### fn `def static_check_crate_scan_default(module: Any, cmd: Any = None) -> bool` (L298-312)
- @brief Resolve the default crate-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` is `cargo` or `dotnet`. Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_CRATE_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-785 crate-scan-capable entries, False otherwise.
- @satisfies SRS-784, SRS-785

### fn `def static_check_config_scan_default(module: Any, cmd: Any = None) -> bool` (L315-329)
- @brief Resolve the default config-file-scan mode of one static-check entry.
- @details Capability table: a `Command` entry is capable exactly when the lowercased basename of `cmd` belongs to `STATIC_CHECK_CONFIG_SCAN_COMMANDS` (`tsc`). Complexity: O(n) in `cmd` length. Side effects: none.
- @param module {Any} Raw module token; matched case-insensitively against `Command`.
- @param cmd {Any} Raw Command `cmd` token; normalized to lowercased basename and matched against `STATIC_CHECK_CONFIG_SCAN_COMMANDS`.
- @return {bool} True exactly for SRS-649 config-scan-capable entries, False otherwise.
- @satisfies SRS-649, SRS-784

- var `DEFAULT_STATIC_CHECK_CONFIG_FILENAME = "static-check-default-config.json"` (L331)
### fn `def load_default_static_check_config(config_path: Path | None = None,) -> dict[str, list[dict[str, Any]]]` (L342-427)
- @brief File name of the packaged JSON resource holding the default static-check configuration.
- @brief Load the default static-check configuration from the packaged JSON resource.
- @details Distributed under `src/usereq/resources/` and shipped as package data (SRS-272,
SRS-274). `load_default_static_check_config` resolves the file lexically beside this
module and parses it once at application bootstrap to initialize `DEFAULT_STATIC_CHECK`
(SRS-728, SRS-729).
- @details Resolves `<package-dir>/resources/static-check-default-config.json`, parses the UTF-8 payload with `json.loads`, and enforces the SRS-730 structure contract: a top-level JSON object holding a canonical `"languages"` array equal to the canonical language inventory and a `"checkers"` object whose keys are canonical language names (SRS-249) and whose values are non-empty arrays of checker objects. Invoked exactly once at module import (application bootstrap) to initialize `DEFAULT_STATIC_CHECK` from the `"checkers"` section; retains no cache or module state beyond the returned mapping. Complexity: O(K * E) over K language keys and E total entries. Side effects: none (read-only file access).
- @param config_path {Optional[Path]} Explicit resource-file override used by unit tests to isolate the filesystem; `None` resolves the packaged `resources/static-check-default-config.json` beside this module (bootstrap path).
- @return {dict[str, list[dict[str, Any]]]} Default static-check configuration mapping each canonical language name to its ordered list of `Command` checker objects, deep-copied from the resource payload `"checkers"` section.
- @exception {RuntimeError} English diagnostic when the resource file is missing or unreadable, contains invalid JSON, omits or deviates the `"languages"` array from the canonical language inventory, uses a `"checkers"` key outside `STATIC_CHECK_LANGUAGES`, or maps a language to a value that is not a non-empty array of checker objects (SRS-730).
- @exception {TypeError} English diagnostic when the parsed payload is not a JSON object (SRS-730).
- @satisfies SRS-728, SRS-729
- @satisfies SRS-728, SRS-729, SRS-730

### fn `def default_static_check_map() -> dict[str, dict[str, Any]]` (L441-454)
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

### class `class SchemaNode` `@dataclass(frozen=True)` (L458-490)
- @brief Typed schema node describing one configuration token or collection element.
- @details Nodes form an ordered tree rooted at `CONFIG_SECTION`. A node carries the exact canonical token, the node kind, a concise English description, the textual type label and constraints used by `--info`, the typed default (or `NO_DEFAULT`), enumeration metadata, and the child collection definitions used by validation and rendering (SRS-521, SRS-522, SRS-538). Top-level parameters carry the storage scope selecting their persisted file (SRS-774).
- fn `def has_default(self) -> bool` (L488-490)
  - @brief Return True when the node declares a typed default value (SRS-536).

### fn `def _entry_fields() -> tuple[SchemaNode, ...]` `priv` (L493-595)
- @brief Build the fixed field set of one static-check checker entry (SRS-540).
- @details The three boolean flags declare the SRS-784 scan modes (omitted flags default to `true` for capable commands and `false` otherwise); `config-scan-args` overrides the command contract's default config-file invocation tokens (SRS-650, SRS-786), and `config-fallback-args` overrides the SRS-653/SRS-654 batched per-file fallback tokens. The legacy `config-file`/`config-args`/`file-args` fields are removed and rejected (SRS-782). Complexity: O(1). Side effects: none.
- @return {tuple[SchemaNode, ...]} Ordered `module`, `cmd`, `params`, `scan-by-dir`, `scan-by-crate`, `scan-by-config`, `config-scan-args`, and `config-fallback-args` field nodes.
- @satisfies SRS-540, SRS-584, SRS-585, SRS-649, SRS-782, SRS-784, SRS-785, SRS-786

### fn `def _ver_rule_fields() -> tuple[SchemaNode, ...]` `priv` (L639-667)
- @brief Fixed-schema dictionary describing one static-check language object (SRS-781, SRS-791).
- @brief Build the fixed field set of one `ver_rules` entry (SRS-838, SRS-840).
- @details Enforces `pattern` (required non-empty string) and `regex` (optional for `!` negation patterns; required valid Python regular expression for inclusion patterns). Complexity: O(1). Side effects: none.
- @return {tuple[SchemaNode, ...]} Ordered `pattern` and `regex` field schema nodes.
- @satisfies SRS-838, SRS-840

- var `CONFIG_SECTION = SchemaNode(` (L680)
- @brief Fixed-schema dictionary describing one `ver_rules` entry (SRS-838, SRS-840).
- var `ROOT_LABEL = "Application_Configuration"` (L793)
- @brief Root schema section holding every persisted configuration parameter (SRS-521).
### fn `def schema_parameter(token: str) -> SchemaNode | None` (L810-819)
- @brief Canonical keys persisted in `<prj-base>/.usereq.conf` (SRS-288, SRS-769, SRS-774).
- @brief Resolve one canonical top-level parameter node by its exact token.
- @details Matching is case-sensitive and byte-exact against `CONFIG_SECTION.children`; the returned node carries the `scope` selecting the persisted file (SRS-774). Complexity: O(K) over K canonical parameters. No side effects.
- @param token {str} Exact canonical top-level parameter token.
- @return {Optional[SchemaNode]} Matching top-level parameter node, or None for an unknown token.

### fn `def parameter_scope(token: str) -> str | None` (L822-832)
- @brief Resolve the storage scope of one canonical top-level parameter token.
- @details Scope selects the persisted file: global-scoped tokens persist in `~/.config/cli-usereq/config.json` and project-scoped tokens in `<prj-base>/.usereq.conf` (SRS-774, SRS-776). Complexity: O(K). No side effects.
- @param token {str} Exact canonical top-level parameter token.
- @return {Optional[str]} `SCOPE_GLOBAL` or `SCOPE_PROJECT`; None for an unknown token.

### fn `def find_field(node: SchemaNode, token: str) -> SchemaNode | None` (L836-848)
- @brief Look up one ordered child field of a section or dictionary node.
- @details Matching is case-sensitive and byte-exact so path resolution never depends on displayed labels or decorative text (SRS-520, SRS-522).
- @param node {SchemaNode} Section or dictionary node providing the candidate fields.
- @param token {str} Exact canonical field token to resolve.
- @return {Optional[SchemaNode]} Matching field node, or None when the token is unknown.

### fn `def canonical_path(tokens: tuple[str, ...]) -> str` (L851-859)
- @brief Join canonical path tokens with the colon separator.
- @details Empty tokens are rejected by the resolver, so joining never produces an ambiguous empty path segment (SRS-520).
- @param tokens {tuple[str, ...]} Ordered canonical path tokens without the virtual root.
- @return {str} Canonical colon-separated configuration path.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`KIND_SECTION`|var|pub|33||
|`KIND_STRING`|var|pub|36||
|`KIND_BOOLEAN`|var|pub|39||
|`KIND_ARRAY`|var|pub|42||
|`KIND_MAP`|var|pub|45||
|`KIND_DICTIONARY`|var|pub|48||
|`SCOPE_GLOBAL`|var|pub|51||
|`SCOPE_PROJECT`|var|pub|54||
|`PROJECT_CONFIG_FILENAME`|var|pub|57||
|`DOCS_DIR`|var|pub|63||
|`TESTS_DIR`|var|pub|66||
|`SRC_DIR`|var|pub|69||
|`DEFAULT_AUTO_INSTALL`|var|pub|75||
|`DEFAULT_MASTER_BRANCH`|var|pub|78||
|`DEFAULT_DEVELOP_BRANCH`|var|pub|81||
|`DEFAULT_WORK_BRANCH`|var|pub|84||
|`DEFAULT_BUILD_SCRIPT`|var|pub|87||
|`DEFAULT_PRE_RELEASE_CHECK`|var|pub|90||
|`default_ver_rules`|fn|pub|104-112|def default_ver_rules() -> list[dict[str, str]]|
|`find_removed_project_config_keys`|fn|pub|115-122|def find_removed_project_config_keys(payload: Mapping[str...|
|`format_removed_project_config_keys_error`|fn|pub|125-142|def format_removed_project_config_keys_error(keys: Sequen...|
|`format_removed_project_config_key_path_error`|fn|pub|145-157|def format_removed_project_config_key_path_error(token: s...|
|`VALID_PROVIDER_NAMES`|var|pub|159||
|`STATIC_CHECK_LANGUAGES`|var|pub|183||
|`STATIC_CHECK_MODULES`|var|pub|212||
|`normalize_relative_dir`|fn|pub|242-259|def normalize_relative_dir(value: str) -> str|
|`normalize_static_check_cmd_basename`|fn|pub|262-277|def normalize_static_check_cmd_basename(cmd: Any) -> str|
|`static_check_dir_scan_default`|fn|pub|280-295|def static_check_dir_scan_default(module: Any, cmd: Any =...|
|`static_check_crate_scan_default`|fn|pub|298-312|def static_check_crate_scan_default(module: Any, cmd: Any...|
|`static_check_config_scan_default`|fn|pub|315-329|def static_check_config_scan_default(module: Any, cmd: An...|
|`DEFAULT_STATIC_CHECK_CONFIG_FILENAME`|var|pub|331||
|`load_default_static_check_config`|fn|pub|342-427|def load_default_static_check_config(config_path: Path | ...|
|`default_static_check_map`|fn|pub|441-454|def default_static_check_map() -> dict[str, dict[str, Any]]|
|`SchemaNode`|class|pub|458-490|class SchemaNode|
|`SchemaNode.has_default`|fn|pub|488-490|def has_default(self) -> bool|
|`_entry_fields`|fn|priv|493-595|def _entry_fields() -> tuple[SchemaNode, ...]|
|`_ver_rule_fields`|fn|priv|639-667|def _ver_rule_fields() -> tuple[SchemaNode, ...]|
|`CONFIG_SECTION`|var|pub|680||
|`ROOT_LABEL`|var|pub|793||
|`schema_parameter`|fn|pub|810-819|def schema_parameter(token: str) -> SchemaNode | None|
|`parameter_scope`|fn|pub|822-832|def parameter_scope(token: str) -> str | None|
|`find_field`|fn|pub|836-848|def find_field(node: SchemaNode, token: str) -> SchemaNod...|
|`canonical_path`|fn|pub|851-859|def canonical_path(tokens: tuple[str, ...]) -> str|


---

# doxygen_parser.py | Python | 203L | 6 symbols | 1 imports | 22 comments
> Path: `src/usereq/doxygen_parser.py`
- @brief Doxygen comment parser for extracting structured documentation fields.
- @brief ,
- @details Parses Doxygen-formatted documentation comments and extracts recognized tags (
- @param ,
- @return , etc.) into structured dictionaries for downstream LLM-optimized markdown rendering.

## Imports
```
import re
```

## Definitions

- var `DOXYGEN_TAGS = [` (L13)
- var `DOXYGEN_TAG_PATTERN = re.compile(` (L42)
- @brief Regex alternation for non-param tags ordered by descending length.
### fn `def parse_doxygen_comment(comment_text: str) -> dict[str, list[str]]` (L52-104)
- @brief Compiled regex matching any Doxygen-style tag at the start of a line to bound unrecognized metadata.
- @brief Extract Doxygen fields from a documentation comment block.
- @details Parses both @tag and \\tag syntax on strict word boundaries. Each recognized tag's content extends until the next recognized tag, any line-leading unrecognized Doxygen tag (e.g. @author, @version, @file), or end of comment. Multiple occurrences of the same tag accumulate in the returned list. Whitespace is normalized.
- @param comment_text Raw comment string potentially containing Doxygen tags.
- @return Dictionary mapping normalized tag names to lists of extracted content strings.
- @note Returns empty dict if no Doxygen tags are found.
- @see DOXYGEN_TAGS for recognized tag list.

### fn `def _strip_comment_delimiters(text: str) -> str` `priv` (L107-157)
- @brief Remove common comment delimiters from text block.
- @details Strips leading/trailing /**, */, //, #, --, --!, --!<, --<, triple quotes (including inline opening/closing delimiters), and intermediate * column markers. Preserves content while removing comment syntax artifacts.
- @param text Raw comment block possibly containing comment delimiters.
- @return Cleaned text with delimiters removed.
- @satisfies SRS-813, SRS-854

### fn `def _normalize_whitespace(text: str) -> str` `priv` (L160-183)
- @brief Normalize internal whitespace in extracted tag content.
- @details Collapses multiple spaces to single space, preserves single newlines, removes redundant blank lines.
- @param text Tag content with potentially irregular whitespace.
- @return Whitespace-normalized content.

### fn `def format_doxygen_fields_as_markdown(doxygen_fields: dict[str, list[str]]) -> list[str]` (L186-203)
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
|`parse_doxygen_comment`|fn|pub|52-104|def parse_doxygen_comment(comment_text: str) -> dict[str,...|
|`_strip_comment_delimiters`|fn|priv|107-157|def _strip_comment_delimiters(text: str) -> str|
|`_normalize_whitespace`|fn|priv|160-183|def _normalize_whitespace(text: str) -> str|
|`format_doxygen_fields_as_markdown`|fn|pub|186-203|def format_doxygen_fields_as_markdown(doxygen_fields: dic...|


---

# find_constructs.py | Python | 371L | 11 symbols | 8 imports | 19 comments
> Path: `src/usereq/find_constructs.py`
- @brief Find and extract specific constructs from source files.
- @details Filters source code constructs (CLASS, FUNCTION, etc.) by type tag and name regex pattern, generating markdown output with complete code extracts.

## Imports
```
import os
import re
import sys
from pathlib import Path
from .compress import detect_language
from .doxygen_parser import format_doxygen_fields_as_markdown, parse_doxygen_comment
from .source_analyzer import SourceAnalyzer
import argparse
```

## Definitions

- var `LANGUAGE_TAGS = {` (L20)
### fn `def format_available_tags() -> str` (L50-61)
- @brief Language-specific supported construct TAG identifiers.
- @brief Generate formatted list of available TAGs per language.
- @details Iterates LANGUAGE_TAGS dictionary, formats each entry as "- Language: TAG1, TAG2, ..." with language capitalized and tags alphabetically sorted and comma-separated.
- @return Multi-line string listing each language with its supported TAGs.
- @satisfies SRS-834, SRS-854

### fn `def parse_tag_filter(tag_string: str) -> set[str]` (L64-70)
- @brief Parse pipe-separated tag filter into a normalized set.
- @details Splits the input string by pipe character `|` and strips whitespace from each component.
- @param tag_string Raw tag filter string (e.g., "CLASS|FUNCTION").
- @return Set of uppercase tag identifiers.

### fn `def language_supports_tags(lang: str, tag_set: set[str]) -> bool` (L73-81)
- @brief Check if the language supports at least one of the requested tags.
- @details Lookups the language in `LANGUAGE_TAGS` and checks if any of `tag_set` exists in the supported tags.
- @param lang Normalized language identifier.
- @param tag_set Set of requested TAG identifiers.
- @return True if intersection is non-empty, False otherwise.

### fn `def construct_matches(element, tag_set: set[str], pattern: str) -> bool` (L84-99)
- @brief Check if a source element matches tag filter and regex pattern.
- @details Validates the element type and then applies the regex search on the element name.
- @param element SourceElement instance from analyzer.
- @param tag_set Set of requested TAG identifiers.
- @param pattern Regex pattern string to test against element name.
- @return True if element type is in tag_set and name matches pattern.

### fn `def _merge_doxygen_fields(base_fields: dict[str, list[str]], extra_fields: dict[str, list[str]],) -> dict[str, list[str]]` `priv` (L102-116)
- @brief Merge Doxygen fields preserving per-tag content order.
- @details Appends extra field values to base field lists for matching tags and initializes missing tags. Mutates and returns base_fields.
- @param base_fields Canonical field dictionary to update.
- @param extra_fields Additional parsed fields to append.
- @return Updated base_fields dictionary.

### fn `def _extract_construct_doxygen_fields(element) -> dict[str, list[str]]` `priv` (L119-145)
- @brief Build aggregate Doxygen fields for one construct.
- @details Uses canonical `element.doxygen_fields` from `SourceAnalyzer.enrich()` and merges only body comments located at construct start (first 3 lines) to retain docstring-style Doxygen blocks while preventing internal-body duplication.
- @param element SourceElement instance potentially enriched with doxygen_fields and body_comments.
- @return Dictionary tag->list preserving tag content insertion order.

### fn `def _extract_file_level_doxygen_fields(elements: list) -> dict[str, list[str]]` `priv` (L148-187)
- @brief Extract file-level Doxygen fields from the first comment containing `@file`.
- @details Scans non-inline comment elements in source order and parses the first block containing `@file` or `\\file` markers.
- @param elements SourceAnalyzer output for one source file.
- @return Parsed Doxygen fields from the file-level comment; empty dictionary if absent.

### fn `def format_construct(element, source_lines: list[str],) -> str` (L190-224)
- @brief Format a single matched construct for markdown output with complete code extraction.
- @details Copies matched source lines verbatim: comments, docstrings, indentation, and whitespace are preserved (SRS-609); only each line's terminating newline is dropped so one source line maps to exactly one prefixed output line. Inserts Doxygen metadata bullets before the code fence when available.
- @param element SourceElement instance containing line range indices.
- @param source_lines {List[str]} Complete source file content as list of lines.
- @return {str} Formatted markdown block reproducing source lines element.line_start..element.line_end as-is, each prefixed with its absolute `<n>:` line number (SRS-605, SRS-609).

### fn `def find_constructs_in_files(filepaths: list[str], tag_filter: str, pattern: str, verbose: bool = False, output_base: Path | None = None,) -> str` (L227-335)
- @brief Find and extract constructs matching tag filter and regex pattern from multiple files, emitting as-is line-numbered code.
- @details Analyzes each file with a single reused SourceAnalyzer instance, filters elements by tag and name pattern, formats results as markdown with file headers. No line-number toggle parameter exists (SRS-607); no comment stripping is performed (SRS-609).
- @param filepaths {List[str]} List of source file paths.
- @param tag_filter {str} Pipe-separated TAG identifiers (e.g., "CLASS|FUNCTION").
- @param pattern {str} Regex pattern for construct name matching.
- @param verbose {bool} If True, emits progress status messages on stderr.
- @param output_base {Path | None} Optional base directory used to render relative file headers.
- @return {str} Concatenated markdown output string with `<n>:` line-numbered as-is construct extracts (SRS-605, SRS-609).
- @throws ValueError If no files could be processed or no constructs found.

### fn `def main()` (L338-367)
- @brief Execute the construct finding CLI command.
- @details Parses arguments and calls find_constructs_in_files. Handles exceptions by printing errors to stderr.
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`LANGUAGE_TAGS`|var|pub|20||
|`format_available_tags`|fn|pub|50-61|def format_available_tags() -> str|
|`parse_tag_filter`|fn|pub|64-70|def parse_tag_filter(tag_string: str) -> set[str]|
|`language_supports_tags`|fn|pub|73-81|def language_supports_tags(lang: str, tag_set: set[str]) ...|
|`construct_matches`|fn|pub|84-99|def construct_matches(element, tag_set: set[str], pattern...|
|`_merge_doxygen_fields`|fn|priv|102-116|def _merge_doxygen_fields(base_fields: dict[str, list[str...|
|`_extract_construct_doxygen_fields`|fn|priv|119-145|def _extract_construct_doxygen_fields(element) -> dict[st...|
|`_extract_file_level_doxygen_fields`|fn|priv|148-187|def _extract_file_level_doxygen_fields(elements: list) ->...|
|`format_construct`|fn|pub|190-224|def format_construct(element, source_lines: list[str],) -...|
|`find_constructs_in_files`|fn|pub|227-335|def find_constructs_in_files(filepaths: list[str], tag_fi...|
|`main`|fn|pub|338-367|def main()|


---

# generate_markdown.py | Python | 936L | 23 symbols | 9 imports | 38 comments
> Path: `src/usereq/generate_markdown.py`
- @brief Generate concatenated markdown from arbitrary source files.
- @details Analyzes each input file with source_analyzer and produces a single markdown output concatenating all results. Prints pack summary to stderr.

## Imports
```
import ast
import io
import os
import re
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path
from .source_analyzer import (
```

## Definitions

- var `EXT_LANG_MAP = {` (L28)
### fn `def detect_language(filepath: str) -> str | None` (L75-82)
- @brief Extension-to-language normalization map for markdown generation.
- @brief Detect language from file extension.
- @details Uses EXT_LANG_MAP for extension lookup (case-insensitive).
- @param filepath Path to the source file.
- @return Language identifier string or None if unknown.
- @satisfies SRS-131, SRS-833, SRS-853

### fn `def _format_output_path(filepath: str, output_base: Path | None) -> str` `priv` (L85-96)
- @brief Build the markdown-visible path for one source file.
- @details Implements the _format_output_path function behavior with deterministic control flow.
- @param filepath Absolute or relative source file path.
- @param output_base Project-home base used to relativize output paths.
- @return Original filepath when output_base is None; otherwise POSIX relative path from output_base.

### class `class CommentSpan` `@dataclass(frozen=True)` (L118-133)
- @brief Exact character and line span of a real source comment or Python docstring.
- @details Stores 0-based character offsets `[start_offset, end_offset)` into the original source text, 1-based inclusive line bounds, raw slice text, kind (`"comment"` or `"docstring"`), and optional Python AST owner metadata.

### fn `def _get_lang_specs() -> dict` `priv` (L136-141)
- @brief Lazily initialize and return language specifications.

### fn `def _build_line_starts(source: str) -> tuple[list[str], list[int]]` `priv` (L144-152)
- @brief Build 1-indexed line list and starting character offsets preserving line endings.

### fn `def _byte_col_to_char_offset(raw_lines: list[str], line_starts: list[int], lineno: int, byte_col: int) -> int` `priv` (L155-163)
- @brief Convert a Python AST (1-based line, UTF-8 byte column) pair to a 0-based char offset.

### fn `def _is_str_expr_stmt(stmt: ast.stmt) -> bool` `priv` (L166-172)
- @brief Return True when an AST statement is a standalone string constant expression.

### fn `def _extract_assign_owner(stmt: ast.stmt, *, attributes_only: bool = False) -> tuple[str, int] | None` `priv` (L175-191)
- @brief Extract `(name, lineno)` from an Assign or AnnAssign statement for PEP-258 docstrings.

### fn `def _merge_adjacent_line_comments(source: str, spans: list[CommentSpan]) -> list[CommentSpan]` `priv` (L194-219)
- @brief Merge consecutive standalone single-line comments separated only by whitespace/newline.

### fn `def _extract_python_comment_spans(source: str) -> list[CommentSpan]` `priv` (L222-309)
- @brief Extract real Python `#` comments and AST module/class/function/PEP-258 docstrings.
- @param source Raw Python source text (preserving original line endings).
- @return Ordered list of CommentSpan objects.
- @satisfies SRS-806, SRS-808, SRS-813

### fn `def _extract_non_python_comment_spans(source: str, lang: str) -> list[CommentSpan]` `priv` (L312-515)
- @brief Lex real single-line and multi-line comments in non-Python languages while skipping string literals.
- @param source Raw source text (preserving original line endings).
- @param lang Normalized language identifier.
- @return Ordered list of CommentSpan objects.
- @satisfies SRS-806, SRS-808, SRS-813

### fn `def extract_comment_spans(source: str, lang: str) -> list[CommentSpan]` (L518-528)
- @brief Extract real comment and docstring spans for any supported language.
- @param source Raw UTF-8 source text (preserving original line endings).
- @param lang Normalized language key.
- @return Ordered list of CommentSpan objects.
- @satisfies SRS-806, SRS-808, SRS-813

### fn `def _comment_body_end(span: CommentSpan) -> int` `priv` (L531-542)
- @brief Return end offset within `span.text` excluding trailing closing delimiter.

### fn `def _strip_inline_code_intervals(text: str) -> list[tuple[int, int]]` `priv` (L545-547)
- @brief Return `(start, end)` intervals of inline backtick spans in `text`.

### fn `def _in_intervals(pos: int, intervals: list[tuple[int, int]]) -> bool` `priv` (L550-552)
- @brief Return True if `pos` falls inside any `[start, end)` interval.

### fn `def find_satisfies_value_spans(span: CommentSpan) -> list[tuple[int, int]]` (L555-594)
- @brief Locate absolute character offset ranges `(abs_start, abs_end)` for every `
- @details Stops each tag value at the next Doxygen tag, a blank comment line, or the closing comment/docstring delimiter, while ignoring backticked mentions such as `` `
- @param span Real CommentSpan extracted from source text.
- @return Ordered list of `(abs_start, abs_end)` character offset tuples in the source text.
- @satisfies ` / `\\satisfies` tag value inside a real comment or docstring span.
- @satisfies ` ``.
- @satisfies SRS-806, SRS-808, SRS-813

### fn `def extract_satisfies_by_owner(source: str, lang: str, elements: list,) -> tuple[list[tuple[int, list[str]]], dict[tuple[str, int], list[str]]]` (L597-703)
- @brief Extract real `
- @details Uses `extract_comment_spans` and `find_satisfies_value_spans` so string literals never produce false-positive traceability links and whole-ID boundaries are enforced.
- @param source Raw source text.
- @param lang Normalized language key.
- @param elements Analyzed SourceElement list for symbol association.
- @return Tuple `(file_entries, symbol_entries)` where `file_entries` is a list of `(line_no, req_ids)` and `symbol_entries` maps `(symbol_name, symbol_line)` to ordered unique requirement IDs.
- @satisfies ` requirement IDs grouped by file-level vs symbol-level owners.
- @satisfies SRS-806, SRS-813

### fn `def _add_symbol(sym_name: str, sym_line: int, req_ids: list[str]) -> None` `priv` (L627-631)
- @brief Extract real `
- @details Uses `extract_comment_spans` and `find_satisfies_value_spans` so string literals
never produce false-positive traceability links and whole-ID boundaries are enforced.
- @param source Raw source text.
- @param lang Normalized language key.
- @param elements Analyzed SourceElement list for symbol association.
- @return Tuple `(file_entries, symbol_entries)` where `file_entries` is a list of
`(line_no, req_ids)` and `symbol_entries` maps `(symbol_name, symbol_line)` to
ordered unique requirement IDs.
- @satisfies ` requirement IDs grouped by file-level vs symbol-level owners.
- @satisfies SRS-806, SRS-813

### fn `def _format_compact_file_markdown(elements: list, display_path: str, spec_name: str, total_lines: int, *, satisfies_by_symbol: dict[tuple[str, int], list[str]] | None = None,) -> str` `priv` (L706-763)
- @brief Format one analyzed file in token-efficient compact table layout.
- @brief ` summary (<=120 chars), and `
- @details Emits a concise single-line header plus one Markdown table row per symbol containing symbol name, kind, line span, `
- @param elements Enriched SourceElement list for one file.
- @param display_path Relative or display path for the file.
- @param spec_name Display language name.
- @param total_lines Total line count of the file.
- @param satisfies_by_symbol Optional pre-extracted mapping `(symbol_name, line_start) -> req_ids` from real comments/docstrings.
- @return Compact Markdown section string.
- @satisfies ` IDs, cutting token footprint by ~75% compared to verbose per-tag Doxygen rendering.
- @satisfies SRS-813

### fn `def _format_traceability_index(srs_map: dict[str, list[str]]) -> str` `priv` (L766-783)
- @brief Format a reverse SRS-ID to symbol/file traceability index table.
- @param srs_map Mapping from requirement ID to ordered unique symbol pointers.
- @return Markdown section string, or empty string when `srs_map` is empty.
- @satisfies SRS-813

### fn `def generate_markdown(filepaths: list[str], verbose: bool = False, output_base: Path | None = None, *, detail: str = "full", include_traceability_index: bool = False,) -> str` (L786-913)
- @brief Analyze source files and return concatenated markdown.
- @details Iterates through files, detecting language, analyzing constructs, and formatting output. Disables legacy comment/exit annotation traces in rendered markdown, emitting only construct references plus Doxygen field bullets when available. Always reports per-file read/analysis failures on stderr and raises ValueError when any failure occurs.
- @param filepaths List of source file paths to analyze.
- @param verbose If True, emits progress status messages on stderr.
- @param output_base Project-home base used to render file paths in markdown as relative paths.
- @param detail Rendering density: `"full"` (default) or `"compact"` (~75% fewer tokens).
- @param include_traceability_index When True, appends a reverse `SRS-ID -> Symbols` index table.
- @return Concatenated markdown string with all file analyses.
- @throws ValueError If no valid source files are found, `detail` is invalid, or any supported existing source file fails read/analysis (fail-closed per SRS-709).
- @satisfies SRS-709, SRS-813

### fn `def main()` (L916-932)
- @brief Execute the standalone markdown generation CLI command.
- @details Expects file paths as command-line arguments. Prints generated markdown to stdout.
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`EXT_LANG_MAP`|var|pub|28||
|`detect_language`|fn|pub|75-82|def detect_language(filepath: str) -> str | None|
|`_format_output_path`|fn|priv|85-96|def _format_output_path(filepath: str, output_base: Path ...|
|`CommentSpan`|class|pub|118-133|class CommentSpan|
|`_get_lang_specs`|fn|priv|136-141|def _get_lang_specs() -> dict|
|`_build_line_starts`|fn|priv|144-152|def _build_line_starts(source: str) -> tuple[list[str], l...|
|`_byte_col_to_char_offset`|fn|priv|155-163|def _byte_col_to_char_offset(raw_lines: list[str], line_s...|
|`_is_str_expr_stmt`|fn|priv|166-172|def _is_str_expr_stmt(stmt: ast.stmt) -> bool|
|`_extract_assign_owner`|fn|priv|175-191|def _extract_assign_owner(stmt: ast.stmt, *, attributes_o...|
|`_merge_adjacent_line_comments`|fn|priv|194-219|def _merge_adjacent_line_comments(source: str, spans: lis...|
|`_extract_python_comment_spans`|fn|priv|222-309|def _extract_python_comment_spans(source: str) -> list[Co...|
|`_extract_non_python_comment_spans`|fn|priv|312-515|def _extract_non_python_comment_spans(source: str, lang: ...|
|`extract_comment_spans`|fn|pub|518-528|def extract_comment_spans(source: str, lang: str) -> list...|
|`_comment_body_end`|fn|priv|531-542|def _comment_body_end(span: CommentSpan) -> int|
|`_strip_inline_code_intervals`|fn|priv|545-547|def _strip_inline_code_intervals(text: str) -> list[tuple...|
|`_in_intervals`|fn|priv|550-552|def _in_intervals(pos: int, intervals: list[tuple[int, in...|
|`find_satisfies_value_spans`|fn|pub|555-594|def find_satisfies_value_spans(span: CommentSpan) -> list...|
|`extract_satisfies_by_owner`|fn|pub|597-703|def extract_satisfies_by_owner(source: str, lang: str, el...|
|`_add_symbol`|fn|priv|627-631|def _add_symbol(sym_name: str, sym_line: int, req_ids: li...|
|`_format_compact_file_markdown`|fn|priv|706-763|def _format_compact_file_markdown(elements: list, display...|
|`_format_traceability_index`|fn|priv|766-783|def _format_traceability_index(srs_map: dict[str, list[st...|
|`generate_markdown`|fn|pub|786-913|def generate_markdown(filepaths: list[str], verbose: bool...|
|`main`|fn|pub|916-932|def main()|


---

# project_files.py | Python | 417L | 7 symbols | 6 imports | 10 comments
> Path: `src/usereq/project_files.py`
- @brief Shared strict project-path containment and Git-aware source file enumeration.
- @details Centralizes project-root containment validation (`resolve_contained_path`) and
canonical source/test file enumeration (`collect_project_files`) for CLI commands and
deterministic SRS engineering tools. Enforces strict `--prj-base` containment against
absolute paths, `..` traversal, sibling-prefix escapes, and external/write-target
symlinks (SRS-392), and enforces strict Git vs non-Git scanning without silent fallback
on `git ls-files` errors inside Git repositories (SRS-181, SRS-814).
- @satisfies SRS-181, SRS-392, SRS-814

## Imports
```
from __future__ import annotations
import os
import subprocess  # nosec B404
from collections.abc import Collection, Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath
from .generate_markdown import EXT_LANG_MAP
```

## Definitions

### class `class ProjectScanError(ValueError)` : ValueError (L46-53)
- @brief Canonical lowercased source file extensions recognized across project scanners.
- @brief Raised when project path containment or Git-indexed file enumeration fails.
- @details Distinguishes fail-closed containment violations and Git scanning errors from empty-project results so callers never silently fall back to uncontained paths or filesystem walks inside Git repositories. Complexity: O(1). Side effects: none.
- @satisfies SRS-181, SRS-392, SRS-814

### fn `def _is_absolute_or_drive_path(raw: str) -> bool` `priv` (L56-73)
- @brief Raised when project path containment or Git-indexed file enumeration fails.
- @brief Detect POSIX absolute, Windows root/UNC, or drive-qualified path strings.
- @details Distinguishes fail-closed containment violations and Git scanning errors from
empty-project results so callers never silently fall back to uncontained paths or
filesystem walks inside Git repositories. Complexity: O(1). Side effects: none.
- @param raw {str} Trimmed raw path string.
- @return {bool} True when `raw` is absolute or drive-prefixed on POSIX or Windows.
- @satisfies SRS-181, SRS-392, SRS-814
- @satisfies SRS-392

### fn `def _has_symlink_component(resolved_base: Path, rel_parts: Sequence[str]) -> bool` `priv` (L76-89)
- @brief Return True if any path component below `resolved_base` is a symbolic link.
- @param resolved_base {Path} Resolved canonical project root directory.
- @param rel_parts {Sequence[str]} Normalized relative path components beneath `resolved_base`.
- @return {bool} True when any intermediate or leaf component under `resolved_base` is a symlink.
- @satisfies SRS-392

### fn `def resolve_contained_path(project_base: Path, raw_path: str | Path, *, label: str = "path", allow_project_root: bool = True, reject_target_symlink: bool = False,) -> Path` (L92-167)
- @brief Resolve a project-relative path while enforcing strict `project_base` containment.
- @details Rejects empty paths, NUL bytes, POSIX/Windows absolute or drive-letter paths, `..` traversal segments, sibling-prefix escapes (via `Path.is_relative_to`), symlinks resolving outside `project_base`, and any symlink component below `project_base` when `reject_target_symlink=True`. Resolves `project_base` first so host-level symlinks above the project root do not trigger false positives. Complexity: O(D) over path depth D. Side effects: read-only filesystem metadata (`lstat`/`resolve`).
- @param project_base {Path} Canonical or raw project base directory.
- @param raw_path {str | Path} Candidate project-relative path.
- @param label {str} Human-readable label included in error diagnostics.
- @param allow_project_root {bool} When False, rejects paths resolving to `project_base` itself.
- @param reject_target_symlink {bool} When True, rejects any symlink at the target or any ancestor component beneath `project_base` (mandatory for write targets).
- @return {Path} Resolved absolute path strictly contained inside `project_base.resolve()`.
- @throws {ProjectScanError} When `raw_path` is empty, absolute, traverses via `..`, escapes `project_base`, violates `allow_project_root`, or violates symlink policy.
- @satisfies SRS-392, SRS-396, SRS-803, SRS-804

### fn `def _probe_git_work_tree(resolved_base: Path) -> bool | None` `priv` (L170-202)
- @brief Probe whether `resolved_base` is inside a Git work tree.
- @details Executes `git -C <resolved_base> rev-parse --is-inside-work-tree`. Returns `True` when Git confirms a work tree, `False` when Git reports the directory is outside a work tree, and `None` when the `git` binary is unavailable. Raises `ProjectScanError` on subprocess timeout. Complexity: O(1) process spawn. Side effects: spawns `git`.
- @param resolved_base {Path} Resolved project base directory.
- @return {bool | None} True inside Git work tree, False outside, None if `git` missing.
- @throws {ProjectScanError} When the Git probe times out.
- @satisfies SRS-181, SRS-814

### fn `def _matches_fixture_roots(rel_posix: str, fixture_roots: Sequence[str]) -> bool` `priv` (L205-218)
- @brief Return True if `rel_posix` equals or lies beneath any configured fixture root.
- @param rel_posix {str} Project-relative POSIX file or directory path.
- @param fixture_roots {Sequence[str]} Normalized project-relative POSIX fixture roots.
- @return {bool} True when `rel_posix` is inside a fixture root.
- @satisfies SRS-336, SRS-590

### fn `def collect_project_files(project_base: Path, rel_dirs: Sequence[str], *, extensions: Collection[str] = SUPPORTED_SOURCE_EXTENSIONS, excluded_dirs: Collection[str] = frozenset(), non_git_excluded_dirs: Collection[str] = DEFAULT_NON_GIT_EXCLUDED_DIRS, exclude_fixtures: bool = False, fixture_roots: Sequence[str] = (), languages: Collection[str] | None = None,) -> list[Path]` (L221-417)
- @brief Enumerate strictly contained project source/test files using Git or non-Git walk.
- @details Validates every configured root in `rel_dirs` via `resolve_contained_path` (rejecting absolute paths, `..`, sibling-prefix escapes, and external symlinks). Probes `git rev-parse --is-inside-work-tree`: inside a Git work tree, enumerates via `git ls-files -z --cached --others --exclude-standard` and raises `ProjectScanError` on any `git ls-files` error instead of falling back to walking or returning empty (SRS-181, SRS-814); outside a Git work tree or when `git` is unavailable, performs a filtered `os.walk(..., followlinks=False)` pruning `excluded_dirs | non_git_excluded_dirs`. In both modes, symlinks and any path escaping `project_base` are skipped (SRS-392). Complexity: O(N) over N repository files. Side effects: spawns `git` when available.
- @param project_base {Path} Project base directory.
- @param rel_dirs {Sequence[str]} Project-relative directory roots to scan.
- @param extensions {Collection[str]} Lowercased file suffixes to retain.
- @param excluded_dirs {Collection[str]} Directory names excluded in both Git and non-Git modes.
- @param non_git_excluded_dirs {Collection[str]} Additional directory names excluded only during non-Git filesystem walking.
- @param exclude_fixtures {bool} When True, skips any entry with a `fixtures` parent segment.
- @param fixture_roots {Sequence[str]} Project-relative fixture directory prefixes to skip.
- @param languages {Collection[str] | None} Optional lowercased language identifiers to retain (matched through `EXT_LANG_MAP`).
- @return {list[Path]} Sorted deduplicated list of resolved absolute file `Path` objects.
- @throws {ProjectScanError} When a root escapes `project_base` or `git ls-files` fails inside a Git repository.
- @satisfies SRS-180, SRS-181, SRS-392, SRS-814

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`ProjectScanError`|class|pub|46-53|class ProjectScanError(ValueError)|
|`_is_absolute_or_drive_path`|fn|priv|56-73|def _is_absolute_or_drive_path(raw: str) -> bool|
|`_has_symlink_component`|fn|priv|76-89|def _has_symlink_component(resolved_base: Path, rel_parts...|
|`resolve_contained_path`|fn|pub|92-167|def resolve_contained_path(project_base: Path, raw_path: ...|
|`_probe_git_work_tree`|fn|priv|170-202|def _probe_git_work_tree(resolved_base: Path) -> bool | None|
|`_matches_fixture_roots`|fn|priv|205-218|def _matches_fixture_roots(rel_posix: str, fixture_roots:...|
|`collect_project_files`|fn|pub|221-417|def collect_project_files(project_base: Path, rel_dirs: S...|


---

# release.py | Python | 2329L | 65 symbols | 12 imports | 70 comments
> Path: `src/usereq/release.py`
- @brief Stdlib-only GAlias-compatible release management, versioning, and changelog engine.
- @details Implements `ver`, `chver`, internal `generate_changelog_document`, and `release`
(`patch|minor|major`, optional `dev|develop|--dev|--develop`, `--include-patch`, and
standalone `--resume`) plus `pre_release_check` and `build_script` hooks using Python
standard library modules only with zero external dependencies and zero reliance on
`.galias.conf`. All project release settings are loaded read-only from `.usereq.conf`
via `usereq.config_cli` with in-memory defaults matching `PI-useReq`.
- @satisfies SRS-838, SRS-839, SRS-840, SRS-841, SRS-842, SRS-843, SRS-844, SRS-845,
SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851

## Imports
```
from __future__ import annotations
import re
import shlex
import subprocess  # nosec B404
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from . import config_cli
from .config_schema import (
```

## Definitions

### class `class ReleaseError(Exception)` : Exception (L114-130)
- @brief Supported semantic release levels (SRS-847).
- @brief Expected release, argument, hook, or repository-state failure with exit code.
- @details Carries an English diagnostic message and process exit code (default `1`) translated cleanly at the CLI boundary without stack traces.
- @satisfies SRS-841, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851
- fn `def __init__(self, message: str, code: int = 1) -> None` `priv` (L122-130)
  - @brief Expected release, argument, hook, or repository-state failure with exit code.
  - @brief Construct a `ReleaseError`.
  - @details Carries an English diagnostic message and process exit code (default `1`)
translated cleanly at the CLI boundary without stack traces.
  - @param message {str} Human-readable English failure diagnostic.
  - @param code {int} Non-zero exit code (default `1`).
  - @satisfies SRS-841, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851

### class `class VersionDetectionError(ReleaseError)` : ReleaseError (L133-139)
- @brief Deterministic failure while detecting or validating canonical project version.
- @details Raised when a `ver_rules` pattern matches zero tracked files, carries an invalid regular expression, yields zero matches, or detects cross-file mismatches.
- @satisfies SRS-843, SRS-844, SRS-845

### class `class CommandExecutionError(ReleaseError)` : ReleaseError (L142-171)
- @brief Deterministic failure while detecting or validating canonical project version.
- @brief Subprocess failure carrying command argv, exit code, and captured stderr.
- @details Raised when a `ver_rules` pattern matches zero tracked files, carries an
invalid regular expression, yields zero matches, or detects cross-file mismatches.
- @details Used internally to translate git and hook subprocess failures into deterministic `ReleaseError` diagnostics.
- @satisfies SRS-843, SRS-844, SRS-845
- @satisfies SRS-848, SRS-849, SRS-850
- fn `def __init__(self, cmd: Sequence[str], returncode: int, stderr: str = "", stdout: str = "",) -> None` `priv` (L150-171)
  - @brief Subprocess failure carrying command argv, exit code, and captured stderr.
  - @brief Construct a `CommandExecutionError`.
  - @details Used internally to translate git and hook subprocess failures into deterministic
`ReleaseError` diagnostics.
  - @param cmd {Sequence[str]} Executed argv sequence.
  - @param returncode {int} Non-zero exit status.
  - @param stderr {str} Optional captured stderr text.
  - @param stdout {str} Optional captured stdout text.
  - @satisfies SRS-848, SRS-849, SRS-850

### class `class TagInfo` `@dataclass(frozen=True)` (L175-183)
- @brief Immutable semver tag metadata entry used for changelog assembly.
- @satisfies SRS-846

### class `class VersionRuleContext` `@dataclass(frozen=True)` (L187-197)
- @brief Compiled per-rule matching context reused across version detect/update/verify phases.
- @satisfies SRS-843, SRS-844, SRS-845

### class `class ReleaseOptions` `@dataclass(frozen=True)` (L201-210)
- @brief Parsed and validated operands for `cli-usereq release`.
- @satisfies SRS-847, SRS-851

### fn `def _run_checked(cmd: Sequence[str], *, cwd: Path, capture: bool = False, check: bool = True, input_text: str | None = None,) -> subprocess.CompletedProcess[str]` `priv` (L213-257)
- @brief Execute an external command without a shell (`shell=False`) in `cwd`.
- @param cmd {Sequence[str]} Non-empty executable argv vector.
- @param cwd {Path} Repository root working directory.
- @param capture {bool} True to capture UTF-8 stdout/stderr; False inherits stdio.
- @param check {bool} True to raise `CommandExecutionError` on non-zero exit.
- @param input_text {str | None} Optional UTF-8 stdin payload.
- @return {subprocess.CompletedProcess[str]} Completed subprocess record.
- @throws {CommandExecutionError} Raised when execution fails or exits non-zero.
- @satisfies SRS-841, SRS-848, SRS-849, SRS-850

### fn `def _run_git_cmd(args: Sequence[str], *, cwd: Path, input_text: str | None = None,) -> subprocess.CompletedProcess[str]` `priv` (L260-281)
- @brief Execute a git command with inherited stdio so terminal output and SSH prompts work.
- @param args {Sequence[str]} Git subcommand arguments.
- @param cwd {Path} Repository working directory.
- @param input_text {str | None} Optional stdin text payload.
- @return {subprocess.CompletedProcess[str]} Completed git subprocess.
- @throws {CommandExecutionError} Raised on non-zero git exit status.
- @satisfies SRS-850, SRS-851

### fn `def _run_git_text(args: Sequence[str], *, cwd: Path, check: bool = True,) -> str` `priv` (L284-303)
- @brief Execute a git command and return stripped UTF-8 stdout text.
- @param args {Sequence[str]} Git subcommand arguments.
- @param cwd {Path} Repository working directory.
- @param check {bool} When True, raises `ReleaseError` on non-zero exit.
- @return {str} Trimmed stdout text.
- @throws {ReleaseError} Raised when `check` is True and git fails.
- @satisfies SRS-841, SRS-843, SRS-846, SRS-850

### fn `def resolve_release_context(prj_base: Path | None = None, git_base: Path | None = None, *, cwd: Path | None = None,) -> tuple[Path, dict[str, Any]]` (L306-384)
- @brief Resolve the canonical git repository root and read-only `.usereq.conf` settings.
- @details Determines the git repository root via `git rev-parse --show-toplevel` starting from `--git-base` (when given), else `--prj-base`, else `cwd`. Resolves `.usereq.conf` from `--prj-base` (when given), else `cwd` if present, else the repository root. Loads project configuration strictly read-only via `config_cli.load_effective_config` with in-memory default fallback when `.usereq.conf` is absent; never reads `.galias.conf` and never mutates disk. Complexity: O(K + L + E) plus one git lookup. Side effects: none.
- @param prj_base {Path | None} Optional explicit `--prj-base` directory.
- @param git_base {Path | None} Optional explicit `--git-base` directory.
- @param cwd {Path | None} Optional working directory override (defaults to `Path.cwd()`).
- @return {tuple[Path, dict[str, Any]]} `(repo_root, project_config)` tuple.
- @throws {ReleaseError} Raised when base paths are invalid, not inside a git repository, or `.usereq.conf` fails validation.
- @satisfies SRS-838, SRS-839, SRS-840, SRS-841, SRS-842

### fn `def normalize_version_rule_pattern(pattern: str) -> str` (L387-403)
- @brief Normalize a `ver_rules` pattern to GAlias gitignore(5) matching form.
- @details Trims surrounding blanks, strips a leading `./`, and anchors patterns containing `/` to repository root by prefixing `/` when absent. Backslash escapes remain intact. Complexity: O(n). Side effects: none.
- @param pattern {str} Raw pattern text from `.usereq.conf`.
- @return {str} Normalized gitignore(5) pattern, or empty string when blank.
- @satisfies SRS-843

### fn `def split_negation_pattern(pattern: str) -> tuple[bool, str]` (L406-419)
- @brief Split a raw `ver_rules` pattern into negation flag and base pattern text.
- @details Recognizes an unescaped leading `!` as an exclusion pattern; `\\!` starts with `\\` and remains a positive pattern matching a literal leading `!`. Complexity: O(1). Side effects: none.
- @param pattern {str} Raw pattern text.
- @return {tuple[bool, str]} `(True, remainder)` for negation rules; `(False, pattern)` otherwise.
- @satisfies SRS-843

### fn `def compile_gitignore_pattern(normalized_pattern: str) -> re.Pattern[str]` (L422-506)
- @brief Compile one normalized gitignore(5) pattern into a Python regular expression.
- @details Supports root-anchored patterns (leading `/`), unanchored arbitrary-depth patterns, directory-only patterns (trailing `/`), globstar `**` segments, `*`, `?`, `[...]` character classes (including `[!...]` negation), and backslash character escapes (`\\!`, `\\*`, etc.) without external libraries. Complexity: O(n). Side effects: none.
- @param normalized_pattern {str} Pattern normalized by `normalize_version_rule_pattern`.
- @return {re.Pattern[str]} Compiled POSIX-path regular expression.
- @satisfies SRS-841, SRS-843

### fn `def match_gitignore_pattern(normalized_pattern: str, relative_path: str) -> bool` (L509-522)
- @brief Test whether one repository-relative POSIX path matches a normalized gitignore(5) pattern.
- @param normalized_pattern {str} Pattern normalized by `normalize_version_rule_pattern`.
- @param relative_path {str} Repository-relative POSIX path.
- @return {bool} True when `relative_path` matches the pattern.
- @satisfies SRS-843

### fn `def _is_version_path_excluded(relative_path: str) -> bool` `priv` (L525-532)
- @brief Report whether a tracked relative path falls under GAlias hardcoded cleanup exclusions.
- @param relative_path {str} Normalized repository-relative POSIX path.
- @return {bool} True when excluded.
- @satisfies SRS-843

### fn `def _load_version_rules(config: Mapping[str, Any]) -> list[tuple[str, str | None]]` `priv` (L535-557)
- @brief Extract normalized `(pattern, regex)` pairs from project configuration.
- @param config {Mapping[str, Any]} Effective project configuration mapping.
- @return {list[tuple[str, str | None]]} Parsed rule pairs (`None` regex for `!` negations).
- @satisfies SRS-838, SRS-839, SRS-840, SRS-843

### fn `def _build_version_file_inventory(repo_root: Path) -> list[tuple[Path, str]]` `priv` (L560-591)
- @brief Build a deduplicated tracked-file inventory from `git ls-files`.
- @details Filters out hardcoded cleanup directories and missing/non-regular entries, normalizing separators to POSIX form and deduplicating by resolved path. Complexity: O(F) over tracked files. Side effects: read-only git and stat queries.
- @param repo_root {Path} Absolute git repository root.
- @return {list[tuple[Path, str]]} Ordered `(absolute_path, relative_posix)` pairs.
- @throws {VersionDetectionError} Raised when `git ls-files` fails.
- @satisfies SRS-843

### fn `def _prepare_version_rule_contexts(repo_root: Path, rules: Sequence[tuple[str, str | None]], *, inventory: list[tuple[Path, str]] | None = None,) -> list[VersionRuleContext]` `priv` (L594-662)
- @brief Compile negation matchers and resolve matched files plus regex per inclusion rule.
- @param repo_root {Path} Absolute repository root.
- @param rules {Sequence[tuple[str, str | None]]} Parsed `(pattern, regex)` pairs.
- @param inventory {list[tuple[Path, str]] | None} Optional precomputed file inventory.
- @return {list[VersionRuleContext]} Ordered inclusion rule contexts.
- @throws {VersionDetectionError} Raised on unmatched inclusion pattern or invalid regex.
- @satisfies SRS-843, SRS-844

### fn `def _iter_versions_in_text(text: str, compiled_regex: re.Pattern[str]) -> list[str]` `priv` (L665-682)
- @brief Extract all captured version substrings matching `compiled_regex` in `text`.
- @param text {str} File text content.
- @param compiled_regex {re.Pattern[str]} Compiled rule regular expression.
- @return {list[str]} Ordered matched version strings.
- @satisfies SRS-844

### fn `def _read_version_file_text(file_path: Path, text_cache: dict[Path, str] | None = None,) -> str` `priv` (L685-710)
- @brief Read and optionally cache UTF-8 text of a tracked version file fail-closed on OS error.
- @param file_path {Path} Absolute path to read.
- @param text_cache {dict[Path, str] | None} Optional in-memory read cache.
- @return {str} Decoded file text.
- @throws {VersionDetectionError} Raised if the file cannot be read.
- @satisfies SRS-844, SRS-845

### fn `def _determine_canonical_version(repo_root: Path, rules: Sequence[tuple[str, str | None]], *, verbose: bool = False, debug: bool = False, contexts: list[VersionRuleContext] | None = None, text_cache: dict[Path, str] | None = None,) -> str` `priv` (L713-777)
- @brief Detect and verify one canonical semantic version across all configured `ver_rules`.
- @param repo_root {Path} Absolute repository root.
- @param rules {Sequence[tuple[str, str | None]]} Parsed rule pairs.
- @param verbose {bool} Emit per-file regex match diagnostics.
- @param debug {bool} Emit per-pattern matched file lists and verbose diagnostics.
- @param contexts {list[VersionRuleContext] | None} Optional precomputed rule contexts.
- @param text_cache {dict[Path, str] | None} Optional file text cache.
- @return {str} Canonical semantic version string.
- @throws {VersionDetectionError} Raised on unmatched pattern, invalid regex, zero matches, or cross-file version mismatch.
- @satisfies SRS-843, SRS-844

### fn `def parse_semver_tuple(text: str) -> tuple[int, int, int] | None` (L780-790)
- @brief Parse a strict `<major>.<minor>.<patch>` semantic version string.
- @param text {str} Candidate semantic version text.
- @return {tuple[int, int, int] | None} Parsed `(major, minor, patch)` tuple or None.
- @satisfies SRS-844, SRS-845

### fn `def _replace_versions_in_text(text: str, compiled_regex: re.Pattern[str], replacement: str,) -> tuple[str, int]` `priv` (L793-818)
- @brief Replace every captured version span matching `compiled_regex` with `replacement`.
- @param text {str} Original file text.
- @param compiled_regex {re.Pattern[str]} Compiled rule regular expression.
- @param replacement {str} Target semantic version text.
- @return {tuple[str, int]} `(updated_text, replacement_count)`.
- @satisfies SRS-845

### fn `def run_ver(repo_root: Path, config: Mapping[str, Any], *, verbose: bool = False, debug: bool = False,) -> str` (L821-856)
- @brief Detect and print the canonical semantic version across `.usereq.conf` `ver_rules`.
- @details Implements `cli-usereq ver [--verbose] [--debug]` with fail-closed validation on missing rules, unmatched patterns, invalid regexes, zero matches, or cross-file version mismatches. Complexity: O(R * F + B) over rules, files, and matched bytes. Side effects: writes canonical version (and optional diagnostics) to stdout.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
- @param verbose {bool} Print per-file regex match states.
- @param debug {bool} Print matched files per rule and enable verbose output.
- @return {str} Detected canonical semantic version string.
- @throws {VersionDetectionError} Raised on any detection or parity error.
- @satisfies SRS-841, SRS-842, SRS-843, SRS-844

### fn `def run_chver(repo_root: Path, config: Mapping[str, Any], target_version: str,) -> dict[str, Any]` (L859-970)
- @brief Update all version-managed repository files to `target_version` and verify parity.
- @details Implements `cli-usereq chver <major.minor.patch>` matching GAlias semantics: validates semver syntax, detects current canonical version, reports an unchanged no-op cleanly (`The project version is already <v>.`), rewrites matched spans, re-verifies canonical parity across all rules, and prints `Upgrade|Downgrade completed: version is now <v>.` followed by `Updated files:`. Complexity: O(R * F + B). Side effects: rewrites matched tracked files and prints summary.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
- @param target_version {str} Requested `<major>.<minor>.<patch>` semantic version.
- @return {dict[str, Any]} Summary dictionary with `previous_version`, `version`, `changed`, `action`, and `updated_files`.
- @throws {ReleaseError | VersionDetectionError} Raised on malformed target, detection error, write error, zero updates, or post-update verification mismatch.
- @satisfies SRS-841, SRS-842, SRS-843, SRS-845

### fn `def _is_minor_release_tag(tag_name: str) -> bool` `priv` (L973-984)
- @brief Return True when `tag_name` is a semver minor/major tag (`patch == 0`, `>= 0.1.0`).
- @param tag_name {str} Semver tag name with optional leading `v`.
- @return {bool} True for minor/major release tags, False otherwise.
- @satisfies SRS-846

### fn `def _latest_patch_tag_after(all_tags: Sequence[TagInfo], last_minor: TagInfo | None,) -> TagInfo | None` `priv` (L987-1007)
- @brief Locate the chronologically latest non-minor patch tag following `last_minor`.
- @param all_tags {Sequence[TagInfo]} Tags sorted ascending by creator date.
- @param last_minor {TagInfo | None} Last minor release tag or None.
- @return {TagInfo | None} Latest qualifying patch tag or None.
- @satisfies SRS-846

### fn `def _list_tags_sorted_by_date(repo_root: Path) -> list[TagInfo]` `priv` (L1010-1036)
- @brief List semantic-version tags (`v<major>.<minor>.<patch>`) sorted by creator date ascending.
- @param repo_root {Path} Absolute repository root.
- @return {list[TagInfo]} Chronologically ordered semver tags.
- @satisfies SRS-846

### fn `def _git_log_messages(repo_root: Path, rev_range: str) -> list[str]` `priv` (L1039-1054)
- @brief Read full non-merge commit messages across `rev_range`.
- @param repo_root {Path} Absolute repository root.
- @param rev_range {str} Git revision range expression.
- @return {list[str]} Stripped commit message texts.
- @satisfies SRS-846

### fn `def _parse_conventional_commit(message: str,) -> tuple[str, str | None, bool, str] | None` `priv` (L1057-1075)
- @brief Parse a GAlias conventional commit message into `(type, scope, breaking, description)`.
- @param message {str} Full commit message.
- @return {tuple[str, str | None, bool, str] | None} Parsed components or None.
- @satisfies SRS-846

### fn `def _format_changelog_description(desc: str) -> list[str]` `priv` (L1078-1108)
- @brief Normalize multiline commit descriptions for changelog entries.
- @details Filters `Co-authored-by:` trailers and blank lines, preserves non-bullet lines, strips markdown bullet markers on continuation lines, and collapses consecutive bullet runs with `"; "`. Complexity: O(L). Side effects: none.
- @param desc {str} Parsed commit description text.
- @return {list[str]} Rendered non-empty description lines.
- @satisfies SRS-846

### fn `def _categorize_commit(subject: str) -> tuple[str | None, str]` `priv` (L1111-1132)
- @brief Map one conventional commit message to `(section_title, markdown_entry)`.
- @param subject {str} Raw commit message text.
- @return {tuple[str | None, str]} `(section, entry)` or `(None, "")` when ignored.
- @satisfies SRS-846

### fn `def _extract_release_version(subject: str) -> str | None` `priv` (L1135-1143)
- @brief Extract `<major>.<minor>.<patch>` from a GAlias release marker commit subject.
- @param subject {str} Commit subject line.
- @return {str | None} Extracted semver string or None.
- @satisfies SRS-846, SRS-851

### fn `def _generate_section_for_range(repo_root: Path, title: str, date_s: str, rev_range: str, expected_version: str | None = None,) -> str | None` `priv` (L1146-1185)
- @brief Render one markdown release section for commits in `rev_range`.
- @param repo_root {Path} Absolute repository root.
- @param title {str} Section version heading label or link.
- @param date_s {str} ISO date string.
- @param rev_range {str} Git revision range.
- @param expected_version {str | None} Expected section version.
- @return {str | None} Rendered section text or None when no conventional commits matched.
- @satisfies SRS-846

### fn `def _extract_owner_repo(remote_url: str) -> tuple[str, str] | None` `priv` (L1188-1211)
- @brief Parse `<owner>/<repo>` from SSH or HTTP(S) git remote URLs.
- @param remote_url {str} Raw remote URL string.
- @return {tuple[str, str] | None} `(owner, repo)` tuple or None.
- @satisfies SRS-846

### fn `def _canonical_origin_base(repo_root: Path, master_branch: str) -> str | None` `priv` (L1214-1240)
- @brief Resolve normalized `https://github.com/<owner>/<repo>` base URL from `master` remote.
- @param repo_root {Path} Absolute repository root.
- @param master_branch {str} Configured `master` branch name.
- @return {str | None} Normalized HTTPS repository base URL or None.
- @satisfies SRS-846

### fn `def _origin_compare_url(base_url: str | None, prev_tag: str | None, tag: str,) -> str | None` `priv` (L1243-1260)
- @brief Build compare or tag release URL for changelog headings and `# History`.
- @param base_url {str | None} Canonical repository HTTPS base URL.
- @param prev_tag {str | None} Previous included tag name or None.
- @param tag {str} Target tag name.
- @return {str | None} URL string or None when `base_url` is absent.
- @satisfies SRS-846

### fn `def _build_history_section(base_url: str | None, tags: Sequence[TagInfo],) -> str | None` `priv` (L1263-1290)
- @brief Render the `# History` links footer for all changelog-included tags.
- @param base_url {str | None} Canonical repository HTTPS base URL.
- @param tags {Sequence[TagInfo]} Included release tags in chronological order.
- @return {str | None} Rendered `# History` section or None when `base_url` is absent.
- @satisfies SRS-846

### fn `def generate_changelog_document(repo_root: Path, config: Mapping[str, Any] | None = None, *, include_patch: bool = False, disable_history: bool = False,) -> str` (L1293-1384)
- @brief Generate the complete GAlias-compatible `CHANGELOG.md` document.
- @details Groups conventional commits by minor tags (`patch == 0` and `>= 0.1.0`), optionally prepending the latest patch release after the last minor tag when `include_patch=True`. Flattens multiline continuation bullets, strips `Co-authored-by:` trailers and release marker commits, and appends `# History` release/compare links derived from the configured `master` remote URL. Complexity: O(T + C) over tags and commits. Side effects: read-only git queries.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any] | None} Optional project config supplying `master` branch name.
- @param include_patch {bool} Prepend latest patch release after the last minor tag when True.
- @param disable_history {bool} Omit `# History` footer when True.
- @return {str} Complete newline-terminated `CHANGELOG.md` text.
- @satisfies SRS-846

### fn `def parse_release_args(tokens: Sequence[str]) -> ReleaseOptions` (L1387-1449)
- @brief Parse and validate `cli-usereq release` operands fail-closed.
- @details Accepts `<patch|minor|major> [dev|develop|--dev|--develop] [--include-patch] [--resume]` and `[dev|develop|--dev|--develop] --resume`. Rejects empty operands, unknown options (including removed `--exec`), multiple release levels, duplicate `--resume`, and invalid `--resume` combinations (such as `--resume --include-patch`). Complexity: O(N) over operand tokens. Side effects: none.
- @param tokens {Sequence[str]} Raw release subcommand operand tokens.
- @return {ReleaseOptions} Validated release options.
- @throws {ReleaseError} Raised on any invalid or unsupported argument combination.
- @satisfies SRS-847, SRS-851

### fn `def _resolve_release_script_argv(config: Mapping[str, Any], config_key: str,) -> list[str] | None` `priv` (L1452-1476)
- @brief Tokenize a configured release hook command line with `shlex.split` (`shell=False`).
- @param config {Mapping[str, Any]} Effective project configuration mapping.
- @param config_key {str} Key name (`pre_release_check` or `build_script`).
- @return {list[str] | None} Non-empty argv list, or None when configured value is empty.
- @throws {ReleaseError} Raised when quoting syntax is malformed.
- @satisfies SRS-848, SRS-849

### fn `def _git_status_lines(repo_root: Path) -> list[str]` `priv` (L1479-1494)
- @brief Read raw `git status --porcelain` lines.
- @param repo_root {Path} Absolute repository root.
- @return {list[str]} Porcelain status lines.
- @satisfies SRS-850, SRS-851

### fn `def _has_unstaged_changes(status_lines: Sequence[str]) -> bool` `priv` (L1497-1511)
- @brief Return True when porcelain status lines indicate untracked or unstaged working-tree edits.
- @param status_lines {Sequence[str]} Output lines from `git status --porcelain`.
- @return {bool} True when working tree is dirty.
- @satisfies SRS-850

### fn `def _has_staged_changes(status_lines: Sequence[str]) -> bool` `priv` (L1514-1526)
- @brief Return True when porcelain status lines indicate staged index entries.
- @param status_lines {Sequence[str]} Output lines from `git status --porcelain`.
- @return {bool} True when staging area is non-empty.
- @satisfies SRS-850

### fn `def _ref_exists(repo_root: Path, ref_name: str) -> bool` `priv` (L1529-1543)
- @brief Verify whether a git reference exists locally.
- @param repo_root {Path} Absolute repository root.
- @param ref_name {str} Full git reference path.
- @return {bool} True when the reference exists.
- @satisfies SRS-850, SRS-851

### fn `def _local_branch_exists(repo_root: Path, branch_name: str) -> bool` `priv` (L1546-1548)
- @brief Return True when local branch `refs/heads/<branch_name>` exists.

### fn `def _remote_branch_exists(repo_root: Path, branch_name: str) -> bool` `priv` (L1551-1553)
- @brief Return True when remote-tracking branch `refs/remotes/origin/<branch_name>` exists.

### fn `def _origin_configured(repo_root: Path) -> bool` `priv` (L1556-1563)
- @brief Return True when `origin` appears in `git remote` without network access.
- @param repo_root {Path} Absolute repository root.
- @return {bool} True if remote `origin` is configured.
- @satisfies SRS-850, SRS-851

### fn `def _origin_tracks_release_branches(repo_root: Path, branch_names: Iterable[str],) -> bool` `priv` (L1566-1579)
- @brief Return True when `origin` is configured and tracks at least one release branch.
- @param repo_root {Path} Absolute repository root.
- @param branch_names {Iterable[str]} Configured release branch names (`master`, `develop`).
- @return {bool} True when remote verification and publication apply.
- @satisfies SRS-850, SRS-851

### fn `def _current_branch_name(repo_root: Path) -> str` `priv` (L1582-1593)
- @brief Return active checked-out branch name or raise `ReleaseError` on detached HEAD.
- @param repo_root {Path} Absolute repository root.
- @return {str} Active local branch name.
- @throws {ReleaseError} Raised on detached HEAD or git error.
- @satisfies SRS-850, SRS-851

### fn `def _is_commit_ancestor(repo_root: Path, ancestor_commit: str, descendant_ref: str,) -> bool` `priv` (L1596-1617)
- @brief Check whether `ancestor_commit` is an ancestor of `descendant_ref`.
- @param repo_root {Path} Absolute repository root.
- @param ancestor_commit {str} Candidate ancestor commit hash or ref.
- @param descendant_ref {str} Descendant ref name.
- @return {bool} True if `ancestor_commit` is reachable from `descendant_ref`.
- @satisfies SRS-850, SRS-851

### fn `def _has_remote_branch_updates(repo_root: Path, branch_name: str, remote: str = "origin",) -> bool` `priv` (L1620-1645)
- @brief Return True when `<remote>/<branch_name>` has commits ahead of local `<branch_name>`.
- @param repo_root {Path} Absolute repository root.
- @param branch_name {str} Local branch name.
- @param remote {str} Remote name (default `"origin"`).
- @return {bool} True when remote is ahead of local.
- @satisfies SRS-850

### fn `def _verify_release_remote_state(repo_root: Path, master_branch: str, develop_branch: str,) -> bool` `priv` (L1648-1691)
- @brief Enforce GAlias fail-closed `origin` remote checks with remote-less skip support.
- @param repo_root {Path} Absolute repository root.
- @param master_branch {str} Configured `master` branch name.
- @param develop_branch {str} Configured `develop` branch name.
- @return {bool} True when remote checks ran and publication applies; False when skipped.
- @throws {ReleaseError} Raised on failed remote update, missing remote branch, or pending remote updates.
- @satisfies SRS-850

### fn `def _ensure_release_prerequisites(repo_root: Path, config: Mapping[str, Any],) -> tuple[dict[str, str], bool]` `priv` (L1694-1742)
- @brief Validate local branches, remote sync state, active `work` checkout, and clean tree/index.
- @param repo_root {Path} Absolute repository root.
- @param config {Mapping[str, Any]} Effective project configuration mapping.
- @return {tuple[dict[str, str], bool]} `(branches_map, should_publish)`.
- @throws {ReleaseError} Raised on any unmet prerequisite.
- @satisfies SRS-850

### fn `def _bump_semver_version(current_version: str, level: str) -> str` `priv` (L1745-1771)
- @brief Compute next semantic version for `patch`, `minor`, or `major`.
- @param current_version {str} Current canonical `<major>.<minor>.<patch>` string.
- @param level {str} Bump level (`patch`, `minor`, `major`).
- @return {str} Next semantic version string.
- @throws {ReleaseError} Raised on invalid current version or unsupported level.
- @satisfies SRS-847, SRS-850

### fn `def _run_release_step(level: str, step_name: str, action: Callable[[], Any]) -> Any` `priv` (L1774-1797)
- @brief Execute one labeled release pipeline step with uniform error translation.
- @param level {str} Release level label.
- @param step_name {str} Human-readable step name.
- @param action {Callable[[], Any]} Zero-argument callable executing the step.
- @return {Any} Return value of `action`.
- @throws {ReleaseError | VersionDetectionError} Propagated on step failure.
- @satisfies SRS-848, SRS-849, SRS-850

### fn `def _should_amend_wip_commit(repo_root: Path, develop_branch: str, master_branch: str,) -> tuple[bool, str]` `priv` (L1800-1831)
- @brief Determine whether HEAD is an unmerged local WIP commit eligible for amend.
- @param repo_root {Path} Absolute repository root.
- @param develop_branch {str} Configured `develop` branch name.
- @param master_branch {str} Configured `master` branch name.
- @return {tuple[bool, str]} `(should_amend, reason)`.
- @satisfies SRS-850

### fn `def _create_release_commit(repo_root: Path, target_version: str, develop_branch: str, master_branch: str,) -> None` `priv` (L1834-1868)
- @brief Create the initial release commit honoring GAlias WIP-amend semantics.
- @param repo_root {Path} Absolute repository root.
- @param target_version {str} Target semantic version string.
- @param develop_branch {str} Configured `develop` branch name.
- @param master_branch {str} Configured `master` branch name.
- @return {None} Function return value.
- @throws {ReleaseError} Raised if staging is empty or unstaged changes remain.
- @satisfies SRS-850

### fn `def _push_release_refs(repo_root: Path, level: str, version: str, branch: str, *, include_branch: bool = True, include_tag: bool = False, dev_release: bool = False,) -> None` `priv` (L1871-1923)
- @brief Publish selected release refs once without automatic retries and emit recovery guidance on failure.
- @details Uses `--no-follow-tags` (plus `--atomic` when publishing the tag) with inherited stdio. On push failure preserves all local commits/tags and raises `ReleaseError` naming the exact `cli-usereq release <level> [--dev] --resume` recovery command.
- @param repo_root {Path} Absolute repository root.
- @param level {str} Release level (`patch`, `minor`, `major`).
- @param version {str} Prepared semantic version string.
- @param branch {str} Configured destination branch name.
- @param include_branch {bool} Push branch refspec when True.
- @param include_tag {bool} Push exact release tag atomically when True.
- @param dev_release {bool} Develop-scoped release flag.
- @return {None} Function return value.
- @throws {ReleaseError} Raised when `git push` fails.
- @satisfies SRS-850, SRS-851

### fn `def _print_publication_skipped(level: str, develop_branch: str, master_branch: str,) -> None` `priv` (L1926-1942)
- @brief Print the notice replacing skipped `origin` publication steps on remote-less repos.
- @param level {str} Release level label.
- @param develop_branch {str} Configured `develop` branch name.
- @param master_branch {str} Configured `master` branch name.
- @return {None} Function return value.
- @satisfies SRS-850, SRS-851

### fn `def resume_release_flow(repo_root: Path, config: Mapping[str, Any], *, level: str | None = None, dev_release: bool = False,) -> dict[str, Any]` (L1945-2101)
- @brief Validate an immutable prepared local release and publish only missing remote refs.
- @details Verifies clean tree/index, active release branch checkout, matching release commit on `work` and integrated branch(es), canonical version file parity, and annotated tag `v<version>` peeling to the release commit. When `level` is omitted, infers the level from the prepared semver shape (`patch`/`minor`/`major`); when supplied, verifies exact equality. Inspects `origin` push URL and `ls-remote` state when `origin` tracks release branches, publishes only missing refs without retries, returns to `work`, and prints completion. Complexity: O(F) plus O(1) git queries. Side effects: remote pushes and checkout to `work`.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
- @param level {str | None} Optional expected release level (`patch`, `minor`, `major`).
- @param dev_release {bool} Develop-scoped resume excluding `master` when True.
- @return {dict[str, Any]} Result summary dict (`mode`, `level`, `version`, `dev`, `published`).
- @throws {ReleaseError | VersionDetectionError} Raised on any validation or push failure.
- @satisfies SRS-847, SRS-850, SRS-851

### fn `def run_release(repo_root: Path, config: Mapping[str, Any], options: ReleaseOptions,) -> dict[str, Any]` (L2104-2329)
- @brief Execute the complete GAlias-compatible release pipeline or standalone `--resume`.
- @details Enforces strict GAlias execution order: 1) Non-empty `pre_release_check` runs FIRST (`shlex.split`, `shell=False`, `cwd=repo_root`) before prerequisites and before any repository mutation; empty skips cleanly. 2) Prerequisites gate (local branches, optional `origin` sync/tracking, `work` checkout, clean tree/index). 3) Version bump, `chver`, `git add --all`, release commit (with WIP-amend semantics), temporary annotated tag, `CHANGELOG.md` regeneration, temporary tag deletion. 4) Non-empty `build_script` runs AFTER changelog regeneration and temporary tag deletion and BEFORE staging (`git add --all` when hook ran; `git add CHANGELOG.md` otherwise) and `git commit --amend --no-edit`. 5) Fast-forward integration (`work` -> `develop`, plus `develop` -> `master` unless `dev`), definitive annotated tag `v<version>`, atomic remote push (or remote-less skip notice), return to `work`, and `git describe`. Complexity: O(R * F + C) plus subprocess executions. Side effects: file updates, commits, tags, branch merges, and optional remote pushes.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
- @param options {ReleaseOptions} Validated release options from `parse_release_args`.
- @return {dict[str, Any]} Result summary dict (`mode`, `level`, `version`, `dev`, `published`).
- @throws {ReleaseError | VersionDetectionError} Raised fail-closed on any validation, hook, version, or git error.
- @satisfies SRS-841, SRS-842, SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851

### fn `def _regenerate_changelog() -> None` `priv` (L2199-2205)
- @brief Execute the complete GAlias-compatible release pipeline or standalone `--resume`.
- @details Enforces strict GAlias execution order:
1) Non-empty `pre_release_check` runs FIRST (`shlex.split`, `shell=False`, `cwd=repo_root`)
before prerequisites and before any repository mutation; empty skips cleanly.
2) Prerequisites gate (local branches, optional `origin` sync/tracking, `work` checkout,
clean tree/index).
3) Version bump, `chver`, `git add --all`, release commit (with WIP-amend semantics),
temporary annotated tag, `CHANGELOG.md` regeneration, temporary tag deletion.
4) Non-empty `build_script` runs AFTER changelog regeneration and temporary tag deletion
and BEFORE staging (`git add --all` when hook ran; `git add CHANGELOG.md` otherwise)
and `git commit --amend --no-edit`.
5) Fast-forward integration (`work` -> `develop`, plus `develop` -> `master` unless `dev`),
definitive annotated tag `v<version>`, atomic remote push (or remote-less skip notice),
return to `work`, and `git describe`.
Complexity: O(R * F + C) plus subprocess executions. Side effects: file updates, commits,
tags, branch merges, and optional remote pushes.
- @param repo_root {Path} Absolute git repository root.
- @param config {Mapping[str, Any]} Effective project configuration from `.usereq.conf`.
- @param options {ReleaseOptions} Validated release options from `parse_release_args`.
- @return {dict[str, Any]} Result summary dict (`mode`, `level`, `version`, `dev`, `published`).
- @throws {ReleaseError | VersionDetectionError} Raised fail-closed on any validation, hook,
version, or git error.
- @satisfies SRS-841, SRS-842, SRS-846, SRS-847, SRS-848, SRS-849, SRS-850, SRS-851

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`ReleaseError`|class|pub|114-130|class ReleaseError(Exception)|
|`ReleaseError.__init__`|fn|priv|122-130|def __init__(self, message: str, code: int = 1) -> None|
|`VersionDetectionError`|class|pub|133-139|class VersionDetectionError(ReleaseError)|
|`CommandExecutionError`|class|pub|142-171|class CommandExecutionError(ReleaseError)|
|`CommandExecutionError.__init__`|fn|priv|150-171|def __init__(self, cmd: Sequence[str], returncode: int, s...|
|`TagInfo`|class|pub|175-183|class TagInfo|
|`VersionRuleContext`|class|pub|187-197|class VersionRuleContext|
|`ReleaseOptions`|class|pub|201-210|class ReleaseOptions|
|`_run_checked`|fn|priv|213-257|def _run_checked(cmd: Sequence[str], *, cwd: Path, captur...|
|`_run_git_cmd`|fn|priv|260-281|def _run_git_cmd(args: Sequence[str], *, cwd: Path, input...|
|`_run_git_text`|fn|priv|284-303|def _run_git_text(args: Sequence[str], *, cwd: Path, chec...|
|`resolve_release_context`|fn|pub|306-384|def resolve_release_context(prj_base: Path | None = None,...|
|`normalize_version_rule_pattern`|fn|pub|387-403|def normalize_version_rule_pattern(pattern: str) -> str|
|`split_negation_pattern`|fn|pub|406-419|def split_negation_pattern(pattern: str) -> tuple[bool, str]|
|`compile_gitignore_pattern`|fn|pub|422-506|def compile_gitignore_pattern(normalized_pattern: str) ->...|
|`match_gitignore_pattern`|fn|pub|509-522|def match_gitignore_pattern(normalized_pattern: str, rela...|
|`_is_version_path_excluded`|fn|priv|525-532|def _is_version_path_excluded(relative_path: str) -> bool|
|`_load_version_rules`|fn|priv|535-557|def _load_version_rules(config: Mapping[str, Any]) -> lis...|
|`_build_version_file_inventory`|fn|priv|560-591|def _build_version_file_inventory(repo_root: Path) -> lis...|
|`_prepare_version_rule_contexts`|fn|priv|594-662|def _prepare_version_rule_contexts(repo_root: Path, rules...|
|`_iter_versions_in_text`|fn|priv|665-682|def _iter_versions_in_text(text: str, compiled_regex: re....|
|`_read_version_file_text`|fn|priv|685-710|def _read_version_file_text(file_path: Path, text_cache: ...|
|`_determine_canonical_version`|fn|priv|713-777|def _determine_canonical_version(repo_root: Path, rules: ...|
|`parse_semver_tuple`|fn|pub|780-790|def parse_semver_tuple(text: str) -> tuple[int, int, int]...|
|`_replace_versions_in_text`|fn|priv|793-818|def _replace_versions_in_text(text: str, compiled_regex: ...|
|`run_ver`|fn|pub|821-856|def run_ver(repo_root: Path, config: Mapping[str, Any], *...|
|`run_chver`|fn|pub|859-970|def run_chver(repo_root: Path, config: Mapping[str, Any],...|
|`_is_minor_release_tag`|fn|priv|973-984|def _is_minor_release_tag(tag_name: str) -> bool|
|`_latest_patch_tag_after`|fn|priv|987-1007|def _latest_patch_tag_after(all_tags: Sequence[TagInfo], ...|
|`_list_tags_sorted_by_date`|fn|priv|1010-1036|def _list_tags_sorted_by_date(repo_root: Path) -> list[Ta...|
|`_git_log_messages`|fn|priv|1039-1054|def _git_log_messages(repo_root: Path, rev_range: str) ->...|
|`_parse_conventional_commit`|fn|priv|1057-1075|def _parse_conventional_commit(message: str,) -> tuple[st...|
|`_format_changelog_description`|fn|priv|1078-1108|def _format_changelog_description(desc: str) -> list[str]|
|`_categorize_commit`|fn|priv|1111-1132|def _categorize_commit(subject: str) -> tuple[str | None,...|
|`_extract_release_version`|fn|priv|1135-1143|def _extract_release_version(subject: str) -> str | None|
|`_generate_section_for_range`|fn|priv|1146-1185|def _generate_section_for_range(repo_root: Path, title: s...|
|`_extract_owner_repo`|fn|priv|1188-1211|def _extract_owner_repo(remote_url: str) -> tuple[str, st...|
|`_canonical_origin_base`|fn|priv|1214-1240|def _canonical_origin_base(repo_root: Path, master_branch...|
|`_origin_compare_url`|fn|priv|1243-1260|def _origin_compare_url(base_url: str | None, prev_tag: s...|
|`_build_history_section`|fn|priv|1263-1290|def _build_history_section(base_url: str | None, tags: Se...|
|`generate_changelog_document`|fn|pub|1293-1384|def generate_changelog_document(repo_root: Path, config: ...|
|`parse_release_args`|fn|pub|1387-1449|def parse_release_args(tokens: Sequence[str]) -> ReleaseO...|
|`_resolve_release_script_argv`|fn|priv|1452-1476|def _resolve_release_script_argv(config: Mapping[str, Any...|
|`_git_status_lines`|fn|priv|1479-1494|def _git_status_lines(repo_root: Path) -> list[str]|
|`_has_unstaged_changes`|fn|priv|1497-1511|def _has_unstaged_changes(status_lines: Sequence[str]) ->...|
|`_has_staged_changes`|fn|priv|1514-1526|def _has_staged_changes(status_lines: Sequence[str]) -> bool|
|`_ref_exists`|fn|priv|1529-1543|def _ref_exists(repo_root: Path, ref_name: str) -> bool|
|`_local_branch_exists`|fn|priv|1546-1548|def _local_branch_exists(repo_root: Path, branch_name: st...|
|`_remote_branch_exists`|fn|priv|1551-1553|def _remote_branch_exists(repo_root: Path, branch_name: s...|
|`_origin_configured`|fn|priv|1556-1563|def _origin_configured(repo_root: Path) -> bool|
|`_origin_tracks_release_branches`|fn|priv|1566-1579|def _origin_tracks_release_branches(repo_root: Path, bran...|
|`_current_branch_name`|fn|priv|1582-1593|def _current_branch_name(repo_root: Path) -> str|
|`_is_commit_ancestor`|fn|priv|1596-1617|def _is_commit_ancestor(repo_root: Path, ancestor_commit:...|
|`_has_remote_branch_updates`|fn|priv|1620-1645|def _has_remote_branch_updates(repo_root: Path, branch_na...|
|`_verify_release_remote_state`|fn|priv|1648-1691|def _verify_release_remote_state(repo_root: Path, master_...|
|`_ensure_release_prerequisites`|fn|priv|1694-1742|def _ensure_release_prerequisites(repo_root: Path, config...|
|`_bump_semver_version`|fn|priv|1745-1771|def _bump_semver_version(current_version: str, level: str...|
|`_run_release_step`|fn|priv|1774-1797|def _run_release_step(level: str, step_name: str, action:...|
|`_should_amend_wip_commit`|fn|priv|1800-1831|def _should_amend_wip_commit(repo_root: Path, develop_bra...|
|`_create_release_commit`|fn|priv|1834-1868|def _create_release_commit(repo_root: Path, target_versio...|
|`_push_release_refs`|fn|priv|1871-1923|def _push_release_refs(repo_root: Path, level: str, versi...|
|`_print_publication_skipped`|fn|priv|1926-1942|def _print_publication_skipped(level: str, develop_branch...|
|`resume_release_flow`|fn|pub|1945-2101|def resume_release_flow(repo_root: Path, config: Mapping[...|
|`run_release`|fn|pub|2104-2329|def run_release(repo_root: Path, config: Mapping[str, Any...|
|`_regenerate_changelog`|fn|priv|2199-2205|def _regenerate_changelog() -> None|


---

# skill_render.py | Python | 338L | 10 symbols | 6 imports | 12 comments
> Path: `src/usereq/skill_render.py`

## Imports
```
from __future__ import annotations
import re
from collections.abc import Mapping
from pathlib import Path
import yaml
from usereq import archive_check, srs_tools
```

## Definitions

### fn `def extract_frontmatter_entry(frontmatter: str, key: str) -> str` (L17-46)
- @brief Extract the verbatim text block of one top-level front matter entry.
- @details Scans `frontmatter` line by line for the first line whose leading token equals `key` at column zero (`^<key>\\s*:`), so a key nested inside another mapping never matches. The block spans the matched line plus every following line that is blank or indentation-prefixed (the nested mapping body); trailing blank lines are dropped, so a `version: "0.39.0"` scalar and a `compatibility:` mapping block both return as written in the prompt (SRS-752, SRS-753). Complexity: O(L) over L front matter lines. Side effects: none (pure text extraction).
- @param frontmatter {str} YAML front matter text without the `---` delimiters.
- @param key {str} Top-level entry key such as `version` or `compatibility`.
- @return {str} Verbatim entry block without a trailing newline; empty string when the top-level key is absent (SRS-754).
- @satisfies SRS-752, SRS-753, SRS-754

### fn `def extract_skill_description(frontmatter: str) -> str` (L49-67)
- @brief Extracts the skill description from YAML front matter as a single YAML-safe line.
- @details Parses the YAML front matter and prefers the `description` field (which carries the `.usereq.conf` activation guard), falling back to `usage` when `description` is absent. All whitespace is normalized to a single line. Returns an empty string if neither is present.
- @param[in] frontmatter str -- YAML front matter text (without the leading/trailing `---` delimiters).
- @return str -- Single-line description text; empty string if absent.
- @satisfies SRS-809

### fn `def yaml_double_quote_escape(value: str) -> str` (L70-77)
- @brief Minimal escape for a double-quoted string in YAML.
- @details Implements the yaml_double_quote_escape function behavior with deterministic control flow.
- @param value Input parameter `value`.
- @return {str} Function return value.

### fn `def apply_replacements(text: str, replacements: Mapping[str, str]) -> str` (L80-90)
- @brief Returns text with token replacements applied.
- @details Implements the apply_replacements function behavior with deterministic control flow.
- @param text Input parameter `text`.
- @param replacements Input parameter `replacements`.
- @return {str} Function return value.

### fn `def referenced_templates(text: str) -> list[str]` (L112-119)
- @brief Extract both installation-time and runtime template references.
- @param text {str} Source Markdown.
- @return {list[str]} Sorted unique authoring template names.
- @satisfies SRS-824, SRS-825, PRM-109

### fn `def load_protocol(root: Path) -> tuple[bytes, str]` (L122-188)
- @brief Validate one protocol and nest its headings under the role section.
- @details Use the same read for the catalog digest and embedded rules.
- @param root {Path} Catalog resource root.
- @return {tuple[bytes, str]} Original bytes and nested Markdown.
- @throws OSError If the resource cannot be read.
- @throws ValueError On unsafe, incomplete or incompatible protocol input.
- @satisfies SRS-820, SRS-857, PRM-155, PRM-166

### fn `def _check_prompt_structure(stem: str, body: str) -> int` `priv` (L191-232)
- @brief Locate the end of the unique role section before any output contract.
- @param stem {str} Prompt stem.
- @param body {str} Prompt Markdown.
- @return {int} Insertion offset of the embedded protocol.
- @throws ValueError On ambiguous boundaries or missing input slot.
- @satisfies SRS-095, SRS-857, PRM-160, PRM-397, PRM-422

### class `class _PromptLoader(yaml.SafeLoader)` : yaml.SafeLoader `priv` (L235-251)
- @brief Reject ambiguous YAML keys before copying verbatim blocks.
- @satisfies SRS-857
- fn `def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict` (L240-251)
  - @brief Reject ambiguous YAML keys before copying verbatim blocks.
  - @brief Require unique string keys in each mapping.
  - @satisfies SRS-857
  - @satisfies SRS-857

### fn `def render_skill(stem: str, frontmatter: str, body: str, replacements: Mapping[str, str], protocol: str, cli_version: str,) -> str` (L254-338)
- @brief Compose one provider-independent skill without filesystem access.
- @param stem {str} Prompt filename stem.
- @param frontmatter {str} Prompt YAML without delimiters.
- @param body {str} Source body with installation tokens.
- @param replacements {Mapping[str, str]} Installation substitutions.
- @param protocol {str} Validated, nested protocol Markdown.
- @param cli_version {str} Expected CLI compatibility version.
- @return {str} Complete skill, including one trailing argument slot.
- @throws yaml.YAMLError On invalid YAML.
- @throws ValueError On incompatible metadata or malformed composition.
- @satisfies SRS-095, SRS-752, SRS-753, SRS-754, SRS-809, SRS-821, SRS-857

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`extract_frontmatter_entry`|fn|pub|17-46|def extract_frontmatter_entry(frontmatter: str, key: str)...|
|`extract_skill_description`|fn|pub|49-67|def extract_skill_description(frontmatter: str) -> str|
|`yaml_double_quote_escape`|fn|pub|70-77|def yaml_double_quote_escape(value: str) -> str|
|`apply_replacements`|fn|pub|80-90|def apply_replacements(text: str, replacements: Mapping[s...|
|`referenced_templates`|fn|pub|112-119|def referenced_templates(text: str) -> list[str]|
|`load_protocol`|fn|pub|122-188|def load_protocol(root: Path) -> tuple[bytes, str]|
|`_check_prompt_structure`|fn|priv|191-232|def _check_prompt_structure(stem: str, body: str) -> int|
|`_PromptLoader`|class|priv|235-251|class _PromptLoader(yaml.SafeLoader)|
|`_PromptLoader.construct_mapping`|fn|pub|240-251|def construct_mapping(self, node: yaml.MappingNode, deep:...|
|`render_skill`|fn|pub|254-338|def render_skill(stem: str, frontmatter: str, body: str, ...|


---

# source_analyzer.py | Python | 3069L | 68 symbols | 11 imports | 148 comments
> Path: `src/usereq/source_analyzer.py`
- @brief Multi-language source code analyzer.
- @details Inspired by tree-sitter, this module analyzes source files across multiple programming languages, extracting: - Definitions of functions, methods, classes, structs, enums, traits, interfaces, modules, components and other constructs - Comments (single-line and multi-line) in language-specific syntax - A structured listing of the entire file with line number prefixes

## Imports
```
import argparse
import ast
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

### class `class ElementType(Enum)` : Enum (L24-54)
- @brief Element types recognized in source code.
- @details Enumeration of all supported syntactic constructs across languages.
- var `FUNCTION = auto()` (L28)
  - @brief Element types recognized in source code.
  - @details Enumeration of all supported syntactic constructs across languages.
- var `METHOD = auto()` (L29)
- var `CLASS = auto()` (L30)
- var `STRUCT = auto()` (L31)
- var `ENUM = auto()` (L32)
- var `TRAIT = auto()` (L33)
- var `INTERFACE = auto()` (L34)
- var `MODULE = auto()` (L35)
- var `IMPL = auto()` (L36)
- var `MACRO = auto()` (L37)
- var `CONSTANT = auto()` (L38)
- var `VARIABLE = auto()` (L39)
- var `TYPE_ALIAS = auto()` (L40)
- var `IMPORT = auto()` (L41)
- var `DECORATOR = auto()` (L42)
- var `COMMENT_SINGLE = auto()` (L43)
- var `COMMENT_MULTI = auto()` (L44)
- var `COMPONENT = auto()` (L45)
- var `PROTOCOL = auto()` (L46)
- var `EXTENSION = auto()` (L47)
- var `UNION = auto()` (L48)
- var `NAMESPACE = auto()` (L49)
- var `PROPERTY = auto()` (L50)
- var `SIGNAL = auto()` (L51)
- var `TYPEDEF = auto()` (L52)
- var `PACKAGE = auto()` (L53)
- var `TASK = auto()` (L54)

### class `class SourceElement` `@dataclass` (L58-118)
- @brief Element found in source file.
- @details Data class representing a single extracted code construct with its metadata.
- fn `def type_label(self) -> str` (L84-118)
  - @brief Return the normalized printable label for element_type.
  - @details Maps internal ElementType enum to a string representation for reporting.
  - @return Stable uppercase label used in markdown rendering output.

### class `class LanguageSpec` `@dataclass` (L122-131)
- @brief Language recognition pattern specification.
- @details Holds regex patterns and configuration for parsing a specific programming language.

### fn `def build_language_specs() -> dict` (L134-818)
- @brief Build specifications for all supported languages.
- @details Implements the build_language_specs function behavior with deterministic control flow.
- @return {dict} Function return value.

### class `class SourceAnalyzer` (L821-2339)
- @brief Multi-language source file analyzer.
- @details Analyzes a source file identifying definitions, comments and constructs for the specified language. Produces structured output with line numbers, inspired by tree-sitter tags functionality.
- fn `def __init__(self)` `priv` (L826-832)
  - @brief Multi-language source file analyzer.
  - @brief Initialize analyzer state with language specifications.
  - @details Analyzes a source file identifying definitions, comments and constructs for the specified language. Produces structured output with line numbers, inspired by tree-sitter tags functionality.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @return {None} Function return value.
- fn `def get_supported_languages(self) -> list` (L834-846)
  - @brief Return list of supported languages (without aliases).
  - @details Implements the get_supported_languages function behavior with deterministic control flow.
  - @return Sorted list of unique language identifiers.
- fn `def analyze(self, filepath: str, language: str) -> list` (L848-1057)
  - @brief Analyze a source file and return the list of SourceElement found.
  - @details Reads file content, detects single/multi-line comments, and matches regex patterns for definitions.
  - @param filepath Path to the source file.
  - @param language Language identifier.
  - @return List of SourceElement instances.
  - @throws ValueError If language is not supported.
- fn `def _in_string_context(self, line: str, pos: int, spec: LanguageSpec) -> bool` `priv` (L1059-1114)
  - @brief Check if position pos is inside a string literal.
  - @details Implements the _in_string_context function behavior with deterministic control flow.
  - @param line The line of code.
  - @param pos The column index.
  - @param spec The LanguageSpec instance.
  - @return True if pos is within a string.
- fn `def _find_comment(self, line: str, spec: LanguageSpec) -> int | None` `priv` (L1116-1175)
  - @brief Find position of single-line comment, ignoring strings.
  - @details Implements the _find_comment function behavior with deterministic control flow.
  - @param line The line of code.
  - @param spec The LanguageSpec instance.
  - @return Column index of comment start, or None.
- fn `def _find_block_end(self, lines: list, start_idx: int, language: str, first_line: str) -> int` `priv` (L1177-1352)
  - @brief Find the end of a block (function, class, struct, etc.).
  - @details Returns the 1-based index of the final line of the block. Handles multiline Python signatures, string/comment-aware brace counting (including Shell and Perl), Elixir single-line `do:` defs, and removes artificial small line-count caps.
  - @param lines List of all file lines.
  - @param start_idx Index of the start line.
  - @param language Language identifier.
  - @param first_line Content of the start line.
  - @return 1-based index of the end line.
- fn `def _strip_hdl_line_for_keywords(self, line: str, in_block_comment: bool) -> tuple[str, bool]` `priv` (L1354-1403)
  - @brief Strip `//`, `/* ... */` comments and double-quoted strings from an HDL line.
  - @details Deliberately does NOT treat apostrophes `'` as string delimiters so Verilog/SystemVerilog numeric literals (`1'b0`, `8'hFF`, `'0`) and casts (`type'(expr)`) never obscure keywords or comments (SRS-833, SRS-834).
  - @param line Raw source line without trailing newline.
  - @param in_block_comment Whether a `/*` block comment is open entering this line.
  - @return Tuple `(code_only_text, next_in_block_comment)`.
  - @satisfies SRS-833, SRS-834
- fn `def _find_hdl_block_end(self, lines: list, start_idx: int, first_line: str, max_scan: int) -> int` `priv` (L1405-1484)
  - @brief Find the closing line of a Verilog/SystemVerilog keyword-delimited block.
  - @details Tracks nesting for `module`/`macromodule`..`endmodule`, `interface`..`endinterface`, `package`..`endpackage`, `class`..`endclass`, `function`..`endfunction`, `task`..`endtask`, `generate`..`endgenerate`, and `begin`..`end` while ignoring `//` and `/* ... */` comments and double-quoted strings (leaving apostrophes `'` unquoted per SRS-833). Forward declarations (`extern function`/`extern task`, `pure virtual`, `typedef class`) terminate on their declaration line.
  - @param lines List of all file lines.
  - @param start_idx 0-based index of the block header line.
  - @param first_line Content of the block header line.
  - @param max_scan Maximum lines to scan.
  - @return 1-based line number of the block end.
  - @satisfies SRS-833, SRS-834
- fn `def _strip_vhdl_line_for_keywords(self, line: str, in_block_comment: bool) -> tuple[str, bool]` `priv` (L1486-1548)
  - @brief Strip `--`, `/* ... */` comments, double-quoted strings, extended identifiers, and character literals from a VHDL line.
  - @details Leaves apostrophe tick attributes (`clk'event`, `sig'range`) unquoted while masking single-character literals (`'0'`, `'1'`) and doubled `""` quotes inside strings (SRS-853, SRS-854).
  - @param line {str} Raw VHDL source line without trailing newline.
  - @param in_block_comment {bool} True when entering this line inside a `/* ... */` block comment.
  - @return {tuple[str, bool]} Tuple `(code_only_text, next_in_block_comment)`.
  - @satisfies SRS-853, SRS-854
- fn `def _find_vhdl_block_end(self, lines: list, start_idx: int, elem_type: ElementType | None = None, max_scan: int = 5000,) -> int` `priv` (L1550-1718)
  - @brief Find the inclusive 1-based end line of a VHDL keyword-delimited or enumeration block.
  - @details Tracks nested VHDL blocks (`entity`, `architecture`, `package [body]`, `configuration`, `component`, `function`, `procedure`, `process`, `generate`, `record`, `protected`, `if ... then`, `case ... is`, `loop`, and `configuration` `for ... end for;`), distinguishes subprogram declarations ending in `;` from bodies opening with `is`, ignores `entity work.foo` instantiations, and scans multi-line enumerations to `);` (SRS-853, SRS-854).
  - @param lines {list} List of all file lines.
  - @param start_idx {int} 0-based index of the block start line.
  - @param elem_type {ElementType | None} Optional ElementType of the starting construct.
  - @param max_scan {int} Maximum lines to scan.
  - @return {int} 1-based inclusive line number of the block end.
  - @satisfies SRS-853, SRS-854
- fn `def enrich(self, elements: list, language: str, filepath: str | None = None) -> list` (L1722-1741)
  - @brief Enrich elements with signatures, hierarchy, visibility, inheritance.
  - @details Call after analyze() to add metadata for LLM-optimized markdown output. Modifies elements in-place and returns them. If filepath is provided, also extracts body comments and exit points.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @param filepath Input parameter `filepath`.
  - @return {list} Function return value.
- fn `def _clean_names(self, elements: list, language: str)` `priv` (L1743-1777)
  - @brief Extract clean identifiers from name fields.
  - @details Due to regex group nesting, name may contain the full match expression (e.g. 'class MyClass:' instead of 'MyClass'). This method extracts the actual identifier.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @return {None} Function return value.
- fn `def _extract_signatures(self, elements: list, language: str, filepath: str | None = None,)` `priv` (L1779-1840)
  - @brief Extract clean single-line or normalized multiline signatures from element extracts.
  - @details Assembles multiline function/class headers up to the opening body delimiter (`:` or `{`) when source lines are available, preventing truncated signatures such as `def foo(`.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @param filepath Optional source file path used to reconstruct complete multiline signatures.
  - @return {None} Function return value.
- fn `def _detect_hierarchy(self, elements: list)` `priv` (L1842-1881)
  - @brief Detect parent-child relationships between elements.
  - @details Containers (class, struct, module, etc.) remain at depth=0. Non-container elements inside containers get depth=1 and parent_name set.
  - @param elements Input parameter `elements`.
  - @return {None} Function return value.
- fn `def _extract_visibility(self, elements: list, language: str)` `priv` (L1883-1899)
  - @brief Extract visibility/access modifiers from elements.
  - @details Implements the _extract_visibility function behavior with deterministic control flow.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @return {None} Function return value.
- fn `def _parse_visibility(self, sig: str, name: str | None, language: str) -> str | None` `priv` (L1901-1951)
  - @brief Parse visibility modifier from a signature line.
  - @details Implements the _parse_visibility function behavior with deterministic control flow.
  - @param sig Input parameter `sig`.
  - @param name Input parameter `name`.
  - @param language Input parameter `language`.
  - @return {Optional[str]} Function return value.
- fn `def _extract_inheritance(self, elements: list, language: str)` `priv` (L1953-1968)
  - @brief Extract inheritance/implementation info from class-like elements.
  - @details Implements the _extract_inheritance function behavior with deterministic control flow.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @return {None} Function return value.
- fn `def _parse_inheritance(self, first_line: str, language: str) -> str | None` `priv` (L1970-2003)
  - @brief Parse inheritance info from a class/struct declaration line.
  - @details Implements the _parse_inheritance function behavior with deterministic control flow.
  - @param first_line Input parameter `first_line`.
  - @param language Input parameter `language`.
  - @return {Optional[str]} Function return value.
- fn `def _extract_body_annotations(self, elements: list, language: str, filepath: str)` `priv` (L2012-2137)
  - @brief Extract comments and exit points from within function/class bodies.
  - @details Reads the source file and scans each definition's line range for: - Single-line comments (# or // etc.) - Multi-line comments (docstrings, /* */ blocks) - Exit points (return, yield, raise, throw, panic!, sys.exit) Populates body_comments and exit_points on each element.
  - @param elements Input parameter `elements`.
  - @param language Input parameter `language`.
  - @param filepath Input parameter `filepath`.
  - @return {None} Function return value.
- fn `def _extract_doxygen_fields(self, elements: list)` `priv` (L2139-2311)
  - @brief Extract Doxygen tag fields from associated documentation comments.
  - @details For each non-comment element, resolves the nearest associated documentation comment using language-agnostic adjacency rules: same-line postfix comment (`//!<`, `#!<`, `/**<`), nearest preceding standalone comment block within two lines, or nearest following postfix standalone comment within two lines. When the nearest preceding match is a standalone comment, contiguous preceding standalone comments are merged into one logical block before parsing so multi-line tag sets split across `#`/`//` lines are preserved. Parsed fields are stored in element.doxygen_fields.
  - @param elements Input parameter `elements`.
  - @return {None} Function return value.
- fn `def _is_file_level_comment(comment) -> bool` `priv` (L2166-2193)
  - @brief Extract Doxygen tag fields from associated documentation comments.
  - @brief Detect whether a comment block is file-scoped Doxygen metadata.
  - @details For each non-comment element, resolves the nearest associated documentation comment using language-agnostic adjacency rules: same-line postfix comment (`//!<`, `#!<`, `/**<`), nearest preceding standalone comment block within two lines, or nearest following postfix standalone comment within two lines. When the nearest preceding match is a standalone comment, contiguous preceding standalone comments are merged into one logical block before parsing so multi-line tag sets split across `#`/`//` lines are preserved. Parsed fields are stored in element.doxygen_fields.
  - @details Resolves canonical text from `comment_source` or fallback `extract` and checks for a standalone `@file` or `\\file` tag token; for contiguous `--` single-line comments, also checks preceding lines in the same block so multi-line VHDL file headers never bind to the first declaration.
  - @param elements Input parameter `elements`.
  - @param comment {SourceElement} Candidate comment element.
  - @return {None} Function return value.
  - @return {bool} True when the comment declares file-level metadata and must not be bound to a symbol.
- fn `def _has_blocking_element(comment, elem=elem) -> bool` `priv` (L2218-2239)
  - @brief Validate that no non-comment construct exists between comment and target symbol.
  - @details Evaluates direct-span and overlap-span blockers in `non_comment_elements`; returns True when any unrelated construct occupies the interval between `comment.line_end` and `elem.line_start`.
  - @param comment {SourceElement} Candidate preceding comment element.
  - @param elem {SourceElement} Target construct bound at definition time via default argument so the closure never reads a stale loop variable.
  - @return {bool} True when association must be rejected due to an intervening non-comment element.
- fn `def _is_postfix_doxygen_comment(comment_text: str) -> bool` `priv` (L2314-2322)
  - @brief Detect whether a comment uses postfix Doxygen association markers.
  - @details Returns True for comment prefixes that explicitly bind documentation to a preceding construct, including variants like `#!<`, `//!<`, `///<`, `/*!<`, and `/**<`.
  - @param comment_text Raw extracted comment text.
  - @return True when the comment text starts with a supported postfix marker; otherwise False.
- fn `def _clean_comment_line(text: str, spec) -> str` `priv` (L2325-2339)
  - @brief Strip comment markers from a single line of comment text.
  - @details Implements the _clean_comment_line function behavior with deterministic control flow.
  - @param text Input parameter `text`.
  - @param spec Input parameter `spec`.
  - @return {str} Function return value.

### fn `def _md_loc(elem) -> str` `priv` (L2342-2351)
- @brief Format element location compactly for markdown.
- @details Implements the _md_loc function behavior with deterministic control flow.
- @param elem Input parameter `elem`.
- @return {str} Function return value.

### fn `def _md_kind(elem) -> str` `priv` (L2354-2386)
- @brief Short kind label for markdown output.
- @details Implements the _md_kind function behavior with deterministic control flow.
- @param elem Input parameter `elem`.
- @return {str} Function return value.

### fn `def _extract_comment_text(comment_elem, max_length: int = 0) -> str` `priv` (L2389-2413)
- @brief Extract clean text content from a comment element.
- @details Args: comment_elem: SourceElement with comment content max_length: if >0, truncate to this length. 0 = no truncation.
- @param comment_elem Input parameter `comment_elem`.
- @param max_length Input parameter `max_length`.
- @return {str} Function return value.

### fn `def _extract_comment_lines(comment_elem) -> list` `priv` (L2416-2434)
- @brief Extract clean text lines from a multi-line comment (preserving structure).
- @details Implements the _extract_comment_lines function behavior with deterministic control flow.
- @param comment_elem Input parameter `comment_elem`.
- @return {list} Function return value.

### fn `def _build_comment_maps(elements: list) -> tuple` `priv` (L2437-2498)
- @brief Build maps that associate comments with their adjacent definitions.
- @details Returns: - doc_for_def: dict mapping def line_start -> list of comment texts (comments immediately preceding a definition) - standalone_comments: list of comment elements not attached to defs - file_description: text from the first comment block (file-level docs)
- @param elements Input parameter `elements`.
- @return {tuple} Function return value.

### fn `def _render_body_annotations(out: list, elem, indent: str = "", exclude_ranges: list | None = None)` `priv` (L2501-2556)
- @brief Render body comments and exit points for a definition element.
- @details Merges body_comments and exit_points in line-number order, outputting each as L<N>> text. When both a comment and exit point exist on the same line, merges them as: L<N>> `return` — comment text. Skips annotations within exclude_ranges.
- @param out Input parameter `out`.
- @param elem Input parameter `elem`.
- @param indent Input parameter `indent`.
- @param exclude_ranges Input parameter `exclude_ranges`.
- @return {None} Function return value.

### fn `def _merge_doxygen_fields(base_fields: dict[str, list[str]], extra_fields: dict[str, list[str]],) -> dict[str, list[str]]` `priv` (L2559-2574)
- @brief Merge Doxygen field dictionaries preserving per-tag value order.
- @details Implements the _merge_doxygen_fields function behavior with deterministic control flow.
- @param base_fields Destination dictionary mutated in place.
- @param extra_fields Source dictionary containing additional tag values.
- @return Updated destination dictionary.

### fn `def _collect_element_doxygen_fields(elem) -> dict[str, list[str]]` `priv` (L2577-2603)
- @brief Aggregate construct Doxygen fields from associated and body comments.
- @details Uses canonical `elem.doxygen_fields` from `SourceAnalyzer.enrich()` and merges only body comments located at construct start (first 3 lines) to retain docstring-style Doxygen blocks while avoiding internal-body duplication.
- @param elem SourceElement containing optional `doxygen_fields` and `body_comments`.
- @return Dictionary of normalized Doxygen tags to ordered value lists.

### fn `def _collect_file_level_doxygen_fields(elements: list) -> dict[str, list[str]]` `priv` (L2606-2645)
- @brief Extract file-level Doxygen fields from the first `@file` documentation block.
- @details Scans non-inline comment elements in source order and selects the first comment containing `@file` or `\\file`, then parses the full comment text through `parse_doxygen_comment()`.
- @param elements Parsed SourceElement list for one source file.
- @return Parsed Doxygen fields from the file-level documentation block; empty dictionary if not found.

### fn `def format_markdown(elements: list, filepath: str, language: str, spec_name: str, total_lines: int, include_legacy_annotations: bool = True,) -> str` (L2648-2945)
- @brief Format analysis as compact Markdown optimized for LLM agent consumption.
- @details Produces token-efficient output with: - File header with language, line count, element summary, and optional file description - Imports in a code block - Hierarchical definitions enriched with ordered Doxygen field bullets when available - Optional legacy comment/exit traces when include_legacy_annotations is enabled - Symbol index table for quick reference by line number.
- @param elements Parsed and optionally enriched SourceElement list.
- @param filepath Absolute or relative source file path.
- @param language Normalized source language key.
- @param spec_name Display language name from LanguageSpec.
- @param total_lines Total source file line count.
- @param include_legacy_annotations Enable legacy L<n>> comment/exit traces and standalone comments section.
- @return Markdown payload for one analyzed file.

### fn `def main()` (L2948-3065)
- @brief Execute the standalone source analyzer CLI command.
- @details Implements the main function behavior with deterministic control flow.
- @return {None} Function return value.

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`ElementType`|class|pub|24-54|class ElementType(Enum)|
|`ElementType.FUNCTION`|var|pub|28||
|`ElementType.METHOD`|var|pub|29||
|`ElementType.CLASS`|var|pub|30||
|`ElementType.STRUCT`|var|pub|31||
|`ElementType.ENUM`|var|pub|32||
|`ElementType.TRAIT`|var|pub|33||
|`ElementType.INTERFACE`|var|pub|34||
|`ElementType.MODULE`|var|pub|35||
|`ElementType.IMPL`|var|pub|36||
|`ElementType.MACRO`|var|pub|37||
|`ElementType.CONSTANT`|var|pub|38||
|`ElementType.VARIABLE`|var|pub|39||
|`ElementType.TYPE_ALIAS`|var|pub|40||
|`ElementType.IMPORT`|var|pub|41||
|`ElementType.DECORATOR`|var|pub|42||
|`ElementType.COMMENT_SINGLE`|var|pub|43||
|`ElementType.COMMENT_MULTI`|var|pub|44||
|`ElementType.COMPONENT`|var|pub|45||
|`ElementType.PROTOCOL`|var|pub|46||
|`ElementType.EXTENSION`|var|pub|47||
|`ElementType.UNION`|var|pub|48||
|`ElementType.NAMESPACE`|var|pub|49||
|`ElementType.PROPERTY`|var|pub|50||
|`ElementType.SIGNAL`|var|pub|51||
|`ElementType.TYPEDEF`|var|pub|52||
|`ElementType.PACKAGE`|var|pub|53||
|`ElementType.TASK`|var|pub|54||
|`SourceElement`|class|pub|58-118|class SourceElement|
|`SourceElement.type_label`|fn|pub|84-118|def type_label(self) -> str|
|`LanguageSpec`|class|pub|122-131|class LanguageSpec|
|`build_language_specs`|fn|pub|134-818|def build_language_specs() -> dict|
|`SourceAnalyzer`|class|pub|821-2339|class SourceAnalyzer|
|`SourceAnalyzer.__init__`|fn|priv|826-832|def __init__(self)|
|`SourceAnalyzer.get_supported_languages`|fn|pub|834-846|def get_supported_languages(self) -> list|
|`SourceAnalyzer.analyze`|fn|pub|848-1057|def analyze(self, filepath: str, language: str) -> list|
|`SourceAnalyzer._in_string_context`|fn|priv|1059-1114|def _in_string_context(self, line: str, pos: int, spec: L...|
|`SourceAnalyzer._find_comment`|fn|priv|1116-1175|def _find_comment(self, line: str, spec: LanguageSpec) ->...|
|`SourceAnalyzer._find_block_end`|fn|priv|1177-1352|def _find_block_end(self, lines: list, start_idx: int, la...|
|`SourceAnalyzer._strip_hdl_line_for_keywords`|fn|priv|1354-1403|def _strip_hdl_line_for_keywords(self, line: str, in_bloc...|
|`SourceAnalyzer._find_hdl_block_end`|fn|priv|1405-1484|def _find_hdl_block_end(self, lines: list, start_idx: int...|
|`SourceAnalyzer._strip_vhdl_line_for_keywords`|fn|priv|1486-1548|def _strip_vhdl_line_for_keywords(self, line: str, in_blo...|
|`SourceAnalyzer._find_vhdl_block_end`|fn|priv|1550-1718|def _find_vhdl_block_end(self, lines: list, start_idx: in...|
|`SourceAnalyzer.enrich`|fn|pub|1722-1741|def enrich(self, elements: list, language: str, filepath:...|
|`SourceAnalyzer._clean_names`|fn|priv|1743-1777|def _clean_names(self, elements: list, language: str)|
|`SourceAnalyzer._extract_signatures`|fn|priv|1779-1840|def _extract_signatures(self, elements: list, language: s...|
|`SourceAnalyzer._detect_hierarchy`|fn|priv|1842-1881|def _detect_hierarchy(self, elements: list)|
|`SourceAnalyzer._extract_visibility`|fn|priv|1883-1899|def _extract_visibility(self, elements: list, language: str)|
|`SourceAnalyzer._parse_visibility`|fn|priv|1901-1951|def _parse_visibility(self, sig: str, name: str | None, l...|
|`SourceAnalyzer._extract_inheritance`|fn|priv|1953-1968|def _extract_inheritance(self, elements: list, language: ...|
|`SourceAnalyzer._parse_inheritance`|fn|priv|1970-2003|def _parse_inheritance(self, first_line: str, language: s...|
|`SourceAnalyzer._extract_body_annotations`|fn|priv|2012-2137|def _extract_body_annotations(self, elements: list, langu...|
|`SourceAnalyzer._extract_doxygen_fields`|fn|priv|2139-2311|def _extract_doxygen_fields(self, elements: list)|
|`SourceAnalyzer._is_file_level_comment`|fn|priv|2166-2193|def _is_file_level_comment(comment) -> bool|
|`SourceAnalyzer._has_blocking_element`|fn|priv|2218-2239|def _has_blocking_element(comment, elem=elem) -> bool|
|`SourceAnalyzer._is_postfix_doxygen_comment`|fn|priv|2314-2322|def _is_postfix_doxygen_comment(comment_text: str) -> bool|
|`SourceAnalyzer._clean_comment_line`|fn|priv|2325-2339|def _clean_comment_line(text: str, spec) -> str|
|`_md_loc`|fn|priv|2342-2351|def _md_loc(elem) -> str|
|`_md_kind`|fn|priv|2354-2386|def _md_kind(elem) -> str|
|`_extract_comment_text`|fn|priv|2389-2413|def _extract_comment_text(comment_elem, max_length: int =...|
|`_extract_comment_lines`|fn|priv|2416-2434|def _extract_comment_lines(comment_elem) -> list|
|`_build_comment_maps`|fn|priv|2437-2498|def _build_comment_maps(elements: list) -> tuple|
|`_render_body_annotations`|fn|priv|2501-2556|def _render_body_annotations(out: list, elem, indent: str...|
|`_merge_doxygen_fields`|fn|priv|2559-2574|def _merge_doxygen_fields(base_fields: dict[str, list[str...|
|`_collect_element_doxygen_fields`|fn|priv|2577-2603|def _collect_element_doxygen_fields(elem) -> dict[str, li...|
|`_collect_file_level_doxygen_fields`|fn|priv|2606-2645|def _collect_file_level_doxygen_fields(elements: list) ->...|
|`format_markdown`|fn|pub|2648-2945|def format_markdown(elements: list, filepath: str, langua...|
|`main`|fn|pub|2948-3065|def main()|


---

# srs_tools.py | Python | 1751L | 26 symbols | 15 imports | 39 comments
> Path: `src/usereq/srs_tools.py`
- @brief Deterministic SRS analysis, linting, traceability, diff/impact, renumbering, context, and project init tools.
- @details Provides machine-reliable, zero-token-cost SRS engineering primitives for CLI-useReq:
- `parse_srs_document` / `lint_srs_document`: structural & RFC 2119 validation of REQUIREMENTS.md.
- `build_traceability_matrix`: bidirectional `REQ-ID <-> src/tests
- @satisfies ` coverage and orphan detection.
- `diff_srs_against_git` / `compute_impact`: requirement change detection and impacted symbol/file discovery.
- `renumber_srs`: deterministic, swap-safe ID renumbering with optional `
- @satisfies ` synchronization in code/tests.
- `build_project_context`: dynamic per-project context JSON for global LLM skills.
- `init_project`: one-command sparse `.usereq.conf` and SRS workspace bootstrap.

## Imports
```
from __future__ import annotations
import json
import os
import re
import stat
import subprocess  # nosec B404
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from . import __version__ as _PACKAGE_VERSION
from .config_schema import (
from .generate_markdown import (
from .project_files import (
from .source_analyzer import SourceAnalyzer
```

## Definitions

### fn `def load_prompts_version(prompts_version_file: Path | None = None) -> str` (L115-140)
- @brief Supported workflow protocol version tokens advertised by `context --json` (SRS-819).
- @brief Read and normalize the bundled prompts version from `prompts-version.txt`.
- @details Reads `prompts_version_file` (defaulting to packaged `resources/prompts-version.txt`) strictly read-only, strips surrounding whitespace and any optional leading `v`/`V` prefix (e.g. `v0.41.1` -> `0.41.1`), and falls back to `"unknown"` whenever the file is missing, unreadable, or empty. Complexity: O(1). Side effects: none (read-only file read).
- @param prompts_version_file {Path | None} Optional override path to `prompts-version.txt`.
- @return {str} Normalized prompts version string, or `"unknown"` on fallback.
- @satisfies SRS-819

### class `class SrsRequirement` `@dataclass` (L144-172)
- @brief Parsed single requirement bullet (and optional parent-attached Markdown table) from REQUIREMENTS.md.
- @satisfies SRS-805, SRS-807, SRS-813
- fn `def full_text(self) -> str` (L164-172)
  - @brief Return bullet text combined with any parent-attached Markdown table lines.
  - @return {str} Bullet text alone when no table is attached, or bullet text plus newline-joined table lines.
  - @satisfies SRS-807, SRS-813

### class `class SrsSection` `@dataclass` (L176-187)
- @brief Parsed Markdown heading section in REQUIREMENTS.md.

### class `class SrsDocument` `@dataclass` (L191-203)
- @brief Structured representation of a REQUIREMENTS.md SRS file.

### fn `def _classify_status(text: str) -> str` `priv` (L206-223)
- @brief Determine lifecycle status of a requirement bullet from its text.
- @details Strips inline backticked code spans before checking `[REMOVED]`, `[DEPRECATED]`, or legacy removal prose so requirements mentioning literal lifecycle tags in backticks remain active (SRS-805, SRS-806).
- @param text Requirement body text after `ID:`.
- @return One of `"removed"`, `"deprecated"`, or `"active"`.

### fn `def _update_fence_state(stripped: str, active_fence: tuple[str, int] | None) -> tuple[bool, tuple[str, int] | None]` `priv` (L226-244)
- @brief Track Markdown backtick/tilde code fence opening and closing lines.
- @param stripped Whitespace-stripped current line.
- @param active_fence Active `(fence_char, fence_len)` tuple, or None when outside fences.
- @return Tuple `(is_fence_line, next_active_fence)`.

### fn `def _is_pipe_table_row(stripped: str) -> bool` `priv` (L247-254)
- @brief Return True if a stripped Markdown line is a pipe-delimited table row.
- @param stripped {str} Whitespace-stripped Markdown line.
- @return {bool} True when `stripped` begins with `|` and contains another `|`.
- @satisfies SRS-813

### fn `def _has_todo_placeholder(raw_line: str) -> bool` `priv` (L257-266)
- @brief Check whether a non-fenced, non-comment Markdown line contains `{{TODO...}}` outside inline code.
- @param raw_line {str} Raw Markdown line outside fences and multiline HTML comments.
- @return {bool} True when an editorial `{{TODO...}}` placeholder is present.
- @satisfies SRS-805

### fn `def parse_srs_text(text: str, path: Path | None = None) -> SrsDocument` (L269-454)
- @brief Parse REQUIREMENTS.md Markdown content into a structured SrsDocument.
- @details Scans headings, requirement bullets, parent-attached contiguous pipe-table blocks (0 or 1 blank line after a requirement bullet), inline cross-references (with inline code stripped on table rows), RFC 2119 keywords, word counts (strictly on the bullet line), `{{TODO...}}` editorial placeholders, frontmatter, and empty leaf sections while ignoring fenced code blocks and HTML comments.
- @param text {str} Raw UTF-8 text of REQUIREMENTS.md.
- @param path {Path | None} Optional filesystem path for provenance.
- @return {SrsDocument} Parsed SrsDocument instance.
- @satisfies SRS-805, SRS-807, SRS-813

### fn `def parse_srs_document(srs_path: Path) -> SrsDocument` (L457-465)
- @brief Read and parse an SRS file from disk.
- @param srs_path Path to REQUIREMENTS.md.
- @return Parsed SrsDocument instance.
- @throws FileNotFoundError When srs_path does not exist.

### fn `def lint_srs_document(srs_path: Path, *, max_words: int = 35) -> dict[str, Any]` (L468-654)
- @brief Deterministically validate an SRS REQUIREMENTS.md document.
- @details Checks H1 title, YAML frontmatter, revision history, duplicate IDs, broken internal cross-references, RFC 2119 compliance, banned `shall`, unfilled template placeholders, word-count threshold, ID monotonicity, and empty leaf sections.
- @param srs_path Path to REQUIREMENTS.md.
- @param max_words Maximum recommended word count per active requirement bullet.
- @return Structured lint report dict with `ok`, `errors`, `warnings`, and `stats`.
- @satisfies SRS-805

### fn `def _resolve_contained_srs_path(project_base: Path, docs_dir: str = DOCS_DIR, *, reject_target_symlink: bool = False,) -> Path` `priv` (L657-687)
- @brief Resolve and validate `REQUIREMENTS.md` inside `project_base` under hardcoded `DOCS_DIR`.
- @param project_base {Path} Project root directory.
- @param docs_dir {str} Project-relative documentation directory (hardcoded `DOCS_DIR`).
- @param reject_target_symlink {bool} When True, reject symlink targets/ancestors.
- @return {Path} Strictly contained resolved path to `REQUIREMENTS.md`.
- @throws {ProjectScanError} When `docs_dir` or `REQUIREMENTS.md` escapes `project_base` or violates symlink policy.
- @satisfies SRS-359, SRS-392, SRS-806, SRS-807, SRS-808

### fn `def _walk_supported_files(project_base: Path, rel_dirs: list[str], *, exclude_fixtures: bool = False,) -> list[Path]` `priv` (L690-715)
- @brief Collect supported source/test files under strictly contained project-relative directories.
- @details Delegates to `project_files.collect_project_files`, enforcing SRS-392 containment and SRS-181/SRS-814 strict Git versus non-Git enumeration without silent fallback on `git ls-files` errors inside Git repositories.
- @param project_base {Path} Project root directory.
- @param rel_dirs {list[str]} Project-relative directory entries.
- @param exclude_fixtures {bool} When True, skip paths containing a `fixtures` directory segment.
- @return {list[Path]} Sorted list of resolved absolute Path objects.
- @throws {ProjectScanError} When a directory escapes `project_base` or `git ls-files` fails.
- @satisfies SRS-181, SRS-392, SRS-814

### fn `def _extract_satisfies_from_files(files: list[Path], project_base: Path, *, allowed_prefixes: set[str] | None = None,) -> dict[str, list[str]]` `priv` (L718-779)
- @brief Extract requirement-ID -> symbol/file location pointers from source or test files.
- @details Extracts `
- @param files Absolute paths to scan.
- @param project_base Project root for relative pointer formatting.
- @param allowed_prefixes Optional prefix whitelist (default None: keep all prefixes so unknown-prefix orphans surface in dangling_satisfies).
- @return Mapping `REQ-ID -> ordered unique list of "<rel_path>:<symbol> (L<line>)" pointers`.
- @satisfies ` / `\\satisfies` references exclusively from real comments and Python docstrings (module/class/function/PEP-258 attribute docstrings) via `extract_satisfies_by_owner`, skipping string literals and enforcing whole-ID token boundaries (SRS-806, SRS-813).
- @satisfies SRS-806, SRS-813

### fn `def _record(req_id: str, pointer: str) -> None` `priv` (L740-746)
- @brief Extract requirement-ID -> symbol/file location pointers from source or test files.
- @details Extracts `
- @param files Absolute paths to scan.
- @param project_base Project root for relative pointer formatting.
- @param allowed_prefixes Optional prefix whitelist (default None: keep all prefixes so unknown-prefix orphans surface in dangling_satisfies).
- @return Mapping `REQ-ID -> ordered unique list of "<rel_path>:<symbol> (L<line>)" pointers`.
- @satisfies ` / `\\satisfies` references exclusively from real comments
and Python docstrings (module/class/function/PEP-258 attribute docstrings) via
`extract_satisfies_by_owner`, skipping string literals and enforcing whole-ID token
boundaries (SRS-806, SRS-813).
- @satisfies SRS-806, SRS-813

### fn `def _resolve_included_files(project_base: Path, include_files: Sequence[str] | None, *, reject_target_symlink: bool = False,) -> list[Path]` `priv` (L782-827)
- @brief Resolve and validate explicit `--include-file` paths inside `project_base`.
- @details Validates every path with `resolve_contained_path(..., label="--include-file", allow_project_root=False, reject_target_symlink=...)`, verifies that each resolved target is an existing regular file with a supported language extension (`detect_language`), and returns a deterministically sorted deduplicated list without scanning sibling files. Complexity: O(K log K) over K included files. Side effects: read-only filesystem metadata.
- @param project_base {Path} Project root directory.
- @param include_files {Sequence[str] | None} Optional sequence of project-relative file paths.
- @param reject_target_symlink {bool} When True, reject symlink targets/ancestors.
- @return {list[Path]} Deterministically sorted list of validated absolute file paths.
- @throws {ProjectScanError} When a path escapes `project_base`, is missing/not a regular file, violates symlink policy, or has an unsupported extension.
- @satisfies SRS-392, SRS-806, SRS-807, SRS-808

### fn `def _write_bytes_with_mode(path: Path, data: bytes, mode: int) -> None` `priv` (L830-842)
- @brief Write exact raw bytes to `path` and restore POSIX permission bits.
- @param path {Path} Destination regular file path.
- @param data {bytes} Exact raw byte payload to write.
- @param mode {int} POSIX permission bitmask from `stat.S_IMODE`.
- @return {None}
- @throws {OSError} When writing bytes or updating permissions fails.
- @satisfies SRS-808

### fn `def build_traceability_matrix(project_base: Path, *, include_files: Sequence[str] | None = None,) -> dict[str, Any]` (L845-958)
- @brief Build a deterministic bidirectional traceability matrix between REQUIREMENTS.md, `src`, `tests`, and explicit included files.
- @param project_base {Path} Project root directory.
- @param include_files {Sequence[str] | None} Optional explicit project-relative supported files to scan without overlapping `src`/`tests`.
- @return {dict[str, Any]} Structured traceability report dictionary.
- @throws {ProjectScanError} When directory or `--include-file` containment/validation fails.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-806

### fn `def compute_impact(project_base: Path, req_ids: list[str], *, include_files: Sequence[str] | None = None,) -> dict[str, Any]` (L961-1029)
- @brief Compute impacted source, test, and included-file locations for given requirement IDs.
- @param project_base {Path} Project root directory.
- @param req_ids {list[str]} Requirement IDs to inspect (case-normalized to uppercase).
- @param include_files {Sequence[str] | None} Optional explicit project-relative supported files to scan.
- @return {dict[str, Any]} Impact analysis dictionary.
- @throws {ProjectScanError} When directory or `--include-file` validation fails.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-807

### fn `def diff_srs_against_git(project_base: Path, *, base_ref: str = "HEAD", include_files: Sequence[str] | None = None,) -> dict[str, Any]` (L1032-1162)
- @brief Diff current REQUIREMENTS.md against a git ref and map changed IDs to impacted code, tests, and included files.
- @details Compares `SrsRequirement.full_text` (bullet plus any parent-attached Markdown table lines) so edits inside attached table rows surface in `modified`.
- @param project_base {Path} Project root directory.
- @param base_ref {str} Git ref to compare against (default `HEAD`).
- @param include_files {Sequence[str] | None} Optional explicit project-relative supported files to scan.
- @return {dict[str, Any]} Diff and impact report dictionary.
- @throws {ProjectScanError | ValueError} On invalid containment/included files or invalid git repo/ref.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-807, SRS-813

### fn `def renumber_srs(project_base: Path, *, apply: bool = False, update_code: bool = False, preserve_prefixes: bool = True, include_files: Sequence[str] | None = None,) -> dict[str, Any]` (L1165-1398)
- @brief Deterministically renumber requirement IDs in REQUIREMENTS.md and optionally synchronize `
- @details Validates uniqueness, cross-reference integrity, and containment/symlink rules for `REQUIREMENTS.md`, `src`, `tests`, and explicit `include_files` before mutating any file. When `apply=True`, pre-computes all planned file rewrites in memory with exact original-byte and POSIX-mode snapshots (`stat.S_IMODE`); if any write fails midway, restores all touched files in reverse order preserving LF/CRLF and permissions.
- @param project_base {Path} Project root directory.
- @param apply {bool} When True, writes updated files to disk (otherwise dry-run).
- @param update_code {bool} When True (with `apply=True`), updates matching requirement IDs inside `
- @param preserve_prefixes {bool} When True, renumbers each prefix sequence independently; when False, normalizes to the dominant prefix.
- @param include_files {Sequence[str] | None} Optional explicit project-relative supported files to include without overlapping `src`/`tests`.
- @return {dict[str, Any]} Renumbering report dictionary with `mapping`, `changed_count`, `applied`, `updated_files`, `included_files`, and `updated_included_files`.
- @throws {ProjectScanError | ValueError | OSError | RuntimeError} On validation, containment, or write failure (after rolling back touched files).
- @satisfies ` tags with transactional rollback.
- @satisfies ` tags across `src`, `tests`, and `include_files`.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-808

### fn `def build_project_context(project_base: Path, git_base: Path | None, config: dict[str, Any] | None, templates_path: Path, guidelines_path: Path, *, cli_version: str | None = None, prompts_version: str | None = None, workflow_protocols: Sequence[str] | None = None,) -> dict[str, Any]` (L1401-1548)
- @brief Build dynamic resolved project context payload for global LLM skills.
- @details Resolves git root (auto-detected if omitted), validates containment of hardcoded docs/src/tests paths (`usereq/docs`, `src`, `tests`), detects project programming languages, filters language-matching guideline paths, inspects canonical documentation presence/line counts, and emits CLI version, normalized bundled prompts version, and supported workflow protocol versions without mutating disk or bundled resources. Omits `docs_dir`, `src_dir`, `tests_dir`, and `src_dirs` from the returned dictionary and rejects any removed directory keys (`docs-dir`, `tests-dir`, `src-dir`) if present in `config`. Complexity: O(N) over N source files. Side effects: none (read-only).
- @param project_base {Path} Resolved project base directory.
- @param git_base {Path | None} Optional explicit git base directory.
- @param config {dict[str, Any] | None} Optional raw project configuration mapping checked for removed keys.
- @param templates_path {Path} Packaged templates directory path.
- @param guidelines_path {Path} Packaged guidelines directory path.
- @param cli_version {str | None} Optional CLI version override; defaults to package `__version__`.
- @param prompts_version {str | None} Optional prompts version override; defaults to `load_prompts_version()`.
- @param workflow_protocols {Sequence[str] | None} Optional supported protocol list; defaults to `SUPPORTED_WORKFLOW_PROTOCOLS`.
- @return {dict[str, Any]} JSON-serializable context dictionary omitting `docs_dir`, `src_dir`, `tests_dir`, and `src_dirs`.
- @throws {ProjectScanError} When hardcoded directories violate containment or `config` contains removed keys.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-788, SRS-803, SRS-819

### fn `def init_project(project_base: Path, templates_path: Path, *, force: bool = False,) -> dict[str, Any]` (L1551-1658)
- @brief Bootstrap a project for SRS-driven development with minimal `.usereq.conf` and SRS template.
- @details Writes a clean minimal empty `{}` `.usereq.conf` when absent or `force=True`, validates containment of hardcoded `usereq/docs`, `src`, and `tests`, creates `usereq/docs`, and seeds `usereq/docs/REQUIREMENTS.md` from `Requirements_Template.md` if absent (or when `force=True`). Rejects invalid JSON, non-object `.usereq.conf`, or removed directory keys (`docs-dir`, `tests-dir`, `src-dir`) when `force=False` without mutating disk (SRS-788, SRS-799, SRS-804).
- @param project_base {Path} Project root directory.
- @param templates_path {Path} Packaged templates directory path.
- @param force {bool} When True, overwrite existing `.usereq.conf` and `REQUIREMENTS.md`.
- @return {dict[str, Any]} Summary dict containing only `prj_base`, `created`, and `skipped` (no `docs_dir`, `src_dir`, `tests_dir`, or `src_dirs`).
- @throws {ValueError} When `project_base` is missing or existing `.usereq.conf` is invalid or has removed keys.
- @satisfies SRS-359, SRS-361, SRS-362, SRS-788, SRS-799, SRS-804

### fn `def format_lint_text(report: dict[str, Any]) -> str` (L1661-1690)
- @brief Render an `srs-lint` report as concise human/LLM-readable text.
- @details Formats file path, pass/fail status with requirement and finding counts, all error diagnostics, and up to 50 warning diagnostics with overflow notice. Complexity: O(E + min(W, 50)). Side effects: none.
- @param report {dict[str, Any]} Structured lint report produced by `lint_srs_document`.
- @return {str} Multi-line plain-text summary of the lint report.
- @satisfies SRS-805

### fn `def format_trace_text(report: dict[str, Any], *, summary_only: bool = False) -> str` (L1693-1751)
- @brief Render a `trace` report as concise text or full traceability table.
- @param report {dict[str, Any]} Structured traceability report from `build_traceability_matrix`.
- @param summary_only {bool} When True, omit the per-requirement Markdown table.
- @return {str} Multi-line plain-text summary/table.
- @satisfies SRS-806

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`load_prompts_version`|fn|pub|115-140|def load_prompts_version(prompts_version_file: Path | Non...|
|`SrsRequirement`|class|pub|144-172|class SrsRequirement|
|`SrsRequirement.full_text`|fn|pub|164-172|def full_text(self) -> str|
|`SrsSection`|class|pub|176-187|class SrsSection|
|`SrsDocument`|class|pub|191-203|class SrsDocument|
|`_classify_status`|fn|priv|206-223|def _classify_status(text: str) -> str|
|`_update_fence_state`|fn|priv|226-244|def _update_fence_state(stripped: str, active_fence: tupl...|
|`_is_pipe_table_row`|fn|priv|247-254|def _is_pipe_table_row(stripped: str) -> bool|
|`_has_todo_placeholder`|fn|priv|257-266|def _has_todo_placeholder(raw_line: str) -> bool|
|`parse_srs_text`|fn|pub|269-454|def parse_srs_text(text: str, path: Path | None = None) -...|
|`parse_srs_document`|fn|pub|457-465|def parse_srs_document(srs_path: Path) -> SrsDocument|
|`lint_srs_document`|fn|pub|468-654|def lint_srs_document(srs_path: Path, *, max_words: int =...|
|`_resolve_contained_srs_path`|fn|priv|657-687|def _resolve_contained_srs_path(project_base: Path, docs_...|
|`_walk_supported_files`|fn|priv|690-715|def _walk_supported_files(project_base: Path, rel_dirs: l...|
|`_extract_satisfies_from_files`|fn|priv|718-779|def _extract_satisfies_from_files(files: list[Path], proj...|
|`_record`|fn|priv|740-746|def _record(req_id: str, pointer: str) -> None|
|`_resolve_included_files`|fn|priv|782-827|def _resolve_included_files(project_base: Path, include_f...|
|`_write_bytes_with_mode`|fn|priv|830-842|def _write_bytes_with_mode(path: Path, data: bytes, mode:...|
|`build_traceability_matrix`|fn|pub|845-958|def build_traceability_matrix(project_base: Path, *, incl...|
|`compute_impact`|fn|pub|961-1029|def compute_impact(project_base: Path, req_ids: list[str]...|
|`diff_srs_against_git`|fn|pub|1032-1162|def diff_srs_against_git(project_base: Path, *, base_ref:...|
|`renumber_srs`|fn|pub|1165-1398|def renumber_srs(project_base: Path, *, apply: bool = Fal...|
|`build_project_context`|fn|pub|1401-1548|def build_project_context(project_base: Path, git_base: P...|
|`init_project`|fn|pub|1551-1658|def init_project(project_base: Path, templates_path: Path...|
|`format_lint_text`|fn|pub|1661-1690|def format_lint_text(report: dict[str, Any]) -> str|
|`format_trace_text`|fn|pub|1693-1751|def format_trace_text(report: dict[str, Any], *, summary_...|


---

# static_check.py | Python | 2112L | 52 symbols | 14 imports | 123 comments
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

## Imports
```
from __future__ import annotations
import abc
import glob
import os
import re
import shlex
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from .cli import ReqError
from .config_schema import (
```

## Definitions

### fn `def _arguments_require_shell(args: Sequence[str]) -> bool` `priv` (L292-309)
- @brief Pattern matching shell control operator characters triggering `/bin/sh -c` mode.
- @brief Report whether a checker argument vector requires `/bin/sh -c` execution.
- @details Matches any argument token carrying `|`, `;`, `&`, `<`, or `>` (SRS-713).
- @details Returns True when at least one token contains a shell control operator (`[|;&<>]`), a single or double quote character, or whitespace; returns False for completely plain vectors executed directly without shell interpretation (SRS-713, SRS-739). Complexity: O(n) in total token characters. Side effects: none.
- @param args {Sequence[str]} Argument tokens passed after the executable.
- @return {bool} True when shell-mode execution is required; False for direct argv.
- @satisfies SRS-713
- @satisfies SRS-713, SRS-739

### fn `def _render_shell_command_line(command: str, args: Sequence[str]) -> str` `priv` (L312-334)
- @brief Render one `/bin/sh -c` command line from an executable and its argument vector.
- @details Emits every quote-bearing token verbatim (preserving protective shell quotes, SRS-749), emits every whitespace-free token verbatim (keeping shell operators such as `2>&1` and `|` shell-interpreted), wraps every other whitespace-bearing token in double quotes so paths with spaces survive shell word splitting, and joins all tokens with single spaces (SRS-748). Complexity: O(n) in total token length. Side effects: none.
- @param command {str} Resolved executable name or path.
- @param args {Sequence[str]} Complete argument vector following `command`.
- @return {str} Single-space-joined POSIX shell command line.
- @satisfies SRS-713, SRS-748, SRS-749

### fn `def _filter_tsc_ignore_config_args(cmd: str, args: Sequence[str]) -> list[str]` `priv` (L337-351)
- @brief Strip the recognized `tsc` `--ignoreConfig` pseudo-parameter from an arg vector.
- @details Normalizes `cmd` through `normalize_static_check_cmd_basename`; filters `--ignoreConfig` only when the basename equals `tsc` so it never reaches the `tsc` executable in either per-file or batched fallback invocations while leaving all other commands unchanged (SRS-654). Complexity: O(a) in argument count. Side effects: none.
- @param cmd {str} Configured checker executable name or path.
- @param args {Sequence[str]} Candidate argument vector.
- @return {list[str]} Argument list without `--ignoreConfig` for `tsc`.
- @satisfies SRS-654

### fn `def filter_crate_evidence_lines(evidence: str, excluded_dirs: Sequence[str], project_base: Path | None,) -> str` (L354-418)
- @brief Filter captured crate-level checker output lines referencing excluded fixtures.
- @details Builds slash-normalized absolute and project-relative path-segment boundary matchers for every excluded fixture root and drops captured stdout+stderr lines matching any excluded root so fixture diagnostics never pollute crate-level reports (`cargo`, `dotnet`), while sibling paths sharing a string prefix (e.g. `tests/fixtures_live/test.rs`) are preserved (SRS-792, SRS-812). Complexity: O(l * r) in line and root counts. Side effects: none.
- @param evidence {str} Captured checker stdout plus stderr text.
- @param excluded_dirs {Sequence[str]} Excluded fixture roots (absolute or project-relative).
- @param project_base {Optional[Path]} Absolute project base used to resolve relative roots.
- @return {str} Filtered evidence text with trailing whitespace stripped.
- @satisfies SRS-792, SRS-812

### fn `def validate_static_check_config(sc_config: object) -> None` (L471-534)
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

### fn `def entry_scan_by_config(lang_config: Mapping[str, object]) -> bool` (L537-557)
- @brief Resolve the effective config-file scan mode of one static-check entry.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` (`tsc`, SRS-649). Explicit boolean `"scan-by-config"` overrides the default; an omitted or non-boolean flag defaults to `True` for contract-capable commands and `False` otherwise (SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-config"` keys.
- @return {bool} True when config-file scan mode is active; False otherwise.
- @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
- @satisfies SRS-649, SRS-784

### fn `def entry_scan_by_crate(lang_config: Mapping[str, object]) -> bool` (L560-580)
- @brief Resolve the effective crate-scan mode of one static-check entry.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `_CRATE_LEVEL_COMMANDS` (`cargo`, `dotnet`, SRS-785). Explicit boolean `"scan-by-crate"` overrides the default; an omitted or non-boolean flag defaults to `True` for capable commands and `False` otherwise (SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-crate"` keys.
- @return {bool} True when crate-level scan mode is active; False otherwise.
- @see _CRATE_LEVEL_COMMANDS, dispatch_static_check_for_crate
- @satisfies SRS-784, SRS-785

### fn `def entry_config_scan_file(lang_config: Mapping[str, object]) -> str | None` (L583-610)
- @brief Resolve the scan-by-config target file from `config-scan-args` or contract.
- @details Inspects `"config-scan-args"` for the token immediately following `-p` or `--project`; when absent or non-array, falls back to the `config_file` declared by `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` for the lowercased basename of `cmd` (SRS-786, SRS-793). Complexity: O(a) in argument count. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"cmd"` and `"config-scan-args"` keys.
- @return {Optional[str]} Target config filename, or `None` when undiscoverable.
- @see STATIC_CHECK_CONFIG_SCAN_CONTRACTS, entry_config_scan_spec
- @satisfies SRS-786, SRS-793

### fn `def entry_config_scan_spec(lang_config: Mapping[str, object]) -> dict | None` (L613-654)
- @brief Resolve the effective config-file scan specification of one static-check entry.
- @details Returns `None` when `entry_scan_by_config` is False. Otherwise resolves `"config-scan-args"` and `"config-fallback-args"` from entry-declared arrays when present or from `STATIC_CHECK_CONFIG_SCAN_CONTRACTS` defaults when omitted (SRS-786), and resolves `"config-file"` via `entry_config_scan_file` (SRS-793). Complexity: O(a) in argument count. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"`, `"cmd"`, `"scan-by-config"`, `"config-scan-args"`, and `"config-fallback-args"` keys.
- @return {Optional[dict]} Specification dict `{"config-file": str | None, config-scan-args": list[str], "config-fallback-args": list[str]}` or `None`.
- @see entry_config_scan_allows, dispatch_static_check_config_file
- @satisfies SRS-649, SRS-786, SRS-793

### fn `def entry_config_scan_allows(lang_config: Mapping[str, object], project_base: Path | None) -> bool` (L657-679)
- @brief Resolve whether one config-file-scan-capable entry may dispatch its project scan.
- @details Probes regular-file existence of `<project_base>/<config-file>` where `<config-file>` resolves via `entry_config_scan_spec` (SRS-650, SRS-653, SRS-793). Complexity: O(1). Side effects: one filesystem stat.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-config"` / `"config-scan-args"` keys.
- @param project_base {Optional[Path]} Absolute project base directory.
- @return {bool} True when the target config file exists as a regular file under `project_base`; False otherwise.
- @see entry_config_scan_spec, dispatch_static_check_config_file
- @satisfies SRS-650, SRS-653, SRS-793

### fn `def entry_scan_by_dir(lang_config: Mapping[str, object]) -> bool` (L682-701)
- @brief Resolve the effective directory-scan mode of one static-check entry.
- @details Capability requires `Command` module and a `cmd` whose lowercased basename belongs to `STATIC_CHECK_DIR_SCAN_COMMANDS` (`cppcheck`, `eslint`, `gosec`, `ruff`, SRS-584). Explicit boolean `"scan-by-dir"` overrides the default; an omitted or non-boolean flag defaults to `True` for capable commands and `False` otherwise (SRS-585, SRS-784). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with `"module"`, `"cmd"`, and optional `"scan-by-dir"` keys.
- @return {bool} True when directory-scan mode is active; False otherwise.
- @satisfies SRS-584, SRS-585, SRS-784

### fn `def entry_multi_path_capable(lang_config: Mapping[str, object]) -> bool` (L704-718)
- @brief Resolve whether one static-check entry dispatches all scan roots in one invocation.
- @details Matches lowercased `cmd` basename against `_MULTI_PATH_COMMANDS` (`cppcheck`, `eslint`, `gosec`, `ruff`, SRS-702). Complexity: O(n) in `cmd` length. Side effects: none.
- @param lang_config {Mapping[str, object]} Entry mapping with optional `"module"` and `"cmd"` keys.
- @return {bool} True for every SRS-584/SRS-702 directory-scan-capable Command entry.
- @see _MULTI_PATH_COMMANDS, dispatch_static_check_for_directories
- @satisfies SRS-702, SRS-703

### fn `def is_static_check_entry_available(lang_config: Mapping[str, object], project_base: Path | None = None,) -> bool` (L721-747)
- @brief Probe whether one configured static-check entry's executable is available.
- @details Gates `Command` entries carrying a non-empty `cmd` through `_resolve_command_installation` (`PATH` plus `<prj-base>/node_modules/.bin` fallback, SRS-427, SRS-643). Non-Command modules and entries without `cmd` return True so configuration errors surface at dispatch rather than silently skipping (SRS-428, SRS-795). Complexity: O(1) plus PATH probe. Side effects: filesystem stat checks.
- @param lang_config {Mapping[str, object]} Static-check entry mapping.
- @param project_base {Optional[Path]} Optional project base for local bin fallback.
- @return {bool} True when available or non-Command; False when executable is missing.
- @satisfies SRS-427, SRS-428, SRS-643, SRS-795

### fn `def _split_csv_like_tokens(spec_rhs: str) -> list[str]` `priv` (L755-787)
- @brief Split a comma-separated SPEC right-hand side with quote-aware token boundaries.
- @details - Supported quote delimiters: single quote `'` and double quote `"`. - Commas split tokens only when parser is outside a quoted segment. - Quote delimiters are not included in output tokens. - Leading and trailing whitespace for each token is stripped.
- @param spec_rhs Text after `LANG=` in `--enable-static-check`.
- @return Token list where commas inside `'...'` or `"..."` do not split tokens.
- @see SRS-260, SRS-250, SRS-672

### fn `def parse_enable_static_check(spec: str) -> tuple[str, dict]` (L790-859)
- @brief Parse a single `--enable-static-check` SPEC string into a (lang, config_dict) pair.
- @details Parse steps: 1. Split on the first `=`; left side is LANG token, right side is the module tokens. 2. Normalize LANG via `STATIC_CHECK_LANG_CANONICAL` (case-insensitive). 3. Parse right side as comma-separated tokens; first token is MODULE (case-insensitive, validated against `_CANONICAL_MODULES`; `Command` is the only valid module, SRS-250). 4. The next token is the mandatory `cmd` binary. 5. All subsequent tokens are `params`; the `params` key is omitted when the list is empty. 6. Surrounding quote delimiters (`'` or `"`) are stripped from parsed tokens. Note: PARAM values containing `,` must be wrapped with `'` or `"` in SPEC.
- @param spec Raw SPEC string in the format `LANG=Command,CMD[,PARAM...]`.
- @return Tuple `(canonical_lang, config_dict)` where `config_dict` contains `"module"`, `"cmd"`, and optionally `"params"` (non-empty list only).
- @throws ReqError If `=` separator is absent, language is unknown, module is unknown, or the Command `cmd` token is missing.
- @see SRS-260, SRS-248, SRS-249, SRS-250, SRS-672

### fn `def _build_command_checker(lang_config: dict, *, inputs: Sequence[str], extra_args: Sequence[str], target: str, fail_only: bool, project_base: Path | None, report_commands: bool, records: list[dict[str, Any]] | None = None,) -> StaticCheckCommand` `priv` (L867-920)
- @brief Build the `StaticCheckCommand` checker described by one static-check entry.
- @details Module dispatch table: `"Command"` (case-insensitive) is the only valid module; every other module token raises `ReqError` exit code 1 (SRS-250). Complexity: O(1). Side effects: none beyond checker construction (no subprocess, no availability probe).
- @param lang_config {dict} Entry mapping with `"module"`, mandatory `"cmd"` for Command entries, and optional `"params"`.
- @param inputs {Sequence[str]} Raw path/pattern/directory entries resolved by the checker.
- @param extra_args {Sequence[str]} Argument vector forwarded after the executable.
- @param target {str} File or directory path named in the English error diagnostic.
- @param fail_only {bool} When True, suppress all stdout output for passing checks.
- @param project_base {Optional[Path]} Project base enabling the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` availability fallback.
- @param report_commands {bool} When True, render SRS-673 command-report blocks.
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {StaticCheckCommand} Initialized checker; the SRS-427 pre-flight runs on execution.
- @throws ReqError If the entry module is not `Command` or the `"cmd"` key is missing.
- @see dispatch_static_check_for_file, dispatch_static_check_for_directory, dispatch_static_check_config_file
- @satisfies SRS-244, SRS-250, SRS-261, SRS-815

### fn `def dispatch_static_check_for_file(filepath: str, lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L923-976)
- @brief Dispatch static-check for a single file based on a language config dict.
- @details Entries with effective SRS-785 scan-by-crate mode route to `dispatch_static_check_for_crate`; all other entries forward `params` unchanged, instantiate the checker with `inputs=[filepath]`, `fail_only`, and `report_commands`, and forward `project_base` for the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` availability fallback (SRS-645). Delegates the actual check to `checker.run()`. Run-level dispatchers MUST collect scan-by-crate entries and dispatch them exactly once per run (SRS-785), so this routing serves single-entry API callers.
- @param filepath Absolute path of the file to analyse.
- @param lang_config Dict with keys `"module"` (str), `"cmd"` (str), optional `"params"` (list[str]).
- @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
- @param project_base Absolute project root used for checker runtime context (SRS-643).
- @param report_commands When True, render SRS-673 command-report blocks instead of the SRS-244 header and result block (SRS-253, SRS-256).
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see SRS-261, SRS-253, SRS-256, SRS-645, SRS-785, SRS-673
- @satisfies SRS-253, SRS-256, SRS-261, SRS-645, SRS-673, SRS-785, SRS-815

### fn `def dispatch_static_check_for_directory(dirpath: str, lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, exclude_dirs: Sequence[str] = (), report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L979-1026)
- @brief Dispatch one recursive directory-scan static check for a language config dict.
- @details Mirrors `dispatch_static_check_for_file` checker construction, then executes exactly one `run_directories((dirpath,), ...)` invocation with the single root as target (SRS-588). Directory-scan eligibility is decided by the caller through `entry_scan_by_dir` (SRS-584, SRS-585, SRS-588); multi-path-capable entries are dispatched through `dispatch_static_check_for_directories` instead (SRS-702, SRS-703); crate-level target-less entries are anchored by the caller at the first qualifying root so the whole run executes exactly one invocation (SRS-633).
- @param dirpath {str} Absolute root directory path passed as the checker target.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, optional `"params"`, and `"scan-by-dir"` keys.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project root forwarded to the checker for the SRS-643 availability fallback (SRS-645).
- @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive scan through module-native exclusion flags (SRS-590).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of the SRS-244 header and result block (SRS-256).
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see dispatch_static_check_for_file, entry_scan_by_dir, dispatch_static_check_for_directories, entry_single_dispatch
- @satisfies SRS-588, SRS-589, SRS-590, SRS-645, SRS-673, SRS-815

### fn `def dispatch_static_check_for_directories(dirpaths: Sequence[str], lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, exclude_dirs: Sequence[str] = (), report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L1029-1077)
- @brief Dispatch one recursive multi-root directory-scan static check for a Command entry.
- @details Mirrors `dispatch_static_check_for_directory` checker construction, then executes exactly one `run_directories(...)` invocation carrying every root as consecutive command arguments (SRS-703; e.g. `ruff check src tests`), replacing the SRS-588 one-invocation-per-root dispatch for multi-path-capable entries (SRS-702). Single-root sequences are equivalent to `dispatch_static_check_for_directory`.
- @param dirpaths {Sequence[str]} Non-empty sequence of absolute root directory paths passed as consecutive checker targets in configured root order (SRS-703).
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and optional `"params"` keys; callers MUST pass more than one root only for multi-path-capable entries resolved through `entry_multi_path_capable` (SRS-702).
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project root forwarded to the checker for the SRS-643 availability fallback (SRS-645).
- @param exclude_dirs {Sequence[str]} Absolute directories excluded from the recursive scan through module-native exclusion flags (SRS-590).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of the SRS-244 header and result block (SRS-256).
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the module is not Command, or the Command entry is missing `"cmd"`.
- @see entry_multi_path_capable, dispatch_static_check_for_directory, StaticCheckBase.run_directories
- @satisfies SRS-589, SRS-590, SRS-645, SRS-673, SRS-702, SRS-703, SRS-815

### fn `def dispatch_static_check_config_file(lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L1080-1137)
- @brief Dispatch one project-scoped config-file static-check invocation for a Command entry.
- @details Executes exactly one `run_config_file(...)` invocation composed as `<cmd> [params...] <config-scan-args>` (SRS-650) with the subprocess working directory anchored at `project_base`; `<config-scan-args>` resolves from the entry's `"config-scan-args"` field and the target file from the SRS-786 discovery. Eligibility is decided by the caller through `entry_config_scan_spec` and `entry_config_scan_allows` (SRS-650, SRS-653); when this dispatch executes, the caller MUST NOT dispatch the same entry per selected file, per scanned root, or as crate scan (SRS-651, SRS-655).
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, and `"params"` keys; the entry MUST be config-file-scan capable per SRS-649.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as the subprocess working directory (SRS-650) and forwarded to the checker for the SRS-643 availability fallback (SRS-645).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of the SRS-244 header and result block (SRS-256).
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the entry is not a config-file-scan-capable Command entry or is missing `"cmd"`.
- @see entry_config_scan_spec, entry_config_scan_allows, StaticCheckCommand.run_config_file
- @satisfies SRS-650, SRS-651, SRS-652, SRS-645, SRS-673, SRS-786, SRS-815

### fn `def dispatch_static_check_for_crate(lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, exclude_dirs: Sequence[str] = (), report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L1140-1186)
- @brief Dispatch one crate-level static-check invocation for a Command entry.
- @details Executes exactly one `run_crate(exclude_dirs=exclude_dirs)` invocation composed as `<cmd> [params...]` with no input target and subprocess working directory anchored at `project_base` (SRS-632, SRS-785). Captured stdout+stderr lines referencing `exclude_dirs` are filtered before rendering (SRS-792). Complexity: O(1) plus external tool execution. Side effects: subprocess execution and stdout output.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and optional `"scan-by-crate"` keys; MUST satisfy `entry_scan_by_crate`.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as subprocess cwd.
- @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from crate output.
- @param report_commands {bool} When True, render SRS-673 command-report blocks.
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws {ReqError} If the entry does not satisfy `entry_scan_by_crate` or lacks `cmd`.
- @see entry_scan_by_crate, StaticCheckCommand.run_crate, filter_crate_evidence_lines
- @satisfies SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792, SRS-815

### fn `def dispatch_static_check_fallback_files(file_paths: Sequence[str], lang_config: dict, *, fail_only: bool = False, project_base: Path | None = None, report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> int` (L1189-1241)
- @brief Dispatch one batched per-file fallback invocation for a config-file-scan entry.
- @details Executes exactly one `run_fallback_files()` invocation composed as `<cmd> [params...] <config-fallback-args> <files...>` executed from the project base, replacing one-process-per-file dispatch when the SRS-786 target configuration file is absent (SRS-653, SRS-654); the rendered SRS-673 scan-type token is `scan-by-file` (SRS-699).
- @param file_paths {Sequence[str]} Absolute file targets collected for the checker language; at least one target is required.
- @param lang_config {dict} Entry mapping with `"module"`, `"cmd"`, `"params"`, and `"scan-by-config"` keys; the entry MUST be config-file-scan capable per SRS-649.
- @param fail_only {bool} When True, suppress all stdout output for passing scans.
- @param project_base {Optional[Path]} Absolute project base set as the subprocess working directory (SRS-654) and forwarded to the checker for the SRS-643 availability fallback (SRS-645).
- @param report_commands {bool} When True, render SRS-673 command-report blocks instead of the SRS-244 header and result block (SRS-256).
- @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
- @return {int} Exit code: 0 on pass, 1 on fail.
- @throws ReqError If the entry is not a config-file-scan-capable Command entry or is missing `"cmd"`.
- @see entry_config_scan_spec, StaticCheckCommand.run_fallback_files
- @satisfies SRS-645, SRS-653, SRS-654, SRS-673, SRS-699, SRS-815

### fn `def _resolve_command_installation(cmd: str, prj_base: str | None = None) -> str | None` `priv` (L1249-1275)
- @brief Resolve one external command binary through `PATH` with the project-local fallback.
- @details `PATH` resolution stays authoritative and drives both the audit verdict and the SRS-427 `Command` checker pre-flight; the SRS-643 fallback runs only when `prj_base` is provided and accepts the candidate only when `os.path.isfile` and `os.access(..., os.X_OK)` hold. No subprocess executes. Complexity: O(1). Side effects: none.
- @param cmd {str} External command name to resolve.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @return {Optional[str]} Resolved executable path: the `shutil.which(cmd)` match when the command resolves on `PATH`, otherwise the project-local bin path when it exists as a regular file with execute permission, otherwise `None`.
- @see _audit_command_entry_installation, StaticCheckCommand.is_available
- @satisfies SRS-427, SRS-624, SRS-643

### fn `def _audit_command_entry_installation(entry: Mapping[str, object], prj_base: str | None = None) -> tuple[bool, str]` `priv` (L1278-1309)
- @brief Resolve the installation state and the complete audit command of one `Command` static-check entry.
- @details Delegates availability resolution to `_resolve_command_installation` so the audit verdict keeps the SRS-427 `PATH` semantics and adds the SRS-643 fallback only when `prj_base` is provided. A `Command` entry without a non-empty string `cmd` resolves as not installed with an empty label. `params` entries render through their string form in stored order so the label stays deterministic; a non-list `params` contributes no tokens. No checker subprocess executes. Complexity: O(P) over P params. Side effects: none.
- @param entry {Mapping[str, object]} Raw `Command` entry mapping holding `"cmd"` and the optional `"params"` list.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @return {tuple[bool, str]} Tuple `(installed, command_label)` where `installed` resolves through `_resolve_command_installation` (`shutil.which(cmd)` `PATH` lookup with the SRS-643 project-local fallback) and `command_label` is the complete checker command: the `cmd` token followed by every `params` element in stored order, each separated by one space (SRS-627), or the empty string when `cmd` is absent or not a non-empty string.
- @see audit_static_check_installation, _resolve_command_installation
- @satisfies SRS-624, SRS-627, SRS-643

### fn `def audit_static_check_installation(static_check_config: Mapping[str, Sequence[Mapping[str, object]]], prj_base: str | None = None,) -> list[tuple[str, str, bool]]` (L1312-1346)
- @brief Resolve the installation audit rows of the configured `Command` static-check entries.
- @details Non-mapping entries and every non-`Command` module token are skipped: only `Command` entries are audited through `_resolve_command_installation` (SRS-624, SRS-643), which resolves each `cmd` through `shutil.which` on the user `PATH` with the optional project-local bin fallback. No checker subprocess executes. Complexity: O(L log L + E) over L languages and E entries. Side effects: none.
- @param static_check_config {Mapping[str, Sequence[Mapping[str, object]]]} Static-check configuration keyed by canonical language name with per-language entry lists.
- @param prj_base {Optional[str]} Optional project-base directory enabling the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` fallback probe.
- @return {list[tuple[str, str, bool]]} One `(canonical_language, complete_command, installed)` tuple per configured `Command` entry, where `complete_command` renders the entry `cmd` token followed by every `params` element in stored order separated by one space (SRS-627); tuples group by canonical language in ascending alphabetical order and preserve persisted entry insertion order within each language (SRS-626).
- @see _audit_command_entry_installation
- @satisfies SRS-623, SRS-624, SRS-626, SRS-627, SRS-643, SRS-675

### fn `def _resolve_files(inputs: Sequence[str]) -> list[str]` `priv` (L1354-1394)
- @brief Resolve a mixed list of paths, glob patterns, and directories into regular files.
- @details Resolution order per element: 1. If the element contains a glob wildcard character (`*`, `?`, `[`) expand via `glob.glob(entry, recursive=True)`, enabling full `**` recursive expansion (e.g., `src/**/*.py` matches all `.py` files under `src/` at any depth). 2. If the element is an existing directory, iterate direct children only (flat traversal). 3. Otherwise treat as a literal file path; include if it is a regular file. Symlinks to regular files are included. Non-existent paths that do not match a glob produce a warning on stderr and are skipped.
- @param inputs Sequence of raw path strings (file, directory, or glob pattern).
- @return Sorted deduplicated list of resolved absolute file paths (regular files only).

### class `class StaticCheckBase(abc.ABC)` : abc.ABC (L1402-1794)
- @brief Abstract base of the static-check class hierarchy (SRS-669).
- @details Owns input resolution (`_resolve_files`), the output-mode contract, the SRS-427 availability pre-flight, the per-file `run()` loop, the recursive `run_directory()` invocation, and the result-block renderer shared by every execution path. Subclasses MUST implement `is_available`, `_check_file`, and `_directory_command`; the base cannot be instantiated and provides no default checker label, default availability, or default pass result. Output modes (exactly one active per instance): - verbose: `fail_only=False` and `report_commands=False`; emits the SRS-244 header, `Result: OK` or the `Result: FAIL`/`Evidence:` block, and one trailing blank line per checker block. - fail-only: `fail_only=True`; a passing check emits nothing, a failing check emits the SRS-244 failure block (SRS-244). - command-report: `report_commands=True`; every executed invocation emits the markdown comment header `# Static-Check(Command[<cmd>] (<scan-type>)): <argv joined by single spaces>` (SRS-673) with `<scan-type>` per SRS-699, the checker stdout+stderr wrapped between opening and closing ``` fence lines when non-empty (SRS-689, SRS-700), then the `Result: OK`/`Result: ERROR` line resolved from the checker exit code (SRS-688), then exactly one trailing blank line (SRS-701), on pass and on fail. Configured-but-unavailable checkers are skipped silently with exit code 0 and no output in every mode (SRS-427, SRS-428).
- @see StaticCheckCommand
- @satisfies SRS-427, SRS-428, SRS-669
- fn `def __init__(self, inputs: Sequence[str], extra_args: Sequence[str] | None = None, *, fail_only: bool = False, report_commands: bool = False, timeout: int | None = 300, records: list[dict[str, Any]] | None = None,) -> None` `priv` (L1435-1471)
  - @brief Tool label rendered in the verbose header line; assigned by subclasses.
  - @brief Initialize the static checker with resolved inputs, options, and output mode.
  - @details Resolves `inputs` immediately into `self._files` via `_resolve_files`. Recursive traversal is expressed via `**` glob patterns in `inputs` (e.g., `src/**/*.py`); no separate recursive flag exists (SRS-240, SRS-245). `fail_only` and `report_commands` are mutually exclusive output modes.
  - @param inputs Raw path/pattern/directory entries from the CLI.
  - @param extra_args Additional CLI arguments forwarded to the external tool (may be None).
  - @param fail_only When True, suppress all stdout output for passing checks (SRS-244).
  - @param report_commands When True, render SRS-673 command-report blocks.
  - @param timeout Optional per-invocation subprocess timeout in seconds (default 300).
  - @param records {list[dict[str, Any]] | None} Optional structured execution record sink; when provided, suppresses stdout text block printing and appends execution dicts (SRS-815).
  - @return {None} Function return value.
  - @throws ValueError When `fail_only` and `report_commands` are both True.
  - @satisfies SRS-240, SRS-244, SRS-245, SRS-673, SRS-815
- fn `def is_available(self) -> tuple[bool, str]` (L1478-1484)
  - @brief Probe checker availability before execution (SRS-427).
  - @details Called before every execution path; an unavailable checker is skipped silently with exit code 0 (SRS-428).
  - @return {tuple[bool, str]} Tuple `(available, reason)`; `(True, "")` when available.
- fn `def _check_file(self, filepath: str) -> int` `priv` (L1487-1492)
  - @brief Perform the static analysis for a single file.
  - @param filepath Absolute path of the file to check.
  - @return 0 on pass, non-zero on failure.
- fn `def _directory_command(self, targets: Sequence[str], exclude_args: Sequence[str]) -> list[str]` `priv` (L1495-1505)
  - @brief Build the checker command for one recursive directory-scan invocation.
  - @param targets {Sequence[str]} Absolute root directory paths passed as consecutive checker targets: exactly one entry for the SRS-588 single-root dispatch, every qualifying root in configured root order for the SRS-703 multi-root dispatch.
  - @param exclude_args {Sequence[str]} SRS-590 exclusion argument tokens.
  - @return {list[str]} Full subprocess argument vector.
- fn `def run(self) -> int` (L1511-1545)
  - @brief Execute the static check for all resolved files.
  - @details If the resolved file list is empty a warning is printed to stderr and 0 is returned. Before any file is checked the SRS-427 pre-flight availability probe runs; when the checker is unavailable the checker instance is skipped silently: no output in any mode, exit code 0, no exception raised, and the caller continues with the next configured static-check entry (SRS-428). For each file `_check_file` is called; the overall return code is the maximum of all per-file return codes (0 = all OK, 1 = at least one FAIL). Each checker block carries its own trailing blank line in verbose and command-report modes.
  - @return Exit code: 0 if all files pass (or file list is empty), 1 if any file fails.
  - @satisfies SRS-245, SRS-427, SRS-428, SRS-673
- fn `def run_directory(self, target: str, exclude_dirs: Sequence[str] = ()) -> int` (L1547-1559)
  - @brief Execute one recursive single-root directory-scan checker invocation (SRS-588).
  - @details Delegates to `run_directories` with the single-root target sequence; multi-path-capable entries are dispatched through `run_directories` with every qualifying root instead (SRS-702, SRS-703).
  - @param target {str} Absolute root directory path scanned recursively by the checker.
  - @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through module-native flags (SRS-590).
  - @return {int} Exit code: 0 on pass, 1 on fail.
  - @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699
- fn `def run_directories(self, targets: Sequence[str], exclude_dirs: Sequence[str] = ()) -> int` (L1561-1598)
  - @brief Execute one recursive directory-scan invocation over one or more scan roots.
  - @details Runs the SRS-427 availability pre-flight once; an unavailable checker is skipped silently with no output and exit code 0 while dispatch continues with the next configured entry (SRS-428). Otherwise executes `_directory_command(targets, ...)` exactly once, resolving the subprocess working directory through `_directory_cwd(targets[0])` (SRS-589, SRS-633), and renders one result block per the active output mode with the root paths in place of the filename (SRS-592, SRS-673) and the command-report scan-type token `scan-by-dir` (SRS-699).
  - @param targets {Sequence[str]} Non-empty sequence of absolute root directory paths scanned recursively; multi-path-capable commands receive every qualifying root as consecutive command arguments in one invocation (SRS-703), single-root sequences drive the SRS-588 per-root dispatch.
  - @param exclude_dirs {Sequence[str]} Absolute directory paths excluded through module-native flags (SRS-590).
  - @return {int} Exit code: 0 on pass, 1 on fail.
  - @satisfies SRS-427, SRS-428, SRS-588, SRS-589, SRS-592, SRS-673, SRS-699, SRS-703
- fn `def _directory_cwd(self, target: str) -> str | None` `priv` (L1600-1612)
  - @brief Resolve the subprocess working directory for one directory-scan invocation.
  - @details Base implementation: always None, so directory commands keep the process working directory (SRS-588, SRS-589). Overridden for working-directory-targeted checkers such as Command `cargo` (SRS-633).
  - @param target {str} Absolute root directory path passed as the checker target.
  - @return {Optional[str]} Working directory passed to `subprocess.run`; None inherits the process working directory.
  - @see run_directory, _directory_command
  - @satisfies SRS-589
- fn `def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]` `priv` (L1614-1623)
  - @brief Build the module-native exclusion tokens for one excluded directory.
  - @details Base implementation: no exclusion tokens; `StaticCheckCommand` resolves cmd-native flags per SRS-590.
  - @param exclude_dir {str} Absolute directory path excluded from the recursive scan.
  - @return {list[str]} Exclusion flag and path tokens appended before the target.
  - @satisfies SRS-590
- fn `def _header_line(self, filepath: str) -> str` `priv` (L1629-1638)
  - @brief Build the per-file header line for output.
  - @details Format: `# Static-Check(<LABEL>): <filepath> [<extra_args>]`. When `extra_args` is empty the bracket section is omitted.
  - @param filepath Absolute path of the file being checked.
  - @return Formatted header string including label, filename, and extra args.
- fn `def _execute(self, cmd: Sequence[str], cwd: str | None, target: str, scan_type: str, *, evidence_filter: Callable[[str], str] | None = None, target_count: int = 0,) -> int` `priv` (L1640-1736)
  - @brief Execute one checker argv and render its result block per the active output mode.
  - @details Runs one subprocess per invocation with `check=False`, `capture_output=True`, `text=True`, `cwd=cwd`, and bounded `timeout`. Only configured option tokens (not trailing filesystem target paths) trigger `/bin/sh -c`; when shell mode is needed by configured params, trailing target paths are escaped via `shlex.quote` so filenames containing spaces, quotes, `$`, or shell metacharacters can never inject commands or break quoting. When `evidence_filter` strips every line of non-empty diagnostic output (e.g. fixture-only crate warnings), exit status is normalized to 0.
  - @param cmd {Sequence[str]} Full subprocess argument vector.
  - @param cwd {Optional[str]} Subprocess working directory; None inherits process cwd.
  - @param target {str} File, directory, or config-file path rendered in verbose header.
  - @param scan_type {str} SRS-699 scan-type token (`scan-by-file`, `scan-by-dir`, `scan-by-config`, `scan-by-crate`).
  - @param evidence_filter {Optional[Callable[[str], str]]} Optional transform applied to captured stdout+stderr before block rendering.
  - @param target_count {int} Number of trailing filesystem target tokens in `cmd` to keep strictly data-escaped (never shell-interpreted).
  - @return {int} Checker exit code; 1 when the checker executable is missing or times out.
  - @satisfies SRS-244, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701, SRS-713, SRS-739, SRS-748, SRS-749, SRS-792, SRS-812
- fn `def _render_block(self, cmd: list[str], target: str, rc: int, evidence: str, scan_type: str) -> None` `priv` (L1738-1785)
  - @brief Render one checker result block per the active output mode.
  - @details - command-report: `"# Static-Check(<LABEL> (<scan-type>)): <argv joined by single spaces>"` markdown comment header (SRS-673, SRS-699), then `evidence` when non-empty wrapped between ``` fence lines (SRS-689, SRS-700), then `"Result: OK"` when `rc` is 0 or `"Result: ERROR"` otherwise (SRS-688), then exactly one empty line as the final line of the block (SRS-701). - verbose pass: header, `Result: OK`, one empty line; verbose failure: header, `Result: FAIL`, `Evidence:`, evidence, one empty line (SRS-244, SRS-592). - fail-only pass: no output; fail-only failure: the verbose failure block (SRS-244). Complexity: O(1). Side effects: stdout emission.
  - @param cmd {list[str]} Executed subprocess argument vector.
  - @param target {str} File, directory, or configuration-file path for the verbose header.
  - @param rc {int} Checker exit code.
  - @param evidence {str} Right-stripped checker stdout+stderr, or the English missing-executable diagnostic.
  - @param scan_type {str} SRS-699 scan-type token rendered in the command-report header; ignored by the verbose and fail-only modes.
  - @return {None} Function return value.
  - @satisfies SRS-244, SRS-592, SRS-673, SRS-688, SRS-689, SRS-699, SRS-700, SRS-701
- fn `def _emit_line(self, line: str) -> None` `priv` (L1787-1794)
  - @brief Emit one markdown output line.
  - @details Emits `line` followed by a newline.
  - @param line Line content to emit on stdout.
  - @return {None} Function return value.

### class `class StaticCheckCommand(StaticCheckBase)` : StaticCheckBase (L1797-2067)
- @brief Command static-check class; runs an external command on each resolved file.
- @details The only static-check module (SRS-244), derived from the abstract `StaticCheckBase`; overrides `_check_file` to invoke the user-supplied `cmd` as a subprocess resolved on the user `PATH`. Header label: `Command[<cmd>]`. `cmd` availability is resolved by the SRS-427 pre-flight through `_resolve_command_installation`: `shutil.which(cmd)` on `PATH` first, then the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` executable-regular-file fallback when a project base is supplied. PATH-resolved commands keep the literal `<cmd>` subprocess `argv[0]` form (SRS-244); fallback-resolved commands execute the resolved binary path (SRS-645). An unavailable `cmd` skips this checker silently with no output and no failure contribution while dispatch continues with the next configured entry (SRS-428); the constructor does not raise. Directory-scan execution runs through `run_directory` (SRS-588, SRS-590); config-file scan execution runs through `run_config_file`, which dispatches one project-scoped invocation from a project-managed configuration file (SRS-650, SRS-652).
- @see StaticCheckBase
- @satisfies SRS-244, SRS-427, SRS-428, SRS-650, SRS-652
- fn `def __init__(self, cmd: str, inputs: Sequence[str], extra_args: Sequence[str] | None = None, *, fail_only: bool = False, project_base: Path | None = None, report_commands: bool = False, records: list[dict[str, Any]] | None = None,) -> None` `priv` (L1818-1866)
  - @brief Command static-check class; runs an external command on each resolved file.
  - @brief Initialize the command checker with optional project-local resolution context.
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
  - @details Stores `cmd`, resolves and stores the project base, sets `LABEL` dynamically to `Command[<cmd>]`, and initializes `self._resolved_cmd` to `None`; the fallback binary path is filled by `is_available()` when availability resolves through the SRS-643 project-local fallback and consumed as subprocess `argv[0]`.
  - @param cmd {str} External command name (availability resolved by the SRS-427 pre-flight).
  - @param inputs {Sequence[str]} Raw path/pattern/directory entries from the CLI.
  - @param extra_args {Optional[Sequence[str]} Additional CLI arguments forwarded to the external command.
  - @param fail_only {bool} When True, suppress all stdout output for passing checks (SRS-244).
  - @param project_base {Optional[Path]} Project base enabling the SRS-643 `<prj-base>/node_modules/.bin/<cmd>` availability fallback.
  - @param report_commands {bool} When True, render SRS-673 command-report blocks.
  - @param records {list[dict[str, Any]] | None} Optional collector receiving structured execution records while suppressing stdout text block rendering (SRS-815).
  - @return {None} Function return value.
  - @throws ValueError When `fail_only` and `report_commands` are both True.
  - @see StaticCheckBase
  - @satisfies SRS-244, SRS-427, SRS-428, SRS-650, SRS-652
  - @satisfies SRS-427, SRS-645, SRS-815
- fn `def is_available(self) -> tuple[bool, str]` (L1868-1894)
  - @brief Probe the external command binary through the SRS-643 resolution.
  - @details Delegates to `_resolve_command_installation` (SRS-643): `PATH` resolution first, then the project-local bin probe when a project base is supplied. When availability resolves through the project-local fallback, the resolved executable path is cached in `self._resolved_cmd` and consumed as subprocess `argv[0]` so per-file and directory invocations execute the resolved binary (SRS-645); PATH-resolved commands keep `self._resolved_cmd` as `None` and the literal `<cmd>` `argv[0]` form (SRS-244). On failure `run()`/`run_directory()`/`run_config_file()` skip this checker silently (SRS-427, SRS-428).
  - @return {tuple[bool, str]} `(False, reason)` when neither `shutil.which(self._cmd)` nor the `<prj-base>/node_modules/.bin/<cmd>` fallback resolves an executable regular file; `(True, "")` otherwise.
  - @see _resolve_command_installation
  - @satisfies SRS-427, SRS-428, SRS-643, SRS-645
- fn `def _executable(self) -> str` `priv` (L1896-1905)
  - @brief Resolve the subprocess `argv[0]` for the next invocation.
  - @details Mirrors the SRS-645 execution contract: the fallback binary path is cached by `is_available()` only when `shutil.which(cmd)` misses. Complexity: O(1).
  - @return {str} `self._resolved_cmd` (SRS-643 project-local fallback binary path) when set, otherwise the literal `cmd` token (SRS-244).
  - @satisfies SRS-645
- fn `def _check_file(self, filepath: str) -> int` `priv` (L1907-1927)
  - @brief Run the external command on `filepath` and emit the result block.
  - @details Commands invoke `<cmd> [extra_args...] <filepath>`; entries with effective SRS-785 scan-by-crate mode never reach this path (they dispatch through `dispatch_static_check_for_crate`). Executes `self._resolved_cmd` as `argv[0]` when availability resolved through the SRS-643 project-local fallback, keeping the literal `cmd` `argv[0]` form otherwise (SRS-645, SRS-244). Result rendering follows the active output mode (`StaticCheckBase._execute`).
  - @details Renders the SRS-673 command-report header scan-type token `scan-by-file` (SRS-699).
  - @param filepath Absolute path of the file to analyse.
  - @return 0 when the command exits 0, 1 otherwise.
  - @satisfies SRS-244, SRS-253, SRS-256, SRS-673, SRS-699
- fn `def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]` `priv` (L1929-1944)
  - @brief Build the cmd-native exclusion tokens for one excluded fixture root.
  - @details Dispatches through `_DIR_SCAN_EXCLUDE_BUILDERS` keyed by lowercased `cmd` basename: `cppcheck` -> `["-i", root]`, `eslint` -> `["--ignore-pattern", f"{root}/**"]`, `gosec` -> `["-exclude-dir", root]`, `ruff` -> `["--exclude", root]`; unknown basenames emit no tokens (SRS-590). Complexity: O(1). Side effects: none.
  - @param exclude_dir {str} Project-relative or absolute fixture root path.
  - @return {list[str]} Checker-native exclusion tokens.
  - @satisfies SRS-584, SRS-590
- fn `def _directory_command(self, targets: Sequence[str], exclude_args: Sequence[str]) -> list[str]` `priv` (L1946-1960)
  - @brief Build the external command for one recursive directory-scan invocation.
  - @details Composes `[<resolved-cmd>, <extra_args>..., <exclude_args>..., <targets...>]` where `<resolved-cmd>` uses the SRS-643 local-bin fallback path when resolved there or the literal `cmd` otherwise (SRS-588, SRS-589, SRS-703). Complexity: O(a + t). Side effects: none.
  - @param targets {Sequence[str]} Qualifying scan root paths in configured order.
  - @param exclude_args {Sequence[str]} SRS-590 exclusion tokens for this `cmd`.
  - @return {list[str]} Complete subprocess argument vector.
  - @satisfies SRS-588, SRS-589, SRS-703
- fn `def _directory_cwd(self, target: str) -> str | None` `priv` (L1962-1974)
  - @brief Resolve the subprocess working directory for one directory-scan invocation.
  - @details Returns `str(self._project_base)` when a project base is supplied so project-relative fixture exclusions and checker config files resolve against `--prj-base` regardless of caller cwd (SRS-589, SRS-590). Complexity: O(1). Side effects: none.
  - @param target {str} First qualifying scan root path (unused).
  - @return {Optional[str]} Absolute project base string, or None if unavailable.
  - @satisfies SRS-589, SRS-590
- fn `def run_config_file(self, config_path: str, config_args: Sequence[str]) -> int` (L1976-2004)
  - @brief Execute one project-scoped config-file static-check invocation.
  - @details Runs the SRS-427 availability pre-flight; an unavailable checker is skipped silently with no output and exit code 0 while dispatch continues with the next configured entry (SRS-428). Composes `<resolved-cmd> [params...] [config_args...]` (SRS-650), resolving `argv[0]` through the SRS-643 project-local fallback when availability resolved there (SRS-645), and executes it once with the subprocess working directory set to the stored project base (SRS-650). Renders the result block per the active output mode with `config_path` in place of the filename (SRS-244, SRS-673) and the command-report scan-type token `scan-by-config` (SRS-699).
  - @param config_path {str} Absolute project-managed configuration file path rendered in the verbose header in place of the filename (SRS-652).
  - @param config_args {Sequence[str]} Configuration-file syntax tokens resolved from the entry's `"config-args"` field and appended after the stored `params` (SRS-650).
  - @return {int} Exit code: 0 on pass, 1 on fail.
  - @see dispatch_static_check_config_file
  - @satisfies SRS-427, SRS-428, SRS-645, SRS-650, SRS-652, SRS-673, SRS-699
- fn `def run_crate(self, exclude_dirs: Sequence[str] = ()) -> int` (L2006-2036)
  - @brief Execute one crate-level static-check invocation from the project base.
  - @details Runs the SRS-427 availability pre-flight; composes `<resolved-cmd> [params...]` with no input target (SRS-632) and cwd anchored at `self._project_base` (SRS-785). Filters captured stdout+stderr through `filter_crate_evidence_lines` when `exclude_dirs` is non-empty so fixture-root lines are excluded (SRS-792). Complexity: O(1) plus external command execution. Side effects: subprocess execution and stdout emission.
  - @param exclude_dirs {Sequence[str]} Excluded fixture roots filtered from evidence.
  - @return {int} Exit code: 0 on pass, 1 on fail.
  - @see dispatch_static_check_for_crate, filter_crate_evidence_lines
  - @satisfies SRS-427, SRS-428, SRS-632, SRS-645, SRS-673, SRS-699, SRS-785, SRS-792
- fn `def run_fallback_files(self) -> int` (L2038-2067)
  - @brief Execute one batched per-file fallback invocation from the project base.
  - @details Runs the SRS-427 availability pre-flight; composes `<resolved-cmd> [<params...> <config-fallback-args...>] <files...>` from `self._project_base` (SRS-653, SRS-654), with `--ignoreConfig` already stripped for basename-normalized `tsc` during initialization (SRS-654). Complexity: O(f) plus external command execution. Side effects: subprocess execution and stdout.
  - @return {int} Exit code: 0 on pass or empty files, 1 on fail.
  - @see dispatch_static_check_fallback_files, _filter_tsc_ignore_config_args
  - @satisfies SRS-427, SRS-428, SRS-645, SRS-653, SRS-654, SRS-673, SRS-699

### fn `def run_static_check(argv: Sequence[str]) -> int` (L2075-2112)
- @brief Parse `test-static-check` sub-argv and dispatch to the Command checker.
- @details Expected argument format: `command <cmd> [FILES...]` (SRS-668). The token after `command` is `<cmd>`; all remaining tokens are FILES. Any other first token raises `ReqError` exit code 1. No custom `--recursive` flag is parsed; recursive traversal is expressed via `**` glob patterns in `[FILES]` (e.g., `src/**/*.py`). Dispatches to `StaticCheckCommand(cmd, inputs=FILES)` in verbose output mode (SRS-244).
- @param argv Remaining argument tokens after `test-static-check` (i.e. [subcommand, ...]).
- @return Process exit code from the checker's `run()` method.
- @throws ReqError If the subcommand is missing, is not `command`, or `command` is missing the `<cmd>` argument.
- @satisfies SRS-240, SRS-668

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_arguments_require_shell`|fn|priv|292-309|def _arguments_require_shell(args: Sequence[str]) -> bool|
|`_render_shell_command_line`|fn|priv|312-334|def _render_shell_command_line(command: str, args: Sequen...|
|`_filter_tsc_ignore_config_args`|fn|priv|337-351|def _filter_tsc_ignore_config_args(cmd: str, args: Sequen...|
|`filter_crate_evidence_lines`|fn|pub|354-418|def filter_crate_evidence_lines(evidence: str, excluded_d...|
|`validate_static_check_config`|fn|pub|471-534|def validate_static_check_config(sc_config: object) -> None|
|`entry_scan_by_config`|fn|pub|537-557|def entry_scan_by_config(lang_config: Mapping[str, object...|
|`entry_scan_by_crate`|fn|pub|560-580|def entry_scan_by_crate(lang_config: Mapping[str, object]...|
|`entry_config_scan_file`|fn|pub|583-610|def entry_config_scan_file(lang_config: Mapping[str, obje...|
|`entry_config_scan_spec`|fn|pub|613-654|def entry_config_scan_spec(lang_config: Mapping[str, obje...|
|`entry_config_scan_allows`|fn|pub|657-679|def entry_config_scan_allows(lang_config: Mapping[str, ob...|
|`entry_scan_by_dir`|fn|pub|682-701|def entry_scan_by_dir(lang_config: Mapping[str, object]) ...|
|`entry_multi_path_capable`|fn|pub|704-718|def entry_multi_path_capable(lang_config: Mapping[str, ob...|
|`is_static_check_entry_available`|fn|pub|721-747|def is_static_check_entry_available(lang_config: Mapping[...|
|`_split_csv_like_tokens`|fn|priv|755-787|def _split_csv_like_tokens(spec_rhs: str) -> list[str]|
|`parse_enable_static_check`|fn|pub|790-859|def parse_enable_static_check(spec: str) -> tuple[str, dict]|
|`_build_command_checker`|fn|priv|867-920|def _build_command_checker(lang_config: dict, *, inputs: ...|
|`dispatch_static_check_for_file`|fn|pub|923-976|def dispatch_static_check_for_file(filepath: str, lang_co...|
|`dispatch_static_check_for_directory`|fn|pub|979-1026|def dispatch_static_check_for_directory(dirpath: str, lan...|
|`dispatch_static_check_for_directories`|fn|pub|1029-1077|def dispatch_static_check_for_directories(dirpaths: Seque...|
|`dispatch_static_check_config_file`|fn|pub|1080-1137|def dispatch_static_check_config_file(lang_config: dict, ...|
|`dispatch_static_check_for_crate`|fn|pub|1140-1186|def dispatch_static_check_for_crate(lang_config: dict, *,...|
|`dispatch_static_check_fallback_files`|fn|pub|1189-1241|def dispatch_static_check_fallback_files(file_paths: Sequ...|
|`_resolve_command_installation`|fn|priv|1249-1275|def _resolve_command_installation(cmd: str, prj_base: str...|
|`_audit_command_entry_installation`|fn|priv|1278-1309|def _audit_command_entry_installation(entry: Mapping[str,...|
|`audit_static_check_installation`|fn|pub|1312-1346|def audit_static_check_installation(static_check_config: ...|
|`_resolve_files`|fn|priv|1354-1394|def _resolve_files(inputs: Sequence[str]) -> list[str]|
|`StaticCheckBase`|class|pub|1402-1794|class StaticCheckBase(abc.ABC)|
|`StaticCheckBase.__init__`|fn|priv|1435-1471|def __init__(self, inputs: Sequence[str], extra_args: Seq...|
|`StaticCheckBase.is_available`|fn|pub|1478-1484|def is_available(self) -> tuple[bool, str]|
|`StaticCheckBase._check_file`|fn|priv|1487-1492|def _check_file(self, filepath: str) -> int|
|`StaticCheckBase._directory_command`|fn|priv|1495-1505|def _directory_command(self, targets: Sequence[str], excl...|
|`StaticCheckBase.run`|fn|pub|1511-1545|def run(self) -> int|
|`StaticCheckBase.run_directory`|fn|pub|1547-1559|def run_directory(self, target: str, exclude_dirs: Sequen...|
|`StaticCheckBase.run_directories`|fn|pub|1561-1598|def run_directories(self, targets: Sequence[str], exclude...|
|`StaticCheckBase._directory_cwd`|fn|priv|1600-1612|def _directory_cwd(self, target: str) -> str | None|
|`StaticCheckBase._dir_exclude_tokens`|fn|priv|1614-1623|def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]|
|`StaticCheckBase._header_line`|fn|priv|1629-1638|def _header_line(self, filepath: str) -> str|
|`StaticCheckBase._execute`|fn|priv|1640-1736|def _execute(self, cmd: Sequence[str], cwd: str | None, t...|
|`StaticCheckBase._render_block`|fn|priv|1738-1785|def _render_block(self, cmd: list[str], target: str, rc: ...|
|`StaticCheckBase._emit_line`|fn|priv|1787-1794|def _emit_line(self, line: str) -> None|
|`StaticCheckCommand`|class|pub|1797-2067|class StaticCheckCommand(StaticCheckBase)|
|`StaticCheckCommand.__init__`|fn|priv|1818-1866|def __init__(self, cmd: str, inputs: Sequence[str], extra...|
|`StaticCheckCommand.is_available`|fn|pub|1868-1894|def is_available(self) -> tuple[bool, str]|
|`StaticCheckCommand._executable`|fn|priv|1896-1905|def _executable(self) -> str|
|`StaticCheckCommand._check_file`|fn|priv|1907-1927|def _check_file(self, filepath: str) -> int|
|`StaticCheckCommand._dir_exclude_tokens`|fn|priv|1929-1944|def _dir_exclude_tokens(self, exclude_dir: str) -> list[str]|
|`StaticCheckCommand._directory_command`|fn|priv|1946-1960|def _directory_command(self, targets: Sequence[str], excl...|
|`StaticCheckCommand._directory_cwd`|fn|priv|1962-1974|def _directory_cwd(self, target: str) -> str | None|
|`StaticCheckCommand.run_config_file`|fn|pub|1976-2004|def run_config_file(self, config_path: str, config_args: ...|
|`StaticCheckCommand.run_crate`|fn|pub|2006-2036|def run_crate(self, exclude_dirs: Sequence[str] = ()) -> int|
|`StaticCheckCommand.run_fallback_files`|fn|pub|2038-2067|def run_fallback_files(self) -> int|
|`run_static_check`|fn|pub|2075-2112|def run_static_check(argv: Sequence[str]) -> int|


---

# table_style.py | Python | 199L | 25 symbols | 2 imports | 26 comments
> Path: `src/usereq/table_style.py`
- @brief Canonical glyph set and border composers for every CLI-generated table.
- @details Single authoritative definition of the CLI table rendering style (SRS-636,
SRS-637, SRS-638): rounded corner borders, single-line content and inter-row
separators, and the double-line header-to-content separator. Pure formatting module
with no I/O and no intra-package dependencies so `usereq.config_cli` and `usereq.cli`
can both consume it.

## Imports
```
from __future__ import annotations
from collections.abc import Sequence
```

## Definitions

- var `TABLE_TOP_LEFT = "╭"` (L17)
- var `TABLE_TOP_RIGHT = "╮"` (L20)
- @brief Rounded top-left corner glyph of the top border (SRS-636).
- var `TABLE_BOTTOM_LEFT = "╰"` (L23)
- @brief Rounded top-right corner glyph of the top border (SRS-636).
- var `TABLE_BOTTOM_RIGHT = "╯"` (L26)
- @brief Rounded bottom-left corner glyph of the bottom border (SRS-636).
- var `TABLE_HORIZONTAL = "─"` (L29)
- @brief Rounded bottom-right corner glyph of the bottom border (SRS-636).
- var `TABLE_VERTICAL = "│"` (L32)
- @brief Single-line horizontal filler glyph of content borders (SRS-636).
- var `TABLE_TOP_JUNCTION = "┬"` (L35)
- @brief Single-line vertical separator glyph of content rows (SRS-636).
- var `TABLE_BOTTOM_JUNCTION = "┴"` (L38)
- @brief Single-line column junction glyph of the top border (SRS-636).
- var `TABLE_ROW_LEFT = "├"` (L41)
- @brief Single-line column junction glyph of the bottom border (SRS-636).
- var `TABLE_ROW_JUNCTION = "┼"` (L44)
- @brief Single-line left junction glyph of an inter-row separator (SRS-638).
- var `TABLE_ROW_RIGHT = "┤"` (L47)
- @brief Single-line column junction glyph of an inter-row separator (SRS-638).
- var `TABLE_HEADER_FILL = "═"` (L50)
- @brief Single-line right junction glyph of an inter-row separator (SRS-638).
- var `TABLE_HEADER_LEFT = "╞"` (L53)
- @brief Double-line horizontal filler glyph of the header separator (SRS-637).
- var `TABLE_HEADER_JUNCTION = "╪"` (L56)
- @brief Double-line left junction glyph of the header separator (SRS-637).
- var `TABLE_HEADER_RIGHT = "╡"` (L59)
- @brief Double-line column junction glyph of the header separator (SRS-637).
- var `TABLE_BORDER_GLYPHS = frozenset(` (L62)
- @brief Double-line right junction glyph of the header separator (SRS-637).
- var `TABLE_HEADER_DOWN_JUNCTION = "╤"` (L84)
- @brief Every structural table glyph subject to ANSI border colorization (SRS-049).
- @details Cell payload characters never appear in this set, so colorization preserves payload text.
- var `TABLE_HEADER_UP_JUNCTION = "╧"` (L87)
- @brief Downward single-vertical double-horizontal junction glyph reserved by the SRS-641 separator vocabulary.
- var `TABLE_BASE_GLYPHS = frozenset(` (L90)
- @brief Upward single-vertical double-horizontal junction glyph reserved by the SRS-641 separator vocabulary.
- var `TABLE_SEPARATOR_GLYPHS = frozenset(` (L109)
- @brief Single-line base glyph set permitted in every CLI-generated table (SRS-641).
- @details Rounded corners `╭╮╰╯`, content separator `│`, horizontal filler `─`, top and bottom column junctions `┬┴`, and inter-row separator junctions `├┼┤`; table cell payload characters never belong to this set.
- @satisfies SRS-641
- var `TABLE_STRUCTURAL_GLYPHS = TABLE_BASE_GLYPHS | TABLE_SEPARATOR_GLYPHS` (L123)
- @brief Double-line separator glyph set permitted in every CLI-generated table (SRS-641).
- @details Header-separator glyphs `═╞╪╡` emitted by `header_separator` plus the vocabulary-reserved junctions `╤` and `╧`; no composer emits the reserved junctions today.
- @satisfies SRS-641
### fn `def top_border(widths: Sequence[int]) -> str` (L131-145)
- @brief Complete structural glyph vocabulary of every CLI-generated table (SRS-641).
- @brief Render the rounded top border line of one table.
- @details Union of `TABLE_BASE_GLYPHS` and `TABLE_SEPARATOR_GLYPHS`; every structural character of every CLI-generated table MUST belong to this 17-glyph set (SRS-641), while cell content colors and fonts stay unconstrained (SRS-642).
- @details Composes TABLE_TOP_LEFT, one TABLE_HORIZONTAL filler segment of `width + 2` cells per column (one padding space per cell side), TABLE_TOP_JUNCTION between adjacent columns, and TABLE_TOP_RIGHT (SRS-636).
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Top border line such as `╭─────┬───────╮`.
- @satisfies SRS-641, SRS-642
- @satisfies SRS-636

### fn `def header_separator(widths: Sequence[int]) -> str` (L148-165)
- @brief Render the double-line separator between the header row and the content rows.
- @details Composes TABLE_HEADER_LEFT, one TABLE_HEADER_FILL segment of `width + 2` cells per column, TABLE_HEADER_JUNCTION between adjacent columns, and TABLE_HEADER_RIGHT (SRS-637). Rendered exactly once per table, directly below the header row, so it stays the only double line of the table.
- @param widths {Sequence[int]} Column widths, one entry per table column.
- @return {str} Header separator line such as `╞═════╪═══════╡`.
- @satisfies SRS-637

### fn `def row_separator(widths: Sequence[int]) -> str` (L168-182)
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
|`top_border`|fn|pub|131-145|def top_border(widths: Sequence[int]) -> str|
|`header_separator`|fn|pub|148-165|def header_separator(widths: Sequence[int]) -> str|
|`row_separator`|fn|pub|168-182|def row_separator(widths: Sequence[int]) -> str|
|`bottom_border`|fn|pub|185-199|def bottom_border(widths: Sequence[int]) -> str|


---

# token_counter.py | Python | 123L | 7 symbols | 2 imports | 8 comments
> Path: `src/usereq/token_counter.py`
- @brief Token and character counting for generated output.
- @details Uses tiktoken for accurate token counting compatible with OpenAI/Claude models.

## Imports
```
import os
import tiktoken  # pyright: ignore[reportMissingImports]
```

## Definitions

### class `class TokenCounter` (L14-47)
- @brief Count tokens using tiktoken encoding (cl100k_base by default).
- @details Wrapper around tiktoken encoding to simplify token counting operations.
- fn `def __init__(self, encoding_name: str = "cl100k_base")` `priv` (L19-26)
  - @brief Count tokens using tiktoken encoding (cl100k_base by default).
  - @brief Initialize token counter with a specific tiktoken encoding.
  - @details Wrapper around tiktoken encoding to simplify token counting operations.
  - @details Implements the __init__ function behavior with deterministic control flow.
  - @param encoding_name Name of tiktoken encoding used for tokenization.
  - @return {None} Function return value.
- fn `def count_tokens(self, content: str) -> int` (L28-37)
  - @brief Count tokens in content string.
  - @details Uses `disallowed_special=()` to allow special tokens in input without raising errors. Returns 0 on failure.
  - @param content The text content to tokenize.
  - @return Integer count of tokens.
- fn `def count_chars(content: str) -> int` (L40-47)
  - @brief Count characters in content string.
  - @details Implements the count_chars function behavior with deterministic control flow.
  - @param content The text string.
  - @return Integer count of characters.

### fn `def count_file_metrics(content: str, encoding_name: str = "cl100k_base") -> dict` (L50-63)
- @brief Count tokens and chars for a content string.
- @details Implements the count_file_metrics function behavior with deterministic control flow.
- @param content The text content to measure.
- @param encoding_name The tiktoken encoding name (default: "cl100k_base").
- @return Dictionary with keys 'tokens' (int) and 'chars' (int).

### fn `def count_files_metrics(file_paths: list, encoding_name: str = "cl100k_base") -> list` (L66-92)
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
|`TokenCounter`|class|pub|14-47|class TokenCounter|
|`TokenCounter.__init__`|fn|priv|19-26|def __init__(self, encoding_name: str = "cl100k_base")|
|`TokenCounter.count_tokens`|fn|pub|28-37|def count_tokens(self, content: str) -> int|
|`TokenCounter.count_chars`|fn|pub|40-47|def count_chars(content: str) -> int|
|`count_file_metrics`|fn|pub|50-63|def count_file_metrics(content: str, encoding_name: str =...|
|`count_files_metrics`|fn|pub|66-92|def count_files_metrics(file_paths: list, encoding_name: ...|
|`format_pack_summary`|fn|pub|95-123|def format_pack_summary(results: list) -> str|


---

# workflow_state.py | Python | 394L | 8 symbols | 8 imports | 10 comments
> Path: `src/usereq/workflow_state.py`
- @brief Read-only Git repository state and deterministic content-hash snapshot tool.
- @details Implements `workflow-state --prj-base PRJ_BASE [--json]` using NUL-delimited
Git porcelain (`status --porcelain=v1 -z --untracked-files=all`), HEAD probes
supporting normal, detached, and unborn repositories, strict project-base scoping for
multi-project repositories, and deterministic length/NUL-framed SHA-256 hashing over
all non-ignored contained working-tree files under `--prj-base`. Never mutates disk.
- @satisfies SRS-817, SRS-818

## Imports
```
from __future__ import annotations
import hashlib
import os
import subprocess  # nosec B404
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from .project_files import ProjectScanError, resolve_contained_path
```

## Definitions

### fn `def _run_git_bytes(cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]` `priv` (L27-48)
- @brief Schema version emitted by `workflow-state --json` payloads.
- @brief Execute a read-only Git subprocess capturing raw stdout/stderr bytes.
- @param cwd {Path} Working directory passed to `git -C`.
- @param args {Sequence[str]} Git subcommand and option tokens.
- @return {subprocess.CompletedProcess[bytes]} Completed process result with raw bytes.
- @throws {ValueError} When `git` is missing, times out, or fails to spawn.
- @satisfies SRS-817, SRS-818

### fn `def _resolve_git_root(resolved_prj: Path) -> Path` `priv` (L51-81)
- @brief Resolve and validate the enclosing Git work-tree root for `resolved_prj`.
- @details Fails closed with `ValueError` whenever `resolved_prj` is outside a Git work tree or Git probes fail. Complexity: O(1) process spawns. Side effects: read-only Git probes.
- @param resolved_prj {Path} Resolved canonical project base directory.
- @return {Path} Resolved canonical Git repository top-level directory.
- @throws {ValueError} When `resolved_prj` is not inside a Git work tree.
- @satisfies SRS-817

### fn `def _probe_head_state(resolved_git: Path) -> tuple[str | None, str | None, str]` `priv` (L84-111)
- @brief Probe current branch, HEAD commit hash, and HEAD state (normal/detached/unborn).
- @details Uses `git rev-parse --verify --quiet HEAD` and `git symbolic-ref --quiet --short HEAD` so unborn repositories return `(branch_name, None, "unborn")`, detached HEADs return `(None, sha, "detached")`, and normal branches return `(branch_name, sha, "branch")`. Complexity: O(1).
- @param resolved_git {Path} Resolved Git work-tree root directory.
- @return {tuple[str | None, str | None, str]} Tuple `(branch, head_commit, head_state)`.
- @satisfies SRS-817

### fn `def _to_project_relative(git_rel_path: str, rel_prj_path: str) -> str | None` `priv` (L114-133)
- @brief Filter a Git-root-relative path to `--prj-base` and strip `rel_prj_path/`.
- @param git_rel_path {str} POSIX path relative to `git_base`.
- @param rel_prj_path {str} Project-base path relative to `git_base` (`"."` at root).
- @return {str | None} Project-relative POSIX path, or None if outside `--prj-base`.
- @satisfies SRS-817

### fn `def _parse_porcelain_z(raw_bytes: bytes, rel_prj_path: str) -> dict[str, Any]` `priv` (L136-229)
- @brief Parse NUL-delimited `git status --porcelain=v1 -z` output scoped to `--prj-base`.
- @details Accurately consumes two NUL-terminated tokens for rename/copy (`R`/`C`) entries (`XY new_path\\0orig_path\\0`), filters strictly to `rel_prj_path`, strips `rel_prj_path/`, and classifies project-relative paths into sorted `staged`, `unstaged`, `untracked`, `deleted`, and `renamed` lists. Complexity: O(N log N).
- @param raw_bytes {bytes} Raw stdout bytes from `git status --porcelain=v1 -z`.
- @param rel_prj_path {str} Project-base path relative to `git_base` (`"."` at root).
- @return {dict[str, Any]} Sorted status buckets (`staged`, `unstaged`, `untracked`, `deleted`, `renamed`).
- @satisfies SRS-817

### fn `def _compute_content_hash(resolved_prj: Path) -> str` `priv` (L232-307)
- @brief Compute deterministic length/NUL-framed SHA-256 over contained working-tree files.
- @details Enumerates all non-ignored tracked and untracked files under `resolved_prj` via `git ls-files -z --cached --others --exclude-standard -- .`, validates strict containment, sorts project-relative POSIX paths lexicographically, and feeds length/NUL-framed path + working-tree byte records into SHA-256 so any file edit, addition, deletion, rename, or Markdown change alters the hash even without HEAD changes. Complexity: O(N log N + B) over N files and B total bytes. Side effects: read-only Git invocation and file reads.
- @param resolved_prj {Path} Resolved canonical project base directory.
- @return {str} Lowercase 64-character hexadecimal SHA-256 digest.
- @throws {ValueError} When `git ls-files` fails.
- @satisfies SRS-818

### fn `def collect_workflow_state(project_base: Path) -> dict[str, Any]` (L310-363)
- @brief Collect read-only Git workflow state and working-tree content hash for `--prj-base`.
- @details Resolves canonical `prj_base` and enclosing `git_base` (failing closed outside Git), probes branch and HEAD state (normal, detached, unborn), parses NUL-delimited Git porcelain filtered strictly to `prj_base`, and computes a deterministic length/NUL-framed SHA-256 `content_hash` over all non-ignored contained working-tree files under `prj_base`. Complexity: O(N log N + B) over N project files and B bytes. Side effects: none (strictly read-only Git probes and file reads).
- @param project_base {Path} Target project base directory.
- @return {dict[str, Any]} Schema-v1 workflow-state payload dictionary.
- @throws {ValueError} When `project_base` does not exist, is outside Git, or Git fails.
- @satisfies SRS-817, SRS-818

### fn `def format_workflow_state_text(report: dict[str, Any]) -> str` (L366-394)
- @brief Render a `workflow-state` payload as concise human-readable text.
- @details Formats project/git roots, branch, HEAD state/commit, cleanliness, content hash, and non-empty status buckets. Complexity: O(M) over M changed entries. Side effects: none.
- @param report {dict[str, Any]} Structured payload returned by `collect_workflow_state`.
- @return {str} Multi-line plain-text summary.
- @satisfies SRS-817, SRS-818

## Symbol Index
|Symbol|Kind|Vis|Lines|Sig|
|---|---|---|---|---|
|`_run_git_bytes`|fn|priv|27-48|def _run_git_bytes(cwd: Path, args: Sequence[str]) -> sub...|
|`_resolve_git_root`|fn|priv|51-81|def _resolve_git_root(resolved_prj: Path) -> Path|
|`_probe_head_state`|fn|priv|84-111|def _probe_head_state(resolved_git: Path) -> tuple[str | ...|
|`_to_project_relative`|fn|priv|114-133|def _to_project_relative(git_rel_path: str, rel_prj_path:...|
|`_parse_porcelain_z`|fn|priv|136-229|def _parse_porcelain_z(raw_bytes: bytes, rel_prj_path: st...|
|`_compute_content_hash`|fn|priv|232-307|def _compute_content_hash(resolved_prj: Path) -> str|
|`collect_workflow_state`|fn|pub|310-363|def collect_workflow_state(project_base: Path) -> dict[st...|
|`format_workflow_state_text`|fn|pub|366-394|def format_workflow_state_text(report: dict[str, Any]) ->...|


---

## Traceability Index (SRS -> Symbols)

| Requirement ID | Symbols |
|---|---|
| **PRM-109** | `src/usereq/skill_render.py:referenced_templates (L112)` |
| **PRM-155** | `src/usereq/skill_render.py:load_protocol (L122)` |
| **PRM-160** | `src/usereq/skill_render.py:_check_prompt_structure (L191)` |
| **PRM-166** | `src/usereq/skill_render.py:load_protocol (L122)` |
| **PRM-397** | `src/usereq/skill_render.py:_check_prompt_structure (L191)` |
| **PRM-422** | `src/usereq/skill_render.py:_check_prompt_structure (L191)` |
| **SRS-035** | `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-036** | `src/usereq/cli.py:_format_install_table (L4665)` |
| **SRS-049** | `src/usereq/cli.py:_format_install_table (L4665)` |
| **SRS-056** | `src/usereq/__init__.py:main (L31)`, `src/usereq/__init__.py:__getattr__ (L47)` |
| **SRS-064** | `src/usereq/cli.py:load_persisted_providers (L2757)`, `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-095** | `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py (file)`, `src/usereq/skill_render.py:_check_prompt_structure (L191)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-131** | `src/usereq/cli.py:SUPPORTED_EXTENSIONS (L4784)`, `src/usereq/compress.py:EXT_LANG_MAP (L19)`, `src/usereq/generate_markdown.py:EXT_LANG_MAP (L28)`, `src/usereq/static_check.py:STATIC_CHECK_EXT_TO_LANG (L162)` |
| **SRS-177** | `src/usereq/cli.py:run_summarize (L5681)` |
| **SRS-179** | `src/usereq/cli.py:run_compress_cmd (L5815)` |
| **SRS-180** | `src/usereq/cli.py:_collect_source_files (L4847)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_compress_cmd (L5815)`, `src/usereq/cli.py:run_find (L5837)`, `src/usereq/project_files.py:collect_project_files (L221)` |
| **SRS-181** | `src/usereq/cli.py:_collect_source_files (L4847)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_compress_cmd (L5815)`, `src/usereq/project_files.py (file)`, `src/usereq/project_files.py:ProjectScanError (L46)`, `src/usereq/project_files.py:_probe_git_work_tree (L170)`, `src/usereq/project_files.py:collect_project_files (L221)`, `src/usereq/srs_tools.py:_walk_supported_files (L690)` |
| **SRS-234** | `src/usereq/cli.py:run_files_summarize (L5612)` |
| **SRS-235** | `src/usereq/cli.py:run_summarize (L5681)` |
| **SRS-236** | `src/usereq/cli.py:run_files_find (L5653)` |
| **SRS-237** | `src/usereq/cli.py:run_find (L5837)` |
| **SRS-240** | `src/usereq/static_check.py:__init__ (L1435)`, `src/usereq/static_check.py:run_static_check (L2075)` |
| **SRS-244** | `src/usereq/static_check.py:_build_command_checker (L867)`, `src/usereq/static_check.py:__init__ (L1435)`, `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)`, `src/usereq/static_check.py:StaticCheckCommand (L1797)`, `src/usereq/static_check.py:_check_file (L1907)` |
| **SRS-245** | `src/usereq/static_check.py:__init__ (L1435)`, `src/usereq/static_check.py:run (L1511)` |
| **SRS-248** | `src/usereq/cli.py:apply_enable_static_check_specs (L3008)` |
| **SRS-249** | `src/usereq/config_schema.py:STATIC_CHECK_LANGUAGES (L183)`, `src/usereq/static_check.py:STATIC_CHECK_LANG_CANONICAL (L116)` |
| **SRS-250** | `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/static_check.py:_build_command_checker (L867)` |
| **SRS-251** | `src/usereq/cli.py:apply_enable_static_check_specs (L3008)` |
| **SRS-253** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:_check_file (L1907)` |
| **SRS-254** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)` |
| **SRS-255** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)` |
| **SRS-256** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:_check_file (L1907)` |
| **SRS-257** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-258** | `src/usereq/static_check.py:STATIC_CHECK_LANG_CANONICAL (L116)` |
| **SRS-259** | `src/usereq/static_check.py:STATIC_CHECK_EXT_TO_LANG (L162)` |
| **SRS-261** | `src/usereq/static_check.py:_build_command_checker (L867)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)` |
| **SRS-274** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:_collect_source_resources (L157)`, `src/usereq/archive_check.py:_verify_archive_resource_map (L304)`, `src/usereq/archive_check.py:_verify_wheel (L364)`, `src/usereq/archive_check.py:_verify_sdist (L424)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)` |
| **SRS-275** | `src/usereq/cli.py:validate_provider_name (L273)`, `src/usereq/cli.py:resolve_provider_configs (L296)`, `src/usereq/cli.py:build_parser (L460)`, `src/usereq/cli.py:apply_enabled_providers (L2951)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-276** | `src/usereq/cli.py:apply_enabled_providers (L2951)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-278** | `src/usereq/cli.py:validate_provider_name (L273)`, `src/usereq/cli.py:apply_enabled_providers (L2951)` |
| **SRS-279** | `src/usereq/cli.py:resolve_provider_configs (L296)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:load_persisted_providers (L2757)`, `src/usereq/cli.py:apply_enabled_providers (L2951)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-288** | `src/usereq/cli.py:get_global_config_path (L127)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:_read_config_payload (L2800)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:apply_auto_install_config (L3141)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:write_project_config (L714)` |
| **SRS-290** | `src/usereq/cli.py:_format_install_table (L4665)` |
| **SRS-291** | `src/usereq/cli.py:_format_install_table (L4665)` |
| **SRS-301** | `src/usereq/cli.py:_static_check_entry_identity (L2733)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)` |
| **SRS-310** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:_read_project_payload (L2855)` |
| **SRS-311** | `src/usereq/cli.py:run_git_check (L5038)` |
| **SRS-312** | `src/usereq/cli.py:run_git_check (L5038)` |
| **SRS-313** | `src/usereq/cli.py:run_docs_check (L5099)` |
| **SRS-314** | `src/usereq/cli.py:run_docs_check (L5099)` |
| **SRS-315** | `src/usereq/cli.py:run_docs_check (L5099)` |
| **SRS-316** | `src/usereq/cli.py:run_docs_check (L5099)` |
| **SRS-317** | `src/usereq/cli.py:run_docs_check (L5099)` |
| **SRS-318** | `src/usereq/cli.py:run_git_wt_name (L5237)` |
| **SRS-319** | `src/usereq/cli.py:sanitize_branch_name (L2462)`, `src/usereq/cli.py:_list_git_worktrees (L5146)`, `src/usereq/cli.py:_git_branch_exists (L5206)`, `src/usereq/cli.py:run_git_wt_name (L5237)` |
| **SRS-320** | `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-321** | `src/usereq/cli.py:validate_wt_name (L2472)`, `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-322** | `src/usereq/cli.py:_list_git_worktrees (L5146)`, `src/usereq/cli.py:_git_branch_exists (L5206)`, `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-326** | `src/usereq/cli.py:validate_wt_name (L2472)`, `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-327** | `src/usereq/cli.py:_list_git_worktrees (L5146)`, `src/usereq/cli.py:_git_branch_exists (L5206)`, `src/usereq/cli.py:_worktree_path_exists_exact (L5292)`, `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-328** | `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-331** | `src/usereq/cli.py:_rollback_worktree_create (L5307)`, `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-332** | `src/usereq/cli.py:_git_branch_exists (L5206)`, `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-335** | `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-336** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/project_files.py:_matches_fixture_roots (L205)` |
| **SRS-343** | `src/usereq/cli.py:_installed_tool_uses_registry_source (L1420)`, `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-344** | `src/usereq/cli.py:run_uninstall (L1551)` |
| **SRS-345** | `src/usereq/cli.py:get_release_check_idle_file_path (L1851)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-346** | `src/usereq/cli.py:run_uninstall (L1551)`, `src/usereq/cli.py:cleanup_release_check_idle_state_cache (L1869)` |
| **SRS-348** | `src/usereq/cli.py:should_execute_release_check (L1958)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-349** | `src/usereq/cli.py:write_release_check_idle_state (L2041)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-350** | `src/usereq/cli.py:write_failed_release_check_idle_state (L2063)`, `src/usereq/cli.py:persist_failed_release_check_idle_state (L2095)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-351** | `src/usereq/cli.py:write_failed_release_check_idle_state (L2063)`, `src/usereq/cli.py:persist_failed_release_check_idle_state (L2095)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-354** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-359** | `src/usereq/cli.py:ensure_doc_directory (L2262)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_schema.py:find_removed_project_config_keys (L115)`, `src/usereq/config_schema.py:format_removed_project_config_keys_error (L125)`, `src/usereq/config_schema.py:format_removed_project_config_key_path_error (L145)`, `src/usereq/srs_tools.py:_resolve_contained_srs_path (L657)`, `src/usereq/srs_tools.py:build_traceability_matrix (L845)`, `src/usereq/srs_tools.py:compute_impact (L961)`, `src/usereq/srs_tools.py:diff_srs_against_git (L1032)`, `src/usereq/srs_tools.py:renumber_srs (L1165)`, `src/usereq/srs_tools.py:build_project_context (L1401)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-360** | `src/usereq/cli.py:guidelines_dir (L171)`, `src/usereq/cli.py:generate_guidelines_file_names (L3260)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-361** | `src/usereq/cli.py:ensure_test_directory (L2300)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_schema.py:find_removed_project_config_keys (L115)`, `src/usereq/config_schema.py:format_removed_project_config_keys_error (L125)`, `src/usereq/config_schema.py:format_removed_project_config_key_path_error (L145)`, `src/usereq/srs_tools.py:build_traceability_matrix (L845)`, `src/usereq/srs_tools.py:compute_impact (L961)`, `src/usereq/srs_tools.py:diff_srs_against_git (L1032)`, `src/usereq/srs_tools.py:renumber_srs (L1165)`, `src/usereq/srs_tools.py:build_project_context (L1401)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-362** | `src/usereq/cli.py:ensure_src_directory (L2338)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:_resolve_project_src_dirs (L6710)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_schema.py:find_removed_project_config_keys (L115)`, `src/usereq/config_schema.py:format_removed_project_config_keys_error (L125)`, `src/usereq/config_schema.py:format_removed_project_config_key_path_error (L145)`, `src/usereq/srs_tools.py:build_traceability_matrix (L845)`, `src/usereq/srs_tools.py:compute_impact (L961)`, `src/usereq/srs_tools.py:diff_srs_against_git (L1032)`, `src/usereq/srs_tools.py:renumber_srs (L1165)`, `src/usereq/srs_tools.py:build_project_context (L1401)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-364** | `src/usereq/cli.py:validate_provider_name (L273)`, `src/usereq/cli.py:resolve_provider_configs (L296)`, `src/usereq/cli.py:build_parser (L460)` |
| **SRS-381** | `src/usereq/cli.py:home_dir (L116)`, `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:remove_generated_resources (L3820)`, `src/usereq/cli.py:_provider_skill_installed (L3961)`, `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)`, `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run_uninstall_providers (L4200)`, `src/usereq/cli.py:run_show (L4219)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-382** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-383** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-384** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-385** | `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-386** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-387** | `src/usereq/cli.py:home_dir (L116)`, `src/usereq/cli.py:get_global_config_path (L127)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:_read_config_payload (L2800)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:run (L4467)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:ensure_config_file (L690)`, `src/usereq/config_cli.py:write_project_config (L714)` |
| **SRS-388** | `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:run (L4467)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)` |
| **SRS-391** | `src/usereq/cli.py:resolve_git_root (L2433)`, `src/usereq/cli.py:run_git_check (L5038)`, `src/usereq/cli.py:run_git_wt_name (L5237)`, `src/usereq/cli.py:run_git_wt_create (L5370)`, `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-392** | `src/usereq/cli.py:ensure_doc_directory (L2262)`, `src/usereq/cli.py:ensure_test_directory (L2300)`, `src/usereq/cli.py:ensure_src_directory (L2338)`, `src/usereq/cli.py:make_relative_if_contains_project (L2376)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:_collect_source_files (L4847)`, `src/usereq/cli.py:_require_prj_base (L4965)`, `src/usereq/cli.py:run_docs_check (L5099)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_references (L5720)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/cli.py:_resolve_project_base (L6697)`, `src/usereq/cli.py:_resolve_project_src_dirs (L6710)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/cli.py:run_context (L7063)`, `src/usereq/cli.py:run_init (L7255)`, `src/usereq/cli.py:_resolve_srs_file_for_cli (L7282)`, `src/usereq/cli.py:run_srs_lint (L7315)`, `src/usereq/cli.py:run_trace (L7333)`, `src/usereq/cli.py:run_srs_diff (L7364)`, `src/usereq/cli.py:run_impact (L7399)`, `src/usereq/cli.py:run_srs_renumber (L7441)`, `src/usereq/project_files.py (file)`, `src/usereq/project_files.py:ProjectScanError (L46)`, `src/usereq/project_files.py:_is_absolute_or_drive_path (L56)`, `src/usereq/project_files.py:_has_symlink_component (L76)`, `src/usereq/project_files.py:resolve_contained_path (L92)`, `src/usereq/project_files.py:collect_project_files (L221)`, `src/usereq/srs_tools.py:_resolve_contained_srs_path (L657)`, `src/usereq/srs_tools.py:_walk_supported_files (L690)`, `src/usereq/srs_tools.py:_resolve_included_files (L782)` |
| **SRS-393** | `src/usereq/cli.py:_require_git_base_value (L5004)`, `src/usereq/cli.py:_require_git_base (L5024)` |
| **SRS-394** | `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:_require_prj_base (L4965)`, `src/usereq/cli.py:_require_git_base_value (L5004)`, `src/usereq/cli.py:_require_git_base (L5024)`, `src/usereq/cli.py:_resolve_project_base (L6697)`, `src/usereq/config_cli.py:write_project_config (L714)` |
| **SRS-395** | `src/usereq/cli.py:_require_prj_base (L4965)`, `src/usereq/cli.py:_optional_prj_base (L4988)`, `src/usereq/cli.py:_require_git_base_value (L5004)`, `src/usereq/cli.py:_require_git_base (L5024)`, `src/usereq/cli.py:run_git_wt_create (L5370)`, `src/usereq/cli.py:_resolve_project_base (L6697)` |
| **SRS-396** | `src/usereq/cli.py:_require_prj_base (L4965)`, `src/usereq/cli.py:run_docs_check (L5099)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_compress_cmd (L5815)`, `src/usereq/cli.py:run_find (L5837)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/cli.py:_resolve_project_base (L6697)`, `src/usereq/cli.py:_resolve_project_src_dirs (L6710)`, `src/usereq/cli.py:run_workflow_state (L7116)`, `src/usereq/project_files.py:resolve_contained_path (L92)` |
| **SRS-397** | `src/usereq/cli.py:resolve_git_root (L2433)`, `src/usereq/cli.py:_require_git_base_value (L5004)`, `src/usereq/cli.py:_require_git_base (L5024)`, `src/usereq/cli.py:run_git_check (L5038)`, `src/usereq/cli.py:run_git_wt_name (L5237)`, `src/usereq/cli.py:run_git_wt_create (L5370)`, `src/usereq/cli.py:run_git_wt_delete (L5499)` |
| **SRS-402** | `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-403** | `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:generate_guidelines_file_list (L3239)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-408** | `src/usereq/cli.py:run_files_tokens (L5588)`, `src/usereq/cli.py:run_files_summarize (L5612)`, `src/usereq/cli.py:run_files_compress (L5635)`, `src/usereq/cli.py:run_files_find (L5653)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_compress_cmd (L5815)`, `src/usereq/cli.py:run_find (L5837)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-413** | `src/usereq/cli.py:apply_disabled_providers (L2981)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-414** | `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-415** | `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-416** | `src/usereq/cli.py:run_show (L4219)` |
| **SRS-417** | `src/usereq/cli.py:_provider_skill_installed (L3961)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-418** | `src/usereq/cli.py:get_installed_skills_manifest_path (L144)`, `src/usereq/cli.py:_read_installed_skills_manifest (L3386)`, `src/usereq/cli.py:_write_installed_skills_manifest (L3446)`, `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-419** | `src/usereq/cli.py:get_installed_skills_manifest_path (L144)`, `src/usereq/cli.py:_read_installed_skills_manifest (L3386)`, `src/usereq/cli.py:_write_installed_skills_manifest (L3446)`, `src/usereq/cli.py:_is_managed_skill_dir (L3558)`, `src/usereq/cli.py:remove_generated_resources (L3820)`, `src/usereq/cli.py:run_uninstall_providers (L4200)` |
| **SRS-420** | `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:load_auto_install_enabled (L2929)`, `src/usereq/cli.py:apply_auto_install_config (L3141)`, `src/usereq/cli.py:run_config_commands (L3179)`, `src/usereq/cli.py:_maybe_auto_install_after_upgrade (L4383)` |
| **SRS-421** | `src/usereq/cli.py:load_auto_install_enabled (L2929)`, `src/usereq/cli.py:_maybe_auto_install_after_upgrade (L4383)` |
| **SRS-422** | `src/usereq/cli.py:validate_provider_name (L273)`, `src/usereq/cli.py:apply_disabled_providers (L2981)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)` |
| **SRS-424** | `src/usereq/cli.py:_merge_project_static_check (L2523)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/config_cli.py:_normalize_static_check_map (L330)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK (L430)`, `src/usereq/config_schema.py:default_static_check_map (L441)` |
| **SRS-427** | `src/usereq/static_check.py:is_static_check_entry_available (L721)`, `src/usereq/static_check.py:_resolve_command_installation (L1249)`, `src/usereq/static_check.py:StaticCheckBase (L1402)`, `src/usereq/static_check.py:run (L1511)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:StaticCheckCommand (L1797)`, `src/usereq/static_check.py:__init__ (L1818)`, `src/usereq/static_check.py:is_available (L1868)`, `src/usereq/static_check.py:run_config_file (L1976)`, `src/usereq/static_check.py:run_crate (L2006)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-428** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:is_static_check_entry_available (L721)`, `src/usereq/static_check.py:StaticCheckBase (L1402)`, `src/usereq/static_check.py:run (L1511)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:StaticCheckCommand (L1797)`, `src/usereq/static_check.py:is_available (L1868)`, `src/usereq/static_check.py:run_config_file (L1976)`, `src/usereq/static_check.py:run_crate (L2006)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-430** | `src/usereq/cli.py:resolve_pypi_latest_version_url (L1749)`, `src/usereq/cli.py:fetch_pypi_latest_version (L1759)`, `src/usereq/cli.py:maybe_notify_newer_version (L2125)` |
| **SRS-440** | `src/usereq/cli.py:_installed_tool_uses_registry_source (L1420)`, `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-441** | `src/usereq/cli.py:maybe_print_version (L1338)` |
| **SRS-442** | `src/usereq/cli.py:maybe_print_version (L1338)`, `src/usereq/cli.py:fetch_pypi_latest_version (L1759)`, `src/usereq/cli.py:fetch_github_latest_version (L1796)` |
| **SRS-445** | `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-447** | `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-448** | `src/usereq/cli.py:run_install (L4184)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-450** | `src/usereq/cli.py:_maybe_auto_install_after_upgrade (L4383)` |
| **SRS-451** | `src/usereq/cli.py:_resolve_github_upgrade_tag (L1389)`, `src/usereq/cli.py:run_upgrade (L1474)`, `src/usereq/cli.py:fetch_github_latest_version (L1796)` |
| **SRS-452** | `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-453** | `src/usereq/cli.py:_resolve_github_upgrade_tag (L1389)`, `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-460** | `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-462** | `src/usereq/cli.py:provider_skills_path (L255)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-463** | `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:provider_skills_path (L255)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-464** | `src/usereq/cli.py:_write_text_atomic (L3338)`, `src/usereq/cli.py:_render_skill_document (L3531)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-477** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)` |
| **SRS-485** | `src/usereq/cli.py:provider_skills_path (L255)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-486** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-488** | `src/usereq/cli.py:run_show (L4219)` |
| **SRS-489** | `src/usereq/cli.py:_packaged_prompt_names (L3979)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-490** | `src/usereq/cli.py:_provider_skill_installed (L3961)`, `src/usereq/cli.py:run_show (L4219)` |
| **SRS-491** | `src/usereq/cli.py:run_show (L4219)` |
| **SRS-493** | `src/usereq/cli.py:provider_skills_root (L222)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-495** | `src/usereq/cli.py:templates_dir (L184)`, `src/usereq/cli.py:list_docs_templates (L3747)`, `src/usereq/cli.py:find_requirements_template (L3768)` |
| **SRS-497** | `src/usereq/cli.py:guidelines_dir (L171)` |
| **SRS-498** | `src/usereq/cli.py:templates_dir (L184)`, `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:generate_templates_file_names (L3275)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-504** | `src/usereq/cli.py:_non_symlink_regular_files (L3216)`, `src/usereq/cli.py:generate_guidelines_file_list (L3239)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-505** | `src/usereq/cli.py:guidelines_dir (L171)`, `src/usereq/cli.py:templates_dir (L184)`, `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-508** | `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-509** | `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-510** | `src/usereq/cli.py:run_upgrade (L1474)` |
| **SRS-513** | `src/usereq/cli.py:generate_guidelines_file_names (L3260)`, `src/usereq/cli.py:_print_resource_report (L3288)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-514** | `src/usereq/cli.py:generate_templates_file_names (L3275)`, `src/usereq/cli.py:_print_resource_report (L3288)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-515** | `src/usereq/cli.py:format_home_relative_path (L197)`, `src/usereq/cli.py:_print_resource_report (L3288)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-516** | `src/usereq/cli.py:generate_guidelines_file_names (L3260)`, `src/usereq/cli.py:generate_templates_file_names (L3275)`, `src/usereq/cli.py:_print_resource_report (L3288)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-518** | `src/usereq/cli.py:maybe_print_version (L1338)` |
| **SRS-519** | `src/usereq/cli.py:run_config_schema_command (L6791)` |
| **SRS-526** | `src/usereq/config_cli.py:handle_display (L1894)` |
| **SRS-527** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:handle_get (L1758)` |
| **SRS-528** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:handle_print_raw (L1863)` |
| **SRS-529** | `src/usereq/cli.py:load_persisted_providers (L2757)`, `src/usereq/cli.py:load_auto_install_enabled (L2929)`, `src/usereq/cli.py:_config_write_store (L6762)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:ensure_config_file (L690)`, `src/usereq/config_cli.py:persist_config (L1733)`, `src/usereq/config_cli.py:handle_write_config (L1841)`, `src/usereq/config_cli.py:handle_print_raw (L1863)` |
| **SRS-530** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:load_effective_config (L536)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-531** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:ensure_config_file (L690)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_cli.py:persist_config (L1733)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-532** | `src/usereq/cli.py:run_config_schema_command (L6791)` |
| **SRS-536** | `src/usereq/config_cli.py:handle_unset (L1816)` |
| **SRS-540** | `src/usereq/config_schema.py:STATIC_CHECK_LANGUAGES (L183)`, `src/usereq/config_schema.py:_entry_fields (L493)` |
| **SRS-550** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)` |
| **SRS-572** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)` |
| **SRS-581** | `src/usereq/cli.py:run_summarize (L5681)` |
| **SRS-582** | `src/usereq/cli.py:run_summarize (L5681)` |
| **SRS-584** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_DIR_SCAN_COMMANDS (L215)`, `src/usereq/config_schema.py:normalize_static_check_cmd_basename (L262)`, `src/usereq/config_schema.py:static_check_dir_scan_default (L280)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:_DIR_SCAN_EXCLUDE_BUILDERS (L223)`, `src/usereq/static_check.py:entry_scan_by_dir (L682)`, `src/usereq/static_check.py:_dir_exclude_tokens (L1929)` |
| **SRS-585** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:static_check_dir_scan_default (L280)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:entry_scan_by_dir (L682)` |
| **SRS-587** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-588** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_MULTI_PATH_COMMANDS (L248)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_directory_command (L1946)` |
| **SRS-589** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_MULTI_PATH_COMMANDS (L248)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_directory_cwd (L1600)`, `src/usereq/static_check.py:_directory_command (L1946)`, `src/usereq/static_check.py:_directory_cwd (L1962)` |
| **SRS-590** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_DIR_SCAN_COMMANDS (L215)`, `src/usereq/project_files.py:_matches_fixture_roots (L205)`, `src/usereq/static_check.py:_DIR_SCAN_EXCLUDE_BUILDERS (L223)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:_dir_exclude_tokens (L1614)`, `src/usereq/static_check.py:_dir_exclude_tokens (L1929)`, `src/usereq/static_check.py:_directory_cwd (L1962)` |
| **SRS-591** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)` |
| **SRS-592** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_render_block (L1738)` |
| **SRS-593** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-594** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-595** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-596** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-597** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:handle_write_config (L1841)` |
| **SRS-605** | `src/usereq/cli.py:run_files_compress (L5635)`, `src/usereq/cli.py:run_files_find (L5653)` |
| **SRS-606** | `src/usereq/cli.py:run_files_compress (L5635)` |
| **SRS-609** | `src/usereq/cli.py:run_files_find (L5653)` |
| **SRS-614** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-615** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-616** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-617** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-621** | `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-622** | `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-623** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)` |
| **SRS-624** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:_resolve_command_installation (L1249)`, `src/usereq/static_check.py:_audit_command_entry_installation (L1278)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)` |
| **SRS-625** | `src/usereq/cli.py:_render_wrapped_table (L3915)`, `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-626** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)` |
| **SRS-627** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:_audit_command_entry_installation (L1278)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)` |
| **SRS-628** | `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-632** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_CRATE_SCAN_COMMANDS (L226)`, `src/usereq/static_check.py:_CRATE_LEVEL_COMMANDS (L238)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:run_crate (L2006)` |
| **SRS-634** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_CRATE_LEVEL_COMMANDS (L238)` |
| **SRS-636** | `src/usereq/cli.py:_render_wrapped_table (L3915)`, `src/usereq/cli.py:run_check (L4140)`, `src/usereq/cli.py:_format_install_table (L4665)`, `src/usereq/table_style.py:top_border (L131)`, `src/usereq/table_style.py:bottom_border (L185)` |
| **SRS-637** | `src/usereq/cli.py:_render_wrapped_table (L3915)`, `src/usereq/cli.py:run_check (L4140)`, `src/usereq/cli.py:_format_install_table (L4665)`, `src/usereq/table_style.py:header_separator (L148)` |
| **SRS-638** | `src/usereq/cli.py:_format_install_table (L4665)`, `src/usereq/table_style.py:row_separator (L168)` |
| **SRS-640** | `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-641** | `src/usereq/table_style.py:TABLE_BASE_GLYPHS (L90)`, `src/usereq/table_style.py:TABLE_SEPARATOR_GLYPHS (L109)`, `src/usereq/table_style.py:TABLE_STRUCTURAL_GLYPHS (L123)` |
| **SRS-642** | `src/usereq/table_style.py:TABLE_STRUCTURAL_GLYPHS (L123)` |
| **SRS-643** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:is_static_check_entry_available (L721)`, `src/usereq/static_check.py:_resolve_command_installation (L1249)`, `src/usereq/static_check.py:_audit_command_entry_installation (L1278)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)`, `src/usereq/static_check.py:is_available (L1868)` |
| **SRS-645** | `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:__init__ (L1818)`, `src/usereq/static_check.py:is_available (L1868)`, `src/usereq/static_check.py:_executable (L1896)`, `src/usereq/static_check.py:run_config_file (L1976)`, `src/usereq/static_check.py:run_crate (L2006)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-646** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-647** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-649** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_CONFIG_SCAN_COMMANDS (L233)`, `src/usereq/config_schema.py:normalize_static_check_cmd_basename (L262)`, `src/usereq/config_schema.py:static_check_config_scan_default (L315)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:STATIC_CHECK_CONFIG_SCAN_CONTRACTS (L257)`, `src/usereq/static_check.py:entry_scan_by_config (L537)`, `src/usereq/static_check.py:entry_config_scan_spec (L613)` |
| **SRS-650** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:entry_config_scan_allows (L657)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)`, `src/usereq/static_check.py:StaticCheckCommand (L1797)`, `src/usereq/static_check.py:run_config_file (L1976)` |
| **SRS-651** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)` |
| **SRS-652** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)`, `src/usereq/static_check.py:StaticCheckCommand (L1797)`, `src/usereq/static_check.py:run_config_file (L1976)` |
| **SRS-653** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:entry_config_scan_allows (L657)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-654** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_TSC_IGNORE_CONFIG_PARAM (L102)`, `src/usereq/static_check.py:_filter_tsc_ignore_config_args (L337)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-655** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-664** | `src/usereq/cli.py:run_git_wt_create (L5370)` |
| **SRS-668** | `src/usereq/static_check.py:run_static_check (L2075)` |
| **SRS-669** | `src/usereq/static_check.py:StaticCheckBase (L1402)` |
| **SRS-673** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:SCAN_TYPE_PER_FILE (L422)`, `src/usereq/static_check.py:SCAN_TYPE_DIRECTORY (L434)`, `src/usereq/static_check.py:SCAN_TYPE_CONFIG_FILE (L445)`, `src/usereq/static_check.py:SCAN_TYPE_CRATE (L456)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:__init__ (L1435)`, `src/usereq/static_check.py:run (L1511)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)`, `src/usereq/static_check.py:_check_file (L1907)`, `src/usereq/static_check.py:run_config_file (L1976)`, `src/usereq/static_check.py:run_crate (L2006)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-674** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-675** | `src/usereq/cli.py:run_audit (L4324)`, `src/usereq/static_check.py:audit_static_check_installation (L1312)` |
| **SRS-688** | `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)` |
| **SRS-689** | `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)` |
| **SRS-699** | `src/usereq/static_check.py:SCAN_TYPE_PER_FILE (L422)`, `src/usereq/static_check.py:SCAN_TYPE_DIRECTORY (L434)`, `src/usereq/static_check.py:SCAN_TYPE_CONFIG_FILE (L445)`, `src/usereq/static_check.py:SCAN_TYPE_CRATE (L456)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:run_directory (L1547)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)`, `src/usereq/static_check.py:_check_file (L1907)`, `src/usereq/static_check.py:run_config_file (L1976)`, `src/usereq/static_check.py:run_crate (L2006)`, `src/usereq/static_check.py:run_fallback_files (L2038)` |
| **SRS-700** | `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)` |
| **SRS-701** | `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:_render_block (L1738)` |
| **SRS-702** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_DIR_SCAN_COMMANDS (L215)`, `src/usereq/static_check.py:_MULTI_PATH_COMMANDS (L248)`, `src/usereq/static_check.py:entry_multi_path_capable (L704)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)` |
| **SRS-703** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_MULTI_PATH_COMMANDS (L248)`, `src/usereq/static_check.py:entry_multi_path_capable (L704)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:run_directories (L1561)`, `src/usereq/static_check.py:_directory_command (L1946)` |
| **SRS-705** | `src/usereq/cli.py:run_references (L5720)` |
| **SRS-706** | `src/usereq/cli.py:run_references (L5720)` |
| **SRS-707** | `src/usereq/cli.py:run_references (L5720)` |
| **SRS-708** | `src/usereq/cli.py:run_references (L5720)` |
| **SRS-709** | `src/usereq/cli.py:run_files_summarize (L5612)`, `src/usereq/cli.py:run_summarize (L5681)`, `src/usereq/cli.py:run_references (L5720)`, `src/usereq/generate_markdown.py:generate_markdown (L786)` |
| **SRS-713** | `src/usereq/static_check.py:_SHELL_CONTROL_OPERATOR_RE (L284)`, `src/usereq/static_check.py:_arguments_require_shell (L292)`, `src/usereq/static_check.py:_render_shell_command_line (L312)`, `src/usereq/static_check.py:_execute (L1640)` |
| **SRS-728** | `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK_CONFIG_FILENAME (L331)`, `src/usereq/config_schema.py:load_default_static_check_config (L342)`, `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK (L430)` |
| **SRS-729** | `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK_CONFIG_FILENAME (L331)`, `src/usereq/config_schema.py:load_default_static_check_config (L342)`, `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK (L430)` |
| **SRS-730** | `src/usereq/config_schema.py:load_default_static_check_config (L342)`, `src/usereq/config_schema.py:DEFAULT_STATIC_CHECK (L430)` |
| **SRS-732** | `src/usereq/static_check.py:STATIC_CHECK_CONFIG_SCAN_CONTRACTS (L257)` |
| **SRS-733** | `src/usereq/static_check.py:STATIC_CHECK_CONFIG_SCAN_CONTRACTS (L257)` |
| **SRS-734** | `src/usereq/cli.py:_wrap_audit_static_check_cell (L3890)`, `src/usereq/cli.py:_render_wrapped_table (L3915)`, `src/usereq/cli.py:run_audit (L4324)` |
| **SRS-739** | `src/usereq/static_check.py:_arguments_require_shell (L292)`, `src/usereq/static_check.py:_execute (L1640)` |
| **SRS-741** | `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-742** | `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-743** | `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-744** | `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)` |
| **SRS-748** | `src/usereq/static_check.py:_render_shell_command_line (L312)`, `src/usereq/static_check.py:_execute (L1640)` |
| **SRS-749** | `src/usereq/static_check.py:_render_shell_command_line (L312)`, `src/usereq/static_check.py:_execute (L1640)` |
| **SRS-752** | `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py:extract_frontmatter_entry (L17)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-753** | `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py:extract_frontmatter_entry (L17)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-754** | `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py:extract_frontmatter_entry (L17)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-755** | `src/usereq/cli.py:run_check (L4140)` |
| **SRS-756** | `src/usereq/cli.py:run_check (L4140)` |
| **SRS-757** | `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)` |
| **SRS-758** | `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)` |
| **SRS-759** | `src/usereq/cli.py:read_skill_version_pair (L3649)`, `src/usereq/cli.py:_read_installed_skill_version_pair (L3994)`, `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)` |
| **SRS-760** | `src/usereq/cli.py:run_check (L4140)` |
| **SRS-761** | `src/usereq/cli.py:format_skill_version_pair (L3682)`, `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)` |
| **SRS-762** | `src/usereq/cli.py:run_check (L4140)` |
| **SRS-768** | `src/usereq/cli.py:get_project_config_path (L156)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:_read_project_payload (L2855)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:_require_prj_base (L4965)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_cli.py:persist_config (L1733)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)` |
| **SRS-769** | `src/usereq/cli.py:get_project_config_path (L156)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:write_project_config (L714)` |
| **SRS-770** | `src/usereq/cli.py:get_project_config_path (L156)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_cli.py:persist_config (L1733)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)`, `src/usereq/config_schema.py:default_static_check_map (L441)` |
| **SRS-771** | `src/usereq/cli.py:_project_payload_missing_defaults (L2493)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:_read_project_payload (L2855)`, `src/usereq/cli.py:run_tokens (L5868)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:_has_missing_defaults (L417)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_cli.py:load_effective_config (L536)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)` |
| **SRS-772** | `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:run_config_commands (L3179)`, `src/usereq/cli.py:_config_write_store (L6762)`, `src/usereq/cli.py:run_config_schema_command (L6791)` |
| **SRS-773** | `src/usereq/cli.py:run_show (L4219)`, `src/usereq/cli.py:_optional_prj_base (L4988)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)` |
| **SRS-774** | `src/usereq/cli.py:_config_path_scope (L6745)` |
| **SRS-775** | `src/usereq/cli.py:_optional_prj_base (L4988)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)`, `src/usereq/config_cli.py:handle_get (L1758)`, `src/usereq/config_cli.py:handle_display (L1894)` |
| **SRS-776** | `src/usereq/cli.py:_config_path_scope (L6745)`, `src/usereq/cli.py:_config_write_store (L6762)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)` |
| **SRS-777** | `src/usereq/cli.py:_config_write_store (L6762)`, `src/usereq/cli.py:run_config_schema_command (L6791)` |
| **SRS-778** | `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/config_cli.py:handle_write_config (L1841)`, `src/usereq/config_cli.py:handle_print_raw (L1863)` |
| **SRS-781** | `src/usereq/cli.py:_merge_project_static_check (L2523)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/config_cli.py:_normalize_static_check_map (L330)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_schema.py:default_static_check_map (L441)`, `src/usereq/static_check.py:STATIC_CHECK_ENABLED_VALUES (L81)`, `src/usereq/static_check.py:validate_static_check_config (L471)` |
| **SRS-782** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:_LEGACY_ENTRY_KEYS (L91)`, `src/usereq/static_check.py:validate_static_check_config (L471)` |
| **SRS-783** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:STATIC_CHECK_ENABLED_VALUES (L81)` |
| **SRS-784** | `src/usereq/config_schema.py:static_check_dir_scan_default (L280)`, `src/usereq/config_schema.py:static_check_crate_scan_default (L298)`, `src/usereq/config_schema.py:static_check_config_scan_default (L315)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:entry_scan_by_config (L537)`, `src/usereq/static_check.py:entry_scan_by_crate (L560)`, `src/usereq/static_check.py:entry_scan_by_dir (L682)` |
| **SRS-785** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_CRATE_SCAN_COMMANDS (L226)`, `src/usereq/config_schema.py:normalize_static_check_cmd_basename (L262)`, `src/usereq/config_schema.py:static_check_crate_scan_default (L298)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:_CRATE_LEVEL_COMMANDS (L238)`, `src/usereq/static_check.py:SCAN_TYPE_CRATE (L456)`, `src/usereq/static_check.py:entry_scan_by_crate (L560)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:run_crate (L2006)` |
| **SRS-786** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/config_schema.py:STATIC_CHECK_CONFIG_SCAN_COMMANDS (L233)`, `src/usereq/config_schema.py:_entry_fields (L493)`, `src/usereq/static_check.py:STATIC_CHECK_CONFIG_SCAN_CONTRACTS (L257)`, `src/usereq/static_check.py:entry_config_scan_file (L583)`, `src/usereq/static_check.py:entry_config_scan_spec (L613)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)` |
| **SRS-787** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:ensure_config_file (L690)`, `src/usereq/config_cli.py:write_project_config (L714)` |
| **SRS-788** | `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:_resolve_project_src_dirs (L6710)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_schema.py:find_removed_project_config_keys (L115)`, `src/usereq/config_schema.py:format_removed_project_config_keys_error (L125)`, `src/usereq/config_schema.py:format_removed_project_config_key_path_error (L145)`, `src/usereq/config_schema.py:normalize_relative_dir (L242)`, `src/usereq/srs_tools.py:build_project_context (L1401)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-789** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:write_config (L620)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_cli.py:persist_config (L1733)` |
| **SRS-790** | `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_static_check_from_config (L2693)` |
| **SRS-791** | `src/usereq/cli.py:_project_payload_missing_defaults (L2493)`, `src/usereq/cli.py:_merge_project_static_check (L2523)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/config_cli.py:_normalize_static_check_map (L330)`, `src/usereq/config_cli.py:_normalize_effective_values (L363)`, `src/usereq/config_cli.py:normalize_config (L381)`, `src/usereq/config_cli.py:_has_missing_defaults (L417)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/static_check.py:validate_static_check_config (L471)` |
| **SRS-792** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_CRATE_LEVEL_COMMANDS (L238)`, `src/usereq/static_check.py:filter_crate_evidence_lines (L354)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:_execute (L1640)`, `src/usereq/static_check.py:run_crate (L2006)` |
| **SRS-793** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:entry_config_scan_file (L583)`, `src/usereq/static_check.py:entry_config_scan_spec (L613)`, `src/usereq/static_check.py:entry_config_scan_allows (L657)` |
| **SRS-794** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-795** | `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:is_static_check_entry_available (L721)` |
| **SRS-796** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-798** | `src/usereq/cli.py:get_project_config_path (L156)`, `src/usereq/cli.py:_project_payload_missing_defaults (L2493)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:save_config (L2638)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:load_persisted_providers (L2757)`, `src/usereq/cli.py:_write_config_payload (L2828)`, `src/usereq/cli.py:_write_project_payload (L2898)`, `src/usereq/cli.py:load_auto_install_enabled (L2929)`, `src/usereq/cli.py:apply_disabled_providers (L2981)`, `src/usereq/cli.py:apply_enable_static_check_specs (L3008)`, `src/usereq/cli.py:apply_disable_static_check_specs (L3059)`, `src/usereq/cli.py:apply_reset_static_check (L3120)`, `src/usereq/cli.py:apply_auto_install_config (L3141)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_cli.py:_has_missing_defaults (L417)`, `src/usereq/config_cli.py:_build_complete_payload (L451)`, `src/usereq/config_cli.py:load_effective_config (L536)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)`, `src/usereq/config_cli.py:write_project_config (L714)`, `src/usereq/config_cli.py:persist_config (L1733)`, `src/usereq/config_cli.py:handle_get (L1758)`, `src/usereq/config_cli.py:handle_set (L1789)`, `src/usereq/config_cli.py:handle_unset (L1816)`, `src/usereq/config_cli.py:handle_print_raw (L1863)`, `src/usereq/config_cli.py:handle_display (L1894)` |
| **SRS-799** | `src/usereq/cli.py:_project_payload_missing_defaults (L2493)`, `src/usereq/cli.py:_sync_project_payload (L2551)`, `src/usereq/cli.py:load_full_config (L2622)`, `src/usereq/cli.py:load_config (L2669)`, `src/usereq/cli.py:load_static_check_from_config (L2693)`, `src/usereq/cli.py:load_persisted_providers (L2757)`, `src/usereq/cli.py:_read_config_payload (L2800)`, `src/usereq/cli.py:load_auto_install_enabled (L2929)`, `src/usereq/cli.py:run_config_schema_command (L6791)`, `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/config_cli.py:_has_missing_defaults (L417)`, `src/usereq/config_cli.py:sync_missing_defaults (L499)`, `src/usereq/config_cli.py:load_effective_config (L536)`, `src/usereq/config_cli.py:load_merged_effective_config (L571)`, `src/usereq/config_cli.py:handle_get (L1758)`, `src/usereq/config_cli.py:handle_display (L1894)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-803** | `src/usereq/cli.py:_load_project_config_readonly (L6995)`, `src/usereq/cli.py:run_context (L7063)`, `src/usereq/project_files.py:resolve_contained_path (L92)`, `src/usereq/srs_tools.py:build_project_context (L1401)` |
| **SRS-804** | `src/usereq/cli.py:run_init (L7255)`, `src/usereq/project_files.py:resolve_contained_path (L92)`, `src/usereq/srs_tools.py:init_project (L1551)` |
| **SRS-805** | `src/usereq/cli.py:_resolve_srs_file_for_cli (L7282)`, `src/usereq/cli.py:run_srs_lint (L7315)`, `src/usereq/srs_tools.py:SrsRequirement (L144)`, `src/usereq/srs_tools.py:_has_todo_placeholder (L257)`, `src/usereq/srs_tools.py:parse_srs_text (L269)`, `src/usereq/srs_tools.py:lint_srs_document (L468)`, `src/usereq/srs_tools.py:format_lint_text (L1661)` |
| **SRS-806** | `src/usereq/cli.py:_resolve_srs_file_for_cli (L7282)`, `src/usereq/cli.py:run_trace (L7333)`, `src/usereq/generate_markdown.py:_extract_python_comment_spans (L222)`, `src/usereq/generate_markdown.py:_extract_non_python_comment_spans (L312)`, `src/usereq/generate_markdown.py:extract_comment_spans (L518)`, `src/usereq/generate_markdown.py:find_satisfies_value_spans (L555)`, `src/usereq/generate_markdown.py:extract_satisfies_by_owner (L597)`, `src/usereq/srs_tools.py:_resolve_contained_srs_path (L657)`, `src/usereq/srs_tools.py:_extract_satisfies_from_files (L718)`, `src/usereq/srs_tools.py:_resolve_included_files (L782)`, `src/usereq/srs_tools.py:build_traceability_matrix (L845)`, `src/usereq/srs_tools.py:format_trace_text (L1693)` |
| **SRS-807** | `src/usereq/cli.py:_resolve_srs_file_for_cli (L7282)`, `src/usereq/cli.py:run_srs_diff (L7364)`, `src/usereq/cli.py:run_impact (L7399)`, `src/usereq/srs_tools.py:SrsRequirement (L144)`, `src/usereq/srs_tools.py:full_text (L164)`, `src/usereq/srs_tools.py:parse_srs_text (L269)`, `src/usereq/srs_tools.py:_resolve_contained_srs_path (L657)`, `src/usereq/srs_tools.py:_resolve_included_files (L782)`, `src/usereq/srs_tools.py:compute_impact (L961)`, `src/usereq/srs_tools.py:diff_srs_against_git (L1032)` |
| **SRS-808** | `src/usereq/cli.py:_resolve_srs_file_for_cli (L7282)`, `src/usereq/cli.py:run_srs_renumber (L7441)`, `src/usereq/generate_markdown.py:_extract_python_comment_spans (L222)`, `src/usereq/generate_markdown.py:_extract_non_python_comment_spans (L312)`, `src/usereq/generate_markdown.py:extract_comment_spans (L518)`, `src/usereq/generate_markdown.py:find_satisfies_value_spans (L555)`, `src/usereq/srs_tools.py:_resolve_contained_srs_path (L657)`, `src/usereq/srs_tools.py:_resolve_included_files (L782)`, `src/usereq/srs_tools.py:_write_bytes_with_mode (L830)`, `src/usereq/srs_tools.py:renumber_srs (L1165)` |
| **SRS-809** | `src/usereq/cli.py:_build_skill_replacements (L3473)`, `src/usereq/cli.py:_is_managed_skill_dir (L3558)`, `src/usereq/cli.py:read_skill_version_pair (L3649)`, `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py:extract_skill_description (L49)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-810** | `src/usereq/cli.py:_is_managed_skill_dir (L3558)`, `src/usereq/cli.py:remove_generated_resources (L3820)`, `src/usereq/cli.py:run_uninstall_providers (L4200)` |
| **SRS-811** | `src/usereq/cli.py:_top_level_flags_before_subcommand (L7522)` |
| **SRS-812** | `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:filter_crate_evidence_lines (L354)`, `src/usereq/static_check.py:_execute (L1640)` |
| **SRS-813** | `src/usereq/doxygen_parser.py:_strip_comment_delimiters (L107)`, `src/usereq/generate_markdown.py:_extract_python_comment_spans (L222)`, `src/usereq/generate_markdown.py:_extract_non_python_comment_spans (L312)`, `src/usereq/generate_markdown.py:extract_comment_spans (L518)`, `src/usereq/generate_markdown.py:find_satisfies_value_spans (L555)`, `src/usereq/generate_markdown.py:extract_satisfies_by_owner (L597)`, `src/usereq/generate_markdown.py:_format_compact_file_markdown (L706)`, `src/usereq/generate_markdown.py:_format_traceability_index (L766)`, `src/usereq/generate_markdown.py:generate_markdown (L786)`, `src/usereq/srs_tools.py:SrsRequirement (L144)`, `src/usereq/srs_tools.py:full_text (L164)`, `src/usereq/srs_tools.py:_is_pipe_table_row (L247)`, `src/usereq/srs_tools.py:parse_srs_text (L269)`, `src/usereq/srs_tools.py:_extract_satisfies_from_files (L718)`, `src/usereq/srs_tools.py:diff_srs_against_git (L1032)` |
| **SRS-814** | `src/usereq/cli.py:_collect_source_files (L4847)`, `src/usereq/cli.py:run_git_check (L5038)`, `src/usereq/cli.py:_list_git_worktrees (L5146)`, `src/usereq/cli.py:run_git_wt_name (L5237)`, `src/usereq/cli.py:_worktree_path_exists_exact (L5292)`, `src/usereq/cli.py:run_git_wt_create (L5370)`, `src/usereq/cli.py:run_git_wt_delete (L5499)`, `src/usereq/project_files.py (file)`, `src/usereq/project_files.py:ProjectScanError (L46)`, `src/usereq/project_files.py:_probe_git_work_tree (L170)`, `src/usereq/project_files.py:collect_project_files (L221)`, `src/usereq/srs_tools.py:_walk_supported_files (L690)` |
| **SRS-815** | `src/usereq/cli.py:_format_static_check_entry_spec (L5915)`, `src/usereq/cli.py:_ensure_language_state (L5933)`, `src/usereq/cli.py:_append_unique (L5969)`, `src/usereq/cli.py:_record_checker_invocations (L5981)`, `src/usereq/cli.py:_build_static_check_json_payload (L6005)`, `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)`, `src/usereq/static_check.py:_build_command_checker (L867)`, `src/usereq/static_check.py:dispatch_static_check_for_file (L923)`, `src/usereq/static_check.py:dispatch_static_check_for_directory (L979)`, `src/usereq/static_check.py:dispatch_static_check_for_directories (L1029)`, `src/usereq/static_check.py:dispatch_static_check_config_file (L1080)`, `src/usereq/static_check.py:dispatch_static_check_for_crate (L1140)`, `src/usereq/static_check.py:dispatch_static_check_fallback_files (L1189)`, `src/usereq/static_check.py:__init__ (L1435)`, `src/usereq/static_check.py:__init__ (L1818)` |
| **SRS-816** | `src/usereq/cli.py:_ensure_language_state (L5933)`, `src/usereq/cli.py:_build_static_check_json_payload (L6005)`, `src/usereq/cli.py:run_files_static_check_cmd (L6109)`, `src/usereq/cli.py:run_project_static_check_cmd (L6312)` |
| **SRS-817** | `src/usereq/cli.py:run_workflow_state (L7116)`, `src/usereq/workflow_state.py (file)`, `src/usereq/workflow_state.py:_run_git_bytes (L27)`, `src/usereq/workflow_state.py:_resolve_git_root (L51)`, `src/usereq/workflow_state.py:_probe_head_state (L84)`, `src/usereq/workflow_state.py:_to_project_relative (L114)`, `src/usereq/workflow_state.py:_parse_porcelain_z (L136)`, `src/usereq/workflow_state.py:collect_workflow_state (L310)`, `src/usereq/workflow_state.py:format_workflow_state_text (L366)` |
| **SRS-818** | `src/usereq/cli.py:run_workflow_state (L7116)`, `src/usereq/workflow_state.py (file)`, `src/usereq/workflow_state.py:_run_git_bytes (L27)`, `src/usereq/workflow_state.py:_compute_content_hash (L232)`, `src/usereq/workflow_state.py:collect_workflow_state (L310)`, `src/usereq/workflow_state.py:format_workflow_state_text (L366)` |
| **SRS-819** | `src/usereq/cli.py:run_context (L7063)`, `src/usereq/srs_tools.py:load_prompts_version (L115)`, `src/usereq/srs_tools.py:build_project_context (L1401)` |
| **SRS-820** | `src/usereq/catalog_check.py (file)`, `src/usereq/catalog_check.py:_normalize_version (L54)`, `src/usereq/catalog_check.py:_add_error (L67)`, `src/usereq/catalog_check.py:_validate_directory_entries (L82)`, `src/usereq/catalog_check.py:_validate_prompt_source_and_render (L161)`, `src/usereq/catalog_check.py:validate_catalog (L438)`, `src/usereq/catalog_check.py:format_catalog_check_text (L630)`, `src/usereq/cli.py:run_catalog_check (L7141)`, `src/usereq/skill_render.py:load_protocol (L122)` |
| **SRS-821** | `src/usereq/catalog_check.py (file)`, `src/usereq/catalog_check.py:_add_error (L67)`, `src/usereq/catalog_check.py:_validate_prompt_source_and_render (L161)`, `src/usereq/catalog_check.py:validate_catalog (L438)`, `src/usereq/catalog_check.py:format_catalog_check_text (L630)`, `src/usereq/cli.py:run_catalog_check (L7141)`, `src/usereq/skill_render.py (file)`, `src/usereq/skill_render.py:render_skill (L254)` |
| **SRS-822** | `src/usereq/cli.py:get_installed_skills_manifest_path (L144)`, `src/usereq/cli.py:_write_text_atomic (L3338)`, `src/usereq/cli.py:_read_installed_skills_manifest (L3386)`, `src/usereq/cli.py:_write_installed_skills_manifest (L3446)`, `src/usereq/cli.py:remove_generated_resources (L3820)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-823** | `src/usereq/cli.py:_is_managed_skill_dir (L3558)`, `src/usereq/cli.py:remove_generated_resources (L3820)`, `src/usereq/cli.py:run (L4467)` |
| **SRS-824** | `src/usereq/cli.py:_read_packaged_prompt (L3495)`, `src/usereq/cli.py:_packaged_protocol (L3511)`, `src/usereq/cli.py:_render_skill_document (L3531)`, `src/usereq/cli.py:run (L4467)`, `src/usereq/skill_render.py (file)`, `src/usereq/skill_render.py:referenced_templates (L112)` |
| **SRS-825** | `src/usereq/cli.py:_read_packaged_prompt (L3495)`, `src/usereq/cli.py:_packaged_protocol (L3511)`, `src/usereq/cli.py:_render_skill_document (L3531)`, `src/usereq/cli.py:collect_skill_check_anomalies (L4019)`, `src/usereq/cli.py:run_check (L4140)`, `src/usereq/skill_render.py (file)`, `src/usereq/skill_render.py:referenced_templates (L112)` |
| **SRS-828** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:CANONICAL_PROTOCOL_FILES (L62)`, `src/usereq/archive_check.py:_read_pyproject_metadata (L117)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)`, `src/usereq/archive_check.py:format_archive_check_text (L636)`, `src/usereq/archive_check.py:_build_arg_parser (L665)`, `src/usereq/archive_check.py:main (L703)` |
| **SRS-829** | `src/usereq/archive_check.py (file)`, `src/usereq/archive_check.py:CANONICAL_PROTOCOL_FILES (L62)`, `src/usereq/archive_check.py:_normalize_version (L76)`, `src/usereq/archive_check.py:_normalize_dist_name (L89)`, `src/usereq/archive_check.py:_add_error (L99)`, `src/usereq/archive_check.py:_read_pyproject_metadata (L117)`, `src/usereq/archive_check.py:_sha256_bytes (L147)`, `src/usereq/archive_check.py:_collect_source_resources (L157)`, `src/usereq/archive_check.py:_verify_archive_resource_map (L304)`, `src/usereq/archive_check.py:_is_tracked_resource_subpath (L349)`, `src/usereq/archive_check.py:_verify_wheel (L364)`, `src/usereq/archive_check.py:_verify_sdist (L424)`, `src/usereq/archive_check.py:verify_distribution_archives (L492)`, `src/usereq/archive_check.py:format_archive_check_text (L636)`, `src/usereq/archive_check.py:_build_arg_parser (L665)`, `src/usereq/archive_check.py:main (L703)` |
| **SRS-831** | `src/usereq/cli.py:SUPPORTED_EXTENSIONS (L4784)` |
| **SRS-832** | `src/usereq/cli.py:SUPPORTED_EXTENSIONS (L4784)` |
| **SRS-833** | `src/usereq/compress.py:EXT_LANG_MAP (L19)`, `src/usereq/generate_markdown.py:EXT_LANG_MAP (L28)`, `src/usereq/source_analyzer.py:_strip_hdl_line_for_keywords (L1354)`, `src/usereq/source_analyzer.py:_find_hdl_block_end (L1405)` |
| **SRS-834** | `src/usereq/find_constructs.py:LANGUAGE_TAGS (L20)`, `src/usereq/source_analyzer.py:_strip_hdl_line_for_keywords (L1354)`, `src/usereq/source_analyzer.py:_find_hdl_block_end (L1405)` |
| **SRS-835** | `src/usereq/srs_tools.py:_LANG_TO_GUIDELINE_FILE (L73)` |
| **SRS-837** | `src/usereq/cli.py:provider_skills_root (L222)` |
| **SRS-838** | `src/usereq/config_schema.py:default_ver_rules (L104)`, `src/usereq/config_schema.py:_ver_rule_fields (L639)`, `src/usereq/release.py (file)`, `src/usereq/release.py:resolve_release_context (L306)`, `src/usereq/release.py:_load_version_rules (L535)` |
| **SRS-839** | `src/usereq/config_schema.py:default_ver_rules (L104)`, `src/usereq/release.py (file)`, `src/usereq/release.py:resolve_release_context (L306)`, `src/usereq/release.py:_load_version_rules (L535)` |
| **SRS-840** | `src/usereq/config_cli.py:_normalize_effective_values (L363)`, `src/usereq/config_schema.py:_ver_rule_fields (L639)`, `src/usereq/release.py (file)`, `src/usereq/release.py:resolve_release_context (L306)`, `src/usereq/release.py:_load_version_rules (L535)` |
| **SRS-841** | `src/usereq/cli.py:run_ver_cmd (L7166)`, `src/usereq/cli.py:run_chver_cmd (L7194)`, `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:_run_checked (L213)`, `src/usereq/release.py:_run_git_text (L284)`, `src/usereq/release.py:resolve_release_context (L306)`, `src/usereq/release.py:compile_gitignore_pattern (L422)`, `src/usereq/release.py:run_ver (L821)`, `src/usereq/release.py:run_chver (L859)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-842** | `src/usereq/cli.py:run_ver_cmd (L7166)`, `src/usereq/cli.py:run_chver_cmd (L7194)`, `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:resolve_release_context (L306)`, `src/usereq/release.py:run_ver (L821)`, `src/usereq/release.py:run_chver (L859)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-843** | `src/usereq/cli.py:run_ver_cmd (L7166)`, `src/usereq/cli.py:run_chver_cmd (L7194)`, `src/usereq/release.py (file)`, `src/usereq/release.py:VersionDetectionError (L133)`, `src/usereq/release.py:VersionRuleContext (L187)`, `src/usereq/release.py:_run_git_text (L284)`, `src/usereq/release.py:normalize_version_rule_pattern (L387)`, `src/usereq/release.py:split_negation_pattern (L406)`, `src/usereq/release.py:compile_gitignore_pattern (L422)`, `src/usereq/release.py:match_gitignore_pattern (L509)`, `src/usereq/release.py:_is_version_path_excluded (L525)`, `src/usereq/release.py:_load_version_rules (L535)`, `src/usereq/release.py:_build_version_file_inventory (L560)`, `src/usereq/release.py:_prepare_version_rule_contexts (L594)`, `src/usereq/release.py:_determine_canonical_version (L713)`, `src/usereq/release.py:run_ver (L821)`, `src/usereq/release.py:run_chver (L859)` |
| **SRS-844** | `src/usereq/cli.py:run_ver_cmd (L7166)`, `src/usereq/release.py (file)`, `src/usereq/release.py:VersionDetectionError (L133)`, `src/usereq/release.py:VersionRuleContext (L187)`, `src/usereq/release.py:_prepare_version_rule_contexts (L594)`, `src/usereq/release.py:_iter_versions_in_text (L665)`, `src/usereq/release.py:_read_version_file_text (L685)`, `src/usereq/release.py:_determine_canonical_version (L713)`, `src/usereq/release.py:parse_semver_tuple (L780)`, `src/usereq/release.py:run_ver (L821)` |
| **SRS-845** | `src/usereq/cli.py:run_chver_cmd (L7194)`, `src/usereq/release.py (file)`, `src/usereq/release.py:VersionDetectionError (L133)`, `src/usereq/release.py:VersionRuleContext (L187)`, `src/usereq/release.py:_read_version_file_text (L685)`, `src/usereq/release.py:parse_semver_tuple (L780)`, `src/usereq/release.py:_replace_versions_in_text (L793)`, `src/usereq/release.py:run_chver (L859)` |
| **SRS-846** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:TagInfo (L175)`, `src/usereq/release.py:_run_git_text (L284)`, `src/usereq/release.py:_is_minor_release_tag (L973)`, `src/usereq/release.py:_latest_patch_tag_after (L987)`, `src/usereq/release.py:_list_tags_sorted_by_date (L1010)`, `src/usereq/release.py:_git_log_messages (L1039)`, `src/usereq/release.py:_parse_conventional_commit (L1057)`, `src/usereq/release.py:_format_changelog_description (L1078)`, `src/usereq/release.py:_categorize_commit (L1111)`, `src/usereq/release.py:_extract_release_version (L1135)`, `src/usereq/release.py:_generate_section_for_range (L1146)`, `src/usereq/release.py:_extract_owner_repo (L1188)`, `src/usereq/release.py:_canonical_origin_base (L1214)`, `src/usereq/release.py:_origin_compare_url (L1243)`, `src/usereq/release.py:_build_history_section (L1263)`, `src/usereq/release.py:generate_changelog_document (L1293)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-847** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:ReleaseOptions (L201)`, `src/usereq/release.py:parse_release_args (L1387)`, `src/usereq/release.py:_bump_semver_version (L1745)`, `src/usereq/release.py:resume_release_flow (L1945)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-848** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:CommandExecutionError (L142)`, `src/usereq/release.py:_run_checked (L213)`, `src/usereq/release.py:_resolve_release_script_argv (L1452)`, `src/usereq/release.py:_run_release_step (L1774)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-849** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:CommandExecutionError (L142)`, `src/usereq/release.py:_run_checked (L213)`, `src/usereq/release.py:_resolve_release_script_argv (L1452)`, `src/usereq/release.py:_run_release_step (L1774)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-850** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:CommandExecutionError (L142)`, `src/usereq/release.py:_run_checked (L213)`, `src/usereq/release.py:_run_git_cmd (L260)`, `src/usereq/release.py:_run_git_text (L284)`, `src/usereq/release.py:_git_status_lines (L1479)`, `src/usereq/release.py:_has_unstaged_changes (L1497)`, `src/usereq/release.py:_has_staged_changes (L1514)`, `src/usereq/release.py:_ref_exists (L1529)`, `src/usereq/release.py:_origin_configured (L1556)`, `src/usereq/release.py:_origin_tracks_release_branches (L1566)`, `src/usereq/release.py:_current_branch_name (L1582)`, `src/usereq/release.py:_is_commit_ancestor (L1596)`, `src/usereq/release.py:_has_remote_branch_updates (L1620)`, `src/usereq/release.py:_verify_release_remote_state (L1648)`, `src/usereq/release.py:_ensure_release_prerequisites (L1694)`, `src/usereq/release.py:_bump_semver_version (L1745)`, `src/usereq/release.py:_run_release_step (L1774)`, `src/usereq/release.py:_should_amend_wip_commit (L1800)`, `src/usereq/release.py:_create_release_commit (L1834)`, `src/usereq/release.py:_push_release_refs (L1871)`, `src/usereq/release.py:_print_publication_skipped (L1926)`, `src/usereq/release.py:resume_release_flow (L1945)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-851** | `src/usereq/cli.py:run_release_cmd (L7217)`, `src/usereq/release.py (file)`, `src/usereq/release.py:ReleaseError (L114)`, `src/usereq/release.py:ReleaseOptions (L201)`, `src/usereq/release.py:_run_git_cmd (L260)`, `src/usereq/release.py:_extract_release_version (L1135)`, `src/usereq/release.py:parse_release_args (L1387)`, `src/usereq/release.py:_git_status_lines (L1479)`, `src/usereq/release.py:_ref_exists (L1529)`, `src/usereq/release.py:_origin_configured (L1556)`, `src/usereq/release.py:_origin_tracks_release_branches (L1566)`, `src/usereq/release.py:_current_branch_name (L1582)`, `src/usereq/release.py:_is_commit_ancestor (L1596)`, `src/usereq/release.py:_push_release_refs (L1871)`, `src/usereq/release.py:_print_publication_skipped (L1926)`, `src/usereq/release.py:resume_release_flow (L1945)`, `src/usereq/release.py:run_release (L2104)` |
| **SRS-852** | `src/usereq/cli.py:SUPPORTED_EXTENSIONS (L4784)`, `src/usereq/config_schema.py:STATIC_CHECK_LANGUAGES (L183)`, `src/usereq/static_check.py:STATIC_CHECK_LANG_CANONICAL (L116)`, `src/usereq/static_check.py:STATIC_CHECK_EXT_TO_LANG (L162)` |
| **SRS-853** | `src/usereq/compress.py:EXT_LANG_MAP (L19)`, `src/usereq/compress.py:_strip_vhdl_comments_from_line (L166)`, `src/usereq/generate_markdown.py:EXT_LANG_MAP (L28)`, `src/usereq/source_analyzer.py:_strip_vhdl_line_for_keywords (L1486)`, `src/usereq/source_analyzer.py:_find_vhdl_block_end (L1550)` |
| **SRS-854** | `src/usereq/doxygen_parser.py:_strip_comment_delimiters (L107)`, `src/usereq/find_constructs.py:LANGUAGE_TAGS (L20)`, `src/usereq/source_analyzer.py:_strip_vhdl_line_for_keywords (L1486)`, `src/usereq/source_analyzer.py:_find_vhdl_block_end (L1550)` |
| **SRS-855** | `src/usereq/srs_tools.py:_LANG_TO_GUIDELINE_FILE (L73)` |
| **SRS-857** | `src/usereq/cli.py:_packaged_protocol (L3511)`, `src/usereq/cli.py:_render_skill_document (L3531)`, `src/usereq/skill_render.py (file)`, `src/usereq/skill_render.py:load_protocol (L122)`, `src/usereq/skill_render.py:_check_prompt_structure (L191)`, `src/usereq/skill_render.py:_PromptLoader (L235)`, `src/usereq/skill_render.py:construct_mapping (L240)`, `src/usereq/skill_render.py:render_skill (L254)` |
