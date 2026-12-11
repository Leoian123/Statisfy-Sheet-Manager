// I regni per ogni utente (passo 2 dei regni, D289–D326): ciò che un giocatore sa dei regni (`/api/regni/pubblici`,
// D308) e il suo PG con i regni (`/api/regni/pg/{id}`: cittadinanza, possedimenti, dominio). Chi vede cosa lo decide
// il server; le rotte del Master sono in api/regni.ts.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { RegnoBreve } from "./types";

export interface Breve { id: number; nome: string }
/** Chi siede, chi tiene, chi amministra: di un PNG solo il nome (il server non manda l'id). */
export interface ChiPubblico { tipo: TipoPortatore | "regno" | "seggio"; id?: number | null; nome: string; nascosto?: boolean }
export interface Quota { nome: string; quota: number }

export interface RelazionePubblica {
  id: number; regno: RegnoBreve | null; altro: RegnoBreve | null; tipo: Breve | null;
  dall_ora: number; all_ora: number | null; in_corso: boolean;
}

/** Ciò che un giocatore sa di un regno (D308): identità, governo, culti, moneta, popoli, chi siede, relazioni pubbliche.
 *  D489: un regno nascosto che il PG non conosce è un posto «????» in fondo all'elenco (`id` null, `nascosto`, tutto
 *  vuoto); dove un altro regno lo nomina, `{id: null, nome: "????", nascosto: true}`. */
export interface RegnoPubblico {
  id: number | null; nome: string; nascosto?: boolean; descrizione: string; opportunita: string;
  forma_governo: Breve | null; culto: Breve | null;
  culti: (Quota & { dio_id: number })[];
  /** D311, D323: la moneta, il baratto o (non definita) la moneta di conto della campagna */
  moneta: Breve | null; baratto: boolean; moneta_definita: boolean;
  popoli: (Quota & { razza_id: number })[];
  seggi: { id: number; nome: string; occupante: ChiPubblico | null }[];
  relazioni: RelazionePubblica[];
}

export interface Posizione { piano: Breve | null; x: number; y: number; da_ora: number; a_ora: number | null }
export interface Misura { misura_id: number; nome: string; valore: number }

export interface PossedimentoPg {
  id: number; nome: string; descrizione: string; tipo: Breve | null;
  contenitore: Breve | null; amministratore: ChiPubblico | null; capitale: boolean;
  portata: number | null; misure: Misura[]; posizione: Posizione | null;
}

export interface VassalloPg { vassallaggio_id: number; titolare: ChiPubblico | null; possedimenti: number; vassalli: VassalloPg[] }

export interface DominioPg {
  statistiche: { misura_id: number; nome: string; base: number; valore: number }[];
  province: {
    con_nome: { id: number; nome: string; tipo: string }[];
    emerse: { tipo_id: number; tipo: string; quante: number; da_tipo: string; conta: number; soglia: number }[];
  };
  vassalli: VassalloPg[];
}

/** D310: una missione del regno del PG che il PG conosce. */
export interface MissioneRegno {
  id: number; titolo: string; rarita: string | null; rarita_nome: string | null;
  livello_consigliato: number | null; descrizione: string | null; in_corso: boolean;
}

export interface PgRegni {
  pg: Breve;
  cittadinanza: RegnoBreve | null;
  regno_di_partenza: RegnoBreve | null;
  luogo_di_partenza: { id: number; nome: string } | null;
  possedimenti: PossedimentoPg[];
  dominio: DominioPg;
  /** il signore, se il PG è vassallo di qualcuno */
  signore: ChiPubblico | null;
  missioni: MissioneRegno[];
}

export const regniPubbliciApi = {
  /** `pgId` = il PG con cui si guarda (D371, D373: le relazioni che conosce lui); senza, il primo PG del giocatore */
  elenco: (pgId?: number | null) => request<RegnoPubblico[]>("GET", pgId != null ? `/regni/pubblici?pg_id=${pgId}` : "/regni/pubblici"),
  uno: (id: number, pgId?: number | null) => request<RegnoPubblico>("GET", `/regni/pubblici/${id}${pgId != null ? `?pg_id=${pgId}` : ""}`),
  delPg: (charId: number) => request<PgRegni>("GET", `/regni/pg/${charId}`),
};
