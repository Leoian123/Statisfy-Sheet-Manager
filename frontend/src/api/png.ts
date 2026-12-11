// API della sezione PNG (/api/png, solo Master). Composizione, pescate e numeri sono tutti nel backend (app/png):
// qui solo i tipi e le chiamate. Lo stesso motore serve la pagina Mondo → PNG e il wizard PNG della Forgia.
import { request } from "./client";
import type { Npc } from "./types";

/** D528: uno degli atteggiamenti che il server manda (`vocabolari.atteggiamenti`). */
export type Atteggiamento = string;
export type Dettaglio = "comparsa" | "scheda" | "completa";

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

/** Valore composto con lo strato che l'ha deciso, il file e la riga, il commento FONTE/PROPOSTA. */
export interface Campo { valore: unknown; da: string; dove: string; nota: string; prima?: unknown; sposta?: number }
export interface Voce { voce: string; da: string; dove: string; nota: string }

export interface Composizione {
  strati: Record<string, unknown>;
  campi: Record<string, Campo>;
  elenchi: Record<string, Voce[]>;
  atteggiamento: { frequenze: Record<Atteggiamento, number>; storia: (Partial<Campo> & { sposta?: Record<string, number> })[] };
  canone: string[];
  motivo_richiesto: string[];
  avvisi: string[];
  errori: string[];
}

export interface Immagine { id: string; src: string; principale: boolean; nota?: string }
export interface Ritratto { descrizione: string; immagini: Immagine[] }

export interface StatoPartita {
  vivo: boolean;
  atteggiamento_iniziale: Atteggiamento | null;
  affinita: number;
  memoria: { giorno?: number | null; testo: string }[];
  legami: { giorno?: number | null; testo: string }[];
  registro?: { giorno: number | null; chiesto: number; applicato: number; motivo: string; regola: string }[];
  morte?: { giorno: number | null; causa: string };
}

export interface Scheda {
  id: string;
  dettaglio: Dettaglio;
  provenienza: { ruolo: string; eta: string; razza: string; luogo: string; insediamento: string; ritocchi: string[]; seme: number };
  nome: string;
  genere: "m" | "f";
  livello: number;
  ruolo: string;
  razza: string;
  eta: { fase: string; apparente: number | null; vera: number | null };
  luogo: string;
  conta: string;
  tratti: string[];
  vuole: string | null; teme: string | null; difetto: string | null; forestieri: string | null; prezzo: string | null; vita: string | null;
  contraddizione: string | null;
  contraddizione_spunto?: string | null;
  perche_qui?: string | null;
  voce: string;
  sa: string[]; dicerie: string[]; puo_dare: string[]; no_tipici: string[]; malizia: string[]; segni: string[]; limiti: string[];
  corporatura: string;
  addestramento: string;
  profilo: Record<"STR" | "DEX" | "VIT" | "INT", string>;
  mestiere: { nome: string; grado: string | null } | null;
  ricchezza: string;
  motivo: string | null;
  stato_iniziale: StatoPartita;
  stato: Record<string, StatoPartita>;
  origine: Record<string, string>;
  da_ritoccare: string[];
  ritratto: Ritratto;
  completa?: Record<string, Record<string, unknown> | string | null>;
  db_id?: number;
}

export interface Combattimento {
  combatte: boolean | null;
  nota?: string;
  vita?: number; danno?: number; mana?: number; stamina?: number;
  formula_vita?: string; formula_danno?: string;
  modello?: string; livello?: number; taglia?: string; rarita?: string; addestramento?: string; abilita?: number[] | null; rango?: string;
}

export interface Comparsa {
  dettaglio: "comparsa"; id: string; nome: string; genere: "m" | "f"; ruolo: string; razza: string; eta: string; livello: number;
  tratto: string; difetto: string; atteggiamento: Atteggiamento; voce: string; provenienza: Scheda["provenienza"];
}

