// La sezione Economia (D609, D610, D620–D623; `/api/economia`): il registro degli scambi, l'annullamento, la ricchezza
// e la merce. Comporre uno scambio e vederne l'anteprima passa dalle offerte al prezzo (`./offerte`).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Parte } from "./offerte";

const enc = encodeURIComponent;
const E = "/economia";

export type Registro = Risposte["Registro"];
export type ScambioRegistro = Risposte["ScambioRegistro"];
export type MovimentoRegistro = Risposte["MovimentoRegistro"];
export type ScambioContrario = Risposte["ScambioContrario"];
export type Merce = Risposte["Merce"];
export type MerceVoce = Risposte["MerceVoce"];
export type Ricchezza = Risposte["Ricchezza"];
export type LuogoScambio = Risposte["LuogoScambio"];

const parte = (p: Parte) => `tipo=${enc(p.tipo)}&id=${enc(p.id)}`;

export const economiaApi = {
  registro: (pgId?: number | null) => request<Registro>("GET", pgId != null ? `${E}/registro?pg_id=${enc(pgId)}` : `${E}/registro`),
  annulla: (id: number) => request<Risposte["AnnullamentoEsito"]>("POST", `${E}/scambi/${enc(id)}/annulla`),
  /** ciò che una parte può dare; `pgId` = il PG con cui guarda il giocatore (D622: la borsa di un PNG che conosce) */
  merce: (p: Parte, pgId?: number | null) => request<Merce>("GET", `${E}/merce?${parte(p)}${pgId != null ? `&pg_id=${enc(pgId)}` : ""}`),
  ricchezza: (p: Parte) => request<Ricchezza>("GET", `${E}/ricchezza?${parte(p)}`),
  luoghi: () => request<LuogoScambio[]>("GET", `${E}/luoghi`),
};
