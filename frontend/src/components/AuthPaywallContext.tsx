"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Copy,
  CreditCard,
  ExternalLink,
  Loader2,
  Lock,
  QrCode,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import {
  AuthMeResponse,
  BillingCheckoutResponse,
  PaywallDetail,
  PaywallError,
  createBillingCheckout,
  demoConfirmPayment,
  demoQuickLogin,
  downloadProtectedFile,
  fetchAuthMe,
  loginAccount,
  registerAccount,
  setStoredToken,
} from "@/lib/api";
import { formatCentsToBRL } from "@/lib/money";

interface AuthPaywallContextValue {
  authMe: AuthMeResponse | null;
  authLoading: boolean;
  authRevision: number;
  refreshAuth: () => Promise<void>;
  openAuthModal: () => void;
  openPaywallModal: (detail?: PaywallDetail) => void;
  loginDemoFree: () => Promise<void>;
  handleLogout: () => void;
  exportFileWithPaywall: (path: string, fallbackFilename: string) => Promise<void>;
}

const AuthPaywallContext = createContext<AuthPaywallContextValue | undefined>(
  undefined
);

export function AuthPaywallProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [authMe, setAuthMe] = useState<AuthMeResponse | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authRevision, setAuthRevision] = useState(0);

  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authTab, setAuthTab] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const [paywallOpen, setPaywallOpen] = useState(false);
  const [paywallDetail, setPaywallDetail] = useState<PaywallDetail | null>(null);
  const [checkoutData, setCheckoutData] =
    useState<BillingCheckoutResponse | null>(null);
  const [checkoutTab, setCheckoutTab] = useState<"PIX" | "CHECKOUT_PRO">("PIX");
  const [checkoutBusy, setCheckoutBusy] = useState(false);
  const [copiedPix, setCopiedPix] = useState(false);
  const [billingMessage, setBillingMessage] = useState<string | null>(null);

  const refreshAuth = useCallback(async () => {
    setAuthLoading(true);
    try {
      const me = await fetchAuthMe();
      setAuthMe(me);
    } catch {
      setStoredToken(null);
      try {
        const me = await fetchAuthMe();
        setAuthMe(me);
      } catch {
        setAuthMe(null);
      }
    } finally {
      setAuthLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const openAuthModal = useCallback(() => {
    setAuthError(null);
    setAuthModalOpen(true);
  }, []);

  const openPaywallModal = useCallback(async (detail?: PaywallDetail) => {
    setPaywallDetail(detail || null);
    setBillingMessage(null);
    setCopiedPix(false);
    setPaywallOpen(true);
    try {
      const checkout = await createBillingCheckout();
      setCheckoutData(checkout);
    } catch {
      setCheckoutData(null);
    }
  }, []);

  const handleLogout = useCallback(() => {
    setStoredToken(null);
    refreshAuth().then(() => setAuthRevision((r) => r + 1));
  }, [refreshAuth]);

  const loginDemoFree = useCallback(async () => {
    setAuthBusy(true);
    setAuthError(null);
    try {
      await demoQuickLogin(true);
      await refreshAuth();
      setAuthRevision((r) => r + 1);
      setAuthModalOpen(false);
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Erro ao entrar na conta demo."
      );
    } finally {
      setAuthBusy(false);
    }
  }, [refreshAuth]);

  const exportFileWithPaywall = useCallback(
    async (path: string, fallbackFilename: string) => {
      if (!authMe?.is_authenticated || authMe.tenant.plan_tier !== "PRO") {
        await openPaywallModal({
          code: "PAYWALL_FREE_TIER_LIMIT",
          message:
            "Exportação completa de lote XML TISS (loteRecursoGlosa) e Dossiê PDF/Minuta ANS disponível no plano PRO. Conclua o upgrade via Mercado Pago (Pix Transparente ou Checkout Pro).",
          upgrade_price_cents: authMe?.tenant.upgrade_price_cents || 49700,
        });
        return;
      }
      try {
        await downloadProtectedFile(path, fallbackFilename);
      } catch (err) {
        if (err instanceof PaywallError) {
          await openPaywallModal(err.detail);
          return;
        }
        throw err;
      }
    },
    [authMe, openPaywallModal]
  );

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthBusy(true);
    setAuthError(null);
    try {
      if (authTab === "login") {
        await loginAccount({ email, password });
      } else {
        await registerAccount({
          email,
          password,
          full_name: fullName,
          company_name: companyName,
        });
      }
      await refreshAuth();
      setAuthRevision((r) => r + 1);
      setAuthModalOpen(false);
      setPassword("");
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Erro ao autenticar conta."
      );
    } finally {
      setAuthBusy(false);
    }
  };

  const handleConfirmPayment = async (
    provider: "PIX" | "MERCADOPAGO" | "STRIPE"
  ) => {
    setCheckoutBusy(true);
    setBillingMessage(null);
    try {
      if (!authMe?.is_authenticated) {
        await demoQuickLogin(false);
      }
      await demoConfirmPayment(provider);
      await refreshAuth();
      setAuthRevision((r) => r + 1);
      setBillingMessage(
        `Pagamento ${provider} confirmado! Plano PRO liberado para exportação TISS XML e PDF/Minuta ANS.`
      );
      window.setTimeout(() => {
        setPaywallOpen(false);
      }, 900);
    } catch (err) {
      setBillingMessage(
        err instanceof Error ? err.message : "Falha ao confirmar pagamento."
      );
    } finally {
      setCheckoutBusy(false);
    }
  };

  const pixCode =
    checkoutData?.pix_copy_paste || paywallDetail?.pix_copy_paste || "";
  const checkoutUrl =
    checkoutData?.checkout_url ||
    paywallDetail?.checkout_url ||
    "https://www.mercadopago.com.br/checkout/v1/redirect?pref_id=MP-GZ-DEFAULT-49700";
  const priceCents =
    checkoutData?.upgrade_price_cents ||
    paywallDetail?.upgrade_price_cents ||
    authMe?.tenant.upgrade_price_cents ||
    49700;

  return (
    <AuthPaywallContext.Provider
      value={{
        authMe,
        authLoading,
        authRevision,
        refreshAuth,
        openAuthModal,
        openPaywallModal,
        loginDemoFree,
        handleLogout,
        exportFileWithPaywall,
      }}
    >
      {children}

      {/* Login / Register Modal — Sens Labs Dark Gate */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/80 p-4 backdrop-blur-sm">
          <div className="relative w-full max-w-md overflow-hidden rounded-md border border-steel/40 bg-graphite text-ice shadow-2xl">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-titanium/65 to-transparent"
            />
            <div className="flex items-center justify-between border-b border-steel/25 px-5 py-4">
              <div className="flex items-center gap-2.5">
                <ShieldCheck className="h-5 w-5 text-titanium" />
                <div>
                  <span className="block font-mono text-[10px] uppercase tracking-[0.18em] text-titanium">
                    SENS LABS // GATEWAY
                  </span>
                  <h2 className="font-display text-base font-bold text-ice">
                    Acesso Multi-Tenant GlosaZero
                  </h2>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setAuthModalOpen(false)}
                className="rounded-md p-1 text-titanium hover:bg-elevated hover:text-ice"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 p-5">
              <div className="grid grid-cols-2 gap-1 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => setAuthTab("login")}
                  className={`rounded-sm py-1.5 ${
                    authTab === "login"
                      ? "bg-elevated text-ice shadow-xs"
                      : "text-titanium hover:text-ice"
                  }`}
                >
                  Entrar
                </button>
                <button
                  type="button"
                  onClick={() => setAuthTab("register")}
                  className={`rounded-sm py-1.5 ${
                    authTab === "register"
                      ? "bg-elevated text-ice shadow-xs"
                      : "text-titanium hover:text-ice"
                  }`}
                >
                  Criar Conta FREE
                </button>
              </div>

              {authError && (
                <div className="rounded-md border border-rose-500/40 bg-rose-950/40 px-3 py-2 text-xs text-rose-200">
                  {authError}
                </div>
              )}

              <form onSubmit={handleAuthSubmit} className="space-y-3">
                {authTab === "register" && (
                  <>
                    <div>
                      <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                        Nome da Clínica / Hospital
                      </label>
                      <input
                        type="text"
                        required
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                        placeholder="Clínica Diagnóstica Alpha"
                        className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                        Responsável pelo Faturamento
                      </label>
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Maria Oliveira"
                        className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                      />
                    </div>
                  </>
                )}
                <div>
                  <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                    E-mail
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="faturamento@clinica.com.br"
                    className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                    Senha
                  </label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={authBusy}
                  className="w-full rounded-md border border-titanium/50 bg-elevated px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-ice hover:border-ice hover:bg-zinc-700 disabled:opacity-60"
                >
                  {authTab === "login"
                    ? "Entrar na Conta"
                    : "Cadastrar Clínica FREE"}
                </button>
              </form>

              <div className="space-y-2 border-t border-steel/25 pt-3 text-center">
                <button
                  type="button"
                  disabled={authBusy}
                  onClick={() => void loginDemoFree()}
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-md border border-emerald-500/40 bg-emerald-950/35 px-3 py-2 font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-300 transition hover:bg-emerald-950/60 disabled:opacity-60"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Entrar com Conta Demo Gratuita (1 Clique)
                </button>
                <Link
                  href="/login"
                  onClick={() => setAuthModalOpen(false)}
                  className="block font-mono text-[11px] text-titanium hover:text-ice"
                >
                  Abrir página de autenticação completa &rarr;
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* HTTP 402 Paywall Modal — Mercado Pago Checkout Pro & Pix Transparente */}
      {paywallOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/80 p-4 backdrop-blur-sm">
          <div className="relative w-full max-w-lg overflow-hidden rounded-md border border-steel/40 bg-graphite text-ice shadow-2xl">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-titanium/65 to-transparent"
            />
            <div className="flex items-center justify-between border-b border-steel/25 bg-obsidian px-5 py-4">
              <div className="flex items-center gap-2.5">
                <Lock className="h-5 w-5 text-amber-400" />
                <div>
                  <h2 className="font-display text-base font-bold text-ice">
                    Desbloquear Exportação Oficial TISS &amp; ANS
                  </h2>
                  <p className="font-mono text-[11px] text-titanium">
                    CHECKOUT MERCADO PAGO // PIX TRANSPARENTE &amp; CHECKOUT PRO
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setPaywallOpen(false)}
                className="rounded-md p-1 text-titanium hover:bg-elevated hover:text-ice"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 p-5 text-sm">
              <div className="flex items-center justify-between gap-3 rounded-md border border-amber-500/35 bg-amber-950/30 p-3.5 text-amber-100">
                <div>
                  <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-amber-300">
                    Plano GlosaZero PRO Clínicas &amp; Hospitais
                  </p>
                  <p className="mt-0.5 text-xs text-silver/90">
                    {paywallDetail?.message ||
                      "Libere loteRecursoGlosa.xml (TISS v3.05/v4.01 com hash MD5 ANS), Espelho Técnico PDF e Minuta de Notificação ANS."}
                  </p>
                  <p className="mt-1.5 font-mono text-[10px] font-semibold text-emerald-300">
                    ROI médio: recupere R$ 6.110,00+ já no 1º lote auditado (12x sobre a assinatura)
                  </p>
                </div>
                <div className="shrink-0 pl-2 text-right">
                  <span className="font-mono text-xl font-bold tabular-nums text-ice">
                    {formatCentsToBRL(priceCents)}
                  </span>
                  <span className="block font-mono text-[11px] text-titanium">/mês</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-1 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => setCheckoutTab("PIX")}
                  className={`flex items-center justify-center gap-1.5 rounded-sm py-2 transition ${
                    checkoutTab === "PIX"
                      ? "bg-elevated text-ice shadow-xs"
                      : "text-titanium hover:text-ice"
                  }`}
                >
                  <QrCode className="h-3.5 w-3.5 text-emerald-400" />
                  Pix Transparente
                </button>
                <button
                  type="button"
                  onClick={() => setCheckoutTab("CHECKOUT_PRO")}
                  className={`flex items-center justify-center gap-1.5 rounded-sm py-2 transition ${
                    checkoutTab === "CHECKOUT_PRO"
                      ? "bg-elevated text-ice shadow-xs"
                      : "text-titanium hover:text-ice"
                  }`}
                >
                  <CreditCard className="h-3.5 w-3.5 text-silver" />
                  Checkout Pro (Cartão)
                </button>
              </div>

              {checkoutTab === "PIX" ? (
                <div className="space-y-3 rounded-md border border-steel/35 bg-obsidian p-3.5">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                    <div className="flex h-24 w-24 shrink-0 items-center justify-center rounded-sm border border-steel/40 bg-white p-1.5">
                      <svg
                        viewBox="0 0 36 36"
                        className="h-full w-full"
                        role="img"
                        aria-label="QR Code Pix Transparente Mercado Pago"
                      >
                        <rect width="36" height="36" fill="#ffffff" />
                        <path
                          d="M2 2h10v10H2zm2 2v6h6V4zm2 2h2v2H6zm18-4h10v10H24zm2 2v6h6V4zm2 2h2v2h-2zM2 24h10v10H2zm2 2v6h6v-6zm2 2h2v2H6zm10-12h4v4h-4zm6 0h2v2h-2zm-8-6h2v4h-2zm4-2h2v4h-2zm0 12h4v2h-4zm6 2h6v2h-6zm-4 4h4v2h-4zm6 2h4v6h-4zm-6 4h4v2h-4zm-4-8h2v6h-2zm-2 4h2v4h-2zm-2-12h2v4h-2z"
                          fill="#121214"
                        />
                      </svg>
                    </div>
                    <div className="min-w-0 flex-1 space-y-2">
                      <div className="flex items-center justify-between text-xs font-semibold text-silver">
                        <span className="flex items-center gap-1.5">
                          <QrCode className="h-4 w-4 text-emerald-400" />
                          Pix Copia e Cola
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            if (!pixCode) return;
                            navigator.clipboard.writeText(pixCode);
                            setCopiedPix(true);
                            window.setTimeout(() => setCopiedPix(false), 1800);
                          }}
                          className="inline-flex items-center gap-1 font-mono text-[11px] text-emerald-300 hover:text-emerald-200"
                        >
                          <Copy className="h-3.5 w-3.5" />
                          {copiedPix ? "Copiado!" : "Copiar Código Pix"}
                        </button>
                      </div>
                      <code className="block max-h-16 overflow-y-auto break-all rounded-sm border border-steel/30 bg-graphite p-2 font-mono text-[10px] text-silver">
                        {pixCode || "Gerando código Pix EMV Mercado Pago..."}
                      </code>
                      <p className="font-mono text-[10px] text-titanium">
                        Chave: {checkoutData?.pix_key || "finops-saas@glosazero.com.br"} • Expira em{" "}
                        {checkoutData?.pix_expiration_minutes || 30} min
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => void handleConfirmPayment("PIX")}
                    disabled={checkoutBusy}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-emerald-500/40 bg-emerald-600/90 px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-white transition hover:bg-emerald-600 disabled:opacity-60"
                  >
                    {checkoutBusy ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4" />
                    )}
                    Já Paguei via Pix — Liberar Acesso PRO Agora
                  </button>
                </div>
              ) : (
                <div className="space-y-3 rounded-md border border-steel/35 bg-obsidian p-3.5">
                  <p className="text-xs leading-relaxed text-silver">
                    Pague no ambiente oficial do{" "}
                    <strong className="text-ice">Mercado Pago Checkout Pro</strong> com
                    cartão de crédito corporativo (em até 12x), saldo Mercado Pago ou boleto
                    bancário. A liberação ocorre automaticamente via webhook após confirmação.
                  </p>
                  <a
                    href={checkoutUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-silver/30 bg-ice px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver"
                  >
                    <ExternalLink className="h-4 w-4" />
                    Ir para Mercado Pago Checkout Pro ({formatCentsToBRL(priceCents)})
                  </a>
                  <button
                    type="button"
                    onClick={() => void handleConfirmPayment("MERCADOPAGO")}
                    disabled={checkoutBusy}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-steel/45 bg-elevated px-4 py-2 text-xs font-semibold text-silver transition hover:border-silver hover:text-ice disabled:opacity-60"
                  >
                    {checkoutBusy ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <CreditCard className="h-4 w-4" />
                    )}
                    Confirmar Pagamento Checkout Pro (Ambiente Demo)
                  </button>
                </div>
              )}

              {billingMessage && (
                <div className="flex items-center gap-2 rounded-md border border-emerald-500/40 bg-emerald-950/40 px-3 py-2 text-xs text-emerald-200">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                  <span>{billingMessage}</span>
                </div>
              )}

              {checkoutData && (
                <p className="text-center font-mono text-[10px] text-steel">
                  Pref ID: {checkoutData.mercadopago_preference_id || checkoutData.txid} • TXID:{" "}
                  {checkoutData.txid}
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </AuthPaywallContext.Provider>
  );
}

export function useAuthPaywall(): AuthPaywallContextValue {
  const ctx = useContext(AuthPaywallContext);
  if (!ctx) {
    throw new Error(
      "useAuthPaywall deve ser utilizado dentro de AuthPaywallProvider."
    );
  }
  return ctx;
}
