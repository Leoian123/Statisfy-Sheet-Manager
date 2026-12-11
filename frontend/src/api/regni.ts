// I regni del Master (D289–D326, `/api/regni`, tutto `require_master`): regni e pezzi, possedimenti, vassallaggi,
// seggi e successione, avvisi, dominio e storia (gli inneschi: api/inneschi.ts, D358). Più la moneta di conto della campagna (D323–D326), che sta
// fra le rotte del catalogo degli oggetti (`/api/catalogo/moneta-di-conto`). Tutto per id; le regole le applica solo
// il server. Le viste del giocatore (`/regni/pubblici`) hanno il loro client, non questo.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { CartaRegno } from "./types";
import type { AccessoRegno } from "../lib/regniPartenza";

const enc = encodeURIComponent;
const R = "/regni";

export interface Breve { id: number; nome: string }
export type TipoTitolare = TipoPortatore | "regno";
export type TipoChi = TipoTitolare | "seggio";
/** Un titolare, un amministratore, un occupante, un vassallo o un signore, come lo rende il server. */
export interface Entita { tipo: TipoChi; id: number; nome: string }
/** Come si manda: {tipo, id}. */
export interface Chi { tipo: TipoChi; id: number }

export interface Modificatore { id: number; misura_id: number; misura: string; tipo: "somma" | "aumenta"; valore: number }
export interface Pezzo {
  id: number; nome: string; descrizione: string; archiviato: boolean; modificatori: Modificatore[];
  /** solo il tipo di possedimento (D294, D295) */
  emerge_da_id?: number | null; emerge_soglia?: number | null; portata?: number | null;
  /** solo la legge di successione (D300) */
  flag?: string[];
}
export type TipoPezzo = "forma_governo" | "tipo_possedimento" | "tipo_relazione" | "legge_successione" | "misura" | "piano";
export type Pezzi = Record<TipoPezzo, Pezzo[]> & { facolta: { codice: string; descrizione: string }[] };

export interface Relazione {
  id: number; regno: (Breve & { archiviato: boolean }) | null; altro: (Breve & { archiviato: boolean }) | null;
  tipo: Breve | null; dall_ora: number; all_ora: number | null; in_corso: boolean; pubblica: boolean; vista: boolean; nota: string;
}
export interface Elettore { tipo: "seggio" | "gruppo"; id: number; nome: string }
export interface Seggio {
  id: number; regno_id: number; nome: string; descrizione: string; ordine: number; titolo: Breve | null;
  legge: (Breve & { descrizione: string; flag: string[] }) | null; mandato_s: number | null;
  occupante: Entita | null; insediato_ora: number | null; scade_ora: number | null; secondi_rimasti: number | null;
  elettori: Elettore[]; facolta: string[];
}
export interface Posizione { piano: Breve | null; x: number; y: number; da_ora: number; a_ora: number | null }
export interface Possedimento {
  id: number; nome: string; descrizione: string; tipo: Breve; contenitore: Breve | null; titolare: Entita | null;
  terra_di_nessuno: boolean; amministratore: Entita | null; capitale: boolean; partenza: boolean; portata: number | null; portata_propria: number | null;
  misure: { misura_id: number; nome: string; valore: number }[]; posizione: Posizione | null;
  /** solo nel dettaglio */
  posizioni?: Posizione[]; storia?: Evento[]; contiene?: Breve[];
  /** D496: i PNG che ci vivono */
  abitanti?: { id: number; nome: string; ruolo: string }[];
}
export interface Dovuto {
  misura_id: number; misura: string; per_volta: number; scatti: number; totale: number; dominio_del_vassallo: number | null;
  percentuale: number | null; quantita: number | null; vassallo: Entita; signore: Entita;
}
/** D358: gli inneschi sono uno solo per tutti i sistemi (api/inneschi.ts); il regno e il vassallaggio li mostrano filtrati. */
export type { Innesco } from "./inneschi";
import type { Innesco } from "./inneschi";
export interface Vassallaggio {
  id: number; vassallo: Entita | null; signore: Entita | null; dall_ora: number; all_ora: number | null; in_corso: boolean;
  nota: string; contratto: Innesco[];
}
export interface Statistica {
  misura_id: number; nome: string; base: number; valore: number; modificatori: (Modificatore & { fonte: string })[];
}
export interface Dominio {
  titolare: Entita; possedimenti: { id: number; nome: string; tipo: string }[];
  vassalli: (Omit<Dominio, "vassalli"> & { vassallaggio_id: number; vassalli: unknown[] })[];
  statistiche: Statistica[];
  province: {
    con_nome: { id: number; nome: string; tipo: string }[];
    emerse: { tipo_id: number; tipo: string; quante: number; da_tipo: string; conta: number; soglia: number }[];
  };
}
export interface InBloccoEsito { cambiati: number; evento_id: number; testo: string }

