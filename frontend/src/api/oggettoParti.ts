// Il testo dell'oggetto a parti (D507, revisione 0122), solo Master: le parti del testo di un oggetto del catalogo.
// Una parte si legge con un'abilità a un grado minimo o con una rivelazione del Master (la visione, dato «parte»);
// si aggiunge al testo letto fin lì o lo sostituisce. Il giocatore riceve solo il testo che il suo PG legge
// (`descrizione` della copia); il Master riceve anche `parti` su ogni copia. Le regole stanno nel server.
import { request } from "./client";

export type ModoParte = "aggiunge" | "sostituisce";

export interface ParteOggetto {
  id: number; ordine: number; testo: string; modo: ModoParte;
  /** l'abilità che fa leggere la parte (per id) e il grado minimo (vuoto = 1); senza abilità solo per rivelazione */
  abilita_id: number | null; abilita_nome: string | null; grado_min: number | null;
  /** la condizione a parole */
  condizione: string;
}
/** Su una copia, per il Master: se il portatore la legge adesso e perché. */
export interface ParteLetta extends ParteOggetto { letta: boolean; perche: string }

export interface PartiDi { oggetto_id: number; descrizione: string; parti: ParteOggetto[] }
export interface ParteCorpo { id?: number; testo: string; modo: ModoParte; abilita_id?: number | null; grado_min?: number | null }

export const NOMI_MODO: Record<ModoParte, string> = { aggiunge: "si aggiunge", sostituisce: "sostituisce il testo di prima" };

export const partiApi = {
  di: (oggettoId: number) => request<PartiDi>("GET", `/catalogo/oggetti/${oggettoId}/parti`),
  /** Le scrive tutte nell'ordine dell'elenco: con `id` cambia quella parte (le rivelazioni restano), senza ne crea una. */
  imposta: (oggettoId: number, parti: ParteCorpo[]) => request<PartiDi>("PUT", `/catalogo/oggetti/${oggettoId}/parti`, { parti }),
};
