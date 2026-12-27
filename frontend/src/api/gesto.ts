/* Il gesto unico (D224): `/api/gesto`. Chi usa quale abilità su quali bersagli, stimato o applicato. */
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Definizione } from "./improvvisati";
import type { BersaglioGesto } from "../lib/gesto";

export type ListaEntita = Risposte["ListaEntita"];
export type AbilitaGesto = Risposte["AbilitaGesto"];
export type StimaBersaglio = Risposte["StimaBersaglio"];
export type Richiesta = Risposte["Richiesta"];
export type Stima = Risposte["Stima"];
export type RigaSimulatore = Risposte["RigaSimulatore"];
export type Applicato = Risposte["Applicato"];
export interface Ipotesi { grado?: number; bonus_danni?: number; risorse_piene?: boolean }

export interface CorpoGesto {
  chi: BersaglioGesto; abilita?: string; nodi?: number[]; bersagli: BersaglioGesto[]; tiri?: Record<string, number>;
  ipotesi?: Ipotesi;
  /** D714: la copia di chi agisce su cui si usa un'abilità che agisce su un oggetto */
  oggetto?: number;
  /** D401: un incantesimo dato al momento, al posto di `abilita` (la stima è di tutti, applicarlo è del Master; il giocatore lo chiede, D544). */
  improvvisato?: Definizione;
}

export type Rettificato = Risposte["Rettificato"];

export const gestoApi = {
  rettifica: (b: { portatore: { tipo: string; id: number }; risorsa_id: number; valore: number }) =>
    request<Rettificato>("POST", "/rettifiche", b),
  /** `come` (D354): l'id del PG con cui guarda il giocatore; le voci arrivano come le vede lui. */
  entita: (come?: number | null) => request<ListaEntita>("GET", `/gesto/entita${come != null ? `?come=${come}` : ""}`),
  abilita: (tipo: string, id: number) =>
    request<Risposte["GestoAbilitaEsito"]>("GET", `/gesto/abilita?tipo=${encodeURIComponent(tipo)}&id=${encodeURIComponent(id)}`),
  stima: (b: CorpoGesto) => request<Stima>("POST", "/gesto", { ...b, modo: "stima" }),
  simula: (b: Omit<CorpoGesto, "abilita">) =>
    request<{ chi: { nome: string }; risultati: RigaSimulatore[] }>("POST", "/gesto", { ...b, modo: "stima" }),
  applica: (b: CorpoGesto) => request<Applicato>("POST", "/gesto", { ...b, modo: "applica" }),
  /** D543: il giocatore chiede al Master di lanciare l'improvvisato che ha composto (una richiesta, non un'azione). */
  chiediImp: (b: { chi: BersaglioGesto; improvvisato: Definizione; bersagli: BersaglioGesto[] }) =>
    request<Risposte["GestoRichiesta"]>("POST", "/gesto/improvvisato/chiedi", b),
};
