export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const TOKEN_STORAGE_KEY = "glosazero_jwt_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") {
    return;
  }
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export interface PaywallDetail {
  code?: string;
  message?: string;
  tenant_id?: string;
  plan_tier?: string;
  upgrade_price_cents?: number;
  pix_copy_paste?: string;
}

export class PaywallError extends Error {
  status: number;
  detail: PaywallDetail;

  constructor(detail: PaywallDetail) {
    super(detail.message || "Plano PRO necessário para exportação completa.");
    this.name = "PaywallError";
    this.status = 402;
    this.detail = detail;
  }
}

export interface AuthUserSummary {
  id: number | null;
  email: string | null;
  full_name: string | null;
}

export interface AuthTenantSummary {
  id: string;
  name: string;
  plan_tier: string;
  subscription_status: string;
  upgrade_price_cents: number;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: "bearer";
  user: AuthUserSummary;
  tenant: AuthTenantSummary;
}

export interface AuthMeResponse {
  is_authenticated: boolean;
  user: AuthUserSummary;
  tenant: AuthTenantSummary;
}

export interface BillingCheckoutResponse {
  tenant_id: string;
  plan_tier: string;
  upgrade_price_cents: number;
  txid: string;
  pix_copy_paste: string;
  stripe_session_id: string;
}

export interface Insurer {
  id: number;
  ans_code: string;
  name: string;
  cnpj: string;
  appeal_deadline_days: number;
  created_at: string;
}

export interface TussRule {
  id: number;
  insurer_id: number;
  tuss_code: string;
  description: string;
  agreed_unit_cents: number;
}

export interface TussImportResult {
  insurer_id: number;
  imported_count: number;
  updated_count: number;
}

export interface BillingUploadResponse {
  batch_id: number;
  insurer_id: number;
  insurer_name: string;
  ans_code: string;
  batch_number: string;
  guide_type: string;
  tiss_version: string;
  guides_imported: number;
  total_billed_cents: number;
  encoding: string;
  already_imported: boolean;
}

export interface ReturnUploadResponse {
  insurer_id: number;
  insurer_name: string;
  ans_code: string;
  return_protocol: string;
  statement_date: string;
  deadline_date: string;
  tiss_version: string;
  matched_guides_count: number;
  paid_full_count: number;
  explicit_count: number;
  omitted_guides_count: number;
  tuss_underpayment_count: number;
  new_glosas_created: number;
  existing_glosas_skipped: number;
  total_glosa_cents: number;
  encoding: string;
}

export interface SampleFileInfo {
  filename: string;
  kind: "BILLING_XML" | "RETURN_XML" | "TUSS_CSV";
  encoding: string;
  size_bytes: number;
  description: string;
}

export interface DashboardInsurerBreakdown {
  insurer_id: number;
  ans_code: string;
  name: string;
  appeal_deadline_days: number;
  total_billed_cents: number;
  open_glosa_cents: number;
  recovered_cents: number;
  glosa_rate_bps: number;
  omitted_guides_count: number;
  open_glosa_count: number;
}

export interface InsurerGlosaRankingItem {
  rank: number;
  insurer_id: number;
  ans_code: string;
  name: string;
  appeal_deadline_days: number;
  total_billed_cents: number;
  total_glosa_cents: number;
  retained_cents: number;
  recovered_cents: number;
  loss_rate_bps: number;
  avg_processing_days: number;
  open_glosas_count: number;
  omitted_guides_count: number;
}

export interface DashboardTopReason {
  ans_glosa_code: string;
  ans_glosa_description: string;
  glosa_category: string;
  items_count: number;
  total_glosa_cents: number;
}

export interface DashboardData {
  total_billed_cents: number;
  total_open_glosa_cents: number;
  total_in_appeal_cents: number;
  total_recovered_cents: number;
  urgent_7d_cents: number;
  urgent_7d_count: number;
  omitted_guides_count: number;
  omitted_guides_cents: number;
  global_glosa_rate_bps: number;
  open_glosa_count: number;
  insurer_breakdown: DashboardInsurerBreakdown[];
  insurer_ranking: InsurerGlosaRankingItem[];
  top_reasons: DashboardTopReason[];
}

export type GlosaCategory =
  | "EXPLICIT_ANS_CODE"
  | "OMITTED_GUIDE"
  | "TUSS_UNDERPAYMENT";

export type GlosaStatus = "OPEN" | "IN_APPEAL_BATCH" | "RECOVERED" | "WRITTEN_OFF";

