// Il calendario (D379, D382; `/api/calendario`): la lettura unica di ciò che è datato sull'orologio della campagna.
// Il Master vede tutto (o come un PG, con `pg_id`); il giocatore guarda con un suo PG ciò che il PG sa (la visione).
import { request } from "./client";
import type { Innesco } from "./inneschi";
import type { Ticket } from "./tickets";

/** Una data letta nei calendari (app/calendari.leggi). */
export interface DataLetta { secondi: number; testo: string; date: { calendario_id: number; testo: string }[] }

export type GenereVoce = "missione" | "scadenza" | "obiettivo" | "innesco" | "evento" | "mandato" | "vassallaggio" | "relazione"
  | "storia" | "reputazione" | "posizione" | "sessione" | "routine";

export interface EntitaVoce { tipo: string; id: number; nome: string }
/** D387: ciò che una voce cambia e la fonte conosce (la reputazione verso qualcuno, un possedimento che passa) */
export interface DeltaVoce { entita: EntitaVoce; misura: "reputazione" | "possedimenti"; verso: { tipo: string | null; id: number | null; nome: string } | null; valore: number }

export interface VoceCalendario {
  chiave: string; ora: number; fine: number | null; genere: GenereVoce;
  /** il dato della visione: ciò che il Master rivela */
  dato: { tipo: string; id: number };
  testo: string; entita: EntitaVoce[];
  /** D387: i delta che la fonte conosce */
  delta?: DeltaVoce[];
  /** detto dalla fonte: scaduto, scattato, ricorre, aperta, chiusa, rotto… */
  stato: string;
  quando: "passato" | "in_corso" | "futuro";
  data: DataLetta; data_fine: DataLetta | null;
}

export interface Calendario {
  adesso: DataLetta; da: number; a: number; voci: VoceCalendario[]; troncato: boolean;
  pg: { id: number; nome: string } | null;
  /** D504: solo al Master, l'ora del mondo (con `pg_id`, `adesso` è il presente del PG, D472) */
  orologio?: DataLetta;
}

/** D383: un evento personale di un PG (scritto dal giocatore) */
export interface EventoCorpo { testo?: string; prossima_ora?: number | null; ogni_s?: number | null; durata_s?: number | null }
export type EventoNuovo = EventoCorpo & { pg_id: number; testo: string; tra_s?: number | null };
/** D383: la richiesta di un evento del mondo (decisione «evento») */
export type PropostaEvento = EventoNuovo & { pubblico?: boolean; motivazione?: string };

export interface Lettura { da?: number; a?: number; pg_id?: number; generi?: GenereVoce[]; entita?: string[] }

/** D387: una porzione del calendario (del Master): una finestra fissa, relativa all'adesso o una sessione del tavolo
 *  (D389: `sessione` = il numero; `sessione_ultima` = segue la sessione in corso) più un filtro */
export interface Porzione {
  id: number; nome: string; modo: "fissa" | "relativa" | "sessione";
  da_ora: number | null; a_ora: number | null; prima_s: number | null; dopo_s: number | null;
  sessione: number | null; sessione_ultima: boolean;
  generi: GenereVoce[]; entita: EntitaVoce[]; pg: { id: number; nome: string } | null;
  /** la finestra adesso (null: una sessione senza ora d'inizio) */
  da: number | null; a: number | null; data_da: DataLetta | null; data_a: DataLetta | null;
}
export interface PorzioneCorpo {
  nome?: string; da_ora?: number; a_ora?: number; prima_s?: number; dopo_s?: number; sessione?: number;
  sessione_ultima?: boolean; generi?: GenereVoce[];
  entita?: { tipo: string; id: number }[]; pg_id?: number | null;
}
/** D389: una sessione del tavolo, con l'ora di gioco a cui è cominciata (null: non si sa) e la fine (l'inizio della
 *  successiva che ha un'ora; null: dura fino ad adesso) */
