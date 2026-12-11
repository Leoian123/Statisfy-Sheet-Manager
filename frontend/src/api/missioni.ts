// Le missioni (D244–D275, `/api/missioni`): scrive solo il Master (D246), il giocatore legge ciò che i suoi PG conoscono
// (D250) e propone o condivide. Tutto per id; le regole le applica solo il server. Qui anche l'orologio della campagna
// (D261, D269: `/api/tempo/orologio`), che le scadenze dei finali leggono.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { Concedibili, Concessione, RigaConcessione, BonusCorpo } from "./titoli";
import type { Ticket } from "./tickets";
import type { RepMissione } from "../lib/organizzazioniMaster";

/** D335: la reputazione come ricompensa, come si manda (verso il committente o un bersaglio per id). */
export interface RepMissioneIn { verso: string; id?: number; valore: number }

const enc = encodeURIComponent;
const M = "/missioni";

/** Un'entità come la rende il server: "assente" = c'era e non c'è più (resta il nome di allora, D263). */
export interface EntitaM {
  tipo: TipoPortatore | "gruppo" | "voce" | "mondo" | "nessuno" | "assente";
  id: number | null; nome: string; presente: boolean; voce_tipo?: string;
}
export interface Ricompensa {
  id: number; testo: string; voce: { id: number; nome: string; tipo: string } | null;
  rarita: string | null; rarita_id?: number | null; rarita_nome: string; quantita: number | null; per_ciascuno: boolean;
  /** D272: per uno status; vuota = la durata suggerita dal catalogo */
  durata_s: number | null;
  /** D342: la voce si toglie a chi incassa invece di darla (uno status e i suoi derivati: una maledizione) */
  toglie?: boolean;
}
export interface RicompensaIn {
  testo?: string; voce_id?: number | null; rarita?: string | null; quantita?: number | null; per_ciascuno?: boolean; durata_s?: number | null;
  toglie?: boolean;
}
export interface Obiettivo {
  id: number; testo: string; ordine: number; conteggio: number; conteggio_totale: number | null;
  segreto: boolean; rivelato: boolean; spuntato: boolean; spuntato_at: string | null;
  /** D387: l'ora di gioco della spunta (null: non spuntato, o spuntato prima che si ricordasse) */
  spuntato_ora?: number | null;
  /** D335: la reputazione che dà quando è fatto */
  reputazione?: RepMissione[];
}
export type StatoFinale = "aperto" | "scaduto" | "raggiunto";
export interface Finale {
  id: number; titolo: string; descrizione: string | null; ordine: number; fallimento: boolean;
  committente: EntitaM & { vivo: boolean }; segreto: boolean; rivelato: boolean;
  scadenza_s: number | null; scade_a: number | null; secondi_rimasti: number | null;
  calendario: { secondi: number } | null; stato: StatoFinale; scadenza_vista: boolean;
  condizioni: number[]; pronto: boolean; ricompense: Ricompensa[]; apre_missione: { id: number; titolo: string } | null;
  /** D335: la reputazione che dà quando è raggiunto */
  reputazione?: RepMissione[];
  /** D509: l'EXP che dà, intera a ogni PG che incassa, in % di un livello; null = nessuna */
  exp_pct?: number | null;
}
export interface Membro { tipo: TipoPortatore | "assente"; id: number | null; nome: string }
export interface Consegna {
  ricompensa_id: number; voce_id: number | null; voce: string | null; a: { tipo: string; id: number | null; nome: string };
  consegnata: boolean; note: string[];
}
/** D335, scelta 4281: un cambio di reputazione della chiusura, come lo scrive il resoconto: da quale finale o
 *  obiettivo (`da`), verso chi (`verso`: il tipo, o «committente»), di quanto, e per ogni PG il bersaglio, il valore
 *  nuovo e la fascia; `note` se non è cambiata (il committente non è un PNG, il bersaglio non c'è più). */
