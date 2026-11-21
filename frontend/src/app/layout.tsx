import type { Metadata } from "next";
import "./globals.css";
import { AuthPaywallProvider } from "@/components/AuthPaywallContext";
import { DashboardLayout } from "@/components/DashboardLayout";

export const metadata: Metadata = {
  title: "GlosaZero | Auditoria TISS & Recurso de Glosas ANS",
  description:
    "Motor determinístico de conciliação XML TISS (v3.05 / v4.01), detecção de glosas silenciosas e geração oficial de loteRecursoGlosa + Minuta Formal ANS.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-slate-50 text-slate-900">
        <AuthPaywallProvider>
          <DashboardLayout>{children}</DashboardLayout>
        </AuthPaywallProvider>
      </body>
    </html>
  );
}