export interface SessioneTavolo {
  id: number | null; numero: number; ora_inizio: number | null; data: DataLetta | null;
  fine: number | null; data_fine: DataLetta | null; corrente: boolean;
  /** D406: i PG al tavolo (id); null = la sessione non lo dice (le azioni di gruppo toccano tutti); D444: [] =
   *  «nessuno al tavolo», uno stato a sé */
  presenti: number[] | null;
}
/** D409: il racconto di una sessione. «qualcuno» = chi il PG che guarda non sa che esiste. */
export interface RaccontoSessione {
  numero: number; corrente: boolean; ora_inizio: number | null; data: DataLetta | null;
  fine: number | null; data_fine: DataLetta | null; tempo_passato_s: number | null; adesso: number;
  presenti: { id: number; nome: string }[];
  /** `presente` (D423): un gesto altrui visto al tavolo; nome dell'abilità secondo la visione, nessun esito */
  gesti: { id: number; ora_gioco: number | null; data: DataLetta | null; chi: string; abilita: string; bersagli: string[]; esito: string; presente?: boolean }[];
  scontri: {
    id: number; nome: string; esito: "vittoria" | "sconfitta" | "chiuso" | "in corso"; round: number | null;
    ora_inizio: number | null; data_inizio: DataLetta | null; ora_fine: number | null; data_fine: DataLetta | null;
    durata_s: number | null; alleati: { nome: string; a_terra: boolean; uscito: boolean }[];
    sconfitti: string[]; fuggiti: string[]; in_piedi: string[];
  }[];
  /** D450: `scritta_nella_sessione` = la pagina ha la data di questa sessione ma è stata scritta in un'altra */
  diario: { id: number; titolo: string; pg: string | null; ora_gioco: number | null; data: DataLetta | null; visibilita: string; scritta_nella_sessione?: number }[];
  /** D450: chi è andato a terra e chi è stato rialzato negli scontri; `da` = chi l'ha fatto (null: non si sa) */
  cadute: { scontro_id: number; scontro: string; round: number | null; evento: "a_terra" | "rialzato"; chi: string; da: string | null }[];
  /** D450: gli incantesimi improvvisati; `livello` solo per chi li legge per intero */
  improvvisati: { id: number; ora_gioco: number | null; data: DataLetta | null; chi: string; abilita: string; scontro_id: number | null; livello?: number }[];
  /** D450: i backlash avvenuti, con la fascia */
  backlash: {
    id: number; ora_gioco: number | null; data: DataLetta | null; chi: string; abilita: string; scontro_id: number | null;
    fascia: string | null; fascia_nome: string; gravita?: number | null; tiro?: number | null;
  }[];
  ricompense: {
    id: number; pg_id: number; pg: string; exp_pct: number | null; oggetto_id: number | null; oggetto: string | null;
    quantita: number | null; scontro_id: number | null; scontro: string | null; incontro_id: number | null; ora_gioco: number | null;
  }[];
  /** D419: i cambi di regola della sessione; c'è solo per il Master */
  regole?: { id: number; chiave: string; nome: string; prima: number | null; dopo: number; utente: string | null; at: string; ora_gioco: number }[];
}
export interface Misura { misura: DeltaVoce["misura"]; verso: DeltaVoce["verso"]; valore: number }
export interface ContoGenere { voci: number; cominciate: number; finite: number }
/** una riga del riepilogo per entità; `entita` null = le voci di nessuno (il mondo) */
export interface RigaRiepilogo { entita: EntitaVoce | null; generi: Partial<Record<GenereVoce, ContoGenere>>; misure: Misura[] }
export interface LetturaPorzione { porzione: Porzione; adesso: DataLetta; voci: VoceCalendario[]; troncato: boolean; riepilogo: RigaRiepilogo[] }
export interface Differenza {
  generi: Partial<Record<GenereVoce, number>>;
  misure: { misura: Misura["misura"]; verso: Misura["verso"]; a: number; b: number; differenza: number }[];
}
export interface Confronto {
  a: { porzione: Porzione; voci: VoceCalendario[]; troncato: boolean };
  b: { porzione: Porzione; voci: VoceCalendario[]; troncato: boolean };
  adesso: DataLetta;
  righe: { entita: EntitaVoce | null; a: RigaRiepilogo | null; b: RigaRiepilogo | null; differenza: Differenza }[];
}

export const calendarioApi = {
  leggi: (q: Lettura = {}) => {
    const p = new URLSearchParams();
    if (q.da != null) p.set("da", String(q.da));
    if (q.a != null) p.set("a", String(q.a));
    if (q.pg_id != null) p.set("pg_id", String(q.pg_id));
    for (const g of q.generi ?? []) p.append("genere", g);
    for (const e of q.entita ?? []) p.append("entita", e);
    const s = p.toString();
    return request<Calendario>("GET", `/calendario${s ? `?${s}` : ""}`);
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
  confronta: (a: number, b: number) => request<Confronto>("GET", `/calendario/confronto?a=${a}&b=${b}`),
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
