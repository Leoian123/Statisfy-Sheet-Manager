// Il calendario (D379, D382; `/api/calendario`): la lettura unica di ciò che è datato sull'orologio della campagna.
// Il Master vede tutto (o come un PG, con `pg_id`); il giocatore guarda con un suo PG ciò che il PG sa (la visione).
import { request } from "./client";
import type { Innesco } from "./inneschi";
import type { Ticket } from "./tickets";

/** Una data letta nei calendari (app/calendari.leggi). */
export interface DataLetta { secondi: number; testo: string; date: { calendario_id: number; testo: string }[] }

export type GenereVoce = "missione" | "scadenza" | "innesco" | "evento" | "mandato" | "vassallaggio" | "relazione" | "storia"
  | "reputazione" | "posizione";

export interface VoceCalendario {
  chiave: string; ora: number; fine: number | null; genere: GenereVoce;
  /** il dato della visione: ciò che il Master rivela */
  dato: { tipo: string; id: number };
  testo: string; entita: { tipo: string; id: number; nome: string }[];
  /** detto dalla fonte: scaduto, scattato, ricorre, aperta, chiusa, rotto… */
  stato: string;
  quando: "passato" | "in_corso" | "futuro";
  data: DataLetta; data_fine: DataLetta | null;
}

export interface Calendario {
  adesso: DataLetta; da: number; a: number; voci: VoceCalendario[]; troncato: boolean;
  pg: { id: number; nome: string } | null;
}

/** D383: un evento personale di un PG (scritto dal giocatore) */
export interface EventoCorpo { testo?: string; prossima_ora?: number | null; ogni_s?: number | null; durata_s?: number | null }
export type EventoNuovo = EventoCorpo & { pg_id: number; testo: string; tra_s?: number | null };
/** D383: la richiesta di un evento del mondo (decisione «evento») */
export type PropostaEvento = EventoNuovo & { pubblico?: boolean; motivazione?: string };

export interface Lettura { da?: number; a?: number; pg_id?: number; generi?: GenereVoce[]; entita?: string[] }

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
};
