"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  FileCode2,
  Play,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  Wrench,
} from "lucide-react";
import { formatCentsToBRL } from "@/lib/money";

interface SimulatedGuideError {
  id: string;
  guideNumber: string;
  guideType: "SP/SADT" | "ONCOLOGIA / SADT" | "EXAME CARDIOLÓGICO";
  riskLabel: string;
  insurerLabel: string;
  procedureLabel: string;
  tussCode: string;
  ansCode: string;
  errorTitle: string;
  plainExplanation: string;
  erpFixAction: string;
  savedCents: number;
}

const SIMULATED_BATCH_NAME = "lote_hospitalar_spsadt_4091.xml";
const SIMULATED_TOTAL_GUIDES = 42;
const SIMULATED_BATCH_TOTAL_CENTS = 18460000; // R$ 184.600,00 in integer cents

const BARRED_GUIDES: SimulatedGuideError[] = [
  {
    id: "guide-4091882",
    guideNumber: "4091882",
    guideType: "SP/SADT",
    riskLabel: "Risco se enviar assim: Glosa Total (100%)",
    insurerLabel: "Operadora Saúde Vida • ANS 326305",
    procedureLabel: "Ressonância Magnética de Crânio + Angio-RM Arterial",
    tussCode: "41101014",
    ansCode: "1401 / 1705",
    errorTitle: "Código TUSS Incompatível / Ausência de Senha Autorizada",
    plainExplanation:
      "O convênio exige que a guia leve o número da senha pré-autorizada e o código TUSS principal compatível com o contraste. Enviar sem essa trava gera glosa automática de 100% da conta.",
    erpFixAction: "Vincular senha AUT-99281-BR e ajustar TUSS secundário de contraste.",
    savedCents: 485000, // R$ 4.850,00
  },
  {
    id: "guide-4091904",
    guideNumber: "4091904",
    guideType: "ONCOLOGIA / SADT",
    riskLabel: "Risco se enviar assim: Glosa Total (100%)",
    insurerLabel: "Convênio MedPlus • ANS 359017",
    procedureLabel: "Sessão de Infusão Imunobiológica Ambulatorial",
    tussCode: "50000470",
    ansCode: "1006",
    errorTitle: "Carteirinha Vencida na Data da Execução",
    plainExplanation:
      "A carteira 00359017884120009 expirou 4 dias antes do atendimento. Sem atualizar o dígito da nova via emitida pela recepção, a operadora nega o pagamento por falta de cobertura vigente.",
    erpFixAction: "Atualizar carteirinha para via 010 e anexar token de elegibilidade.",
    savedCents: 849000, // R$ 8.490,00
  },
  {
    id: "guide-4091931",
    guideNumber: "4091931",
    guideType: "EXAME CARDIOLÓGICO",
    riskLabel: "Risco se enviar assim: Corte Tarifário",
    insurerLabel: "Operadora Saúde Vida • ANS 326305",
    procedureLabel: "Ecocardiograma Transtorácico com Doppler Colorido",
    tussCode: "40901106",
    ansCode: "1801 / 1205",
    errorTitle: "Tabela TUSS Defasada e CBO Executante Incompatível",
    plainExplanation:
      "O sistema exportou o procedimento com valor unitário abaixo do contrato vigente e CBO de Clínico Geral (225125) em vez de Cardiologista (225120), provocando corte tarifário imediato.",
    erpFixAction: "Corrigir CBO executante para 225120 e aplicar tabela contratada vigente.",
    savedCents: 148000, // R$ 1.480,00
  },
];

const TOTAL_SAVED_CENTS = BARRED_GUIDES.reduce(
  (acc, item) => acc + item.savedCents,
  0
); // 1482000 = R$ 14.820,00
const ANNUAL_PROJECTION_CENTS = TOTAL_SAVED_CENTS * 12; // 17784000 = R$ 177.840,00

const SCAN_STAGES = [
  { threshold: 25, label: "Lendo guias do lote TISS v4.01 e compatibilidade ANS..." },
  { threshold: 55, label: "Validando vigência de carteirinhas e senhas de autorização..." },
  { threshold: 82, label: "Cruzando códigos TUSS, CBO do médico e tabela contratada..." },
  { threshold: 100, label: "Auditoria concluída: 3 guias críticas barradas antes do envio." },
];

