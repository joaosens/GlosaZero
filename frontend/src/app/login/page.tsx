"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  KeyRound,
  Loader2,
  Lock,
  ShieldAlert,
  Sparkles,
  UserPlus,
} from "lucide-react";
import { AuthLayout } from "@/components/AuthLayout";
import { useAuthPaywall } from "@/components/AuthPaywallContext";
import { loginAccount, registerAccount } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const { refreshAuth, handleDemoQuickLogin } = useAuthPaywall();
  const [tab, setTab] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrorMsg(null);
    try {
      if (tab === "login") {
        await loginAccount({ email, password });
      } else {
        await registerAccount({
          email,
          password,
          full_name: fullName,
          company_name: companyName,
        });
      }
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

  const handleDemo = async () => {
    setBusy(true);
    setErrorMsg(null);
    try {
      await handleDemoQuickLogin(true);
      router.push("/");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Falha ao entrar na conta demo."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      productName="GlosaZero"
      productCode="HLT-02"
      moduleTag="AUTH GATE // TISS AUDIT"
      eyebrow="AUDITORIA MÉDICA & RECURSOS ANS"
      title="Acesso Multi-Tenant GlosaZero"
      subtitle="Conciliação XML TISS v3.05/v4.01, detecção de guias omissas e geração oficial de loteRecursoGlosa com hash MD5."
      domain="glosazero.senslabs.com.br"
    >
      <div className="space-y-5">
        <button
          type="button"
          onClick={() => void handleDemo()}
          disabled={busy}
          className="flex w-full items-center justify-center gap-2 rounded-md border border-silver/30 bg-ice px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver disabled:opacity-60"
        >
          {busy ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Sparkles className="h-4 w-4" />
          )}
          Acesso Rápido Demo (Conta FREE SaaS + Paywall)
        </button>

        <div className="relative flex items-center py-1">
          <div className="flex-grow border-t border-steel/30" />
          <span className="mx-3 shrink-0 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-steel">
            ou credenciais da clínica
          </span>
          <div className="flex-grow border-t border-steel/30" />
        </div>

        <div className="grid grid-cols-2 gap-1.5 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
          <button
            type="button"
            onClick={() => {
              setErrorMsg(null);
              setTab("login");
            }}
            className={`rounded-sm py-2 transition ${
              tab === "login"
                ? "bg-elevated text-ice shadow-xs"
                : "text-titanium hover:text-ice"
            }`}
          >
            Entrar
          </button>
          <button
            type="button"
            onClick={() => {
              setErrorMsg(null);
              setTab("register");
            }}
            className={`rounded-sm py-2 transition ${
              tab === "register"
                ? "bg-elevated text-ice shadow-xs"
                : "text-titanium hover:text-ice"
            }`}
          >
            Criar Conta FREE
          </button>
        </div>

        {errorMsg && (
          <div className="flex items-start gap-2 rounded-md border border-rose-500/40 bg-rose-950/40 px-3.5 py-2.5 text-xs font-medium text-rose-200">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {tab === "register" && (
            <>
              <div>
                <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                  Nome da Clínica / Hospital
                </label>
                <input
                  type="text"
                  required
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="Clínica Diagnóstica Alpha"
                  className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                  Responsável pelo Faturamento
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
            </>
          )}

          <div>
            <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              E-mail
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
              Senha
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
            className="flex w-full items-center justify-center gap-2 rounded-md border border-titanium/50 bg-elevated px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-ice transition hover:border-ice hover:bg-zinc-700 disabled:opacity-60"
          >
            {tab === "login" ? (
              <KeyRound className="h-4 w-4 text-titanium" />
            ) : (
              <UserPlus className="h-4 w-4 text-titanium" />
            )}
            {tab === "login" ? "Entrar na Conta" : "Cadastrar Clínica FREE"}
          </button>
        </form>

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
            Ir ao Painel
          </Link>
        </div>
      </div>
    </AuthLayout>
  );
}
