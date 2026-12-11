// Il testo dell'oggetto a parti (D507, revisione 0122), solo Master: le parti del testo di un oggetto del catalogo.
// Una parte si legge con un'abilità a un grado minimo o con una rivelazione del Master (la visione, dato «parte»);
// si aggiunge al testo letto fin lì o lo sostituisce. Il giocatore riceve solo il testo che il suo PG legge
// (`descrizione` della copia); il Master riceve anche `parti` su ogni copia. Le regole stanno nel server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type ModoParte = Risposte["ModoParte"];
export type ParteOggetto = Risposte["ParteOggetto"];
export type ParteLetta = Risposte["ParteLetta"];
export type PartiDi = Risposte["PartiDi"];
export interface ParteCorpo { id?: number; testo: string; modo: ModoParte; abilita_id?: number | null; grado_min?: number | null }

export const NOMI_MODO: Record<ModoParte, string> = { aggiunge: "si aggiunge", sostituisce: "sostituisce il testo di prima" };

export const partiApi = {
  di: (oggettoId: number) => request<PartiDi>("GET", `/catalogo/oggetti/${oggettoId}/parti`),
  /** Le scrive tutte nell'ordine dell'elenco: con `id` cambia quella parte (le rivelazioni restano), senza ne crea una. */
  imposta: (oggettoId: number, parti: ParteCorpo[]) => request<PartiDi>("PUT", `/catalogo/oggetti/${oggettoId}/parti`, { parti }),
};
