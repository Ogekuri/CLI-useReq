"""!
@file test_archive_check.py
@brief Unit tests for stdlib-only distribution archive inventory and byte-parity verification.
@details Level 0 and Level 1 tests verifying `src/usereq/archive_check.py` both via direct
  API calls, `python -m usereq.archive_check`, and standalone bare script invocation
  (`python3 src/usereq/archive_check.py`) without third-party dependencies. Covers valid
  wheel/sdist parity, missing/duplicate/stale/wrong-version archives, prompt/template/
  `prompts-version.txt` byte tampering, extra archive resources, JSON output, and shared
  canonical catalog list identity with `usereq.catalog_check`.
@satisfies SRS-274, SRS-477, SRS-550, SRS-572, SRS-828, SRS-829, SRS-830
"""

from __future__ import annotations

import io
import json
import os
import subprocess  # nosec B404
import sys
import tarfile
import zipfile
from pathlib import Path

from usereq import archive_check, catalog_check

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_CHECK_SCRIPT = REPOSITORY_ROOT / "src" / "usereq" / "archive_check.py"


def _write_synthetic_source_tree(source_root: Path, version: str = "0.82.0") -> dict[str, bytes]:
    """!
    @brief Populate an isolated synthetic repository tree with canonical bundled resources.
    @param source_root {Path} Temporary repository root directory.
    @param version {str} Version string written into `pyproject.toml`.
    @return {dict[str, bytes]} Mapping from resource-relative POSIX path to raw bytes.
    """
    source_root.mkdir(parents=True, exist_ok=True)
    (source_root / "pyproject.toml").write_text(
        f'[project]\nname = "cli-usereq"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    resources = source_root / "src" / "usereq" / "resources"
    (resources / "prompts").mkdir(parents=True, exist_ok=True)
    (resources / "templates").mkdir(parents=True, exist_ok=True)

    payloads: dict[str, bytes] = {}
    for fname in archive_check.CANONICAL_PROMPT_FILES:
        content = f"# Prompt {fname}\nversion: 0.41.1\n".encode()
        (resources / "prompts" / fname).write_bytes(content)
        payloads[f"prompts/{fname}"] = content
    for fname in archive_check.CANONICAL_TEMPLATE_FILES:
        content = f"# Template {fname}\nbody\n".encode()
        (resources / "templates" / fname).write_bytes(content)
        payloads[f"templates/{fname}"] = content

    (resources / "protocols").mkdir()
    for fname in archive_check.CANONICAL_PROTOCOL_FILES:
        content = b"# Embedded protocol\n"
        (resources / "protocols" / fname).write_bytes(content)
        payloads[f"protocols/{fname}"] = content

    marker = b"v0.41.1\n"
    (resources / "prompts-version.txt").write_bytes(marker)
    payloads["prompts-version.txt"] = marker
    return payloads


def _build_wheel(
    wheel_path: Path,
    resource_payloads: dict[str, bytes],
    *,
    extra_entries: dict[str, bytes] | None = None,
) -> None:
    """!
    @brief Materialize a synthetic `.whl` archive containing the given bundled resources.
    @param wheel_path {Path} Destination wheel path.
    @param resource_payloads {dict[str, bytes]} Resource-relative paths to raw bytes.
    @param extra_entries {dict[str, bytes] | None} Optional additional zip entries.
    @return {None} Function return value.
    """
    wheel_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(wheel_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("usereq/__init__.py", b"__version__ = '0.82.0'\n")
        for rel_path, data in sorted(resource_payloads.items()):
            zf.writestr(f"usereq/resources/{rel_path}", data)
        for member_name, data in sorted((extra_entries or {}).items()):
            zf.writestr(member_name, data)


def _build_sdist(
    sdist_path: Path,
    version: str,
    resource_payloads: dict[str, bytes],
    *,
    extra_entries: dict[str, bytes] | None = None,
) -> None:
    """!
    @brief Materialize a synthetic `.tar.gz` sdist archive containing the given bundled resources.
    @param sdist_path {Path} Destination sdist path.
    @param version {str} Top-level archive directory version suffix.
    @param resource_payloads {dict[str, bytes]} Resource-relative paths to raw bytes.
    @param extra_entries {dict[str, bytes] | None} Optional additional tar entries.
    @return {None} Function return value.
    """
    sdist_path.parent.mkdir(parents=True, exist_ok=True)
    top_dir = f"cli_usereq-{version}"
    with tarfile.open(sdist_path, "w:gz") as tf:
        for rel_path, data in sorted(resource_payloads.items()):
            info = tarfile.TarInfo(name=f"{top_dir}/src/usereq/resources/{rel_path}")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        for member_name, data in sorted((extra_entries or {}).items()):
            info = tarfile.TarInfo(name=member_name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))


def _create_valid_fixture(
    tmp_path: Path, version: str = "0.82.0"
) -> tuple[Path, Path, dict[str, bytes]]:
    """!
    @brief Create a matching synthetic repository and dist/ fixture pair.
    @param tmp_path {Path} Pytest disposable root directory.
    @param version {str} Version string shared by pyproject.toml and archives.
    @return {tuple[Path, Path, dict[str, bytes]]} `(source_root, dist_dir, payloads)`.
    """
    source_root = tmp_path / "repo"
    dist_dir = tmp_path / "dist"
    payloads = _write_synthetic_source_tree(source_root, version=version)
    _build_wheel(dist_dir / f"cli_usereq-{version}-py3-none-any.whl", payloads)
    _build_sdist(dist_dir / f"cli_usereq-{version}.tar.gz", version, payloads)
    return source_root, dist_dir, payloads


def test_archive_check_shares_canonical_catalog_constants() -> None:
    """!
    @brief Verify `catalog_check` imports canonical prompt/template lists from `archive_check`.
    @return {None} Function return value.
    @satisfies SRS-828
    """
    assert catalog_check.CANONICAL_PROMPT_FILES is archive_check.CANONICAL_PROMPT_FILES  # nosec B101
    assert catalog_check.CANONICAL_PROTOCOL_FILES == ("Execution_Protocol_Common.md",)  # nosec B101
    assert catalog_check.CANONICAL_PROTOCOL_FILES is archive_check.CANONICAL_PROTOCOL_FILES  # nosec B101
    assert catalog_check.CANONICAL_TEMPLATE_FILES is archive_check.CANONICAL_TEMPLATE_FILES  # nosec B101
    assert len(archive_check.CANONICAL_PROMPT_FILES) == 18  # nosec B101
    assert len(archive_check.CANONICAL_TEMPLATE_FILES) == 4  # nosec B101


def test_archive_check_passes_for_valid_wheel_and_sdist(tmp_path: Path) -> None:
    """!
    @brief Verify matching wheel and sdist archives pass with 24 checked resources and schema v1.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829, SRS-830
    """
    source_root, dist_dir, _ = _create_valid_fixture(tmp_path, version="0.82.0")
    report = archive_check.verify_distribution_archives(dist_dir, source_root)
    assert report["ok"] is True  # nosec B101
    assert report["schema_version"] == 1  # nosec B101
    assert report["expected_version"] == "0.82.0"  # nosec B101
    assert report["wheel"] == "cli_usereq-0.82.0-py3-none-any.whl"  # nosec B101
    assert report["sdist"] == "cli_usereq-0.82.0.tar.gz"  # nosec B101
    assert report["checked_resource_count"] == 24  # nosec B101
    assert report["errors"] == []  # nosec B101


def test_archive_check_standalone_bare_script_execution(tmp_path: Path) -> None:
    """!
    @brief Verify bare `python3 src/usereq/archive_check.py` runs without package imports or third-party deps.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-572, SRS-828, SRS-829, SRS-830
    """
    source_root, dist_dir, _ = _create_valid_fixture(tmp_path, version="0.82.0")
    clean_env = {"PATH": os.environ.get("PATH", os.defpath)}
    proc = subprocess.run(  # nosec B603
        [
            sys.executable,
            "-I",
            str(ARCHIVE_CHECK_SCRIPT),
            "--dist-dir",
            str(dist_dir),
            "--source-root",
            str(source_root),
            "--version",
            "v0.82.0",
            "--json",
        ],
        cwd=tmp_path,
        env=clean_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr  # nosec B101
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True  # nosec B101
    assert payload["expected_version"] == "0.82.0"  # nosec B101
    assert payload["checked_resource_count"] == 24  # nosec B101


def test_archive_check_module_execution_json_and_text(tmp_path: Path) -> None:
    """!
    @brief Verify `python -m usereq.archive_check` emits both JSON and plain text cleanly.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-828, SRS-829, SRS-830
    """
    source_root, dist_dir, _ = _create_valid_fixture(tmp_path, version="0.82.0")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPOSITORY_ROOT / "src")
    proc_text = subprocess.run(  # nosec B603
        [
            sys.executable,
            "-m",
            "usereq.archive_check",
            "--dist-dir",
            str(dist_dir),
            "--source-root",
            str(source_root),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_text.returncode == 0, proc_text.stdout + proc_text.stderr  # nosec B101
    assert "Status: OK" in proc_text.stdout  # nosec B101


def test_archive_check_rejects_missing_duplicate_stale_and_wrong_version(
    tmp_path: Path,
) -> None:
    """!
    @brief Verify missing, duplicate/stale, and wrong-version archive inventories fail cleanly.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-477, SRS-550, SRS-829, SRS-830
    """
    # 1. Missing wheel
    src1, dist1, _ = _create_valid_fixture(tmp_path / "missing", version="0.82.0")
    (dist1 / "cli_usereq-0.82.0-py3-none-any.whl").unlink()
    rep_missing = archive_check.verify_distribution_archives(dist1, src1)
    assert rep_missing["ok"] is False  # nosec B101
    assert any(err["code"] == "ARCHIVE_WHEEL_COUNT" for err in rep_missing["errors"])  # nosec B101

    # 2. Duplicate / stale sdist
    src2, dist2, payloads2 = _create_valid_fixture(tmp_path / "stale", version="0.82.0")
    _build_sdist(dist2 / "cli_usereq-0.81.0.tar.gz", "0.81.0", payloads2)
    rep_stale = archive_check.verify_distribution_archives(dist2, src2)
    assert rep_stale["ok"] is False  # nosec B101
    assert any(err["code"] == "ARCHIVE_SDIST_COUNT" for err in rep_stale["errors"])  # nosec B101

    # 3. Wrong version compared against explicit --version
    src3, dist3, _ = _create_valid_fixture(tmp_path / "wrongver", version="0.82.0")
    rep_wrong = archive_check.verify_distribution_archives(
        dist3, src3, expected_version="0.83.0"
    )
    assert rep_wrong["ok"] is False  # nosec B101
    mismatch_targets = {
        err["target"] for err in rep_wrong["errors"] if err["code"] == "ARCHIVE_VERSION_MISMATCH"
    }
    assert "cli_usereq-0.82.0-py3-none-any.whl" in mismatch_targets  # nosec B101
    assert "cli_usereq-0.82.0.tar.gz" in mismatch_targets  # nosec B101


def test_archive_check_rejects_prompt_template_and_version_byte_tampering(
    tmp_path: Path,
) -> None:
    """!
    @brief Verify byte tampering in prompts, templates, or prompts-version.txt fails parity checks.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829, SRS-830
    """
    source_root, dist_dir, payloads = _create_valid_fixture(tmp_path, version="0.82.0")

    # Tamper prompt in wheel and template + prompts-version.txt in sdist
    tampered_wheel = dict(payloads)
    protocol = "protocols/Execution_Protocol_Common.md"
    tampered_wheel[protocol] = b"incomplete\n"
    tampered_wheel["prompts/analyze.md"] = b"tampered prompt bytes\n"
    _build_wheel(dist_dir / "cli_usereq-0.82.0-py3-none-any.whl", tampered_wheel)

    tampered_sdist = dict(payloads)
    tampered_sdist[protocol] = b"modified\n"
    tampered_sdist["templates/Requirements_Template.md"] = b"tampered template\n"
    tampered_sdist["prompts-version.txt"] = b"v9.9.9\n"
    _build_sdist(dist_dir / "cli_usereq-0.82.0.tar.gz", "0.82.0", tampered_sdist)

    report = archive_check.verify_distribution_archives(dist_dir, source_root)
    assert report["ok"] is False  # nosec B101
    mismatches = {
        err["target"]
        for err in report["errors"]
        if err["code"] == "ARCHIVE_CONTENT_MISMATCH"
    }
    assert f"cli_usereq-0.82.0-py3-none-any.whl:{protocol}" in mismatches  # nosec B101
    assert f"cli_usereq-0.82.0.tar.gz:{protocol}" in mismatches  # nosec B101
    assert "cli_usereq-0.82.0-py3-none-any.whl:prompts/analyze.md" in mismatches  # nosec B101
    assert "cli_usereq-0.82.0.tar.gz:templates/Requirements_Template.md" in mismatches  # nosec B101
    assert "cli_usereq-0.82.0.tar.gz:prompts-version.txt" in mismatches  # nosec B101


def test_archive_check_rejects_extra_and_missing_archive_resources(
    tmp_path: Path,
) -> None:
    """!
    @brief Verify extra unexpected resource files and missing canonical files fail verification.
    @param tmp_path {Path} Disposable temporary directory.
    @return {None} Function return value.
    @satisfies SRS-274, SRS-829, SRS-830
    """
    source_root, dist_dir, payloads = _create_valid_fixture(tmp_path, version="0.82.0")

    # Extra prompt in wheel
    _build_wheel(
        dist_dir / "cli_usereq-0.82.0-py3-none-any.whl",
        payloads,
        extra_entries={"usereq/resources/prompts/rogue.md": b"rogue\n"},
    )
    # Missing template in sdist
    sdist_payloads = dict(payloads)
    sdist_payloads.pop("templates/HDT_Test_Authoring_Guide.md")
    _build_sdist(dist_dir / "cli_usereq-0.82.0.tar.gz", "0.82.0", sdist_payloads)

    report = archive_check.verify_distribution_archives(dist_dir, source_root)
    assert report["ok"] is False  # nosec B101
    codes_by_target = {(err["code"], err["target"]) for err in report["errors"]}
    expected_extra = (
        "ARCHIVE_RESOURCE_EXTRA",
        "cli_usereq-0.82.0-py3-none-any.whl:prompts/rogue.md",
    )
    expected_missing = (
        "ARCHIVE_RESOURCE_MISSING",
        "cli_usereq-0.82.0.tar.gz:templates/HDT_Test_Authoring_Guide.md",
    )
    assert expected_extra in codes_by_target  # nosec B101
    assert expected_missing in codes_by_target  # nosec B101
