// Titoli (passo 9; D6, D9, D18, D21, D59), solo Master. Il catalogo dei titoli (Mondo → Catalogo → Titoli) e i
// titoli dei personaggi. Un titolo ha rarità (chiave della scala chiusa), `unico`, le righe di modificatore (i bonus,
// fonte passiva) e le concessioni: un'abilità o uno status del catalogo, per id, come tratto (finché lo si possiede) o
// come dotazione (una volta, quando lo si riceve). I numeri li calcola solo il server.
import { request } from "./client";
import type { Modificatore, RigaMod } from "./modificatori";
import type { Character } from "./types";
import type { RaritaDef } from "./catalogo";

export type ModoConcessione = "tratto" | "dotazione";
/** `grado` per un'abilità; `stack`, `valore` e (solo dotazione) `durata_s` per uno status. */
export interface ParametriConcessione { grado?: number; stack?: number; valore?: number; durata_s?: number }
/** Una concessione con i nomi letti dal catalogo. `testo` = la riga da leggere. */
export interface Concessione {
  id: number; fonte_id: number; oggetto_id: number; oggetto: string | null;
  oggetto_tipo: "abilita" | "status" | null; oggetto_sottotipo: string | null; archiviato: boolean;
  modo: ModoConcessione; parametri: ParametriConcessione | null; testo: string;
}
export interface RigaConcessione { id?: number | null; oggetto_id: number; modo: ModoConcessione; parametri?: ParametriConcessione | null }

export interface TitoloDef {
  id: number; nome: string; descrizione: string; rarita: string | null; rarita_nome: string; unico: boolean;
  alias: string[]; stato: string; archiviata: boolean;
  modificatori: Modificatore[]; concessioni: Concessione[]; possessori: { id: number; nome: string }[];
}
export interface Concedibili {
  modi: { v: ModoConcessione; nome: string }[];
  abilita: { id: number; nome: string; tipo: string; x: number; archiviata: boolean }[];
  status: { id: number; nome: string; archiviata: boolean }[];
}
export interface SezTitoli {
  id?: number;
  /** ciò che una modifica ha fatto a chi possiede il titolo (un'abilità di tratto che non si è potuta dare) */
  note?: string[];
  titoli: TitoloDef[]; rarita: RaritaDef[]; concedibili: Concedibili;
}
export interface TitoloCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; unico?: boolean; alias?: string[];
  modificatori?: RigaMod[]; concessioni?: RigaConcessione[];
}
/** Un titolo che il personaggio possiede, come lo mostra la scheda (`Character.titoli`). */
export interface TitoloPosseduto {
  id: number; titolo_id: number; nome: string; descrizione: string; rarita: string | null; rarita_nome: string;
  unico: boolean; archiviato: boolean; acquisito_at: string; modificatori: Modificatore[]; concessioni: Concessione[];
}
export interface EsitoTitolo { character: Character; note: string[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");
export const titoliApi = {
  catalogo: () => request<SezTitoli>("GET", "/titoli"),
  crea: (b: TitoloCorpo & { nome: string }) => request<SezTitoli>("POST", "/titoli", b),
  modifica: (id: number, b: TitoloCorpo) => request<SezTitoli>("PATCH", `/titoli/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezTitoli>("POST", `/titoli/${id}/${stato(a)}`),
  dai: (charId: number, titoloId: number) => request<EsitoTitolo>("POST", `/titoli/pg/${charId}`, { titolo_id: titoloId }),
  togli: (charId: number, titoloId: number) => request<EsitoTitolo>("DELETE", `/titoli/pg/${charId}/${titoloId}`),
};
