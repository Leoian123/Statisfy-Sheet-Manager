// Catalogo delle abilità e categorie delle skill (/api/abilita, solo Master). Ogni abilità è la definizione di base,
// una sola per tutti: chi la conosce la indica per id. Dio, sfere, categoria e skill d'origine si indicano per id;
// solo dentro la meccanica si scrivono ancora i nomi dei tipi di danno e degli status, come fa l'editor delle
// meccaniche: il server li traduce in riferimenti quando salva. Ogni risposta è il catalogo intero.
import { request } from "./client";
import type { Mech } from "./mech";
import type { Modificatore, RigaMod } from "./modificatori";

export type TipoAbilita = "incantesimo" | "miracolo" | "skill" | "passiva" | "attiva";

/** D121: un elemento del dato di un comportamento. Un tipo di danno per riferimento (`"*"` = ogni tipo di danno, solo
 *  per la resistenza), oppure una statistica del catalogo per id, oppure un valore derivato per chiave. `nome` arriva
 *  dal server, per mostrarlo. */
export interface ElementoDato {
  tipo_danno?: string; statistica_id?: number; derivata?: string; status_id?: number; abilita_id?: number;
  /** D372: percepire e celare, un campo della visione ("" = tutto) con il suo grado (0 nulla … 4 intero). */
  campo?: string; grado?: number; nome?: string;
}
/** {comportamento: [elemento, …]}: almeno un elemento per ogni comportamento che chiede un dato. */
export type Dati = Record<string, ElementoDato[]>;
/** Che cosa chiede un comportamento: tipi di danno, statistiche, status (D4, D41: l'immunità) oppure abilità (D192:
 *  la portata, le abilità che raggiungono chi la possiede ovunque si trovi). */
export type TipoDato = "tipo_danno" | "statistica" | "status" | "abilita" | "visione";
/** D120: «quando applico lo status `status_id` (o un derivato), l'istanza porta anche ciò che fa `aggiunge_status_id`,
 *  con questa intensità» (vuota = quella dell'istanza). */
export interface AggiuntaRiga { status_id: number | null; aggiunge_status_id: number | null; valore: number | null }
/** D122: «gli status `status_id` (e derivati) che applico si uniscono comunque, con questa priorità». */
export interface EccezioneRiga { status_id: number | null; priorita: number }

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
  /** D99: tutte le skill da cui deriva, il primo genitore (`deriva_da_id`) per primo */
  genitori_ids?: number[];
  categoria_id: number | null; categoria: string | null;
  /** Solo incantesimi: sotto questo grado nella sfera il lancio conta come overcast. null = non stimato. */
  livello_lancio: number | null;
  /** D418: il costo in Mana e la ricarica seguono le regole della magia (vero) o sono scritti dal Master (falso) */
  costo_dalla_regola?: boolean; ricarica_dalla_regola?: boolean;
  /** D427: costo e ricarica delle regole della magia per il livello di lancio (solo incantesimi con un livello) */
  regola?: { costo: number; ricarica: number } | null;
  /** Il moltiplicatore delle formule «× efficacia»; null = vale il grado con cui l'abilità viene usata. */
  efficacia: number | null;
  /** Solo una passiva (passo 9): ciò che cambia ai numeri di chi la conosce (effetti permanenti, D113). */
  modificatori?: Modificatore[];
  /** Solo una passiva (D112): la condizione d'uso. L'abilità vale solo mentre chi la possiede agisce usando quella
   *  abilità o un suo discendente; vuota = vale sempre. Vale per tutta l'abilità: effetti e modificatori. */
  vale_usando_id?: number | null; vale_usando?: { id: number; nome: string } | null;
  /** D121: il dato dei comportamenti che lo chiedono; `senza_dato` = quelli che lo chiedono e non ce l'hanno (non
   *  agiscono). D120, D122: effetti aggiunti ed eccezioni sugli status che applica chi la possiede. */
  dati?: Dati; senza_dato?: string[]; aggiunte?: AggiuntaRiga[]; eccezioni?: EccezioneRiga[];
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
  /** D121: quale dato chiede ogni comportamento (null = solo uno status lo sa) e fra che cosa si sceglie. */
  dati_richiesti?: Record<string, TipoDato | null>;
  /** D127: i comportamenti che infliggono danno chiedono un tipo di danno solo. */
  un_solo?: string[];
  tipi_danno?: { rif: string; nome: string; origine: string; archiviata: boolean }[];
  statistiche?: { id: number; nome: string; archiviata: boolean }[];
  derivate?: { key: string; nome: string }[];
  /** D372: i campi della visione e i gradi fra cui scelgono percepire e celare. */
  campi_visione?: { v: string; nome: string }[];
  gradi_visione?: { v: number; nome: string }[];
  /** D120, D122: gli status fra cui scegliere. D132: `concede` = lo status concede qualcosa (suo o ereditato): come
   *  effetto aggiunto non lo trasmette, e l'editor lo dice con `avviso_aggiunta`. */
  status?: { id: number; nome: string; archiviata: boolean; concede?: boolean }[];
  avviso_aggiunta?: string;
  /** D121: le abilità con un comportamento senza il suo dato (non agiscono finché non lo scegli). */
  senza_dato?: { id: number; nome: string; comportamento: string }[];
}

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
  /** solo per una passiva: il dato dei comportamenti (D121), gli effetti aggiunti (D120), le eccezioni (D122) */
  dati?: Dati; aggiunte?: AggiuntaRiga[]; eccezioni?: EccezioneRiga[];
}
/** Un'abilità da creare: il corpo di `POST /abilita`. È anche ciò che si manda per «crea e concedi» chiudendo un
 *  ciclo (D112): nasce nel catalogo e la specializzazione la concede, in una sola richiesta. */
export type AbilitaNuova = AbilitaCorpo & { tipo: TipoAbilita; nome: string };
export interface CategoriaCorpo { nome?: string; descrizione?: string | null; alias?: string[] }

export const abilitaApi = {
  catalogo: () => request<Catalogo>("GET", "/abilita"),
  /** `abbozzo` (D6): nata da un nome scritto al volo, resta da completare finché il Master non la modifica. */
  crea: (body: AbilitaCorpo & { tipo: TipoAbilita; nome: string; abbozzo?: boolean }) => request<Catalogo>("POST", "/abilita", body),
  modifica: (id: number, body: AbilitaCorpo) => request<Catalogo>("PATCH", `/abilita/${id}`, body),
  archivia: (id: number, archiviata: boolean) => request<Catalogo>("POST", `/abilita/${id}/${archiviata ? "archivia" : "ripristina"}`),
  creaCategoria: (body: CategoriaCorpo & { nome: string }) => request<Catalogo>("POST", "/abilita/categorie", body),
  modificaCategoria: (id: number, body: CategoriaCorpo) => request<Catalogo>("PATCH", `/abilita/categorie/${id}`, body),
  archiviaCategoria: (id: number, archiviata: boolean) =>
    request<Catalogo>("POST", `/abilita/categorie/${id}/${archiviata ? "archivia" : "ripristina"}`),
};
