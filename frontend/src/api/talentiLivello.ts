/* D570: la scala dei talenti per livello (GET/PUT /api/talenti-livello, solo il Master): a quali livelli spetta un
   talento, e di quale rarità. */
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type TalentoLivello = Risposte["TalentoLivello"];

export const talentiLivelloApi = {
  leggi: () => request<Risposte["TalentiLivelloEsito"]>("GET", "/talenti-livello"),
  /** Si riscrive tutta insieme: ogni livello una volta sola (422 con il motivo). */
  imposta: (livelli: TalentoLivello[]) => request<Risposte["TalentiLivelloEsito"]>("PUT", "/talenti-livello",
    { livelli: livelli.map(({ livello, rarita_id }) => ({ livello, rarita_id })) }),
};
