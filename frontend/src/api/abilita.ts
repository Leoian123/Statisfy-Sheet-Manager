// Catalogo delle abilità e categorie delle skill (/api/abilita, solo Master). Ogni abilità è la definizione di base,
// una sola per tutti: chi la conosce la indica per id. Dio, sfere, categoria e skill d'origine si indicano per id;
// solo dentro la meccanica si scrivono ancora i nomi dei tipi di danno e degli status, come fa l'editor delle
// meccaniche: il server li traduce in riferimenti quando salva. Ogni risposta è il catalogo intero.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Mech } from "./mech";
import type { RigaMod } from "./modificatori";

export type TipoAbilita = Risposte["TipoAbilita"];
export type ElementoDato = Risposte["ElementoDato"];
export type Dati = Risposte["Dati"];
export type TipoDatoAbilita = Risposte["TipoDatoAbilita"];
export type AggiuntaRiga = Risposte["AggiuntaRiga"];
export type EccezioneRiga = Risposte["EccezioneRiga"];
export type AbilitaDef = Risposte["AbilitaDef"];
export type CategoriaSkill = Risposte["CategoriaSkill"];
export type CatalogoAbilita = Risposte["CatalogoAbilita"];

/** In una modifica cambiano solo i campi presenti; `null` svuota il valore. */
export interface AbilitaCorpo {
  nome?: string; descrizione?: string | null; mech?: Mech | null; dio_id?: number | null;
  potenza_a?: number | null; potenza_b?: number | null; potenza_c?: number | null; sfere?: number[]; sfera_id?: number | null;
  /** D99: i genitori in più di una skill che è un ramo (il primo è `deriva_da_id`); solo il catalogo li scrive */
  genitori_ids?: number[];
  deriva_da_id?: number | null; categoria_id?: number | null; x_ciclo?: number | null; alias?: string[];
  livello_lancio?: number | null; efficacia?: number | null;
  /** solo per una passiva: le righe di modificatore diventano esattamente queste */
  modificatori?: RigaMod[];
  /** solo per una passiva (D83): i flag diventano esattamente questi */
  flags?: string[];
  /** solo per una passiva (D112): la condizione d'uso, per id; `null` la toglie (vale sempre) */
  vale_usando_id?: number | null;
  /** D697: a quale rarità vale quando un pezzo la dà a un'opera; vuota = non detto */
  rarita_id?: number | null;
  /** solo per una passiva (D698): l'abilità che dà agli oggetti che si creano */
  dona_id?: number | null;
  /** D723: quando quel dono non arriva sempre */
  dono_possibilita?: number | null; dono_volte?: number | null; dono_statistica_id?: number | null; dono_minimo?: number | null;
  /** solo per una passiva: il dato dei comportamenti (D121), gli effetti aggiunti (D120), le eccezioni (D122) */
  dati?: Dati; aggiunte?: AggiuntaRiga[]; eccezioni?: EccezioneRiga[];
}
/** Un'abilità da creare: il corpo di `POST /abilita`. È anche ciò che si manda per «crea e concedi» chiudendo un
 *  ciclo (D112): nasce nel catalogo e la specializzazione la concede, in una sola richiesta. */
export type AbilitaNuova = AbilitaCorpo & { tipo: TipoAbilita; nome: string };
export interface CategoriaSkillCorpo { nome?: string; descrizione?: string | null; alias?: string[]; primo_grado?: string | null }

export const abilitaApi = {
  catalogo: () => request<CatalogoAbilita>("GET", "/abilita"),
  /** `abbozzo` (D6): nata da un nome scritto al volo, resta da completare finché il Master non la modifica. */
  crea: (body: AbilitaCorpo & { tipo: TipoAbilita; nome: string; abbozzo?: boolean }) => request<CatalogoAbilita>("POST", "/abilita", body),
  modifica: (id: number, body: AbilitaCorpo) => request<CatalogoAbilita>("PATCH", `/abilita/${id}`, body),
  archivia: (id: number, archiviata: boolean) => request<CatalogoAbilita>("POST", `/abilita/${id}/${archiviata ? "archivia" : "ripristina"}`),
  creaCategoria: (body: CategoriaSkillCorpo & { nome: string }) => request<CatalogoAbilita>("POST", "/abilita/categorie", body),
  modificaCategoria: (id: number, body: CategoriaSkillCorpo) => request<CatalogoAbilita>("PATCH", `/abilita/categorie/${id}`, body),
  archiviaCategoria: (id: number, archiviata: boolean) =>
    request<CatalogoAbilita>("POST", `/abilita/categorie/${id}/${archiviata ? "archivia" : "ripristina"}`),
};