export interface GlosaItem {
  id: number;
  insurer_id: number;
  insurer_name: string;
  insurer_ans_code: string;
  guide_id: number;
  billed_item_id: number | null;
  provider_guide_number: string;
  insurer_guide_number: string | null;
  authorization_password: string | null;
  beneficiary_name: string;
  beneficiary_card: string;
  execution_date: string;
  tuss_code: string;
  procedure_description: string;
  batch_number: string;
  return_protocol: string;
  statement_date: string;
  deadline_date: string;
  days_remaining: number;
  is_expired: boolean;
  priority_score: number;
  glosa_category: GlosaCategory;
  ans_glosa_code: string;
  ans_glosa_description: string;
  reversibility_tier: "ALTA" | "MEDIA" | "BAIXA";
  billed_cents: number;
  paid_cents: number;
  glosa_cents: number;
  custom_justification: string;
  status: GlosaStatus;
  appeal_batch_id: number | null;
}

export interface AppealBatch {
  id: number;
  insurer_id: number;
  insurer_name: string;
  insurer_ans_code: string;
  appeal_lot_number: number;
  origin_protocol_number: string;
  items_count: number;
  total_appealed_cents: number;
  tiss_epilogo_hash: string;
  status: "GENERATED" | "SUBMITTED" | "PARTIALLY_PAID" | "PAID";
  created_at: string;
}

function buildHeaders(initHeaders?: HeadersInit): Headers {
  const headers = new Headers(initHeaders);
  const token = getStoredToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  return headers;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: buildHeaders(init?.headers),
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Erro HTTP ${res.status}`;
    try {
      const payload = (await res.json()) as { detail?: unknown };
      if (res.status === 402 && payload.detail && typeof payload.detail === "object") {
        throw new PaywallError(payload.detail as PaywallDetail);
      }
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      } else if (payload.detail && typeof payload.detail === "object") {
        const obj = payload.detail as { message?: string };
        if (obj.message) {
          detail = obj.message;
        }
      }
    } catch (err) {
      if (err instanceof PaywallError) {
        throw err;
      }
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export async function downloadProtectedFile(
  path: string,
  fallbackFilename: string
): Promise<void> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: buildHeaders(),
    cache: "no-store",
  });
  if (!res.ok) {
    if (res.status === 402) {
      let detailObj: PaywallDetail = {
        code: "PAYWALL_FREE_TIER_LIMIT",
        message: "Recurso exclusivo do plano PRO.",
      };
      try {
        const body = (await res.json()) as { detail?: PaywallDetail };
        if (body.detail && typeof body.detail === "object") {
          detailObj = body.detail;
        }
      } catch {
        // ignore JSON parse failure
      }
      throw new PaywallError(detailObj);
    }
    let msg = `Falha na exportação (HTTP ${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (typeof body.detail === "string") {
        msg = body.detail;
      }
    } catch {
      // ignore non-json
    }
    throw new Error(msg);
  }

  const blob = await res.blob();
  const disp = res.headers.get("Content-Disposition") || "";
  const match = /filename="?([^"]+)"?/i.exec(disp);
  const filename = match?.[1] || fallbackFilename;

  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export async function fetchAuthMe(): Promise<AuthMeResponse> {
  return requestJson<AuthMeResponse>("/api/auth/me");
}

export async function loginAccount(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const res = await requestJson<AuthTokenResponse>("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  setStoredToken(res.access_token);
  return res;
}

export async function registerAccount(payload: {
  email: string;
  password: string;
  full_name: string;
  company_name: string;
}): Promise<AuthTokenResponse> {
  const res = await requestJson<AuthTokenResponse>("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  setStoredToken(res.access_token);
  return res;
}

export async function demoQuickLogin(
  resetToFree: boolean = false
): Promise<AuthTokenResponse> {
  const res = await requestJson<AuthTokenResponse>("/api/auth/demo-login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reset_to_free: resetToFree }),
  });
  setStoredToken(res.access_token);
  return res;
}

export async function createBillingCheckout(): Promise<BillingCheckoutResponse> {
  return requestJson<BillingCheckoutResponse>("/api/billing/checkout", {
    method: "POST",
  });
}

export async function demoConfirmPayment(
  provider: "PIX" | "STRIPE"
): Promise<{ status: string; plan_tier: string; subscription_status: string }> {
  return requestJson("/api/billing/demo-confirm-payment", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider }),
  });
}

export async function fetchDashboard(): Promise<DashboardData> {
  return requestJson<DashboardData>("/api/dashboard");
}

export async function fetchInsurerRanking(): Promise<InsurerGlosaRankingItem[]> {
  return requestJson<InsurerGlosaRankingItem[]>("/api/insurers/ranking");
}

export async function triggerDemoSeed(): Promise<{
  seeded: boolean;
  insurers_count: number;
  tuss_rules_count: number;
  glosas_open_count: number;
  total_open_glosa_cents: number;
}> {
  return requestJson("/api/demo/seed", { method: "POST" });
}

export async function fetchInsurers(): Promise<Insurer[]> {
  return requestJson<Insurer[]>("/api/insurers");
}

