"""!
@file archive_check.py
@brief Stdlib-only distribution archive inventory and bundled-resource parity verifier.
@details Verifies that a distribution directory contains exactly one wheel (`*.whl`) and
  one source distribution (`*.tar.gz`) matching the expected project version, and that
  both archives contain the exact canonical inventory of 18 prompts, 4 templates, 1 protocol, and
  `prompts-version.txt` with byte-for-byte SHA-256 parity against
  `<source-root>/src/usereq/resources/`. Uses Python standard library modules only with
  zero relative imports so it executes cleanly both as `python3 -m usereq.archive_check`
  and as bare `python3 src/usereq/archive_check.py` without virtual-environment
  dependencies.
@satisfies SRS-274, SRS-477, SRS-550, SRS-572, SRS-828, SRS-829
"""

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

ARCHIVE_CHECK_SCHEMA_VERSION: int = 1
"""! @brief Schema version emitted by `archive_check --json` payloads."""

CANONICAL_PROMPT_FILES: tuple[str, ...] = (
    "analyze.md",
    "change.md",
    "check.md",
    "cover.md",
    "create.md",
    "fix.md",
    "flowchart.md",
    "implement.md",
    "new.md",
    "orchestrate.md",
    "readme.md",
    "recreate.md",
    "refactor.md",
    "references.md",
    "release.md",
    "renumber.md",
    "workflow.md",
    "write.md",
)
"""! @brief Canonical set of 18 prompt Markdown files required under `resources/prompts/`."""

CANONICAL_TEMPLATE_FILES: tuple[str, ...] = (
    "Agentic_Text_Authoring_Guidance.md",
    "Document_Source_Code_in_Doxygen_Style.md",
    "HDT_Test_Authoring_Guide.md",
    "Requirements_Template.md",
)
"""! @brief Canonical set of 4 template Markdown files required under `resources/templates/`."""

CANONICAL_PROTOCOL_FILES: tuple[str, ...] = ("Execution_Protocol_Common.md",)
"""! @brief Single embedded contract under `resources/protocols/`. @satisfies SRS-828, SRS-829"""

CANONICAL_SKILL_NAMES: frozenset[str] = frozenset(
    f"req-{filename[:-3]}" for filename in CANONICAL_PROMPT_FILES
)
"""! @brief Canonical set of 18 `req-*` skill directory names derived from `CANONICAL_PROMPT_FILES`."""

PROMPTS_VERSION_FILENAME: str = "prompts-version.txt"
"""! @brief Filename of the bundled prompts release version marker."""

_DEFAULT_DIST_NAME: str = "cli_usereq"


def _normalize_version(raw: str) -> str:
    """!
    @brief Strip surrounding whitespace and one optional leading `v` from a version string.
    @param raw {str} Raw version or tag string.
    @return {str} Normalized version string.
    @satisfies SRS-829
    """
    value = raw.strip()
    if value.lower().startswith("v") and len(value) > 1:
        value = value[1:].strip()
    return value


def _normalize_dist_name(project_name: str) -> str:
    """!
    @brief Normalize a distribution name per PEP 625 / PEP 427 (`[-_.]+` -> `_`, lowercase).
    @param project_name {str} Raw `[project].name` value.
    @return {str} Normalized archive filename prefix.
    @satisfies SRS-829
    """
    return re.sub(r"[-_.]+", "_", project_name.strip()).lower()


def _add_error(
    errors: list[dict[str, str]],
    code: str,
    target: str,
    message: str,
) -> None:
    """!
    @brief Append one structured error entry to the archive-check error accumulator.
    @param errors {list[dict[str, str]]} Mutable list of structured error dicts.
    @param code {str} Stable machine-readable error code.
    @param target {str} Archive name, resource path, or scope where the defect occurred.
    @param message {str} Human-readable diagnostic message.
    @return {None} Function return value.
    @satisfies SRS-829
    """
    errors.append({"code": code, "target": target, "message": message})


