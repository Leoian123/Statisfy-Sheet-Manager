/* D506: le fasce della vita a parole (GET/PUT /api/fasce-vita, solo il Master). Chi non vede i numeri della vita di
   qualcuno vede la parola della fascia e una barra a occhio; le fasce sono dati del Master. */
import { request } from "./client";

/** Una fascia vale sopra la sua soglia (in % della vita massima); quella a 100 a vita piena; a 0 HP si è «A terra». */
export interface FasciaVita { id?: number; nome: string; soglia: number }

export const fasceVitaApi = {
  leggi: () => request<{ fasce: FasciaVita[] }>("GET", "/fasce-vita"),
  /** Si riscrivono tutte insieme: soglie diverse, fra 0 e 100, con lo 0 e il 100 (422 con il motivo). */
  imposta: (fasce: FasciaVita[]) =>
    request<{ fasce: FasciaVita[] }>("PUT", "/fasce-vita", { fasce: fasce.map(({ nome, soglia }) => ({ nome, soglia })) }),
};
