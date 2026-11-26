"use client";

import React, { useId } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Building2,
  Crown,
  FileCheck2,
  FileUp,
  LayoutDashboard,
  LogIn,
  LogOut,
  Scale,
  UserPlus,
} from "lucide-react";
import { useAuthPaywall } from "@/components/AuthPaywallContext";

const NAV_ITEMS = [
  { href: "/", label: "Visão Executiva", icon: LayoutDashboard },
  { href: "/upload", label: "Conciliação TISS", icon: FileUp },
  { href: "/glosas", label: "Mesa de Recursos", icon: Scale },
  { href: "/appeals", label: "Lotes & Protocolos", icon: FileCheck2 },
  { href: "/insurers", label: "Convênios & TUSS", icon: Building2 },
];

function SensLabsMonogram() {
  const uid = useId().replace(/:/g, "");
  const lightId = `sl-gz-light-${uid}`;
  const shadeId = `sl-gz-shade-${uid}`;

  return (
    <svg
      viewBox="0 0 100 100"
      fill="none"
      className="h-5 w-5 shrink-0"
      aria-hidden="true"
    >
      <defs>
        <linearGradient
          id={lightId}
          x1="12"
          y1="8"
          x2="88"
          y2="92"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#fafafa" />
          <stop offset="35%" stopColor="#e4e4e7" />
          <stop offset="65%" stopColor="#a1a1aa" />
          <stop offset="100%" stopColor="#e4e4e7" />
        </linearGradient>
        <linearGradient
          id={shadeId}
          x1="88"
          y1="12"
          x2="14"
          y2="88"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#e4e4e7" />
          <stop offset="50%" stopColor="#a1a1aa" />
          <stop offset="100%" stopColor="#d4d4d8" />
        </linearGradient>
      </defs>
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M49 8L13 28.8V45.4L44.2 63.4V74.8L13 56.8V71.2L50 92.6L87 71.2V42.8L76.6 48.8V65.2L55.8 77.2V68.6L49 72.5V60.2L23.4 45.4V34.8L41.8 24.2V45.4L49 49.5V8ZM25.2 35.8L34.6 41.2V30.4L25.2 35.8Z"
        fill={`url(#${lightId})`}
      />
      <path
        d="M55.8 11.9L66.2 17.9V62.4L55.8 68.4V11.9Z"
        fill={`url(#${shadeId})`}
      />
    </svg>
  );
}

export function Navbar() {
  const pathname = usePathname();
  const {
    authMe,
    openAuthModal,
    openPaywallModal,
    handleLogout,
  } = useAuthPaywall();

  const planTier = authMe?.tenant.plan_tier || "PRO";
  const isPro = planTier === "PRO";

  return (
    <header className="sticky top-0 z-30 border-b border-zinc-200 bg-zinc-100/90 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
        <Link href="/" className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-md border border-steel/40 bg-obsidian shadow-xs">
            <SensLabsMonogram />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-display text-base font-bold tracking-tight text-slate-900">
                GlosaZero
              </span>
              <span className="rounded-sm border border-zinc-300 bg-white px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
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
                className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? "border-obsidian bg-obsidian text-ice shadow-2xs"
                    : "border-transparent text-slate-600 hover:border-zinc-200 hover:bg-zinc-200/70 hover:text-slate-900"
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
              className={`inline-flex items-center gap-1 rounded-sm border px-2 py-1 font-mono text-[11px] font-semibold ${
                authMe.is_authenticated && isPro
                  ? "border-emerald-300/80 bg-emerald-50/75 text-emerald-800"
                  : "border-amber-300/80 bg-amber-50/75 text-amber-800"
              }`}
              title={`Tenant: ${authMe.tenant.name}`}
            >
              <Crown className="h-3 w-3" />
              {authMe.is_authenticated
                ? `${authMe.tenant.name.slice(0, 18)} • ${planTier}`
                : "Modo Simulação"}
            </span>
          )}

          {(!authMe?.is_authenticated || !isPro) && (
            <button
              type="button"
              onClick={() => openPaywallModal()}
              className="inline-flex items-center gap-1 rounded-md border border-amber-400/70 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-900 transition hover:bg-amber-100"
            >
              Assinar PRO • R$ 497/mês
            </button>
          )}

          {authMe?.is_authenticated ? (
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1 rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-zinc-200/60"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sair
            </button>
          ) : (
            <div className="flex items-center gap-1.5">
              <Link
                href="/register"
                className="inline-flex items-center gap-1 rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-obsidian hover:bg-zinc-200/60"
              >
                <UserPlus className="h-3.5 w-3.5" />
                Criar Conta
              </Link>
              <Link
                href="/login"
                onClick={(e) => {
                  if (pathname === "/login") {
                    e.preventDefault();
                    openAuthModal();
                  }
                }}
                className="inline-flex items-center gap-1 rounded-md border border-obsidian bg-obsidian px-2.5 py-1.5 text-xs font-semibold text-ice hover:bg-graphite"
              >
                <LogIn className="h-3.5 w-3.5" />
                Acessar Painel
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
