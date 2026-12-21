"use client";
import { useEffect, useState } from "react";
import type { Rec } from "./types";

const KEY = "saber:selecao";
const EVT = "saber:selecao-mudou";

export function readSelection(): Rec[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(KEY) || "[]");
  } catch {
    return [];
  }
}

function write(list: Rec[]) {
  localStorage.setItem(KEY, JSON.stringify(list.slice(0, 50)));
  window.dispatchEvent(new Event(EVT));
}

export const recId = (r: Rec) => r.key || r.doi || r.title;

export function toggleSelection(r: Rec) {
  const list = readSelection();
  const i = list.findIndex((x) => recId(x) === recId(r));
  if (i >= 0) list.splice(i, 1);
  else list.push(r);
  write(list);
}

export function clearSelection() {
  write([]);
}

export function removeFromSelection(id: string) {
  write(readSelection().filter((x) => recId(x) !== id));
}

export function useSelection(): Rec[] {
  const [sel, setSel] = useState<Rec[]>([]);
  useEffect(() => {
    const up = () => setSel(readSelection());
    up();
    window.addEventListener(EVT, up);
    window.addEventListener("storage", up);
    return () => {
      window.removeEventListener(EVT, up);
      window.removeEventListener("storage", up);
    };
  }, []);
  return sel;
}

/** Guarda um registro para abrir na página de detalhes. */
export function openRecord(r: Rec) {
  sessionStorage.setItem("saber:documento", JSON.stringify(r));
}
