// Le maledizioni (D341–D343): status del ramo «Maledizione» addosso al PG. Qui solo i testi e le scelte di ciò che
// manda il server: il ramo lo dice il flag `maledizione` (proprio o ereditato), mai il nome.
import type { Maledizione } from "../api/types";

export const FLAG_MALEDIZIONE = "maledizione";

/** Una maledizione del catalogo degli status che si può dare (ciò che serve a sceglierla). */
export interface MaledizioneDef { id: number; nome: string; descrizione: string | null; archiviata: boolean; flags?: string[] }

const fold = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Gli status del catalogo che sono maledizioni (il flag, anche ereditato), non archiviati, per nome. */
export function maledizioniDelCatalogo<T extends MaledizioneDef>(catalogo: readonly T[]): T[] {
  return catalogo.filter((s) => !s.archiviata && (s.flags ?? []).includes(FLAG_MALEDIZIONE))
    .sort((a, b) => fold(a.nome).localeCompare(fold(b.nome), "it"));
}

/** La prima riga della descrizione: ciò che sta sulla riga compatta (il resto va nel tooltip). */
export function primaRiga(m: Pick<Maledizione, "descrizione">): string {
  return (m.descrizione || "").split("\n").map((r) => r.trim()).find(Boolean) ?? "";
}

/** Il tooltip di una maledizione: la descrizione intera (con «Bonus:» e «Malus:», D343), ciò che fa ai numeri, ciò
 *  che concede, da dove viene; per il Master anche se il giocatore la vede. */
export function tipMaledizione(m: Maledizione, master = false): string {
  return [
    m.nome + (m.stack > 1 ? ` ×${m.stack}` : ""),
    m.descrizione || "",
    m.effetti.length ? `Effetti: ${m.effetti.join("; ")}` : "",
    m.concede.length ? `Concede: ${m.concede.join("; ")}` : "",
    m.tratto ? `La porta finché possiede «${m.tratto.fonte}»` : "Resta finché non la toglie chi toglie le maledizioni: non scade, non la toglie il riposo né la morte",
    master && m.visibile === false ? "Nascosta al giocatore: agisce, ma lui non la vede" : "",
  ].filter(Boolean).join("\n");
}
