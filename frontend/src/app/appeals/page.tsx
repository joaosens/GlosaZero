"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Copy,
  Download,
  FileCode2,
  FileText,
  Send,
} from "lucide-react";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import {
  AppealBatch,
  fetchAppeals,
  getAppealPdfPath,
  getAppealXmlPath,
  updateAppealStatus,
} from "@/lib/api";
import { formatCentsToBRL, formatIsoDateBR } from "@/lib/money";

const STATUS_BADGES: Record<string, string> = {
  GENERATED: "bg-slate-100 text-slate-700 border-slate-300",
  SUBMITTED: "bg-amber-50/75 text-amber-800 border-amber-300/80",
  PARTIALLY_PAID: "bg-sky-50/75 text-sky-800 border-sky-300/80",
  PAID: "bg-emerald-50/75 text-emerald-800 border-emerald-300/80",
};

const STATUS_LABELS: Record<string, string> = {
  GENERATED: "Gerado (Pronto p/ Envio)",
  SUBMITTED: "Protocolado na Operadora",
  PARTIALLY_PAID: "Deferido Parcialmente",
  PAID: "Deferido / Recuperado",
};

export default function AppealsPage() {
  const { authRevision, exportFileWithPaywall } = useAuthPaywall();
  const [appeals, setAppeals] = useState<AppealBatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  const loadAppeals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const rows = await fetchAppeals();
      setAppeals(rows);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao carregar lotes de recurso."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAppeals();
  }, [loadAppeals, authRevision]);

  async function handleCopyHash(hash: string) {
    try {
      await navigator.clipboard.writeText(hash);
      setCopiedHash(hash);
      setTimeout(() => setCopiedHash(null), 2000);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  }

  async function handleStatusChange(
    appeal: AppealBatch,
    status: "SUBMITTED" | "PAID"
  ) {
    setUpdatingId(appeal.id);
    setError(null);
    try {
      const updated = await updateAppealStatus(appeal.id, {
        status,
        mark_glosas_recovered: status === "PAID",
      });
      setAppeals((prev) =>
        prev.map((row) => (row.id === appeal.id ? updated : row))
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível atualizar o status do lote."
      );
    } finally {
      setUpdatingId(null);
    }
  }

  const totalAppealedCents = appeals.reduce(
    (acc, a) => acc + a.total_appealed_cents,
    0
  );
  const totalPaidCents = appeals
    .filter((a) => a.status === "PAID")
    .reduce((acc, a) => acc + a.total_appealed_cents, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-obsidian">
            Lotes de Recurso &amp; Protocolos TISS
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Baixe o arquivo oficial <code className="font-mono text-xs">loteRecursoGlosa.xml</code> (ISO-8859-1 com <code className="font-mono text-xs">&lt;ans:hash&gt;</code>) e o Espelho Técnico PDF para protocolar na operadora.
          </p>
        </div>

        <Link
          href="/glosas"
          className="rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice transition hover:bg-graphite"
        >
          Novo Lote na Mesa de Recursos
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-md border border-slate-200 bg-white p-4">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Lotes Gerados
          </span>
          <p className="mt-2 font-mono text-2xl font-bold tabular-nums text-slate-900">
            {appeals.length}
          </p>
        </div>
        <div className="rounded-md border border-slate-200 bg-white p-4">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Volume Total Contestado
          </span>
          <p className="mt-2 font-mono text-2xl font-bold tabular-nums text-obsidian">
            {formatCentsToBRL(totalAppealedCents)}
          </p>
        </div>
        <div className="rounded-md border border-slate-200 bg-white p-4">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Deferido &amp; Recuperado
          </span>
          <p className="mt-2 font-mono text-2xl font-bold tabular-nums text-emerald-700">
            {formatCentsToBRL(totalPaidCents)}
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-md border border-rose-300/80 bg-rose-50/75 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-md border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Carregando histórico de lotes...
        </div>
      ) : appeals.length === 0 ? (
        <div className="rounded-md border border-slate-200 bg-white p-10 text-center">
          <p className="text-sm font-medium text-slate-700">
            Nenhum lote de recurso gerado ainda.
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Selecione glosas na Mesa de Recursos para emitir seu primeiro XML oficial TISS + Dossiê PDF.
          </p>
          <Link
            href="/glosas"
            className="mt-4 inline-block rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice transition hover:bg-graphite"
          >
            Selecionar glosas
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {appeals.map((appeal) => (
            <div
              key={appeal.id}
              className="rounded-md border border-slate-200 bg-white p-5"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h2 className="font-mono text-base font-bold tabular-nums text-slate-900">
                      Lote #{appeal.appeal_lot_number}
                    </h2>
                    <span
                      className={`rounded-sm border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wide ${
                        STATUS_BADGES[appeal.status] ||
                        "bg-slate-100 text-slate-700 border-slate-200"
                      }`}
                    >
                      {STATUS_LABELS[appeal.status] || appeal.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    <strong>{appeal.insurer_name}</strong> (ANS{" "}
                    <span className="font-mono tabular-nums">
                      {appeal.insurer_ans_code}
                    </span>
                    ) • Protocolo contestado:{" "}
                    <span className="font-mono tabular-nums">
                      {appeal.origin_protocol_number}
                    </span>{" "}
                    • Emissão:{" "}
                    <span className="font-mono tabular-nums">
                      {formatIsoDateBR(appeal.created_at)}
                    </span>
                  </p>
                </div>

                <div className="text-right">
                  <p className="font-mono text-xl font-bold tabular-nums text-slate-900">
                    {formatCentsToBRL(appeal.total_appealed_cents)}
                  </p>
                  <p className="text-xs tabular-nums text-slate-500">
                    {appeal.items_count}{" "}
                    {appeal.items_count === 1 ? "item contestado" : "itens contestados"}
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-sm border border-slate-200/80 bg-zinc-100/70 px-3.5 py-2.5">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-semibold text-slate-600">
                    &lt;ans:hash&gt; Epílogo MD5:
                  </span>
                  <code className="rounded bg-white px-2 py-0.5 font-mono text-xs font-semibold tabular-nums text-slate-900 ring-1 ring-slate-200">
                    {appeal.tiss_epilogo_hash}
                  </code>
                  <button
                    type="button"
                    onClick={() => void handleCopyHash(appeal.tiss_epilogo_hash)}
                    className="inline-flex items-center gap-1 rounded-sm px-2 py-0.5 text-[11px] font-medium text-obsidian hover:bg-zinc-200/70"
                  >
                    <Copy className="h-3 w-3" />
                    {copiedHash === appeal.tiss_epilogo_hash
                      ? "Copiado!"
                      : "Copiar"}
                  </button>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      void exportFileWithPaywall(
                        getAppealXmlPath(appeal.id, "4.01.00"),
                        `loteRecursoGlosa_${appeal.appeal_lot_number}.xml`
                      ).catch((err) =>
                        setError(
                          err instanceof Error ? err.message : "Erro ao baixar XML v4.01."
                        )
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-md bg-obsidian px-3 py-1.5 text-xs font-semibold text-ice transition hover:bg-graphite"
                  >
                    <FileCode2 className="h-3.5 w-3.5" />
                    XML TISS v4.01
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void exportFileWithPaywall(
                        getAppealXmlPath(appeal.id, "3.05.00"),
                        `loteRecursoGlosa_${appeal.appeal_lot_number}_v305.xml`
                      ).catch((err) =>
                        setError(
                          err instanceof Error ? err.message : "Erro ao baixar XML v3.05."
                        )
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-zinc-100"
                  >
                    <FileCode2 className="h-3.5 w-3.5" />
                    XML v3.05
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void exportFileWithPaywall(
                        getAppealPdfPath(appeal.id, "full"),
                        `espelhoRecursoGlosa_${appeal.appeal_lot_number}.pdf`
                      ).catch((err) =>
                        setError(
                          err instanceof Error ? err.message : "Erro ao baixar Dossiê PDF."
                        )
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-zinc-100"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    Dossiê PDF
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void exportFileWithPaywall(
                        getAppealPdfPath(appeal.id, "ans_notice"),
                        `minutaCobrancaANS_${appeal.appeal_lot_number}.pdf`
                      ).catch((err) =>
                        setError(
                          err instanceof Error ? err.message : "Erro ao baixar Minuta ANS."
                        )
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-zinc-100 px-3 py-1.5 text-xs font-semibold text-obsidian transition hover:bg-zinc-200"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    Minuta ANS (.PDF)
                  </button>

                  {appeal.status === "GENERATED" && (
                    <button
                      type="button"
                      disabled={updatingId === appeal.id}
                      onClick={() => void handleStatusChange(appeal, "SUBMITTED")}
                      className="inline-flex items-center gap-1.5 rounded-md border border-amber-300/80 bg-amber-50/75 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100 disabled:opacity-60"
                    >
                      <Send className="h-3.5 w-3.5" />
                      Marcar Protocolado
                    </button>
                  )}

                  {appeal.status !== "PAID" && (
                    <button
                      type="button"
                      disabled={updatingId === appeal.id}
                      onClick={() => void handleStatusChange(appeal, "PAID")}
                      className="inline-flex items-center gap-1.5 rounded-md border border-emerald-300/80 bg-emerald-50/75 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100 disabled:opacity-60"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Registrar Deferimento / Pago
                    </button>
                  )}

                  {appeal.status === "PAID" && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
                      <Download className="h-3.5 w-3.5" />
                      Baixa concluída
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
