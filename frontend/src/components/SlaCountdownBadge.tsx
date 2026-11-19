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
      <span className="inline-flex items-center gap-1 rounded-full border border-slate-800 bg-slate-900 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-white">
        <ShieldAlert className="h-3 w-3" />
        Prescrito ({Math.abs(daysRemaining)}d)
      </span>
    );
  }

  if (daysRemaining <= 5) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-rose-700">
        <AlertCircle className="h-3 w-3" />
        Crítico: {daysRemaining}d
      </span>
    );
  }

  if (daysRemaining <= 15) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-amber-800">
        <Clock className="h-3 w-3" />
        Atenção: {daysRemaining}d
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-emerald-700">
      <Clock className="h-3 w-3" />
      No Prazo: {daysRemaining}d
    </span>
  );
}
