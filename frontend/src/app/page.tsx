"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CreditCard,
  EyeOff,
  FileCheck2,
  Percent,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wallet,
} from "lucide-react";
import { InsurerLeakageChart } from "@/components/InsurerLeakageChart";
import { InsurerGlosaRankingPanel } from "@/components/InsurerGlosaRankingPanel";
import { TissAuditSimulator } from "@/components/TissAuditSimulator";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { DashboardData, fetchDashboard, runDemoSeed } from "@/lib/api";
import { formatBpsToPercent, formatCentsToBRL } from "@/lib/money";

export default function DashboardPage() {
  const { authMe, authRevision, openPaywallModal } = useAuthPaywall();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchDashboard();
      setData(res);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível carregar os indicadores do backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, authRevision]);

  const handleSeedDemoData = async () => {
    setSeeding(true);
    setError(null);
    try {
      await runDemoSeed();
      await load();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível carregar os lotes TISS de exemplo."
      );
    } finally {
      setSeeding(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* B2B Hero Section — Clínicas, Laboratórios & Faturamento Hospitalar */}
      <section className="rounded-md border border-slate-200 bg-white p-6 sm:p-7">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-8">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-sm border border-slate-300 bg-zinc-100 px-2 py-0.5 font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-slate-700">
                SENS LABS // PREVENÇÃO DE GLOSAS MÉDICAS
              </span>
              <span className="rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-800">
                AUDITORIA TISS v3.05 &amp; v4.01
              </span>
            </div>

            <h1 className="mt-3 font-display text-2xl font-bold tracking-tight text-obsidian sm:text-3xl">
              Recupere Glosas Médicas e Blinde seu Faturamento TISS Antes de Enviar ao Convênio
            </h1>
            <p className="mt-2.5 max-w-3xl text-sm leading-relaxed text-slate-600">
              Clínicas e hospitais perdem de 5% a 12% da receita por glosas Tabela 38 ANS,
              guias omissas no demonstrativo e pagamentos abaixo da tabela TUSS. Audite
              seus XMLs com precisão em centavos e gere{" "}
              <code className="rounded-sm bg-zinc-100 px-1 py-0.5 font-mono text-xs text-obsidian">
                loteRecursoGlosa.xml
              </code>{" "}
              com hash MD5 oficial ANS + Dossiê PDF em segundos.
            </p>

            <div className="mt-5 flex flex-wrap items-center gap-3">
              <a
                href="#simulador-auditoria-tiss"
                className="inline-flex items-center gap-2 rounded-md bg-obsidian px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-ice transition hover:bg-graphite"
              >
                Simular Auditoria em 1 Clique
                <ArrowRight className="h-3.5 w-3.5" />
              </a>

              {authMe?.is_authenticated ? (
                <Link
                  href="/upload"
                  className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-zinc-100 px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-zinc-200/70"
                >
                  <FileCheck2 className="h-3.5 w-3.5" />
                  Enviar XML Real no Painel
                </Link>
              ) : (
                <>
                  <Link
                    href="/register"
                    className="inline-flex items-center gap-2 rounded-md border border-obsidian bg-white px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-zinc-100"
                  >
                    Criar Conta Gratuita
                  </Link>
                  <Link
                    href="/login"
                    className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-zinc-100 px-3.5 py-2.5 text-xs font-semibold text-slate-700 transition hover:bg-zinc-200/70"
                  >
                    Acessar Painel
                  </Link>
                </>
              )}

              {(!authMe?.is_authenticated || authMe.tenant.plan_tier !== "PRO") && (
                <button
                  type="button"
                  onClick={() => openPaywallModal()}
                  className="inline-flex items-center gap-1.5 rounded-md border border-amber-300/80 bg-amber-50/75 px-3.5 py-2.5 text-xs font-bold text-amber-900 transition hover:bg-amber-100"
                >
                  <CreditCard className="h-3.5 w-3.5" />
                  Plano PRO • R$ 497/mês
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:col-span-4 lg:grid-cols-1">
            <div className="rounded-md border border-slate-200 bg-slate-50 p-3.5">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-emerald-700" />
                <span className="font-mono text-[11px] font-bold uppercase text-obsidian">
                  Firewall Pré-Envio + Pós-Retorno
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">
                Impede o envio de guias com erro e cruza 100% do demonstrativo de retorno da operadora.
              </p>
            </div>
            <div className="rounded-md border border-slate-200 bg-slate-50 p-3.5">
              <div className="flex items-center gap-2">
                <Wallet className="h-4 w-4 text-obsidian" />
                <span className="font-mono text-[11px] font-bold uppercase text-obsidian">
                  Zero Ponto Flutuante (Centavos)
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">
                Auditoria matemática exata de Tabela TUSS, guias omissas e hash MD5 oficial da ANS.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Preview: Simulador de Auditoria TISS */}
      <TissAuditSimulator />

      {/* Live Executive Audit Dashboard */}
      <section className="space-y-6 border-t border-slate-200 pt-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
              PAINEL OPERACIONAL DE FATURAMENTO // TEMPO REAL
            </span>
            <h2 className="mt-0.5 font-display text-2xl font-bold tracking-tight text-obsidian">
              Auditoria de Faturamento &amp; Recuperação de Glosas
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Conciliação determinística em centavos entre lotes TISS enviados, demonstrativos de retorno e tabela TUSS contratada.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => void load()}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-zinc-100 disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Atualizar
            </button>
            <Link
              href="/glosas"
              className="inline-flex items-center gap-1.5 rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice transition hover:bg-graphite"
            >
              Ir para Mesa de Recursos
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {error && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-rose-300/80 bg-rose-50/75 p-4 text-sm text-rose-800">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={() => void load()}
              className="rounded-md border border-rose-300/80 bg-white px-3 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-50"
            >
              Tentar novamente
            </button>
          </div>
        )}

        {loading && !data ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((idx) => (
              <div
                key={idx}
                className="h-32 animate-pulse rounded-md border border-slate-200 bg-white p-5"
              />
            ))}
          </div>
        ) : data ? (
          <>
            {data.total_billed_cents === 0 && (
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-md border border-slate-300 bg-zinc-100/80 p-5">
                <div>
                  <h3 className="font-display text-sm font-semibold text-obsidian">
                    Base pronta para auditoria TISS
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-600">
                    Envie os XMLs TISS da sua clínica ou carregue nossos lotes reais de exemplo (R$ 6.110,00 em glosas auditadas) em 1 clique.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <button
                    type="button"
                    disabled={seeding}
                    onClick={() => void handleSeedDemoData()}
                    className="inline-flex items-center gap-1.5 rounded-md border border-obsidian bg-white px-4 py-2 text-xs font-semibold text-obsidian transition hover:bg-zinc-200/60 disabled:opacity-60"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    {seeding ? "Carregando exemplos..." : "Carregar Lotes TISS de Exemplo"}
                  </button>
                  <Link
                    href="/upload"
                    className="inline-flex items-center gap-1.5 rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice transition hover:bg-graphite"
                  >
                    Importar Lote XML TISS
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            )}

            {/* 4 KPI Cards */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-md border border-slate-200 bg-white p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Total Recuperável em Aberto
                  </span>
                  <div className="rounded-sm border border-emerald-300/80 bg-emerald-50/75 p-2 text-emerald-800">
                    <Wallet className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 font-mono text-2xl font-bold tabular-nums text-slate-900">
                  {formatCentsToBRL(data.total_open_glosa_cents)}
                </p>
                <p className="mt-1.5 text-xs tabular-nums text-slate-500">
                  {data.open_glosa_count} itens prontos para recurso • Já recuperado:{" "}
                  <span className="font-semibold text-emerald-700">
                    {formatCentsToBRL(data.total_recovered_cents)}
                  </span>
                </p>
              </div>

              <div className="rounded-md border border-rose-300/80 bg-rose-50/40 p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-rose-700">
                    Urgente: Prescreve em &le; 7 Dias
                  </span>
                  <div className="rounded-sm border border-rose-300/80 bg-rose-50/75 p-2 text-rose-800">
                    <ShieldAlert className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 font-mono text-2xl font-bold tabular-nums text-rose-700">
                  {formatCentsToBRL(data.urgent_7d_cents)}
                </p>
                <p className="mt-1.5 text-xs tabular-nums text-rose-700/80">
                  {data.urgent_7d_count} glosas em janela crítica de prescrição
                </p>
              </div>

              <div className="rounded-md border border-slate-200 bg-white p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Guias Omissas (Silenciosa)
                  </span>
                  <div className="rounded-sm border border-amber-300/80 bg-amber-50/75 p-2 text-amber-800">
                    <EyeOff className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 font-mono text-2xl font-bold tabular-nums text-slate-900">
                  {data.omitted_guides_count}{" "}
                  <span className="text-sm font-semibold text-slate-500">guias</span>
                </p>
                <p className="mt-1.5 text-xs tabular-nums text-slate-500">
                  Impacto oculto:{" "}
                  <strong className="font-semibold text-slate-800">
                    {formatCentsToBRL(data.omitted_guides_cents)}
                  </strong>
                </p>
              </div>

              <div className="rounded-md border border-slate-200 bg-white p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Índice Geral de Glosa
                  </span>
                  <div className="rounded-sm border border-slate-300 bg-zinc-100 p-2 text-obsidian">
                    <Percent className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 font-mono text-2xl font-bold tabular-nums text-slate-900">
                  {formatBpsToPercent(data.global_glosa_rate_bps)}
                </p>
                <p className="mt-1.5 text-xs tabular-nums text-slate-500">
                  Sobre{" "}
                  <strong className="font-semibold text-slate-800">
                    {formatCentsToBRL(data.total_billed_cents)}
                  </strong>{" "}
                  faturados
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="lg:col-span-7">
                <InsurerLeakageChart items={data.insurer_breakdown} />
              </div>

              <div className="rounded-md border border-slate-200 bg-white p-6 lg:col-span-5">
                <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                  <div>
                    <h3 className="font-display text-base font-semibold text-obsidian">
                      Top 5 Motivos Tabela 38 ANS
                    </h3>
                    <p className="text-xs text-slate-500">
                      Códigos que mais drenam o caixa da clínica
                    </p>
                  </div>
                  <Link
                    href="/glosas"
                    className="text-xs font-semibold text-obsidian underline-offset-2 hover:underline"
                  >
                    Ver fila &rarr;
                  </Link>
                </div>

                {data.top_reasons.length === 0 ? (
                  <div className="mt-6 flex items-center gap-2 text-sm text-slate-500">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    Nenhuma glosa em aberto no momento.
                  </div>
                ) : (
                  <div className="mt-4 divide-y divide-slate-100">
                    {data.top_reasons.map((reason) => (
                      <div
                        key={`${reason.glosa_category}-${reason.ans_glosa_code}`}
                        className="flex items-start justify-between gap-3 py-3"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="rounded-sm bg-obsidian px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-ice">
                              {reason.ans_glosa_code}
                            </span>
                            <span className="text-[11px] font-medium text-slate-500">
                              {reason.items_count}{" "}
                              {reason.items_count === 1 ? "ocorrência" : "ocorrências"}
                            </span>
                          </div>
                          <p className="mt-1 truncate text-xs font-medium text-slate-800">
                            {reason.ans_glosa_description}
                          </p>
                        </div>
                        <span className="shrink-0 font-mono text-sm font-bold tabular-nums text-rose-700">
                          {formatCentsToBRL(reason.total_glosa_cents)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <InsurerGlosaRankingPanel items={data.insurer_ranking || []} />
          </>
        ) : null}
      </section>
    </div>
  );
}
