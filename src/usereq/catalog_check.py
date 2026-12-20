"""!
@file catalog_check.py
@brief Offline, zero-write structural validator and multi-provider dry-renderer for prompt catalogs.
@details Implements `catalog-check --source DIR [--tag TAG] [--json]` without requiring
  `--prj-base`, network access, or disk writes. Validates the 17 canonical prompts and
  5 canonical templates as non-symlink regular files, checks YAML frontmatter fields,
  uniform normalized versions matching optional `--tag`, single trailing `%%ARGS%%`,
  canonical install tokens only, zero `%%...%%` in templates, and dry-renders every
  prompt in memory across all 7 supported providers verifying `name == req-<stem>`,
  zero leftover `%%...%%`, and preserved `$ARGUMENTS` and `{{...}}` placeholders.
@satisfies SRS-820, SRS-821
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from . import __version__ as _PACKAGE_VERSION
from .config_schema import VALID_PROVIDER_NAMES
from .srs_tools import SUPPORTED_WORKFLOW_PROTOCOLS

CATALOG_CHECK_SCHEMA_VERSION: int = 1
"""! @brief Schema version emitted by `catalog-check --json` payloads."""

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
    "renumber.md",
    "workflow.md",
    "write.md",
)
"""! @brief Canonical set of 17 prompt Markdown files required under `<source>/prompts/`."""

CANONICAL_TEMPLATE_FILES: tuple[str, ...] = (
    "Agentic_Text_Authoring_Guidance.md",
    "Document_Source_Code_in_Doxygen_Style.md",
    "Execution_Protocol_Common.md",
    "HDT_Test_Authoring_Guide.md",
    "Requirements_Template.md",
)
"""! @brief Canonical set of 5 template Markdown files required under `<source>/templates/`."""

CANONICAL_INSTALL_TOKENS: frozenset[str] = frozenset(
    {
        "%%ARGS%%",
        "%%TEMPLATE_PATH%%",
        "%%CLIUSEREQVERSION%%",
    }
)
"""! @brief Only install-time `%%...%%` tokens permitted in source prompt files."""

SUPPORTED_CATALOG_PROVIDERS: tuple[str, ...] = tuple(sorted(VALID_PROVIDER_NAMES))
"""! @brief Sorted tuple of all 7 supported providers exercised during in-memory dry-rendering."""

_FRONTMATTER_RE = re.compile(r"^\s*---\r?\n(.*?)\r?\n---\r?\n(.*)$", re.DOTALL)
_INSTALL_TOKEN_RE = re.compile(r"%%[^%\s]+%%")
_LEFTOVER_TOKEN_RE = re.compile(r"%%[^%\r\n]*%%")
_RUNTIME_PLACEHOLDER_RE = re.compile(r"\{\{[^{}\r\n]+\}\}")


def _normalize_version(raw: str) -> str:
    """!
    @brief Normalize a version or release tag string by trimming whitespace and optional leading `v`.
    @param raw {str} Raw version or tag string.
    @return {str} Normalized version string without leading `v`/`V`.
    @satisfies SRS-820
    """
    value = raw.strip()
    if value.lower().startswith("v") and len(value) > 1:
        value = value[1:].strip()
    return value


def _extract_frontmatter_entry(frontmatter: str, key: str) -> str:
    """!
    @brief Extract verbatim top-level YAML entry block from frontmatter text.
    @param frontmatter {str} YAML frontmatter text without `---` delimiters.
    @param key {str} Top-level YAML key name.
    @return {str} Verbatim entry block, or empty string when absent.
    @satisfies SRS-821
    """
    lines = frontmatter.splitlines()
    pattern = re.compile(rf"^{re.escape(key)}\s*:")
    for idx, line in enumerate(lines):
        if not pattern.match(line):
            continue
        block = [line]
        for nested in lines[idx + 1 :]:
            if nested.strip() and not nested[0].isspace():
                break
            block.append(nested)
        while block and not block[-1].strip():
            block.pop()
        return "\n".join(block)
    return ""


def _yaml_double_quote_escape(value: str) -> str:
    """!
    @brief Escape backslashes and double quotes for YAML double-quoted scalar emission.
    @param value {str} Raw string value.
    @return {str} Escaped YAML scalar content.
    @satisfies SRS-821
    """
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _dry_render_skill_for_provider(
    prompt_stem: str,
    raw_content: str,
    *,
    provider: str,
    cli_version: str,
) -> str:
    """!
    @brief Dry-render one source prompt into a provider `SKILL.md` document strictly in memory.
    @details Mirrors the `cli-usereq install` rendering pipeline: substitutes
      `%%CLIUSEREQVERSION%%` prior to frontmatter extraction, emits `name: req-<stem>`
      and single-line escaped `description`, preserves verbatim `version`,
      `compatibility`, and `metadata` blocks, and substitutes `%%TEMPLATE_PATH%%` and
      `%%ARGS%%` (`$ARGUMENTS`) without touching disk. Complexity: O(N) over content size.
      Side effects: none.
    @param prompt_stem {str} Prompt filename stem (e.g. `orchestrate`, `new`).
    @param raw_content {str} Raw UTF-8 prompt file text.
    @param provider {str} Provider name from `SUPPORTED_CATALOG_PROVIDERS`.
    @param cli_version {str} CLI version substituted for `%%CLIUSEREQVERSION%%`.
    @return {str} Dry-rendered `SKILL.md` UTF-8 text.
    @throws {ValueError} When leading frontmatter delimiters are missing or invalid.
    @satisfies SRS-821
    """
    del provider  # Rendered SKILL.md format is uniform across all 7 providers.
    substituted = raw_content.replace("%%CLIUSEREQVERSION%%", cli_version)
    match = _FRONTMATTER_RE.match(substituted)
    if not match:
        raise ValueError("Missing leading YAML frontmatter block.")
    frontmatter, body = match.group(1), match.group(2)
    parsed = yaml.safe_load(frontmatter)
    if not isinstance(parsed, dict):
        raise ValueError("Frontmatter does not parse to a YAML mapping.")

    desc_raw = parsed.get("description") or parsed.get("usage") or ""
    desc_single_line = " ".join(str(desc_raw).split())
    desc_escaped = _yaml_double_quote_escape(desc_single_line)

    rendered_body = body.replace(
        "%%TEMPLATE_PATH%%", "~/.local/share/cli-usereq/templates"
    ).replace("%%ARGS%%", "$ARGUMENTS")
    if not rendered_body.endswith("\n"):
        rendered_body += "\n"

    fm_lines = [
        "---",
        f"name: req-{prompt_stem}",
        f'description: "{desc_escaped}"',
    ]
    for entry_key in ("version", "compatibility", "metadata"):
        entry_block = _extract_frontmatter_entry(frontmatter, entry_key)
        if entry_block:
            fm_lines.extend(entry_block.splitlines())
    fm_lines.append("---")
    return "\n".join(fm_lines) + "\n\n" + rendered_body


def _add_error(
    errors: list[dict[str, str]], code: str, file_ref: str, message: str
) -> None:
    """!
    @brief Append one structured error record to the catalog-check error list.
    @param errors {list[dict[str, str]]} Mutable list of error records.
    @param code {str} Stable machine-readable error code.
    @param file_ref {str} Relative path or scope associated with the error.
    @param message {str} Human-readable diagnostic message.
    @return {None} Function return value.
    @satisfies SRS-820, SRS-821
    """
    errors.append({"code": code, "file": file_ref, "message": message})


def _validate_directory_entries(
    subdir: Path,
    subdir_label: str,
    expected_files: tuple[str, ...],
    missing_code: str,
    extra_code: str,
    errors: list[dict[str, str]],
) -> list[tuple[str, Path]]:
    """!
    @brief Validate exact non-symlink regular file inventory inside one catalog subdirectory.
    @param subdir {Path} Subdirectory (`prompts` or `templates`) under source root.
    @param subdir_label {str} Relative subdirectory label (`prompts` or `templates`).
    @param expected_files {tuple[str, ...]} Canonical expected filenames.
    @param missing_code {str} Error code for missing canonical files.
    @param extra_code {str} Error code for unexpected entries.
    @param errors {list[dict[str, str]]} Accumulator for validation errors.
    @return {list[tuple[str, Path]]} Sorted list of `(rel_posix, path)` for valid regular files.
    @satisfies SRS-820
    """
    if subdir.is_symlink():
        _add_error(
            errors,
            "CATALOG_SYMLINK_FORBIDDEN",
            subdir_label,
            f"Catalog directory '{subdir_label}' must not be a symbolic link.",
        )
        return []
    if not subdir.is_dir():
        _add_error(
            errors,
            "CATALOG_MISSING_DIR",
            subdir_label,
            f"Required catalog directory '{subdir_label}' is missing.",
        )
        return []

    expected_set = set(expected_files)
    present_entries = {entry.name: entry for entry in sorted(subdir.iterdir())}
    present_names = set(present_entries.keys())

    for missing in sorted(expected_set - present_names):
        _add_error(
            errors,
            missing_code,
            f"{subdir_label}/{missing}",
            f"Missing canonical file '{subdir_label}/{missing}'.",
        )
    for extra in sorted(present_names - expected_set):
        _add_error(
            errors,
            extra_code,
            f"{subdir_label}/{extra}",
            f"Unexpected non-canonical entry '{subdir_label}/{extra}'.",
        )

    valid_files: list[tuple[str, Path]] = []
    for fname in sorted(expected_set & present_names):
        entry = present_entries[fname]
        rel_posix = f"{subdir_label}/{fname}"
        if entry.is_symlink():
            _add_error(
                errors,
                "CATALOG_SYMLINK_FORBIDDEN",
                rel_posix,
                f"Catalog entry '{rel_posix}' must not be a symbolic link.",
            )
            continue
        if not entry.is_file():
            _add_error(
                errors,
                "CATALOG_NOT_REGULAR_FILE",
                rel_posix,
                f"Catalog entry '{rel_posix}' must be a regular file.",
            )
            continue
        valid_files.append((rel_posix, entry))
    return valid_files


def _validate_prompt_source_and_render(
    rel_posix: str,
    prompt_path: Path,
    raw_text: str,
    *,
    cli_version: str,
    errors: list[dict[str, str]],
) -> str | None:
    """!
    @brief Validate one prompt's frontmatter, tokens, trailing `%%ARGS%%`, and 7-provider dry-renders.
    @param rel_posix {str} Catalog-relative POSIX path (`prompts/<name>.md`).
    @param prompt_path {Path} Prompt file path.
    @param raw_text {str} UTF-8 prompt file text.
    @param cli_version {str} CLI version substituted during dry-rendering.
    @param errors {list[dict[str, str]]} Accumulator for validation errors.
    @return {str | None} Normalized `metadata.version` when valid, else None.
    @satisfies SRS-820, SRS-821
    """
    stem = prompt_path.stem
    expected_skill_name = f"req-{stem}"

    # 1. Canonical install tokens only.
    found_tokens = _INSTALL_TOKEN_RE.findall(raw_text)
    unknown_tokens = sorted(
        {tok for tok in found_tokens if tok not in CANONICAL_INSTALL_TOKENS}
    )
    for tok in unknown_tokens:
        _add_error(
            errors,
            "CATALOG_UNKNOWN_TOKEN",
            rel_posix,
            f"Non-canonical install token '{tok}' found in '{rel_posix}'.",
        )

    # 2. Single trailing %%ARGS%% check.
    args_count = raw_text.count("%%ARGS%%")
    if args_count == 0:
        _add_error(
            errors,
            "CATALOG_MISSING_ARGS",
            rel_posix,
            f"Prompt '{rel_posix}' must contain exactly one trailing '%%ARGS%%' token (found 0).",
        )
    elif args_count > 1:
        _add_error(
            errors,
            "CATALOG_DUPLICATE_ARGS",
            rel_posix,
            f"Prompt '{rel_posix}' must contain exactly one '%%ARGS%%' token (found {args_count}).",
        )

    # 3. Leading YAML frontmatter structure.
    fm_match = _FRONTMATTER_RE.match(raw_text)
    if not fm_match:
        _add_error(
            errors,
            "CATALOG_MISSING_FRONTMATTER",
            rel_posix,
            f"Prompt '{rel_posix}' is missing a valid leading YAML frontmatter block.",
        )
        return None
    fm_text, body_text = fm_match.group(1), fm_match.group(2)

    non_empty_body_lines = [ln.strip() for ln in body_text.splitlines() if ln.strip()]
    if args_count >= 1 and (
        not non_empty_body_lines or non_empty_body_lines[-1] != "%%ARGS%%"
    ):
        _add_error(
            errors,
            "CATALOG_TRAILING_ARGS",
            rel_posix,
            f"Prompt '{rel_posix}' must end with '%%ARGS%%' as its final non-empty line.",
        )

    try:
        fm_data = yaml.safe_load(fm_text)
    except yaml.YAMLError as exc:
        _add_error(
            errors,
            "CATALOG_INVALID_YAML",
            rel_posix,
            f"Invalid YAML frontmatter in '{rel_posix}': {exc}",
        )
        return None

    if not isinstance(fm_data, dict):
        _add_error(
            errors,
            "CATALOG_INVALID_YAML",
            rel_posix,
            f"YAML frontmatter in '{rel_posix}' must parse to a mapping.",
        )
        return None

    # Optional source `name`: if present must equal req-<stem>.
    if "name" in fm_data:
        src_name = fm_data.get("name")
        if not isinstance(src_name, str) or src_name.strip() != expected_skill_name:
            _add_error(
                errors,
                "CATALOG_INVALID_NAME",
                rel_posix,
                f"Optional frontmatter 'name' in '{rel_posix}' must equal '{expected_skill_name}'.",
            )

    # Required `description`.
    desc = fm_data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        _add_error(
            errors,
            "CATALOG_MISSING_FIELD",
            rel_posix,
            f"Prompt '{rel_posix}' requires a non-empty string 'description' in frontmatter.",
        )

    # Required `compatibility`.
    compat = fm_data.get("compatibility")
    compat_ok = (isinstance(compat, str) and bool(compat.strip())) or (
        isinstance(compat, dict)
        and isinstance(compat.get("cli-usereq"), str)
        and bool(str(compat.get("cli-usereq")).strip())
    )
    if not compat_ok:
        _add_error(
            errors,
            "CATALOG_MISSING_FIELD",
            rel_posix,
            f"Prompt '{rel_posix}' requires a valid 'compatibility' field in frontmatter.",
        )

    # Required `metadata` mapping with `version`, `argument-hint`, and optional `usereq-protocol`.
    metadata = fm_data.get("metadata")
    normalized_version: str | None = None
    if not isinstance(metadata, dict):
        _add_error(
            errors,
            "CATALOG_MISSING_FIELD",
            rel_posix,
            f"Prompt '{rel_posix}' requires a 'metadata' mapping in frontmatter.",
        )
    else:
        raw_ver = metadata.get("version")
        if not isinstance(raw_ver, str) or not raw_ver.strip():
            _add_error(
                errors,
                "CATALOG_MISSING_FIELD",
                rel_posix,
                f"Prompt '{rel_posix}' requires a non-empty string 'metadata.version'.",
            )
        else:
            normalized_version = _normalize_version(raw_ver)
            if not normalized_version:
                _add_error(
                    errors,
                    "CATALOG_MISSING_FIELD",
                    rel_posix,
                    f"Prompt '{rel_posix}' has an empty normalized 'metadata.version'.",
                )

        arg_hint = metadata.get("argument-hint")
        if not isinstance(arg_hint, str) or not arg_hint.strip():
            _add_error(
                errors,
                "CATALOG_MISSING_FIELD",
                rel_posix,
                f"Prompt '{rel_posix}' requires a non-empty string 'metadata.argument-hint'.",
            )

        if "usereq-protocol" in metadata:
            proto = metadata.get("usereq-protocol")
            if (
                not isinstance(proto, str)
                or proto.strip() not in SUPPORTED_WORKFLOW_PROTOCOLS
            ):
                _add_error(
                    errors,
                    "CATALOG_INVALID_PROTOCOL",
                    rel_posix,
                    (
                        f"Prompt '{rel_posix}' has invalid 'metadata.usereq-protocol': "
                        f"{proto!r} (supported: {', '.join(SUPPORTED_WORKFLOW_PROTOCOLS)})."
                    ),
                )

    # 4. Dry-render in memory across all 7 providers and verify invariants.
    source_runtime_tokens = Counter(_RUNTIME_PLACEHOLDER_RE.findall(raw_text))
    source_arguments_count = body_text.count("$ARGUMENTS")

    for provider in SUPPORTED_CATALOG_PROVIDERS:
        try:
            rendered = _dry_render_skill_for_provider(
                stem,
                raw_text,
                provider=provider,
                cli_version=cli_version,
            )
        except (ValueError, yaml.YAMLError) as exc:
            _add_error(
                errors,
                "CATALOG_RENDER_FAILED",
                rel_posix,
                f"Dry-render failed for provider '{provider}' on '{rel_posix}': {exc}",
            )
            continue

        rendered_match = _FRONTMATTER_RE.match(rendered)
        if not rendered_match:
            _add_error(
                errors,
                "CATALOG_RENDER_INVALID_FRONTMATTER",
                rel_posix,
                f"Dry-rendered SKILL.md for '{provider}' on '{rel_posix}' lacks valid frontmatter.",
            )
            continue
        rendered_fm_text, rendered_body = rendered_match.group(1), rendered_match.group(2)
        try:
            rendered_fm = yaml.safe_load(rendered_fm_text)
        except yaml.YAMLError as exc:
            _add_error(
                errors,
                "CATALOG_RENDER_INVALID_YAML",
                rel_posix,
                f"Dry-rendered SKILL.md YAML invalid for '{provider}' on '{rel_posix}': {exc}",
            )
            continue

        if not isinstance(rendered_fm, dict) or rendered_fm.get("name") != expected_skill_name:
            _add_error(
                errors,
                "CATALOG_RENDER_NAME_MISMATCH",
                rel_posix,
                (
                    f"Dry-rendered SKILL.md for '{provider}' on '{rel_posix}' must have "
                    f"name == '{expected_skill_name}'."
                ),
            )

        leftover = _LEFTOVER_TOKEN_RE.findall(rendered)
        if leftover:
            _add_error(
                errors,
                "CATALOG_RENDER_LEFTOVER_TOKEN",
                rel_posix,
                (
                    f"Dry-rendered SKILL.md for '{provider}' on '{rel_posix}' still contains "
                    f"unreplaced token(s): {', '.join(sorted(set(leftover)))}."
                ),
            )

        expected_arguments_count = source_arguments_count + args_count
        if rendered_body.count("$ARGUMENTS") != expected_arguments_count:
            _add_error(
                errors,
                "CATALOG_RENDER_ARGUMENTS_LOST",
                rel_posix,
                (
                    f"Dry-rendered SKILL.md for '{provider}' on '{rel_posix}' did not preserve "
                    f"$ARGUMENTS occurrences (expected {expected_arguments_count}, got "
                    f"{rendered_body.count('$ARGUMENTS')})."
                ),
            )

        rendered_runtime_tokens = Counter(_RUNTIME_PLACEHOLDER_RE.findall(rendered))
        if rendered_runtime_tokens != source_runtime_tokens:
            _add_error(
                errors,
                "CATALOG_RENDER_PLACEHOLDER_DRIFT",
                rel_posix,
                (
                    f"Dry-rendered SKILL.md for '{provider}' on '{rel_posix}' altered "
                    "'{{...}}' runtime placeholders."
                ),
            )

    return normalized_version


def validate_catalog(
    source_dir: Path,
    *,
    tag: str | None = None,
    cli_version: str | None = None,
) -> dict[str, Any]:
    """!
    @brief Validate a prompt and template catalog directory offline without writing to disk.
    @details Verifies exact presence of the 17 canonical prompts and 5 canonical templates
      as non-symlink regular UTF-8 files, validates YAML frontmatter, uniform normalized
      version matching optional `--tag`, single trailing `%%ARGS%%`, canonical install
      tokens only, zero `%%...%%` tokens in templates, and in-memory dry-rendering across
      all 7 providers verifying `name == req-<stem>`, zero leftover `%%...%%`, and
      preserved `$ARGUMENTS` and `{{...}}`. Builds a sorted SHA-256 `manifest` over all
      validated catalog files. Complexity: O(P * V * L) over P prompts, V providers, and
      content size L. Side effects: none (strictly read-only).
    @param source_dir {Path} Catalog root directory containing `prompts/` and `templates/`.
    @param tag {str | None} Optional expected release tag (normalized before comparison).
    @param cli_version {str | None} Optional CLI version used during in-memory dry-render.
    @return {dict[str, Any]} Schema-v1 catalog-check report dictionary (`ok`, `manifest`,
      `errors`, `warnings`, version metadata, and counts).
    @satisfies SRS-820, SRS-821
    """
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    manifest_unsorted: dict[str, str] = {}
    prompt_versions: dict[str, str] = {}

    resolved_cli_version = cli_version if cli_version is not None else (_PACKAGE_VERSION or "0.0.0")
    normalized_tag = _normalize_version(tag) if tag is not None else None
    if tag is not None and not normalized_tag:
        _add_error(
            errors,
            "CATALOG_INVALID_TAG",
            "<tag>",
            "Provided --tag value is empty after normalization.",
        )

    raw_source = Path(source_dir)
    if raw_source.is_symlink():
        _add_error(
            errors,
            "CATALOG_SYMLINK_FORBIDDEN",
            str(raw_source),
            f"Catalog source directory '{raw_source}' must not be a symbolic link.",
        )
    elif not raw_source.is_dir():
        _add_error(
            errors,
            "CATALOG_MISSING_SOURCE",
            str(raw_source),
            f"Catalog source directory does not exist: '{raw_source}'.",
        )
    else:
        prompt_files = _validate_directory_entries(
            raw_source / "prompts",
            "prompts",
            CANONICAL_PROMPT_FILES,
            "CATALOG_MISSING_PROMPT",
            "CATALOG_EXTRA_PROMPT",
            errors,
        )
        template_files = _validate_directory_entries(
            raw_source / "templates",
            "templates",
            CANONICAL_TEMPLATE_FILES,
            "CATALOG_MISSING_TEMPLATE",
            "CATALOG_EXTRA_TEMPLATE",
            errors,
        )

        for rel_posix, ppath in prompt_files:
            try:
                raw_bytes = ppath.read_bytes()
                raw_text = raw_bytes.decode("utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                _add_error(
                    errors,
                    "CATALOG_READ_ERROR",
                    rel_posix,
                    f"Unable to read UTF-8 prompt '{rel_posix}': {exc}",
                )
                continue
            manifest_unsorted[rel_posix] = hashlib.sha256(raw_bytes).hexdigest()
            ver = _validate_prompt_source_and_render(
                rel_posix,
                ppath,
                raw_text,
                cli_version=resolved_cli_version,
                errors=errors,
            )
            if ver is not None:
                prompt_versions[rel_posix] = ver

        for rel_posix, tpath in template_files:
            try:
                raw_bytes = tpath.read_bytes()
                raw_text = raw_bytes.decode("utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                _add_error(
                    errors,
                    "CATALOG_READ_ERROR",
                    rel_posix,
                    f"Unable to read UTF-8 template '{rel_posix}': {exc}",
                )
                continue
            manifest_unsorted[rel_posix] = hashlib.sha256(raw_bytes).hexdigest()
            if not raw_text.strip():
                _add_error(
                    errors,
                    "CATALOG_EMPTY_TEMPLATE",
                    rel_posix,
                    f"Template '{rel_posix}' must not be empty.",
                )
            tpl_tokens = _LEFTOVER_TOKEN_RE.findall(raw_text)
            if tpl_tokens:
                _add_error(
                    errors,
                    "CATALOG_TEMPLATE_INSTALL_TOKEN",
                    rel_posix,
                    (
                        f"Template '{rel_posix}' must not contain install tokens "
                        f"({', '.join(sorted(set(tpl_tokens)))})."
                    ),
                )

        # Uniform version across all prompts and optional --tag equality.
        unique_versions = sorted(set(prompt_versions.values()))
        if len(unique_versions) > 1:
            _add_error(
                errors,
                "CATALOG_VERSION_MISMATCH",
                "prompts",
                f"Prompts declare non-uniform metadata.version values: {', '.join(unique_versions)}.",
            )
        if normalized_tag:
            for rel_posix, ver in sorted(prompt_versions.items()):
                if ver != normalized_tag:
                    _add_error(
                        errors,
                        "CATALOG_TAG_MISMATCH",
                        rel_posix,
                        (
                            f"Prompt '{rel_posix}' version '{ver}' does not match "
                            f"expected --tag '{normalized_tag}'."
                        ),
                    )

    unique_versions_final = sorted(set(prompt_versions.values()))
    catalog_version = (
        unique_versions_final[0] if len(unique_versions_final) == 1 else None
    )
    sorted_manifest = {k: manifest_unsorted[k] for k in sorted(manifest_unsorted)}
    sorted_errors = sorted(
        errors, key=lambda item: (item["file"], item["code"], item["message"])
    )
    sorted_warnings = sorted(
        warnings, key=lambda item: (item["file"], item["code"], item["message"])
    )

    return {
        "schema_version": CATALOG_CHECK_SCHEMA_VERSION,
        "source": str(raw_source.resolve(strict=False)),
        "tag": tag,
        "normalized_tag": normalized_tag,
        "catalog_version": catalog_version,
        "providers_checked": list(SUPPORTED_CATALOG_PROVIDERS),
        "prompt_count": sum(1 for k in sorted_manifest if k.startswith("prompts/")),
        "template_count": sum(1 for k in sorted_manifest if k.startswith("templates/")),
        "ok": len(sorted_errors) == 0,
        "manifest": sorted_manifest,
        "errors": sorted_errors,
        "warnings": sorted_warnings,
    }


def format_catalog_check_text(report: dict[str, Any]) -> str:
    """!
    @brief Render a `catalog-check` report as concise human-readable text.
    @details Formats catalog source path, OK/FAIL verdict, version, counts, providers,
      and all structured errors and warnings. Complexity: O(E + W). Side effects: none.
    @param report {dict[str, Any]} Report dictionary produced by `validate_catalog`.
    @return {str} Multi-line plain-text summary.
    @satisfies SRS-820, SRS-821
    """
    status = "OK" if report["ok"] else "FAIL"
    lines = [
        f"Catalog Check: {report['source']}",
        (
            f"Status: {status} "
            f"(prompts={report['prompt_count']}, templates={report['template_count']}, "
            f"version={report['catalog_version'] or 'mixed'}, "
            f"errors={len(report['errors'])}, warnings={len(report['warnings'])})"
        ),
        f"Providers checked ({len(report['providers_checked'])}): {', '.join(report['providers_checked'])}",
    ]
    if report["errors"]:
        lines.append("\nErrors:")
        for err in report["errors"]:
            lines.append(f"  - [{err['code']}] {err['file']}: {err['message']}")
    if report["warnings"]:
        lines.append("\nWarnings:")
        for warn in report["warnings"]:
            lines.append(f"  - [{warn['code']}] {warn['file']}: {warn['message']}")
    return "\n".join(lines)
