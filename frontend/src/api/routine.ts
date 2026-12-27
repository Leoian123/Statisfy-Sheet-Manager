// Le routine di un PG (D381, D390, `/api/routine`): il modello, l'approvazione, quando si fa, l'agenda.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { CorpoQuando, CorpoRoutine } from "../lib/routine";

export type Routine = Risposte["Routine"];
export type AgendaRoutine = Risposte["AgendaRoutine"];
export type BloccoRoutine = Risposte["BloccoRoutine"];
export type ContestoRoutine = Risposte["RoutineContestiEsito"]["contesti"][number];

export type ConChi = Risposte["RoutineConChiEsito"];
export type RaccoltaPossibile = Risposte["RaccoltaPossibile"];
export type InvitoRoutine = Risposte["InvitoRoutine"];

export const routineApi = {
  elenco: (pgId: number) => request<Routine[]>("GET", `/routine?pg_id=${pgId}`),
  /** Le abilità che un passo può usare: senza un nemico, anche senza meccanica (D693). */
  abilita: (pgId: number) => request<Risposte["RoutineAbilitaEsito"]>("GET", `/routine/abilita?pg_id=${pgId}`),
  /** D711: i pet e i compagni che può portare a caccia. */
  conChi: (pgId: number) => request<ConChi>("GET", `/routine/con?pg_id=${pgId}`),
  /** D716: le ricette con cui può raccogliere, e dove. */
  raccolte: (pgId: number) => request<RaccoltaPossibile[]>("GET", `/routine/raccolte?pg_id=${pgId}`),
  /** D711: le routine di altri in cui è un compagno. */
  inviti: (pgId: number) => request<InvitoRoutine[]>("GET", `/routine/inviti?pg_id=${pgId}`),
  rispondi: (id: number, pgId: number, accetta: boolean, abilitaId: number | null) =>
    request<InvitoRoutine[]>("POST", `/routine/${id}/invito`, { pg_id: pgId, accetta, abilita_id: abilitaId }),
  contesti: () => request<Risposte["RoutineContestiEsito"]>("GET", "/routine/contesti"),
  /** I prossimi sette giorni dal presente del PG. */
  agenda: (pgId: number) => request<AgendaRoutine>("GET", `/routine/agenda?pg_id=${pgId}`),
  crea: (pgId: number, b: CorpoRoutine, motivazione: string) => request<Routine>("POST", "/routine", { pg_id: pgId, ...b, motivazione }),
  /** Solo i campi cambiati: contesto, passi e stop rimettono in approvazione (D390). */
  modifica: (id: number, b: Partial<CorpoRoutine>, motivazione: string) => request<Routine>("PATCH", `/routine/${id}`, { ...b, motivazione }),
  elimina: (id: number) => request<void>("DELETE", `/routine/${id}`),
  /** 409 se il blocco si sovrappone ad altre routine e `prevale` non dice quale vale. */
  quando: (id: number, b: CorpoQuando) => request<Routine>("PUT", `/routine/${id}/quando`, b),
  nonSiFa: (id: number) => request<Routine>("DELETE", `/routine/${id}/quando`),
};
