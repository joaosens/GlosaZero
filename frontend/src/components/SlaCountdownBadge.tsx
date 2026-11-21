"use client";

import React from "react";
import { AlertCircle, Clock, ShieldAlert } from "lucide-react";

interface SlaCountdownBadgeProps {
  daysRemaining: number;
  isExpired: boolean;
}

export function SlaCountdownBadge({
  daysRemaining,
  isExpired,
}: SlaCountdownBadgeProps) {
  if (isExpired) {
    return (
      <span className="inline-flex items-center gap-1 rounded-sm border border-obsidian bg-obsidian px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-ice">
        <ShieldAlert className="h-3 w-3" />
        Prescrito ({Math.abs(daysRemaining)}d)
      </span>
    );
  }

  if (daysRemaining <= 5) {
    return (
      <span className="inline-flex items-center gap-1 rounded-sm border border-rose-300/80 bg-rose-50/75 px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-rose-800">
        <AlertCircle className="h-3 w-3" />
        Crítico: {daysRemaining}d
      </span>
    );
  }

  if (daysRemaining <= 15) {
    return (
      <span className="inline-flex items-center gap-1 rounded-sm border border-amber-300/80 bg-amber-50/75 px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-amber-800">
        <Clock className="h-3 w-3" />
        Atenção: {daysRemaining}d
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-emerald-800">
      <Clock className="h-3 w-3" />
      No Prazo: {daysRemaining}d
    </span>
  );
}
