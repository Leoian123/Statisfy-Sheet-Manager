// Titoli (passo 9; D6, D9, D18, D21, D59), solo Master. Il catalogo dei titoli (Mondo → Catalogo → Titoli) e i
// titoli dei personaggi. Un titolo ha rarità (chiave della scala chiusa), `unico` e le concessioni: un'abilità o uno
// status del catalogo, per id, **vincolata** (vale finché si ha il titolo) oppure no (consegnata una volta, e resta:
// D80). Un titolo non ha modificatori suoi: un bonus è un'abilità passiva che lo porta, concessa dal titolo (D82);
// `bonus` nel corpo la crea e la concede in un solo gesto. D113 §3: una fonte ha anche la sua lista di **statistiche che
// dà** (bonus fissi, per id, vincolati o no come ogni concessione). I numeri li calcola solo il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { RigaMod } from "./modificatori";

export type ParametriConcessione = Risposte["ParametriConcessione"];
export type ValeSe = Risposte["ValeSe"];
export type Concessione = Risposte["Concessione"];
export interface RigaConcessione {
  id?: number | null; oggetto_id: number; vincolata: boolean; parametri?: ParametriConcessione | null; limite_consegne?: number;
  vale_se?: ValeSe;
  /** D703: la condizione sul grado di chi riceve */
  se_abilita_id?: number; se_grado_da?: number; se_grado_sotto?: number;
}
export type StatisticaFonte = Risposte["StatisticaFonte"];
/** Una riga come la manda l'editor: la statistica per id, il valore (mai 0), vincolata o no (predefinito no, D80). */
export interface RigaStatistica { statistica_id: number; valore: number; vincolata: boolean; vale_se?: ValeSe }
export type StatisticaScelta = Risposte["StatisticaScelta"];

/** Un bonus scritto nell'editor di una fonte: nasce la passiva (con quel nome, o uno proposto) e la concessione. */
export interface BonusCorpo {
  nome?: string; vincolata: boolean; modificatori: RigaMod[]; vale_se?: ValeSe;
  /** D549: la passiva resiste a questi tipi di danno; la percentuale va sulla concessione */
  resistenza?: { tipi_danno: string[]; valore: number };
}

export type TitoloDef = Risposte["TitoloDef"];
export type Concedibili = Risposte["Concedibili"];
export type SezTitoli = Risposte["SezTitoli"];
export interface TitoloCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; unico?: boolean; alias?: string[];
  concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
}
export type TitoloPosseduto = Risposte["TitoloPosseduto"];
export type EsitoTitolo = Risposte["EsitoTitolo"];
export type EsitoTitoloPng = Risposte["EsitoTitoloPng"];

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
  /** D522: anche a un esemplare di creatura */
  daiEsemplare: (e: number, titoloId: number) => request<Risposte["EsitoEsemplare"]>("POST", `/titoli/creatura/${e}`, { titolo_id: titoloId }),
  togliEsemplare: (e: number, titoloId: number) => request<Risposte["EsitoEsemplare"]>("DELETE", `/titoli/creatura/${e}/${titoloId}`),
  togliPng: (npcId: number, titoloId: number) => request<EsitoTitoloPng>("DELETE", `/titoli/png/${npcId}/${titoloId}`),
};
