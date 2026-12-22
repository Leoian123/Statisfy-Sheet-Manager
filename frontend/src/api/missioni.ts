// Le missioni (D244–D275, `/api/missioni`): scrive solo il Master (D246), il giocatore legge ciò che i suoi PG conoscono
// (D250) e propone o condivide. Tutto per id; le regole le applica solo il server. Qui anche l'orologio della campagna
// (D261, D269: `/api/tempo/orologio`), che le scadenze dei finali leggono.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { RigaConcessione, BonusCorpo } from "./titoli";
import type { Ticket } from "./tickets";

/** D335: la reputazione come ricompensa, come si manda (verso il committente o un bersaglio per id). */
export interface RepMissioneIn { verso: string; id?: number; valore: number }

const enc = encodeURIComponent;
const M = "/missioni";

export type EntitaM = Risposte["EntitaM"];
export type Ricompensa = Risposte["Ricompensa"];
export interface RicompensaIn {
  testo?: string; voce_id?: number | null; rarita?: string | null; quantita?: number | null; per_ciascuno?: boolean; durata_s?: number | null;
  toglie?: boolean;
}
export type Obiettivo = Risposte["Obiettivo"];
export type StatoFinale = Risposte["StatoFinale"];
export type Finale = Risposte["Finale"];
export type MembroMissione = Risposte["MembroMissione"];
export type Consegna = Risposte["Consegna"];
export type CambioReputazione = Risposte["CambioReputazione"];
export type Resoconto = Risposte["Resoconto"];
export type EsitoAperto = Risposte["EsitoAperto"];
export type ExpData = Risposte["ExpData"];
export type Incassano = Risposte["Incassano"];
export type ObiettivoRiferito = Risposte["ObiettivoRiferito"];
export type Report = Risposte["Report"];
export type Partecipazione = Risposte["Partecipazione"];
export type RigaConoscenza = Risposte["RigaConoscenza"];
export type Missione = Risposte["Missione"];
export type OffertaPng = Risposte["OffertaPng"];
export type TipoAvviso = Risposte["TipoAvviso"];
export type Avviso = Risposte["Avviso"];
export type OffertaMissione = Risposte["OffertaMissione"];
export type ElencoMissioni = Risposte["ElencoMissioni"];
export type DestinatariMissione = Risposte["DestinatariMissione"];
/** D254, D275: la missione che un giocatore propone per un suo PG, con la sua rarità. */
export interface PropostaMissione {
  pg_id: number; titolo: string; descrizione?: string; rarita: string; livello_consigliato?: number | null; motivazione?: string;
}
export type VoceEditor = Risposte["VoceEditor"];

export interface MissioneCorpo {
  titolo?: string; rarita?: string; livello_consigliato?: number | null; descrizione?: string | null;
  origine?: { tipo: TipoPortatore | "mondo"; id?: number | null } | null;
  max_chiusure?: number | null; max_per_titolare?: number | null; pubblica?: boolean;
  allegati?: { tipo: TipoPortatore | "voce"; id: number; nota?: string }[];
}
export type Titolare = { tipo: "pg" | "gruppo"; id: number };
export type Committente = { tipo: TipoPortatore | "mondo" | "nessuno"; id?: number | null };
export interface ObiettivoCorpo {
  missione_id?: number; partecipazione_id?: number; testo: string; conteggio_totale?: number | null; conteggio?: number; segreto?: boolean;
}
export interface ObiettivoModifica {
  testo?: string; conteggio_totale?: number | null; conteggio?: number; spuntato?: boolean; rivelato?: boolean; ordine?: number;
  reputazione?: RepMissioneIn[];
}
export interface FinaleCorpo {
  missione_id?: number; partecipazione_id?: number; titolo?: string; descrizione?: string | null; fallimento?: boolean;
  committente?: Committente | null; segreto?: boolean; scadenza_s?: number | null; apre_missione_id?: number | null;
  condizioni?: number[]; ricompense?: RicompensaIn[]; reputazione?: RepMissioneIn[];
  /** D509: l'EXP del finale in % di un livello; null o 0 = nessuna */
  exp_pct?: number | null;
  // solo nella modifica
  rivelato?: boolean; secondi_rimasti?: number | null; scadenza_vista?: boolean; ordine?: number;
}
export interface ConoscenzaCorpo {
  pg_id?: number; gruppo_id?: number; missione_id?: number; obiettivo_id?: number; finale_id?: number; conosce: boolean | null;
}
export interface ConcessioniCorpo { concessioni?: RigaConcessione[]; bonus?: BonusCorpo[] }
export type ConNota = Risposte["ConNota"];
export type EsitoChiusura = Risposte["EsitoChiusura"];
/** D509: la chiusura come si manda. */
export interface ChiusuraCorpo {
  finale_id: number; incassano?: Incassano | null; ricompense: RicompensaIn[];
  /** vuota = l'EXP del finale; 0 = nessuna */
  exp_pct?: number | null;
  obiettivi_aperti?: { obiettivo_id: number; esito: EsitoAperto }[];
  apri_nuova?: boolean;
}

