/* Il gesto unico (D224): `/api/gesto`. Chi usa quale abilità su quali bersagli, stimato o applicato. */
import { request } from "./client";
import type { CombatAbility, ParadigmCheck } from "./scontri";
import type { Definizione } from "./improvvisati";
import type { Character } from "./types";
import type { BersaglioGesto, Entita } from "../lib/gesto";

/** `tiri_a_mano`: se chi chiede può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del tavolo» è sì). */
export interface ListaEntita { chi: Entita[]; bersagli: Entita[]; rarita: string[]; taglie: string[]; tiri_a_mano: boolean }

/** Un'abilità che l'entità può usare, con la ricarica che resta (`ricarica` in turni, `ricarica_secondi` in tempo di
 *  gioco) e gli usi (D96). `id` = la chiave con cui si chiede il gesto. */
export interface AbilitaGesto extends CombatAbility {
  ricarica: number; ricarica_secondi?: number; usi_fatti?: number;
  /** Quanti bersagli scelti raggiunge: 1 per un'abilità a bersaglio singolo, null senza limite, 0 se solo su di sé. */
  max_bersagli?: number | null;
}

export interface StimaBersaglio {
  cid: string; nome: string; stima: Record<string, [number, number]>;
  tipo_valore?: "danno" | "cura" | "scudo"; min?: number; max?: number; medio?: number; lanci?: number | null; per_costo?: number | null;
}
export interface Richiesta { key: string; tipo: "d100" | "valore"; label: string; min: number; max: number; soglia: number | null }
export interface Stima {
  abilita: { id: string; nome: string; tipo: string; testo: boolean };
  costo: string; costo_valore: number; colpire: number | null; critico: number | null; nota?: string;
  tipo_valore?: "danno" | "cura" | "scudo"; min?: number; max?: number; medio?: number; lanci?: number | null; per_costo?: number | null;
  passi: string[]; eventi: string[]; richieste: Richiesta[]; paradigma: ParadigmCheck | null; bersagli: StimaBersaglio[];
  /** D422: perché oggi non potrebbe usarla (costo, ricarica): la stima vale come se potesse. */
  avviso?: string;
  /** D422: il backlash che rischia un incantesimo, senza tiro. */
  backlash?: { probabilita: number; gravita: number; fascia_nome?: string | null; testo_effetto: string };
}
/** Una riga del Simulatore: la stima di un'abilità; `nota` = perché non ha numeri. */
export interface RigaSimulatore {
  id: string; abilita: string; tipo: string; testo: boolean; costo?: string; costo_valore?: number; nota?: string;
  tipo_valore?: "danno" | "cura" | "scudo"; min?: number; max?: number; medio?: number; colpire?: number | null; critico?: number | null;
  lanci?: number | null; per_costo?: number | null; passi?: string[]; bersagli?: StimaBersaglio[];
}
export interface Applicato {
  esito: string; eventi: string[]; passi: string[]; tiri: Record<string, number>; consumata: boolean; note: string[];
  uso: { id: number; overcast: boolean } | null; bersagli: { cid: string; tipo: string; id?: number; nome: string }[];
  character?: Character;
}
export interface Ipotesi { grado?: number; bonus_danni?: number; risorse_piene?: boolean }

export interface CorpoGesto {
  chi: BersaglioGesto; abilita?: string; nodi?: number[]; bersagli: BersaglioGesto[]; tiri?: Record<string, number>;
  ipotesi?: Ipotesi;
  /** D401: un incantesimo dato al momento, al posto di `abilita` (la stima è di tutti, applicarlo è del Master). */
  improvvisato?: Definizione;
}

/** L'esito di una rettifica del Master (D225): il valore di prima e di adesso; con un PG, la sua scheda. */
export interface Rettificato { risorsa: { id: number; codice: string; nome: string }; prima: number; dopo: number; character?: Character }

export const gestoApi = {
  rettifica: (b: { portatore: { tipo: string; id: number }; risorsa_id: number; valore: number }) =>
    request<Rettificato>("POST", "/rettifiche", b),
  /** `come` (D354): l'id del PG con cui guarda il giocatore; le voci arrivano come le vede lui. */
  entita: (come?: number | null) => request<ListaEntita>("GET", `/gesto/entita${come != null ? `?come=${come}` : ""}`),
  abilita: (tipo: string, id: number) =>
    request<{ abilita: AbilitaGesto[] }>("GET", `/gesto/abilita?tipo=${encodeURIComponent(tipo)}&id=${encodeURIComponent(id)}`),
  stima: (b: CorpoGesto) => request<Stima>("POST", "/gesto", { ...b, modo: "stima" }),
  simula: (b: Omit<CorpoGesto, "abilita">) =>
    request<{ chi: { nome: string }; risultati: RigaSimulatore[] }>("POST", "/gesto", { ...b, modo: "stima" }),
  applica: (b: CorpoGesto) => request<Applicato>("POST", "/gesto", { ...b, modo: "applica" }),
};
