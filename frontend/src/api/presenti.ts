// I presenti dei PG, la frontiera, il fermo e i contatti (D468–D474, `/api/presenti`, solo il Master); il recupero di
// chi è indietro (D541), anche per il giocatore del PG.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type PresentePg = Risposte["PresentePg"];
export type Contatto = Risposte["Contatto"];
export type AvvisoEvento = Risposte["AvvisoEvento"];
export type QuadroPresenti = Risposte["QuadroPresenti"];
export type RecuperoMete = Risposte["RecuperoMete"];
export type RecuperoRisposta = Risposte["RecuperoRisposta"];
export type RecuperoEsito = Risposte["RecuperoEsito"];
export type SceltaContatto = "canone" | "paradosso" | "backlash";

export const presentiApi = {
  quadro: () => request<QuadroPresenti>("GET", "/presenti"),
  conta: (pgId: number, inConta: boolean) => request<QuadroPresenti>("PUT", `/presenti/${pgId}/conta`, { in_conta: inConta }),
  fermo: (pgId: number, fermo: boolean) => request<QuadroPresenti>("PUT", `/presenti/${pgId}/fermo`, { fermo }),
  contatti: (tutti = false) => request<Contatto[]>("GET", `/presenti/contatti${tutti ? "?tutti=true" : ""}`),
  decidi: (id: number, scelta: SceltaContatto, fascia?: string | null, nota = "") =>
    request<Contatto>("POST", `/presenti/contatti/${id}/decisione`, { scelta, ...(scelta === "backlash" ? { fascia } : {}), nota }),
  partecipanti: (innescoId: number) => request<Risposte["PresentiEventiPartecipantiEsito"]>("GET", `/presenti/eventi/${innescoId}/partecipanti`),
  impostaPartecipanti: (innescoId: number, pgIds: number[]) =>
    request<Risposte["PresentiEventiPartecipantiEsito"]>("PUT", `/presenti/eventi/${innescoId}/partecipanti`, { pg_ids: pgIds }),
  mete: (pgId: number) => request<RecuperoMete>("GET", `/presenti/${pgId}/recupero`),
  recupero: (pgId: number, finoA: number, motivazione = "") =>
    request<RecuperoRisposta>("POST", `/presenti/${pgId}/recupero`, { fino_a: finoA, motivazione }),
};
