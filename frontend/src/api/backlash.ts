// D449: le fasce del backlash come il Master le cambia (`/api/backlash/fasce`, app/backlash.py `fasce`).
import { request } from "./client";

/** Ciò che fa una fascia quando il backlash avviene (D395): `lancio` 1 va a segno, fra 0 e 1 ridotto, 0 fallisce;
 *  `danno` = quante volte la gravità toglie vita a chi lancia; `a_terra` = chi lancia va a terra. */
export interface EffettoFascia { lancio: number; danno: number; a_terra: boolean }
export interface FasciaBacklash {
  chiave: string; status_id: number | null; status: string | null;
  /** la gravità più alta della fascia; null per l'ultima (catastrofico) */
  soglia: number | null; soglia_regola: string | null;
  effetto: EffettoFascia;
  /** il flag ha un valore scritto (altrimenti vale il neutro: va a segno, nessun danno) */
  scritto: boolean;
}
export interface FasciaIn { chiave: string; soglia?: number; effetto?: Partial<EffettoFascia> }

export const backlashApi = {
  fasce: () => request<{ fasce: FasciaBacklash[] }>("GET", "/backlash/fasce"),
  imposta: (fasce: FasciaIn[]) => request<{ fasce: FasciaBacklash[] }>("PUT", "/backlash/fasce", { fasce }),
};
