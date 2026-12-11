// D449: le fasce del backlash come il Master le cambia (`/api/backlash/fasce`, app/backlash.py `fasce`).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type EffettoFascia = Risposte["EffettoFascia"];
export type FasciaBacklash = Risposte["FasciaBacklash"];
export interface FasciaIn { chiave: string; soglia?: number; effetto?: Partial<EffettoFascia> }

export const backlashApi = {
  fasce: () => request<Risposte["BacklashFasceEsito"]>("GET", "/backlash/fasce"),
  imposta: (fasce: FasciaIn[]) => request<Risposte["BacklashFasceEsito"]>("PUT", "/backlash/fasce", { fasce }),
};
