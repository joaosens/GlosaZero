"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  KeyRound,
  Loader2,
  Lock,
  ShieldAlert,
  Sparkles,
  UserPlus,
} from "lucide-react";
import { AuthLayout } from "@/components/AuthLayout";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { loginAccount } from "@/lib/api";
import { formatCentsToBRL } from "@/lib/money";

export default function LoginPage() {
  const router = useRouter();
  const { refreshAuth, loginDemoFree } = useAuthPaywall();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [savedCents, setSavedCents] = useState<number>(0);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const rawSaved = Number.parseInt(params.get("saved_cents") || "0", 10);
    if (Number.isFinite(rawSaved) && rawSaved > 0) {
      setSavedCents(rawSaved);
    }
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrorMsg(null);
    try {
      await loginAccount({ email, password });
      await refreshAuth();
      router.push("/");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Erro ao autenticar conta."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      productName="GlosaZero"
      productCode="HLT-02"
      moduleTag="AUTH GATE // ACESSAR PAINEL"
      eyebrow="AUDITORIA MÉDICA & RECURSOS ANS"
      title="Acessar Painel GlosaZero"
      subtitle="Entre no ambiente cirúrgico de conciliação XML TISS v3.05/v4.01, fila de SLA por operadora e geração de loteRecursoGlosa com hash MD5."
      domain="glosazero.senslabs.com.br"
    >
      <div className="space-y-5">
        {savedCents > 0 && (
          <div className="rounded-md border border-emerald-500/40 bg-emerald-950/35 px-3.5 py-2.5 text-xs text-emerald-200">
            <span className="block font-mono text-[10px] font-bold uppercase tracking-wider text-emerald-400">
              SIMULAÇÃO CONCLUÍDA • PROTEÇÃO DE CAIXA
            </span>
            Acesse sua conta para blindar{" "}
            <strong className="font-mono tabular-nums text-ice">
              {formatCentsToBRL(savedCents)}
            </strong>{" "}
            antes do envio ao convênio.
          </div>
        )}

        <div className="grid grid-cols-2 gap-1.5 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
          <span className="rounded-sm bg-elevated py-2 text-center text-ice shadow-xs">
            Acessar Painel
          </span>
          <Link
            href={
              savedCents > 0 ? `/register?saved_cents=${savedCents}` : "/register"
            }
            className="rounded-sm py-2 text-center text-titanium transition hover:text-ice"
          >
            Criar Conta
          </Link>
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
              Senha de Acesso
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
              <KeyRound className="h-4 w-4" />
            )}
            Acessar Painel de Auditoria
          </button>
        </form>

        <div className="space-y-2.5 rounded-md border border-steel/30 bg-obsidian/70 p-3 text-xs">
          <button
            type="button"
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              setErrorMsg(null);
              try {
                await loginDemoFree();
                router.push("/");
              } catch (err) {
                setErrorMsg(
                  err instanceof Error
                    ? err.message
                    : "Erro ao entrar na conta demo."
                );
              } finally {
                setBusy(false);
              }
            }}
            className="flex w-full items-center justify-center gap-2 rounded-md border border-emerald-500/40 bg-emerald-950/35 px-3 py-2 font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-300 transition hover:bg-emerald-950/60 disabled:opacity-60"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Testar com Conta Demo Gratuita em 1 Clique
          </button>
          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <span className="text-silver/85">
              Ainda não blindou os lotes da sua clínica?
            </span>
            <Link
              href={
                savedCents > 0
                  ? `/register?saved_cents=${savedCents}`
                  : "/register"
              }
              className="inline-flex items-center gap-1 font-mono text-[11px] font-bold uppercase text-emerald-400 hover:text-emerald-300"
            >
              <UserPlus className="h-3.5 w-3.5" />
              Criar Conta Gratuita
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-steel/25 pt-4 text-xs">
          <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-titanium">
            <Lock className="h-3.5 w-3.5 text-emerald-400/80" />
            Isolamento Multi-Tenant
          </span>
          <Link
            href="/"
            className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold text-silver hover:text-ice"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Voltar à Visão Geral
          </Link>
        </div>
      </div>
    </AuthLayout>
  );
}
