// Il calendario (D379, D382; `/api/calendario`): la lettura unica di ciò che è datato sull'orologio della campagna.
// Il Master vede tutto (o come un PG, con `pg_id`); il giocatore guarda con un suo PG ciò che il PG sa (la visione).
import { request } from "./client";

/** Una data letta nei calendari (app/calendari.leggi). */
export interface DataLetta { secondi: number; testo: string; date: { calendario_id: number; testo: string }[] }

export type GenereVoce = "missione" | "scadenza" | "innesco" | "mandato" | "vassallaggio" | "relazione" | "storia"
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
};
