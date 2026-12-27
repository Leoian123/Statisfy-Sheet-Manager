// Il calendario (D379, D382; `/api/calendario`): la lettura unica di ciò che è datato sull'orologio della campagna.
// Il Master vede tutto (o come un PG, con `pg_id`); il giocatore guarda con un suo PG ciò che il PG sa (la visione).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Innesco } from "./inneschi";
import type { Ticket } from "./tickets";

export type DataLetta = Risposte["DataLetta"];
export type GenereVoce = Risposte["GenereVoce"];
export type EntitaVoce = Risposte["EntitaVoce"];
export type DeltaVoce = Risposte["DeltaVoce"];
export type VoceCalendario = Risposte["VoceCalendario"];
export type EsitoRoutine = Risposte["EsitoRoutine"];
export type LetturaCalendario = Risposte["LetturaCalendario"];

/** D383: un evento personale di un PG (scritto dal giocatore) */
export interface EventoCorpo { testo?: string; prossima_ora?: number | null; ogni_s?: number | null; durata_s?: number | null }
export type EventoNuovo = EventoCorpo & { pg_id: number; testo: string; tra_s?: number | null };
/** D383: la richiesta di un evento del mondo (decisione «evento») */
export type PropostaEvento = EventoNuovo & { pubblico?: boolean; motivazione?: string };

export interface Lettura { da?: number; a?: number; pg_id?: number; generi?: GenereVoce[]; entita?: string[] }

export type Porzione = Risposte["Porzione"];
export interface PorzioneCorpo {
  nome?: string; da_ora?: number; a_ora?: number; prima_s?: number; dopo_s?: number; sessione?: number;
  sessione_ultima?: boolean; generi?: GenereVoce[];
  entita?: { tipo: string; id: number }[]; pg_id?: number | null;
}
export type SessioneTavolo = Risposte["SessioneTavolo"];
export type RaccontoSessione = Risposte["RaccontoSessione"];
export type MisuraCalendario = Risposte["MisuraCalendario"];
export type ContoGenere = Risposte["ContoGenere"];
export type RigaRiepilogo = Risposte["RigaRiepilogo"];
export type LetturaPorzione = Risposte["LetturaPorzione"];
export type Differenza = Risposte["Differenza"];
export type ConfrontoPorzioni = Risposte["ConfrontoPorzioni"];

export const calendarioApi = {
  leggi: (q: Lettura = {}) => {
    const p = new URLSearchParams();
    if (q.da != null) p.set("da", String(q.da));
    if (q.a != null) p.set("a", String(q.a));
    if (q.pg_id != null) p.set("pg_id", String(q.pg_id));
    for (const g of q.generi ?? []) p.append("genere", g);
    for (const e of q.entita ?? []) p.append("entita", e);
    const s = p.toString();
    return request<LetturaCalendario>("GET", `/calendario${s ? `?${s}` : ""}`);
  },
  eventi: () => request<Innesco[]>("GET", "/calendario/eventi"),
  creaEvento: (b: EventoNuovo) => request<Innesco>("POST", "/calendario/eventi", b),
  modificaEvento: (id: number, b: EventoCorpo) => request<Innesco>("PATCH", `/calendario/eventi/${id}`, b),
  eliminaEvento: (id: number) => request<void>("DELETE", `/calendario/eventi/${id}`),
  proponiEvento: (b: PropostaEvento) => request<Ticket>("POST", "/calendario/eventi/proposte", b),
  // D387: le porzioni e il confronto (solo il Master)
  porzioni: () => request<Porzione[]>("GET", "/calendario/porzioni"),
  creaPorzione: (b: PorzioneCorpo) => request<Porzione>("POST", "/calendario/porzioni", b),
  modificaPorzione: (id: number, b: PorzioneCorpo) => request<Porzione>("PATCH", `/calendario/porzioni/${id}`, b),
  eliminaPorzione: (id: number) => request<void>("DELETE", `/calendario/porzioni/${id}`),
  leggiPorzione: (id: number) => request<LetturaPorzione>("GET", `/calendario/porzioni/${id}/lettura`),
  confronta: (a: number, b: number) => request<ConfrontoPorzioni>("GET", `/calendario/confronto?a=${a}&b=${b}`),
  // D389: le sessioni del tavolo (le legge chiunque; l'ora d'inizio la scrive il Master)
  sessioni: () => request<SessioneTavolo[]>("GET", "/calendario/sessioni"),
  correggiSessione: (numero: number, ora_inizio: number | null) =>
    request<SessioneTavolo[]>("PATCH", `/calendario/sessioni/${numero}`, { ora_inizio }),
  /** D406, D444: chi è al tavolo (solo il Master); null toglie la dichiarazione («tutti»), [] = «nessuno» */
  presenti: (numero: number, pg_ids: number[] | null) =>
    request<SessioneTavolo[]>("PUT", `/calendario/sessioni/${numero}/presenti`, { pg_ids }),
  /** D409: il racconto della serata; `pg_id` = il PG con cui guardare */
  racconto: (numero: number, pg_id?: number | null) =>
    request<RaccontoSessione>("GET", `/calendario/sessioni/${numero}/racconto${pg_id != null ? `?pg_id=${pg_id}` : ""}`),
};
