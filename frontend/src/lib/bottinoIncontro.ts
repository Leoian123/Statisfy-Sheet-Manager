/* D553: il bottino di un incontro della Forgia, oggetti del catalogo per id con la quantità. Funzioni pure del wizard
   (aggiungi, togli, cambia la quantità, rileggi dalla voce) e della chiusura dello scontro (le righe proposte). */
import type { Opzione } from "./scelta";

export interface RigaBottinoIncontro { oggetto_id: number; quantita: number }
export interface OggettoScelta { id: number; nome: string; archiviata: boolean }

/** Gli oggetti del catalogo che si possono ancora aggiungere (non archiviati, non già nel bottino). */
export function opzioniBottino(oggetti: OggettoScelta[], righe: RigaBottinoIncontro[]): Opzione[] {
  const presi = new Set(righe.map((r) => r.oggetto_id));
  return oggetti.filter((o) => !o.archiviata && !presi.has(o.id)).map((o) => ({ value: String(o.id), nome: o.nome }));
}

/** Aggiunge un oggetto con quantità 1; uno già nel bottino o un id non valido: niente. */
export function aggiungiBottino(righe: RigaBottinoIncontro[], value: string): RigaBottinoIncontro[] {
  const id = Number(value);
  if (!Number.isInteger(id) || id <= 0 || righe.some((r) => r.oggetto_id === id)) return righe;
  return [...righe, { oggetto_id: id, quantita: 1 }];
}

export function togliBottino(righe: RigaBottinoIncontro[], id: number): RigaBottinoIncontro[] {
  return righe.filter((r) => r.oggetto_id !== id);
}

export function quantitaBottino(righe: RigaBottinoIncontro[], id: number, q: number): RigaBottinoIncontro[] {
  return righe.map((r) => (r.oggetto_id === id ? { ...r, quantita: q } : r));
}

/** Le righe salvate nella voce (`data.loot.items`, con il nome che il server aggiunge) tornano bozza. */
export function bottinoDaVoce(loot: unknown): RigaBottinoIncontro[] {
  const items = (loot as { items?: unknown } | null | undefined)?.items;
  if (!Array.isArray(items)) return [];
  return items.flatMap((x) => {
    const r = x as Partial<RigaBottinoIncontro>;
    return typeof r.oggetto_id === "number" && typeof r.quantita === "number" ? [{ oggetto_id: r.oggetto_id, quantita: r.quantita }] : [];
  });
}

/** Il nome di un oggetto del bottino (l'id, se il catalogo non lo porta più). */
export function nomeOggetto(oggetti: OggettoScelta[], id: number): string {
  return oggetti.find((o) => o.id === id)?.nome ?? `oggetto ${id}`;
}

/** Chiusura dello scontro: a chi va ogni oggetto del bottino dell'incontro, di partenza. Alla vittoria arriva da
    solo, al primo PG (il Master lo cambia o lo lascia lì); senza vittoria resta all'incontro (vuoto). */
export function propostaBottinoIncontro(items: { oggetto_id: number }[], vittoria: boolean,
  destinatari: { id: number }[]): Record<number, number | ""> {
  const a = vittoria && destinatari.length ? destinatari[0].id : "";
  return Object.fromEntries(items.map((x) => [x.oggetto_id, a]));
}
