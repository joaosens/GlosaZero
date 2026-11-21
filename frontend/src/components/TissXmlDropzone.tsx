"use client";

import React, { useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, FileCode2, UploadCloud } from "lucide-react";

export type ExpectedTissRole = "BILLING" | "RETURN";

interface InspectionResult {
  validMensagemTiss: boolean;
  detectedRole: "BILLING" | "RETURN" | "UNKNOWN";
  ansCode: string | null;
  identifier: string | null;
  warningMessage: string | null;
}

interface TissXmlDropzoneProps {
  expectedRole: ExpectedTissRole;
  title: string;
  subtitle: string;
  selectedFile: File | null;
  onFileSelected: (file: File | null, isRoleMismatch: boolean) => void;
  disabled?: boolean;
}

async function inspectTissHead(
  file: File,
  expectedRole: ExpectedTissRole
): Promise<InspectionResult> {
  const buffer = await file.slice(0, 8192).arrayBuffer();
  const headText = new TextDecoder("iso-8859-1").decode(buffer);

  const validMensagemTiss = /<(?:\w+:)?mensagemTISS\b/i.test(headText);
  const hasLoteGuias = /<(?:\w+:)?loteGuias\b/i.test(headText);
  const hasDemonstrativo = /<(?:\w+:)?demonstrativoAnaliseConta\b/i.test(headText);

  let detectedRole: "BILLING" | "RETURN" | "UNKNOWN" = "UNKNOWN";
  if (hasLoteGuias) detectedRole = "BILLING";
  else if (hasDemonstrativo) detectedRole = "RETURN";

  const ansMatch = headText.match(/<(?:\w+:)?registroANS>(\d{6})<\/(?:\w+:)?registroANS>/i);
  const loteMatch = headText.match(/<(?:\w+:)?numeroLote>([^<]+)<\/(?:\w+:)?numeroLote>/i);
  const demoMatch = headText.match(
    /<(?:\w+:)?numeroDemonstrativo>([^<]+)<\/(?:\w+:)?numeroDemonstrativo>/i
  );

  let warningMessage: string | null = null;
  if (!validMensagemTiss) {
    warningMessage =
      "O arquivo não parece conter a raiz padrão TISS <mensagemTISS>. Verifique se é um XML TISS válido.";
  } else if (expectedRole === "BILLING" && detectedRole === "RETURN") {
    warningMessage =
      "Arquivo invertido: você selecionou um Demonstrativo de Retorno (demonstrativoAnaliseConta) no passo de Envio (loteGuias).";
  } else if (expectedRole === "RETURN" && detectedRole === "BILLING") {
    warningMessage =
      "Arquivo invertido: você selecionou um Lote de Envio (loteGuias) no passo de Retorno (demonstrativoAnaliseConta).";
  }

  return {
    validMensagemTiss,
    detectedRole,
    ansCode: ansMatch ? ansMatch[1] : null,
    identifier: loteMatch ? loteMatch[1] : demoMatch ? demoMatch[1] : null,
    warningMessage,
  };
}

export function TissXmlDropzone({
  expectedRole,
  title,
  subtitle,
  selectedFile,
  onFileSelected,
  disabled = false,
}: TissXmlDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [inspection, setInspection] = useState<InspectionResult | null>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    const file = files[0];
    const res = await inspectTissHead(file, expectedRole);
    setInspection(res);
    const mismatch = Boolean(res.warningMessage);
    onFileSelected(file, mismatch);
  }

  const hasWarning = Boolean(inspection?.warningMessage);
  const isOk = Boolean(selectedFile && inspection && !hasWarning);

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        if (!disabled) void handleFiles(e.dataTransfer.files);
      }}
      onClick={() => {
        if (!disabled) inputRef.current?.click();
      }}
      className={`cursor-pointer rounded-md border-2 border-dashed p-5 transition-colors ${
        hasWarning
          ? "border-rose-400/80 bg-rose-50/75"
          : isOk
            ? "border-emerald-400/80 bg-emerald-50/60"
            : dragging
              ? "border-obsidian bg-zinc-100"
              : "border-slate-300 bg-white hover:border-obsidian hover:bg-zinc-100/60"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".xml,text/xml,application/xml"
        className="hidden"
        disabled={disabled}
        onChange={(e) => void handleFiles(e.target.files)}
      />

      <div className="flex items-start gap-3.5">
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-sm ${
            hasWarning
              ? "bg-rose-100 text-rose-700"
              : isOk
                ? "bg-emerald-100 text-emerald-700"
                : "border border-slate-300 bg-zinc-100 text-obsidian"
          }`}
        >
          {hasWarning ? (
            <AlertTriangle className="h-5 w-5" />
          ) : isOk ? (
            <CheckCircle2 className="h-5 w-5" />
          ) : (
            <UploadCloud className="h-5 w-5" />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-slate-900">{title}</p>
          <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>

          {selectedFile ? (
            <div className="mt-3 rounded-sm border border-slate-200 bg-white/95 px-3 py-2 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 truncate font-mono font-medium text-obsidian">
                  <FileCode2 className="h-3.5 w-3.5 shrink-0 text-obsidian" />
                  <span className="truncate">{selectedFile.name}</span>
                </span>
                <span className="shrink-0 font-mono tabular-nums text-slate-500">
                  {Math.ceil(selectedFile.size / 1024)} KB
                </span>
              </div>

              {inspection && (
                <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono tabular-nums">
                    Tipo:{" "}
                    {inspection.detectedRole === "BILLING"
                      ? "loteGuias"
                      : inspection.detectedRole === "RETURN"
                        ? "demonstrativoAnaliseConta"
                        : "Não identificado"}
                  </span>
                  {inspection.ansCode && (
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono tabular-nums">
                      ANS {inspection.ansCode}
                    </span>
                  )}
                  {inspection.identifier && (
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono tabular-nums">
                      {inspection.identifier}
                    </span>
                  )}
                </div>
              )}
            </div>
          ) : (
            <p className="mt-3 font-mono text-xs font-medium text-obsidian">
              Clique para selecionar ou arraste o arquivo XML aqui
            </p>
          )}

          {inspection?.warningMessage && (
            <div className="mt-2.5 flex items-start gap-2 rounded-sm border border-rose-300/80 bg-rose-50/75 px-3 py-2 text-xs font-medium text-rose-800">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{inspection.warningMessage}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
