"use client";

import React, { useEffect, useState } from "react";
import { FileText, X } from "lucide-react";
import { GlosaItem } from "@/lib/api";
import { formatCentsToBRL, formatIsoDateBR } from "@/lib/money";
import { SlaCountdownBadge } from "./SlaCountdownBadge";

interface AppealJustificationModalProps {
  glosa: GlosaItem | null;
  onClose: () => void;
  onSave: (glosaId: number, justification: string) => Promise<void>;
}

export function AppealJustificationModal({
  glosa,
  onClose,
  onSave,
}: AppealJustificationModalProps) {
  const [text, setText] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (glosa) {
      setText(glosa.custom_justification);
      setError(null);
    }
  }, [glosa]);

  if (!glosa) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!glosa) return;
    if (text.trim().length < 10) {
      setError("A justificativa técnica deve ter pelo menos 10 caracteres.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await onSave(glosa.id, text.trim());
      onClose();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro ao salvar justificativa."
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/70 p-4 backdrop-blur-xs">
      <div className="w-full max-w-2xl rounded-md border border-slate-300 bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-sm border border-slate-300 bg-zinc-100 text-obsidian">
              <FileText className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900">
                Revisão Técnica de Justificativa — Tabela 38 ANS
              </h3>
              <p className="text-xs text-slate-500">
                Guia{" "}
                <span className="font-mono font-semibold tabular-nums text-slate-700">
                  {glosa.provider_guide_number}
                </span>{" "}
                • {glosa.insurer_name} (ANS {glosa.insurer_ans_code})
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1.5 text-slate-400 hover:bg-zinc-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-6">
          <div className="grid grid-cols-2 gap-3 rounded-md border border-slate-200 bg-zinc-100/70 p-3.5 text-xs sm:grid-cols-4">
            <div>
              <span className="text-slate-500">Código ANS / Tipo</span>
              <p className="mt-0.5 font-mono font-semibold tabular-nums text-slate-900">
                {glosa.ans_glosa_code}
              </p>
            </div>
            <div>
              <span className="text-slate-500">TUSS / Senha</span>
              <p className="mt-0.5 font-mono font-semibold tabular-nums text-slate-900">
                {glosa.tuss_code}
              </p>
              <p className="font-mono text-[11px] text-slate-500">
                {glosa.authorization_password || "Sem senha"}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Prazo Fatal SLA</span>
              <div className="mt-1">
                <SlaCountdownBadge
                  daysRemaining={glosa.days_remaining}
                  isExpired={glosa.is_expired}
                />
              </div>
              <p className="mt-0.5 font-mono text-[11px] tabular-nums text-slate-500">
                {formatIsoDateBR(glosa.deadline_date)}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Valor Glosado</span>
              <p className="mt-0.5 font-mono text-sm font-bold tabular-nums text-rose-700">
                {formatCentsToBRL(glosa.glosa_cents)}
              </p>
              <p className="font-mono text-[11px] tabular-nums text-slate-500">
                Cobrado {formatCentsToBRL(glosa.billed_cents)}
              </p>
            </div>
          </div>

          <div>
            <p className="mb-1 text-xs font-medium text-slate-600">
              Motivo identificado:{" "}
              <span className="font-semibold text-slate-900">
                {glosa.ans_glosa_description}
              </span>
            </p>
            <label
              htmlFor="justification-textarea"
              className="mt-2 block text-xs font-semibold uppercase tracking-wide text-slate-700"
            >
              Texto da Justificativa no XML TISS &amp; Dossiê PDF
            </label>
            <textarea
              id="justification-textarea"
              rows={6}
              value={text}
              onChange={(e) => setText(e.target.value)}
              className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-3.5 py-2.5 text-sm leading-relaxed text-slate-900 focus:border-obsidian focus:outline-none focus:ring-1 focus:ring-obsidian"
            />
          </div>

          {error && (
            <p className="rounded-md border border-rose-300/80 bg-rose-50/75 px-3 py-2 text-xs font-medium text-rose-800">
              {error}
            </p>
          )}

          <div className="flex items-center justify-end gap-2.5 border-t border-slate-200 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-zinc-100"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-md bg-obsidian px-4 py-2 text-sm font-semibold text-ice transition hover:bg-graphite disabled:opacity-60"
            >
              {saving ? "Salvando..." : "Salvar Justificativa"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
