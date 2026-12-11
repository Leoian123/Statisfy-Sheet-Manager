// Titoli (passo 9; D6, D9, D18, D21, D59), solo Master. Il catalogo dei titoli (Mondo → Catalogo → Titoli) e i
// titoli dei personaggi. Un titolo ha rarità (chiave della scala chiusa), `unico` e le concessioni: un'abilità o uno
// status del catalogo, per id, **vincolata** (vale finché si ha il titolo) oppure no (consegnata una volta, e resta:
// D80). Un titolo non ha modificatori suoi: un bonus è un'abilità passiva che lo porta, concessa dal titolo (D82);
// `bonus` nel corpo la crea e la concede in un solo gesto. D113 §3: una fonte ha anche la sua lista di **statistiche che
// dà** (bonus fissi, per id, vincolati o no come ogni concessione). I numeri li calcola solo il server.
import type { TipoPossessore } from "../lib/portatori";
import { request } from "./client";
import type { Modificatore, RigaMod } from "./modificatori";
import type { Character, Npc } from "./types";
import type { RaritaDef } from "./catalogo";

/** `grado` per un'abilità; `stack`, `valore` e (solo se non è vincolata) `durata_s` per uno status. */
export interface ParametriConcessione { grado?: number; stack?: number; valore?: number; durata_s?: number; quantita?: number }
/** D164: quando vale ciò che dà una fonte che ha stati (un oggetto); null per le altre fonti. D515: un luogo
 *  (possedimento o tipo di possedimento) vale per chi ci vive o per chi ci si trova. */
export type ValeSe = "indossato" | "posseduto" | "vive" | "si_trova";
/** Una concessione con i nomi letti dal catalogo. `testo` = la riga da leggere. `modificatori` = ciò che la passiva
 *  concessa cambia ai numeri (vuoto per tutto il resto): è lì che si legge un bonus della fonte. Sulla scheda di un
 *  personaggio una classe dice anche se la concessione viene da una classe madre (`ereditata`) e se vale adesso (`vale`). */
export interface Concessione {
  id: number; fonte_id: number; oggetto_id: number; oggetto: string | null;
  oggetto_tipo: "abilita" | "status" | "oggetto" | null; oggetto_sottotipo: string | null; archiviato: boolean;
  /** D164: quando vale (per una fonte che è un oggetto) */
  vale_se?: ValeSe | null;
  vincolata: boolean; parametri: ParametriConcessione | null; modificatori: Modificatore[]; testo: string;
  ereditata?: boolean; vale?: boolean;
  /** D90: quante volte al massimo uno stesso personaggio la riceve (vuoto = senza limite); `avviso` = ciò che il
   *  server segnala a chi scrive la fonte (uno status che consegna un'abilità senza limite) */
  limite_consegne?: number | null; avviso?: string | null;
}
export interface RigaConcessione {
  id?: number | null; oggetto_id: number; vincolata: boolean; parametri?: ParametriConcessione | null; limite_consegne?: number;
  vale_se?: ValeSe;
}
/** D113 §3: una riga delle statistiche che una fonte dà (titolo, classe, razza, talento), come la rilegge il server.
 *  Sulla scheda di un personaggio una classe dice anche se viene da una madre (`ereditata`) e se vale adesso (`vale`). */
export interface StatisticaFonte {
  id: number; statistica_id: number; nome: string; codice: string; valore: number; vincolata: boolean; testo: string;
  ereditata?: boolean; vale?: boolean; vale_se?: ValeSe | null;
}
/** Una riga come la manda l'editor: la statistica per id, il valore (mai 0), vincolata o no (predefinito no, D80). */
export interface RigaStatistica { statistica_id: number; valore: number; vincolata: boolean; vale_se?: ValeSe }
/** Una statistica del catalogo fra cui l'editor di una fonte sceglie. */
export interface StatisticaScelta { id: number; codice: string; nome: string; archiviata: boolean }

/** Un bonus scritto nell'editor di una fonte: nasce la passiva (con quel nome, o uno proposto) e la concessione. */
export interface BonusCorpo { nome?: string; vincolata: boolean; modificatori: RigaMod[]; vale_se?: ValeSe }

export interface TitoloDef {
  id: number; nome: string; descrizione: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string; unico: boolean;
  alias: string[]; stato: string; archiviata: boolean;
  /** D282: anche un PNG (`tipo` «png»); un titolo unico resta unico fra PG e PNG */
  statistiche: StatisticaFonte[]; concessioni: Concessione[]; possessori: { id: number; nome: string; tipo?: TipoPossessore }[];
}
export interface Concedibili {
  abilita: { id: number; nome: string; tipo: string; x: number; archiviata: boolean }[];
  status: { id: number; nome: string; archiviata: boolean }[];
  /** D170: gli oggetti del catalogo, che si consegnano una volta con la quantità */
  oggetti?: { id: number; nome: string; archiviata: boolean }[];
}
export interface SezTitoli {
  id?: number;
  /** ciò che una modifica ha fatto a chi possiede il titolo (ciò che è stato consegnato, ciò che non si è potuto dare) */
  note?: string[];
  titoli: TitoloDef[]; rarita: RaritaDef[]; concedibili: Concedibili; statistiche_catalogo: StatisticaScelta[];
}
export interface TitoloCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; unico?: boolean; alias?: string[];
  concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
}
/** Un titolo che il personaggio possiede, come lo mostra la scheda (`Character.titoli`). */
export interface TitoloPosseduto {
  id: number; titolo_id: number; nome: string; descrizione: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string;
  unico: boolean; archiviato: boolean; acquisito_at: string; statistiche?: StatisticaFonte[]; concessioni: Concessione[];
}
export interface EsitoTitolo { character: Character; note: string[] }
/** D282: dare o togliere un titolo a un PNG risponde con il PNG. */
export interface EsitoTitoloPng { npc: Npc; note: string[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");
export const titoliApi = {
  catalogo: () => request<SezTitoli>("GET", "/titoli"),
  /** `abbozzo` = nasce da un nome scritto al volo (D6): resta «da completare» finché non lo salvi dal catalogo */
  crea: (b: TitoloCorpo & { nome: string; abbozzo?: boolean }) => request<SezTitoli>("POST", "/titoli", b),
  modifica: (id: number, b: TitoloCorpo) => request<SezTitoli>("PATCH", `/titoli/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezTitoli>("POST", `/titoli/${id}/${stato(a)}`),
  dai: (charId: number, titoloId: number) => request<EsitoTitolo>("POST", `/titoli/pg/${charId}`, { titolo_id: titoloId }),
  togli: (charId: number, titoloId: number) => request<EsitoTitolo>("DELETE", `/titoli/pg/${charId}/${titoloId}`),
  daiPng: (npcId: number, titoloId: number) => request<EsitoTitoloPng>("POST", `/titoli/png/${npcId}`, { titolo_id: titoloId }),
  togliPng: (npcId: number, titoloId: number) => request<EsitoTitoloPng>("DELETE", `/titoli/png/${npcId}/${titoloId}`),
};
