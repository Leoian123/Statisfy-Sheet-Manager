// D512: i PNG dell'archivio nel wizard Incontro della Forgia (D508): si cercano per nome e altri nomi, entrano per id,
// ognuno dalla sua parte. Funzioni pure del selettore (forge/wizardsWorld.tsx), testate in tests/d512.test.ts.
import type { ForgePng } from "../api/forge";
import type { PngScontro } from "../api/scontri";
import type { Opzione } from "./scelta.ts";

/** Al più tanti PNG in un incontro, come all'avvio di uno scontro al volo (BattleParts, `SceltaPng`). */
export const PNG_MAX = 20;

/** Le scelte del menu: i PNG non ancora nell'incontro, con il nome come lo vede il Master e gli altri nomi per la ricerca. */
export function opzioniPng(archivio: ForgePng[], scelti: PngScontro[]): Opzione[] {
  const presi = new Set(scelti.map((x) => x.id));
  return archivio.filter((n) => !presi.has(n.id))
    .map((n) => ({ value: String(n.id), nome: n.nome, alias: n.alias, dettaglio: `Lv ${n.level}` }));
}

/** Aggiunge il PNG (per id, dalla parte dei nemici); uno già scelto, un id non valido o oltre il massimo: niente. */
export function aggiungiPng(scelti: PngScontro[], value: string, lato: PngScontro["lato"] = "nemici"): PngScontro[] {
  const id = Number(value);
  if (!Number.isInteger(id) || id <= 0 || scelti.some((x) => x.id === id) || scelti.length >= PNG_MAX) return scelti;
  return [...scelti, { id, lato }];
}

export function latoPng(scelti: PngScontro[], id: number, lato: PngScontro["lato"]): PngScontro[] {
  return scelti.map((x) => (x.id === id ? { ...x, lato } : x));
}

export function togliPng(scelti: PngScontro[], id: number): PngScontro[] {
  return scelti.filter((x) => x.id !== id);
}

/** Il nome di un PNG scelto; uno che l'archivio non ha più si dice tale (il passo lo ferma). */
export function nomePng(archivio: ForgePng[], id: number): string {
  return archivio.find((n) => n.id === id)?.nome ?? `PNG ${id} (non più nell'archivio)`;
}

/** I PNG di una voce salvata, come bozza (`fromEntry`): solo {id, lato} validi. */
export function pngDaVoce(v: unknown): PngScontro[] {
  if (!Array.isArray(v)) return [];
  return v.flatMap((x) => {
    const id = Number((x as { id?: unknown })?.id);
    if (!Number.isInteger(id) || id <= 0) return [];
    return [{ id, lato: (x as { lato?: unknown }).lato === "alleati" ? "alleati" as const : "nemici" as const }];
  });
}
