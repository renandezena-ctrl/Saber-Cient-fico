import type { Metadata } from "next";
import Link from "next/link";
import { Header } from "@/components/Header";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "SABER CIENTÍFICO — Todo o conhecimento científico em um só lugar", template: "%s · SABER CIENTÍFICO" },
  description: "Plataforma de pesquisa bibliográfica integrada: PubMed, Europe PMC, SciELO, OpenAlex, Crossref, BDTD, ClinicalTrials.gov, PubChem, ChEMBL e mais.",
  icons: { icon: "/icon.svg" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <a className="skip" href="#conteudo">
          Pular para o conteúdo
        </a>
        <Header />
        <main id="conteudo">{children}</main>
        <footer className="site-footer">
          <div className="container footer-inner">
            <p>
              <strong>SABER CIENTÍFICO</strong> — Todo o conhecimento científico em um só lugar.
            </p>
            <p className="muted">
              Metadados obtidos das APIs oficiais de cada base, respeitando licenças e limites de uso. Os textos completos permanecem nos sites dos
              editores. <Link href="/sobre">Políticas e licenças</Link> · <Link href="/bases">Status das integrações</Link>
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
