// La visione (D354, D371–D373, `/api/visione`, solo il Master): chi vede che cosa, con che grado, perché. Il lettore è
// il server (app/visione.py); qui solo le rotte per la pagina «Visione» e la finestra «Rivela a…» (passo 5).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import { voc } from "../lib/vocabolari";

const V = "/visione";
const enc = encodeURIComponent;

export type TipoOss = Risposte["TipoOss"];
export type TipoDatoVisione = Risposte["TipoDatoVisione"];
export interface Rif<T extends string = string> { tipo: T; id: number; nome?: string }

// D524: quali dati sono narrativi o portatori, i nomi dei tipi e dei campi e la scala dei gradi arrivano dal server
// (`GET /api/rules`, `vocabolari.visione`): si leggono con le funzioni qui sotto.
const nomeIn = (l: { v: string; nome: string }[], v: string): string => l.find((x) => x.v === v)?.nome ?? v;
export const eNarrativo = (t: TipoDatoVisione): boolean => voc().visione.narrativo.includes(t);
export const ePortatore = (t: TipoDatoVisione): boolean => voc().visione.portatori.includes(t);
export const nomeTipoOss = (t: TipoOss): string => nomeIn(voc().visione.osservatori, t);
export const nomeTipoDato = (t: TipoDatoVisione): string => nomeIn(voc().visione.dati, t);
export const nomeCampo = (c: string): string => nomeIn(voc().visione.campi, c);
export const campiVisione = () => voc().visione.campi;
export const gradiVisione = (): string[] => voc().visione.gradi;

export type Visione = Risposte["Visione"];
export type ElencoVisioni = Risposte["ElencoVisioni"];
export type Scelte = Risposte["Scelte"];
export type Fonte = Risposte["Fonte"];
export type SpiegazioneVisione = Risposte["VisioneSpiegaNuovoEsito"];

export interface VisioneIn {
  osservatore: Rif<TipoOss>;
  dato: Rif<TipoDatoVisione>;
  campo?: string;
  grado: number;
  nota?: string;
  dal?: number;  // D592: da quando vale; senza, da adesso
}

const solo = <T extends string>(r: Rif<T>) => ({ tipo: r.tipo, id: r.id });

export const visioneApi = {
  /** Tutte le righe scritte, oppure quelle su un dato (la finestra «Rivela a…»). */
  elenco: (dato?: Rif<TipoDatoVisione> | null) =>
    request<ElencoVisioni>("GET", dato ? `${V}?dato_tipo=${enc(dato.tipo)}&dato_id=${enc(dato.id)}` : V),
  scelte: () => request<Scelte>("GET", `${V}/scelte`),
  scrivi: (b: VisioneIn) =>
    request<Visione>("PUT", V, { osservatore: solo(b.osservatore), dato: solo(b.dato), campo: b.campo ?? "", grado: b.grado, nota: b.nota ?? "", dal: b.dal }),
  togli: (id: number) => request<void>("DELETE", `${V}/${enc(id)}`),
  spiega: (osservatore: Rif<TipoOss>, dato: Rif<TipoDatoVisione>, campo = "") =>
    request<Risposte["VisioneSpiegaNuovoEsito"]>("POST", `${V}/spiega`, { osservatore: solo(osservatore), dato: solo(dato), campo }),
};