type SimulatorPhase = "idle" | "scanning" | "results";

interface ApprovedGuidesSvgProps {
  approvedCount: number;
  barredCount: number;
  fixedCount: number;
  phase: SimulatorPhase;
}

function ApprovedGuidesSvgIllustration({
  approvedCount,
  barredCount,
  fixedCount,
  phase,
}: ApprovedGuidesSvgProps) {
  const allCleared = phase === "results" && barredCount === 0;

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
        <div>
          <span className="block font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
            CONFERÊNCIA PRÉ-ENVIO // AUDITORIA DE GUIAS
          </span>
          <h3 className="font-display text-sm font-bold text-obsidian">
            Fluxo Vetorial de Guias Médicas Aprovadas
          </h3>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums ${
            allCleared
              ? "border-emerald-300/80 bg-emerald-50/75 text-emerald-800"
              : "border-slate-300 bg-zinc-100 text-slate-700"
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-none ${
              allCleared ? "bg-emerald-600" : "bg-obsidian"
            }`}
          />
          {approvedCount}/{SIMULATED_TOTAL_GUIDES} APROVADAS
        </span>
      </div>

      <svg
        viewBox="0 0 680 236"
        className="h-auto w-full"
        role="img"
        aria-label="Ilustração vetorial de guias médicas sendo validadas e aprovadas com selo TISS e hash MD5 antes do envio ao convênio"
      >
        <defs>
          <pattern id="gz-light-grid" width="24" height="24" patternUnits="userSpaceOnUse">
            <path
              d="M 24 0 L 0 0 0 24"
              fill="none"
              stroke="#71717a"
              strokeOpacity="0.09"
              strokeWidth="1"
            />
          </pattern>
        </defs>

        <rect x="0" y="0" width="680" height="236" rx="4" fill="#f8fafc" stroke="#e2e8f0" />
        <rect x="0" y="0" width="680" height="236" rx="4" fill="url(#gz-light-grid)" />

        {/* Left Node: Clinic XML Batch */}
        <g transform="translate(18 28)">
          <rect x="0" y="0" width="142" height="178" rx="4" fill="#ffffff" stroke="#cbd5e1" />
          <rect x="0" y="0" width="142" height="28" rx="2" fill="#f4f4f5" />
          <line x1="0" y1="28" x2="142" y2="28" stroke="#e2e8f0" />
          <text
            x="12"
            y="18"
            fill="#121214"
            fontFamily="'JetBrains Mono', monospace"
            fontSize="10"
            fontWeight="700"
          >
            LOTE ERP #4091
          </text>

          <rect x="12" y="42" width="118" height="24" rx="2" fill="#f8fafc" stroke="#cbd5e1" />
          <text x="20" y="57" fill="#334155" fontFamily="'JetBrains Mono', monospace" fontSize="10">
            SP/SADT • 42 guias
          </text>

          <rect x="12" y="74" width="118" height="24" rx="2" fill="#f8fafc" stroke="#cbd5e1" />
          <text x="20" y="89" fill="#334155" fontFamily="'JetBrains Mono', monospace" fontSize="10">
            TUSS + CBO + Senha
          </text>

          <rect x="12" y="106" width="118" height="24" rx="2" fill="#f8fafc" stroke="#cbd5e1" />
          <text x="20" y="121" fill="#0f172a" fontFamily="'JetBrains Mono', monospace" fontSize="10" fontWeight="700">
            R$ 184.600,00
          </text>

          <text x="12" y="156" fill="#64748b" fontFamily="'JetBrains Mono', monospace" fontSize="9">
            Padrão ANS TISS 4.01
          </text>
        </g>

        {/* Connector Line 1 */}
        <line x1="160" y1="117" x2="210" y2="117" stroke="#121214" strokeWidth="2" strokeDasharray="4 3" />
        <polygon points="208,112 218,117 208,122" fill="#121214" />

        {/* Center Node: GlosaZero Deterministic Audit Gate */}
        <g transform="translate(220 20)">
          <rect x="0" y="0" width="152" height="196" rx="4" fill="#121214" stroke="#71717a" />
          <rect x="0" y="0" width="152" height="3" fill="#e4e4e7" />
          <text
            x="14"
            y="26"
            fill="#fafafa"
            fontFamily="'Space Grotesk', sans-serif"
            fontSize="13"
            fontWeight="700"
          >
            MOTOR GLOSAZERO
          </text>
          <text
            x="14"
            y="43"
            fill="#a1a1aa"
            fontFamily="'JetBrains Mono', monospace"
            fontSize="9"
          >
            FIREWALL PRÉ-ENVIO
          </text>

          {/* Check rows */}
          <rect x="12" y="58" width="128" height="28" rx="2" fill="#18181b" stroke="#71717a" strokeOpacity="0.45" />
          <circle cx="24" cy="72" r="4" fill="#34d399" />
          <text x="34" y="75" fill="#e4e4e7" fontFamily="'JetBrains Mono', monospace" fontSize="9.5">
            Estrutura TISS 4.01
          </text>

          <rect x="12" y="94" width="128" height="28" rx="2" fill="#18181b" stroke="#71717a" strokeOpacity="0.45" />
          <circle cx="24" cy="108" r="4" fill="#34d399" />
          <text x="34" y="111" fill="#e4e4e7" fontFamily="'JetBrains Mono', monospace" fontSize="9.5">
            Vigência &amp; Senha
          </text>

          <rect x="12" y="130" width="128" height="28" rx="2" fill="#18181b" stroke="#71717a" strokeOpacity="0.45" />
          <circle cx="24" cy="144" r="4" fill="#34d399" />
          <text x="34" y="147" fill="#e4e4e7" fontFamily="'JetBrains Mono', monospace" fontSize="9.5">
            Tabela TUSS / CBO
          </text>

          <text x="14" y="180" fill="#a1a1aa" fontFamily="'JetBrains Mono', monospace" fontSize="9">
            MD5 Epílogo Verificado
          </text>
        </g>

        {/* Connector Lines to Approved & Intercepted */}
        <path d="M 372 86 L 418 86" stroke="#059669" strokeWidth="2.2" />
        <polygon points="416,81 426,86 416,91" fill="#059669" />

        <path
          d="M 372 162 L 418 162"
          stroke={allCleared ? "#059669" : "#be123c"}
          strokeWidth="2.2"
          strokeDasharray={allCleared ? undefined : "4 3"}
        />
        <polygon
          points="416,157 426,162 416,167"
          fill={allCleared ? "#059669" : "#be123c"}
        />

        {/* Right Top: Approved Medical Guides */}
        <g transform="translate(428 20)">
          <rect
            x="0"
            y="0"
            width="234"
            height="120"
            rx="4"
            fill="#ffffff"
            stroke="#6ee7b7"
            strokeWidth="1.5"
          />
          <rect x="0" y="0" width="234" height="26" rx="2" fill="#ecfdf5" />
          <line x1="0" y1="26" x2="234" y2="26" stroke="#a7f3d0" />
          <text
            x="12"
            y="17"
            fill="#065f46"
            fontFamily="'JetBrains Mono', monospace"
            fontSize="10"
            fontWeight="700"
          >
            GUIAS MÉDICAS APROVADAS ({approvedCount})
          </text>

          {/* Guide Card 1 */}
          <rect x="12" y="36" width="210" height="32" rx="2" fill="#f8fafc" stroke="#cbd5e1" />
          <text x="20" y="50" fill="#0f172a" fontFamily="'JetBrains Mono', monospace" fontSize="9.5" fontWeight="700">
            GUIA #4091879 • SP/SADT
          </text>
          <text x="20" y="62" fill="#64748b" fontFamily="'JetBrains Mono', monospace" fontSize="8.5">
            TUSS 40901122 • Senha OK
          </text>
          <rect x="148" y="42" width="66" height="18" rx="2" fill="#ecfdf5" stroke="#6ee7b7" />
          <path d="M 154 51 L 158 55 L 164 47" stroke="#065f46" strokeWidth="1.8" fill="none" />
          <text x="168" y="54" fill="#065f46" fontFamily="'JetBrains Mono', monospace" fontSize="8.5" fontWeight="700">
            APROVADA
          </text>

          {/* Guide Card 2 */}
          <rect x="12" y="76" width="210" height="32" rx="2" fill="#f8fafc" stroke="#cbd5e1" />
          <text x="20" y="90" fill="#0f172a" fontFamily="'JetBrains Mono', monospace" fontSize="9.5" fontWeight="700">
            GUIA #4091880 • CONSULTA
          </text>
          <text x="20" y="102" fill="#64748b" fontFamily="'JetBrains Mono', monospace" fontSize="8.5">
            TUSS 10101012 • MD5 Íntegro
          </text>
          <rect x="148" y="82" width="66" height="18" rx="2" fill="#ecfdf5" stroke="#6ee7b7" />
          <path d="M 154 91 L 158 95 L 164 87" stroke="#065f46" strokeWidth="1.8" fill="none" />
          <text x="168" y="94" fill="#065f46" fontFamily="'JetBrains Mono', monospace" fontSize="8.5" fontWeight="700">
            APROVADA
          </text>
        </g>

        {/* Right Bottom: Quarantine / Recovered Status */}
        <g transform="translate(428 150)">
          <rect
            x="0"
            y="0"
            width="234"
            height="66"
            rx="4"
            fill={allCleared ? "#ecfdf5" : "#fff1f2"}
            stroke={allCleared ? "#6ee7b7" : "#fda4af"}
            strokeWidth="1.5"
          />
          <text
            x="12"
            y="22"
            fill={allCleared ? "#065f46" : "#9f1239"}
            fontFamily="'JetBrains Mono', monospace"
            fontSize="10"
            fontWeight="700"
          >
            {phase === "idle"
              ? "QUARENTENA PREVENTIVA (AGUARDANDO)"
              : allCleared
              ? `LOTE 100% BLINDADO (${fixedCount}/3 CORRIGIDAS)`
              : `BARRADAS ANTES DO ENVIO (${barredCount} GUIAS)`}
          </text>
          <text
            x="12"
            y="41"
            fill={allCleared ? "#047857" : "#be123c"}
            fontFamily="'Inter', sans-serif"
            fontSize="11"
            fontWeight="600"
          >
            {phase === "idle"
              ? "Clique para simular varredura do lote"
              : allCleared
              ? "Pronto para protocolo na operadora"
              : "R$ 14.820,00 protegidos contra glosa"}
          </text>
          <text
            x="12"
            y="56"
            fill={allCleared ? "#065f46" : "#881337"}
            fontFamily="'JetBrains Mono', monospace"
            fontSize="9"
          >
            {fixedCount > 0 && !allCleared
              ? `${fixedCount} guia(s) já corrigida(s) para reenvio`
              : "Zero envio cego ao portal do convênio"}
          </text>
        </g>
      </svg>
    </div>
  );
}

export function TissAuditSimulator() {
  const [phase, setPhase] = useState<SimulatorPhase>("idle");
  const [progress, setProgress] = useState(0);
  const [fixedIds, setFixedIds] = useState<Record<string, boolean>>({});
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearInterval(timerRef.current);
      }
    };
  }, []);

  const currentStage =
    SCAN_STAGES.find((stage) => progress <= stage.threshold) ||
    SCAN_STAGES[SCAN_STAGES.length - 1];

  const fixedCount = Object.values(fixedIds).filter(Boolean).length;
  const barredRemainingCount =
    phase === "results" ? BARRED_GUIDES.length - fixedCount : 0;
  const approvedCount =
    phase === "results"
      ? SIMULATED_TOTAL_GUIDES - barredRemainingCount
      : SIMULATED_TOTAL_GUIDES - BARRED_GUIDES.length;

  function startSimulation() {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
    }
    setFixedIds({});
    setProgress(8);
    setPhase("scanning");

    let current = 8;
    timerRef.current = window.setInterval(() => {
      current += 12;
      if (current >= 100) {
        if (timerRef.current !== null) {
          window.clearInterval(timerRef.current);
          timerRef.current = null;
        }
        setProgress(100);
        setPhase("results");
        return;
      }
      setProgress(current);
    }, 150);
  }

  function resetSimulation() {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    setProgress(0);
    setFixedIds({});
    setPhase("idle");
  }

  function toggleGuideFix(guideId: string) {
    setFixedIds((prev) => ({
      ...prev,
      [guideId]: !prev[guideId],
    }));
  }

  function fixAllGuides() {
    const next: Record<string, boolean> = {};
    for (const guide of BARRED_GUIDES) {
      next[guide.id] = true;
    }
    setFixedIds(next);
  }

  return (
    <section
      id="simulador-auditoria-tiss"
      className="rounded-md border border-slate-200 bg-white shadow-xs"
    >
      {/* Top Technical Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-zinc-100/80 px-5 py-3">
        <div className="flex items-center gap-2.5">
          <span className="rounded-sm bg-obsidian px-2 py-0.5 font-mono text-[10px] font-bold uppercase tracking-wider text-ice">
            PREVIEW INTERATIVO
          </span>
          <h2 className="font-display text-base font-bold text-obsidian">
            Simulador de Auditoria TISS (Barreira Pré-Envio)
          </h2>
        </div>
        <span className="font-mono text-[11px] text-slate-600">
          Lote modelo: <strong className="text-obsidian">{SIMULATED_BATCH_NAME}</strong> •{" "}
          {SIMULATED_TOTAL_GUIDES} guias ({formatCentsToBRL(SIMULATED_BATCH_TOTAL_CENTS)})
        </span>
      </div>

      <div className="p-5 sm:p-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Column: Action Trigger + Progress + SVG Vector Pipeline */}
          <div className="space-y-4 lg:col-span-5">
            <div className="rounded-md border border-slate-200 bg-slate-50 p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Teste em 1 clique sem cadastrar cartão
              </p>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-700">
                Simule a auditoria automática de um lote hospitalar real antes do
                protocolo no portal do convênio. Veja na hora quais guias seriam
                glosadas e quanto dinheiro sua clínica salva antes de enviar.
              </p>

              <div className="mt-4 flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  onClick={startSimulation}
                  disabled={phase === "scanning"}
                  className="inline-flex items-center gap-2 rounded-md bg-obsidian px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-ice transition hover:bg-graphite disabled:opacity-60"
                >
                  {phase === "scanning" ? (
                    <>
                      <FileCode2 className="h-4 w-4 animate-pulse" />
                      Auditando Lote TISS...
                    </>
                  ) : (
                    <>
                      <UploadCloud className="h-4 w-4" />
                      Fazer Upload Fictício de Lote
                    </>
                  )}
                </button>

                {phase !== "idle" && (
                  <button
                    type="button"
                    onClick={resetSimulation}
                    className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2.5 text-xs font-semibold text-slate-700 hover:bg-zinc-100"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Reiniciar
                  </button>
                )}
              </div>

              {/* Scanning Progress Bar */}
              {(phase === "scanning" || phase === "results") && (
                <div className="mt-4 rounded-md border border-slate-200 bg-white p-3.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {currentStage.label}
                    </span>
                    <span className="font-mono font-bold tabular-nums text-obsidian">
                      {progress}%
                    </span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-sm bg-zinc-200">
                    <div
                      className={`h-full transition-all duration-150 ${
                        phase === "results" ? "bg-emerald-600" : "bg-obsidian"
                      }`}
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                </div>
              )}
            </div>

            <ApprovedGuidesSvgIllustration
              approvedCount={approvedCount}
              barredCount={barredRemainingCount}
              fixedCount={fixedCount}
              phase={phase}
            />
          </div>

          {/* Right Column: Barred Guides Results & Financial Urgency CTA */}
          <div className="space-y-4 lg:col-span-7">
            {phase === "idle" && (
              <div className="flex h-full flex-col justify-between rounded-md border border-dashed border-slate-300 bg-slate-50/70 p-6">
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-sm border border-amber-300/80 bg-amber-50/75 px-2.5 py-1 font-mono text-[11px] font-semibold text-amber-800">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    PRONTO PARA VARREDURA TISS
                  </span>
                  <h3 className="mt-3 font-display text-lg font-bold text-obsidian">
                    Por que clínicas perdem de 5% a 12% do faturamento na entrega do XML?
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    Erros simples no XML — como carteirinha vencida, ausência de senha
                    autorizada ou CBO incompatível com o procedimento TUSS — só
                    aparecem 30 a 45 dias depois no demonstrativo de glosa.
                  </p>

                  <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <div className="rounded-md border border-slate-200 bg-white p-3">
                      <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">
                        1. Trava TUSS &amp; CBO
                      </span>
                      <p className="mt-1 text-xs font-medium text-slate-800">
                        Barra códigos incompatíveis e tabelas defasadas antes do envio.
                      </p>
                    </div>
                    <div className="rounded-md border border-slate-200 bg-white p-3">
                      <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">
                        2. Elegibilidade &amp; Senha
                      </span>
                      <p className="mt-1 text-xs font-medium text-slate-800">
                        Detecta carteirinha vencida e guia sem senha de autorização.
                      </p>
                    </div>
                    <div className="rounded-md border border-slate-200 bg-white p-3">
                      <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">
                        3. Economia Imediata
                      </span>
                      <p className="mt-1 text-xs font-medium text-slate-800">
                        Mostra em R$ exatos o caixa protegido antes de protocolar.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
                  <span className="text-xs text-slate-500">
                    Clique no botão ao lado para rodar a auditoria simulada agora.
                  </span>
                  <button
                    type="button"
                    onClick={startSimulation}
                    className="inline-flex items-center gap-1.5 rounded-md border border-obsidian bg-white px-3.5 py-2 text-xs font-bold text-obsidian hover:bg-zinc-100"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Executar Simulação TISS
                  </button>
                </div>
              </div>
            )}

            {phase === "scanning" && (
              <div className="flex h-full min-h-[340px] flex-col items-center justify-center rounded-md border border-slate-200 bg-slate-50 p-6 text-center">
                <div className="rounded-md border border-slate-300 bg-white p-4">
                  <FileCode2 className="mx-auto h-8 w-8 animate-pulse text-obsidian" />
                </div>
                <h3 className="mt-4 font-display text-base font-bold text-obsidian">
                  Escaneando 42 guias médicas do lote {SIMULATED_BATCH_NAME}...
                </h3>
                <p className="mt-1 font-mono text-xs text-slate-600">
                  {currentStage.label}
                </p>
                <div className="mt-5 grid w-full max-w-md grid-cols-3 gap-2 font-mono text-[11px]">
                  <div className="rounded-sm border border-slate-200 bg-white px-2.5 py-2 text-slate-700">
                    XML: v4.01.00
                  </div>
                  <div className="rounded-sm border border-slate-200 bg-white px-2.5 py-2 text-slate-700">
                    ANS: 326305 / 359017
                  </div>
                  <div className="rounded-sm border border-slate-200 bg-white px-2.5 py-2 text-slate-700">
                    {progress}% concluído
                  </div>
                </div>
              </div>
            )}

            {phase === "results" && (
              <div className="space-y-4">
                {/* Summary Bar: Money Saved Before Sending */}
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-emerald-300/80 bg-emerald-50/75 p-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="h-5 w-5 text-emerald-800" />
                      <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-800">
                        ECONOMIA GERADA ANTES DO ENVIO AO CONVÊNIO
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-emerald-900">
                      39 guias aprovadas imediatamente •{" "}
                      <strong>3 guias críticas barradas</strong> para correção em 1 clique.
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="block font-mono text-2xl font-bold tabular-nums text-emerald-900">
                      {formatCentsToBRL(TOTAL_SAVED_CENTS)}
                    </span>
                    <span className="font-mono text-[11px] font-semibold text-emerald-800">
                      Projeção anual (1 lote/mês): {formatCentsToBRL(ANNUAL_PROJECTION_CENTS)}
                    </span>
                  </div>
                </div>

                {/* Action Header for Billing Coordinator */}
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-700">
                    Guias interceptadas pela auditoria preventiva ({barredRemainingCount}{" "}
                    pendente(s) de ajuste):
                  </span>
                  {barredRemainingCount > 0 && (
                    <button
                      type="button"
                      onClick={fixAllGuides}
                      className="inline-flex items-center gap-1.5 rounded-md border border-obsidian bg-white px-3 py-1.5 text-xs font-semibold text-obsidian hover:bg-zinc-100"
                    >
                      <Wrench className="h-3.5 w-3.5" />
                      Corrigir Todas as 3 Guias e Liberar Lote
                    </button>
                  )}
                </div>

                {/* 3 Barred Medical Guides */}
                <div className="space-y-3">
                  {BARRED_GUIDES.map((guide) => {
                    const isFixed = Boolean(fixedIds[guide.id]);
                    return (
                      <div
                        key={guide.id}
                        className={`rounded-md border p-4 transition-colors ${
                          isFixed
                            ? "border-emerald-300/80 bg-emerald-50/40"
                            : "border-rose-300/80 bg-rose-50/40"
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span
                                className={`inline-flex items-center gap-1 rounded-sm border px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                                  isFixed
                                    ? "border-emerald-300/80 bg-emerald-50/75 text-emerald-800"
                                    : "border-rose-300/80 bg-rose-50/75 text-rose-800"
                                }`}
                              >
                                {isFixed ? (
                                  <>
                                    <CheckCircle2 className="h-3 w-3" />
                                    CORRIGIDA • PRONTA PARA ENVIO
                                  </>
                                ) : (
                                  <>
                                    <AlertOctagon className="h-3 w-3" />
                                    BARRADA PREVENTIVAMENTE
                                  </>
                                )}
                              </span>
                              <span className="rounded-sm bg-obsidian px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-ice">
                                GUIA #{guide.guideNumber}
                              </span>
                              <span className="font-mono text-[11px] font-semibold text-slate-600">
                                TUSS {guide.tussCode} • ANS {guide.ansCode}
                              </span>
                            </div>

                            <h4 className="mt-2 font-display text-sm font-bold text-obsidian">
                              {guide.errorTitle}
                            </h4>
                            <p className="mt-0.5 text-xs font-medium text-slate-700">
                              {guide.procedureLabel} ({guide.insurerLabel})
                            </p>
                            {!isFixed && (
                              <span className="mt-1.5 inline-block rounded-sm border border-rose-300/80 bg-white px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-800">
                                {guide.riskLabel}
                              </span>
                            )}
                            <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                              {guide.plainExplanation}
                            </p>

                            <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2.5">
                              <span className="text-xs font-medium text-slate-700">
                                <strong className="text-obsidian">Como corrigir:</strong>{" "}
                                {guide.erpFixAction}
                              </span>
                              <button
                                type="button"
                                onClick={() => toggleGuideFix(guide.id)}
                                className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-xs font-semibold transition ${
                                  isFixed
                                    ? "border-emerald-300/80 bg-white text-emerald-800 hover:bg-emerald-50"
                                    : "border-obsidian bg-obsidian text-ice hover:bg-graphite"
                                }`}
                              >
                                {isFixed ? "Desfazer correção" : "Aplicar correção sugerida"}
                              </button>
                            </div>
                          </div>

                          <div className="shrink-0 text-right">
                            <span className="block font-mono text-[10px] font-semibold uppercase text-slate-500">
                              Glosa Evitada
                            </span>
                            <span className="font-mono text-base font-bold tabular-nums text-emerald-800">
                              {formatCentsToBRL(guide.savedCents)}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Financial Urgency Conversion Banner */}
                <div className="rounded-md border border-obsidian bg-obsidian p-4 text-ice">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="max-w-xl">
                      <span className="inline-flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-widest text-amber-300">
                        <Sparkles className="h-3.5 w-3.5" />
                        FECHAMENTO DA COMPETÊNCIA • PROTEÇÃO DE CAIXA
                      </span>
                      <h4 className="mt-1 font-display text-base font-bold text-ice">
                        {barredRemainingCount === 0
                          ? "3/3 guias corrigidas neste exemplo. Faça o mesmo no lote real da sua clínica antes do fechamento!"
                          : "Não protocole seu próximo XML no convênio sem passar pelo GlosaZero"}
                      </h4>
                      <p className="mt-1 text-xs text-silver/80">
                        Neste lote de exemplo você evitou{" "}
                        <strong className="font-mono text-emerald-300">
                          {formatCentsToBRL(TOTAL_SAVED_CENTS)}
                        </strong>{" "}
                        em glosas administrativas (até{" "}
                        <strong className="font-mono text-ice">
                          {formatCentsToBRL(ANNUAL_PROJECTION_CENTS)}/ano
                        </strong>
                        ). Crie sua conta gratuita agora para blindar suas guias antes
                        do corte do faturamento mensal.
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2.5">
                      <Link
                        href={`/register?saved_cents=${TOTAL_SAVED_CENTS}&guides=${BARRED_GUIDES.length}`}
                        className="inline-flex items-center gap-1.5 rounded-md bg-ice px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver"
                      >
                        Criar Conta e Salvar {formatCentsToBRL(TOTAL_SAVED_CENTS)}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                      <Link
                        href="/login"
                        className="inline-flex items-center gap-1.5 rounded-md border border-steel/60 bg-graphite px-3.5 py-2.5 text-xs font-semibold text-ice transition hover:border-silver"
                      >
                        Acessar Painel
                      </Link>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
