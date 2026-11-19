from __future__ import annotations

import codecs
import datetime as dt
import hashlib
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException

_PROLOG_ENCODING_RE = re.compile(
    r'^(<\?xml\b[^>]*?\bencoding\s*=\s*)(["\'])([A-Za-z0-9._-]+)\2',
    re.IGNORECASE,
)


class XmlSecurityError(ValueError):
    """Raised when an XML payload violates security rules (e.g. XXE or DTD)."""


class TissParseError(ValueError):
    """Raised when an XML payload cannot be parsed as a valid TISS document."""


def compute_sha256_hex(raw_bytes: bytes) -> str:
    return hashlib.sha256(raw_bytes).hexdigest()


def detect_xml_encoding(raw_bytes: bytes) -> str:
    """Detect XML encoding from BOM or XML declaration prolog."""
    if raw_bytes.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    head = raw_bytes[:256].decode("ascii", errors="ignore")
    match = _PROLOG_ENCODING_RE.search(head.lstrip())
    if match:
        return match.group(3).strip()
    return "utf-8"


def decode_and_parse_xml_bytes(raw_bytes: bytes) -> tuple[Element, str]:
    """Safely decode multi-encoding TISS XML bytes and parse via defusedxml."""
    if not raw_bytes or not raw_bytes.strip():
        raise TissParseError("Arquivo XML vazio.")

    detected_encoding = detect_xml_encoding(raw_bytes)
    text: str | None = None
    for candidate in (detected_encoding, "utf-8", "iso-8859-1", "windows-1252"):
        try:
            text = raw_bytes.decode(candidate)
            if candidate != "utf-8-sig":
                detected_encoding = candidate
            else:
                detected_encoding = "utf-8"
            break
        except (LookupError, UnicodeDecodeError):
            continue

    if text is None:
        raise TissParseError("Não foi possível decodificar o arquivo XML.")

    stripped = text.lstrip("\ufeff")
    normalized_text = _PROLOG_ENCODING_RE.sub(r'\1"UTF-8"', stripped, count=1)

    try:
        root = DefusedET.fromstring(
            normalized_text.encode("utf-8"),
            forbid_dtd=True,
            forbid_entities=True,
            forbid_external=True,
        )
    except DefusedXmlException as exc:
        raise XmlSecurityError(
            f"Payload XML bloqueado por política de segurança (XXE/DTD): {exc}"
        ) from exc
    except Exception as exc:
        raise TissParseError(f"XML malformado: {exc}") from exc

    return root, detected_encoding.upper()


def local_tag(elem: Element) -> str:
    tag = elem.tag
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.split("}", 1)[1]
    if ":" in tag:
        return tag.split(":", 1)[1]
    return tag


def detect_tiss_version(root: Element) -> str:
    """Detect TISS standard version supporting v3.05.00 (<versaoPadrao>) and v4.01.00 (<Padrao>)."""
    cabecalho = find_child(root, "cabecalho")
    raw = (
        child_text(cabecalho, "Padrao")
        or child_text(cabecalho, "versaoPadrao")
        or descendant_text(root, "Padrao")
        or descendant_text(root, "versaoPadrao")
    ).strip()
    if raw.startswith("3."):
        return raw if len(raw) >= 4 else "3.05.00"
    if raw:
        return raw
    return "4.01.00"


def find_children(elem: Element, tag_name: str) -> list[Element]:
    return [
        child
        for child in elem
        if isinstance(child.tag, str) and local_tag(child) == tag_name
    ]


def find_child(elem: Element, tag_name: str) -> Element | None:
    for child in elem:
        if isinstance(child.tag, str) and local_tag(child) == tag_name:
            return child
    return None


def iter_descendants(elem: Element, tag_name: str) -> list[Element]:
    matches: list[Element] = []
    for node in elem.iter():
        if node is elem:
            continue
        if isinstance(node.tag, str) and local_tag(node) == tag_name:
            matches.append(node)
    return matches


def iter_descendants_any(elem: Element, tag_names: tuple[str, ...]) -> list[Element]:
    targets = frozenset(tag_names)
    matches: list[Element] = []
    for node in elem.iter():
        if node is elem:
            continue
        if isinstance(node.tag, str) and local_tag(node) in targets:
            matches.append(node)
    return matches


def find_descendant(elem: Element, tag_name: str) -> Element | None:
    for node in elem.iter():
        if node is elem:
            continue
        if isinstance(node.tag, str) and local_tag(node) == tag_name:
            return node
    return None


def child_text(elem: Element | None, tag_name: str, default: str = "") -> str:
    if elem is None:
        return default
    child = find_child(elem, tag_name)
    if child is None or child.text is None:
        return default
    return child.text.strip()


def descendant_text(elem: Element | None, tag_name: str, default: str = "") -> str:
    if elem is None:
        return default
    node = find_descendant(elem, tag_name)
    if node is None or node.text is None:
        return default
    return node.text.strip()


def decimal_to_cents(raw: str | None) -> int:
    """Convert monetary string to integer cents using Decimal ROUND_HALF_UP."""
    if raw is None:
        return 0
    cleaned = raw.strip().replace("R$", "").replace(" ", "")
    if not cleaned:
        return 0
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise TissParseError(f"Valor monetário inválido no XML/CSV: '{raw}'") from exc
    return int((dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def apply_reduction_factor_cents(cents: int, raw_factor: str | None) -> int:
    """Apply TISS reducaoAcrescimo multiplier via Decimal without float."""
    if not raw_factor or not raw_factor.strip():
        return cents
    cleaned = raw_factor.strip().replace(",", ".")
    try:
        factor = Decimal(cleaned)
    except InvalidOperation:
        return cents
    if factor <= Decimal("0") or factor == Decimal("1"):
        return cents
    return int((Decimal(cents) * factor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def parse_tiss_int(raw: str | None, default: int = 1) -> int:
    if raw is None or not raw.strip():
        return default
    cleaned = raw.strip().replace(",", ".")
    try:
        return int(Decimal(cleaned))
    except (InvalidOperation, ValueError):
        return default


def parse_tiss_date(raw: str | None, fallback: dt.date | None = None) -> dt.date:
    if raw:
        cleaned = raw.strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return dt.datetime.strptime(cleaned[:10], fmt).date()
            except ValueError:
                continue
    return fallback or dt.date.today()
