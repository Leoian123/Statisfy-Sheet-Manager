// API della sezione PNG (/api/png, solo Master). Composizione, pescate e numeri sono tutti nel backend (app/png):
// qui solo i tipi e le chiamate. Lo stesso motore serve la pagina Mondo → PNG e il wizard PNG della Forgia.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Npc } from "./types";

export type Atteggiamento = Risposte["Atteggiamento"];

/** Strati di un PNG: ruolo → età → razza → luogo → ritocchi. D515 (P-6): ogni strato si indica **per id**
 *  (`ruolo_id`, `eta_id`: un preset; `razza_id`; `regno_id`: l'organizzazione; `insediamento_id`: il tipo di
 *  possedimento; `zona_id`: il possedimento di una zona scritta); la chiave accanto (`ruolo`, `zona`…) è il segno con
 *  cui il motore e la Forgia lo leggono ancora. Il server fa vincere l'id. */
export interface Strati {
  ruolo: string;
  eta: string;
  razza: string;
  regno?: string;
  insediamento?: string;
  zona?: string;
  ruolo_id?: number | null;
  eta_id?: number | null;
  razza_id?: number | null;
  regno_id?: number | null;
  insediamento_id?: number | null;
  zona_id?: number | null;
  ritocchi: string[];
}

export type Campo = Risposte["Campo"];
export type VocePng = Risposte["VocePng"];
export type Composizione = Risposte["Composizione"];
export type Immagine = Risposte["Immagine"];
export type Ritratto = Risposte["Ritratto"];
export type StatoPartita = Risposte["StatoPartita"];
export type Scheda = Risposte["Scheda"];
export type Combattimento = Risposte["Combattimento"];
export type Comparsa = Risposte["Comparsa"];
export type StratoScelta = Risposte["StratoScelta"];
export type CatalogoPng = Risposte["CatalogoPng"];
export type Nota = Risposte["Nota"];
export type Prova = Risposte["Prova"];
export type Controllo = Risposte["Controllo"];

/** Bozza di un PNG: strati + seme + campi scritti a mano. È la stessa forma del wizard PNG della Forgia. */
export interface BozzaPng extends Strati {
  seme: number;
  nome?: string;
  livello?: number | string;
  genere?: "m" | "f" | "";
  campi: Record<string, string>;
}

export type NuovoOut = Risposte["NuovoOut"];
export type ConfrontoPng = Risposte["ConfrontoPng"];

const strati = (s: Partial<Strati>) => Object.fromEntries(Object.entries(s).filter(([, v]) => v !== "" && v != null));

