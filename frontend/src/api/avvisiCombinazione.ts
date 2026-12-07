// Gli avvisi per le combinazioni poco adatte (D490, `/api/avvisi-combinazione`): il Master li scrive (elenca, crea,
// modifica, toglie: lo stesso contratto del modello linguistico che verrà), la creazione guidata legge quelli che
// valgono per la classe e il regno scelti. Le regole le applica solo il server (app/avvisi_combinazione.py).
import { request } from "./client";
import type { AccessoRegno, AvvisoCombinazione } from "../lib/regniPartenza";

const P = "/avvisi-combinazione";

export interface AvvisoMaster extends AvvisoCombinazione {
  classe: { id: number; nome: string; archiviato: boolean } | null;
  regno: { id: number; nome: string; archiviato: boolean } | null;
}
export interface AvvisiMaster {
  avvisi: AvvisoMaster[];
  classi: { id: number; nome: string; scelta_creazione: boolean }[];
  regni: { id: number; nome: string; accesso: AccessoRegno }[];
}
export interface AvvisoCorpo { classe_id?: number | null; regno_id?: number | null; testo?: string }

export const avvisiApi = {
  /** Gli avvisi che valgono per le scelte fatte creando un PG (una voce non scelta: non indicarla). */
  perCreazione: (classe_id: number | null, regno_id: number | null) => {
    const q = new URLSearchParams();
    if (classe_id != null) q.set("classe_id", String(classe_id));
    if (regno_id != null) q.set("regno_id", String(regno_id));
    const s = q.toString();
    return request<AvvisoCombinazione[]>("GET", `${P}/creazione${s ? `?${s}` : ""}`);
  },
  elenco: () => request<AvvisiMaster>("GET", P),
  crea: (b: AvvisoCorpo & { testo: string }) => request<AvvisoMaster>("POST", P, b),
  modifica: (id: number, b: AvvisoCorpo) => request<AvvisoMaster>("PATCH", `${P}/${id}`, b),
  togli: (id: number) => request<void>("DELETE", `${P}/${id}`),
};
