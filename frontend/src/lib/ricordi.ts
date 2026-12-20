// I ricordi (D587, D588) messi in ordine per mostrarli: per cosa, e di ogni cosa il più recente davanti. Niente qui dice
// che un ricordo è superato o falso: si vede che cosa si è saputo e quando.
import type { Ricordo } from "../api/ricordi";

export interface Voce { campo: string; nome: string; ultimo: Ricordo; prima: Ricordo[] }
export interface Gruppo { chiave: string; nome: string; voci: Voce[] }

/** Di che cosa è: per id se c'è ancora, altrimenti per il nome con cui lo si ricorda. */
const chiaveDi = (r: Ricordo): string => (r.su ? `${r.su.tipo}:${r.su.id}` : `?${r.nome}`);

/** `righe` dal più recente, come le manda il server. Il gruppo porta il nome dell'ultimo ricordo. */
export function raggruppa(righe: Ricordo[]): Gruppo[] {
  const gruppi = new Map<string, Gruppo>();
  for (const r of righe) {
    const k = chiaveDi(r);
    const g = gruppi.get(k) ?? { chiave: k, nome: r.nome, voci: [] };
    gruppi.set(k, g);
    const v = g.voci.find((x) => x.campo === r.campo);
    if (v) v.prima.push(r);
    else g.voci.push({ campo: r.campo, nome: r.campo_nome, ultimo: r, prima: [] });
  }
  for (const g of gruppi.values()) g.voci.sort((a, b) => Number(a.campo !== "") - Number(b.campo !== ""));
  return [...gruppi.values()];
}

/** Le voci da mostrare: «Chi è» ripete il titolo, e serve solo se di quella persona non si ricorda altro. */
export const daMostrare = (g: Gruppo): Voce[] => {
  const altre = g.voci.filter((v) => v.campo !== "" || v.ultimo.testo !== "");
  return altre.length ? altre : g.voci;
};

/** I ricordi più vecchi di tutto il gruppo, dal più recente: anche il nome di prima, quando è cambiato. */
export function diPrima(g: Gruppo): { r: Ricordo; campo: string }[] {
  return g.voci.flatMap((v) => v.prima.map((r) => ({ r, campo: v.nome })))
    .sort((a, b) => b.r.vista_fino - a.r.vista_fino || b.r.id - a.r.id);
}

/** Da dove viene: «in uno scontro (Agguato)», «saputo da un altro: Orsino». */
export const daDove = (r: Ricordo): string =>
  `${r.come}${r.scontro ? ` (${r.scontro})` : ""}${r.da ? `: ${r.da}` : ""}`;
