"""!
@file config_cli.py
@brief Configuration CLI operations and deterministic tree rendering.
@details Implements the canonical configuration interface of the useReq CLI:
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
@author useReq
@version 0.75.3
"""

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
    CONFIG_KEYS,
    CONFIG_SECTION,
    GLOBAL_CONFIG_KEYS,
    KIND_ARRAY,
    KIND_BOOLEAN,
    KIND_DICTIONARY,
    KIND_MAP,
    KIND_SECTION,
    KIND_STRING,
    PROJECT_CONFIG_FILENAME,
    PROJECT_CONFIG_KEYS,
    REMOVED_PROJECT_CONFIG_KEYS,
    ROOT_LABEL,
    SCOPE_PROJECT,
    STATIC_CHECK_LANGUAGES,
    SchemaNode,
    default_static_check_map,
    find_field,
    find_removed_project_config_keys,
    format_removed_project_config_key_path_error,
    format_removed_project_config_keys_error,
    parameter_scope,
    schema_parameter,
    static_check_dir_scan_default,
)
from .table_style import bottom_border, header_separator, top_border

BRANCH = "├── "
"""! @brief Structural marker for a configuration node with a later sibling (SRS-524)."""

LAST = "└── "
"""! @brief Structural marker for the final configuration sibling at its depth (SRS-524)."""

INDENT = "    "
"""! @brief Exact four-ASCII-space ancestor prefix segment (SRS-524)."""

CONTINUE = "│   "
"""! @brief Ancestor prefix segment for an ancestor with a later sibling (SRS-524)."""

MISSING: Any = object()
"""! @brief Sentinel marking an absent optional configuration value (SRS-527)."""

PROJECT_BASE_ARG = " --prj-base <path>"
"""! @brief Argument suffix appended to published write examples of project-scoped parameters (SRS-779)."""


class ConfigError(Exception):
    """!
    @brief Expected configuration CLI failure with an English diagnostic.
    @details Carries the diagnostic text and the process exit code consumed by the CLI
    dispatcher so configuration failures never leak stack traces (SRS-532).
    """

    def __init__(self, message: str, code: int = 1) -> None:
        """!
        @brief Initialize one configuration failure payload.
        @param message {str} English diagnostic text written to stderr.
        @param code {int} Process exit code bound to the failure category.
        """
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class RenderNode:
    """!
    @brief One real configuration node of the rendered tree.
    @details Holds the canonical token, canonical path, node kind, the finalized heading
    line, attached detail blocks, and real child nodes. Tree topology derives exclusively
    from `children`; details never create structural depth (SRS-524, SRS-525).
    """

    token: str
    canonical_path: str
    kind: str
    heading: str
    details: list[list[str]] = field(default_factory=list)
    children: list[RenderNode] = field(default_factory=list)


@dataclass
class Target:
    """!
    @brief Resolved configuration path describing the operation target.
    @details `op` is one of `node`, `array_item`, `append`, `insert`, `dict_field`, or
    `map_key`. `container` is the mutable parent list/dictionary, `key` the list index or
    dictionary key, and `spec` the schema node governing the target value (SRS-533, SRS-534).
    """

    op: str
    spec: SchemaNode
    value: Any
    container: Any
    key: Any


def default_config(keys: Sequence[str] = CONFIG_KEYS) -> dict[str, Any]:
    """!
    @brief Build the default configuration of the requested canonical keys from the schema.
    @param keys {Sequence[str]} Canonical top-level keys to materialize; defaults to every key.
    @return {dict[str, Any]} Configuration payload holding the default of each requested key.
    @details Defaults are deep-copied so callers never mutate the shared schema objects
    (SRS-521, SRS-529). A key subset selects one storage scope: `GLOBAL_CONFIG_KEYS` for
    `~/.config/cli-usereq/config.json` and `PROJECT_CONFIG_KEYS` for
    `<prj-base>/.usereq.conf` (SRS-774). Complexity: O(K) over K requested keys.
    """
    result: dict[str, Any] = {}
    for child in CONFIG_SECTION.children:
        if child.token not in keys:
            continue
        result[child.token] = (
            copy.deepcopy(child.default) if child.has_default else None
        )
    return result


def read_raw_payload(config_path: Path) -> dict[str, Any]:
    """!
    @brief Read the raw configuration JSON payload without applying defaults.
    @param config_path {Path} Absolute global configuration file path.
    @return {dict[str, Any]} Parsed JSON object; empty dictionary when the file is absent.
    @throws {ConfigError} Raised when the file is unreadable, not JSON, or not a JSON object.
    @details Only the raw stored payload is returned; unknown keys are preserved here and
    dropped by the canonical writer (SRS-528, SRS-530).
    """
    if not config_path.is_file():
        return {}
    try:
        raw_text = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(
            f"Error: cannot read configuration file '{config_path}': {exc}"
        ) from exc
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"Error: configuration file '{config_path}' is not valid JSON: "
            f"{exc.msg} at line {exc.lineno} column {exc.colno}."
        ) from exc
    if not isinstance(payload, dict):
        raise ConfigError(
            f"Error: configuration file '{config_path}' must contain a JSON object."
        )
    if config_path.name == PROJECT_CONFIG_FILENAME:
        removed = find_removed_project_config_keys(payload)
        if removed:
            raise ConfigError(
                format_removed_project_config_keys_error(removed, config_path)
            )
    return payload


def _type_name(value: Any) -> str:
    """!
    @brief Return a stable English type name for one JSON value.
    @param value {Any} Parsed JSON value.
    @return {str} JSON type name used inside diagnostics.
    """
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def validate_node(node: SchemaNode, value: Any, path: str) -> None:
    """!
    @brief Validate one value against its schema node, including nested values.
    @param node {SchemaNode} Schema node governing the value.
    @param value {Any} Parsed JSON value to validate.
    @param path {str} Canonical path used inside diagnostics.
    @return {None} Function return value.
    @throws {ConfigError} Raised with an English diagnostic on any schema violation.
    @details Covers primitives, enums, arrays, map keys, fixed-field dictionaries, required
    fields, the Command `cmd` cross-field constraint, and the `scan-by-dir` capability
    cross-field constraint (SRS-530, SRS-536, SRS-586).
    """
    if node.kind == KIND_STRING:
        if not isinstance(value, str):
            raise ConfigError(
                f"Error: '{path}' must be a string, got {_type_name(value)}."
            )
        if node.non_empty and not value.strip():
            raise ConfigError(f"Error: '{path}' must be a non-empty string.")
        if node.enum is not None and value not in node.enum:
            allowed = ", ".join(node.enum)
            raise ConfigError(
                f"Error: '{path}' must be one of: {allowed}; got '{value}'."
            )
        return
    if node.kind == KIND_BOOLEAN:
        if not isinstance(value, bool):
            raise ConfigError(
                f"Error: '{path}' must be a JSON boolean, got {_type_name(value)}."
            )
        return
    if node.kind == KIND_ARRAY:
        if not isinstance(value, list):
            raise ConfigError(
                f"Error: '{path}' must be a JSON array, got {_type_name(value)}."
            )
        assert node.item is not None  # nosec B101
        for index, item in enumerate(value):
            validate_node(node.item, item, f"{path}:{index}")
        return
    if node.kind == KIND_MAP:
        if not isinstance(value, dict):
            raise ConfigError(
                f"Error: '{path}' must be a JSON object, got {_type_name(value)}."
            )
        assert node.item is not None  # nosec B101
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise ConfigError(
                    f"Error: '{path}' keys must be non-empty strings."
                )
            if node.key_enum is not None and key not in node.key_enum:
                allowed = ", ".join(node.key_enum)
                raise ConfigError(
                    f"Error: '{path}' key '{key}' must be one of: {allowed}."
                )
            validate_node(node.item, item, f"{path}:{key}")
        return
    if node.kind == KIND_DICTIONARY:
        if not isinstance(value, dict):
            raise ConfigError(
                f"Error: '{path}' must be a JSON object, got {_type_name(value)}."
            )
        known = {child.token: child for child in node.fields}
        for key in value:
            if key not in known:
                allowed = ", ".join(known)
                raise ConfigError(
                    f"Error: '{path}' has unknown field '{key}'; allowed fields: {allowed}."
                )
        for child in node.fields:
            if child.token in value:
                validate_node(child, value[child.token], f"{path}:{child.token}")
            elif not child.has_default and not child.optional:
                raise ConfigError(
                    f"Error: '{path}:{child.token}' is a required field."
                )
        if value.get("module") == "Command":
            cmd = value.get("cmd")
            if not isinstance(cmd, str) or not cmd.strip():
                raise ConfigError(
                    f"Error: '{path}:cmd' is required when module is Command."
                )
        if value.get("scan-by-dir") is True and not static_check_dir_scan_default(
            value.get("module"), value.get("cmd")
        ):
            raise ConfigError(
                f"Error: '{path}:scan-by-dir' must be false or absent: this entry does "
                "not support directory scanning."
            )
        if set(known) == {"pattern", "regex"}:
            raw_pattern = value.get("pattern", "")
            is_negation = (
                isinstance(raw_pattern, str) and raw_pattern.strip().startswith("!")
            )
            if "regex" not in value:
                if not is_negation:
                    raise ConfigError(
                        f"Error: '{path}:regex' is required for non-negation ver_rules pattern."
                    )
            else:
                raw_regex = value["regex"]
                try:
                    re.compile(raw_regex)
                except re.error as exc:
                    raise ConfigError(
                        f"Error: '{path}:regex' is not a valid regular expression: {exc}."
                    ) from exc
        return
    if node.kind == KIND_SECTION:
        if not isinstance(value, dict):
            raise ConfigError(
                f"Error: '{path}' must be a JSON object, got {_type_name(value)}."
            )
        for child in node.children:
            if child.token in value:
                validate_node(child, value[child.token], f"{path}:{child.token}")
        return
    raise ConfigError(f"Error: '{path}' uses unsupported schema kind '{node.kind}'.")