export interface Evento {
  id: number; ora: number; creato_at: string; genere: string; regno_id: number | null; possedimento_id: number | null;
  seggio_id: number | null; innesco_id: number | null; da: string; a: string; dati: Record<string, unknown> | null; nota: string;
}
export interface Regno extends CartaRegno {
  id: number; nome: string; descrizione: string; opportunita: string; chiave: string | null; archiviato: boolean; alias: string[];
  /** D489: l'accesso alla creazione e il motivo di un regno chiuso */
  accesso: AccessoRegno; motivo: string;
  forma_governo: Breve | null; culto: Breve | null; culti: { dio_id: number; nome: string; quota: number }[];
  /** D311, D323: la moneta (o quella di conto se non definita), il baratto */
  moneta: Breve | null; baratto: boolean; moneta_definita: boolean;
  capitale: Breve | null; popoli: { razza_id: number; nome: string; quota: number }[];
  mercato: { id: number; verso: "produce" | "cerca"; oggetto_id: number | null; categoria_id: number | null; nome: string; nota: string }[];
  cambi: { id: number; moneta_id: number; moneta: string; in_moneta_id: number; in_moneta: string; tasso: number }[];
  relazioni: Relazione[]; seggi: Seggio[];
}
export interface RegnoDettaglio extends Regno {
  possedimenti: Possedimento[]; dominio: Dominio; vassallaggi: Vassallaggio[]; inneschi: Innesco[]; storia: Evento[];
}
export interface Successione {
  seggio_id: number; seggio: string; legge: Breve | null;
  elettori: { tipo: TipoPortatore; id: number; nome: string; via: string }[];
  candidati: { tipo: TipoPortatore; id: number; nome: string; via: string }[];
  decide: "elettori" | "master"; giocatori_fra_elettori: boolean; testo: string;
}
export interface AvvisoRegno {
  tipo: "seggio_vacante" | "occupante_morto" | "mandato_scaduto" | "innesco" | "relazione";
  regno_id: number | null; testo: string; seggio_id?: number; successione?: Successione; innesco_id?: number; scatti?: number;
  dovuto?: Dovuto | null; missione_id?: number | null; relazione_id?: number;
}
export interface MonetaDiConto {
  moneta: (Breve & { valore: number | null }) | null; categoria: Breve | null;
  /** D327: le valute che i menu propongono (gli oggetti della categoria delle monete e sotto). */
  valute: (Breve & { valore: number | null })[];
}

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
  seggiDiTutte: () => request<{ id: number; nome: string; regno_id: number; organizzazione: string }[]>("GET", `${R}/seggi`),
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
  modificaPossedimento: (pid: number, b: PossedimentoCorpo) => request<Possedimento & { note?: string[] }>("PATCH", `${R}/possedimenti/${enc(pid)}`, b),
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
  storia: (f: { regno_id?: number; possedimento_id?: number; seggio_id?: number } = {}) => {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(f)) if (v != null) q.set(k, String(v));
    const qs = q.toString();
    return request<Evento[]>("GET", `${R}/storia${qs ? `?${qs}` : ""}`);
  },

  // seggi e successione (D297, D300, D301, D322)
  creaSeggio: (rid: number, b: SeggioCorpo & { nome: string }) => request<Seggio>("POST", `${R}/${enc(rid)}/seggi`, b),
  modificaSeggio: (sid: number, b: SeggioCorpo) => request<ConNote<Seggio>>("PATCH", `${R}/seggi/${enc(sid)}`, b),
  eliminaSeggio: (sid: number) => request<{ note: string[] }>("DELETE", `${R}/seggi/${enc(sid)}`),
  elettori: (sid: number, righe: { tipo: "seggio" | "gruppo"; id: number }[]) => request<Seggio>("PUT", `${R}/seggi/${enc(sid)}/elettori`, righe),
  successione: (sid: number) => request<Successione>("GET", `${R}/seggi/${enc(sid)}/successione`),
  insedia: (sid: number, occupante: Chi | null, motivo: string) => request<ConNote<Seggio>>("POST", `${R}/seggi/${enc(sid)}/insedia`, { occupante, motivo }),

  // avvisi (D301, D302); gli inneschi stanno in api/inneschi.ts (D358)
  avvisi: () => request<AvvisoRegno[]>("GET", `${R}/avvisi`),

  // la moneta di conto della campagna (D323–D326): rotta del catalogo degli oggetti, solo Master
  monetaDiConto: () => request<MonetaDiConto>("GET", "/catalogo/moneta-di-conto"),
  impostaMonetaDiConto: (moneta_id: number, categoria_id?: number | null) =>
    request<MonetaDiConto & { note: string[] }>("PUT", "/catalogo/moneta-di-conto", { moneta_id, ...(categoria_id != null ? { categoria_id } : {}) }),
};
