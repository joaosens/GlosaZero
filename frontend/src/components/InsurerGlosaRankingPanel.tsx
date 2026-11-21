import Link from "next/link";
import { ArrowUpRight, Award, Clock } from "lucide-react";
import { InsurerGlosaRankingItem } from "@/lib/api";
import { formatBpsToPercent, formatCentsToBRL } from "@/lib/money";

export function InsurerGlosaRankingPanel({
  items,
}: {
  items: InsurerGlosaRankingItem[];
}) {
  return (
    <section className="rounded-md border border-slate-200 bg-white p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 font-display text-base font-semibold text-obsidian">
            <Award className="h-4 w-4 text-obsidian" />
            Ranking de Glosas por Operadora
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            % de perda sobre faturado, caixa retido em aberto/recurso e tempo
            médio de processamento do demonstrativo
          </p>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-500">
          Nenhuma operadora auditada para compor o ranking.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="border-b border-slate-200 bg-zinc-100/90 text-[11px] uppercase tracking-wider text-slate-600">
              <tr>
                <th className="px-3 py-2.5 font-semibold">#</th>
                <th className="px-3 py-2.5 font-semibold">Operadora (ANS)</th>
                <th className="px-3 py-2.5 text-right font-semibold">
                  % de Perda
                </th>
                <th className="px-3 py-2.5 text-right font-semibold">
                  Valor Retido
                </th>
                <th className="px-3 py-2.5 text-right font-semibold">
                  Faturado Auditado
                </th>
                <th className="px-3 py-2.5 text-right font-semibold">
                  Tempo Médio Análise
                </th>
                <th className="px-3 py-2.5 text-center font-semibold">
                  Guias Omissas
                </th>
                <th className="px-3 py-2.5 text-right font-semibold">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((row) => {
                const highLoss = row.loss_rate_bps >= 1500;
                return (
                  <tr
                    key={row.insurer_id}
                    className="transition-colors hover:bg-slate-50/70"
                  >
                    <td className="px-3 py-3 tabular-nums font-bold text-slate-700">
                      #{row.rank}
                    </td>
                    <td className="px-3 py-3">
                      <div className="font-semibold text-slate-900">
                        {row.name}
                      </div>
                      <div className="font-mono text-[11px] text-slate-500">
                        ANS {row.ans_code} • SLA {row.appeal_deadline_days}d
                      </div>
                    </td>
                    <td className="px-3 py-3 text-right tabular-nums">
                      <span
                        className={`inline-flex rounded-sm border px-2 py-0.5 font-mono text-[11px] font-semibold ${
                          highLoss
                            ? "bg-rose-100 text-rose-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {formatBpsToPercent(row.loss_rate_bps)}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-right tabular-nums font-bold text-emerald-700">
                      {formatCentsToBRL(row.retained_cents)}
                    </td>
                    <td className="px-3 py-3 text-right tabular-nums text-slate-700">
                      {formatCentsToBRL(row.total_billed_cents)}
                    </td>
                    <td className="px-3 py-3 text-right tabular-nums text-slate-700">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-slate-400" />
                        {row.avg_processing_days} dias
                      </span>
                    </td>
                    <td className="px-3 py-3 text-center tabular-nums">
                      {row.omitted_guides_count > 0 ? (
                        <span className="inline-flex rounded bg-rose-50 px-2 py-0.5 font-semibold text-rose-700">
                          {row.omitted_guides_count} omissa(s)
                        </span>
                      ) : (
                        <span className="text-slate-400">0</span>
                      )}
                    </td>
                    <td className="px-3 py-3 text-right">
                      <Link
                        href={`/glosas?insurer_id=${row.insurer_id}`}
                        className="inline-flex items-center gap-1 font-medium text-obsidian underline-offset-2 hover:underline"
                      >
                        Auditar ({row.open_glosas_count})
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
