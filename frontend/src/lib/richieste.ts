/* Richieste al Master: funzioni pure della pagina (ordine, stato "da leggere", testi delle date, mosse del Master).
   Testate in tests/richieste.test.ts. Solo `import type`: il client HTTP non va caricato nei test. */
import type { PlayerTicketKind, Ticket, TicketKind, TicketList, TicketStatus } from "../api/tickets";

export const KIND_SHORT: Record<TicketKind, string> = {
  funzione: "Funzione", contenuto: "Contenuto", regola: "Regola", incanto: "Incantesimo", evoluzione: "Evoluzione", comunicazione: "Dal Master",
  decisione: "Decisione",
};
export const KIND_HINTS: Record<TicketKind, string> = {
  funzione: "Un'idea per l'app: una schermata, un pulsante, un automatismo.",
  contenuto: "Oggetti, mostri, classi, missioni o luoghi da aggiungere al gioco.",
  regola: "Un dubbio sul regolamento: il Master risponde e può fissarlo nelle regole.",
  incanto: "Componi un incantesimo (o un miracolo, se sei un chierico) con il wizard: il Master lo approva o lo respinge.",
  evoluzione: "Richiesta del vecchio flusso delle skill: oggi evoluzioni e specializzazioni sono decisioni.",
  comunicazione: "Messaggio del Master: rispondi con un messaggio.",
  decisione: "Una proposta che attende una decisione: si accetta, si accetta con modifiche o si rifiuta.",
};
export const KIND_ORDER: PlayerTicketKind[] = ["funzione", "contenuto", "regola"];
/** Filtro del Master: anche le richieste aperte dal sistema. */
export const KIND_FILTER: TicketKind[] = ["funzione", "contenuto", "regola", "incanto", "evoluzione", "comunicazione"];
/** Aperte dal sistema nel vecchio flusso delle skill (prima del passo 7d): l'autore non le ritira. */
export function isSystemKind(k: TicketKind): boolean {
  return k === "evoluzione" || k === "comunicazione";
}
/** Si chiudono solo con il loro modulo (approvazione dell'incantesimo, esito della decisione), non con «Risolvi».
 *  Le vecchie «evoluzione» e «comunicazione» non hanno più un modulo: si chiudono come le altre. */
export function isFormKind(k: TicketKind): boolean {
  return k === "incanto" || k === "decisione";
}
/** Colore del chip di stato (classi .chip del tema). */
export const STATUS_TONE: Record<TicketStatus, string> = {
  aperta: "gold", in_esame: "violet", risolta: "good", respinta: "bad", ritirata: "muted",
};

const DAY = 86_400_000;

export function isClosed(s: TicketStatus): boolean {
  return s === "risolta" || s === "respinta" || s === "ritirata";
}

function ms(iso: string | null | undefined): number {
  if (!iso) return NaN;
  return Date.parse(iso);
}

/** "12 nov" (con l'anno se diverso da quello di `now`). */
export function dayText(iso: string, now: number = Date.now()): string {
  const t = ms(iso);
  if (!Number.isFinite(t)) return "—";
  const d = new Date(t);
  const sameYear = d.getFullYear() === new Date(now).getFullYear();
  return d.toLocaleDateString("it-IT", sameYear ? { day: "numeric", month: "short" } : { day: "numeric", month: "short", year: "numeric" });
}

/** Età compatta: "adesso", "5 min fa", "3 h fa", "ieri", "4 g fa", oltre le due settimane la data. */
export function ageText(iso: string, now: number = Date.now()): string {
  const t = ms(iso);
  if (!Number.isFinite(t)) return "—";
  const diff = Math.max(0, now - t);
  const min = Math.floor(diff / 60_000);
  if (min < 1) return "adesso";
  if (min < 60) return `${min} min fa`;
  const h = Math.floor(min / 60);
  if (h < 24) return `${h} h fa`;
  const g = Math.floor(diff / DAY);
  if (g === 1) return "ieri";
  if (g < 14) return `${g} g fa`;
  return dayText(iso, now);
}

