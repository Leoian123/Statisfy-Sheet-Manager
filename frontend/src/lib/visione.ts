// I campi e i gradi di un dato della visione, come il Master li sceglie e li legge (D354, D595, D596). Le parole arrivano
// dal server (`vocabolari.visione`).
import type { TipoDatoVisione } from "../api/visione";
import { voc } from "./vocabolari.ts";

/** D595: le parti di un luogo, ognuna con che cosa dice a ogni grado. */
const partiDi = (t: TipoDatoVisione) => (t === "luogo" ? voc().visione.luogo : null);
/** I campi di un dato: quelli di un portatore, le parti di un luogo; gli altri non ne hanno. */
export const campiDi = (t: TipoDatoVisione): { v: string; nome: string }[] => partiDi(t) ?? (voc().visione.portatori.includes(t) ? voc().visione.campi : []);
export const nomeCampo = (t: TipoDatoVisione, c: string): string => campiDi(t).find((x) => x.v === c)?.nome ?? c;
/** D717: «routine · esatto», ciò che uno status mostra di chi lo porta a chi glielo ha messo. */
export const testoMostra = (righe: { campo: string; grado: number }[]): string =>
  righe.map((r) => `${voc().visione.campi.find((c) => c.v === r.campo)?.nome ?? r.campo} · ${voc().visione.gradi[r.grado] ?? r.grado}`).join(", ");
/** Un campo una volta sola: il grado scelto dopo prende il posto di quello di prima. */
export const conMostra = <T extends { campo: string; grado: number }>(righe: T[], r: T): T[] =>
  righe.some((x) => x.campo === r.campo) ? righe.map((x) => (x.campo === r.campo ? r : x)) : [...righe, r];
/** I gradi fra cui il Master sceglie, con le parole di quel dato e di quella parte. Di ciò che si sa o no (D373) in mezzo
 *  c'è il sapere che esiste (D596); di una routine (`esiti`) in cima c'è com'è andata ogni volta (D695). */
export const gradiDi = (t: TipoDatoVisione, campo: string, esiti = false): { g: number; nome: string }[] =>
  voc().visione.narrativo.includes(t) ? [{ g: 0, nome: "Non lo sa" }, { g: 1, nome: "Sa che c'è, non che cosa" }, { g: 3, nome: "Lo sa" },
    ...(esiti ? [{ g: 4, nome: "Sa anche com'è andata" }] : [])]
    : (partiDi(t)?.find((p) => p.v === campo)?.gradi ?? voc().visione.gradi).map((nome, g) => ({ g, nome }));
