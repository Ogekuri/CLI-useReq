"""!
@brief Validate and compose self-contained workflow skills for all providers.
@satisfies SRS-095, SRS-821, SRS-824, SRS-825, SRS-857
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

import yaml

from usereq import archive_check, srs_tools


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


_PROTOCOL_TITLE = "Execution Protocol Common Contract"
_PROTOCOL_END = f"<!-- End of {_PROTOCOL_TITLE} -->"
_ROLE = "## Role Invariants & Policies"
_REQUEST = """<h2 id="users-request">User's Request</h2>"""
_TEMPLATE_REF = re.compile(
    r"(?:%%TEMPLATE_PATH%%|\{\{TEMPLATE_PATH\}\})/([\w.-]+\.md)"
)
# One structural anchor per mandatory section. Keep the actual rules in Markdown.
_SECTIONS = (
    ("Pre-Flight Context Resolution", "workflow_protocols"),
    ("CLI Base-Parameter & Search Rules", "USEREQ_NO_UPDATE_CHECK=1"),
    ("Progressive Context", "Markdown-only"),
    ("Stateless Worktree Lifecycle", "Golden Cleanup Rule"),
    ("Canonical `WORKFLOW.md`", "Communication Edges"),
    ("Executive Delegation", "5-point inline handoff validation checklist"),
    ('Workflow Protocol "1"', "catalog-check"),
)


def referenced_templates(text: str) -> list[str]:
    """!
    @brief Extract both installation-time and runtime template references.
    @param text {str} Source Markdown.
    @return {list[str]} Sorted unique authoring template names.
    @satisfies SRS-824, SRS-825, PRM-109
    """
    return sorted(set(_TEMPLATE_REF.findall(text)))


def load_protocol(root: Path) -> tuple[bytes, str]:
    """!
    @brief Validate one protocol and nest its headings under the role section.
    @details Use the same read for the catalog digest and embedded rules.
    @param root {Path} Catalog resource root.
    @return {tuple[bytes, str]} Original bytes and nested Markdown.
    @throws OSError If the resource cannot be read.
    @throws ValueError On unsafe, incomplete or incompatible protocol input.
    @satisfies SRS-820, SRS-857, PRM-155, PRM-166
    """
    directory = root / "protocols"
    (name,) = archive_check.CANONICAL_PROTOCOL_FILES
    path = directory / name
    if (
        directory.is_symlink()
        or path.is_symlink()
        or not path.is_file()
        or set(directory.iterdir()) != {path}
        or (root / "templates" / name).exists()
        or (root / "templates" / name).is_symlink()
    ):
        raise ValueError(f"Expected a single regular protocol file at {path}")
    raw = path.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if (
        not text.startswith(
            f'# {_PROTOCOL_TITLE}\n\n**Workflow Protocol:** "1"\n'
        )
        or "1" not in srs_tools.SUPPORTED_WORKFLOW_PROTOCOLS
        or text.count("**Workflow Protocol:**") != 1
        or not text.endswith(_PROTOCOL_END + "\n")
        or text.count(_PROTOCOL_END) != 1
        or text.count(_PROTOCOL_TITLE) != 2
        or re.findall(r"^# .*", text, re.MULTILINE) != [f"# {_PROTOCOL_TITLE}"]
        or text.count("```") != 2
        or text.count("**Authority and precedence**") != 1
        or "\x00" in text
        or "%%" in text
        or "$ARGUMENTS" in text
        or _REQUEST in text
        or name.casefold() in text.casefold()
    ):
        raise ValueError("Invalid protocol framing, version or reserved token")
    sections = re.split(r"^## ", text, flags=re.MULTILINE)[1:]
    if len(sections) != len(_SECTIONS):
        raise ValueError("Expected exactly seven protocol sections")
    for number, (prefix, anchor) in enumerate(_SECTIONS, start=1):
        heading, _, body = sections[number - 1].partition("\n")
        if not heading.startswith(f"{number}. {prefix}") or anchor not in body:
            raise ValueError(f"Invalid protocol section {number}")
    lifecycle = sections[3]
    guards = lifecycle.partition(
        "### Four Elementary Pre-Write Consistency Checks"
    )[2]
    guards = guards.partition("### Golden Cleanup Rule")[0]
    if (
        re.findall(r"^(\d+)\. ", guards, re.MULTILINE) != ["1", "2", "3", "4"]
        or "exact same relative subpath" not in guards
        or "every target write path" not in guards
        or "created_worktree_here == true" not in guards
        or "cleanup_owned_by_host == false" not in lifecycle
        or "merge --abort" not in lifecycle
        or "STATUS_ERROR" not in sections[5]
        or "INCOMPLETE" not in sections[5]
    ):
        raise ValueError("Missing mandatory worktree or reporting safeguards")
    return raw, re.sub(r"^#(?=#+ | )", "###", text, flags=re.MULTILINE)


