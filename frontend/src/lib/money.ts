/**
 * Pure integer arithmetic money and basis-points formatters (zero floats).
 */

export function formatCentsToBRL(cents: number): string {
  const safeCents = Math.trunc(cents);
  const sign = safeCents < 0 ? "-" : "";
  const absCents = Math.abs(safeCents);
  const reais = Math.floor(absCents / 100);
  const centavos = absCents % 100;
  const reaisFormatted = reais
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const centavosStr = centavos.toString().padStart(2, "0");
  return `${sign}R$ ${reaisFormatted},${centavosStr}`;
}

export function formatBpsToPercent(bps: number): string {
  const safeBps = Math.trunc(bps);
  const sign = safeBps < 0 ? "-" : "";
  const absBps = Math.abs(safeBps);
  const whole = Math.floor(absBps / 100);
  const frac = (absBps % 100).toString().padStart(2, "0");
  return `${sign}${whole},${frac}%`;
}

export function parseBRLToCents(raw: string): number {
  const cleaned = raw.replace(/[^\d.,-]/g, "").trim();
  if (!cleaned) {
    return 0;
  }
  const negative = cleaned.startsWith("-");
  const unsigned = cleaned.replace(/-/g, "");
  let integerPart = "0";
  let decimalPart = "00";

  const lastComma = unsigned.lastIndexOf(",");
  const lastDot = unsigned.lastIndexOf(".");
  if (lastComma > lastDot) {
    integerPart = unsigned.slice(0, lastComma).replace(/[.,]/g, "") || "0";
    decimalPart = unsigned.slice(lastComma + 1).replace(/\D/g, "");
  } else if (lastDot > lastComma && unsigned.slice(lastDot + 1).length <= 2) {
    integerPart = unsigned.slice(0, lastDot).replace(/[.,]/g, "") || "0";
    decimalPart = unsigned.slice(lastDot + 1).replace(/\D/g, "");
  } else {
    integerPart = unsigned.replace(/[.,]/g, "") || "0";
    decimalPart = "00";
  }

  const paddedDecimal = (decimalPart + "00").slice(0, 2);
  const total = Number.parseInt(integerPart, 10) * 100 + Number.parseInt(paddedDecimal, 10);
  return negative ? -total : total;
}

export function formatIsoDateBR(iso: string): string {
  const parts = iso.slice(0, 10).split("-");
  if (parts.length !== 3) {
    return iso;
  }
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}