/** Uno strato fra cui scegliere, per id (D515, P-6): `chiave` = il segno del motore, `nome` = come si legge. */
export interface StratoScelta { id: number | null; chiave: string; nome: string; descrizione?: string | null; eredita_id?: number | null; preset_id?: number | null }

export interface Catalogo {
  ruoli: StratoScelta[];
  eta: StratoScelta[];
  razze: StratoScelta[];
  regni: StratoScelta[];
  insediamenti: StratoScelta[];
  zone: (StratoScelta & { regno: string; insediamento: string })[];
  modello_numeri: string;
}

export interface Nota { dove: string; testo: string; genere?: "avviso" | "proposta" | "null" }
export interface Prova { nome: string; prova: string; atteso: string; esito: string; ok: boolean; dettagli: string[]; note: string[] }
export interface Controllo { errori: Nota[]; avvisi: Nota[]; prove: Prova[]; prove_ok: boolean }

/** Bozza di un PNG: strati + seme + campi scritti a mano. È la stessa forma del wizard PNG della Forgia. */
export interface Bozza extends Strati {
  seme: number;
  nome?: string;
  livello?: number | string;
  genere?: "m" | "f" | "";
  campi: Record<string, string>;
}

export interface NuovoOut {
  scheda: Scheda;
  avvisi: string[];
  errori: string[];
  composizione: Composizione;
  combattimento: Combattimento;
  seme: number;
  npc?: Npc;
}

export interface Confronto {
  ruolo: string;
  varianti: Record<string, { cambia: Record<string, Record<string, unknown>>; errori: string[]; motivo_richiesto: string[] }>;
}

const strati = (s: Partial<Strati>) => Object.fromEntries(Object.entries(s).filter(([, v]) => v !== "" && v != null));