def _normalize_static_check_map(
    raw_map: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    """!
    @brief Merge validated per-language static-check overrides over packaged defaults.
    @details Starts from `default_static_check_map()` (all 20 packaged defaults) and
      overlays each stored language entry: omitted `"checkers"` inherits the language's
      packaged default list and omitted `"enabled"` derives `"enable"` when non-empty else
      `"disable"` (SRS-424, SRS-781, SRS-791). Complexity: O(L + E) over languages and
      checker entries. Side effects: none.
    @param raw_map {Mapping[str, Any]} Validated raw `"static-check"` object from storage.
    @return {dict[str, dict[str, Any]]} Effective merged per-language static-check map.
    @satisfies SRS-424, SRS-781, SRS-791
    """
    merged = default_static_check_map()
    for lang, lang_obj in raw_map.items():
        if not isinstance(lang_obj, Mapping):
            continue
        default_checkers = copy.deepcopy(merged.get(lang, {}).get("checkers", []))
        checkers = (
            copy.deepcopy(list(lang_obj["checkers"]))
            if "checkers" in lang_obj
            else default_checkers
        )
        enabled = (
            str(lang_obj["enabled"])
            if "enabled" in lang_obj
            else ("enable" if checkers else "disable")
        )
        merged[lang] = {"enabled": enabled, "checkers": checkers}
    return merged


def _normalize_effective_values(config: dict[str, Any]) -> dict[str, Any]:
    """!
    @brief Complete partial static-check language objects and strip release script values in place.
    @details Normalizes `static-check` language objects per SRS-791 and strips surrounding
      whitespace from `build_script` and `pre_release_check` per SRS-840.
      Complexity: O(L + E). Side effects: mutates `config`.
    @param config {dict[str, Any]} Validated configuration dictionary.
    @return {dict[str, Any]} The normalized configuration dictionary.
    @satisfies SRS-791, SRS-840
    """
    if "static-check" in config and isinstance(config["static-check"], dict):
        config["static-check"] = _normalize_static_check_map(config["static-check"])
    for script_key in ("build_script", "pre_release_check"):
        if script_key in config and isinstance(config[script_key], str):
            config[script_key] = config[script_key].strip()
    return config


def normalize_config(
    payload: dict[str, Any], keys: Sequence[str] = CONFIG_KEYS
) -> dict[str, Any]:
    """!
    @brief Merge a raw payload over the schema defaults and validate stored values.
    @details Rejects removed project directory keys (`docs-dir`, `tests-dir`, `src-dir`)
      when targeting `PROJECT_CONFIG_KEYS` (SRS-788). Keys outside `keys` are outside the
      addressed storage scope and are ignored here (SRS-288, SRS-530, SRS-769).
      `static-check` merges stored per-language overrides over `default_static_check_map()`
      (SRS-424, SRS-781, SRS-791). Complexity: O(K + L + E). Side effects: none.
    @param payload {dict[str, Any]} Raw stored JSON payload.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope; every
      other key of `payload` is ignored.
    @return {dict[str, Any]} Effective configuration holding every requested key.
    @throws {ConfigError} Raised when a stored canonical value violates the schema or
      removed project directory keys are present.
    @satisfies SRS-288, SRS-424, SRS-530, SRS-769, SRS-781, SRS-788, SRS-791
    """
    if tuple(keys) == PROJECT_CONFIG_KEYS:
        removed = find_removed_project_config_keys(payload)
        if removed:
            raise ConfigError(format_removed_project_config_keys_error(removed))
    config = default_config(keys)
    for key, value in payload.items():
        if key not in keys:
            continue
        child = schema_parameter(key)
        assert child is not None  # nosec B101
        validate_node(child, value, key)
        if key == "static-check" and isinstance(value, dict):
            config[key] = _normalize_static_check_map(value)
        else:
            config[key] = copy.deepcopy(value)
    return _normalize_effective_values(config)


def _has_missing_defaults(raw: Mapping[str, Any], keys: Sequence[str]) -> bool:
    """!
    @brief Detect whether a raw stored configuration payload omits any hardcoded default.
    @details Checks top-level canonical keys in `keys` and, when `"static-check"` belongs to
      `keys`, verifies that every canonical language in `STATIC_CHECK_LANGUAGES` is present
      as a mapping declaring both `"enabled"` and `"checkers"` (SRS-771, SRS-791, SRS-798,
      SRS-799). Complexity: O(K + L) over K keys and L canonical languages. Side effects:
      none.
    @param raw {Mapping[str, Any]} Raw stored JSON object loaded from disk (empty when absent).
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @return {bool} True when at least one canonical key or `static-check` language/field is
      absent; False when every parameter is already persisted.
    @satisfies SRS-771, SRS-791, SRS-798, SRS-799
    """
    for key in keys:
        if key not in raw:
            return True
    if "static-check" in keys:
        sc_raw = raw.get("static-check")
        if not isinstance(sc_raw, Mapping):
            return True
        for lang in STATIC_CHECK_LANGUAGES:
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


def _build_complete_payload(
    raw: Mapping[str, Any],
    keys: Sequence[str],
    *,
    preserve_unknown: bool = False,
) -> dict[str, Any]:
    """!
    @brief Materialize a complete scope payload filling only absent canonical defaults.
    @details Preserves every pre-existing canonical value in `raw`, fills missing top-level
      keys from schema defaults, and merges `"static-check"` over `default_static_check_map()`
      so all canonical languages declare `"enabled"` and `"checkers"` (SRS-424, SRS-770,
      SRS-771, SRS-791, SRS-798). When `preserve_unknown` is True, retains unknown
      third-party keys outside `CONFIG_KEYS` while always rejecting removed directory keys
      (`docs-dir`, `tests-dir`, `src-dir`, SRS-788, SRS-789). Complexity: O(K + L + E).
      Side effects: none.
    @param raw {Mapping[str, Any]} Stored or merged input mapping.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @param preserve_unknown {bool} True to keep third-party keys outside `CONFIG_KEYS`.
    @return {dict[str, Any]} Complete payload ready for atomic persistence.
    @throws {ConfigError} Raised if removed project directory keys appear in `raw`.
    @satisfies SRS-424, SRS-770, SRS-771, SRS-788, SRS-789, SRS-791, SRS-798
    """
    if tuple(keys) == PROJECT_CONFIG_KEYS or preserve_unknown:
        removed = find_removed_project_config_keys(raw)
        if removed:
            raise ConfigError(format_removed_project_config_keys_error(removed))
    defaults = default_config(keys)
    completed: dict[str, Any] = {}
    for key in keys:
        if key in raw:
            value = raw[key]
            if key == "static-check" and isinstance(value, Mapping):
                completed[key] = _normalize_static_check_map(value)
            elif key in ("build_script", "pre_release_check") and isinstance(
                value, str
            ):
                completed[key] = value.strip()
            else:
                completed[key] = copy.deepcopy(value)
        else:
            completed[key] = defaults[key]
    if preserve_unknown:
        for key, value in raw.items():
            if key not in CONFIG_KEYS and key not in REMOVED_PROJECT_CONFIG_KEYS:
                completed[key] = copy.deepcopy(value)
    return completed


def sync_missing_defaults(
    config_path: Path,
    keys: Sequence[str] = CONFIG_KEYS,
    *,
    preserve_unknown: bool = False,
) -> dict[str, Any]:
    """!
    @brief Read, validate, and explicitly persist missing hardcoded defaults into one configuration file.
    @details Invoked ONLY by explicit persistence commands (such as `--write-config`). Reads
      raw JSON from `config_path` (empty dict when absent), validates every stored canonical
      parameter of `keys` via `normalize_config` before any write so malformed or
      schema-invalid files are never mutated (SRS-530, SRS-799), skips disk writes when the
      file exists and every canonical key and `static-check` language field is already
      present, and otherwise atomically persists missing defaults while preserving
      pre-existing stored values and optional unknown keys (SRS-387, SRS-531, SRS-593,
      SRS-594, SRS-787, SRS-789). Complexity: O(K + L + E) plus optional file write. Side
      effects: at most one atomic configuration file write when defaults are missing.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param keys {Sequence[str]} Canonical keys owned by that storage scope.
    @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
    @return {dict[str, Any]} Validated effective configuration holding every key in `keys`.
    @throws {ConfigError} Raised when the file is unreadable, invalid JSON, schema-invalid,
      or cannot be written; no mutation occurs on validation failure.
    @satisfies SRS-387, SRS-530, SRS-531, SRS-593, SRS-594, SRS-595, SRS-596, SRS-787, SRS-789, SRS-799
    """
    exists = config_path.is_file()
    raw = read_raw_payload(config_path)
    effective = normalize_config(raw, keys)
    if exists and not _has_missing_defaults(raw, keys):
        return effective
    persisted = _build_complete_payload(
        raw, keys, preserve_unknown=preserve_unknown
    )
    write_config(config_path, persisted, keys, preserve_unknown=preserve_unknown)
    return effective


def load_effective_config(
    config_path: Path,
    keys: Sequence[str] = CONFIG_KEYS,
    *,
    persist_missing: bool = False,
    preserve_unknown: bool | None = None,
) -> dict[str, Any]:
    """!
    @brief Load and validate the effective configuration strictly in memory by default.
    @details Resolves absent keys and absent files strictly in memory without creating or
      rewriting `config_path` when `persist_missing` is False (default, SRS-771, SRS-798,
      SRS-799). Invalid JSON or non-object root payloads raise `ConfigError` without mutating
      disk (SRS-530, SRS-799). Only explicit callers passing `persist_missing=True` delegate
      to `sync_missing_defaults`. Complexity: O(K + L + E). Side effects: none by default;
      at most one atomic write when `persist_missing` is explicitly True.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param keys {Sequence[str]} Canonical keys owned by that storage scope.
    @param persist_missing {bool} When True, explicitly persist missing defaults back to
      `config_path` (default False for read-only resolution).
    @param preserve_unknown {Optional[bool]} Whether to keep non-canonical keys; defaults to
      True for `PROJECT_CONFIG_KEYS` and False otherwise.
    @return {dict[str, Any]} Effective configuration with defaults applied in memory.
    @throws {ConfigError} Raised when the file is unreadable, schema-invalid, or unwritable.
    @satisfies SRS-530, SRS-771, SRS-798, SRS-799
    """
    keep_unknown = (
        tuple(keys) == PROJECT_CONFIG_KEYS
        if preserve_unknown is None
        else preserve_unknown
    )
    if persist_missing:
        return sync_missing_defaults(config_path, keys, preserve_unknown=keep_unknown)
    return normalize_config(read_raw_payload(config_path), keys)


def load_merged_effective_config(
    global_path: Path,
    project_path: Path | None = None,
    *,
    sync_global: bool = False,
    sync_project: bool = False,
) -> dict[str, Any]:
    """!
    @brief Load the effective configuration merged over both storage scopes in memory.
    @details Resolution order: schema defaults of every canonical key, then global-scoped
      keys of `global_path`, then project-scoped keys of `project_path` when supplied;
      project-scoped keys keep in-memory defaults when `project_path` is None (SRS-771,
      SRS-773, SRS-775). Global-scoped keys are never read from `project_path` and
      project-scoped keys are never read from `global_path` (SRS-388, SRS-776). Missing
      hardcoded defaults are resolved strictly in memory by default without creating or
      rewriting either file (SRS-798, SRS-799). Complexity: O(K + L + E). Side effects:
      none by default.
    @param global_path {Path} Absolute user-global configuration file path.
    @param project_path {Optional[Path]} Absolute `<prj-base>/.usereq.conf` path, or None
      when no `--prj-base` was supplied.
    @param sync_global {bool} When True, explicitly persist missing global defaults into
      `global_path` (default False).
    @param sync_project {bool} When True and `project_path` is not None, explicitly persist
      missing project defaults into `project_path` (default False).
    @return {dict[str, Any]} Effective configuration holding every canonical key.
    @throws {ConfigError} Raised when either file is unreadable, schema-invalid, or unwritable.
    @satisfies SRS-388, SRS-771, SRS-773, SRS-775, SRS-776, SRS-798, SRS-799
    """
    config = default_config()
    config.update(
        load_effective_config(
            global_path,
            GLOBAL_CONFIG_KEYS,
            persist_missing=sync_global,
            preserve_unknown=False,
        )
    )
    if project_path is not None:
        config.update(
            load_effective_config(
                project_path,
                PROJECT_CONFIG_KEYS,
                persist_missing=sync_project,
                preserve_unknown=True,
            )
        )
    return config


def write_config(
    config_path: Path,
    config: dict[str, Any],
    keys: Sequence[str] = CONFIG_KEYS,
    *,
    preserve_unknown: bool = False,
) -> None:
    """!
    @brief Atomically persist the configuration payload of one storage scope.
    @details Creates missing parent directories, writes a same-directory temporary file
      formatted with two-space indentation and a trailing newline (`\n`, SRS-787), flushes
      and fsyncs it, preserves the existing file mode, atomically replaces the target, and
      fsyncs the parent directory (SRS-387, SRS-529, SRS-531). Canonical keys are filtered
      to `keys` so cross-scope canonical keys are never leaked (SRS-288, SRS-769); when
      `preserve_unknown` is True, non-canonical unknown keys outside `CONFIG_KEYS` are
      appended after canonical keys (SRS-789). Complexity: O(n) in serialized payload size.
      Side effects: filesystem directory creation and atomic file replacement.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param config {dict[str, Any]} Fully validated effective configuration.
    @param keys {Sequence[str]} Canonical keys owned by that storage scope.
    @param preserve_unknown {bool} When True, retain keys outside `CONFIG_KEYS` (SRS-789).
    @return {None} Function return value.
    @throws {ConfigError} Raised when the write fails; the original file is preserved.
    @satisfies SRS-288, SRS-387, SRS-529, SRS-531, SRS-769, SRS-787, SRS-789
    """
    ordered: dict[str, Any] = {key: config[key] for key in keys if key in config}
    if preserve_unknown:
        removed = find_removed_project_config_keys(config)
        if removed:
            raise ConfigError(
                format_removed_project_config_keys_error(removed, config_path)
            )
        for key, val in config.items():
            if key not in ordered and key not in CONFIG_KEYS:
                ordered[key] = val
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ConfigError(
            f"Error: cannot create configuration directory '{config_path.parent}': {exc}"
        ) from exc
    tmp_name: str | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            dir=str(config_path.parent), prefix=config_path.name + ".", suffix=".tmp"
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(ordered, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if config_path.is_file():
            os.chmod(tmp_name, stat.S_IMODE(config_path.stat().st_mode))
        os.replace(tmp_name, config_path)
        directory_fd = os.open(str(config_path.parent), os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except OSError as exc:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise ConfigError(
            f"Error: cannot write configuration file '{config_path}': {exc}"
        ) from exc


def ensure_config_file(
    config_path: Path, keys: Sequence[str] = CONFIG_KEYS
) -> None:
    """!
    @brief Bootstrap an absent configuration file from the schema defaults of `keys`.
    @details Missing parent directories are created and the file is initialized from the
      canonical schema defaults of `keys`; an existing file is never overwritten (SRS-529).
      Complexity: O(K + L + E) on creation, O(1) when already present. Side effects: creates
      file and parent directories when absent.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param keys {Sequence[str]} Canonical keys materialized by the bootstrap write.
    @return {None} Function return value.
    @throws {ConfigError} Raised when the path is a directory or the bootstrap write fails.
    @satisfies SRS-387, SRS-529, SRS-531, SRS-787
    """
    if config_path.is_dir():
        raise ConfigError(
            f"Error: configuration path '{config_path}' is a directory, not a file."
        )
    if config_path.exists():
        return
    write_config(config_path, default_config(keys), keys)


def write_project_config(config_path: Path, payload: Mapping[str, Any]) -> bool:
    """!
    @brief Persist the complete project-local configuration payload with all canonical defaults.
    @details Rejects removed directory keys (`docs-dir`, `tests-dir`, `src-dir`, SRS-788).
      Merges `payload` over any existing stored keys in `config_path`, materializes every
      missing canonical key in `PROJECT_CONFIG_KEYS` and every missing canonical language
      in `static-check` from packaged defaults (SRS-768, SRS-770, SRS-798), preserves
      pre-existing values and unknown third-party keys outside `CONFIG_KEYS` (SRS-288,
      SRS-789), and never omits default-equal values or deletes the file. Skips redundant
      disk rewrites when the existing file already holds the identical complete payload;
      otherwise persists atomically with trailing `\n` (SRS-531, SRS-787). `--prj-base` and
      `--git-base` are never persisted (SRS-394). Complexity: O(K + L + E). Side effects:
      at most one atomic file write.
    @param config_path {Path} Absolute `<prj-base>/.usereq.conf` path.
    @param payload {Mapping[str, Any]} Resulting project-scoped payload.
    @return {bool} True when the file was written; False when already identical on disk.
    @throws {ConfigError} Raised when removed keys are present, the existing file is
      unreadable, or the atomic write fails; the original file is preserved on write failure.
    @satisfies SRS-288, SRS-387, SRS-394, SRS-531, SRS-768, SRS-769, SRS-770, SRS-787, SRS-788, SRS-789, SRS-798
    """
    removed_in_payload = find_removed_project_config_keys(payload)
    if removed_in_payload:
        raise ConfigError(
            format_removed_project_config_keys_error(removed_in_payload, config_path)
        )
    existing_raw = read_raw_payload(config_path) if config_path.is_file() else {}
    merged_input: dict[str, Any] = dict(existing_raw)
    for key, val in payload.items():
        merged_input[key] = val
    final_payload = _build_complete_payload(
        merged_input,
        PROJECT_CONFIG_KEYS,
        preserve_unknown=True,
    )
    if config_path.is_file() and existing_raw == final_payload:
        return False
    write_config(
        config_path, final_payload, PROJECT_CONFIG_KEYS, preserve_unknown=True
    )
    return True


def scope_argument_suffix(path: str) -> str:
    """!
    @brief Resolve the mandatory `--prj-base` suffix of one published write example path.
    @param path {str} Canonical colon-separated configuration path.
    @return {str} ` --prj-base <path>` when the addressed top-level parameter is
      project-scoped; empty text otherwise.
    @details The second path token names the top-level parameter; its storage scope decides
      the suffix (SRS-772, SRS-779). Root-section paths carry no suffix because their scope
      depends on `--prj-base` presence (SRS-777). Complexity: O(K). No side effects.
    """
    tokens = path.split(":")
    if len(tokens) >= 2 and parameter_scope(tokens[1]) == SCOPE_PROJECT:
        return PROJECT_BASE_ARG
    return ""


def _parse_index(token: str, path: str) -> int:
    """!
    @brief Parse one non-negative decimal array index token.
    @param token {str} Raw path token.
    @param path {str} Canonical path used inside diagnostics.
    @return {int} Parsed zero-based index.
    @throws {ConfigError} Raised for negative, signed, or non-decimal tokens.
    """
    if not token.isdigit():
        raise ConfigError(
            f"Error: invalid array index '{token}' in path '{path}'; "
            "use a non-negative decimal index, 'append', '+', or 'insert:<Idx>'."
        )
    return int(token)


def _out_of_range(owner_path: str, index: int, length: int) -> ConfigError:
    """!
    @brief Build the out-of-range diagnostic for an array access.
    @param owner_path {str} Canonical path of the owning array parameter.
    @param index {int} Rejected index.
    @param length {int} Current array length.
    @return {ConfigError} English diagnostic describing the valid range and append option.
    """
    valid = "0" if length == 0 else f"0..{length - 1}"
    return ConfigError(
        f"Error: index {index} is out of range for '{owner_path}' (valid range: {valid}); "
        f"use '{owner_path}:append' or '{owner_path}:+' to add an item."
    )


def _child_of_section(spec: SchemaNode, token: str, path: str) -> SchemaNode:
    """!
    @brief Resolve one section/dictionary field token or raise an unknown/removed-token error.
    @param spec {SchemaNode} Section or dictionary node holding candidate fields.
    @param token {str} Exact canonical field token.
    @param path {str} Canonical path used inside diagnostics.
    @return {SchemaNode} Matching field node.
    @throws {ConfigError} Raised when the token is removed (`docs-dir`, `tests-dir`,
      `src-dir`) or not a canonical schema token.
    """
    if spec.kind == KIND_SECTION and token in REMOVED_PROJECT_CONFIG_KEYS:
        raise ConfigError(format_removed_project_config_key_path_error(token, path))
    child = find_field(spec, token)
    if child is None:
        raise ConfigError(
            f"Error: unknown configuration token '{token}' in path '{path}'."
        )
    return child


def resolve_target(config: dict[str, Any], path: str) -> Target:
    """!
    @brief Resolve a canonical colon-separated path against the configuration schema.
    @param config {dict[str, Any]} Effective configuration used as the resolution root.
    @param path {str} Canonical colon-separated configuration path.
    @return {Target} Resolved operation target.
    @throws {ConfigError} Raised for empty tokens, unknown tokens, invalid indices,
    out-of-range indices, and missing dynamic map keys.
    @details Paths are resolved token by token against the schema, never against displayed
    strings; `append`, `+`, and `insert:<Idx>` are recognized only inside array paths
    (SRS-520, SRS-533, SRS-534).
    """
    if not path:
        raise ConfigError("Error: a configuration path is required.")
    tokens = path.split(":")
    if any(token == "" for token in tokens):  # nosec B105
        raise ConfigError(
            f"Error: path '{path}' contains an empty token; map keys containing ':' "
            "are not addressable."
        )
    spec = CONFIG_SECTION
    value: Any = config
    container: Any = config
    key: Any = None
    if tokens[0] != CONFIG_SECTION.token:
        raise ConfigError(
            f"Error: unknown configuration section '{tokens[0]}' in path '{path}'; "
            f"canonical paths start with '{CONFIG_SECTION.token}'."
        )
    index = 1
    while index < len(tokens):
        token = tokens[index]
        is_last = index == len(tokens) - 1
        if spec.kind == KIND_SECTION:
            child = _child_of_section(spec, token, path)
            if not isinstance(value, dict) or token not in value:
                raise ConfigError(
                    f"Error: configuration node '{path}' is not available."
                )
            container, key = value, token
            value, spec = value[token], child
            index += 1
        elif spec.kind == KIND_ARRAY:
            if not isinstance(value, list):
                raise ConfigError(
                    f"Error: '{path}' does not resolve to a JSON array."
                )
            if token in ("append", "+"):
                if not is_last:
                    raise ConfigError(
                        f"Error: array operation '{token}' must terminate path '{path}'."
                    )
                assert spec.item is not None  # nosec B101
                return Target("append", spec.item, None, value, None)
            if token == "insert":  # nosec B105
                if index + 2 != len(tokens):
                    raise ConfigError(
                        f"Error: array operation 'insert' requires exactly one index "
                        f"at the end of path '{path}'."
                    )
                insert_at = _parse_index(tokens[index + 1], path)
                if insert_at > len(value):
                    raise ConfigError(
                        f"Error: insertion index {insert_at} is out of range for '{path}' "
                        f"(valid range: 0..{len(value)})."
                    )
                assert spec.item is not None  # nosec B101
                return Target("insert", spec.item, None, value, insert_at)
            item_index = _parse_index(token, path)
            if item_index >= len(value):
                owner_path = ":".join(tokens[:index])
                raise _out_of_range(owner_path, item_index, len(value))
            if is_last:
                assert spec.item is not None  # nosec B101
                return Target("array_item", spec.item, value[item_index], value, item_index)
            if spec.item is None or spec.item.kind != KIND_DICTIONARY:
                raise ConfigError(
                    f"Error: '{path}' has no configurable descendants."
                )
            container, key = value, item_index
            value, spec = value[item_index], spec.item
            index += 1
        elif spec.kind == KIND_MAP:
            if not isinstance(value, dict):
                raise ConfigError(
                    f"Error: '{path}' does not resolve to a JSON object."
                )
            assert spec.item is not None  # nosec B101
            if is_last:
                return Target(
                    "map_key",
                    spec.item,
                    value.get(token, MISSING),
                    value,
                    token,
                )
            if token not in value:
                raise ConfigError(
                    f"Error: configuration key '{token}' does not exist in '{path}'."
                )
            container, key = value, token
            value, spec = value[token], spec.item
            index += 1
        elif spec.kind == KIND_DICTIONARY:
            child = _child_of_section(spec, token, path)
            if not isinstance(value, dict):
                raise ConfigError(
                    f"Error: '{path}' does not resolve to a JSON object."
                )
            container, key = value, token
            if is_last:
                return Target(
                    "dict_field",
                    child,
                    value.get(token, MISSING),
                    value,
                    token,
                )
            if token not in value:
                raise ConfigError(
                    f"Error: configuration field '{token}' does not exist in '{path}'."
                )
            value, spec = value[token], child
            index += 1
        else:
            raise ConfigError(
                f"Error: configuration token '{token}' has no descendants in path '{path}'."
            )
    return Target("node", spec, value, container, key)


def parse_cli_value(
    spec: SchemaNode, text: str, path: str, reject_collections: bool = False
) -> Any:
    """!
    @brief Parse one CLI value into the schema type of the target node.
    @param spec {SchemaNode} Schema node governing the target value.
    @param text {str} Raw CLI value text.
    @param path {str} Canonical path used inside diagnostics.
    @param reject_collections {bool} True for single-item array writes; rejects JSON arrays
    and objects supplied where exactly one item is required.
    @return {Any} Parsed and validated typed value.
    @throws {ConfigError} Raised for malformed JSON, invalid types, or schema violations.
    @details Plain strings are taken verbatim; booleans, arrays, maps, dictionaries, and
    sections require JSON text so numbers and booleans stay typed (SRS-530, SRS-535).
    """
    if spec.kind == KIND_STRING:
        if reject_collections and text.strip().startswith(("[", "{")):
            try:
                collection = json.loads(text)
            except json.JSONDecodeError:
                collection = None
            if isinstance(collection, (list, dict)):
                raise ConfigError(
                    f"Error: '{path}' accepts exactly one item; supply one string "
                    "value instead of a JSON array or object."
                )
        candidate = text.strip() if spec.strip else text
        validate_node(spec, candidate, path)
        return candidate
    if spec.kind == KIND_BOOLEAN:
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConfigError(
                f"Error: value for '{path}' must be the JSON boolean true or false."
            ) from exc
        validate_node(spec, parsed, path)
        return parsed
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"Error: value for '{path}' is not valid JSON: "
            f"{exc.msg} at line {exc.lineno} column {exc.colno}."
        ) from exc
    validate_node(spec, parsed, path)
    return parsed


def get_value(config: dict[str, Any], path: str) -> Any:
    """!
    @brief Read the effective value addressed by one canonical path.
    @param config {dict[str, Any]} Effective configuration.
    @param path {str} Canonical colon-separated configuration path.
    @return {Any} JSON-serializable value addressed by the path.
    @throws {ConfigError} Raised for invalid paths, absent values, and write-only operations.
    """
    target = resolve_target(config, path)
    if target.op in ("node", "array_item"):
        return target.value
    if target.op in ("dict_field", "map_key"):
        if target.value is MISSING:
            if target.op == "dict_field" and target.spec.has_default:
                return copy.deepcopy(target.spec.default)
            raise ConfigError(f"Error: '{path}' has no stored value.")
        return target.value
    raise ConfigError(
        f"Error: '{path}' is a write-only array operation and cannot be read."
    )


def apply_set(config: dict[str, Any], path: str, text: str) -> dict[str, Any]:
    """!
    @brief Apply one `--set` operation to a copy of the effective configuration.
    @param config {dict[str, Any]} Effective configuration.
    @param path {str} Canonical colon-separated configuration path.
    @param text {str} Raw CLI value text.
    @return {dict[str, Any]} New validated configuration payload.
    @throws {ConfigError} Raised before mutation when the path or value is invalid.
    @details Supports primitives, whole branches, whole arrays/maps, single array items,
    append and insert operations, dictionary fields, and dynamic map keys
    (SRS-530, SRS-533, SRS-534, SRS-535).
    """
    working = copy.deepcopy(config)
    target = resolve_target(working, path)
    if target.op == "node" and target.key is None:
        try:
            parsed_root = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConfigError(
                f"Error: value for '{path}' is not valid JSON: "
                f"{exc.msg} at line {exc.lineno} column {exc.colno}."
            ) from exc
        if not isinstance(parsed_root, dict):
            raise ConfigError(f"Error: '{path}' must be replaced by a JSON object.")
        removed = find_removed_project_config_keys(parsed_root)
        if removed:
            raise ConfigError(format_removed_project_config_keys_error(removed))
        working = normalize_config(parsed_root)
    else:
        parsed = parse_cli_value(
            target.spec,
            text,
            path,
            reject_collections=target.op in ("append", "insert", "array_item"),
        )
        if target.op == "append":
            target.container.append(parsed)
        elif target.op == "insert":
            target.container.insert(target.key, parsed)
        else:
            target.container[target.key] = parsed
    validate_node(CONFIG_SECTION, working, CONFIG_SECTION.token)
    return _normalize_effective_values(working)


def apply_unset(config: dict[str, Any], path: str) -> dict[str, Any]:
    """!
    @brief Apply one `--unset` operation to a copy of the effective configuration.
    @param config {dict[str, Any]} Effective configuration.
    @param path {str} Canonical colon-separated configuration path.
    @return {dict[str, Any]} New validated configuration payload.
    @throws {ConfigError} Raised for write-only operations, absent keys, and required fields.
    @details Restores declared schema defaults, deletes optional fields and map keys (restoring
      packaged per-language defaults for `static-check` language keys), and removes array
      elements while keeping indices contiguous (SRS-530, SRS-533, SRS-536, SRS-770).
    """
    working = copy.deepcopy(config)
    target = resolve_target(working, path)
    if target.op in ("append", "insert"):
        raise ConfigError(
            f"Error: '{path}' is a write-only array operation and cannot be unset."
        )
    if target.op == "array_item":
        del target.container[target.key]
    elif target.op == "map_key":
        if target.key not in target.container:
            raise ConfigError(
                f"Error: configuration key '{target.key}' does not exist in '{path}'."
            )
        del target.container[target.key]
    else:
        if target.key is None:
            working = default_config()
        elif target.spec.has_default:
            target.container[target.key] = copy.deepcopy(target.spec.default)
        elif target.spec.kind == KIND_SECTION:
            target.container[target.key] = default_config()
        elif target.spec.optional:
            if target.key not in target.container:
                raise ConfigError(f"Error: '{path}' has no stored value.")
            del target.container[target.key]
        else:
            raise ConfigError(
                f"Error: '{path}' is required by the schema and has no default; "
                "it cannot be reset."
            )
    validate_node(CONFIG_SECTION, working, CONFIG_SECTION.token)
    return _normalize_effective_values(working)


def _display_width(text: str) -> int:
    """!
    @brief Measure the terminal display width of one table cell.
    @param text {str} Sanitized cell text.
    @return {int} Display column count honoring wide and combining characters.
    """
    width = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def _sanitize_cell(text: str) -> str:
    """!
    @brief Escape control characters so one cell stays on one physical line.
    @param text {str} Raw cell payload.
    @return {str} Printable single-line cell text.
    """
    out: list[str] = []
    for char in text:
        if char == "\n":
            out.append("\\n")
        elif char == "\r":
            out.append("\\r")
        elif char == "\t":
            out.append("\\t")
        elif ord(char) < 0x20 or ord(char) == 0x7F:
            out.append(f"\\x{ord(char):02x}")
        else:
            out.append(char)
    return "".join(out)


def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    """!
    @brief Render one rectangular Unicode box-drawing table.
    @param headers {Sequence[str]} Column header labels.
    @param rows {Sequence[Sequence[str]]} Cell values matching the header count.
    @return {list[str]} Physical table lines without structural tree prefixes.
    @details Column widths derive from the maximum display width of the header and every
    formatted cell; all borders share the same column boundaries (SRS-539). Borders use
    the rounded-corner and double-line header separator style (SRS-636, SRS-637).
    """
    safe_headers = [_sanitize_cell(header) for header in headers]
    safe_rows = [[_sanitize_cell(cell) for cell in row] for row in rows]
    widths = []
    for position, header in enumerate(safe_headers):
        widths.append(
            max([_display_width(header)] + [
                _display_width(row[position]) for row in safe_rows
            ])
        )

    def line(cells: Sequence[str]) -> str:
        """! @brief Build one padded table content line. """
        padded = [
            " " + cell + " " * (widths[position] - _display_width(cell) + 1)
            for position, cell in enumerate(cells)
        ]
        return "│" + "│".join(padded) + "│"

    lines = [top_border(widths), line(safe_headers), header_separator(widths)]
    lines.extend(line(row) for row in safe_rows)
    lines.append(bottom_border(widths))
    return lines


def render_tree(root: RenderNode) -> list[str]:
    """!
    @brief Render one configuration tree with the mandatory prefix algorithm.
    @param root {RenderNode} Display root of the requested tree.
    @return {list[str]} Complete physical output lines.
    @details The display root has no structural marker and attached root details use a
    four-space indent; every real child is emitted by `_emit_node` (SRS-524, SRS-525).
    """
    lines = [root.heading]
    for detail in root.details:
        lines.extend(INDENT + detail_line for detail_line in detail)
    for position, child in enumerate(root.children):
        _emit_node(child, [], position == len(root.children) - 1, lines)
    return lines


def _emit_node(
    node: RenderNode,
    ancestor_has_next: list[bool],
    is_last: bool,
    lines: list[str],
) -> None:
    """!
    @brief Emit one real configuration node and its attached details recursively.
    @param node {RenderNode} Node to emit.
    @param ancestor_has_next {list[bool]} Per-ancestor later-sibling flags.
    @param is_last {bool} True when the node is the final sibling at its depth.
    @param lines {list[str]} Accumulated output lines.
    @return {None} Function return value.
    @details Heading prefix and detail prefix derive only from real sibling topology;
    details never receive a structural marker or additional depth (SRS-524, SRS-525).
    """
    prefix = "".join(
        CONTINUE if has_next else INDENT for has_next in ancestor_has_next
    )
    lines.append(prefix + (LAST if is_last else BRANCH) + node.heading)
    detail_prefix = prefix + (INDENT if is_last else CONTINUE)
    for detail in node.details:
        lines.extend(detail_prefix + detail_line for detail_line in detail)
    for position, child in enumerate(node.children):
        _emit_node(
            child,
            ancestor_has_next + [not is_last],
            position == len(node.children) - 1,
            lines,
        )


def render_text(root: RenderNode) -> str:
    """!
    @brief Render one configuration tree as newline-terminated text.
    @param root {RenderNode} Display root of the requested tree.
    @return {str} Complete output text without a trailing newline.
    """
    return "\n".join(render_tree(root))


def _json_value(value: Any) -> str:
    """!
    @brief Encode one value as JSON text for display.
    @param value {Any} JSON-serializable value.
    @return {str} JSON-encoded text with non-ASCII characters preserved.
    """
    return json.dumps(value, ensure_ascii=False)


def _shell(value: str) -> str:
    """!
    @brief Shell-quote one literal value for a copyable command example.
    @param value {str} Literal value.
    @return {str} POSIX shell-quoted value.
    """
    return shlex.quote(value)


def _example_item(node: SchemaNode) -> str:
    """!
    @brief Choose a schema-valid example value for one collection item.
    @param node {SchemaNode} Item schema node.
    @return {str} Example value text.
    """
    if node.kind == KIND_DICTIONARY:
        field_tokens = {child.token for child in node.fields}
        if field_tokens == {"pattern", "regex"}:
            return r'{"pattern": "VERSION", "regex": "(\\d+\\.\\d+\\.\\d+)"}'
        return '{"module": "Command", "cmd": "ruff"}'
    if node.enum:
        return node.enum[0]
    return "src"


def _example_key(map_node: SchemaNode) -> str:
    """!
    @brief Choose a schema-valid example key for one dynamic map.
    @param map_node {SchemaNode} Map schema node.
    @return {str} Example key text.
    """
    if map_node.key_enum:
        return map_node.key_enum[0]
    return "ExampleKey"


_STRING_EXAMPLES: dict[str, str] = {
    "master": "main",
    "develop": "devel",
    "work": "topic",
    "build_script": "scripts/build.sh",
    "pre_release_check": "scripts/pre-release-check.sh",
}
"""! @brief Schema-valid alternative example values for string parameters (SRS-541, SRS-838)."""


def _print_marker(spec: SchemaNode, value: Any) -> str:
    """!
    @brief Build the default/custom status marker of one primitive parameter.
    @param spec {SchemaNode} Parameter schema node.
    @param value {Any} Current typed value.
    @return {str} Empty text for nodes without defaults, otherwise the status marker.
    """
    if not spec.has_default:
        return ""
    if value == spec.default:
        return " (default)"
    return " (custom | default: " + _json_value(spec.default) + ")"


def _collection_summary(spec: SchemaNode, value: Any, path: str) -> str:
    """!
    @brief Build the `--print` value summary of one collection parameter.
    @param spec {SchemaNode} Collection schema node.
    @param value {Any} Current collection value.
    @param path {str} Canonical parameter path.
    @return {str} Collection summary text.
    @details Empty collections emit a complete-path action hint instead of an empty table
    (SRS-537, SRS-539).
    """
    if spec.kind == KIND_ARRAY:
        assert spec.item is not None  # nosec B101
        if not value:
            example = _example_item(spec.item)
            return (
                f"(empty list | add: --set {path}:+ {_shell(example)}"
                f"{scope_argument_suffix(path)})"
            )
        if spec.item.kind == KIND_DICTIONARY:
            return (
                f"({len(value)} rows | cell target: {path}:<Idx>:<Field> | "
                f"add: {path}:+)"
            )
        return f"({len(value)} items | row target: {path}:<Idx> | add: {path}:+)"
    if spec.kind == KIND_MAP:
        if not value:
            example_key = _example_key(spec)
            assert spec.item is not None  # nosec B101
            return (
                f"(empty map | set key: --set {path}:{example_key} "
                f"{_shell(_example_map_value(spec.item))}{scope_argument_suffix(path)})"
            )
        return f"({len(value)} entries | key target: {path}:<Key>)"
    return _json_value(value)


def _example_map_value(item: SchemaNode) -> str:
    """!
    @brief Build one schema-valid example JSON text for a map value.
    @param item {SchemaNode} Map value schema node.
    @return {str} JSON text accepted by the map value schema.
    """
    if item.kind == KIND_ARRAY and item.item is not None:
        if item.item.kind == KIND_DICTIONARY:
            return '[{"module": "Command", "cmd": "ruff"}]'
        return '["' + _example_item(item.item) + '"]'
    if item.kind == KIND_STRING:
        return '"example"'
    return "{}"


def _value_cell(spec: SchemaNode, value: Any) -> str:
    """!
    @brief Render one table cell value for a configuration value.
    @param spec {SchemaNode} Schema node of the value.
    @param value {Any} JSON-serializable value.
    @return {str} Single-line cell text.
    """
    if spec.kind == KIND_ARRAY:
        label = "rows" if spec.item is not None and spec.item.kind == KIND_DICTIONARY else "items"
        return f"{len(value)} {label}"
    if spec.kind == KIND_MAP:
        return f"{len(value)} entries"
    return _json_value(value)


def _print_parameter_details(
    spec: SchemaNode, value: Any, path: str
) -> list[list[str]]:
    """!
    @brief Build the attached `--print` details of one parameter node.
    @param spec {SchemaNode} Parameter schema node.
    @param value {Any} Current typed value.
    @param path {str} Canonical parameter path.
    @return {list[list[str]]} Attached detail blocks rendered with the owner prefix.
    @details Non-empty collections attach measured rectangular tables; scalars attach no
    details (SRS-537, SRS-539).
    """
    details: list[list[str]] = []
    if spec.kind == KIND_ARRAY and value:
        assert spec.item is not None  # nosec B101
        if spec.item.kind == KIND_DICTIONARY:
            headers = ["Idx"] + [child.token for child in spec.item.fields]
            rows = [
                [str(position)] + [
                    "" if child.token not in entry else _json_value(entry[child.token])
                    for child in spec.item.fields
                ]
                for position, entry in enumerate(value)
            ]
        else:
            headers = ["Idx", "Value"]
            rows = [
                [str(position), _json_value(item)]
                for position, item in enumerate(value)
            ]
        details.append(format_table(headers, rows))
    elif spec.kind == KIND_MAP and value:
        assert spec.item is not None  # nosec B101
        details.append(
            format_table(
                ["Key", "Value"],
                [
                    [key, _value_cell(spec.item, item)]
                    for key, item in value.items()
                ],
            )
        )
    return details


def _dictionary_fields(spec: SchemaNode) -> tuple[SchemaNode, ...]:
    """!
    @brief Resolve the fixed field set documented by an `Item Schema` table.
    @param spec {SchemaNode} Array or dictionary schema node.
    @return {tuple[SchemaNode, ...]} Fixed fields, or an empty tuple for primitives.
    """
    if spec.kind == KIND_DICTIONARY:
        return spec.fields
    if spec.kind == KIND_ARRAY and spec.item is not None:
        return spec.item.fields
    return ()


def _item_schema_table(fields: Sequence[SchemaNode]) -> list[str]:
    """!
    @brief Render the `Item Schema` table of one fixed-field dictionary.
    @param fields {Sequence[SchemaNode]} Fixed field schema nodes.
    @return {list[str]} Table lines.
    """
    headers = ["Field", "Type & Constraints", "Default / Req", "Description & Example"]
    rows = []
    for child in fields:
        type_text = child.type_label
        if child.constraints:
            type_text += ": " + child.constraints
        if child.has_default:
            requirement = _json_value(child.default)
        elif child.optional:
            requirement = "optional"
        else:
            requirement = "REQUIRED"
        rows.append(
            [
                child.token,
                type_text,
                requirement,
                child.description
                + (" (example: " + child.example + ")" if child.example else ""),
            ]
        )
    return format_table(headers, rows)


def _array_examples(spec: SchemaNode, path: str) -> list[list[str]]:
    """!
    @brief Build the attached `--info` command examples of one array parameter.
    @param spec {SchemaNode} Array schema node.
    @param path {str} Canonical array path.
    @return {list[list[str]]} Detail blocks with complete copyable commands.
    @details Single-item operations receive exactly one JSON item; the whole-array
    overwrite receives a JSON array (SRS-535, SRS-541). Every command addressing a
    project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
    """
    assert spec.item is not None  # nosec B101
    suffix = scope_argument_suffix(path)
    if spec.item.kind == KIND_DICTIONARY:
        item_text = _example_item(spec.item)
        first_field = spec.item.fields[0]
        cell_path = path + ":0:" + first_field.token
        cell_value = (
            first_field.enum[0]
            if first_field.enum
            else (first_field.example or "value")
        )
        lines = [
            f"Add new row : --set {path}:+ {_shell(item_text)}{suffix}",
            f"Insert row : --set {path}:insert:0 {_shell(item_text)}{suffix}",
            f"Replace row : --set {path}:0 {_shell(item_text)}{suffix}",
            f"Update cell : --set {cell_path} {_shell(cell_value)}{suffix}",  # nosec B608
            f"Delete row : --unset {path}:0{suffix}",
            f"Full overwrite : --set {path} {_shell('[' + item_text + ']')}{suffix}",
        ]
    else:
        example = _shell(_example_item(spec.item))
        array_text = "[" + _json_value(_example_item(spec.item)) + "]"
        lines = [
            f"Add item : --set {path}:+ {example}{suffix}",
            f"Insert item : --set {path}:insert:0 {example}{suffix}",
            f"Replace item : --set {path}:0 {example}{suffix}",
            f"Delete item : --unset {path}:0{suffix}",
            f"Full overwrite : --set {path} {_shell(array_text)}{suffix}",
        ]
    lines.append(f"Reset array : --unset {path}{suffix}")
    return [lines]


def _info_parameter_details(spec: SchemaNode, path: str) -> list[list[str]]:
    """!
    @brief Build the attached `--info` details of one parameter node.
    @param spec {SchemaNode} Parameter schema node.
    @param path {str} Canonical parameter path.
    @return {list[list[str]]} Attached detail blocks with defaults, commands, and tables.
    @details Required dictionary fields without defaults never advertise a reset command
    (SRS-536, SRS-538, SRS-541). Every published `--set` or `--unset` command addressing a
    project-scoped parameter carries the mandatory `--prj-base <path>` suffix (SRS-779).
    """
    details: list[list[str]] = []
    suffix = scope_argument_suffix(path)
    if spec.kind == KIND_SECTION:
        return [[f"Reset block : --unset {path}"]]
    if spec.has_default:
        details.append(
            [
                (
                    f"Default : {_json_value(spec.default)} "
                    f"(restored via: --unset {path}{suffix})"
                )
            ]
        )
    if spec.kind in (KIND_STRING, KIND_BOOLEAN):
        if spec.kind == KIND_BOOLEAN:
            example = "false" if spec.default is True else "true"
        else:
            example = _STRING_EXAMPLES.get(spec.token, "value")
        details.append([f"Set cmd : --set {path} {_shell(example)}{suffix}"])
        details.append([f"Reset cmd : --unset {path}{suffix}"])
        return details
    if spec.kind == KIND_ARRAY:
        assert spec.item is not None  # nosec B101
        if spec.item.kind == KIND_DICTIONARY and spec.item.fields:
            details.append(["Item Schema:"] + _item_schema_table(spec.item.fields))
        enum = spec.item.enum
        if enum is not None:
            default_items = spec.default if spec.has_default else []
            rows = [
                [
                    value,
                    "yes" if value in default_items else "no",
                    (spec.item.enum_meanings or {}).get(value, ""),
                    f"--set {path}:+ {_shell(value)}{suffix}",
                ]
                for value in enum
            ]
            details.append(
                ["Allowed Values:"]
                + format_table(
                    ["Value", "Default", "Meaning", "Set cmd"], rows
                )
            )
        details.extend(_array_examples(spec, path))
        return details
    if spec.kind == KIND_MAP:
        details.append(
            [
                "Key type : "
                + (", ".join(spec.key_enum) if spec.key_enum else "free-form string")
            ]
        )
        assert spec.item is not None  # nosec B101
        fields = _dictionary_fields(spec.item)
        if fields:
            details.append(["Item Schema:"] + _item_schema_table(fields))
        example_key = _example_key(spec)
        example_value = _example_map_value(spec.item)
        map_example = (
            '{"' + example_key + '": ' + example_value + "}"
        )
        details.append(
            [
                f"Set key : --set {path}:{example_key} {_shell(example_value)}{suffix}",
                f"Remove key : --unset {path}:{example_key}{suffix}",
                f"Full overwrite : --set {path} {_shell(map_example)}{suffix}",
                f"Reset cmd : --unset {path}{suffix}",
            ]
        )
        if spec.item.kind == KIND_ARRAY:
            details.extend(_array_examples(spec.item, f"{path}:{example_key}"))
        return details
    details.append([f"Reset cmd : --unset {path}{suffix}"])
    return details


def _print_parameter_heading(spec: SchemaNode, value: Any, token: str, path: str) -> str:
    """!
    @brief Build the `--print` heading of one parameter node.
    @param spec {SchemaNode} Parameter schema node.
    @param value {Any} Current typed value.
    @param token {str} Exact canonical node token.
    @param path {str} Canonical node path.
    @return {str} Heading text without structural prefix.
    """
    if spec.kind in (KIND_ARRAY, KIND_MAP):
        rendered = _collection_summary(spec, value, path)
        return f"{token} = {rendered}"
    if spec.kind == KIND_DICTIONARY:
        return f"{token} = {_json_value(value)}"
    return f"{token} = {_json_value(value)}{_print_marker(spec, value)}"


def _info_parameter_heading(spec: SchemaNode, token: str) -> str:
    """!
    @brief Build the `--info` heading of one parameter node.
    @param spec {SchemaNode} Parameter schema node.
    @param token {str} Exact canonical node token.
    @return {str} `Token - [Type: constraints] Description` heading text.
    """
    type_text = spec.type_label
    if spec.constraints:
        type_text += ": " + spec.constraints
    return f"{token} - [{type_text}] {spec.description}"


def _build_node(
    spec: SchemaNode,
    value: Any,
    token: str,
    path: str,
    info: bool,
) -> RenderNode:
    """!
    @brief Build one real configuration node for the requested display mode.
    @param spec {SchemaNode} Schema node of the configuration value.
    @param value {Any} Current effective value.
    @param token {str} Exact canonical node token.
    @param path {str} Canonical node path.
    @param info {bool} True for `--info`; False for `--print`.
    @return {RenderNode} Renderable node with attached details and real children.
    @details Only sections expose real child nodes; metadata and tables stay attached
    details (SRS-522, SRS-525, SRS-540).
    """
    if spec.kind == KIND_SECTION:
        heading = _section_heading(path, info)
        details = _info_parameter_details(spec, path) if info else []
    elif info:
        heading = _info_parameter_heading(spec, token)
        details = _info_parameter_details(spec, path)
    else:
        heading = _print_parameter_heading(spec, value, token, path)
        details = _print_parameter_details(spec, value, path)
    children: list[RenderNode] = []
    if spec.kind == KIND_SECTION and isinstance(value, dict):
        for child in spec.children:
            child_value = value.get(child.token)
            if child_value is None and child.has_default:
                child_value = copy.deepcopy(child.default)
            children.append(
                _build_node(
                    child,
                    child_value,
                    child.token,
                    f"{path}:{child.token}",
                    info,
                )
            )
    return RenderNode(
        token=token,
        canonical_path=path,
        kind=spec.kind,
        heading=heading,
        details=details,
        children=children,
    )


def _section_heading(path: str, info: bool) -> str:
    """!
    @brief Build the section heading carrying the canonical path badge.
    @param path {str} Canonical section path.
    @param info {bool} True for `--info`; False for `--print`.
    @return {str} `Token - [Path: <full canonical path>]` heading text.
    """
    heading = f"{CONFIG_SECTION.token} - [Path: {path}]"
    if info:
        heading += " " + CONFIG_SECTION.description
    return heading


def build_full_tree(config: dict[str, Any], info: bool) -> RenderNode:
    """!
    @brief Build the complete configuration tree for `--print` or `--info`.
    @param config {dict[str, Any]} Effective configuration.
    @param info {bool} True for `--info`; False for `--print`.
    @return {RenderNode} Virtual display root holding the `Configuration` section.
    """
    mode_text = "Configuration schema" if info else "Current configuration"
    section = _build_node(
        CONFIG_SECTION, config, CONFIG_SECTION.token, CONFIG_SECTION.token, info
    )
    return RenderNode(
        token=ROOT_LABEL,
        canonical_path="",
        kind=KIND_SECTION,
        heading=f"{ROOT_LABEL} - {mode_text}",
        details=[],
        children=[section],
    )


def build_subtree(config: dict[str, Any], path: str, info: bool) -> RenderNode:
    """!
    @brief Build the requested subtree or parameter display.
    @param config {dict[str, Any]} Effective configuration.
    @param path {str} Canonical colon-separated configuration path.
    @param info {bool} True for `--info`; False for `--print`.
    @return {RenderNode} Requested node as the unconnected display root.
    @throws {ConfigError} Raised for unknown paths and non-displayable collection elements.
    @details No ancestors are invented; the requested node becomes the display root with
    four-space-indented details and normally rendered real children (SRS-526).
    """
    target = resolve_target(config, path)
    token = path.split(":")[-1]
    if target.op == "node":
        return _build_node(target.spec, target.value, token, path, info)
    if target.op == "map_key":
        if target.value is MISSING:
            raise ConfigError(f"Error: '{path}' has no stored value.")
        return _build_node(target.spec, target.value, token, path, info)
    raise ConfigError(
        f"Error: '{path}' is a collection element; use --get for element values."
    )


def persist_config(
    config_path: Path,
    config: dict[str, Any],
    keys: Sequence[str],
) -> None:
    """!
    @brief Persist one mutated effective configuration into its storage scope.
    @details Global scope writes the scope-filtered payload with materialized defaults
      (SRS-529, SRS-531); project scope writes through `write_project_config` persisting all
      canonical project keys and all 20 static-check languages plus preserved unknown keys
      (SRS-768, SRS-770, SRS-789, SRS-798). Complexity: O(K + L + E). Side effects: one
      atomic configuration file write.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param config {dict[str, Any]} Validated configuration produced by `apply_set` or `apply_unset`.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @return {None} Function return value.
    @throws {ConfigError} Raised when the atomic write fails; the original file is preserved.
    @satisfies SRS-529, SRS-531, SRS-768, SRS-770, SRS-789, SRS-798
    """
    if tuple(keys) == PROJECT_CONFIG_KEYS:
        write_project_config(config_path, config)
    else:
        write_config(config_path, config, keys)


def handle_get(
    config_path: Path,
    path: str,
    *,
    config: dict[str, Any] | None = None,
    keys: Sequence[str] = CONFIG_KEYS,
    persist_missing: bool = False,
) -> str:
    """!
    @brief Execute one `--get` read and return JSON text without mutating disk.
    @details Uses `config` when preloaded by the scope-merging CLI dispatcher; otherwise loads
      `config_path` through `load_effective_config` strictly in memory by default (SRS-527,
      SRS-775, SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: none by default.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param path {str} Canonical configuration path.
    @param config {Optional[dict[str, Any]]} Preloaded effective configuration, e.g. the
      SRS-775 merge of both scopes; None loads `config_path`.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @param persist_missing {bool} When True, persist missing defaults when `config` is None
      (default False).
    @return {str} JSON-encoded value text.
    @throws {ConfigError} Raised for invalid paths or schema-invalid stored values.
    @satisfies SRS-527, SRS-775, SRS-798, SRS-799
    """
    if config is None:
        config = load_effective_config(
            config_path, keys, persist_missing=persist_missing
        )
    return _json_value(get_value(config, path))


def handle_set(
    config_path: Path,
    path: str,
    text: str,
    *,
    keys: Sequence[str] = CONFIG_KEYS,
) -> None:
    """!
    @brief Execute one `--set` write with validate-before-write atomicity.
    @details Loads the current effective configuration without disk mutation (`persist_missing=False`),
      validates the full resulting configuration via `apply_set` so rejected writes never
      mutate the stored file (SRS-530), and atomically persists the complete scope payload
      including all missing canonical defaults through `persist_config` (SRS-531, SRS-768,
      SRS-770, SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param path {str} Canonical configuration path.
    @param text {str} Raw CLI value text.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @return {None} Function return value.
    @throws {ConfigError} Raised before mutation when the operation is invalid.
    @satisfies SRS-530, SRS-531, SRS-768, SRS-770, SRS-776, SRS-798
    """
    current = load_effective_config(config_path, keys, persist_missing=False)
    updated = apply_set(current, path, text)
    persist_config(config_path, updated, keys)


def handle_unset(
    config_path: Path,
    path: str,
    *,
    keys: Sequence[str] = CONFIG_KEYS,
) -> None:
    """!
    @brief Execute one `--unset` write with validate-before-write atomicity.
    @details Loads the current effective configuration without disk mutation (`persist_missing=False`),
      validates the reset/removal via `apply_unset` so rejected operations never mutate the
      stored file (SRS-530, SRS-536), and atomically persists the complete scope payload
      including restored schema defaults through `persist_config` (SRS-531, SRS-768, SRS-770,
      SRS-798). Complexity: O(K + L + E). Side effects: one atomic write on success.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param path {str} Canonical configuration path.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @return {None} Function return value.
    @throws {ConfigError} Raised before mutation when the operation is invalid.
    @satisfies SRS-530, SRS-531, SRS-536, SRS-768, SRS-770, SRS-776, SRS-798
    """
    current = load_effective_config(config_path, keys, persist_missing=False)
    updated = apply_unset(current, path)
    persist_config(config_path, updated, keys)


def handle_write_config(config_path: Path) -> None:
    """!
    @brief Persist schema defaults for global-scoped parameters missing from the stored payload.
    @details Delegates to `sync_missing_defaults(config_path, GLOBAL_CONFIG_KEYS)` which
      bootstraps an absent user-global configuration file from global-scoped schema defaults
      (SRS-529), validates the complete resulting global-scoped configuration before any
      write (SRS-530), writes the merged payload through the SRS-531 atomic writer only when
      at least one global-scoped canonical top-level parameter is missing from the stored
      payload, and never alters the stored value of any parameter already present (SRS-593,
      SRS-594, SRS-595, SRS-596, SRS-597). Addresses only `~/.config/cli-usereq/config.json`
      and ignores `--prj-base`; project-scoped keys are never written (SRS-778).
      Complexity: O(K) over K global-scoped top-level keys. Side effects: at most one atomic
      configuration write; no write occurs when every global-scoped key is already present.
    @param config_path {Path} Absolute user-global configuration file path.
    @return {None} Function return value.
    @throws {ConfigError} Raised when the file is unreadable, a stored canonical value
      violates the schema, or the atomic write fails; the stored file is preserved.
    @satisfies SRS-529, SRS-530, SRS-531, SRS-593, SRS-594, SRS-595, SRS-596, SRS-597, SRS-778
    """
    sync_missing_defaults(config_path, GLOBAL_CONFIG_KEYS, preserve_unknown=False)


def handle_print_raw(config_path: Path) -> bytes:
    """!
    @brief Return the unmodified on-disk user-global configuration file bytes strictly read-only.
    @param config_path {Path} Absolute user-global configuration file path.
    @return {bytes} Raw file bytes as stored, or serialized global defaults in memory if absent.
    @throws {ConfigError} Raised when the path is a directory or cannot be read.
    @details Never reformats, prepends a heading, or appends explanatory text (SRS-528);
      never creates or mutates `~/.config/cli-usereq/config.json` (SRS-529, SRS-798);
      addresses only `~/.config/cli-usereq/config.json` and ignores `--prj-base` (SRS-778).
      Complexity: O(N) in file size. Side effects: none (read-only).
    @satisfies SRS-528, SRS-529, SRS-778, SRS-798
    """
    if config_path.is_dir():
        raise ConfigError(
            f"Error: configuration path '{config_path}' is a directory, not a file."
        )
    if not config_path.exists():
        return (
            json.dumps(
                default_config(GLOBAL_CONFIG_KEYS), indent=2, ensure_ascii=False
            )
            + "\n"
        ).encode("utf-8")
    try:
        return config_path.read_bytes()
    except OSError as exc:
        raise ConfigError(
            f"Error: cannot read configuration file '{config_path}': {exc}"
        ) from exc


def handle_display(
    config_path: Path,
    path: str | None,
    info: bool,
    *,
    config: dict[str, Any] | None = None,
    keys: Sequence[str] = CONFIG_KEYS,
    persist_missing: bool = False,
) -> str:
    """!
    @brief Execute one `--print` or `--info` display request strictly read-only by default.
    @details Uses `config` when preloaded by the scope-merging CLI dispatcher; otherwise loads
      `config_path` through `load_effective_config` strictly in memory by default (SRS-526,
      SRS-775, SRS-798, SRS-799). Complexity: O(K + L + E). Side effects: none by default.
    @param config_path {Path} Absolute configuration file path of the addressed storage scope.
    @param path {Optional[str]} Requested canonical path; None renders the full tree.
    @param info {bool} True for `--info`; False for `--print`.
    @param config {Optional[dict[str, Any]]} Preloaded effective configuration, e.g. the
      SRS-775 merge of both scopes; None loads `config_path`.
    @param keys {Sequence[str]} Canonical keys owned by the addressed storage scope.
    @param persist_missing {bool} When True, persist missing defaults when `config` is None
      (default False).
    @return {str} Rendered tree text without a trailing newline.
    @throws {ConfigError} Raised for invalid paths or schema-invalid stored values.
    @satisfies SRS-526, SRS-775, SRS-798, SRS-799
    """
    if config is None:
        config = load_effective_config(
            config_path, keys, persist_missing=persist_missing
        )
    if path is None:
        return render_text(build_full_tree(config, info))
    return render_text(build_subtree(config, path, info))
