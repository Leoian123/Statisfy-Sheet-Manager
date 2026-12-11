// API del Diario dell'avventuriero (/api/journal). Gli allegati li risolve il server: si mandano solo {kind, ref}.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type JournalVisibility = Risposte["JournalVisibility"];
export type AttachKind = Risposte["AttachKind"];
export const ATTACH_LABELS: Record<AttachKind, string> = {
  roll: "Tiri", item: "Oggetti", title: "Titoli", skill: "Abilità", talent: "Talenti", quest: "Missioni", png: "Persone",
};

export type JournalAttachment = Risposte["JournalAttachment"];
export type JournalEntry = Risposte["JournalEntry"];
export type JournalList = Risposte["JournalList"];
export type AttachableItem = Risposte["AttachableItem"];
export type Attachables = Risposte["Attachables"];

export interface EntryDraft {
  title: string;
  body: string;
  tags: string[];
  char_id: number | null;
  visibility: JournalVisibility;
  pinned: boolean;
  attachments: { kind: AttachKind; ref: string }[];
  /** D389: senza, il server usa l'ora di gioco di adesso */
  ora_gioco?: number;
}
export interface JournalQuery { scope?: "tutto" | "miei" | "gruppo"; char_id?: number; tag?: string; q?: string; limit?: number; offset?: number }

const qs = (o: Record<string, unknown>) => {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(o)) if (v !== undefined && v !== null && v !== "") p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
};


export const journalApi = {
  list: (q: JournalQuery = {}) => request<JournalList>("GET", `/journal${qs({ ...q })}`),
  get: (id: number) => request<JournalEntry>("GET", `/journal/${encodeURIComponent(id)}`),
  attachables: (charId: number | null) => request<Attachables>("GET", `/journal/attachables${qs({ char_id: charId ?? undefined })}`),
  create: (d: EntryDraft) => request<JournalEntry>("POST", "/journal", d),
  /** `version` = versione letta: se un'altra sessione l'ha cambiata nel frattempo il server risponde 409. */
  update: (id: number, patch: Partial<EntryDraft> & { version?: number }) => request<JournalEntry>("PATCH", `/journal/${encodeURIComponent(id)}`, patch),
  remove: (id: number) => request<void>("DELETE", `/journal/${encodeURIComponent(id)}`),
};
