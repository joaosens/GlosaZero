"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Building2,
  Crown,
  FileCheck2,
  FileUp,
  LayoutDashboard,
  LogIn,
  LogOut,
  Scale,
  Sparkles,
} from "lucide-react";
import { useAuthPaywall } from "@/components/AuthPaywallContext";

const NAV_ITEMS = [
  { href: "/", label: "Visão Executiva", icon: LayoutDashboard },
  { href: "/upload", label: "Conciliação TISS", icon: FileUp },
  { href: "/glosas", label: "Mesa de Recursos", icon: Scale },
  { href: "/appeals", label: "Lotes & Protocolos", icon: FileCheck2 },
  { href: "/insurers", label: "Convênios & TUSS", icon: Building2 },
];

export function Navbar() {
  const pathname = usePathname();
  const {
    authMe,
    openAuthModal,
    openPaywallModal,
    handleDemoQuickLogin,
    handleLogout,
  } = useAuthPaywall();

  const planTier = authMe?.tenant.plan_tier || "PRO";
  const isPro = planTier === "PRO";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-xs">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-slate-900">
                GlosaZero
              </span>
              <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-indigo-700">
                TISS v3.05 &amp; v4.01
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              Auditoria Determinística &amp; Recurso de Glosas ANS
            </p>
          </div>
        </Link>

        <nav className="flex flex-wrap items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? "bg-slate-900 text-white shadow-xs"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="flex flex-wrap items-center gap-2">
          {authMe && (
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
                isPro
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-amber-200 bg-amber-50 text-amber-800"
              }`}
              title={`Tenant: ${authMe.tenant.name}`}
            >
              <Crown className="h-3 w-3" />
              {authMe.tenant.name.slice(0, 18)} • {planTier}
            </span>
          )}

          {authMe && !isPro && (
            <button
              type="button"
              onClick={() => openPaywallModal()}
              className="inline-flex items-center gap-1 rounded-lg bg-amber-500 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-600"
            >
              Upgrade PRO
            </button>
          )}

          <button
            type="button"
            onClick={() => void handleDemoQuickLogin(true)}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Acesso Rápido Demo
          </button>

          {authMe?.is_authenticated ? (
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sair
            </button>
          ) : (
            <button
              type="button"
              onClick={openAuthModal}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <LogIn className="h-3.5 w-3.5" />
              Entrar
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
