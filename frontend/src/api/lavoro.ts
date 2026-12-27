// Il lavoro dell'artigiano (D643–D670): pezzi, progetti e compatibilità del catalogo (solo Master), e i lavori al banco.
import type { ContenutoLavoro, CorpoPezzo, CorpoProgetto, CorpoConcludi } from "../lib/lavoro";
import type { RifPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Ticket } from "./tickets";

export type SezPezzi = Risposte["SezPezzi"];
export type PezzoDef = Risposte["PezzoDef"];
export type ProgettoDef = Risposte["ProgettoDef"];
export type CompatibilitaAbilita = Risposte["CompatibilitaAbilita"];
export type SezLavori = Risposte["SezLavori"];
export type LavoroIntero = Risposte["LavoroIntero"];
export type PezzoAlBanco = Risposte["PezzoAlBanco"];
export type SaFare = Risposte["SaFare"];
export type SezVersioni = Risposte["SezVersioni"];
export type Versione = { migliora: string; peggiora: string };
export type LavoroEsito = Risposte["LavoroEsito"];
export type ScelteProposta = Risposte["ScelteProposta"];
export type StimaLavoro = Risposte["StimaLavoro"];
export type ContestoLavoro = Risposte["ContestoLavoro"];
export type CopiaScelta = { istanza_id: number; quantita: number };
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
  apri: (b: { portatore: RifPortatore; progetto_id: number; istanza_id?: number | null; possedimento_id?: number | null; bottone?: boolean; versione?: Versione | null; copie?: CopiaScelta[] }) => request<LavoroEsito>("POST", "/lavori", b),
  saFare: (chi: RifPortatore, luogo?: number | null) => request<SaFare>("GET", `/lavori/conoscenza?tipo=${chi.tipo}&id=${chi.id}${luogo != null ? `&luogo=${luogo}` : ""}`),
  versioni: (chi: RifPortatore, progetto: number) => request<SezVersioni>("GET", `/lavori/versioni?tipo=${chi.tipo}&id=${chi.id}&progetto=${progetto}`),
  luogo: (id: number, possedimento_id: number | null) => request<LavoroEsito>("PUT", `/lavori/${id}/luogo`, { possedimento_id }),
  insegna: (b: { portatore: RifPortatore; progetto_id?: number; come?: string; pezzo_id?: number; materiale_id?: number }) => request<SaFare>("POST", "/lavori/conoscenza", b),
  dimentica: (id: number) => request<void>("DELETE", `/lavori/conoscenza/${id}`),
  leggi: (id: number) => request<LavoroIntero>("GET", `/lavori/${id}`),
  comincia: (id: number, pezzo: number, altro: RifPortatore | null, senza_tirare = false, copie: CopiaScelta[] = []) => post(id, `pezzi/${pezzo}/comincia`, { altro, senza_tirare, copie }),
  forza: (id: number, pezzo: number, forza: number | null) => request<LavoroEsito>("PUT", `/lavori/${id}/pezzi/${pezzo}/forza`, { forza }),
  passa: (id: number, pezzo: number, b: { stop?: number | null; modo?: string }) => post(id, `pezzi/${pezzo}/passa`, b),
  paga: (id: number, a: RifPortatore | null, importo: number, resto_mancante_accettato = false) => post(id, "paga", { a, importo, resto_mancante_accettato }),
  finisci: (id: number) => post(id, "finisci"),
  annulla: (id: number) => post(id, "annulla"),
  riprendi: (id: number) => post(id, "riprendi"),
  concludi: (id: number, b: CorpoConcludi) => post(id, "concludi", b),

  // D644, D645: l'artigiano propone, il Master approva (l'esito passa da ticketsApi.decide)
  scelteProposta: (pg: number) => request<ScelteProposta>("GET", `/richieste-lavoro/scelte?pg_id=${pg}`),
  proponi: (b: ContenutoLavoro & { motivazione: string }) => request<Ticket>("POST", "/richieste-lavoro/progetti", b),
  stima: (b: ContenutoLavoro) => request<StimaLavoro>("POST", "/richieste-lavoro/stima", b),
  chiediRicetta: (b: { pg_id: number; progetto_id: number; motivazione: string }) => request<Ticket>("POST", "/richieste-lavoro/ricette", b),
  contesto: (ticket: number) => request<ContestoLavoro>("GET", `/richieste-lavoro/${ticket}/contesto`),
};
