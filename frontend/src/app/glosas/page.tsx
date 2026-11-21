"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileCheck2,
  FilePenLine,
  Filter,
  Scale,
} from "lucide-react";
import { AppealJustificationModal } from "@/components/AppealJustificationModal";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { SlaCountdownBadge } from "@/components/SlaCountdownBadge";
import {
  AppealBatch,
  GlosaItem,
  Insurer,
  createAppealBatch,
  fetchGlosas,
  fetchInsurers,
  getAppealPdfPath,
  getAppealXmlPath,
  updateGlosa,
} from "@/lib/api";
import { formatCentsToBRL, formatIsoDateBR } from "@/lib/money";

const CATEGORY_LABELS: Record<string, string> = {
  EXPLICIT_ANS_CODE: "Glosa Tabela 38 ANS",
  OMITTED_GUIDE: "Guia Omissa (Silenciosa)",
  TUSS_UNDERPAYMENT: "Divergência TUSS",
};

export default function GlosasPage() {
  const { authRevision, exportFileWithPaywall } = useAuthPaywall();
  const [glosas, setGlosas] = useState<GlosaItem[]>([]);
  const [insurers, setInsurers] = useState<Insurer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [insurerFilter, setInsurerFilter] = useState<string>("ALL");
  const [categoryFilter, setCategoryFilter] = useState<string>("ALL");
  const [reversibilityFilter, setReversibilityFilter] = useState<string>("ALL");
  const [slaFilter, setSlaFilter] = useState<string>("ALL");
  const [statusFilter, setStatusFilter] = useState<string>("OPEN");

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [allowExpired, setAllowExpired] = useState(false);
  const [editingGlosa, setEditingGlosa] = useState<GlosaItem | null>(null);
  const [creatingAppeal, setCreatingAppeal] = useState(false);
  const [createdAppeal, setCreatedAppeal] = useState<AppealBatch | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [insList, glosaList] = await Promise.all([
        fetchInsurers(),
        fetchGlosas({
          insurer_id:
            insurerFilter !== "ALL" ? Number(insurerFilter) : undefined,
          glosa_category:
            categoryFilter !== "ALL" ? categoryFilter : undefined,
          reversibility_tier:
            reversibilityFilter !== "ALL" ? reversibilityFilter : undefined,
          sla_bucket: slaFilter !== "ALL" ? slaFilter : undefined,
          status: statusFilter,
        }),
      ]);
      setInsurers(insList);
      setGlosas(glosaList);
      setSelectedIds((prev) =>
        prev.filter((id) =>
          glosaList.some((g) => g.id === id && g.status === "OPEN")
        )
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao carregar fila de glosas."
      );
    } finally {
      setLoading(false);
    }
  }, [
    insurerFilter,
    categoryFilter,
    reversibilityFilter,
    slaFilter,
    statusFilter,
  ]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const qs = new URLSearchParams(window.location.search);
      const insParam = qs.get("insurer_id");
      if (insParam && /^\d+$/.test(insParam)) {
        setInsurerFilter(insParam);
      }
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData, authRevision]);

  const selectedItems = useMemo(
    () => glosas.filter((g) => selectedIds.includes(g.id)),
    [glosas, selectedIds]
  );

  const selectedInsurerId =
    selectedItems.length > 0 ? selectedItems[0].insurer_id : null;
  const selectedTotalCents = selectedItems.reduce(
    (acc, item) => acc + item.glosa_cents,
    0
  );
  const hasExpiredSelected = selectedItems.some((item) => item.is_expired);

  function toggleSelect(item: GlosaItem) {
    if (item.status !== "OPEN") return;
    if (selectedIds.includes(item.id)) {
      setSelectedIds((prev) => prev.filter((id) => id !== item.id));
      return;
    }
    if (selectedInsurerId !== null && selectedInsurerId !== item.insurer_id) {
      setError(
        "Um lote oficial TISS só pode conter glosas de uma única operadora. Limpe a seleção atual para selecionar outro convênio."
      );
      return;
    }
    setError(null);
    setSelectedIds((prev) => [...prev, item.id]);
  }

  function selectAllEligible() {
    const openRows = glosas.filter((g) => g.status === "OPEN" && !g.is_expired);
    if (openRows.length === 0) return;
    const targetInsurerId = selectedInsurerId ?? openRows[0].insurer_id;
    const matching = openRows
      .filter((g) => g.insurer_id === targetInsurerId)
      .map((g) => g.id);
    setSelectedIds(matching);
    setError(null);
  }

  async function handleSaveJustification(glosaId: number, text: string) {
    const updated = await updateGlosa(glosaId, { custom_justification: text });
    setGlosas((prev) => prev.map((g) => (g.id === glosaId ? updated : g)));
  }

  async function handleGenerateAppealBatch() {
    if (selectedItems.length === 0 || selectedInsurerId === null) return;
    if (hasExpiredSelected && !allowExpired) {
      setError(
        "Há itens com prazo prescrito selecionados. Marque a confirmação explícita ou remova os itens prescritos."
      );
      return;
    }

    setCreatingAppeal(true);
    setError(null);
    try {
      const batch = await createAppealBatch({
        insurer_id: selectedInsurerId,
        glosa_ids: selectedItems.map((item) => item.id),
        allow_expired: allowExpired,
      });
      setCreatedAppeal(batch);
      setSelectedIds([]);
      setAllowExpired(false);
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Falha ao gerar lote oficial de recurso TISS."
      );
    } finally {
      setCreatingAppeal(false);
    }
  }

  return (
    <div className="space-y-5 pb-24">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-obsidian">
            Mesa de Recursos Priorizada (SLA &amp; Valor)
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Ordenada pelo Score de Prioridade Financeira{" "}
            <code className="font-mono text-xs">S_prio = Glosa / max(1, dias)</code>.
            Revise a justificativa Tabela 38 ANS e gere o lote TISS v4.01.00.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={selectAllEligible}
            className="rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-zinc-100"
          >
            Selecionar elegíveis no prazo
          </button>
          {selectedIds.length > 0 && (
            <button
              type="button"
              onClick={() => setSelectedIds([])}
              className="rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 transition hover:bg-zinc-100"
            >
              Limpar seleção ({selectedIds.length})
            </button>
          )}
        </div>
      </div>

      {createdAppeal && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-md border border-emerald-300/80 bg-emerald-50/75 p-4 text-emerald-950">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700" />
            <div>
              <p className="text-sm font-bold">
                Lote de Recurso #{createdAppeal.appeal_lot_number} gerado com
                sucesso!
              </p>
              <p className="mt-0.5 text-xs text-emerald-800 tabular-nums">
                {createdAppeal.items_count} itens • Total:{" "}
                <strong>
                  {formatCentsToBRL(createdAppeal.total_appealed_cents)}
                </strong>{" "}
                • Hash Epílogo MD5:{" "}
                <code className="rounded bg-white/80 px-1.5 py-0.5 font-mono text-[11px]">
                  {createdAppeal.tiss_epilogo_hash}
                </code>
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                void exportFileWithPaywall(
                  getAppealXmlPath(createdAppeal.id, "4.01.00"),
                  `loteRecursoGlosa_${createdAppeal.appeal_lot_number}.xml`
                ).catch((err) =>
                  setError(err instanceof Error ? err.message : "Erro ao baixar XML.")
                )
              }
              className="inline-flex items-center gap-1.5 rounded-md bg-emerald-800 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-900"
            >
              <Download className="h-3.5 w-3.5" />
              XML TISS v4.01
            </button>
            <button
              type="button"
              onClick={() =>
                void exportFileWithPaywall(
                  getAppealXmlPath(createdAppeal.id, "3.05.00"),
                  `loteRecursoGlosa_${createdAppeal.appeal_lot_number}_v305.xml`
                ).catch((err) =>
                  setError(err instanceof Error ? err.message : "Erro ao baixar XML 3.05.")
                )
              }
              className="inline-flex items-center gap-1.5 rounded-md border border-emerald-700/70 bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-50"
            >
              <Download className="h-3.5 w-3.5" />
              XML v3.05
            </button>
            <button
              type="button"
              onClick={() =>
                void exportFileWithPaywall(
                  getAppealPdfPath(createdAppeal.id, "full"),
                  `espelhoRecursoGlosa_${createdAppeal.appeal_lot_number}.pdf`
                ).catch((err) =>
                  setError(err instanceof Error ? err.message : "Erro ao baixar PDF.")
                )
              }
              className="inline-flex items-center gap-1.5 rounded-md border border-emerald-700/70 bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-50"
            >
              <Download className="h-3.5 w-3.5" />
              Dossiê + Minuta PDF
            </button>
            <button
              type="button"
              onClick={() =>
                void exportFileWithPaywall(
                  getAppealPdfPath(createdAppeal.id, "ans_notice"),
                  `minutaCobrancaANS_${createdAppeal.appeal_lot_number}.pdf`
                ).catch((err) =>
                  setError(err instanceof Error ? err.message : "Erro ao baixar Minuta ANS.")
                )
              }
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-400 bg-white px-3 py-1.5 text-xs font-semibold text-obsidian hover:bg-zinc-100"
            >
              <Download className="h-3.5 w-3.5" />
              Minuta Formal ANS (.PDF)
            </button>
            <Link
              href="/appeals"
              className="inline-flex items-center gap-1 rounded-md px-2.5 py-1.5 text-xs font-semibold text-emerald-900 underline"
            >
              Ver histórico
            </Link>
          </div>
        </div>
      )}

      {/* Filter Bar */}
      <div className="grid grid-cols-1 gap-3 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label className="mb-1 flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            <Filter className="h-3 w-3" /> Operadora
          </label>
          <select
            value={insurerFilter}
            onChange={(e) => setInsurerFilter(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-800"
          >
            <option value="ALL">Todas as operadoras</option>
            {insurers.map((ins) => (
              <option key={ins.id} value={String(ins.id)}>
                {ins.name} ({ins.ans_code})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Categoria
          </label>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-800"
          >
            <option value="ALL">Todas as categorias</option>
            <option value="EXPLICIT_ANS_CODE">Glosa Explícita ANS</option>
            <option value="OMITTED_GUIDE">Guia Omissa (Silenciosa)</option>
            <option value="TUSS_UNDERPAYMENT">Divergência TUSS</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Reversibilidade
          </label>
          <select
            value={reversibilityFilter}
            onChange={(e) => setReversibilityFilter(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-800"
          >
            <option value="ALL">Todas</option>
            <option value="ALTA">ALTA</option>
            <option value="MEDIA">MEDIA</option>
            <option value="BAIXA">BAIXA</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Urgência SLA
          </label>
          <select
            value={slaFilter}
            onChange={(e) => setSlaFilter(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-800"
          >
            <option value="ALL">Todos os prazos</option>
            <option value="CRITICAL">Crítico (&le; 5 dias)</option>
            <option value="WARNING">Atenção (6 a 15 dias)</option>
            <option value="ON_TIME">No Prazo (&gt; 15 dias)</option>
            <option value="EXPIRED">Prescrito</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Status
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-800"
          >
            <option value="OPEN">Em Aberto (OPEN)</option>
            <option value="IN_APPEAL_BATCH">Em Lote de Recurso</option>
            <option value="RECOVERED">Recuperado</option>
            <option value="WRITTEN_OFF">Baixado</option>
            <option value="ALL">Todos os status</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-rose-300/80 bg-rose-50/75 px-4 py-3 text-xs font-medium text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* High-density operational table */}
      <div className="overflow-hidden rounded-md border border-slate-200 bg-white">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-zinc-100/90 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="w-10 px-4 py-3">Sel.</th>
                <th className="px-4 py-3">Prazo SLA</th>
                <th className="px-4 py-3">Operadora</th>
                <th className="px-4 py-3">Guia / Senha</th>
                <th className="px-4 py-3">TUSS / Procedimento</th>
                <th className="px-4 py-3">Motivo ANS / Reversão</th>
                <th className="px-4 py-3 text-right">Glosa (R$)</th>
                <th className="px-4 py-3 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    Carregando fila priorizada de glosas...
                  </td>
                </tr>
              ) : glosas.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-slate-500">
                    <Scale className="mx-auto mb-2 h-6 w-6 text-slate-300" />
                    Nenhuma glosa encontrada para os filtros selecionados.
                  </td>
                </tr>
              ) : (
                glosas.map((item) => {
                  const checked = selectedIds.includes(item.id);
                  const blockedByInsurer =
                    selectedInsurerId !== null &&
                    selectedInsurerId !== item.insurer_id;
                  const canSelect = item.status === "OPEN" && !blockedByInsurer;

                  return (
                    <tr
                      key={item.id}
                      className={`transition-colors ${
                        checked
                          ? "bg-zinc-100/90"
                          : "hover:bg-slate-50/80"
                      }`}
                    >
                      <td className="px-4 py-3 align-top">
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={!canSelect}
                          title={
                            blockedByInsurer
                              ? "Lote TISS é único por operadora"
                              : item.status !== "OPEN"
                                ? "Item não está aberto"
                                : "Selecionar item para lote"
                          }
                          onChange={() => toggleSelect(item)}
                          className="mt-1 h-4 w-4 rounded-sm border-slate-300 text-obsidian focus:ring-obsidian disabled:opacity-40"
                        />
                      </td>
                      <td className="px-4 py-3 align-top">
                        <SlaCountdownBadge
                          daysRemaining={item.days_remaining}
                          isExpired={item.is_expired}
                        />
                        <p className="mt-1 font-mono text-[11px] tabular-nums text-slate-500">
                          Venc. {formatIsoDateBR(item.deadline_date)}
                        </p>
                      </td>
                      <td className="px-4 py-3 align-top">
                        <p className="font-semibold text-slate-900">
                          {item.insurer_name}
                        </p>
                        <p className="font-mono text-[11px] tabular-nums text-slate-500">
                          ANS {item.insurer_ans_code} • {item.return_protocol}
                        </p>
                      </td>
                      <td className="px-4 py-3 align-top">
                        <p className="font-mono font-semibold tabular-nums text-slate-900">
                          {item.provider_guide_number}
                        </p>
                        <p className="font-mono text-[11px] tabular-nums text-slate-500">
                          Senha: {item.authorization_password || "N/I"}
                        </p>
                        <p className="mt-0.5 max-w-[180px] truncate text-[11px] text-slate-500">
                          {item.beneficiary_name}
                        </p>
                      </td>
                      <td className="px-4 py-3 align-top">
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-slate-800">
                          {item.tuss_code}
                        </span>
                        <p className="mt-1 max-w-[200px] truncate text-slate-700">
                          {item.procedure_description}
                        </p>
                      </td>
                      <td className="px-4 py-3 align-top">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="rounded-sm bg-obsidian px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-ice">
                            {item.ans_glosa_code}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                              item.reversibility_tier === "ALTA"
                                ? "bg-emerald-100 text-emerald-800"
                                : item.reversibility_tier === "MEDIA"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-slate-200 text-slate-700"
                            }`}
                          >
                            {item.reversibility_tier}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] font-medium text-slate-600">
                          {CATEGORY_LABELS[item.glosa_category] ||
                            item.glosa_category}
                        </p>
                        <p className="max-w-[220px] truncate text-[11px] text-slate-500">
                          {item.ans_glosa_description}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-right align-top">
                        <p className="font-mono text-sm font-bold tabular-nums text-rose-700">
                          {formatCentsToBRL(item.glosa_cents)}
                        </p>
                        <p className="font-mono text-[11px] tabular-nums text-slate-500">
                          Fat. {formatCentsToBRL(item.billed_cents)}
                        </p>
                        <p className="font-mono text-[11px] tabular-nums text-slate-400">
                          Pago {formatCentsToBRL(item.paid_cents)}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-right align-top">
                        <button
                          type="button"
                          onClick={() => setEditingGlosa(item)}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 transition hover:bg-zinc-100"
                        >
                          <FilePenLine className="h-3.5 w-3.5" />
                          Revisar Justificativa
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Floating action bar */}
      {selectedIds.length > 0 && (
        <div className="fixed inset-x-0 bottom-4 z-40 mx-auto max-w-5xl px-4">
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-md border border-steel/40 bg-obsidian px-5 py-3.5 text-ice shadow-2xl">
            <div className="space-y-1">
              <p className="text-sm font-semibold tabular-nums">
                {selectedIds.length}{" "}
                {selectedIds.length === 1
                  ? "glosa selecionada"
                  : "glosas selecionadas"}{" "}
                • Total do Recurso:{" "}
                <span className="font-mono text-emerald-400">
                  {formatCentsToBRL(selectedTotalCents)}
                </span>
              </p>
              {hasExpiredSelected && (
                <label className="flex items-center gap-2 text-xs text-amber-300">
                  <input
                    type="checkbox"
                    checked={allowExpired}
                    onChange={(e) => setAllowExpired(e.target.checked)}
                    className="rounded border-amber-400"
                  />
                  Confirmo inclusão explícita de item(ns) com prazo prescrito
                  (EXPIRED_DEADLINE)
                </label>
              )}
            </div>

            <button
              type="button"
              onClick={() => void handleGenerateAppealBatch()}
              disabled={creatingAppeal}
              className="inline-flex items-center gap-2 rounded-md bg-ice px-4 py-2.5 text-xs font-bold text-obsidian transition hover:bg-silver disabled:opacity-60"
            >
              <FileCheck2 className="h-4 w-4" />
              {creatingAppeal
                ? "Gerando XML + PDF..."
                : "Gerar Lote Oficial TISS (XML + PDF)"}
            </button>
          </div>
        </div>
      )}

      <AppealJustificationModal
        glosa={editingGlosa}
        onClose={() => setEditingGlosa(null)}
        onSave={handleSaveJustification}
      />
    </div>
  );
}
