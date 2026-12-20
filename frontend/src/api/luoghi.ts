// I luoghi che un PG o un PNG conosce (/api/luoghi, D595): ciò che ne vede, ne ha visto o gli hanno raccontato. Che cosa
// sa lo decide il server (app/mappa.py).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Chi } from "./ricordi";

export type LuogoNoto = Risposte["LuogoNoto"];
export type LuogoVoce = Risposte["LuogoVoce"];

export const luoghiApi = {
  di: (chi: Chi) => request<LuogoNoto[]>("GET", `/luoghi?tipo=${chi.tipo}&id=${chi.id}`),
  /** Il Master dice chi ci è passato e che cosa ne ha visto: {parte: grado}. */
  visto: (luogo: number, chi: Chi[], parti: Record<string, number>) =>
    request<void>("POST", `/luoghi/${luogo}/visto`, { chi: chi.map((c) => ({ tipo: c.tipo, id: c.id })), parti }),
};
