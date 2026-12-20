/* D589, D590: le personalità di un PNG. Una ha il corpo (vita, statistiche, livello, abilità, oggetti, memoria); le
   altre hanno nome, legami, incontri, organizzazioni. Le regole stanno nel server (app/personalita.py). */
import type { Npc } from "../api/types";

export type Personalita = NonNullable<Npc["personalita"]>;

/** Questo PNG è una personalità senza corpo suo? */
export const senzaCorpo = (n: Pick<Npc, "id" | "personalita">): boolean => !!n.personalita && n.personalita.corpo.id !== n.id;

/** Le personalità che un PG sa essere la stessa persona (vuoto: non sa nulla). */
export const note = (p: Personalita, pgId: number): number[] => p.sanno.find((x) => x.pg_id === pgId)?.npc_ids ?? [];

/** «Robin Rassolf e Diapason»: i nomi di quelle personalità, nell'ordine in cui sono scritte. */
export function nomiDi(p: Personalita, ids: number[]): string {
  const nomi = p.tutte.filter((x) => ids.includes(x.id)).map((x) => x.nome);
  return nomi.length < 2 ? nomi.join("") : `${nomi.slice(0, -1).join(", ")} e ${nomi[nomi.length - 1]}`;
}

/** Nell'elenco dell'archivio: di chi è una personalità, o quante ne ha il PNG. */
export function rigaPersonalita(n: Pick<Npc, "id" | "personalita">): string {
  const p = n.personalita;
  if (!p) return "";
  if (senzaCorpo(n)) return `personalità di ${p.corpo.nome}`;
  return `${p.tutte.length} personalità`;
}
