"use client";

import React from "react";
import { usePathname } from "next/navigation";
import { Navbar } from "@/components/Navbar";

export function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  if (pathname?.startsWith("/login") || pathname?.startsWith("/register")) {
    return <div className="min-h-screen">{children}</div>;
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      {/* Blueprint Engineering Sub-bar */}
      <div className="border-b border-zinc-200 bg-zinc-100">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-slate-500 sm:px-6">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-700">SENS LABS</span>
            <span>{'//'}</span>
            <span>HLT-02 // TISS AUDIT &amp; ANS APPEAL ENGINE</span>
          </div>
          <span className="hidden sm:inline">
            CHÃO DE FÁBRICA • CONCILIAÇÃO DETERMINÍSTICA EM CENTAVOS
          </span>
        </div>
      </div>

      <Navbar />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-7 sm:px-6">
        {children}
      </main>

      <footer className="mt-auto border-t border-zinc-200 bg-zinc-100/80 py-4">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-4 text-xs text-slate-600 sm:flex-row sm:items-center sm:px-6">
          <p>
            GlosaZero • Motor Determinístico TISS v3.05 / v4.01 &amp; Epílogo MD5 Oficial ANS
          </p>
          <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500">
            SENS LABS // TABELA 38 ANS &amp; CENTAVOS INTEIROS
          </p>
        </div>
      </footer>
    </div>
  );
}