def _read_pyproject_metadata(source_root: Path) -> tuple[str | None, str | None]:
    """!
    @brief Read `[project].name` and `[project].version` from `<source_root>/pyproject.toml`.
    @details Uses stdlib `tomllib` to parse `pyproject.toml` without external dependencies.
      Complexity: O(F) over file size. Side effects: read-only file read.
    @param source_root {Path} Repository root directory containing `pyproject.toml`.
    @return {tuple[str | None, str | None]} `(project_name, project_version)` tuple.
    @satisfies SRS-828, SRS-829
    """
    pyproject = source_root / "pyproject.toml"
    if not pyproject.is_file():
        return None, None
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None, None
    project = data.get("project")
    if not isinstance(project, dict):
        return None, None
    raw_name = project.get("name")
    raw_version = project.get("version")
    name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else None
    version = (
        _normalize_version(raw_version)
        if isinstance(raw_version, str) and raw_version.strip()
        else None
    )
    return name, version


def _sha256_bytes(payload: bytes) -> str:
    """!
    @brief Compute lowercase hexadecimal SHA-256 digest of raw bytes.
    @param payload {bytes} Input byte buffer.
    @return {str} 64-character hex SHA-256 digest.
    @satisfies SRS-829
    """
    return hashlib.sha256(payload).hexdigest()


def _collect_source_resources(
    source_root: Path,
    errors: list[dict[str, str]],
) -> dict[str, str]:
    """!
    @brief Collect expected SHA-256 digests for all canonical resources in the source tree.
    @details Validates exact non-symlink regular file inventory for the 18 canonical
      prompts, 4 canonical templates, one protocol, and `prompts-version.txt` under
      `<source_root>/src/usereq/resources/`. Complexity: O(R) over resource bytes.
      Side effects: read-only filesystem reads.
    @param source_root {Path} Repository root directory.
    @param errors {list[dict[str, str]]} Mutable error accumulator.
    @return {dict[str, str]} Mapping from resource-relative POSIX path to SHA-256 hex digest.
    @satisfies SRS-274, SRS-829
    """
    resources_root = source_root / "src" / "usereq" / "resources"
    if resources_root.is_symlink():
        _add_error(
            errors,
            "SOURCE_SYMLINK_FORBIDDEN",
            "src/usereq/resources",
            "Source resources directory must not be a symbolic link.",
        )
        return {}
    if not resources_root.is_dir():
        _add_error(
            errors,
            "SOURCE_RESOURCES_MISSING",
            "src/usereq/resources",
            f"Source resources directory does not exist: {resources_root}",
        )
        return {}

    digests: dict[str, str] = {}
    dir_specs = (
        ("prompts", CANONICAL_PROMPT_FILES),
        ("templates", CANONICAL_TEMPLATE_FILES),
        ("protocols", CANONICAL_PROTOCOL_FILES),
    )
    for subdir_name, expected_names in dir_specs:
        subdir = resources_root / subdir_name
        if subdir.is_symlink():
            _add_error(
                errors,
                "SOURCE_SYMLINK_FORBIDDEN",
                f"src/usereq/resources/{subdir_name}",
                f"Source directory '{subdir_name}' must not be a symbolic link.",
            )
            continue
        if not subdir.is_dir():
            _add_error(
                errors,
                "SOURCE_DIR_MISSING",
                f"src/usereq/resources/{subdir_name}",
                f"Source directory '{subdir_name}' is missing.",
            )
            continue

        expected_set = set(expected_names)
        present = {
            entry.name: entry
            for entry in sorted(subdir.iterdir())
            if entry.name != "__init__.py" and entry.name != "__pycache__"
        }
        present_names = set(present.keys())
        for missing in sorted(expected_set - present_names):
            _add_error(
                errors,
                "SOURCE_RESOURCE_MISSING",
                f"{subdir_name}/{missing}",
                f"Missing canonical source resource '{subdir_name}/{missing}'.",
            )
        for extra in sorted(present_names - expected_set):
            _add_error(
                errors,
                "SOURCE_RESOURCE_EXTRA",
                f"{subdir_name}/{extra}",
                f"Unexpected non-canonical source resource '{subdir_name}/{extra}'.",
            )
        for fname in sorted(expected_set & present_names):
            entry = present[fname]
            rel_key = f"{subdir_name}/{fname}"
            if entry.is_symlink():
                _add_error(
                    errors,
                    "SOURCE_SYMLINK_FORBIDDEN",
                    rel_key,
                    f"Source resource '{rel_key}' must not be a symbolic link.",
                )
                continue
            if not entry.is_file():
                _add_error(
                    errors,
                    "SOURCE_NOT_REGULAR_FILE",
                    rel_key,
                    f"Source resource '{rel_key}' must be a regular file.",
                )
                continue
            try:
                digests[rel_key] = _sha256_bytes(entry.read_bytes())
            except OSError as exc:
                _add_error(
                    errors,
                    "SOURCE_READ_ERROR",
                    rel_key,
                    f"Unable to read source resource '{rel_key}': {exc}",
                )

    version_marker = resources_root / PROMPTS_VERSION_FILENAME
    if version_marker.is_symlink():
        _add_error(
            errors,
            "SOURCE_SYMLINK_FORBIDDEN",
            PROMPTS_VERSION_FILENAME,
            f"Source resource '{PROMPTS_VERSION_FILENAME}' must not be a symbolic link.",
        )
    elif not version_marker.is_file():
        _add_error(
            errors,
            "SOURCE_RESOURCE_MISSING",
            PROMPTS_VERSION_FILENAME,
            f"Missing canonical source resource '{PROMPTS_VERSION_FILENAME}'.",
        )
    else:
        try:
            marker_bytes = version_marker.read_bytes()
        except OSError as exc:
            _add_error(
                errors,
                "SOURCE_READ_ERROR",
                PROMPTS_VERSION_FILENAME,
                f"Unable to read '{PROMPTS_VERSION_FILENAME}': {exc}",
            )
        else:
            if not marker_bytes.strip():
                _add_error(
                    errors,
                    "SOURCE_EMPTY_PROMPTS_VERSION",
                    PROMPTS_VERSION_FILENAME,
                    f"Source resource '{PROMPTS_VERSION_FILENAME}' must not be empty.",
                )
            else:
                digests[PROMPTS_VERSION_FILENAME] = _sha256_bytes(marker_bytes)

    return digests


