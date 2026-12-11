// Le concessioni di ogni fonte per tipo e id (D515, blocco 2; `/api/fonti`), solo Master: un'organizzazione, un rango,
// un possedimento, un tipo di possedimento, un contesto, una dotazione. E il ramo d'abilità proposto per una fonte («Proponi un
// ramo»): l'abbozzo, poi una richiesta di decisione che il Master accetta da Richieste (D13, D20).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { BonusCorpo, RigaConcessione } from "./titoli";

const enc = encodeURIComponent;
const F = "/fonti";

export type TipoFonte = Risposte["TipoFonte"];
export type FonteRif = Risposte["FonteDelRamo"];
export type ConcessioniFonte = Risposte["ConcessioniFonte"];
export type ContenutoRamo = Risposte["BozzaRamo"];
export type RichiestaRamo = Risposte["RichiestaRamo"];
export type VocabolarioRami = Risposte["VocabolarioRami"];

export const fontiApi = {
  leggi: (f: FonteRif) => request<ConcessioniFonte>("GET", `${F}/${enc(f.tipo)}/${enc(f.id)}/concessioni`),
  scrivi: (f: FonteRif, b: { concessioni?: RigaConcessione[]; bonus?: BonusCorpo[] }) =>
    request<ConcessioniFonte>("PUT", `${F}/${enc(f.tipo)}/${enc(f.id)}/concessioni`, b),
  bozzaRamo: (fonte: FonteRif, deriva_da_id: number) => request<ContenutoRamo>("POST", `${F}/rami/bozza`, { fonte, deriva_da_id }),
  vocabolarioRami: () => request<VocabolarioRami>("GET", `${F}/rami/vocabolario`),
  proponiRami: (rami: ContenutoRamo[], prova = false) =>
    request<Risposte["FontiRamiNuovoEsito"]>("POST", `${F}/rami`, { rami, prova }),
};