export const pngApi = {
  catalogo: () => request<CatalogoPng>("GET", "/png/catalogo"),
  componi: (s: Strati) => request<Composizione>("POST", "/png/componi", strati({
    ruolo: s.ruolo, eta: s.eta, razza: s.razza, regno: s.regno, insediamento: s.insediamento, zona: s.zona, ritocchi: s.ritocchi,
    ruolo_id: s.ruolo_id, eta_id: s.eta_id, razza_id: s.razza_id, regno_id: s.regno_id, insediamento_id: s.insediamento_id, zona_id: s.zona_id,
  })),
  /** Le varianti di razza di un ruolo (un preset, per id). */
  confronta: (ruoloId: number) => request<ConfrontoPng>("GET", `/png/confronta/${ruoloId}`),
  nuovo: (b: BozzaPng, opts: { salva?: boolean; ritratto?: Ritratto } = {}) => {
    const { livello, genere, nome, ...resto } = b;
    return request<NuovoOut>("POST", "/png/nuovo", {
      ...strati(resto), campi: Object.fromEntries(Object.entries(b.campi).filter(([, v]) => v.trim())),
      ...(nome?.trim() ? { nome: nome.trim() } : {}), ...(Number(livello) > 0 ? { livello: Number(livello) } : {}),
      ...(genere ? { genere } : {}), ...opts,
    });
  },
  /** `ruoliId`: i ruoli fra cui pescare, per id (vuoto = quelli soliti di una scena: cittadini, contadini, guardie…). */
  comparse: (luogo: Partial<Strati>, quante: number, salva = false, seme?: number, ruoliId?: number[]) =>
    request<Risposte["PngComparseNuovoEsito"]>("POST", "/png/comparse",
      { ...strati({ zona_id: luogo.zona_id, regno_id: luogo.regno_id, insediamento_id: luogo.insediamento_id }), quante, salva, ...(seme ? { seme } : {}),
        ...(ruoliId?.length ? { ruoli_id: ruoliId } : {}) }),
  schede: () => request<Npc[]>("GET", "/png/schede"),
  /** D496: PNG, persone segnaposto, legami e membri in una richiesta; tutto o niente; `prova` non salva. */
  creaInBlocco: (corpo: Record<string, unknown>) => request<CreaInBloccoEsito>("POST", "/png/in-blocco", corpo),
  vocabolario: () => request<Vocabolario>("GET", "/png/in-blocco/vocabolario"),
  /** D495: lo stesso luogo a più PNG; tutto o niente. */
  inBlocco: (ids: number[], campi: { luogo?: string; possedimento_id?: number | null }) => request<Risposte["PngSchedeInBloccoModificaEsito"]>("PATCH", "/png/schede/in-blocco", { ids, campi }),
  ritocca: (id: number, campi: Record<string, unknown>, extra: { nome?: string; livello?: number; possedimento_id?: number | null } = {}) =>
    request<Risposte["PngSchedeModificaEsito"]>("PATCH", `/png/schede/${id}`, { campi, ...extra }),
  /** D508: dove si trova adesso (un possedimento, o null), separato da «Vive a». */
  siTrova: (id: number, possedimento_id: number | null) => request<Risposte["PngSchedeSiTrovaScrittoEsito"]>("PUT", `/png/schede/${id}/si-trova`, { possedimento_id }),
  /** D508: un altro nome; parte nascosto ai giocatori e si rivela con «Rivela a…». */
  aggiungiAlias: (id: number, nome: string) => request<Risposte["PngSchedeAliasNuovoEsito"]>("POST", `/png/schede/${id}/alias`, { nome }),
  togliAlias: (aliasId: number) => request<Risposte["PngAliasToltoEsito"]>("DELETE", `/png/alias/${aliasId}`),
  /** D589: un'altra personalità: nuova (`nome`) o un PNG che c'è già (`npc_id`). */
  nuovaPersonalita: (id: number, p: { nome: string } | { npc_id: number }) =>
    request<Risposte["PngSchedeSiTrovaScrittoEsito"]>("POST", `/png/schede/${id}/personalita`, p),
  /** D589: la personalità torna un PNG a sé. */
  separa: (id: number) => request<Risposte["PngSchedeSiTrovaScrittoEsito"]>("DELETE", `/png/schede/${id}/personalita`),
  /** D590: da adesso si incontra questa personalità. */
  inScena: (id: number) => request<Risposte["PngAliasToltoEsito"]>("PUT", `/png/schede/${id}/in-scena`),
  /** D590: il PG sa che queste personalità (due o più) sono la stessa persona; nessuna = non lo sa più. */
  identita: (id: number, pg_id: number, npc_ids: number[]) => request<Risposte["PngAliasToltoEsito"]>("PUT", `/png/schede/${id}/identita`, { pg_id, npc_ids }),
  /** I campi di un PNG senza scheda. */
  correggi: (id: number, campi: { name?: string; role?: string; note?: string; possedimento_id?: number | null }) => request<Npc>("PATCH", `/npcs/${id}`, campi),
  /** D508: un esemplare diventa un PNG dell'archivio, con tutto ciò che ha. */
  daEsemplare: (esemplareId: number, nome?: string) =>
    request<Risposte["PngSchedeSiTrovaScrittoEsito"]>("POST", `/png/da-esemplare/${esemplareId}`, nome ? { nome } : {}),
  combattimento: (id: number) => request<Combattimento>("GET", `/png/schede/${id}/combattimento`),
  promuovi: (id: number) => request<Risposte["PngSchedePromuoviNuovoEsito"]>("POST", `/png/schede/${id}/promuovi`),
  aggiorna: (id: number, ev: { giorno?: number; affinita?: number; motivo?: string; memoria?: string[]; legami?: string[]; morto?: string;
                               eccezione?: boolean; prima_impressione?: boolean; annulla_morte?: boolean }) =>
    request<Risposte["PngSchedePromuoviNuovoEsito"]>("POST", `/png/schede/${id}/aggiorna`, ev),
  riga: (id: number) => request<Risposte["PngSchedeRigaEsito"]>("GET", `/png/schede/${id}/riga`),
  controlla: () => request<Controllo>("GET", "/png/controlla"),
};

export type CreaInBloccoEsito = Risposte["CreaInBloccoEsito"];
export type Vocabolario = Risposte["Vocabolario"];
