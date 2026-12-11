// Le concessioni di ogni fonte per tipo e id (D515, blocco 2; `/api/fonti`), solo Master: un'organizzazione, un rango,
// un possedimento, un tipo di possedimento, un contesto, una dotazione. E il ramo d'abilità proposto per una fonte («Proponi un
// ramo»): l'abbozzo, poi una richiesta di decisione che il Master accetta da Richieste (D13, D20).
import { request } from "./client";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, ValeSe } from "./titoli";

const enc = encodeURIComponent;
const F = "/fonti";

/** I tipi di fonte che si scrivono da qui (`fonti_mondo.TIPI` sul server). */
export type TipoFonte = "regno" | "rango" | "possedimento" | "tipo_possedimento" | "contesto" | "dotazione";
export interface FonteRif { tipo: TipoFonte; id: number }
export interface ConcessioniFonte {
  fonte: { tipo: TipoFonte; id: number; nome: string; tipo_nome: string };
  /** gli stati in cui la fonte si detiene (un luogo: «vive», «si_trova»); vuoto per le altre */
  stati: { vale_se: ValeSe; nome: string }[];
  /** come nasce una concessione nuova (risposta 1: un rango e un'attività vincolano, il resto consegna) */
  vincolata_proposta: boolean;
  concessioni: Concessione[]; concedibili: Concedibili; note: string[];
}
export interface ContenutoRamo {
  nome: string; descrizione: string; deriva_da_id: number; categoria_id: number | null; fonte: FonteRif;
  concessione: { vincolata: boolean | null; grado: number | null; vale_se: ValeSe | null; limite_consegne: number | null };
}
export interface RichiestaRamo { ticket_id: number | null; titolo: string; testo: string; contenuto: ContenutoRamo }
/** `GET /fonti/rami/vocabolario`: le skill madri, le categorie, i tipi di fonte (stati, proposta) e le fonti, per id. */
export interface VocabolarioRami {
  skill: { deriva_da_id: number; nome: string; categoria_id: number | null; x: number; rami: string[] }[];
  categorie: { categoria_id: number; nome: string }[];
  tipi_fonte: { tipo: TipoFonte; nome: string; stati: { vale_se: ValeSe; nome: string }[]; vincolata_proposta: boolean }[];
  fonti: { tipo: TipoFonte; id: number; nome: string; concede: string[] }[];
}

export const fontiApi = {
  leggi: (f: FonteRif) => request<ConcessioniFonte>("GET", `${F}/${enc(f.tipo)}/${enc(f.id)}/concessioni`),
  scrivi: (f: FonteRif, b: { concessioni?: RigaConcessione[]; bonus?: BonusCorpo[] }) =>
    request<ConcessioniFonte>("PUT", `${F}/${enc(f.tipo)}/${enc(f.id)}/concessioni`, b),
  bozzaRamo: (fonte: FonteRif, deriva_da_id: number) => request<ContenutoRamo>("POST", `${F}/rami/bozza`, { fonte, deriva_da_id }),
  vocabolarioRami: () => request<VocabolarioRami>("GET", `${F}/rami/vocabolario`),
  proponiRami: (rami: ContenutoRamo[], prova = false) =>
    request<{ prova: boolean; richieste: RichiestaRamo[] }>("POST", `${F}/rami`, { rami, prova }),
};
