from __future__ import annotations

import hashlib
from xml.etree.ElementTree import Element

TISS_HASH_ROOT_BLOCKS = frozenset(
    {"cabecalho", "prestadorParaOperadora", "operadoraParaPrestador"}
)

_LATIN1_REPLACEMENTS = str.maketrans(
    {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
        "\u00a0": " ",
    }
)


def local_tag_name(elem: Element) -> str:
    """Return local XML tag name stripping namespace URI or prefix."""
    tag = elem.tag
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.split("}", 1)[1]
    if ":" in tag:
        return tag.split(":", 1)[1]
    return tag


def sanitize_latin1(text: str) -> str:
    """Normalize punctuation and enforce ISO-8859-1 representable characters."""
    normalized = text.translate(_LATIN1_REPLACEMENTS)
    return normalized.encode("iso-8859-1", errors="replace").decode("iso-8859-1")


def _collect_leaf_texts(elem: Element, parts: list[str]) -> None:
    """Collect non-whitespace text of leaf elements in document order, ignoring indentation."""
    children = [child for child in elem if isinstance(child.tag, str)]
    if not children:
        if elem.text:
            stripped = elem.text.strip()
            if stripped:
                parts.append(stripped)
        return
    for child in children:
        _collect_leaf_texts(child, parts)


def extract_tiss_leaf_concat(root: Element) -> str:
    """Concatenate leaf element contents inside cabecalho and payload blocks in document order."""
    parts: list[str] = []
    for child in root:
        if not isinstance(child.tag, str):
            continue
        if local_tag_name(child) in TISS_HASH_ROOT_BLOCKS:
            _collect_leaf_texts(child, parts)
    return "".join(parts)


def compute_tiss_epilogo_hash(root: Element) -> str:
    """Compute official ANS TISS epilogo hash: lowercase MD5 of ISO-8859-1 leaf concatenation."""
    leaf_concat = extract_tiss_leaf_concat(root)
    payload_bytes = sanitize_latin1(leaf_concat).encode("iso-8859-1", errors="replace")
    return hashlib.md5(payload_bytes).hexdigest().lower()