/** "va in archivio il 28 nov (tra 5 giorni)"; null se non è prevista l'archiviazione. */
export function archiveText(archiveAt: string | null, now: number = Date.now()): string | null {
  const t = ms(archiveAt);
  if (!archiveAt || !Number.isFinite(t)) return null;
  const days = Math.ceil((t - now) / DAY);
  if (days <= 0) return "va in archivio al prossimo aggiornamento";
  const when = `il ${dayText(archiveAt, now)}`;
  return days === 1 ? `va in archivio ${when} (domani)` : `va in archivio ${when} (tra ${days} giorni)`;
}

/** L'autore corregge titolo e testo solo finché la richiesta è aperta (e non in archivio). */
export function canEdit(t: Ticket): boolean {
  return t.mine && !isFormKind(t.kind) && t.status === "aperta" && !t.archived_at;
}
/** L'autore riapre il wizard del suo incantesimo finché la richiesta è attiva. */
export function canReviseIncanto(t: Ticket): boolean {
  return t.mine && t.kind === "incanto" && (t.status === "aperta" || t.status === "in_esame") && !t.archived_at;
}
/** L'autore la ritira finché non è chiusa. */
export function canWithdraw(t: Ticket): boolean {
  return t.mine && !isSystemKind(t.kind) && (t.status === "aperta" || t.status === "in_esame") && !t.archived_at;
}

export interface Move { to: TicketStatus; label: string; primary?: boolean; danger?: boolean; needsAnswer: boolean }

/** Pulsanti di stato del Master per lo stato attuale. Chiudere (Risolvi / Respingi) richiede la risposta. */
export function masterMoves(s: TicketStatus): Move[] {
  const resolve: Move = { to: "risolta", label: "Risolvi", primary: true, needsAnswer: true };
  const reject: Move = { to: "respinta", label: "Respingi", danger: true, needsAnswer: true };
  if (s === "aperta") return [{ to: "in_esame", label: "Prendi in esame", needsAnswer: false }, resolve, reject];
  if (s === "in_esame") return [resolve, reject];
  if (s === "risolta" || s === "respinta") return [{ to: "in_esame", label: "Riapri", needsAnswer: false }];
  return [];
}

/** Il Master non ha un "letto" sul server: la richiesta chiede attenzione se è nuova o se l'ultimo messaggio è
 *  del giocatore, a meno che il Master non l'abbia già vista in questa versione (`seenAt` = updated_at visto). */
export function masterUnread(t: Ticket, seenAt: string | undefined): boolean {
  if (t.archived_at) return false;
  if (t.kind === "comunicazione") {  // scritta dal Master: chiede attenzione solo se il giocatore ha risposto
    const last = t.messages[t.messages.length - 1];
    return !!last && last.role !== "master" && !isClosed(t.status) && !(seenAt && ms(t.updated_at) <= ms(seenAt));
  }
  if (seenAt && ms(t.updated_at) <= ms(seenAt)) return false;
  if (t.status === "aperta") return true;
  const last = t.messages[t.messages.length - 1];
  return !!last && last.role !== "master" && !isClosed(t.status);
}

export function isUnread(t: Ticket, role: "master" | "giocatore", seen: Record<string, string>): boolean {
  return role === "master" ? masterUnread(t, seen[String(t.id)]) : t.unread;
}

/** Prima quelle da leggere, poi dalla più recente. Non muta l'array. */
export function sortTickets(items: Ticket[], role: "master" | "giocatore", seen: Record<string, string> = {}): Ticket[] {
  return items
    .map((t) => ({ t, u: isUnread(t, role, seen), at: ms(t.updated_at) || 0 }))
    .sort((a, b) => Number(b.u) - Number(a.u) || b.at - a.at || b.t.id - a.t.id)
    .map((x) => x.t);
}

/** Totale delle richieste non in archivio (tutti gli stati). */
export function activeTotal(counts: TicketList["counts"]): number {
  return counts.aperta + counts.in_esame + counts.risolta + counts.respinta + counts.ritirata;
}

