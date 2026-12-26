// Il lavoro dell'artigiano (D643–D670): pezzi, progetti e compatibilità del catalogo (solo Master), e i lavori al banco.
import type { CorpoPezzo, CorpoProgetto, CorpoConcludi } from "../lib/lavoro";
import type { RifPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type SezPezzi = Risposte["SezPezzi"];
export type PezzoDef = Risposte["PezzoDef"];
export type ProgettoDef = Risposte["ProgettoDef"];
export type CompatibilitaAbilita = Risposte["CompatibilitaAbilita"];
export type SezLavori = Risposte["SezLavori"];
export type LavoroIntero = Risposte["LavoroIntero"];
export type PezzoAlBanco = Risposte["PezzoAlBanco"];
export type LavoroEsito = Risposte["LavoroEsito"];
export type Legame = { abilita_id: number; altra_id: number; legame: CompatibilitaAbilita["legame"] };

const post = (id: number, che: string, b?: unknown) => request<LavoroEsito>("POST", `/lavori/${id}/${che}`, b);

export const lavoroApi = {
  sezione: () => request<SezPezzi>("GET", "/catalogo/pezzi"),
  creaPezzo: (b: CorpoPezzo) => request<SezPezzi>("POST", "/catalogo/pezzi", b),
  modificaPezzo: (id: number, b: Partial<CorpoPezzo> & { archiviato?: boolean }) => request<SezPezzi>("PATCH", `/catalogo/pezzi/${id}`, b),
  creaProgetto: (b: CorpoProgetto) => request<SezPezzi>("POST", "/catalogo/progetti", b),
  modificaProgetto: (id: number, b: Partial<CorpoProgetto> & { archiviato?: boolean }) => request<SezPezzi>("PATCH", `/catalogo/progetti/${id}`, b),
  compatibilita: (righe: Legame[]) => request<SezPezzi>("PUT", "/catalogo/compatibilita", { righe }),

  lavori: (chi?: RifPortatore) => request<SezLavori>("GET", `/lavori${chi ? `?tipo=${chi.tipo}&id=${chi.id}` : ""}`),
  apri: (b: { portatore: RifPortatore; progetto_id: number; istanza_id?: number | null }) => request<LavoroEsito>("POST", "/lavori", b),
  leggi: (id: number) => request<LavoroIntero>("GET", `/lavori/${id}`),
  comincia: (id: number, pezzo: number, altro: RifPortatore | null) => post(id, `pezzi/${pezzo}/comincia`, { altro }),
  passa: (id: number, pezzo: number, b: { stop?: number | null; modo?: string }) => post(id, `pezzi/${pezzo}/passa`, b),
  finisci: (id: number) => post(id, "finisci"),
  annulla: (id: number) => post(id, "annulla"),
  riprendi: (id: number) => post(id, "riprendi"),
  concludi: (id: number, b: CorpoConcludi) => post(id, "concludi", b),
};