export async function createInsurer(payload: {
  ans_code: string;
  name: string;
  cnpj: string;
  appeal_deadline_days: number;
}): Promise<Insurer> {
  return requestJson<Insurer>("/api/insurers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updateInsurer(
  insurerId: number,
  payload: { name?: string; cnpj?: string; appeal_deadline_days?: number }
): Promise<Insurer> {
  return requestJson<Insurer>(`/api/insurers/${insurerId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function fetchTussRules(insurerId: number): Promise<TussRule[]> {
  return requestJson<TussRule[]>(`/api/insurers/${insurerId}/tuss`);
}

export async function upsertTussRule(
  insurerId: number,
  payload: { tuss_code: string; description: string; agreed_unit_cents: number }
): Promise<TussRule> {
  return requestJson<TussRule>(`/api/insurers/${insurerId}/tuss`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function importTussCsv(
  insurerId: number,
  file: File
): Promise<TussImportResult> {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson<TussImportResult>(`/api/insurers/${insurerId}/tuss/import`, {
    method: "POST",
    body: formData,
  });
}

export async function fetchSampleFiles(): Promise<SampleFileInfo[]> {
  return requestJson<SampleFileInfo[]>("/api/tiss/samples");
}

export async function fetchSampleFileBlob(filename: string): Promise<Blob> {
  const res = await fetch(
    `${API_BASE}/api/tiss/samples/${encodeURIComponent(filename)}`,
    {
      headers: buildHeaders(),
      cache: "no-store",
    }
  );
  if (!res.ok) {
    throw new Error(`Falha ao baixar arquivo de exemplo ${filename}`);
  }
  return res.blob();
}

export async function uploadBillingXml(file: File): Promise<BillingUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson<BillingUploadResponse>("/api/tiss/upload-billing", {
    method: "POST",
    body: formData,
  });
}

export async function uploadReturnXml(file: File): Promise<ReturnUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson<ReturnUploadResponse>("/api/tiss/upload-return", {
    method: "POST",
    body: formData,
  });
}

export async function fetchGlosas(params?: {
  insurer_id?: number;
  glosa_category?: string;
  reversibility_tier?: string;
  status?: string;
  sla_bucket?: string;
}): Promise<GlosaItem[]> {
  const query = new URLSearchParams();
  if (params?.insurer_id) query.set("insurer_id", String(params.insurer_id));
  if (params?.glosa_category) query.set("glosa_category", params.glosa_category);
  if (params?.reversibility_tier)
    query.set("reversibility_tier", params.reversibility_tier);
  if (params?.status) query.set("status", params.status);
  if (params?.sla_bucket) query.set("sla_bucket", params.sla_bucket);
  const qs = query.toString();
  return requestJson<GlosaItem[]>(`/api/glosas${qs ? `?${qs}` : ""}`);
}

export async function updateGlosa(
  glosaId: number,
  payload: {
    custom_justification?: string;
    status?: "OPEN" | "RECOVERED" | "WRITTEN_OFF";
  }
): Promise<GlosaItem> {
  return requestJson<GlosaItem>(`/api/glosas/${glosaId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function createAppealBatch(payload: {
  insurer_id: number;
  glosa_ids: number[];
  allow_expired?: boolean;
}): Promise<AppealBatch> {
  return requestJson<AppealBatch>("/api/appeals", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function fetchAppeals(): Promise<AppealBatch[]> {
  return requestJson<AppealBatch[]>("/api/appeals");
}

export async function updateAppealStatus(
  appealId: number,
  payload: {
    status: "GENERATED" | "SUBMITTED" | "PARTIALLY_PAID" | "PAID";
    mark_glosas_recovered?: boolean;
  }
): Promise<AppealBatch> {
  return requestJson<AppealBatch>(`/api/appeals/${appealId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getAppealXmlPath(
  appealId: number,
  tissVersion: "4.01.00" | "3.05.00" = "4.01.00"
): string {
  return `/api/appeals/${appealId}/xml?tiss_version=${encodeURIComponent(
    tissVersion
  )}`;
}

export function getAppealPdfPath(
  appealId: number,
  mode: "full" | "ans_notice" = "full"
): string {
  return `/api/appeals/${appealId}/pdf?mode=${encodeURIComponent(mode)}`;
}

export function getAppealXmlUrl(
  appealId: number,
  tissVersion: "4.01.00" | "3.05.00" = "4.01.00"
): string {
  return `${API_BASE}${getAppealXmlPath(appealId, tissVersion)}`;
}

export function getAppealPdfUrl(
  appealId: number,
  mode: "full" | "ans_notice" = "full"
): string {
  return `${API_BASE}${getAppealPdfPath(appealId, mode)}`;
}

export function getSampleDownloadUrl(filename: string): string {
  return `${API_BASE}/api/tiss/samples/${encodeURIComponent(filename)}`;
}