def _verify_archive_resource_map(
    archive_label: str,
    archive_digests: dict[str, str],
    expected_digests: dict[str, str],
    errors: list[dict[str, str]],
) -> None:
    """!
    @brief Compare extracted archive resource digests against expected source digests.
    @param archive_label {str} Archive filename label for diagnostics.
    @param archive_digests {dict[str, str]} Resource-relative paths to SHA-256 in archive.
    @param expected_digests {dict[str, str]} Expected resource-relative paths to SHA-256.
    @param errors {list[dict[str, str]]} Mutable error accumulator.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829
    """
    expected_keys = set(expected_digests.keys())
    actual_keys = set(archive_digests.keys())

    for missing in sorted(expected_keys - actual_keys):
        _add_error(
            errors,
            "ARCHIVE_RESOURCE_MISSING",
            f"{archive_label}:{missing}",
            f"Archive '{archive_label}' is missing required resource '{missing}'.",
        )
    for extra in sorted(actual_keys - expected_keys):
        _add_error(
            errors,
            "ARCHIVE_RESOURCE_EXTRA",
            f"{archive_label}:{extra}",
            f"Archive '{archive_label}' contains unexpected resource '{extra}'.",
        )
    for shared in sorted(expected_keys & actual_keys):
        if archive_digests[shared] != expected_digests[shared]:
            _add_error(
                errors,
                "ARCHIVE_CONTENT_MISMATCH",
                f"{archive_label}:{shared}",
                (
                    f"SHA-256 mismatch for '{shared}' in '{archive_label}': "
                    f"archive={archive_digests[shared][:12]} expected={expected_digests[shared][:12]}."
                ),
            )


def _is_tracked_resource_subpath(rel_resource: str) -> bool:
    """!
    @brief Check whether a resource-relative path falls under prompts/, templates/, protocols/, or prompts-version.txt.
    @param rel_resource {str} Path relative to `usereq/resources/`.
    @return {bool} True if the path belongs to the verified resource inventory.
    @satisfies SRS-829
    """
    if rel_resource == PROMPTS_VERSION_FILENAME:
        return True
    if rel_resource.startswith(("prompts/", "templates/", "protocols/")):
        basename = rel_resource.rsplit("/", 1)[-1]
        return not (basename in ("__init__.py", "") or "/__pycache__/" in rel_resource)
    return False


