from __future__ import annotations

import ast
import datetime as dt
import hashlib
import hmac
import json
import re
import zlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import get_settings
from app.modules.tiss_appeal_builder.epilogo_hash import compute_tiss_epilogo_hash
from app.modules.tiss_ingestor.xml_utils import decode_and_parse_xml_bytes, descendant_text


def _sign_hmac(raw_body: bytes) -> str:
    secret = get_settings().WEBHOOK_SECRET.encode("utf-8")
    return hmac.new(secret, raw_body, hashlib.sha256).hexdigest()


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    parts: list[str] = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.DOTALL):
        chunk = match.group(1)
        try:
            parts.append(zlib.decompress(chunk).decode("latin-1", errors="ignore"))
        except Exception:
            parts.append(chunk.decode("latin-1", errors="ignore"))
    return "\n".join(parts)


def test_zero_float_and_zero_pass_ast() -> None:
    root = Path(__file__).resolve().parents[2]
    targets = list((root / "backend" / "app").rglob("*.py")) + [
        root / "scripts" / "generate_tiss_fixtures.py"
    ]
    assert len(targets) > 10
    for file_path in targets:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            assert not isinstance(node, ast.Pass), f"Prohibited pass statement in {file_path}"
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id != "float", f"Prohibited float() call in {file_path}"


