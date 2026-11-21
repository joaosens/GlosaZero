"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  Loader2,
  Lock,
  ShieldAlert,
  ShieldCheck,
  UserPlus,
} from "lucide-react";
import { AuthLayout } from "@/components/AuthLayout";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { registerAccount } from "@/lib/api";
import { formatCentsToBRL } from "@/lib/money";

const DEFAULT_BENCHMARK_SAVED_CENTS = 1482000; // R$ 14.820,00

export default function RegisterPage() {
  const router = useRouter();
  const { refreshAuth } = useAuthPaywall();
  const [companyName, setCompanyName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [savedCents, setSavedCents] = useState<number>(DEFAULT_BENCHMARK_SAVED_CENTS);
  const [barredGuides, setBarredGuides] = useState<number>(3);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const rawSaved = Number.parseInt(params.get("saved_cents") || "0", 10);
    const rawGuides = Number.parseInt(params.get("guides") || "0", 10);
    if (Number.isFinite(rawSaved) && rawSaved > 0) {
      setSavedCents(rawSaved);
    }
    if (Number.isFinite(rawGuides) && rawGuides > 0) {
      setBarredGuides(rawGuides);
    }
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrorMsg(null);
    try {
      await registerAccount({
        email,
        password,
        full_name: fullName,
        company_name: companyName,
      });
      await refreshAuth();
      router.push("/");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Erro ao criar conta da clínica."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      productName="GlosaZero"
      productCode="HLT-02"
      moduleTag="AUTH GATE // CRIAR CONTA"
      eyebrow="PREVENÇÃO DE GLOSAS MÉDICAS"
      title="Criar Conta Gratuita da Clínica"
      subtitle="Ative seu ambiente isolado de auditoria TISS para barrar guias com erro antes do envio e recuperar glosas no prazo contratual."
      domain="glosazero.senslabs.com.br"
    >
      <div className="space-y-5">
        {/* Urgency Banner tied to TISS simulator savings */}
        <div className="rounded-md border border-emerald-500/40 bg-emerald-950/35 p-3.5 text-xs">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            <div>
              <span className="block font-mono text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                BLINDAGEM PRÉ-FECHAMENTO TISS ATIVA
              </span>
              <p className="mt-1 leading-relaxed text-silver">
                Evite perdas como{" "}
                <strong className="font-mono tabular-nums text-ice">
                  {formatCentsToBRL(savedCents)}
                </strong>{" "}
                ({barredGuides} guias críticas por lote) antes de protocolar seu
                próximo XML na operadora.
              </p>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-1.5 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
          <Link
            href="/login"
            className="rounded-sm py-2 text-center text-titanium transition hover:text-ice"
          >
            Acessar Painel
          </Link>
          <span className="rounded-sm bg-elevated py-2 text-center text-ice shadow-xs">
            Criar Conta
          </span>
        </div>

        {errorMsg && (
          <div className="flex items-start gap-2 rounded-md border border-rose-500/40 bg-rose-950/40 px-3.5 py-2.5 text-xs font-medium text-rose-200">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              Nome da Clínica / Hospital / Laboratório
            </label>
            <input
              type="text"
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="Hospital Dia São Lucas Ltda"
              className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              Coordenador(a) de Faturamento
            </label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Maria Oliveira"
              className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              E-mail Corporativo
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="faturamento@clinica.com.br"
              className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              Criar Senha (mínimo 6 caracteres)
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={busy}
            className="flex w-full items-center justify-center gap-2 rounded-md border border-silver/30 bg-ice px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver disabled:opacity-60"
          >
            {busy ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <UserPlus className="h-4 w-4" />
            )}
            Criar Conta &amp; Blindar Meu Lote
          </button>
        </form>

        <div className="space-y-2 rounded-md border border-steel/30 bg-obsidian/70 p-3 text-[11px] text-silver/85">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
            <span>Auditoria TISS v3.05 e v4.01 em centavos inteiros</span>
          </div>
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
            <span>Importação de Tabela TUSS contratada e fila de SLA ANS</span>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-steel/25 pt-4 text-xs">
          <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-titanium">
            <Lock className="h-3.5 w-3.5 text-emerald-400/80" />
            Ambiente Light Mode Pós-Login
          </span>
          <Link
            href="/"
            className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold text-silver hover:text-ice"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Simulador &amp; Home
          </Link>
        </div>
      </div>
    </AuthLayout>
  );
}
