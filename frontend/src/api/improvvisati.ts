/* Gli incantesimi improvvisati (D401–D405, D446, D447): `/api/improvvisati`. Il lancio passa dallo scontro e dal gesto con
   `improvvisato`; qui la bozza (fusione, imitazione), i visti, gli usi da consolidare e i grimori. */
import { request } from "./client";
import type { Mech } from "./mech";
import type { Ticket } from "./tickets";

/** Un incantesimo dato al momento (D401): le sfere per id, il livello richiesto lo conferma il Master. */
export interface Definizione {
  nome: string; descrizione?: string; sfere: number[]; livello_lancio: number; mech: Mech;
  /** Gli incantesimi fusi (D402) e i visti imitati (D403), per id. */
  fonti?: number[]; visti?: number[];
}
/** D446: una parte componibile della fusione, con le sue opzioni (solo valori delle fonti). `valore` è l'indice della
 *  fonte, oppure «tutte» dove la parte si unisce (sfere, effetti dello stesso tipo, etichette, aggiunte). */
export type ValoreParte = number | "tutte";
export interface ParteFusione {
  chiave: string; nome: string; opzioni: { valore: ValoreParte; testo: string }[]; default: ValoreParte; scelta: ValoreParte;
}
export interface Bozza extends Omit<Definizione, "livello_lancio"> {
  livello_lancio: number | null; livello_da_confermare: boolean; mech_testo?: string;
  /** La meccanica nella forma dell'editor (ogni voce per riferimento, D368). */
  mech_nomi?: Mech;
  /** D446: le fonti (in ordine), le parti con le opzioni, le scelte che valgono, quante fonti si fondono al massimo. */
  sorgenti?: { indice: number; tipo: "fonte" | "visto"; id: number; nome: string; livello: number | null }[];
  parti?: ParteFusione[]; scelte?: Record<string, ValoreParte>; fonti_massime?: number; avviso?: string;
}
export interface Visto {
  id: number; at: string; pg_id: number; scontro_id: number | null; uso_id: number | null; abilita_id: number | null;
  chi: { tipo?: string; id?: number; nome: string }; nome: string; descrizione: string; sfere: { id: number; nome: string }[];
}
export interface UsoImprovvisato {
  id: number; at: string; livello_lancio: number | null; overcast: boolean; definizione: Definizione;
  backlash?: { avvenuto?: boolean } | null;
}
export interface Grimorio {
  oggetto_istanza_id: number; oggetto_id: number; nome: string; slot: number; liberi: number;
  /** D447: le richieste del grimorio in attesa (ognuna tiene il suo slot) */
  in_attesa?: number;
  scritti: { abilita_id: number; nome: string; uso_id: number | null; scritto_at: string }[];
}
export interface ImprovvisatiPg {
  usi: UsoImprovvisato[]; grimori: Grimorio[];
  /** `studiata` = il PG ne conosce la conoscenza; le altre valgono grado 0 (D403). */
  sfere: { id: number; codice: string; nome: string; studiata: boolean }[];
  incantesimi: { id: number; nome: string; livello_lancio: number | null }[];
}

export const improvvisatiApi = {
  pg: (pgId: number) => request<ImprovvisatiPg>("GET", `/improvvisati/pg/${pgId}`),
  visti: (pgId: number) => request<{ visti: Visto[] }>("GET", `/improvvisati/visti?pg_id=${pgId}`),
  bozza: (pgId: number, fonti: number[], visti: number[], scelte: Record<string, ValoreParte> = {}) =>
    request<Bozza>("POST", "/improvvisati/bozza", { pg_id: pgId, fonti, visti, scelte }),
  /** D447: il grimorio insegna a creare un incantesimo: le parole del giocatore, il Master lo contestualizza. */
  grimorio: (pgId: number, oggettoIstanzaId: number, descrizione: string, nome = "", motivazione = "") =>
    request<Ticket>("POST", "/improvvisati/grimorio", { pg_id: pgId, oggetto_istanza_id: oggettoIstanzaId, descrizione, nome, motivazione }),
  proponi: (pgId: number, definizione: Definizione, motivazione = "") =>
    request<Ticket>("POST", "/improvvisati/proposta", { pg_id: pgId, definizione, motivazione }),
  consolida: (usoId: number, modo: "pratica" | "grimorio", oggettoIstanzaId?: number) =>
    request<{ richiesta: Ticket }>(
      "POST", `/improvvisati/usi/${usoId}/consolida`, { modo, ...(oggettoIstanzaId != null ? { oggetto_istanza_id: oggettoIstanzaId } : {}) }),
};

/** L'id del PG dietro un combattente dello scontro (`rif` = «pg:<id>»), o null. */
export const pgDelRif = (rif: string | undefined) => (rif?.startsWith("pg:") ? Number(rif.slice(3)) || null : null);
