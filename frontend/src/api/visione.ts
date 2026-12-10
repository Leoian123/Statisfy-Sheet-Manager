// La visione (D354, D371–D373, `/api/visione`, solo il Master): chi vede che cosa, con che grado, perché. Il lettore è
// il server (app/visione.py); qui solo le rotte per la pagina «Visione» e la finestra «Rivela a…» (passo 5).
import { request } from "./client";

const V = "/visione";
const enc = encodeURIComponent;

export type TipoOss = "pg" | "npc" | "creatura" | "organizzazione";
export type TipoDato = "pg" | "npc" | "creatura" | "status" | "legame" | "segreto" | "missione" | "obiettivo" | "finale" | "relazione"
  // D382: i fatti nel tempo che il calendario mostra
  | "innesco" | "seggio" | "vassallaggio" | "evento_regno" | "evento_reputazione" | "posizione"
  // D489 (revisione 0114): il regno in sé, per i regni nascosti
  | "regno"
  // D507 (revisione 0122): una parte del testo di un oggetto
  | "parte"
  // D508 (revisione 0125): un altro nome di un PNG
  | "alias";
export interface Rif<T extends string = string> { tipo: T; id: number; nome?: string }

/** Il narrativo è sì/no: grado 0 (non lo sa) o 3 (lo sa), senza campo (D373). */
export const NARRATIVO: TipoDato[] = ["legame", "segreto", "missione", "obiettivo", "finale", "relazione",
  "innesco", "seggio", "vassallaggio", "evento_regno", "evento_reputazione", "posizione", "regno", "parte", "alias"];
export const PORTATORI: TipoDato[] = ["pg", "npc", "creatura"];

export const NOMI_TIPO_OSS: Record<TipoOss, string> = { pg: "PG", npc: "PNG", creatura: "Esemplare", organizzazione: "Organizzazione" };
export const NOMI_TIPO_DATO: Record<TipoDato, string> = {
  pg: "PG", npc: "PNG", creatura: "Esemplare", status: "Status", legame: "Legame", segreto: "Segreto di un legame",
  missione: "Missione", obiettivo: "Obiettivo", finale: "Finale", relazione: "Relazione fra regni",
  innesco: "Innesco", seggio: "Mandato di un seggio", vassallaggio: "Vassallaggio", evento_regno: "Storia dei regni",
  evento_reputazione: "Cambio di reputazione", posizione: "Posizione di un possedimento",
  regno: "Regno nascosto", parte: "Parte del testo di un oggetto",
  alias: "Altro nome di un PNG",
};
export const NOMI_CAMPI: Record<string, string> = {
  "": "tutto", vita: "vita", risorse: "risorse", statistiche: "statistiche", livello: "livello", difese: "difese",
  status: "status", abilita: "abilità", legame: "legame del pet",
};

export interface Visione {
  id: number;
  osservatore: Rif<TipoOss> & { nome: string };
  dato: Rif<TipoDato> & { nome: string };
  campo: string;
  grado: number;
  nome_grado: string;
  fonte: "master" | "altri";
  da: { tipo: "pg" | "npc"; id: number; nome: string } | null;
  nota: string;
  at: string;
}

export interface Elenco { visioni: Visione[]; gradi: string[]; campi: string[] }
export interface Scelte { osservatori: (Rif<TipoOss> & { nome: string })[]; dati: (Rif<TipoDato> & { nome: string })[] }
export interface Fonte { fonte: string; grado: number; nome_grado: string; perche: string; riga_id: number | null }
export interface Spiegazione { grado: number; nome_grado: string; fonti: Fonte[] }

export interface VisioneIn {
  osservatore: Rif<TipoOss>;
  dato: Rif<TipoDato>;
  campo?: string;
  grado: number;
  nota?: string;
}

const solo = <T extends string>(r: Rif<T>) => ({ tipo: r.tipo, id: r.id });

export const visioneApi = {
  /** Tutte le righe scritte, oppure quelle su un dato (la finestra «Rivela a…»). */
  elenco: (dato?: Rif<TipoDato> | null) =>
    request<Elenco>("GET", dato ? `${V}?dato_tipo=${enc(dato.tipo)}&dato_id=${enc(dato.id)}` : V),
  scelte: () => request<Scelte>("GET", `${V}/scelte`),
  scrivi: (b: VisioneIn) =>
    request<Visione>("PUT", V, { osservatore: solo(b.osservatore), dato: solo(b.dato), campo: b.campo ?? "", grado: b.grado, nota: b.nota ?? "" }),
  togli: (id: number) => request<void>("DELETE", `${V}/${enc(id)}`),
  spiega: (osservatore: Rif<TipoOss>, dato: Rif<TipoDato>, campo = "") =>
    request<Spiegazione & { campo: string }>("POST", `${V}/spiega`, { osservatore: solo(osservatore), dato: solo(dato), campo }),
};
