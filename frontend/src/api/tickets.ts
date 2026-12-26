// API delle Richieste al Master (/api/tickets): proposte di funzioni e contenuti, domande sul regolamento.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Draft, ForgeMeta, ForgePreview } from "./forge";

export type PlayerTicketKind = Risposte["PlayerTicketKind"];
export type TicketKind = Risposte["TicketKind"];
export type DecisioneTipo = Risposte["DecisioneTipo"];
export type EsitoDecisione = Risposte["EsitoDecisione"];
export type TicketStatus = Risposte["TicketStatus"];
export const KIND_LABELS: Record<TicketKind, string> = {
  funzione: "Nuova funzione", contenuto: "Nuovo contenuto", regola: "Domanda sul regolamento", incanto: "Incantesimo da approvare",
  evoluzione: "Evoluzione di una skill", comunicazione: "Dal Master", decisione: "Decisione da prendere", avviso: "Avviso",
};
export const DECISIONE_LABELS: Record<DecisioneTipo, string> = {
  combinazione_status: "Combinazione di status", evoluzione: "Evoluzione di una skill", variante: "Variante",
  specializzazione: "Specializzazione di fine ciclo", voce_catalogo: "Voce del catalogo", miracolo: "Miracolo", class_up: "Cambio di classe",
  incantesimo: "Incantesimo", missione: "Missione proposta", evento: "Evento proposto", routine: "Routine",
  ramo: "Ramo d'abilità", recupero: "Recupero a forfait", progresso_routine: "Progresso dalle routine",
  improvvisato: "Incantesimo improvvisato", passo_missione: "Passo di una missione fatto",
  pagamento: "Pagamento non avvenuto", lavoro: "Progetto da approvare", ricetta: "Ricetta da approvare",
};
/** L'etichetta del tipo di una richiesta: per una decisione, il suo tipo. */
export const kindLabel = (t: Pick<Ticket, "kind" | "decisione_tipo">): string =>
  t.kind === "decisione" && t.decisione_tipo ? DECISIONE_LABELS[t.decisione_tipo] ?? KIND_LABELS.decisione : KIND_LABELS[t.kind];
export const STATUS_LABELS: Record<TicketStatus, string> = {
  aperta: "Aperta", in_esame: "In esame", risolta: "Risolta", respinta: "Respinta", ritirata: "Ritirata",
};
export const ACTIVE_STATUSES: TicketStatus[] = ["aperta", "in_esame"];
export const CLOSED_STATUSES: TicketStatus[] = ["risolta", "respinta", "ritirata"];

export type TicketMessage = Risposte["TicketMessage"];
export type Ticket = Risposte["Ticket"];
/** Richiesta di incantesimo: bozza del wizard della Forgia e riepilogo calcolato dal server all'invio. */
export type MagicKind = "spells" | "miracles";
/** `info` = il grado del PG nelle sfere a confronto con il livello di lancio: solo informazione (D30). */
export interface IncantoCard { name: string; type: string; summary: string; effect: string; mech_text: string; issues: string[]; info?: string[] }
export interface IncantoMeta { forge_kind: MagicKind; draft: Draft; card: IncantoCard; note?: string; entry_id: number | null; learned?: boolean }
export function incantoMeta(t: Ticket): IncantoMeta | null {
  const m = t.meta as unknown as IncantoMeta | null | undefined;
  return t.kind === "incanto" && m && typeof m === "object" && "draft" in m ? m : null;
}
export type TicketList = Risposte["TicketList"];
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
export function avvisaRichieste() {
  try { window.dispatchEvent(new Event(TICKETS_CHANGED)); } catch { /* fuori dal browser (test) */ }
}
async function changed<T>(p: Promise<T>): Promise<T> {
  const out = await p;
  avvisaRichieste();
  return out;
}

export const ticketsApi = {
  summary: () => request<Risposte["TicketsSummaryEsito"]>("GET", "/tickets/summary"),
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
  /** Richieste di incantesimo e di miracolo: wizard della Forgia ristretto ai PG del giocatore. L'invio crea una
   *  richiesta di decisione (`incantesimo` o `miracolo`, D6, D13), che si decide con `decide`. */
  incantoMeta: () => request<ForgeMeta>("GET", "/tickets/incanti/meta"),
  incantoPreview: (kind: MagicKind, draft: Draft) => request<ForgePreview>("POST", "/tickets/incanti/preview", { kind, draft }),
  incantoCreate: (kind: MagicKind, draft: Draft, note: string) => changed(request<Ticket>("POST", "/tickets/incanti", { kind, draft, note })),
  rotate: () => changed(request<Risposte["TicketsRotateNuovoEsito"]>("POST", "/tickets/rotate")),
};