export interface CambioReputazione {
  verso: string; da: string; valore: number;
  a: { pg: { id: number; nome: string }; bersaglio: { tipo: string; id: number | null; nome: string }; valore: number; fascia: string }[];
  note: string[];
}
export interface Resoconto {
  /** `obiettivi` = quanti; gli altri elenchi sono id */
  finale_id: number; finale: string; fallimento: boolean; obiettivi: number; obiettivi_fatti: number[];
  segreti: { obiettivi: number[]; finali: number[] }; segreti_rivelati: { obiettivi: number[]; finali: number[] };
  finali_scaduti: number[]; secondi_impiegati: number; incassano: { tipo: string; id: number | null; nome: string }[];
  capogruppo: { tipo: string; id: number; nome: string } | null; consegne?: Consegna[]; reputazione?: CambioReputazione[];
  /** D509: l'EXP data a ogni PG che incassa */
  exp?: ExpData[];
  /** D509: che cosa è successo agli obiettivi rimasti aperti */
  obiettivi_aperti?: { id: number; testo: string; esito: EsitoAperto; missione_id?: number }[];
}
/** D509: alla chiusura, il destino di un obiettivo rimasto aperto. */
export type EsitoAperto = "non_fatto" | "fatto" | "nuova";
/** D509: l'EXP data a un PG alla chiusura (`riga` = la riga del registro della plancia). */
export interface ExpData { pg: { tipo: string; id: number; nome: string }; pct: number; livello: number; saliti: number; riga: string }
export type Incassano = "apertura" | "chiusura";
/** D279: un report del titolare al PG committente: la fotografia degli obiettivi che chi lo manda conosceva, e una nota. */
export interface ObiettivoRiferito { id: number; testo: string; spuntato: boolean; conteggio: number; conteggio_totale: number | null; segreto: boolean }
export interface Report {
  id: number; da: EntitaM; a: EntitaM; obiettivi: ObiettivoRiferito[]; nota: string; creato_at: string; ora: number;
  calendario: { secondi: number } | null;
}
export interface Partecipazione {
  id: number; missione_id: number | null; missione_titolo: string; titolare: EntitaM;
  stato: "aperta" | "chiusa"; aperta_at: string; chiusa_at: string | null; aperta_ora: number; chiusa_ora: number | null;
  secondi_trascorsi: number; incassano: Incassano | null; capogruppo: { tipo: string; id: number; nome: string } | null;
  successiva: "aperta" | "scartata" | null;
  obiettivi: Obiettivo[]; finali: Finale[]; finale_raggiunto: { id: number; titolo: string; fallimento: boolean } | null;
  membri_apertura: Membro[]; membri_chiusura: Membro[]; ricompense: Ricompensa[];
  resoconto?: Resoconto | null; concessioni?: Concessione[];
  /** D279: vero = chi guarda ne è solo committente: obiettivi e «pronto» sono quelli dell'ultimo report ricevuto */
  riferita?: boolean;
  /** D279: il Master tutti; il giocatore quelli mandati o ricevuti dai suoi PG */
  report?: Report[];
}
export interface RigaConoscenza {
  id: number; pg: EntitaM | null; gruppo: EntitaM | null;
  missione_id: number | null; obiettivo_id: number | null; finale_id: number | null; conosce: boolean;
}
export interface Missione {
  /** D275: la rarità è necessaria */
  id: number; titolo: string; rarita: string; rarita_id?: number; rarita_nome: string; livello_consigliato: number | null;
  descrizione: string | null; origine: EntitaM; max_chiusure: number | null; max_per_titolare: number | null;
  pubblica: boolean; creata_at: string; chiusure: number; allegati: (EntitaM & { nota: string })[];
  obiettivi: Obiettivo[]; finali: Finale[]; partecipazioni: Partecipazione[];
  conoscenza?: RigaConoscenza[]; concessioni?: Concessione[];
  /** D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
  offerte_png?: OffertaPng[];
  /** D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
  ferma_al?: string | null;
}
/** D509: la missione offerta a un PG da parte di un PNG («offerta a»), da accettare o rifiutare. */
export interface OffertaPng {
  id: number; stato: "aperta" | "accettata" | "rifiutata" | "ritirata"; nota: string; creata_at: string; decisa_at: string | null;
  ora: number | null; calendario: { secondi: number } | null; partecipazione_id: number | null;
  missione: { id: number; titolo: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string; descrizione: string | null; livello_consigliato: number | null };
  da: EntitaM; a: EntitaM;
}
export type TipoAvviso = "finale_scaduto" | "nessun_finale_aperto" | "committente_morto" | "missione_successiva";
export interface Avviso {
  tipo: TipoAvviso; evidente: boolean; missione_id: number | null; partecipazione_id: number; finale_id: number | null;
  apre_missione_id?: number; testo: string;
}
export interface Offerta {
  id: number; stato: "aperta" | "accettata" | "rifiutata" | "ritirata"; creata_at: string; decisa_at: string | null;
  partecipazione_id: number; nata_id: number | null; con_progresso: boolean;
  /** D278: per un gruppo la decide il capogruppo (null = qualunque membro, o un'offerta a un PG) */
  decide?: EntitaM | null;
  missione: { id: number; titolo: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string; descrizione: string | null } | null;
  da: EntitaM; a: EntitaM;
}
export interface Elenco {
  missioni: Missione[]; offerte: Offerta[]; avvisi?: Avviso[]; storico?: Partecipazione[]; ora_gioco?: number;
  /** D509: le missioni offerte da un PNG ancora da decidere */
  offerte_png?: OffertaPng[];
}
/** A chi si offre una missione (D267, D274): i PG degli altri giocatori e i gruppi, solo i nomi (scelta 3928). */
export interface Destinatari { pg: { id: number; nome: string; giocatore: string }[]; gruppi: { id: number; nome: string }[] }
/** D254, D275: la missione che un giocatore propone per un suo PG, con la sua rarità. */
export interface PropostaMissione {
  pg_id: number; titolo: string; descrizione?: string; rarita: string; livello_consigliato?: number | null; motivazione?: string;
}
/** Scelta 3910: le voci del catalogo per allegati e ricompense, con ciò che il loro tipo dichiara. */
export interface VoceEditor {
  id: number; nome: string; tipo: string; tipo_nome: string; si_da: boolean; quantita: boolean; durata: boolean;
  /** D284: come ricompensa la durata va scritta (uno status «finché l'origine lo mantiene») */
  durata_necessaria?: boolean;
  /** D342: una ricompensa può toglierla invece di darla (uno status) */
  si_toglie?: boolean;
}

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
export type ConNota = Missione & { note?: string[] };
export interface EsitoChiusura extends Missione {
  note: string[]; consegne: Consegna[]; successiva: { id: number; titolo: string } | null;
  /** scelta 4281: i cambi di reputazione, gli stessi del resoconto (facoltativo: una risposta di prima non li ha) */
  reputazione?: CambioReputazione[];
  /** D509: l'EXP data e la missione nuova degli obiettivi spostati */
  exp?: ExpData[];
  nuova?: { id: number; titolo: string; partecipazione_id: number | null } | null;
}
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
  elenco: (pgId?: number | null) => request<Elenco>("GET", pgId != null ? `${M}?pg_id=${enc(pgId)}` : M),
  destinatari: () => request<Destinatari>("GET", `${M}/destinatari`),
  dettaglio: (id: number) => request<Missione>("GET", `${M}/${enc(id)}`),
  avvisi: () => request<{ avvisi: Avviso[] }>("GET", `${M}/avvisi`),
  voci: () => request<{ voci: VoceEditor[]; concedibili: Concedibili }>("GET", `${M}/voci`),
  crea: (b: MissioneCorpo & { titolo: string; rarita: string }) => request<Missione>("POST", M, b),
  modifica: (id: number, b: MissioneCorpo) => request<Missione>("PATCH", `${M}/${enc(id)}`, b),
  elimina: (id: number) => request<void>("DELETE", `${M}/${enc(id)}`),
  concessioni: (id: number, b: ConcessioniCorpo) => request<ConNota>("PUT", `${M}/${enc(id)}/concessioni`, b),
  concessioniPartecipazione: (pid: number, b: ConcessioniCorpo) =>
    request<ConNota & { partecipazione_id: number }>("PUT", `${M}/partecipazioni/${enc(pid)}/concessioni`, b),
  apri: (id: number, titolare: Titolare, incassano?: Incassano | null) =>
    request<Missione & { partecipazione_id: number }>("POST", `${M}/${enc(id)}/partecipazioni`, { titolare, ...(incassano ? { incassano } : {}) }),
  incassano: (pid: number, incassano: Incassano | null) => request<Missione>("PATCH", `${M}/partecipazioni/${enc(pid)}`, { incassano }),
  annulla: (pid: number) => request<Missione | Record<string, never>>("DELETE", `${M}/partecipazioni/${enc(pid)}`),
  chiudi: (pid: number, b: ChiusuraCorpo) =>
    request<EsitoChiusura>("POST", `${M}/partecipazioni/${enc(pid)}/chiudi`, b),
  successiva: (pid: number, apri: boolean, incassano?: Incassano | null) =>
    request<Missione & { partecipazione_id: number | null }>("POST", `${M}/partecipazioni/${enc(pid)}/successiva`, { apri, ...(incassano ? { incassano } : {}) }),
  obiettivo: (b: ObiettivoCorpo) => request<Missione & { obiettivo_id: number }>("POST", `${M}/obiettivi`, b),
  modificaObiettivo: (oid: number, b: ObiettivoModifica) => request<Missione>("PATCH", `${M}/obiettivi/${enc(oid)}`, b),
  eliminaObiettivo: (oid: number) => request<Missione>("DELETE", `${M}/obiettivi/${enc(oid)}`),
  finale: (b: FinaleCorpo & { titolo: string }) => request<Missione & { finale_id: number }>("POST", `${M}/finali`, b),
  modificaFinale: (fid: number, b: FinaleCorpo) => request<Missione>("PATCH", `${M}/finali/${enc(fid)}`, b),
  eliminaFinale: (fid: number) => request<Missione>("DELETE", `${M}/finali/${enc(fid)}`),
  conoscenza: (b: ConoscenzaCorpo) => request<Missione>("PUT", `${M}/conoscenza`, b),
  offerte: () => request<{ offerte: Offerta[] }>("GET", `${M}/offerte`),
  condividi: (pid: number, b: { da_pg_id: number; a_pg_id?: number; a_gruppo_id?: number; con_progresso: boolean }) =>
    request<Offerta>("POST", `${M}/partecipazioni/${enc(pid)}/condividi`, b),
  decidiOfferta: (oid: number, esito: "accetta" | "rifiuta" | "ritira") => request<Offerta>("POST", `${M}/offerte/${enc(oid)}`, { esito }),
  proponi: (b: PropostaMissione) => request<Ticket>("POST", `${M}/proposte`, b),
  /** D279: il titolare riferisce al PG committente (vuoto = l'unico committente PG) */
  report: (pid: number, b: { da_pg_id: number; a_pg_id?: number | null; nota: string; obiettivi?: number[] }) =>
    request<Missione & { report_id: number }>("POST", `${M}/partecipazioni/${enc(pid)}/report`, b),
  /** D280: il giocatore prende da sé una missione che conosce, per il suo PG o per il suo gruppo */
  prendi: (mid: number, b: { pg_id: number; per_gruppo?: boolean }) =>
    request<Missione & { partecipazione_id: number }>("POST", `${M}/${enc(mid)}/prendi`, b),
  /** D509: il Master offre la missione a un PG da parte di un PNG */
  offriDaPng: (mid: number, b: { a_pg_id: number; da_npc_id: number; nota?: string }) =>
    request<Missione & { offerta_png_id: number }>("POST", `${M}/${enc(mid)}/offerte-png`, b),
  /** D509: il giocatore accetta (come «Me la prendo») o rifiuta; il Master ritira */
  decidiOffertaPng: (oid: number, esito: "accetta" | "rifiuta" | "ritira", per_gruppo = false) =>
    request<OffertaPng>("POST", `${M}/offerte-png/${enc(oid)}`, { esito, per_gruppo }),
};

/** Una scadenza che il cambio dell'ora attraversa (D269). */
export interface ScadenzaAttraversata {
  effetto: "scade" | "riapre"; missione_id: number | null; missione: string; partecipazione_id: number; titolare: string;
  finale_id: number; finale: string; scade_a: number; calendario: { secondi: number } | null;
}
export interface Orologio { ora_gioco: number; calendario: { secondi: number } }

/** L'orologio della campagna (D261, D269): secondi di gioco dall'apertura dell'MMO. Solo il Master. */
export const orologioApi = {
  leggi: () => request<Orologio>("GET", "/tempo/orologio"),
  /** `anteprima` = non cambia nulla: dice solo le scadenze che l'ora nuova attraverserebbe */
  regola: (ora_gioco: number, anteprima: boolean) =>
    request<Orologio & { prima: number; anteprima: boolean; scadenze: ScadenzaAttraversata[]; avviso: string }>("PUT", "/tempo/orologio", { ora_gioco, anteprima }),
};
