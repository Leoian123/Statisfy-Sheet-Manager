import type { Character, OwnedResource, ResourceLook } from "../api/types";

/** Una risorsa posseduta, pronta da mostrare. Nome, sigla e colore vengono dalla definizione del catalogo. */
export interface ResourceView {
  /** chiave in `Character.resources` (codice minuscolo) */
  key: string;
  /** id della risorsa nel catalogo: serve per «spendi» e «ripristina» */
  id: number;
  label: string;
  short: string;
  /** colore della barra: un valore CSS (es. `var(--hp)` o `#aa3322`) */
  color: string;
  max: number;
  /** come si mostra: barra o contatore a tacche */
  look: ResourceLook;
  /** quanto cambia a fine turno di scontro; null = in combattimento non si rigenera */
  turno: number | null;
  /** HP: è la sola risorsa che si perde con il danno e si recupera con la cura */
  isHp: boolean;
}

/** «Vita (HP)», oppure solo la sigla quando il nome è la sigla stessa («KI»). */
export function resourceLabel(r: Pick<OwnedResource, "name" | "codice">): string {
  return r.name === r.codice ? r.codice : `${r.name} (${r.codice})`;
}

/** Le risorse che il PG possiede, nell'ordine del catalogo (HP, MP, SP, poi le altre): nessun elenco fisso. */
export function resourcesFor(c: Pick<Character, "risorse">): ResourceView[] {
  return (c.risorse ?? []).map((r) => ({
    key: r.code, id: r.id, label: resourceLabel(r), short: r.codice, color: r.colore, max: r.max,
    look: r.aspetto ?? "barra", turno: r.turno,
    isHp: r.di_sistema && r.code === "hp",
  }));
}

/** Massimi delle risorse possedute: {chiave: massimo}. */
export function resourceMaxes(c: Pick<Character, "risorse">): Record<string, number> {
  return Object.fromEntries((c.risorse ?? []).map((r) => [r.code, r.max]));
}

/** Stile di una barra con il colore della risorsa (`--c` è la variabile che `.bar` usa per il riempimento). */
export function barColor(color: string | undefined): React.CSSProperties | undefined {
  return color ? ({ "--c": color } as React.CSSProperties) : undefined;
}
