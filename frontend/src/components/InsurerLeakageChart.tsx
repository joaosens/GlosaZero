"use client";

import React from "react";
import { DashboardInsurerBreakdown } from "@/lib/api";
import { formatBpsToPercent, formatCentsToBRL } from "@/lib/money";

interface InsurerLeakageChartProps {
  items: DashboardInsurerBreakdown[];
}

export function InsurerLeakageChart({ items }: InsurerLeakageChartProps) {
  if (items.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
        Nenhuma operadora com faturamento auditado ainda.
      </div>
    );
  }

  const maxBps = Math.max(1000, ...items.map((item) => item.glosa_rate_bps));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
      <div className="flex items-center justify-between border-b border-slate-100 pb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Vazamento Financeiro por Operadora
          </h2>
          <p className="text-xs text-slate-500">
            Taxa de glosa auditada sobre o faturamento enviado e guias omissas em aberto
          </p>
        </div>
        <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
          {items.length} operadoras ativas
        </span>
      </div>

      <div className="mt-5 space-y-5">
        {items.map((ins) => {
          const widthPct = Math.min(
            100,
            Math.max(4, Math.round((ins.glosa_rate_bps * 100) / maxBps))
          );
          const isHigh = ins.glosa_rate_bps >= 2000;
          return (
            <div key={ins.insurer_id} className="space-y-2">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-slate-900">
                    {ins.name}
                  </span>
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] tabular-nums text-slate-600">
                    ANS {ins.ans_code}
                  </span>
                  <span className="text-xs text-slate-500 tabular-nums">
                    SLA {ins.appeal_deadline_days}d
                  </span>
                </div>

                <div className="flex items-center gap-4 text-xs tabular-nums">
                  <span className="text-slate-500">
                    Faturado:{" "}
                    <strong className="font-semibold text-slate-800">
                      {formatCentsToBRL(ins.total_billed_cents)}
                    </strong>
                  </span>
                  <span className="text-rose-700">
                    Em aberto:{" "}
                    <strong className="font-semibold">
                      {formatCentsToBRL(ins.open_glosa_cents)}
                    </strong>
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 font-mono text-xs font-bold ${
                      isHigh
                        ? "bg-rose-50 text-rose-700"
                        : "bg-indigo-50 text-indigo-700"
                    }`}
                  >
                    {formatBpsToPercent(ins.glosa_rate_bps)}
                  </span>
                </div>
              </div>

              <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full transition-all ${
                    isHigh ? "bg-rose-500" : "bg-indigo-600"
                  }`}
                  style={{ width: `${widthPct}%` }}
                />
              </div>

              <div className="flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
                <span>
                  {ins.open_glosa_count} itens em aberto •{" "}
                  {ins.omitted_guides_count} guias omissas (glosa silenciosa)
                </span>
                <span className="text-emerald-700 font-medium">
                  Recuperado: {formatCentsToBRL(ins.recovered_cents)}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