def test_tiss_305_retroactive_ingestion_reconciliation_and_xml_export(
    client: TestClient,
) -> None:
    ins_resp = client.post(
        "/api/insurers",
        json={
            "ans_code": "419283",
            "name": "Operadora Legado 305",
            "cnpj": "11223344000155",
            "appeal_deadline_days": 30,
        },
    )
    assert ins_resp.status_code == 201

    today = dt.date.today()
    sent_date = (today - dt.timedelta(days=12)).isoformat()
    exec_date = (today - dt.timedelta(days=14)).isoformat()
    ret_date = (today - dt.timedelta(days=4)).isoformat()

    envio_305 = f"""<?xml version="1.0" encoding="ISO-8859-1"?>
<ans:mensagemTISS xmlns:ans="http://www.ans.gov.br/padroes/tiss/schemas">
  <ans:cabecalho>
    <ans:identificacaoTransacao>
      <ans:tipoTransacao>ENVIO_LOTE_GUIAS</ans:tipoTransacao>
      <ans:sequencialTransacao>30501</ans:sequencialTransacao>
      <ans:dataRegistroTransacao>{sent_date}</ans:dataRegistroTransacao>
      <ans:horaRegistroTransacao>09:00:00</ans:horaRegistroTransacao>
    </ans:identificacaoTransacao>
    <ans:origem><ans:codigoPrestadorNaOperadora>123456</ans:codigoPrestadorNaOperadora></ans:origem>
    <ans:destino><ans:registroANS>419283</ans:registroANS></ans:destino>
    <ans:versaoPadrao>3.05.00</ans:versaoPadrao>
  </ans:cabecalho>
  <ans:prestadorParaOperadora>
    <ans:loteGuias>
      <ans:numeroLote>LOTE-305-01</ans:numeroLote>
      <ans:guiasTISS>
        <ans:guiaSP-SADT>
          <ans:cabecalhoGuia>
            <ans:registroANS>419283</ans:registroANS>
            <ans:numeroGuiaPrestador>305900001</ans:numeroGuiaPrestador>
          </ans:cabecalhoGuia>
          <ans:dadosAutorizacao>
            <ans:numeroGuiaOperadora>OP-305-777</ans:numeroGuiaOperadora>
            <ans:senha>SENHA-305-OK</ans:senha>
          </ans:dadosAutorizacao>
          <ans:dadosBeneficiario>
            <ans:numeroCarteira>004192830001</ans:numeroCarteira>
            <ans:nomeBeneficiario>Paciente Legado 305</ans:nomeBeneficiario>
          </ans:dadosBeneficiario>
          <ans:dadosAtendimento>
            <ans:dataAtendimento>{exec_date}</ans:dataAtendimento>
          </ans:dadosAtendimento>
          <ans:procedimentosExecutados>
            <ans:procedimentoRealizado>
              <ans:sequencialItem>1</ans:sequencialItem>
              <ans:dataExecucao>{exec_date}</ans:dataExecucao>
              <ans:procedimento>
                <ans:codigoProcedimento>40901106</ans:codigoProcedimento>
                <ans:descricaoProcedimento>RM Cranio Legado 305</ans:descricaoProcedimento>
              </ans:procedimento>
              <ans:qtdExecutada>1</ans:qtdExecutada>
              <ans:valorProcedimento>380.00</ans:valorProcedimento>
              <ans:reducaoAcrescimo>1.00</ans:reducaoAcrescimo>
            </ans:procedimentoRealizado>
          </ans:procedimentosExecutados>
        </ans:guiaSP-SADT>
      </ans:guiasTISS>
    </ans:loteGuias>
  </ans:prestadorParaOperadora>
</ans:mensagemTISS>""".encode("iso-8859-1")

    retorno_305 = f"""<?xml version="1.0" encoding="ISO-8859-1"?>
<ans:mensagemTISS xmlns:ans="http://www.ans.gov.br/padroes/tiss/schemas">
  <ans:cabecalho>
    <ans:identificacaoTransacao>
      <ans:tipoTransacao>DEMONSTRATIVO_ANALISE_CONTA</ans:tipoTransacao>
      <ans:sequencialTransacao>30502</ans:sequencialTransacao>
      <ans:dataRegistroTransacao>{ret_date}</ans:dataRegistroTransacao>
      <ans:horaRegistroTransacao>11:00:00</ans:horaRegistroTransacao>
    </ans:identificacaoTransacao>
    <ans:origem><ans:registroANS>419283</ans:registroANS></ans:origem>
    <ans:destino><ans:identificacaoPrestador><ans:CNPJ>12345678000190</ans:CNPJ></ans:identificacaoPrestador></ans:destino>
    <ans:versaoPadrao>3.05.00</ans:versaoPadrao>
  </ans:cabecalho>
  <ans:operadoraParaPrestador>
    <ans:demonstrativosRetorno>
      <ans:demonstrativoAnaliseConta>
        <ans:cabecalhoDemonstrativo>
          <ans:registroANS>419283</ans:registroANS>
          <ans:numeroDemonstrativo>PROT-305-2026</ans:numeroDemonstrativo>
          <ans:dataEmissao>{ret_date}</ans:dataEmissao>
        </ans:cabecalhoDemonstrativo>
        <ans:dadosConta>
          <ans:numeroLotePrestador>LOTE-305-01</ans:numeroLotePrestador>
          <ans:relacaoGuias>
            <ans:guiaAnalisada>
              <ans:numeroGuiaPrestador>305900001</ans:numeroGuiaPrestador>
              <ans:numeroGuiaOperadora>OP-305-777</ans:numeroGuiaOperadora>
              <ans:detalhesConta>
                <ans:sequencialItem>1</ans:sequencialItem>
                <ans:procedimento>
                  <ans:codigoProcedimento>40901106</ans:codigoProcedimento>
                  <ans:descricaoProcedimento>RM Cranio Legado 305</ans:descricaoProcedimento>
                </ans:procedimento>
                <ans:qtdExecutada>1</ans:qtdExecutada>
                <ans:valorInformado>380.00</ans:valorInformado>
                <ans:valorProcessado>120.00</ans:valorProcessado>
                <ans:valorGlosaItem>260.00</ans:valorGlosaItem>
                <ans:relacaoGlosa>
                  <ans:tipoGlosa>
                    <ans:codigoGlosa>1401</ans:codigoGlosa>
                    <ans:descricaoGlosa>Procedimento nao autorizado</ans:descricaoGlosa>
                  </ans:tipoGlosa>
                </ans:relacaoGlosa>
              </ans:detalhesConta>
            </ans:guiaAnalisada>
          </ans:relacaoGuias>
        </ans:dadosConta>
      </ans:demonstrativoAnaliseConta>
    </ans:demonstrativosRetorno>
  </ans:operadoraParaPrestador>
</ans:mensagemTISS>""".encode("iso-8859-1")

    up_bill = client.post(
        "/api/tiss/upload-billing",
        files={"file": ("envio_305.xml", envio_305, "application/xml")},
    )
    assert up_bill.status_code == 200
    assert up_bill.json()["tiss_version"] == "3.05.00"
    assert up_bill.json()["total_billed_cents"] == 38000

    up_ret = client.post(
        "/api/tiss/upload-return",
        files={"file": ("retorno_305.xml", retorno_305, "application/xml")},
    )
    assert up_ret.status_code == 200
    ret_data = up_ret.json()
    assert ret_data["tiss_version"] == "3.05.00"
    assert ret_data["explicit_count"] == 1
    assert ret_data["total_glosa_cents"] == 26000

    glosas = client.get("/api/glosas").json()
    assert len(glosas) == 1
    appeal = client.post(
        "/api/appeals",
        json={"insurer_id": ret_data["insurer_id"], "glosa_ids": [glosas[0]["id"]]},
    ).json()

    xml_305_resp = client.get(f"/api/appeals/{appeal['id']}/xml?tiss_version=3.05.00")
    assert xml_305_resp.status_code == 200
    root_out, enc_out = decode_and_parse_xml_bytes(xml_305_resp.content)
    assert enc_out == "ISO-8859-1"
    assert descendant_text(root_out, "versaoPadrao") == "3.05.00"
    assert descendant_text(root_out, "hash") == compute_tiss_epilogo_hash(root_out)