def _verify_wheel(
    wheel_path: Path,
    expected_digests: dict[str, str],
    errors: list[dict[str, str]],
) -> None:
    """!
    @brief Verify canonical resource inventory and SHA-256 parity inside a `.whl` archive.
    @details Reads matching zip entries strictly in memory without extracting to disk,
      rejecting duplicate members and zip symlinks. Complexity: O(M) over archive bytes.
      Side effects: read-only file read.
    @param wheel_path {Path} Wheel archive path.
    @param expected_digests {dict[str, str]} Expected resource-relative SHA-256 map.
    @param errors {list[dict[str, str]]} Mutable error accumulator.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829
    """
    archive_label = wheel_path.name
    prefix = "usereq/resources/"
    archive_digests: dict[str, str] = {}
    try:
        with zipfile.ZipFile(wheel_path, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                member_name = info.filename.lstrip("./")
                if not member_name.startswith(prefix):
                    continue
                rel_resource = member_name[len(prefix) :]
                if not _is_tracked_resource_subpath(rel_resource):
                    continue
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    _add_error(
                        errors,
                        "ARCHIVE_SYMLINK_FORBIDDEN",
                        f"{archive_label}:{rel_resource}",
                        f"Wheel '{archive_label}' contains forbidden symlink '{rel_resource}'.",
                    )
                    continue
                if rel_resource in archive_digests:
                    _add_error(
                        errors,
                        "ARCHIVE_DUPLICATE_MEMBER",
                        f"{archive_label}:{rel_resource}",
                        f"Wheel '{archive_label}' contains duplicate member '{rel_resource}'.",
                    )
                    continue
                archive_digests[rel_resource] = _sha256_bytes(zf.read(info))
    except (OSError, zipfile.BadZipFile) as exc:
        _add_error(
            errors,
            "ARCHIVE_UNREADABLE",
            archive_label,
            f"Unable to read wheel archive '{archive_label}': {exc}",
        )
        return

    _verify_archive_resource_map(archive_label, archive_digests, expected_digests, errors)


def _verify_sdist(
    sdist_path: Path,
    expected_digests: dict[str, str],
    errors: list[dict[str, str]],
) -> None:
    """!
    @brief Verify canonical resource inventory and SHA-256 parity inside a `.tar.gz` sdist.
    @details Reads matching tar members strictly in memory via `extractfile()` without
      extracting to disk, rejecting non-regular links and duplicate resource members.
      Complexity: O(M) over archive bytes. Side effects: read-only file read.
    @param sdist_path {Path} Source distribution archive path.
    @param expected_digests {dict[str, str]} Expected resource-relative SHA-256 map.
    @param errors {list[dict[str, str]]} Mutable error accumulator.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829
    """
    archive_label = sdist_path.name
    marker = "/src/usereq/resources/"
    archive_digests: dict[str, str] = {}
    try:
        with tarfile.open(sdist_path, "r:gz") as tf:
            for member in tf.getmembers():
                if member.isdir():
                    continue
                normalized_name = member.name.lstrip("./")
                if marker not in normalized_name:
                    continue
                _, rel_resource = normalized_name.split(marker, 1)
                if not _is_tracked_resource_subpath(rel_resource):
                    continue
                if member.issym() or member.islnk() or not member.isfile():
                    _add_error(
                        errors,
                        "ARCHIVE_SYMLINK_FORBIDDEN",
                        f"{archive_label}:{rel_resource}",
                        f"Sdist '{archive_label}' contains non-regular resource member '{rel_resource}'.",
                    )
                    continue
                if rel_resource in archive_digests:
                    _add_error(
                        errors,
                        "ARCHIVE_DUPLICATE_MEMBER",
                        f"{archive_label}:{rel_resource}",
                        f"Sdist '{archive_label}' contains duplicate member '{rel_resource}'.",
                    )
                    continue
                extracted = tf.extractfile(member)
                if extracted is None:
                    _add_error(
                        errors,
                        "ARCHIVE_UNREADABLE",
                        f"{archive_label}:{rel_resource}",
                        f"Unable to read member '{rel_resource}' from '{archive_label}'.",
                    )
                    continue
                archive_digests[rel_resource] = _sha256_bytes(extracted.read())
    except (OSError, tarfile.TarError) as exc:
        _add_error(
            errors,
            "ARCHIVE_UNREADABLE",
            archive_label,
            f"Unable to read sdist archive '{archive_label}': {exc}",
        )
        return

    _verify_archive_resource_map(archive_label, archive_digests, expected_digests, errors)


def verify_distribution_archives(
    dist_dir: Path,
    source_root: Path,
    *,
    expected_version: str | None = None,
) -> dict[str, Any]:
    """!
    @brief Verify wheel and sdist inventory, version match, and bundled-resource byte parity.
    @details Validates that `dist_dir` contains exactly one `*.whl` and one `*.tar.gz`
      matching `expected_version` (explicit `--version` or `[project].version` from
      `<source_root>/pyproject.toml`), rejects stale, duplicate, missing, or wrong-version
      archives, and verifies exact inventory and SHA-256 parity of all 18 canonical prompts,
      4 canonical templates, one protocol, and `prompts-version.txt` inside both archives against
      `<source_root>/src/usereq/resources/`. Complexity: O(M) over archive and resource bytes.
      Side effects: strictly read-only filesystem reads.
    @param dist_dir {Path} Directory containing the built distribution archives.
    @param source_root {Path} Repository root containing `pyproject.toml` and `src/usereq/resources/`.
    @param expected_version {str | None} Optional explicit expected version string (leading `v` tolerated).
    @return {dict[str, Any]} Schema-v1 structured verification report (`ok`, `errors`, `manifest`, etc.).
    @satisfies SRS-274, SRS-477, SRS-550, SRS-572, SRS-828, SRS-829
    """
    errors: list[dict[str, str]] = []
    dist_path = Path(dist_dir)
    root_path = Path(source_root)

    pyproject_name, pyproject_version = _read_pyproject_metadata(root_path)
    dist_name = _normalize_dist_name(pyproject_name) if pyproject_name else _DEFAULT_DIST_NAME

    resolved_version: str | None
    if expected_version is not None:
        normalized_arg = _normalize_version(expected_version)
        if not normalized_arg:
            _add_error(
                errors,
                "ARCHIVE_INVALID_VERSION",
                "--version",
                "Explicit --version value is empty after normalization.",
            )
            resolved_version = None
        else:
            resolved_version = normalized_arg
    else:
        resolved_version = pyproject_version
        if not resolved_version:
            _add_error(
                errors,
                "ARCHIVE_VERSION_UNRESOLVED",
                "pyproject.toml",
                f"Unable to resolve [project].version from '{root_path / 'pyproject.toml'}'.",
            )

    expected_digests = _collect_source_resources(root_path, errors)

    wheel_path: Path | None = None
    sdist_path: Path | None = None

    if not dist_path.is_dir():
        _add_error(
            errors,
            "ARCHIVE_DIST_DIR_MISSING",
            str(dist_path),
            f"Distribution directory does not exist: '{dist_path}'.",
        )
    else:
        entries = sorted(dist_path.iterdir(), key=lambda p: p.name)
        wheels = [entry for entry in entries if entry.is_file() and entry.name.endswith(".whl")]
        sdists = [entry for entry in entries if entry.is_file() and entry.name.endswith(".tar.gz")]

        if len(wheels) != 1:
            _add_error(
                errors,
                "ARCHIVE_WHEEL_COUNT",
                str(dist_path),
                f"Expected exactly 1 wheel (*.whl) in '{dist_path}', found {len(wheels)}: "
                f"{[w.name for w in wheels]}.",
            )
        else:
            wheel_path = wheels[0]

        if len(sdists) != 1:
            _add_error(
                errors,
                "ARCHIVE_SDIST_COUNT",
                str(dist_path),
                f"Expected exactly 1 sdist (*.tar.gz) in '{dist_path}', found {len(sdists)}: "
                f"{[s.name for s in sdists]}.",
            )
        else:
            sdist_path = sdists[0]

        if wheel_path is not None and resolved_version is not None:
            wheel_parts = wheel_path.name[:-4].split("-")
            wheel_name_ok = len(wheel_parts) >= 2 and _normalize_dist_name(wheel_parts[0]) == dist_name
            wheel_ver_ok = len(wheel_parts) >= 2 and wheel_parts[1] == resolved_version
            if not (wheel_name_ok and wheel_ver_ok):
                _add_error(
                    errors,
                    "ARCHIVE_VERSION_MISMATCH",
                    wheel_path.name,
                    (
                        f"Wheel '{wheel_path.name}' does not match expected "
                        f"'{dist_name}-{resolved_version}-*.whl'."
                    ),
                )

        if sdist_path is not None and resolved_version is not None:
            allowed_sdists = {f"{dist_name}-{resolved_version}.tar.gz"}
            if pyproject_name:
                allowed_sdists.add(f"{pyproject_name}-{resolved_version}.tar.gz")
            if sdist_path.name not in allowed_sdists:
                _add_error(
                    errors,
                    "ARCHIVE_VERSION_MISMATCH",
                    sdist_path.name,
                    (
                        f"Sdist '{sdist_path.name}' does not match expected "
                        f"'{dist_name}-{resolved_version}.tar.gz'."
                    ),
                )

        if wheel_path is not None and expected_digests:
            _verify_wheel(wheel_path, expected_digests, errors)
        if sdist_path is not None and expected_digests:
            _verify_sdist(sdist_path, expected_digests, errors)

    sorted_errors = sorted(
        errors, key=lambda item: (item["target"], item["code"], item["message"])
    )
    sorted_manifest = {key: expected_digests[key] for key in sorted(expected_digests)}

    return {
        "schema_version": ARCHIVE_CHECK_SCHEMA_VERSION,
        "dist_dir": str(dist_path),
        "source_root": str(root_path),
        "expected_version": resolved_version,
        "wheel": wheel_path.name if wheel_path is not None else None,
        "sdist": sdist_path.name if sdist_path is not None else None,
        "checked_resource_count": len(sorted_manifest),
        "ok": len(sorted_errors) == 0,
        "errors": sorted_errors,
        "manifest": sorted_manifest,
    }


def format_archive_check_text(report: dict[str, Any]) -> str:
    """!
    @brief Render an `archive_check` report dictionary as human-readable text.
    @details Formats pass/fail verdict, expected version, verified wheel/sdist filenames,
      checked resource count, and every structured error. Complexity: O(E) over error count.
      Side effects: none.
    @param report {dict[str, Any]} Verification report returned by `verify_distribution_archives`.
    @return {str} Multi-line plain-text summary.
    @satisfies SRS-828, SRS-829
    """
    status = "OK" if report["ok"] else "FAIL"
    lines = [
        f"Archive Check: {report['dist_dir']}",
        (
            f"Status: {status} "
            f"(version={report['expected_version'] or 'unknown'}, "
            f"wheel={report['wheel'] or 'none'}, "
            f"sdist={report['sdist'] or 'none'}, "
            f"resources={report['checked_resource_count']}, "
            f"errors={len(report['errors'])})"
        ),
    ]
    if report["errors"]:
        lines.append("Errors:")
        for err in report["errors"]:
            lines.append(f"  - [{err['code']}] {err['target']}: {err['message']}")
    return "\n".join(lines)


def _build_arg_parser() -> argparse.ArgumentParser:
    """!
    @brief Build the CLI argument parser for standalone and module execution.
    @return {argparse.ArgumentParser} Configured parser accepting `--dist-dir`,
      `--source-root`, optional `--version`, and `--json`.
    @satisfies SRS-828, SRS-829
    """
    parser = argparse.ArgumentParser(
        prog="archive_check",
        description=(
            "Verify exact wheel/sdist archive inventory, version match, and SHA-256 "
            "parity of bundled prompts, templates, protocols, and prompts-version.txt."
        ),
    )
    parser.add_argument(
        "--dist-dir",
        required=True,
        help="Directory containing the built .whl and .tar.gz archives.",
    )
    parser.add_argument(
        "--source-root",
        required=True,
        help="Repository root containing pyproject.toml and src/usereq/resources/.",
    )
    parser.add_argument(
        "--version",
        default=None,
        help="Expected release version (optional leading 'v' stripped; defaults to pyproject.toml).",
    )
    parser.add_argument(
        "--json",
        dest="emit_json",
        action="store_true",
        help="Emit the structured schema-v1 verification report as JSON on stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """!
    @brief CLI entrypoint for `python3 -m usereq.archive_check` and bare script execution.
    @details Parses CLI arguments, executes `verify_distribution_archives(...)`, writes
      either JSON (`--json`) or plain-text summary to stdout, and returns exit code `0`
      when `report['ok']` is True or `1` otherwise. Complexity: O(M) over archive bytes.
      Side effects: writes report to stdout.
    @param argv {list[str] | None} Optional CLI argument list; defaults to `sys.argv[1:]`.
    @return {int} Exit code (`0` pass, `1` verification failure).
    @satisfies SRS-828, SRS-829
    """
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    report = verify_distribution_archives(
        Path(args.dist_dir),
        Path(args.source_root),
        expected_version=args.version,
    )
    if args.emit_json:
        print(json.dumps(report, indent=2))
    else:
        print(format_archive_check_text(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