def _check_prompt_structure(stem: str, body: str) -> int:
    """!
    @brief Locate the end of the unique role section before any output contract.
    @param stem {str} Prompt stem.
    @param body {str} Prompt Markdown.
    @return {int} Insertion offset of the embedded protocol.
    @throws ValueError On ambiguous boundaries or missing input slot.
    @satisfies SRS-095, SRS-857, PRM-160, PRM-397, PRM-422
    """
    headings = list(re.finditer(r"^## .+$", body, re.MULTILINE))
    expected = ["## Activation Gate & Pre-Flight", _ROLE]
    if stem == "orchestrate":
        expected = [
            "## Pre-Flight & Shared Contract",
            _ROLE,
            "## Routing Table",
            "## Dual-Mode Delegation, Analysis Gate & Bootstrapping",
            "## Handoff Parsing & Failure Bounds",
        ]
    elif stem == "flowchart":
        expected.append("## Domain-Neutral Mermaid Output Contract")
    elif stem == "readme":
        expected.append("## README.md Output Contract")
    expected.append("## Steps")
    if [m.group() for m in headings] != expected:
        raise ValueError("Missing, duplicate or out-of-order skill sections")
    if (
        body.count(_REQUEST) != 1
        or body.count("%%ARGS%%") != 1
        or not body.rstrip().endswith(f"\n{_REQUEST}\n%%ARGS%%")
    ):
        raise ValueError("Expected one final user request and argument slot")
    steps = body[headings[-1].end() :].partition(_REQUEST)[0]
    numbers = re.findall(r"^(\d+)\. \*\*.+", steps, re.MULTILINE)
    if (
        len(numbers) < 2
        or numbers != [str(i + 1) for i in range(len(numbers))]
        or "report" not in steps.lower()
        or "STATUS_ERROR" not in steps
    ):
        raise ValueError("Missing, incomplete or out-of-order workflow steps")
    return headings[2].start()


class _PromptLoader(yaml.SafeLoader):
    """! @brief Reject ambiguous YAML keys before copying verbatim blocks.
    @satisfies SRS-857
    """

    def construct_mapping(
        self, node: yaml.MappingNode, deep: bool = False
    ) -> dict:
        """! @brief Require unique string keys in each mapping.
        @satisfies SRS-857
        """
        mapping = super().construct_mapping(node, deep=deep)
        if len(node.value) != len(mapping) or not all(
            isinstance(key, str) for key in mapping
        ):
            raise ValueError("Duplicate or non-string prompt metadata key")
        return mapping


def render_skill(
    stem: str,
    frontmatter: str,
    body: str,
    replacements: Mapping[str, str],
    protocol: str,
    cli_version: str,
) -> str:
    """!
    @brief Compose one provider-independent skill without filesystem access.
    @param stem {str} Prompt filename stem.
    @param frontmatter {str} Prompt YAML without delimiters.
    @param body {str} Source body with installation tokens.
    @param replacements {Mapping[str, str]} Installation substitutions.
    @param protocol {str} Validated, nested protocol Markdown.
    @param cli_version {str} Expected CLI compatibility version.
    @return {str} Complete skill, including one trailing argument slot.
    @throws yaml.YAMLError On invalid YAML.
    @throws ValueError On incompatible metadata or malformed composition.
    @satisfies SRS-095, SRS-752, SRS-753, SRS-754, SRS-809, SRS-821, SRS-857
    """
    loader = _PromptLoader(frontmatter)
    try:
        data = loader.get_single_data()
    finally:
        loader.dispose()
    if not isinstance(data, dict):
        raise TypeError("Expected a mapping in prompt frontmatter")
    metadata = data.get("metadata")
    compatibility = data.get("compatibility")
    if isinstance(compatibility, dict):
        compatibility = f"cli-usereq {compatibility.get('cli-usereq')}"
    if (
        not isinstance(metadata, dict)
        or metadata.get("usereq-protocol") != "1"
        or not re.fullmatch(r"\d+\.\d+\.\d+", cli_version)
        or metadata.get("version") != cli_version
        or data.get("version", cli_version) != cli_version
        or compatibility != f"cli-usereq {cli_version}"
        or data.get("name", f"req-{stem}") != f"req-{stem}"
        or not isinstance(metadata.get("argument-hint"), str)
        or not metadata["argument-hint"].strip()
    ):
        raise ValueError(
            "Incompatible prompt metadata, protocol or CLI version"
        )
    description = yaml_double_quote_escape(
        extract_skill_description(frontmatter)
    )
    source = frontmatter + body
    if (
        not description
        or "%%" in frontmatter
        or "$ARGUMENTS" in source
        or _PROTOCOL_TITLE in source
        or "Execution_Protocol_Common.md".casefold() in source.casefold()
        or "%%" in body.replace("%%ARGS%%", "").replace("%%TEMPLATE_PATH%%", "")
    ):
        raise ValueError("Invalid description, protocol reference or token")

    offset = _check_prompt_structure(stem, body)
    composed = f"{body[:offset]}{protocol}\n{body[offset:]}"
    rendered = apply_replacements(composed, replacements)
    lines = ["---", f"name: req-{stem}", f'description: "{description}"']
    for key in ("version", "compatibility", "metadata"):
        entry = extract_frontmatter_entry(frontmatter, key)
        if entry:
            lines.extend(entry.splitlines())
    header = yaml.safe_load("\n".join(lines[1:]))
    if (
        not isinstance(header, dict)
        or header.get("metadata") != metadata
        or header.get("compatibility") != data.get("compatibility")
    ):
        raise ValueError("Unrepresentable prompt metadata")
    lines.extend(["---", "", rendered.rstrip(), ""])
    document = "\n".join(lines)
    if (
        document.count(protocol) != 1
        or document.count("$ARGUMENTS") != 1
        or not document.endswith("\n$ARGUMENTS\n")
        or "%%" in document
    ):
        raise ValueError("Invalid rendered protocol, argument slot or token")
    return document