def test_insurer_glosa_ranking_and_ans_formal_notice_pdf(client: TestClient) -> None:
    seed = client.post("/api/demo/seed")
    assert seed.status_code == 200

    ranking_resp = client.get("/api/insurers/ranking")
    assert ranking_resp.status_code == 200
    ranking = ranking_resp.json()
    assert len(ranking) == 2
    assert ranking[0]["rank"] == 1
    assert ranking[1]["rank"] == 2
    assert ranking[0]["retained_cents"] >= ranking[1]["retained_cents"]
    assert ranking[0]["loss_rate_bps"] > 0
    assert ranking[0]["avg_processing_days"] >= 0

    dash = client.get("/api/dashboard").json()
    assert len(dash["insurer_ranking"]) == 2
    assert dash["insurer_ranking"][0]["ans_code"] == ranking[0]["ans_code"]

    glosas = client.get(f"/api/glosas?insurer_id={ranking[0]['insurer_id']}").json()
    selected_ids = [g["id"] for g in glosas if not g["is_expired"]][:2]
    assert len(selected_ids) >= 1
    appeal = client.post(
        "/api/appeals",
        json={"insurer_id": ranking[0]["insurer_id"], "glosa_ids": selected_ids},
    ).json()

    full_pdf = client.get(f"/api/appeals/{appeal['id']}/pdf?mode=full")
    notice_pdf = client.get(f"/api/appeals/{appeal['id']}/pdf?mode=ans_notice")
    assert full_pdf.status_code == 200
    assert notice_pdf.status_code == 200
    assert full_pdf.content.startswith(b"%PDF")
    assert notice_pdf.content.startswith(b"%PDF")
    assert len(full_pdf.content) > len(notice_pdf.content)

    full_text = _extract_pdf_text(full_pdf.content)
    notice_text = _extract_pdf_text(notice_pdf.content)
    assert "MINUTA FORMAL DE NOTIFICACAO EXTRAJUDICIAL" in full_text
    assert "MINUTA FORMAL DE NOTIFICACAO EXTRAJUDICIAL" in notice_text
    assert ranking[0]["ans_code"] in notice_text


