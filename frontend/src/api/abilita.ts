// Catalogo delle abilità e categorie delle skill (/api/abilita, solo Master). Ogni abilità è la definizione di base,
// una sola per tutti: chi la conosce la indica per id. Dio, sfere, categoria e skill d'origine si indicano per id;
// solo dentro la meccanica si scrivono ancora i nomi dei tipi di danno e degli status, come fa l'editor delle
// meccaniche: il server li traduce in riferimenti quando salva. Ogni risposta è il catalogo intero.
import { request } from "./client";
import type { Mech } from "./mech";
import type { Modificatore, RigaMod } from "./modificatori";

export type TipoAbilita = "incantesimo" | "miracolo" | "skill" | "passiva" | "attiva";

export interface AbilitaDef {
  id: number; nome: string; tipo: TipoAbilita; descrizione: string; stato: string; archiviata: boolean;
  /** Grado X; null = il valore predefinito (`Catalogo.x_predefinito`). */
  x_ciclo: number | null; alias: string[];
  /** Solo una passiva (D83): i flag di comportamento. Chi la possiede è ciò che il flag dice (es. `incantatore`). */
  flags: string[];
  dio_id: number | null; dio: string | null; potenza_a: number | null; potenza_b: number | null;
  /** D67: quanto il grado moltiplica la potenza, `(1 + c × (grado − 1)) × (a + b × Fede)`. null = 1; 0 = il grado non conta. */
  potenza_c: number | null;
  /** Com'è salvata: tipi di danno e status sono riferimenti (`fisico`, `voce:12`). */
  mech: Mech | null;
  /** La stessa con i nomi: è quella che si mostra e che l'editor delle meccaniche modifica. */
  mech_nomi: Mech | null;
  mech_testo: string; mech_versione: number;
  sfere: { id: number; codice: string | null; grado_richiesto: number | null }[];
  /** Tipi di danno derivati: dalle sfere di un incantesimo, dal dominio del dio di un miracolo. */
  tipi_danno: string[];
  sfera_id: number | null; sfera: string | null; sfera_radice_id: number | null;
  deriva_da_id: number | null; deriva_da: string | null; rami: number;
  categoria_id: number | null; categoria: string | null;
  /** Solo incantesimi: sotto questo grado nella sfera il lancio conta come overcast. null = non stimato. */
  livello_lancio: number | null;
  /** Il moltiplicatore delle formule «× efficacia»; null = vale il grado con cui l'abilità viene usata. */
  efficacia: number | null;
  /** Solo una passiva (passo 9): ciò che cambia ai numeri di chi la conosce (effetti permanenti, D113). */
  modificatori?: Modificatore[];
  /** Solo una passiva (D112): la condizione d'uso. L'abilità vale solo mentre chi la possiede agisce usando quella
   *  abilità o un suo discendente; vuota = vale sempre. Vale per tutta l'abilità: effetti e modificatori. */
  vale_usando_id?: number | null; vale_usando?: { id: number; nome: string } | null;
}
export interface CategoriaSkill { id: number; nome: string; descrizione: string; alias: string[]; archiviata: boolean; skill: number }
export interface Catalogo {
  /** L'abilità o la categoria appena creata o modificata. */
  id?: number;
  abilita: AbilitaDef[];
  categorie: CategoriaSkill[];
  tipi: { key: TipoAbilita; nome: string }[];
  sfere: { id: number; codice: string; nome: string; archiviata: boolean }[];
  dei: { id: number; nome: string; dominio: string; archiviata: boolean }[];
  x_predefinito: number;
  /** D83: i flag di comportamento che una passiva può portare. */
  flag?: { v: string; nome: string }[];
  /** D67: ciò che l'editor propone per `c`, e per quali gradi e Fedi il server mostra l'anteprima della potenza. */
  potenza_c_predefinita?: number; anteprima_potenza?: { gradi: number[]; fedi: number[] };
}

/** In una modifica cambiano solo i campi presenti; `null` svuota il valore. */
export interface AbilitaCorpo {
  nome?: string; descrizione?: string | null; mech?: Mech | null; dio_id?: number | null;
  potenza_a?: number | null; potenza_b?: number | null; potenza_c?: number | null; sfere?: number[]; sfera_id?: number | null;
  deriva_da_id?: number | null; categoria_id?: number | null; x_ciclo?: number | null; alias?: string[];
  livello_lancio?: number | null; efficacia?: number | null;
  /** solo per una passiva: le righe di modificatore diventano esattamente queste */
  modificatori?: RigaMod[];
  /** solo per una passiva (D83): i flag diventano esattamente questi */
  flags?: string[];
  /** solo per una passiva (D112): la condizione d'uso, per id; `null` la toglie (vale sempre) */
  vale_usando_id?: number | null;
}
/** Un'abilità da creare: il corpo di `POST /abilita`. È anche ciò che si manda per «crea e concedi» chiudendo un
 *  ciclo (D112): nasce nel catalogo e la specializzazione la concede, in una sola richiesta. */
export type AbilitaNuova = AbilitaCorpo & { tipo: TipoAbilita; nome: string };
export interface CategoriaCorpo { nome?: string; descrizione?: string | null; alias?: string[] }

export const abilitaApi = {
  catalogo: () => request<Catalogo>("GET", "/abilita"),
  crea: (body: AbilitaCorpo & { tipo: TipoAbilita; nome: string }) => request<Catalogo>("POST", "/abilita", body),
  modifica: (id: number, body: AbilitaCorpo) => request<Catalogo>("PATCH", `/abilita/${id}`, body),
  archivia: (id: number, archiviata: boolean) => request<Catalogo>("POST", `/abilita/${id}/${archiviata ? "archivia" : "ripristina"}`),
  creaCategoria: (body: CategoriaCorpo & { nome: string }) => request<Catalogo>("POST", "/abilita/categorie", body),
  modificaCategoria: (id: number, body: CategoriaCorpo) => request<Catalogo>("PATCH", `/abilita/categorie/${id}`, body),
  archiviaCategoria: (id: number, archiviata: boolean) =>
    request<Catalogo>("POST", `/abilita/categorie/${id}/${archiviata ? "archivia" : "ripristina"}`),
};
