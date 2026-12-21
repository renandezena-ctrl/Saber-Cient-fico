"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useSelection } from "@/lib/selection";
import { Logo } from "./Logo";

const NAV = [
  { href: "/", label: "Início" },
  { href: "/pesquisa/avancada", label: "Pesquisa avançada" },
  { href: "/categorias", label: "Categorias" },
  { href: "/bases", label: "Bases de dados" },
  { href: "/ia", label: "Ferramentas de IA" },
  { href: "/referencias", label: "Referências" },
  { href: "/sobre", label: "Sobre" },
];

export function Header() {
  const path = usePathname();
  const sel = useSelection();
  const [open, setOpen] = useState(false);
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link href="/" aria-label="SABER CIENTÍFICO — início">
          <Logo size={36} />
        </Link>
        <button className="menu-btn" aria-expanded={open} aria-label="Abrir menu" onClick={() => setOpen(!open)}>
          ☰
        </button>
        <nav className={open ? "nav open" : "nav"} onClick={() => setOpen(false)}>
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} className={(n.href === "/" ? path === "/" : path.startsWith(n.href)) ? "active" : ""}>
              {n.label}
            </Link>
          ))}
          <Link href="/selecao" className="sel-pill" title="Publicações selecionadas">
            Seleção <span>{sel.length}</span>
          </Link>
        </nav>
      </div>
    </header>
  );
}
