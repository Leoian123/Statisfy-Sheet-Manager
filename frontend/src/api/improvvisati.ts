/* Gli incantesimi improvvisati (D401–D405, D446, D447): `/api/improvvisati`. Il lancio passa dallo scontro e dal gesto con
   `improvvisato`; qui la bozza (fusione, imitazione), i visti, gli usi da consolidare e i grimori. */
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Ticket } from "./tickets";

export type Definizione = Risposte["Definizione"];
export type ValoreParte = Risposte["ValoreParte"];
export type ParteFusione = Risposte["ParteFusione"];
export type BozzaImprovvisata = Risposte["BozzaImprovvisata"];
export type Visto = Risposte["Visto"];
export type UsoImprovvisato = Risposte["UsoImprovvisato"];
export type Grimorio = Risposte["Grimorio"];
export type ImprovvisatiPg = Risposte["ImprovvisatiPg"];

export const improvvisatiApi = {
  pg: (pgId: number) => request<ImprovvisatiPg>("GET", `/improvvisati/pg/${pgId}`),
  visti: (pgId: number) => request<Risposte["ImprovvisatiVistiEsito"]>("GET", `/improvvisati/visti?pg_id=${pgId}`),
  bozza: (pgId: number, fonti: number[], visti: number[], scelte: Record<string, ValoreParte> = {}) =>
    request<BozzaImprovvisata>("POST", "/improvvisati/bozza", { pg_id: pgId, fonti, visti, scelte }),
  /** D447: il grimorio insegna a creare un incantesimo: le parole del giocatore, il Master lo contestualizza. */
  grimorio: (pgId: number, oggettoIstanzaId: number, descrizione: string, nome = "", motivazione = "") =>
    request<Ticket>("POST", "/improvvisati/grimorio", { pg_id: pgId, oggetto_istanza_id: oggettoIstanzaId, descrizione, nome, motivazione }),
  proponi: (pgId: number, definizione: Definizione, motivazione = "") =>
    request<Ticket>("POST", "/improvvisati/proposta", { pg_id: pgId, definizione, motivazione }),
  consolida: (usoId: number, modo: "pratica" | "grimorio", oggettoIstanzaId?: number) =>
    request<Risposte["ImprovvisatiUsiConsolidaNuovoEsito"]>(
      "POST", `/improvvisati/usi/${usoId}/consolida`, { modo, ...(oggettoIstanzaId != null ? { oggetto_istanza_id: oggettoIstanzaId } : {}) }),
};

/** L'id del PG dietro un combattente dello scontro (`rif` = «pg:<id>»), o null. */
export const pgDelRif = (rif: string | undefined) => (rif?.startsWith("pg:") ? Number(rif.slice(3)) || null : null);
