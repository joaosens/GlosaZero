"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  CheckCircle2,
  Copy,
  CreditCard,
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
  handleDemoQuickLogin: (resetToFree?: boolean) => Promise<void>;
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

  const handleDemoQuickLogin = useCallback(
    async (resetToFree: boolean = false) => {
      setAuthBusy(true);
      setAuthError(null);
      try {
        await demoQuickLogin(resetToFree);
        await refreshAuth();
        setAuthRevision((r) => r + 1);
        setAuthModalOpen(false);
      } catch (err) {
        setAuthError(
          err instanceof Error ? err.message : "Falha no acesso demo."
        );
      } finally {
        setAuthBusy(false);
      }
    },
    [refreshAuth]
  );

  const handleLogout = useCallback(() => {
    setStoredToken(null);
    refreshAuth().then(() => setAuthRevision((r) => r + 1));
  }, [refreshAuth]);

  const exportFileWithPaywall = useCallback(
    async (path: string, fallbackFilename: string) => {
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
    [openPaywallModal]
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

  const handleConfirmPayment = async (provider: "PIX" | "STRIPE") => {
    setCheckoutBusy(true);
    setBillingMessage(null);
    try {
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
        handleDemoQuickLogin,
        handleLogout,
        exportFileWithPaywall,
      }}
    >
      {children}

      {/* Login / Register Modal */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
          <div className="w-full max-w-md overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-indigo-700" />
                <h2 className="text-base font-semibold text-slate-900">
                  Acesso Multi-Tenant GlosaZero
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setAuthModalOpen(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 p-5">
              <button
                type="button"
                onClick={() => handleDemoQuickLogin(true)}
                disabled={authBusy}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                {authBusy ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                Acesso Rápido Demo (Conta FREE SaaS + Paywall)
              </button>

              <div className="relative flex py-1 items-center">
                <div className="flex-grow border-t border-slate-200" />
                <span className="mx-3 flex-shrink text-xs text-slate-400">
                  ou acesse com credenciais da clínica
                </span>
                <div className="flex-grow border-t border-slate-200" />
              </div>

              <div className="grid grid-cols-2 rounded-lg bg-slate-100 p-1 text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setAuthTab("login")}
                  className={`rounded-md py-1.5 ${
                    authTab === "login"
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600"
                  }`}
                >
                  Entrar
                </button>
                <button
                  type="button"
                  onClick={() => setAuthTab("register")}
                  className={`rounded-md py-1.5 ${
                    authTab === "register"
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600"
                  }`}
                >
                  Criar Conta FREE
                </button>
              </div>

              {authError && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {authError}
                </div>
              )}

              <form onSubmit={handleAuthSubmit} className="space-y-3">
                {authTab === "register" && (
                  <>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-slate-700">
                        Nome da Clínica / Hospital
                      </label>
                      <input
                        type="text"
                        required
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                        placeholder="Clínica Diagnóstica Alpha"
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-slate-700">
                        Responsável pelo Faturamento
                      </label>
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Maria Oliveira"
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                  </>
                )}
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">
                    E-mail
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="faturamento@clinica.com.br"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">
                    Senha
                  </label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={authBusy}
                  className="w-full rounded-lg bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-800 disabled:opacity-60"
                >
                  {authTab === "login"
                    ? "Entrar na Conta"
                    : "Cadastrar Clínica FREE"}
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* HTTP 402 Paywall Modal */}
      {paywallOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
          <div className="w-full max-w-lg overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xl">
            <div className="flex items-center justify-between bg-slate-900 px-5 py-4 text-white">
              <div className="flex items-center gap-2">
                <Lock className="h-5 w-5 text-amber-400" />
                <div>
                  <h2 className="text-base font-semibold">
                    Upgrade PRO — Exportação XML TISS &amp; Dossiê ANS
                  </h2>
                  <p className="text-xs text-slate-300">
                    Bloqueio Server-Side (HTTP 402 Payment Required)
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setPaywallOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 p-5 text-sm">
              <div className="flex items-center justify-between rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-amber-950">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-amber-700">
                    Plano GlosaZero PRO Clínicas
                  </p>
                  <p className="mt-0.5 text-xs text-amber-900">
                    {paywallDetail?.message ||
                      "Libere exportação ilimitada de loteRecursoGlosa XML v3.05/v4.01 com MD5 e Minuta Formal ANS em PDF."}
                  </p>
                </div>
                <div className="shrink-0 pl-3 text-right">
                  <span className="tabular-nums text-lg font-bold text-slate-900">
                    {formatCentsToBRL(priceCents)}
                  </span>
                  <span className="block text-[11px] text-slate-500">/mês</span>
                </div>
              </div>

              {pixCode && (
                <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                  <div className="flex items-center justify-between text-xs font-semibold text-slate-800">
                    <span className="flex items-center gap-1.5">
                      <QrCode className="h-4 w-4 text-emerald-600" />
                      Pix Copia e Cola (Liberação Instantânea)
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard.writeText(pixCode);
                        setCopiedPix(true);
                        window.setTimeout(() => setCopiedPix(false), 1800);
                      }}
                      className="inline-flex items-center gap-1 text-indigo-700 hover:text-indigo-800"
                    >
                      <Copy className="h-3.5 w-3.5" />
                      {copiedPix ? "Copiado!" : "Copiar Pix"}
                    </button>
                  </div>
                  <code className="block max-h-16 overflow-y-auto break-all rounded border border-slate-200 bg-white p-2 font-mono text-[11px] text-slate-700">
                    {pixCode}
                  </code>
                </div>
              )}

              {billingMessage && (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                  <span>{billingMessage}</span>
                </div>
              )}

              <div className="grid grid-cols-1 gap-2.5 pt-1 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => handleConfirmPayment("PIX")}
                  disabled={checkoutBusy}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                >
                  {checkoutBusy ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <QrCode className="h-4 w-4" />
                  )}
                  Confirmar Pagamento Pix (Webhook)
                </button>
                <button
                  type="button"
                  onClick={() => handleConfirmPayment("STRIPE")}
                  disabled={checkoutBusy}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-xs font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
                >
                  {checkoutBusy ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <CreditCard className="h-4 w-4" />
                  )}
                  Pagar com Cartão (Stripe)
                </button>
              </div>
              {checkoutData && (
                <p className="text-center text-[11px] text-slate-400">
                  Checkout ref: {checkoutData.txid} • Stripe Session:{" "}
                  {checkoutData.stripe_session_id}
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
