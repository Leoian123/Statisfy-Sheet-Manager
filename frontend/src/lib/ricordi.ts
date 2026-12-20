// I ricordi (D587, D588) messi in ordine per mostrarli: per cosa, e di ogni cosa il più recente davanti. Niente qui dice
// che un ricordo è superato o falso: si vede che cosa si è saputo e quando.
import type { Ascoltatore, Cambio, Ricordo } from "../api/ricordi";

export interface Voce { campo: string; da: string; nome: string; ultimo: Ricordo; prima: Ricordo[] }
export interface Gruppo { chiave: string; nome: string; voci: Voce[] }

const IGNOTO = "????";

/** «Merrow (Merren, Corvo)» → anche i nomi uno per uno. */
const nomiDi = (nome: string): string[] => {
  const m = /^(.+) \((.+)\)$/.exec(nome);
  return m ? [nome, m[1], ...m[2].split(", ")] : [nome];
};

/** Da chi lo si sa: "" = visto da sé. Ciò che dicono due persone diverse sta su due righe. */
const daChi = (r: Ricordo): string => (r.saputo == null ? "" : `${r.archivio ?? ""}|${r.da ?? r.fonte}`);

/** `righe` dal più recente, come le manda il server: per id di ciò che si ricorda; ciò che si sa da altri per il nome
 *  che è stato detto (D591: non si sa di chi si parlava davvero). Il gruppo porta il nome dell'ultimo ricordo. */
export function raggruppa(righe: Ricordo[]): Gruppo[] {
  const gruppi = new Map<string, Gruppo>();
  const perNome = new Map<string, string>();
  for (const r of righe) {
    if (r.su && r.nome !== IGNOTO) for (const n of nomiDi(r.nome)) if (!perNome.has(n)) perNome.set(n, `${r.su.tipo}:${r.su.id}`);
  }
  for (const r of righe) {
    const k = r.su ? `${r.su.tipo}:${r.su.id}` : perNome.get(r.nome) ?? `?${r.nome}`;
    const g = gruppi.get(k) ?? { chiave: k, nome: r.nome, voci: [] };
    gruppi.set(k, g);
    const v = g.voci.find((x) => x.campo === r.campo && x.da === daChi(r));
    if (v) v.prima.push(r);
    else g.voci.push({ campo: r.campo, da: daChi(r), nome: r.campo_nome, ultimo: r, prima: [] });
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
  `${r.come}${r.scontro ? ` (${r.scontro})` : ""}${r.archivio ? ` (${r.archivio})` : ""}${r.da ? `: ${r.da}` : ""}`;

/** D591: a chi si racconta, in ordine. */
export const GRUPPI_ASCOLTO: [Ascoltatore["tipo"], string][] =
  [["pg", "Personaggi"], ["npc", "PNG"], ["organizzazione", "Nell'archivio di"]];

/** Solo ciò che chi parla ha cambiato: il resto passa com'è nel ricordo. */
export function cambiato(r: Ricordo, x: { nome: string; testo: string; ora: number }): Cambio {
  return {
    ...(x.nome.trim() !== r.nome ? { nome: x.nome.trim() } : {}),
    ...(x.testo.trim() !== r.testo ? { testo: x.testo.trim() } : {}),
    ...(x.ora !== r.vista_fino ? { ora: x.ora } : {}),
  };
}
