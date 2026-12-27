// I regni del Master (D289–D326, `/api/regni`, tutto `require_master`): regni e pezzi, possedimenti, vassallaggi,
// seggi e successione, avvisi, dominio e storia (gli inneschi: api/inneschi.ts, D358). Più la moneta di conto della campagna (D323–D326), che sta
// fra le rotte del catalogo degli oggetti (`/api/catalogo/moneta-di-conto`). Tutto per id; le regole le applica solo
// il server. Le viste del giocatore (`/regni/pubblici`) hanno il loro client, non questo.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { AccessoRegno } from "../lib/regniPartenza";

const enc = encodeURIComponent;
const R = "/regni";

export type Breve = Risposte["Breve"];
export type TipoTitolare = Risposte["TipoTitolare"];
export type TipoChi = Risposte["TipoChi"];
export type EntitaRegno = Risposte["EntitaRegno"];
/** Come si manda: {tipo, id}. */
export interface Chi { tipo: TipoChi; id: number }

export type ModificatoreRegno = Risposte["ModificatoreRegno"];
export type Pezzo = Risposte["Pezzo"];
export type TipoPezzo = "forma_governo" | "tipo_possedimento" | "tipo_relazione" | "legge_successione" | "misura" | "piano";
export type Pezzi = Risposte["Pezzi"];
export type Relazione = Risposte["Relazione"];
export type Elettore = Risposte["Elettore"];
export type Seggio = Risposte["Seggio"];
export type Posizione = Risposte["Posizione"];
export type Possedimento = Risposte["Possedimento"];
export type Dovuto = Risposte["Dovuto"];
/** D358: gli inneschi sono uno solo per tutti i sistemi (api/inneschi.ts); il regno e il vassallaggio li mostrano filtrati. */
export type { Innesco } from "./inneschi";
export type Vassallaggio = Risposte["Vassallaggio"];
export type Statistica = Risposte["Statistica"];
export type Dominio = Risposte["Dominio"];
export type InBloccoEsito = Risposte["InBloccoEsito"];
export type Evento = Risposte["Evento"];
export type Regno = Risposte["Regno"];
export type RegnoDettaglio = Risposte["RegnoDettaglio"];
export type Successione = Risposte["Successione"];
export type AvvisoRegno = Risposte["AvvisoRegno"];
export type MonetaDiConto = Risposte["MonetaDiConto"];

export interface RegnoCorpo {
  nome?: string; descrizione?: string | null; opportunita?: string; chiave?: string | null; forma_governo_id?: number | null;
  moneta_id?: number | null; baratto?: boolean; archiviato?: boolean;
  /** D489: l'accesso alla creazione, il motivo e la carta (null o vuoto = non scritto; l'accesso non è mai vuoto) */
  accesso?: AccessoRegno; motivo?: string | null; stile?: string | null; atmosfera?: string | null; adatto_a?: string | null;
  colore?: string | null; icona?: string | null;
}
export interface PezzoCorpo {
  nome?: string; descrizione?: string | null; archiviato?: boolean; emerge_da_id?: number | null; emerge_soglia?: number | null;
  portata?: number | null; flag?: string[]; modificatori?: { misura_id: number; tipo: "somma" | "aumenta"; valore: number }[];
}
export interface PosizioneIn { piano_id: number; x: number; y: number }
export interface PossedimentoCorpo {
  nome?: string; descrizione?: string; tipo_id?: number; contenitore_id?: number | null; amministratore?: Chi | null;
  capitale?: boolean; partenza?: boolean; portata?: number | null; misure?: Record<number, number | null>;
}
export interface SeggioCorpo {
  nome?: string; descrizione?: string; titolo_id?: number | null; legge_id?: number | null; mandato_s?: number | null;
  ordine?: number; facolta?: string[];
}
export type ConNote<T> = { seggio: T; note: string[] };

