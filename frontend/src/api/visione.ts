// La visione (D354, D371–D373, `/api/visione`, solo il Master): chi vede che cosa, con che grado, perché. Il lettore è
// il server (app/visione.py); qui solo le rotte per la pagina «Visione» e la finestra «Rivela a…» (passo 5).
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import { voc } from "../lib/vocabolari";

const V = "/visione";
const enc = encodeURIComponent;

export type TipoOss = TipoPortatore | "organizzazione";
export type TipoDato = TipoPortatore | "status" | "legame" | "segreto" | "missione" | "obiettivo" | "finale" | "relazione"
  // D382: i fatti nel tempo che il calendario mostra
  | "innesco" | "seggio" | "vassallaggio" | "evento_regno" | "evento_reputazione" | "posizione"
  // D489 (revisione 0114): il regno in sé, per i regni nascosti
  | "regno"
  // D507 (revisione 0122): una parte del testo di un oggetto
  | "parte"
  // D508 (revisione 0125): un altro nome di un PNG
  | "alias";
export interface Rif<T extends string = string> { tipo: T; id: number; nome?: string }

// D524: quali dati sono narrativi o portatori, i nomi dei tipi e dei campi e la scala dei gradi arrivano dal server
// (`GET /api/rules`, `vocabolari.visione`): si leggono con le funzioni qui sotto.
const nomeIn = (l: { v: string; nome: string }[], v: string): string => l.find((x) => x.v === v)?.nome ?? v;
export const eNarrativo = (t: TipoDato): boolean => voc().visione.narrativo.includes(t);
export const ePortatore = (t: TipoDato): boolean => voc().visione.portatori.includes(t);
export const nomeTipoOss = (t: TipoOss): string => nomeIn(voc().visione.osservatori, t);
export const nomeTipoDato = (t: TipoDato): string => nomeIn(voc().visione.dati, t);
export const nomeCampo = (c: string): string => nomeIn(voc().visione.campi, c);
export const campiVisione = () => voc().visione.campi;
export const gradiVisione = (): string[] => voc().visione.gradi;

export interface Visione {
  id: number;
  osservatore: Rif<TipoOss> & { nome: string };
  dato: Rif<TipoDato> & { nome: string };
  campo: string;
  grado: number;
  nome_grado: string;
  fonte: "master" | "altri";
  da: { tipo: TipoPortatore; id: number; nome: string } | null;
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