export const pngApi = {
  catalogo: () => request<Catalogo>("GET", "/png/catalogo"),
  componi: (s: Strati) => request<Composizione>("POST", "/png/componi", strati({
    ruolo: s.ruolo, eta: s.eta, razza: s.razza, regno: s.regno, insediamento: s.insediamento, zona: s.zona, ritocchi: s.ritocchi,
    ruolo_id: s.ruolo_id, eta_id: s.eta_id, razza_id: s.razza_id, regno_id: s.regno_id, insediamento_id: s.insediamento_id, zona_id: s.zona_id,
  })),
  /** Le varianti di razza di un ruolo (un preset, per id). */
  confronta: (ruoloId: number) => request<Confronto>("GET", `/png/confronta/${ruoloId}`),
  nuovo: (b: Bozza, opts: { salva?: boolean; ritratto?: Ritratto } = {}) => {
    const { livello, genere, nome, ...resto } = b;
    return request<NuovoOut>("POST", "/png/nuovo", {
      ...strati(resto), campi: Object.fromEntries(Object.entries(b.campi).filter(([, v]) => v.trim())),
      ...(nome?.trim() ? { nome: nome.trim() } : {}), ...(Number(livello) > 0 ? { livello: Number(livello) } : {}),
      ...(genere ? { genere } : {}), ...opts,
    });
  },
  /** `ruoliId`: i ruoli fra cui pescare, per id (vuoto = quelli soliti di una scena: cittadini, contadini, guardie…). */
  comparse: (luogo: Partial<Strati>, quante: number, salva = false, seme?: number, ruoliId?: number[]) =>
    request<{ comparse: Comparsa[]; seme: number; avvisi: string[]; npc?: Npc[] }>("POST", "/png/comparse",
      { ...strati({ zona_id: luogo.zona_id, regno_id: luogo.regno_id, insediamento_id: luogo.insediamento_id }), quante, salva, ...(seme ? { seme } : {}),
        ...(ruoliId?.length ? { ruoli_id: ruoliId } : {}) }),
  schede: () => request<Npc[]>("GET", "/png/schede"),
  /** D496: PNG, persone segnaposto, legami e membri in una richiesta; tutto o niente; `prova` non salva. */
  creaInBlocco: (corpo: Record<string, unknown>) => request<CreaInBloccoEsito>("POST", "/png/in-blocco", corpo),
  vocabolario: () => request<Vocabolario>("GET", "/png/in-blocco/vocabolario"),
  /** D495: lo stesso luogo o la stessa fiducia a più PNG; tutto o niente. */
  inBlocco: (ids: number[], campi: { luogo?: string; fiducia?: string; possedimento_id?: number | null }) => request<{ cambiati: number; nomi: string[]; testo: string }>("PATCH", "/png/schede/in-blocco", { ids, campi }),
  ritocca: (id: number, campi: Record<string, unknown>, extra: { nome?: string; livello?: number; possedimento_id?: number | null } = {}) =>
    request<{ npc: Npc; errori: Nota[]; avvisi: Nota[]; note: string[] }>("PATCH", `/png/schede/${id}`, { campi, ...extra }),
  /** D508: dove si trova adesso (un possedimento, o null), separato da «Vive a». */
  siTrova: (id: number, possedimento_id: number | null) => request<{ npc: Npc; note: string[] }>("PUT", `/png/schede/${id}/si-trova`, { possedimento_id }),
  /** D508: un altro nome; parte nascosto ai giocatori e si rivela con «Rivela a…». */
  aggiungiAlias: (id: number, nome: string) => request<{ npc: Npc; alias: { id: number; nome: string } }>("POST", `/png/schede/${id}/alias`, { nome }),
  togliAlias: (aliasId: number) => request<{ npc: Npc }>("DELETE", `/png/alias/${aliasId}`),
  /** D508: un esemplare diventa un PNG dell'archivio, con tutto ciò che ha. */
  daEsemplare: (esemplareId: number, nome?: string) =>
    request<{ npc: Npc; note: string[] }>("POST", `/png/da-esemplare/${esemplareId}`, nome ? { nome } : {}),
  combattimento: (id: number) => request<Combattimento>("GET", `/png/schede/${id}/combattimento`),
  promuovi: (id: number) => request<{ npc: Npc; avvisi: string[] }>("POST", `/png/schede/${id}/promuovi`),
  aggiorna: (id: number, ev: { giorno?: number; affinita?: number; motivo?: string; memoria?: string[]; legami?: string[]; morto?: string;
                               eccezione?: boolean; prima_impressione?: boolean; annulla_morte?: boolean }) =>
    request<{ npc: Npc; avvisi: string[] }>("POST", `/png/schede/${id}/aggiorna`, ev),
  riga: (id: number) => request<{ celle: string[]; markdown: string }>("GET", `/png/schede/${id}/riga`),
  controlla: () => request<Controllo>("GET", "/png/controlla"),
};

/** D496: l'esito di `POST /api/png/in-blocco`. */
export interface CreaInBloccoEsito {
  png: { rif: string; key: string; id: number; nome: string; livello: number; ruolo: string; razza: string;
         possedimento: { id: number; nome: string } | null; avvisi: string[] }[];
  persone: { rif: string; key: string; id: number; nome: string }[];
  legami: { id: number; da: string; a: string; tipo: string; da_nome: string; a_nome: string }[];
  membri: { chi: string; nome: string; organizzazione: string; organizzazione_id: number }[];
  testo: string; prova: boolean;
}
export interface Vocabolario {
  ruoli: string[]; eta: string[]; razze: string[]; regni: string[]; insediamenti: string[];
  zone: { zona: string; nome?: string | null }[];
  /** D515: gli stessi strati per id. */
  strati_id?: { ruoli: { chiave: string; ruolo_id: number }[]; eta: { chiave: string; eta_id: number }[];
                razze: { chiave: string; razza_id: number | null }[]; regni: { chiave: string; regno_id: number | null }[] };
  tipi_legame: { tipo_id: number; nome: string }[];
  organizzazioni: { organizzazione_id: number; key: string; nome: string; ranghi: { rango_id: number; nome: string }[] }[];
  possedimenti: { possedimento_id: number; key: string; nome: string }[];
  pg: { key: string; nome: string }[]; png: { key: string; nome: string; ruolo: string }[]; persone: { key: string; nome: string }[];
}
