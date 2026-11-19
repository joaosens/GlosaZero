from __future__ import annotations

import datetime as dt

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import SAMPLE_TISS_DIR
from app.models.entities import GlosaItem
from app.modules.tiss_appeal_builder.epilogo_hash import compute_tiss_epilogo_hash
from app.modules.tiss_ingestor.xml_utils import (
    decode_and_parse_xml_bytes,
    descendant_text,
)
from app.seed import ensure_sample_fixtures_exist


def test_full_e2e_appeal_flow(client: TestClient, db_session: Session) -> None:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    # 1. Create insurer
    ins_resp = client.post(
        "/api/insurers",
        json={
            "ans_code": "326305",
            "name": "Operadora Saúde Vida",
            "cnpj": "22334455000101",
            "appeal_deadline_days": 30,
        },
    )
    assert ins_resp.status_code == 201
    insurer_id = ins_resp.json()["id"]

    # 2. Import TUSS CSV
    csv_bytes = (SAMPLE_TISS_DIR / "tabela_tuss_acordada.csv").read_bytes()
    tuss_resp = client.post(
        f"/api/insurers/{insurer_id}/tuss/import",
        files={"file": ("tabela_tuss_acordada.csv", csv_bytes, "text/csv")},
    )
    assert tuss_resp.status_code == 200
    assert tuss_resp.json()["imported_count"] == 15

    # 3. Upload billing & return XML
    envio_bytes = (SAMPLE_TISS_DIR / "lote_envio_spsadt_outubro.xml").read_bytes()
    retorno_bytes = (SAMPLE_TISS_DIR / "demonstrativo_retorno_outubro.xml").read_bytes()

    bill_resp = client.post(
        "/api/tiss/upload-billing",
        files={"file": ("lote_envio_spsadt_outubro.xml", envio_bytes, "application/xml")},
    )
    assert bill_resp.status_code == 200
    assert bill_resp.json()["guides_imported"] == 25
    assert bill_resp.json()["total_billed_cents"] == 1114950

    ret_resp = client.post(
        "/api/tiss/upload-return",
        files={
            "file": (
                "demonstrativo_retorno_outubro.xml",
                retorno_bytes,
                "application/xml",
            )
        },
    )
    assert ret_resp.status_code == 200
    ret_data = ret_resp.json()
    assert ret_data["explicit_count"] == 6
    assert ret_data["tuss_underpayment_count"] == 3
    assert ret_data["omitted_guides_count"] == 3
    assert ret_data["total_glosa_cents"] == 530000

    # 4. Dashboard KPIs
    dash_resp = client.get("/api/dashboard")
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["total_billed_cents"] == 1114950
    assert dash["total_open_glosa_cents"] == 530000
    assert dash["omitted_guides_count"] == 3
    assert dash["urgent_7d_cents"] == 530000

    # 5. List glosas and pick 1 of each category
    glosas_resp = client.get("/api/glosas")
    assert glosas_resp.status_code == 200
    glosas = glosas_resp.json()
    assert len(glosas) == 12
    assert glosas[0]["priority_score"] >= glosas[-1]["priority_score"]

    explicit_item = next(g for g in glosas if g["glosa_category"] == "EXPLICIT_ANS_CODE")
    underpaid_item = next(
        g for g in glosas if g["glosa_category"] == "TUSS_UNDERPAYMENT"
    )
    omitted_item = next(g for g in glosas if g["glosa_category"] == "OMITTED_GUIDE")

    # 6. Edit custom justification
    custom_text = "Justificativa auditada: senha pré-autorizada e prontuário anexo."
    patch_resp = client.patch(
        f"/api/glosas/{explicit_item['id']}",
        json={"custom_justification": custom_text},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["custom_justification"] == custom_text

    # 7. Generate AppealBatch
    selected_ids = [explicit_item["id"], underpaid_item["id"], omitted_item["id"]]
    expected_total_cents = (
        explicit_item["glosa_cents"]
        + underpaid_item["glosa_cents"]
        + omitted_item["glosa_cents"]
    )
    appeal_resp = client.post(
        "/api/appeals",
        json={"insurer_id": insurer_id, "glosa_ids": selected_ids},
    )
    assert appeal_resp.status_code == 201
    appeal = appeal_resp.json()
    appeal_id = appeal["id"]
    assert appeal["items_count"] == 3
    assert appeal["total_appealed_cents"] == expected_total_cents
    assert len(appeal["tiss_epilogo_hash"]) == 32

    # 8. Download and verify XML + MD5 epilogo hash
    xml_resp = client.get(f"/api/appeals/{appeal_id}/xml")
    assert xml_resp.status_code == 200
    assert "xml" in xml_resp.headers["content-type"]

    reparsed_root, detected_enc = decode_and_parse_xml_bytes(xml_resp.content)
    assert detected_enc == "ISO-8859-1"
    assert descendant_text(reparsed_root, "tipoTransacao") == "RECURSO_GLOSA"
    assert descendant_text(reparsed_root, "Padrao") == "4.01.00"
    assert custom_text in xml_resp.content.decode("iso-8859-1")

    xml_hash_tag = descendant_text(reparsed_root, "hash")
    recomputed_hash = compute_tiss_epilogo_hash(reparsed_root)
    assert xml_hash_tag == recomputed_hash
    assert xml_hash_tag == appeal["tiss_epilogo_hash"]

    # 9. Download and verify PDF
    pdf_resp = client.get(f"/api/appeals/{appeal_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert len(pdf_resp.content) > 1500

    # 10. Mark appeal batch as PAID -> linked glosas become RECOVERED
    status_resp = client.patch(
        f"/api/appeals/{appeal_id}/status",
        json={"status": "PAID", "mark_glosas_recovered": True},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "PAID"

    dash_after = client.get("/api/dashboard").json()
    assert dash_after["total_recovered_cents"] == expected_total_cents

    # 11. Expired deadline safeguard requires explicit allow_expired=True
    remaining_open = db_session.exec(
        select(GlosaItem).where(GlosaItem.status == "OPEN")
    ).first()
    assert remaining_open is not None and remaining_open.id is not None
    remaining_open.deadline_date = dt.date.today() - dt.timedelta(days=2)
    db_session.add(remaining_open)
    db_session.commit()

    blocked_resp = client.post(
        "/api/appeals",
        json={"insurer_id": insurer_id, "glosa_ids": [remaining_open.id]},
    )
    assert blocked_resp.status_code == 400
    assert "EXPIRED_DEADLINE" in blocked_resp.json()["detail"]
