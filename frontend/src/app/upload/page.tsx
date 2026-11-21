"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Play } from "lucide-react";
import { TissXmlDropzone } from "@/components/TissXmlDropzone";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import {
  BillingUploadResponse,
  ReturnUploadResponse,
  uploadBillingXml,
  uploadReturnXml,
} from "@/lib/api";
import { formatCentsToBRL, formatIsoDateBR } from "@/lib/money";

export default function UploadPage() {
  const { authRevision } = useAuthPaywall();
  const [billingFile, setBillingFile] = useState<File | null>(null);
  const [returnFile, setReturnFile] = useState<File | null>(null);
  const [billingMismatch, setBillingMismatch] = useState(false);
  const [returnMismatch, setReturnMismatch] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [billingResult, setBillingResult] =
    useState<BillingUploadResponse | null>(null);
  const [returnResult, setReturnResult] =
    useState<ReturnUploadResponse | null>(null);

  useEffect(() => {
    setBillingResult(null);
    setReturnResult(null);
  }, [authRevision]);

  async function handleRunReconciliation(e: React.FormEvent) {
    e.preventDefault();
    if (!billingFile && !returnFile) {
      setError("Selecione ao menos um arquivo XML TISS para processar.");
      return;
    }
    if (billingMismatch || returnMismatch) {
      setError(
        "Corrija o alerta de arquivo invertido antes de enviar para o motor de auditoria."
      );
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      if (billingFile) {
        const billRes = await uploadBillingXml(billingFile);
        setBillingResult(billRes);
      }
      if (returnFile) {
        const retRes = await uploadReturnXml(returnFile);
        setReturnResult(retRes);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao processar arquivos XML TISS."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold tracking-tight text-obsidian">
          Central de Conciliação XML TISS
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Importe o lote enviado e o demonstrativo de análise de conta da operadora (ISO-8859-1 ou UTF-8, com ou sem prefixo{" "}
          <code className="font-mono text-xs">ans:</code>).
        </p>
      </div>

      <form onSubmit={handleRunReconciliation} className="space-y-4">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <TissXmlDropzone
            expectedRole="BILLING"
            title="Passo 1: XML de Envio de Faturamento (loteGuias)"
            subtitle="Guias SP/SADT ou Consulta enviadas à operadora com valores e senhas."
            selectedFile={billingFile}
            onFileSelected={(file, mismatch) => {
              setBillingFile(file);
              setBillingMismatch(mismatch);
            }}
            disabled={submitting}
          />

          <TissXmlDropzone
            expectedRole="RETURN"
            title="Passo 2: XML Demonstrativo da Operadora (demonstrativoAnaliseConta)"
            subtitle="Arquivo de retorno contendo valores liberados, glosados e códigos Tabela 38 ANS."
            selectedFile={returnFile}
            onFileSelected={(file, mismatch) => {
              setReturnFile(file);
              setReturnMismatch(mismatch);
            }}
            disabled={submitting}
          />
        </div>

        {error && (
          <div className="rounded-md border border-rose-300/80 bg-rose-50/75 px-4 py-3 text-sm font-medium text-rose-800">
            {error}
          </div>
        )}

        <div className="flex items-center justify-end gap-3">
          <button
            type="submit"
            disabled={submitting || (!billingFile && !returnFile)}
            className="inline-flex items-center gap-2 rounded-md bg-obsidian px-5 py-2.5 text-sm font-semibold text-ice transition hover:bg-graphite disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {submitting
              ? "Cruzando guias e tabela TUSS..."
              : "Executar Auditoria Determinística"}
          </button>
        </div>
      </form>

      {(billingResult || returnResult) && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {billingResult && (
            <div className="rounded-md border border-emerald-300/80 bg-white p-5">
              <div className="flex items-center gap-2 text-emerald-700">
                <CheckCircle2 className="h-5 w-5" />
                <h2 className="font-display text-sm font-bold">
                  Passo 1 Concluído — Lote {billingResult.batch_number}
                </h2>
              </div>
              <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <dt className="text-slate-500">Operadora / ANS</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {billingResult.insurer_name} ({billingResult.ans_code})
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Padrão TISS &amp; Encoding</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                    v{billingResult.tiss_version} • {billingResult.guide_type} •{" "}
                    {billingResult.encoding}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Guias Importadas</dt>
                  <dd className="mt-0.5 font-mono text-sm font-bold tabular-nums text-slate-900">
                    {billingResult.guides_imported}{" "}
                    {billingResult.already_imported ? "(idempotente)" : ""}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Total Faturado</dt>
                  <dd className="mt-0.5 font-mono text-sm font-bold tabular-nums text-slate-900">
                    {formatCentsToBRL(billingResult.total_billed_cents)}
                  </dd>
                </div>
              </dl>
            </div>
          )}

          {returnResult && (
            <div className="rounded-md border border-slate-300 bg-white p-5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-obsidian">
                  <CheckCircle2 className="h-5 w-5" />
                  <h2 className="font-display text-sm font-bold">
                    Passo 2 Concluído — Protocolo {returnResult.return_protocol} (TISS v
                    {returnResult.tiss_version})
                  </h2>
                </div>
                <Link
                  href="/glosas"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-obsidian underline-offset-2 hover:underline"
                >
                  Abrir Mesa de Recursos
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                <div className="rounded-sm border border-slate-200/80 bg-zinc-100/70 p-2.5">
                  <span className="text-slate-500">Glosas Tabela 38</span>
                  <p className="mt-0.5 font-mono text-base font-bold tabular-nums text-rose-700">
                    {returnResult.explicit_count}
                  </p>
                </div>
                <div className="rounded-sm border border-slate-200/80 bg-zinc-100/70 p-2.5">
                  <span className="text-slate-500">Subpagto TUSS</span>
                  <p className="mt-0.5 font-mono text-base font-bold tabular-nums text-amber-700">
                    {returnResult.tuss_underpayment_count}
                  </p>
                </div>
                <div className="rounded-sm border border-slate-200/80 bg-zinc-100/70 p-2.5">
                  <span className="text-slate-500">Guias Omissas</span>
                  <p className="mt-0.5 font-mono text-base font-bold tabular-nums text-rose-700">
                    {returnResult.omitted_guides_count}
                  </p>
                </div>
                <div className="rounded-sm border border-slate-200/80 bg-zinc-100/70 p-2.5">
                  <span className="text-slate-500">Perda Auditada</span>
                  <p className="mt-0.5 font-mono text-sm font-bold tabular-nums text-slate-900">
                    {formatCentsToBRL(returnResult.total_glosa_cents)}
                  </p>
                </div>
              </div>

              <p className="mt-3 text-xs text-slate-500 tabular-nums">
                Emissão demonstrativo: {formatIsoDateBR(returnResult.statement_date)} •
                Prazo fatal recurso: {formatIsoDateBR(returnResult.deadline_date)} •{" "}
                {returnResult.new_glosas_created} novas glosas registradas (
                {returnResult.existing_glosas_skipped} já existentes)
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
