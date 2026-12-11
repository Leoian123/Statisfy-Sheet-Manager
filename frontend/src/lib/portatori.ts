// D522: chi può avere abilità, status, oggetti, classi, titoli… Un PG, un PNG e un esemplare sono portatori allo stesso
// modo. I tipi stanno qui, una volta sola; i nomi arrivano dal server (`vocabolari.portatori`, app/portatore.py).
import type { Risposte } from "../api/generated/tipi";
import { voc } from "./vocabolari.ts";

export type TipoPortatore = Risposte["TipoPortatore"];
export interface RifPortatore { tipo: TipoPortatore; id: number }
export interface Portatore extends RifPortatore { nome: string }
/** Come gli elenchi di chi possiede una fonte (classi, titoli, talenti, devozioni) dicono il tipo. */
export type TipoPossessore = Risposte["TipoPossessore"];

/** I tipi, nell'ordine in cui si mostrano. */
export const TIPI_PORTATORE: readonly TipoPortatore[] = ["pg", "npc", "creatura"];

/** «PNG», o il plurale per un gruppo («Esemplari»); un tipo che il server non nomina si mostra com'è. */
export function nomePortatore(tipo: string, plurale = false): string {
  const t = voc().portatori.find((x) => x.v === (tipo === "png" ? "npc" : tipo));
  return t ? (plurale ? t.plurale : t.nome) : tipo;
}

/** « (PNG)» accanto al nome di chi non è un PG; niente per un PG. */
export const segnoPossessore = (tipo?: TipoPossessore): string => (tipo && tipo !== "pg" ? ` (${nomePortatore(tipo)})` : "");
