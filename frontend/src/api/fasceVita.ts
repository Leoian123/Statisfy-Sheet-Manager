/* D506: le fasce della vita a parole (GET/PUT /api/fasce-vita, solo il Master). Chi non vede i numeri della vita di
   qualcuno vede la parola della fascia e una barra a occhio; le fasce sono dati del Master. */
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type FasciaVita = Risposte["FasciaVita"];

export const fasceVitaApi = {
  leggi: () => request<Risposte["FasceVitaEsito"]>("GET", "/fasce-vita"),
  /** Si riscrivono tutte insieme: soglie diverse, fra 0 e 100, con lo 0 e il 100 (422 con il motivo). */
  imposta: (fasce: FasciaVita[]) =>
    request<Risposte["FasceVitaEsito"]>("PUT", "/fasce-vita", { fasce: fasce.map(({ nome, soglia }) => ({ nome, soglia })) }),
};