/** Controllo locale prima di inviare (il server rifà gli stessi controlli). */
export function newTicketError(title: string, body: string, limits: { title: number; body: number }): string | null {
  const t = title.split(/\s+/).filter(Boolean).join(" ");
  if (t.length < 3) return "Scrivi un titolo di almeno 3 caratteri.";
  if (t.length > limits.title) return `Titolo troppo lungo (massimo ${limits.title} caratteri).`;
  if (!body.trim()) return "Scrivi il testo della richiesta.";
  if (body.length > limits.body) return `Testo troppo lungo (massimo ${limits.body} caratteri).`;
  return null;
}

/** Mappa "vista dal Master" ripulita: scarta le voci non valide e tiene solo le `max` richieste più recenti (id più alti). */
export function pruneSeen(seen: unknown, max = 300): Record<string, string> {
  if (!seen || typeof seen !== "object" || Array.isArray(seen)) return {};
  const ok = Object.entries(seen as Record<string, unknown>)
    .filter((e): e is [string, string] => /^\d+$/.test(e[0]) && typeof e[1] === "string")
    .sort((a, b) => Number(b[0]) - Number(a[0]))
    .slice(0, max);
  return Object.fromEntries(ok);
}

/* ---------- Coda di lavoro: compiti e gruppi di tipi ---------- */
export type Bucket = "todo" | "waiting" | "closed";
export const BUCKET_LABELS: Record<"master" | "giocatore", Record<Bucket, string>> = {
  master: { todo: "Da fare", waiting: "In attesa", closed: "Chiuse" },
  giocatore: { todo: "Da fare", waiting: "In attesa", closed: "Chiuse" },
};
export const BUCKET_EMPTY: Record<"master" | "giocatore", Record<Bucket, string>> = {
  master: { todo: "Niente da fare: la coda è vuota.", waiting: "Nessuna richiesta aspetta i giocatori.", closed: "Nessuna richiesta chiusa di recente." },
  giocatore: { todo: "Niente da fare: il Master non ti ha scritto.", waiting: "Nessuna richiesta in attesa del Master.", closed: "Nessuna richiesta chiusa di recente." },
};

/** In quale compito sta una richiesta, dal punto di vista di chi guarda.
 *  Master: da fare se tocca a lui rispondere; le comunicazioni al giocatore sono sempre «in attesa» (le copie delle
 *  sue risposte arrivano nella richiesta di evoluzione). Giocatore: da fare se il Master gli ha scritto per ultimo. */
export function bucketOf(t: Ticket, role: "master" | "giocatore"): Bucket {
  if (isClosed(t.status)) return "closed";
  const last = t.messages[t.messages.length - 1];
  const masterLast = !!last && last.role === "master";
  if (role === "master") {
    if (t.kind === "comunicazione") return "waiting";
    return masterLast ? "waiting" : "todo";
  }
  if (t.to_me) return last && !masterLast ? "waiting" : "todo";
  return masterLast || (t.unread && !!t.answer) ? "todo" : "waiting";
}

export interface KindGroup { key: string; label: string; kinds: TicketKind[] }
export const KIND_GROUPS: KindGroup[] = [
  { key: "decisione", label: "Decisioni", kinds: ["decisione"] },
  { key: "evoluzione", label: "Evoluzioni (vecchie)", kinds: ["evoluzione"] },
  { key: "comunicazione", label: "Dal Master", kinds: ["comunicazione"] },
  { key: "incanto", label: "Incantesimi", kinds: ["incanto"] },
  { key: "regola", label: "Domande", kinds: ["regola"] },
  { key: "idee", label: "Idee", kinds: ["funzione", "contenuto"] },
];

export function countBuckets(items: Ticket[], role: "master" | "giocatore"): Record<Bucket, number> {
  const out: Record<Bucket, number> = { todo: 0, waiting: 0, closed: 0 };
  for (const t of items) out[bucketOf(t, role)] += 1;
  return out;
}
