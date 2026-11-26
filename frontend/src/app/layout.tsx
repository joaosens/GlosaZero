import type { Metadata } from "next";
import logoFavicon from "@/assets/Logo.webp";
import "./globals.css";
import { AuthPaywallProvider } from "@/components/AuthPaywallContext";
import { DashboardLayout } from "@/components/DashboardLayout";
import { SeoJsonLd } from "@/components/SeoJsonLd";

const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL || "https://glosazero.senslabs.com.br";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default:
      "GlosaZero | Prevenção de Glosas Médicas, Auditoria TISS Automatizada & Faturamento Hospitalar",
    template: "%s | GlosaZero — Sens Labs",
  },
  description:
    "Plataforma B2B da Sens Labs para Prevenção de Glosas Médicas, Auditoria TISS automatizada (v3.05/v4.01) e Faturamento Hospitalar. Barre guias com erro antes do envio, detecte guias omissas e exporte loteRecursoGlosa com hash MD5 ANS.",
  keywords: [
    "Prevenção de Glosas Médicas",
    "Auditoria TISS automatizada",
    "Faturamento Hospitalar",
    "Recurso de Glosa ANS",
    "Tabela 38 ANS",
    "Conciliação XML TISS",
    "Tabela TUSS",
    "loteRecursoGlosa",
    "GlosaZero",
    "Sens Labs",
  ],
  authors: [{ name: "Sens Labs", url: "https://senslabs.com.br" }],
  creator: "Sens Labs",
  publisher: "Sens Labs",
  alternates: {
    canonical: "/",
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-snippet": -1,
      "max-image-preview": "large",
      "max-video-preview": -1,
    },
  },
  openGraph: {
    type: "website",
    locale: "pt_BR",
    url: SITE_URL,
    siteName: "GlosaZero — Sens Labs",
    title:
      "GlosaZero | Prevenção de Glosas Médicas & Auditoria TISS Automatizada",
    description:
      "Audite lotes XML TISS antes do envio ao convênio, detecte guias omissas e gere recursos oficiais ANS com cálculo em centavos inteiros.",
    images: [
      {
        url: "/og-image.svg",
        width: 1200,
        height: 630,
        alt: "GlosaZero Sens Labs — Prevenção de Glosas Médicas e Auditoria TISS Automatizada",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title:
      "GlosaZero | Prevenção de Glosas Médicas & Auditoria TISS Automatizada",
    description:
      "Motor determinístico de auditoria TISS para clínicas, laboratórios e faturamento hospitalar. Simule um lote agora.",
    images: ["/og-image.svg"],
  },
  icons: {
    icon: logoFavicon.src,
    shortcut: logoFavicon.src,
    apple: logoFavicon.src,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-slate-50 text-slate-900">
        <SeoJsonLd />
        <AuthPaywallProvider>
          <DashboardLayout>{children}</DashboardLayout>
        </AuthPaywallProvider>
      </body>
    </html>
  );
}