export const missioniApi = {
  /** `pgId` = ciò che conosce quel PG soltanto (la scheda del PG, scelta 3927) */
  elenco: (pgId?: number | null) => request<ElencoMissioni>("GET", pgId != null ? `${M}?pg_id=${enc(pgId)}` : M),
  destinatari: () => request<DestinatariMissione>("GET", `${M}/destinatari`),
  dettaglio: (id: number) => request<Missione>("GET", `${M}/${enc(id)}`),
  avvisi: () => request<Risposte["MissioniAvvisiEsito"]>("GET", `${M}/avvisi`),
  voci: () => request<Risposte["MissioniVociEsito"]>("GET", `${M}/voci`),
  crea: (b: MissioneCorpo & { titolo: string; rarita: string }) => request<Missione>("POST", M, b),
  modifica: (id: number, b: MissioneCorpo) => request<Missione>("PATCH", `${M}/${enc(id)}`, b),
  elimina: (id: number) => request<void>("DELETE", `${M}/${enc(id)}`),
  concessioni: (id: number, b: ConcessioniCorpo) => request<ConNota>("PUT", `${M}/${enc(id)}/concessioni`, b),
  concessioniPartecipazione: (pid: number, b: ConcessioniCorpo) =>
    request<Risposte["MissioniPartecipazioniConcessioniScrittoEsito"]>("PUT", `${M}/partecipazioni/${enc(pid)}/concessioni`, b),
  apri: (id: number, titolare: Titolare, incassano?: Incassano | null) =>
    request<Missione & { partecipazione_id: number }>("POST", `${M}/${enc(id)}/partecipazioni`, { titolare, ...(incassano ? { incassano } : {}) }),
  incassano: (pid: number, incassano: Incassano | null) => request<Missione>("PATCH", `${M}/partecipazioni/${enc(pid)}`, { incassano }),
  annulla: (pid: number) => request<Missione | Record<string, never>>("DELETE", `${M}/partecipazioni/${enc(pid)}`),
  chiudi: (pid: number, b: ChiusuraCorpo) =>
    request<EsitoChiusura>("POST", `${M}/partecipazioni/${enc(pid)}/chiudi`, b),
  successiva: (pid: number, apri: boolean, incassano?: Incassano | null) =>
    request<Risposte["MissioniPartecipazioniSuccessivaNuovoEsito"]>("POST", `${M}/partecipazioni/${enc(pid)}/successiva`, { apri, ...(incassano ? { incassano } : {}) }),
  obiettivo: (b: ObiettivoCorpo) => request<Risposte["MissioniObiettiviNuovoEsito"]>("POST", `${M}/obiettivi`, b),
  modificaObiettivo: (oid: number, b: ObiettivoModifica) => request<Missione>("PATCH", `${M}/obiettivi/${enc(oid)}`, b),
  eliminaObiettivo: (oid: number) => request<Missione>("DELETE", `${M}/obiettivi/${enc(oid)}`),
  finale: (b: FinaleCorpo & { titolo: string }) => request<Risposte["MissioniFinaliNuovoEsito"]>("POST", `${M}/finali`, b),
  modificaFinale: (fid: number, b: FinaleCorpo) => request<Missione>("PATCH", `${M}/finali/${enc(fid)}`, b),
  eliminaFinale: (fid: number) => request<Missione>("DELETE", `${M}/finali/${enc(fid)}`),
  conoscenza: (b: ConoscenzaCorpo) => request<Missione>("PUT", `${M}/conoscenza`, b),
  offerte: () => request<Risposte["MissioniOfferteEsito"]>("GET", `${M}/offerte`),
  condividi: (pid: number, b: { da_pg_id: number; a_pg_id?: number; a_gruppo_id?: number; con_progresso: boolean }) =>
    request<OffertaMissione>("POST", `${M}/partecipazioni/${enc(pid)}/condividi`, b),
  decidiOfferta: (oid: number, esito: "accetta" | "rifiuta" | "ritira") => request<OffertaMissione>("POST", `${M}/offerte/${enc(oid)}`, { esito }),
  proponi: (b: PropostaMissione) => request<Ticket>("POST", `${M}/proposte`, b),
  /** D279: il titolare riferisce al PG committente (vuoto = l'unico committente PG) */
  report: (pid: number, b: { da_pg_id: number; a_pg_id?: number | null; nota: string; obiettivi?: number[] }) =>
    request<Risposte["MissioniPartecipazioniReportNuovoEsito"]>("POST", `${M}/partecipazioni/${enc(pid)}/report`, b),
  /** D558: il giocatore dice fatto un passo: una richiesta al Master, che lo spunta se accetta */
  passoFatto: (oid: number, b: { pg_id: number; nota: string }) =>
    request<Ticket>("POST", `${M}/obiettivi/${enc(oid)}/fatto`, b),
  /** D280: il giocatore prende da sé una missione che conosce, per il suo PG o per il suo gruppo */
  prendi: (mid: number, b: { pg_id: number; per_gruppo?: boolean }) =>
    request<Missione & { partecipazione_id: number }>("POST", `${M}/${enc(mid)}/prendi`, b),
  /** D509: il Master offre la missione a un PG da parte di un PNG */
  offriDaPng: (mid: number, b: { a_pg_id: number; da_npc_id: number; nota?: string }) =>
    request<Risposte["MissioniOffertePngNuovoEsito"]>("POST", `${M}/${enc(mid)}/offerte-png`, b),
  /** D509: il giocatore accetta (come «Me la prendo») o rifiuta; il Master ritira */
  decidiOffertaPng: (oid: number, esito: "accetta" | "rifiuta" | "ritira", per_gruppo = false) =>
    request<OffertaPng>("POST", `${M}/offerte-png/${enc(oid)}`, { esito, per_gruppo }),
};

export type ScadenzaAttraversata = Risposte["ScadenzaAttraversata"];
export type Orologio = Risposte["Orologio"];

/** L'orologio della campagna (D261, D269): secondi di gioco dall'apertura dell'MMO. Solo il Master. */
export const orologioApi = {
  leggi: () => request<Orologio>("GET", "/tempo/orologio"),
  /** `anteprima` = non cambia nulla: dice solo le scadenze che l'ora nuova attraverserebbe */
  regola: (ora_gioco: number, anteprima: boolean) =>
    request<Risposte["TempoOrologioScrittoEsito"]>("PUT", "/tempo/orologio", { ora_gioco, anteprima }),
};
