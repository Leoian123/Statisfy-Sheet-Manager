// API delle Richieste al Master (/api/tickets): proposte di funzioni e contenuti, domande sul regolamento.
import { request } from "./client";
import type { Draft, ForgeMeta, ForgePreview } from "./forge";

/** Tipi che un giocatore apre. "evoluzione" e "comunicazione" sono le richieste del vecchio flusso delle skill
 *  (prima del passo 7d): non ne nascono più, quelle rimaste si leggono e si chiudono come le altre. */
export type PlayerTicketKind = "funzione" | "contenuto" | "regola";
/** "decisione": richiesta di decisione (passo 2, D13): si chiude solo con l'esito, accettata, modificata o rifiutata. */
export type TicketKind = PlayerTicketKind | "incanto" | "evoluzione" | "comunicazione" | "decisione";
export type DecisioneTipo = "combinazione_status" | "evoluzione" | "variante" | "specializzazione" | "voce_catalogo" | "miracolo" | "class_up";
export type EsitoDecisione = "accettata" | "accettata_modificata" | "rifiutata";
export type TicketStatus = "aperta" | "in_esame" | "risolta" | "respinta" | "ritirata";
export const KIND_LABELS: Record<TicketKind, string> = {
  funzione: "Nuova funzione", contenuto: "Nuovo contenuto", regola: "Domanda sul regolamento", incanto: "Incantesimo da approvare",
  evoluzione: "Evoluzione di una skill", comunicazione: "Dal Master", decisione: "Decisione da prendere",
};
export const DECISIONE_LABELS: Record<DecisioneTipo, string> = {
  combinazione_status: "Combinazione di status", evoluzione: "Evoluzione di una skill", variante: "Variante",
  specializzazione: "Specializzazione di fine ciclo", voce_catalogo: "Voce del catalogo", miracolo: "Miracolo", class_up: "Cambio di classe",
};
/** L'etichetta del tipo di una richiesta: per una decisione, il suo tipo. */
export const kindLabel = (t: Pick<Ticket, "kind" | "decisione_tipo">): string =>
  t.kind === "decisione" && t.decisione_tipo ? DECISIONE_LABELS[t.decisione_tipo] ?? KIND_LABELS.decisione : KIND_LABELS[t.kind];
export const STATUS_LABELS: Record<TicketStatus, string> = {
  aperta: "Aperta", in_esame: "In esame", risolta: "Risolta", respinta: "Respinta", ritirata: "Ritirata",
};
export const ACTIVE_STATUSES: TicketStatus[] = ["aperta", "in_esame"];
export const CLOSED_STATUSES: TicketStatus[] = ["risolta", "respinta", "ritirata"];

export interface TicketMessage { by: number; by_name: string; role: "master" | "player"; text: string; at: string }
export interface Ticket {
  id: number;
  author_id: number;
  author_name: string;
  mine: boolean;
  char_id: number | null;
  char_name: string | null;
  kind: TicketKind;
  title: string;
  /** Testo semplice: va mostrato come testo (mai come HTML). */
  body: string;
  status: TicketStatus;
  /** Risposta o decisione del Master. */
  answer: string;
  messages: TicketMessage[];
  /** Questione delle regole creata da questa domanda (Area Master), se promossa. */
  issue_id: number | null;
  /** Vero per l'autore quando il Master ha risposto/cambiato stato e lui non l'ha ancora aperta. */
  unread: boolean;
  /** Comunicazione del Master: a chi è indirizzata (to_me = a chi la sta leggendo). */
  recipient_id?: number | null;
  recipient_name?: string | null;
  to_me?: boolean;
  /** Dati di sistema. Per gli incantesimi leggerli con incantoMeta(t). */
  meta?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
  archived_at: string | null;
  /** Quando andrà in archivio (solo per le chiuse non ancora archiviate). */
  archive_at: string | null;
  version: number;
  /** Richieste di decisione: tipo, chi propone, contenuto (con soli id), esito e chi ha deciso. */
  decisione_tipo?: DecisioneTipo | null;
  autore_tipo?: "giocatore" | "master" | "sistema" | "modello" | null;
  contenuto?: Record<string, unknown> | null;
  contenuto_versione?: number | null;
  esito?: { esito: EsitoDecisione; contenuto: Record<string, unknown> | null; risultato: unknown; motivazione: string } | null;
  deciso_da?: number | null;
  deciso_da_name?: string | null;
  deciso_at?: string | null;
}
/** Richiesta di incantesimo: bozza del wizard della Forgia e riepilogo calcolato dal server all'invio. */
export type MagicKind = "spells" | "miracles";
/** `info` = il grado del PG nelle sfere a confronto con il livello di lancio: solo informazione (D30). */
export interface IncantoCard { name: string; type: string; summary: string; effect: string; mech_text: string; issues: string[]; info?: string[] }
export interface IncantoMeta { forge_kind: MagicKind; draft: Draft; card: IncantoCard; note?: string; entry_id: number | null; learned?: boolean }
export function incantoMeta(t: Ticket): IncantoMeta | null {
  const m = t.meta as unknown as IncantoMeta | null | undefined;
  return t.kind === "incanto" && m && typeof m === "object" && "draft" in m ? m : null;
}
export interface TicketList {
  total: number;
  counts: Record<TicketStatus | "archivio", number>;
  archive_days: number;
  items: Ticket[];
}
export interface TicketQuery { scope?: "attive" | "archivio"; status?: TicketStatus; kind?: TicketKind; q?: string; limit?: number; offset?: number }
export interface TicketPatch { version?: number; status?: TicketStatus; answer?: string; title?: string; body?: string; promote_issue?: boolean }

