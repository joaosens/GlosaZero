import type { Metadata } from "next";
import "./globals.css";
import { AuthPaywallProvider } from "@/components/AuthPaywallContext";
import { Navbar } from "@/components/Navbar";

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
          <Navbar />
          <main className="mx-auto max-w-7xl px-4 py-7 sm:px-6">{children}</main>
        </AuthPaywallProvider>
      </body>
    </html>
  );
}
