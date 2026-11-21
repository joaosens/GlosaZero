import React from "react";

const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL || "https://glosazero.senslabs.com.br";

const JSON_LD_GRAPH = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": `${SITE_URL}/#organization`,
      name: "Sens Labs",
      url: SITE_URL,
      logo: {
        "@type": "ImageObject",
        url: `${SITE_URL}/og-image.svg`,
        width: 1200,
        height: 630,
      },
      sameAs: ["https://senslabs.com.br"],
    },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: "GlosaZero — Auditoria TISS Automatizada",
      inLanguage: "pt-BR",
      publisher: {
        "@id": `${SITE_URL}/#organization`,
      },
    },
    {
      "@type": "SoftwareApplication",
      "@id": `${SITE_URL}/#software`,
      name: "GlosaZero",
      applicationCategory: "HealthApplication, BusinessApplication",
      operatingSystem: "Web",
      url: SITE_URL,
      image: `${SITE_URL}/og-image.svg`,
      inLanguage: "pt-BR",
      keywords:
        "Prevenção de Glosas Médicas, Auditoria TISS automatizada, Faturamento Hospitalar, Tabela 38 ANS, Tabela TUSS, loteRecursoGlosa",
      description:
        "Plataforma B2B de Prevenção de Glosas Médicas, Auditoria TISS automatizada e Faturamento Hospitalar para clínicas, laboratórios e hospitais. Valida lotes XML TISS v3.05/v4.01, detecta guias omissas e gera loteRecursoGlosa com hash MD5 ANS.",
      provider: {
        "@id": `${SITE_URL}/#organization`,
      },
      offers: {
        "@type": "Offer",
        price: "497.00",
        priceCurrency: "BRL",
        availability: "https://schema.org/InStock",
      },
      featureList: [
        "Simulador e Validador Pré-Envio de Lote XML TISS",
        "Prevenção de Glosas Médicas por código TUSS, CBO, senha e vigência de carteirinha",
        "Detecção automática de Glosas Silenciosas (guias omissas no demonstrativo)",
        "Cálculo financeiro determinístico em centavos inteiros (zero ponto flutuante)",
        "Exportação oficial loteRecursoGlosa XML TISS v3.05/v4.01 com Epílogo MD5 ANS e Minuta PDF",
      ],
    },
    {
      "@type": "FAQPage",
      "@id": `${SITE_URL}/#faq`,
      mainEntity: [
        {
          "@type": "Question",
          name: "Como funciona a Prevenção de Glosas Médicas antes do envio à operadora?",
          acceptedAnswer: {
            "@type": "Answer",
            text: "O GlosaZero audita cada guia SP/SADT e Consulta do lote XML TISS antes do protocolo no convênio, barrando incompatibilidades de código TUSS, carteirinhas vencidas, senhas de autorização ausentes e divergências de tabela contratada.",
          },
        },
        {
          "@type": "Question",
          name: "A Auditoria TISS automatizada suporta XMLs em ISO-8859-1 e UTF-8 das versões TISS 3.05 e 4.01?",
          acceptedAnswer: {
            "@type": "Answer",
            text: "Sim. O parser seguro lê lotes de envio (loteGuias) e demonstrativos de retorno (demonstrativoAnaliseConta) em ISO-8859-1 ou UTF-8, independentemente do prefixo de namespace usado pela operadora.",
          },
        },
        {
          "@type": "Question",
          name: "Como o Faturamento Hospitalar gera o recurso oficial de glosas na ANS?",
          acceptedAnswer: {
            "@type": "Answer",
            text: "Na Mesa de Recursos, o GlosaZero aplica templates da Tabela 38 da ANS, ordena as guias por prazo fatal de prescrição (SLA) e exporta o arquivo loteRecursoGlosa.xml com cálculo oficial do hash MD5 no epílogo e espelho técnico em PDF.",
          },
        },
      ],
    },
  ],
};

export function SeoJsonLd() {
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(JSON_LD_GRAPH) }}
    />
  );
}