export const regniApi = {
  // regni e pezzi (D289, D299, D311, D314)
  elenco: () => request<Regno[]>("GET", R),
  dettaglio: (id: number) => request<RegnoDettaglio>("GET", `${R}/${enc(id)}`),
  crea: (b: { nome: string; descrizione?: string | null; opportunita?: string; chiave?: string | null } & Omit<RegnoCorpo, "nome" | "descrizione" | "opportunita" | "chiave" | "forma_governo_id" | "moneta_id" | "baratto" | "archiviato">) => request<RegnoDettaglio>("POST", R, b),
  modifica: (id: number, b: RegnoCorpo) => request<RegnoDettaglio>("PATCH", `${R}/${enc(id)}`, b),
  /** D495: gli stessi campi a più regni; tutto o niente, un evento nella storia. */
  inBlocco: (ids: number[], campi: Record<string, unknown>) => request<InBloccoEsito>("PATCH", `${R}/in-blocco`, { ids, campi }),
  possedimentiInBlocco: (ids: number[], campi: Record<string, unknown>) => request<InBloccoEsito>("PATCH", `${R}/possedimenti/in-blocco`, { ids, campi }),
  popoli: (id: number, righe: { razza_id: number; quota: number }[]) => request<RegnoDettaglio>("PUT", `${R}/${enc(id)}/popoli`, righe),
  culti: (id: number, righe: { dio_id: number; quota: number }[]) => request<RegnoDettaglio>("PUT", `${R}/${enc(id)}/culti`, righe),
  mercato: (id: number, b: {
    voci?: { verso: "produce" | "cerca"; oggetto_id: number | null; categoria_id: number | null; nota: string }[];
    cambi?: { moneta_id: number; in_moneta_id: number; tasso: number }[];
  }) => request<RegnoDettaglio>("PUT", `${R}/${enc(id)}/mercato`, b),
  pezzi: () => request<Pezzi>("GET", `${R}/pezzi`),
  /** I seggi di ogni organizzazione (regni, associazioni, casati, party), per i menu che scelgono un seggio. */
  seggiDiTutte: () => request<Risposte["RegniSeggiEsito"][]>("GET", `${R}/seggi`),
  creaPezzo: (tipo: TipoPezzo, nome: string, descrizione?: string | null) => request<Pezzo>("POST", `${R}/pezzi`, { tipo, nome, descrizione: descrizione ?? null }),
  modificaPezzo: (id: number, b: PezzoCorpo) => request<Pezzo>("PATCH", `${R}/pezzi/${enc(id)}`, b),

  // relazioni (D296)
  iniziaRelazione: (id: number, b: { altro_id: number; tipo_id: number; pubblica: boolean; nota: string }) =>
    request<Relazione>("POST", `${R}/${enc(id)}/relazioni`, b),
  modificaRelazione: (xid: number, b: { vista?: boolean; pubblica?: boolean; nota?: string }) => request<Relazione>("PATCH", `${R}/relazioni/${enc(xid)}`, b),
  fineRelazione: (xid: number) => request<Relazione>("POST", `${R}/relazioni/${enc(xid)}/fine`),
  eliminaRelazione: (xid: number) => request<void>("DELETE", `${R}/relazioni/${enc(xid)}`),

  // possedimenti (D293, D295, D296, D304, D307)
  possedimenti: (titolare?: { tipo: TipoTitolare; id: number } | null, contenitoreId?: number | null) => {
    const q = new URLSearchParams();
    if (titolare) { q.set("tipo", titolare.tipo); q.set("id", String(titolare.id)); }
    if (contenitoreId != null) q.set("contenitore_id", String(contenitoreId));
    const qs = q.toString();
    return request<Possedimento[]>("GET", `${R}/possedimenti${qs ? `?${qs}` : ""}`);
  },
  possedimento: (pid: number) => request<Possedimento>("GET", `${R}/possedimenti/${enc(pid)}`),
  creaPossedimento: (b: PossedimentoCorpo & { nome: string; tipo_id: number; titolare?: Chi | null; posizione?: PosizioneIn | null }) =>
    request<Possedimento>("POST", `${R}/possedimenti`, b),
  modificaPossedimento: (pid: number, b: PossedimentoCorpo) => request<Risposte["RegniPossedimentiModificaEsito"]>("PATCH", `${R}/possedimenti/${enc(pid)}`, b),
  passaggio: (pid: number, titolare: Chi | null, motivo: string) => request<Possedimento>("POST", `${R}/possedimenti/${enc(pid)}/passaggio`, { titolare, motivo }),
  posizione: (pid: number, b: PosizioneIn) => request<Possedimento>("POST", `${R}/possedimenti/${enc(pid)}/posizione`, b),
  eliminaPossedimento: (pid: number) => request<void>("DELETE", `${R}/possedimenti/${enc(pid)}`),

  // vassallaggi (D293, D306)
  vassallaggi: () => request<Vassallaggio[]>("GET", `${R}/vassallaggi`),
  creaVassallaggio: (vassallo: Chi, signore: Chi, nota: string) => request<Vassallaggio>("POST", `${R}/vassallaggi`, { vassallo, signore, nota }),
  rompiVassallaggio: (vid: number) => request<Vassallaggio>("POST", `${R}/vassallaggi/${enc(vid)}/rompi`),
  eliminaVassallaggio: (vid: number) => request<void>("DELETE", `${R}/vassallaggi/${enc(vid)}`),

  // dominio (D292) e storia (D296, D301)
  dominio: (tipo: TipoTitolare, id: number) => request<Dominio>("GET", `${R}/dominio?tipo=${enc(tipo)}&id=${enc(id)}`),
  /** D724: ciò che produce o cerca questo luogo, al posto del suo regno; vuoto = quello del regno. */
  mercatoDelLuogo: (pid: number, voci: { verso: "produce" | "cerca"; oggetto_id: number | null; categoria_id: number | null; nota: string }[]) =>
    request<Possedimento>("PUT", `${R}/possedimenti/${enc(pid)}/mercato`, { voci }),
  storia: (f: { regno_id?: number; possedimento_id?: number; seggio_id?: number } = {}) => {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(f)) if (v != null) q.set(k, String(v));
    const qs = q.toString();
    return request<Evento[]>("GET", `${R}/storia${qs ? `?${qs}` : ""}`);
  },

  // seggi e successione (D297, D300, D301, D322)
  creaSeggio: (rid: number, b: SeggioCorpo & { nome: string }) => request<Seggio>("POST", `${R}/${enc(rid)}/seggi`, b),
  modificaSeggio: (sid: number, b: SeggioCorpo) => request<ConNote<Seggio>>("PATCH", `${R}/seggi/${enc(sid)}`, b),
  eliminaSeggio: (sid: number) => request<Risposte["RegniSeggiToltoEsito"]>("DELETE", `${R}/seggi/${enc(sid)}`),
  elettori: (sid: number, righe: { tipo: "seggio" | "gruppo"; id: number }[]) => request<Seggio>("PUT", `${R}/seggi/${enc(sid)}/elettori`, righe),
  successione: (sid: number) => request<Successione>("GET", `${R}/seggi/${enc(sid)}/successione`),
  insedia: (sid: number, occupante: Chi | null, motivo: string) => request<ConNote<Seggio>>("POST", `${R}/seggi/${enc(sid)}/insedia`, { occupante, motivo }),

  // avvisi (D301, D302); gli inneschi stanno in api/inneschi.ts (D358)
  avvisi: () => request<AvvisoRegno[]>("GET", `${R}/avvisi`),

  // la moneta di conto della campagna (D323–D326): rotta del catalogo degli oggetti, solo Master
  monetaDiConto: () => request<MonetaDiConto>("GET", "/catalogo/moneta-di-conto"),
  impostaMonetaDiConto: (moneta_id: number, categoria_id?: number | null) =>
    request<Risposte["CatalogoMonetaDiContoScrittoEsito"]>("PUT", "/catalogo/moneta-di-conto", { moneta_id, ...(categoria_id != null ? { categoria_id } : {}) }),
};