/** Limiti del server (validati anche lì). */
export const TICKET_LIMITS = { title: 120, body: 5000, message: 2000 };

const qs = (o: Record<string, unknown>) => {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(o)) if (v !== undefined && v !== null && v !== "") p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
};
const id = (n: number) => encodeURIComponent(n);

/** Evento per il contatore del menu: parte dopo ogni azione che può cambiare richieste nuove o non lette. */
export const TICKETS_CHANGED = "statisfy-tickets-changed";
async function changed<T>(p: Promise<T>): Promise<T> {
  const out = await p;
  try { window.dispatchEvent(new Event(TICKETS_CHANGED)); } catch { /* fuori dal browser (test) */ }
  return out;
}

export const ticketsApi = {
  summary: () => request<{ count: number }>("GET", "/tickets/summary"),
  list: (q: TicketQuery = {}) => request<TicketList>("GET", `/tickets${qs({ ...q })}`),
  /** Aprirla come autore la segna come letta. */
  get: (n: number) => changed(request<Ticket>("GET", `/tickets/${id(n)}`)),
  create: (d: { kind: PlayerTicketKind; title: string; body: string; char_id?: number | null }) => changed(request<Ticket>("POST", "/tickets", d)),
  message: (n: number, text: string) => changed(request<Ticket>("POST", `/tickets/${id(n)}/messages`, { text })),
  update: (n: number, patch: TicketPatch) => changed(request<Ticket>("PATCH", `/tickets/${id(n)}`, patch)),
  archive: (n: number) => changed(request<Ticket>("POST", `/tickets/${id(n)}/archive`)),
  /** Il decisore chiude una richiesta di decisione: è l'unica via per applicarne l'effetto (D13). Il contenuto si
   *  manda solo per accettarla modificata. */
  decide: (n: number, body: { version?: number; esito: EsitoDecisione; contenuto?: Record<string, unknown>; motivazione?: string }) =>
    changed(request<Ticket>("POST", `/tickets/${id(n)}/decisione`, body)),
  /** Richieste di incantesimo: wizard della Forgia ristretto ai PG del giocatore. */
  incantoMeta: () => request<ForgeMeta>("GET", "/tickets/incanti/meta"),
  incantoPreview: (kind: MagicKind, draft: Draft) => request<ForgePreview>("POST", "/tickets/incanti/preview", { kind, draft }),
  incantoCreate: (kind: MagicKind, draft: Draft, note: string) => changed(request<Ticket>("POST", "/tickets/incanti", { kind, draft, note })),
  incantoUpdate: (n: number, body: { version?: number; draft: Draft; note?: string }) => changed(request<Ticket>("PUT", `/tickets/incanti/${id(n)}`, body)),
  /** Il Master approva (con la bozza eventualmente ritoccata): libreria della Forgia + skill attiva del PG. */
  incantoApprove: (n: number, body: { version?: number; draft?: Draft; force?: boolean; risposta?: string }) =>
    changed(request<{ ticket: Ticket; messages: string[] }>("POST", `/tickets/incanti/${id(n)}/approva`, body)),
  rotate: () => changed(request<{ archived: number; archive_days: number }>("POST", "/tickets/rotate")),
};