def test_saas_multitenant_demo_login_paywall_402_and_webhooks(client: TestClient) -> None:
    # 1. Demo Quick Login yields FREE tenant with isolated demo data
    demo_resp = client.post("/api/auth/demo-login", json={"reset_to_free": True})
    assert demo_resp.status_code == 200
    demo_data = demo_resp.json()
    assert demo_data["tenant"]["plan_tier"] == "FREE"
    demo_token = demo_data["access_token"]
    demo_tenant_id = demo_data["tenant"]["id"]
    demo_headers = {"Authorization": f"Bearer {demo_token}"}

    demo_glosas = client.get("/api/glosas", headers=demo_headers).json()
    assert len(demo_glosas) > 0
    demo_insurer_id = demo_glosas[0]["insurer_id"]
    open_ids = [g["id"] for g in demo_glosas if not g["is_expired"]][:2]
    appeal_resp = client.post(
        "/api/appeals",
        headers=demo_headers,
        json={"insurer_id": demo_insurer_id, "glosa_ids": open_ids},
    )
    assert appeal_resp.status_code == 201
    demo_appeal_id = appeal_resp.json()["id"]

    # 2. FREE tenant hits HTTP 402 Paywall on XML & PDF exports
    blocked_xml = client.get(f"/api/appeals/{demo_appeal_id}/xml", headers=demo_headers)
    blocked_pdf = client.get(f"/api/appeals/{demo_appeal_id}/pdf", headers=demo_headers)
    assert blocked_xml.status_code == 402
    assert blocked_pdf.status_code == 402
    assert blocked_xml.json()["detail"]["code"] == "PAYWALL_FREE_TIER_LIMIT"
    assert blocked_xml.json()["detail"]["checkout_url"].startswith(
        "https://www.mercadopago.com.br/checkout/v1/redirect?pref_id="
    )

    # 2b. Checkout endpoint returns Mercado Pago Checkout Pro + Pix Transparente
    checkout_resp = client.post("/api/billing/checkout", headers=demo_headers)
    assert checkout_resp.status_code == 200
    checkout_data = checkout_resp.json()
    assert checkout_data["provider"] == "MERCADOPAGO"
    assert checkout_data["mercadopago_preference_id"].startswith("MP-GZ-")
    assert checkout_data["checkout_url"].startswith(
        "https://www.mercadopago.com.br/checkout/v1/redirect?pref_id="
    )
    assert checkout_data["pix_copy_paste"].startswith("000201")

    # 3. Register second isolated tenant
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "email": "faturamento@clinicabeta.com.br",
            "password": "StrongPassword123",
            "full_name": "Ana Faturista",
            "company_name": "Clinica Beta Diagnósticos",
        },
    )
    assert reg_resp.status_code == 201
    beta_token = reg_resp.json()["access_token"]
    beta_tenant_id = reg_resp.json()["tenant"]["id"]
    beta_headers = {"Authorization": f"Bearer {beta_token}"}

    assert client.get("/api/glosas", headers=beta_headers).json() == []
    assert client.get(f"/api/appeals/{demo_appeal_id}/xml", headers=beta_headers).status_code == 402
    # Invalid HMAC signature rejected
    bad_wh = client.post(
        "/api/billing/webhooks/pix",
        content=b"{}",
        headers={"X-Webhook-Signature": "deadbeef"},
    )
    assert bad_wh.status_code == 401

    # 4. Signed Pix webhook unlocks PRO for demo tenant -> HTTP 200 on exports
    pix_body = json.dumps(
        {
            "event_id": "evt_pix_glosazero_01",
            "tenant_id": demo_tenant_id,
            "status": "PAID",
            "amount_cents": 49700,
            "txid": "TXGZ01",
        }
    ).encode("utf-8")
    pix_resp = client.post(
        "/api/billing/webhooks/pix",
        content=pix_body,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Signature": _sign_hmac(pix_body),
        },
    )
    assert pix_resp.status_code == 200
    assert pix_resp.json()["plan_tier"] == "PRO"

    ok_xml = client.get(
        f"/api/appeals/{demo_appeal_id}/xml?tiss_version=3.05.00",
        headers=demo_headers,
    )
    ok_pdf = client.get(
        f"/api/appeals/{demo_appeal_id}/pdf?mode=ans_notice",
        headers=demo_headers,
    )
    assert ok_xml.status_code == 200
    assert ok_pdf.status_code == 200

    # Cross-tenant isolation after both are upgraded
    stripe_body = json.dumps(
        {
            "id": "evt_stripe_gz_02",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_gz_02",
                    "client_reference_id": beta_tenant_id,
                    "amount_total": 49700,
                }
            },
        }
    ).encode("utf-8")
    stripe_sig = f"t=1700000000,v1={_sign_hmac(stripe_body)}"
    stripe_resp = client.post(
        "/api/billing/webhooks/stripe",
        content=stripe_body,
        headers={"Content-Type": "application/json", "Stripe-Signature": stripe_sig},
    )
    assert stripe_resp.status_code == 200
    assert stripe_resp.json()["plan_tier"] == "PRO"
    assert (
        client.get(f"/api/appeals/{demo_appeal_id}/xml", headers=beta_headers).status_code
        == 404
    )

    # 5. Mercado Pago webhook also upgrades a FREE tenant cleanly
    gamma_resp = client.post(
        "/api/auth/register",
        json={
            "email": "faturamento@clinicagamma.com.br",
            "password": "StrongPassword123",
            "full_name": "Carlos Faturista",
            "company_name": "Clinica Gamma",
        },
    )
    assert gamma_resp.status_code == 201
    gamma_tenant_id = gamma_resp.json()["tenant"]["id"]
    mp_body = json.dumps(
        {
            "id": "mp_evt_gz_03",
            "status": "approved",
            "external_reference": gamma_tenant_id,
            "amount_cents": 49700,
        }
    ).encode("utf-8")
    mp_resp = client.post(
        "/api/billing/webhooks/mercadopago",
        content=mp_body,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Signature": _sign_hmac(mp_body),
        },
    )
    assert mp_resp.status_code == 200
    assert mp_resp.json()["plan_tier"] == "PRO"
    assert mp_resp.json()["provider"] == "MERCADOPAGO"
