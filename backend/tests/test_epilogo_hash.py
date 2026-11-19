from __future__ import annotations

from xml.etree import ElementTree as ET

import pytest

from app.modules.tiss_appeal_builder.epilogo_hash import compute_tiss_epilogo_hash
from app.modules.tiss_ingestor.xml_utils import (
    XmlSecurityError,
    decode_and_parse_xml_bytes,
)

TISS_NS = "http://www.ans.gov.br/padroes/tiss/schemas"


def _sample_xml(amount: str, pretty: bool) -> bytes:
    ET.register_namespace("ans", TISS_NS)
    root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")
    cab = ET.SubElement(root, f"{{{TISS_NS}}}cabecalho")
    ident = ET.SubElement(cab, f"{{{TISS_NS}}}identificacaoTransacao")
    ET.SubElement(ident, f"{{{TISS_NS}}}tipoTransacao").text = "RECURSO_GLOSA"
    ET.SubElement(ident, f"{{{TISS_NS}}}sequencialTransacao").text = "1001"
    ET.SubElement(cab, f"{{{TISS_NS}}}Padrao").text = "4.01.00"

    ppo = ET.SubElement(root, f"{{{TISS_NS}}}prestadorParaOperadora")
    rec = ET.SubElement(ppo, f"{{{TISS_NS}}}recursoGlosa")
    guia = ET.SubElement(rec, f"{{{TISS_NS}}}guiaRecursoGlosa")
    ET.SubElement(guia, f"{{{TISS_NS}}}valorTotalRecursado").text = amount

    epilogo = ET.SubElement(root, f"{{{TISS_NS}}}epilogo")
    ET.SubElement(epilogo, f"{{{TISS_NS}}}hash").text = "placeholder"

    if pretty:
        ET.indent(root, space="    ")
    return ('<?xml version="1.0" encoding="ISO-8859-1"?>\n' + ET.tostring(root, encoding="unicode")).encode("iso-8859-1")


def test_epilogo_hash_ignores_whitespace_and_detects_one_cent_change() -> None:
    compact_root, _ = decode_and_parse_xml_bytes(_sample_xml("850.00", pretty=False))
    pretty_root, _ = decode_and_parse_xml_bytes(_sample_xml("850.00", pretty=True))
    tampered_root, _ = decode_and_parse_xml_bytes(_sample_xml("850.01", pretty=True))

    hash_compact = compute_tiss_epilogo_hash(compact_root)
    hash_pretty = compute_tiss_epilogo_hash(pretty_root)
    hash_tampered = compute_tiss_epilogo_hash(tampered_root)

    assert len(hash_compact) == 32
    assert hash_compact == hash_compact.lower()
    assert hash_compact == hash_pretty
    assert hash_tampered != hash_compact


def test_defusedxml_blocks_xxe_and_billion_laughs() -> None:
    xxe_payload = b"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE foo [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<mensagemTISS xmlns="http://www.ans.gov.br/padroes/tiss/schemas">
  <cabecalho><Padrao>&xxe;</Padrao></cabecalho>
</mensagemTISS>
"""
    with pytest.raises(XmlSecurityError):
        decode_and_parse_xml_bytes(xxe_payload)

    billion_laughs = b"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE lolz [
  <!ENTITY lol "lol">
  <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
  <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
]>
<mensagemTISS xmlns="http://www.ans.gov.br/padroes/tiss/schemas">
  <cabecalho><Padrao>&lol3;</Padrao></cabecalho>
</mensagemTISS>
"""
    with pytest.raises(XmlSecurityError):
        decode_and_parse_xml_bytes(billion_laughs)
