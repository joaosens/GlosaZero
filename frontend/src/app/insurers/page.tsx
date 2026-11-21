"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Building2, Plus, Save, Upload } from "lucide-react";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { InsurerGlosaRankingPanel } from "@/components/InsurerGlosaRankingPanel";
import {
  Insurer,
  InsurerGlosaRankingItem,
  TussRule,
  createInsurer,
  fetchInsurerRanking,
  fetchInsurers,
  fetchTussRules,
  importTussCsv,
  updateInsurer,
  upsertTussRule,
} from "@/lib/api";
import { formatCentsToBRL, parseBRLToCents } from "@/lib/money";

export default function InsurersPage() {
  const { authRevision } = useAuthPaywall();
  const [insurers, setInsurers] = useState<Insurer[]>([]);
  const [ranking, setRanking] = useState<InsurerGlosaRankingItem[]>([]);
  const [selectedInsurerId, setSelectedInsurerId] = useState<number | null>(
    null
  );
  const [tussRules, setTussRules] = useState<TussRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  // New insurer form
  const [ansCode, setAnsCode] = useState("");
  const [insurerName, setInsurerName] = useState("");
  const [insurerCnpj, setInsurerCnpj] = useState("");
  const [deadlineDays, setDeadlineDays] = useState("30");

  // Single TUSS upsert form
  const [tussCode, setTussCode] = useState("");
  const [tussDesc, setTussDesc] = useState("");
  const [tussPriceBRL, setTussPriceBRL] = useState("");

  // Edit SLA
  const [slaEditDays, setSlaEditDays] = useState("30");

  const loadInsurers = useCallback(async () => {
    setLoading(true);
    try {
      const [list, rankingRows] = await Promise.all([
        fetchInsurers(),
        fetchInsurerRanking().catch(() => []),
      ]);
      setInsurers(list);
      setRanking(rankingRows);
      if (list.length > 0 && (selectedInsurerId === null || !list.some((i) => i.id === selectedInsurerId))) {
        setSelectedInsurerId(list[0].id);
        setSlaEditDays(String(list[0].appeal_deadline_days));
      } else if (list.length === 0) {
        setSelectedInsurerId(null);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao carregar operadoras."
      );
    } finally {
      setLoading(false);
    }
  }, [selectedInsurerId]);

  useEffect(() => {
    void loadInsurers();
  }, [loadInsurers, authRevision]);

  useEffect(() => {
    if (selectedInsurerId === null) return;
    const current = insurers.find((i) => i.id === selectedInsurerId);
    if (current) {
      setSlaEditDays(String(current.appeal_deadline_days));
    }
    void fetchTussRules(selectedInsurerId)
      .then(setTussRules)
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Erro ao carregar tabela TUSS."
        )
      );
  }, [selectedInsurerId, insurers]);

  async function handleCreateInsurer(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      const created = await createInsurer({
        ans_code: ansCode.trim(),
        name: insurerName.trim(),
        cnpj: insurerCnpj.trim(),
        appeal_deadline_days: Number.parseInt(deadlineDays, 10) || 30,
      });
      setAnsCode("");
      setInsurerName("");
      setInsurerCnpj("");
      setDeadlineDays("30");
      setInsurers((prev) => [...prev, created]);
      setSelectedInsurerId(created.id);
      setFeedback(`Operadora ${created.name} cadastrada com sucesso.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao cadastrar operadora."
      );
    }
  }

  async function handleUpdateSla() {
    if (selectedInsurerId === null) return;
    setError(null);
    setFeedback(null);
    try {
      const updated = await updateInsurer(selectedInsurerId, {
        appeal_deadline_days: Number.parseInt(slaEditDays, 10) || 30,
      });
      setInsurers((prev) =>
        prev.map((i) => (i.id === updated.id ? updated : i))
      );
      setFeedback(
        `Prazo contratual atualizado para ${updated.appeal_deadline_days} dias.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao atualizar SLA.");
    }
  }

  async function handleUpsertTuss(e: React.FormEvent) {
    e.preventDefault();
    if (selectedInsurerId === null) return;
    setError(null);
    setFeedback(null);
    const cents = parseBRLToCents(tussPriceBRL);
    if (cents <= 0) {
      setError("Informe um valor contratado válido em R$ (ex: 180,00).");
      return;
    }
    try {
      await upsertTussRule(selectedInsurerId, {
        tuss_code: tussCode.trim(),
        description: tussDesc.trim(),
        agreed_unit_cents: cents,
      });
      const refreshed = await fetchTussRules(selectedInsurerId);
      setTussRules(refreshed);
      setTussCode("");
      setTussDesc("");
      setTussPriceBRL("");
      setFeedback("Regra TUSS salva na tabela contratada.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao salvar código TUSS."
      );
    }
  }

  async function handleCsvUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || selectedInsurerId === null) return;
    setError(null);
    setFeedback(null);
    try {
      const res = await importTussCsv(selectedInsurerId, file);
      const refreshed = await fetchTussRules(selectedInsurerId);
      setTussRules(refreshed);
      setFeedback(
        `Importação CSV concluída: ${res.imported_count} novos códigos e ${res.updated_count} atualizados.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao importar CSV.");
    } finally {
      e.target.value = "";
    }
  }

  const activeInsurer = insurers.find((i) => i.id === selectedInsurerId) || null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold tracking-tight text-obsidian">
          Convênios, Prazos SLA &amp; Tabela TUSS Contratada
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Cadastre o Registro ANS (6 dígitos), prazo contratual para recurso de glosas e os valores negociados por código TUSS em centavos.
        </p>
      </div>

      {error && (
        <div className="rounded-md border border-rose-300/80 bg-rose-50/75 px-4 py-3 text-xs font-medium text-rose-800">
          {error}
        </div>
      )}
      {feedback && (
        <div className="rounded-md border border-emerald-300/80 bg-emerald-50/75 px-4 py-3 text-xs font-medium text-emerald-800">
          {feedback}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Insurers List + New Insurer Form */}
        <div className="space-y-5 lg:col-span-5">
          <div className="rounded-md border border-slate-200 bg-white p-5">
            <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-obsidian">
              <Building2 className="h-4 w-4 text-obsidian" />
              Operadoras Cadastradas
            </h2>

            <div className="mt-3 space-y-2">
              {loading ? (
                <p className="text-xs text-slate-500">Carregando...</p>
              ) : (
                insurers.map((ins) => {
                  const active = ins.id === selectedInsurerId;
                  return (
                    <button
                      key={ins.id}
                      type="button"
                      onClick={() => setSelectedInsurerId(ins.id)}
                      className={`w-full rounded-md border p-3 text-left transition-colors ${
                        active
                          ? "border-obsidian bg-zinc-100/90"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-slate-900">
                          {ins.name}
                        </span>
                        <span className="rounded-sm bg-obsidian px-1.5 py-0.5 font-mono text-[11px] tabular-nums text-ice">
                          ANS {ins.ans_code}
                        </span>
                      </div>
                      <p className="mt-1 font-mono text-[11px] tabular-nums text-slate-500">
                        CNPJ {ins.cnpj} • Prazo Recurso:{" "}
                        <strong>{ins.appeal_deadline_days} dias</strong>
                      </p>
                    </button>
                  );
                })
              )}
            </div>
          </div>

          <form
            onSubmit={handleCreateInsurer}
            className="space-y-3 rounded-md border border-slate-200 bg-white p-5"
          >
            <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-obsidian">
              <Plus className="h-4 w-4 text-obsidian" />
              Nova Operadora de Saúde
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600">
                  Registro ANS (6 dígitos)
                </label>
                <input
                  required
                  maxLength={6}
                  minLength={6}
                  value={ansCode}
                  onChange={(e) => setAnsCode(e.target.value)}
                  placeholder="326305"
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 font-mono text-xs"
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600">
                  Prazo Recurso (dias)
                </label>
                <input
                  required
                  type="number"
                  min={1}
                  max={365}
                  value={deadlineDays}
                  onChange={(e) => setDeadlineDays(e.target.value)}
                  className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 font-mono text-xs"
                />
              </div>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-600">
                Razão Social / Nome Fantasia
              </label>
              <input
                required
                value={insurerName}
                onChange={(e) => setInsurerName(e.target.value)}
                placeholder="Ex: Unimed Regional"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-600">
                CNPJ
              </label>
              <input
                required
                value={insurerCnpj}
                onChange={(e) => setInsurerCnpj(e.target.value)}
                placeholder="00000000000100"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 font-mono text-xs"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice transition hover:bg-graphite"
            >
              Cadastrar Operadora
            </button>
          </form>
        </div>

        {/* Right: Active Insurer SLA & TUSS Price Table */}
        <div className="space-y-5 lg:col-span-7">
          {activeInsurer ? (
            <div className="rounded-md border border-slate-200 bg-white p-6">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <h2 className="font-display text-base font-bold text-obsidian">
                    {activeInsurer.name} — Tabela TUSS ({tussRules.length}{" "}
                    códigos)
                  </h2>
                  <p className="text-xs text-slate-500">
                    Usada pelo motor auditor para detectar subpagamentos silenciosos sem código de glosa.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <div className="flex items-center gap-1.5 rounded-md border border-slate-200 bg-zinc-100/70 px-2.5 py-1">
                    <span className="text-[11px] font-medium text-slate-600">
                      SLA (dias):
                    </span>
                    <input
                      type="number"
                      min={1}
                      max={365}
                      value={slaEditDays}
                      onChange={(e) => setSlaEditDays(e.target.value)}
                      className="w-14 rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-xs tabular-nums"
                    />
                    <button
                      type="button"
                      onClick={() => void handleUpdateSla()}
                      className="rounded-sm bg-obsidian px-2 py-0.5 text-[11px] font-semibold text-ice transition hover:bg-graphite"
                    >
                      <Save className="inline h-3 w-3" />
                    </button>
                  </div>

                  <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-300 bg-zinc-100 px-3 py-1.5 text-xs font-semibold text-obsidian transition hover:bg-zinc-200">
                    <Upload className="h-3.5 w-3.5" />
                    Importar CSV TUSS
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      onChange={(e) => void handleCsvUpload(e)}
                      className="hidden"
                    />
                  </label>
                </div>
              </div>

              <form
                onSubmit={handleUpsertTuss}
                className="mt-4 grid grid-cols-1 gap-2.5 rounded-md border border-slate-200 bg-zinc-100/70 p-3 sm:grid-cols-12"
              >
                <input
                  required
                  value={tussCode}
                  onChange={(e) => setTussCode(e.target.value)}
                  placeholder="Código TUSS (8 díg)"
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs sm:col-span-3"
                />
                <input
                  required
                  value={tussDesc}
                  onChange={(e) => setTussDesc(e.target.value)}
                  placeholder="Descrição do procedimento"
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs sm:col-span-5"
                />
                <input
                  required
                  value={tussPriceBRL}
                  onChange={(e) => setTussPriceBRL(e.target.value)}
                  placeholder="Valor (ex: 380,00)"
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs sm:col-span-2"
                />
                <button
                  type="submit"
                  className="rounded-md bg-obsidian px-3 py-1.5 text-xs font-semibold text-ice transition hover:bg-graphite sm:col-span-2"
                >
                  Salvar
                </button>
              </form>

              <div className="mt-4 max-h-[460px] overflow-y-auto rounded-md border border-slate-200">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="sticky top-0 bg-zinc-100/95 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                    <tr>
                      <th className="px-4 py-2.5">Código TUSS</th>
                      <th className="px-4 py-2.5">Descrição Contratada</th>
                      <th className="px-4 py-2.5 text-right">
                        Valor Acordado (R$)
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {tussRules.map((rule) => (
                      <tr key={rule.id} className="hover:bg-slate-50">
                        <td className="px-4 py-2.5 font-mono font-semibold tabular-nums text-slate-900">
                          {rule.tuss_code}
                        </td>
                        <td className="px-4 py-2.5 text-slate-700">
                          {rule.description}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono font-bold tabular-nums text-emerald-700">
                          {formatCentsToBRL(rule.agreed_unit_cents)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="rounded-md border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              Selecione ou cadastre uma operadora ao lado.
            </div>
          )}
        </div>
      </div>

      <InsurerGlosaRankingPanel items={ranking} />
    </div>
  );
}
