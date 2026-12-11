// Le abilità dei personaggi (/api/abilita/portatori, /istanze, /particolarita; solo Master). L'istanza dice «questo
// personaggio conosce quella definizione del catalogo»: indica la definizione per id e non ne copia né il nome né la
// meccanica. Ciò che arriva qui è l'abilità effettiva, calcolata dal server a ogni lettura: la definizione più le
// particolarità dell'istanza. Le abilità di un PG arrivano anche con la sua scheda (`Character.abilita`).
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { AbilitaNuova } from "./abilita";

export type Aggiunta = Risposte["Aggiunta"];
export type AbilitaConcessa = Risposte["AbilitaConcessa"];
export type Particolarita = Risposte["Particolarita"];
export type Percorso = Risposte["Percorso"];
export type AbilitaConosciuta = Risposte["AbilitaConosciuta"];
export type Conosciute = Risposte["Conosciute"];
export type FlussoOltreX = Risposte["FlussoOltreX"];
export type Avanzamento = Risposte["Avanzamento"];
export type Insight = Risposte["Insight"];
export type Regola = Risposte["Regola"];
export type RegolaCambio = Risposte["RegolaCambio"];
export type UsoAbilita = Risposte["UsoAbilita"];
export type BacklashUso = Risposte["BacklashUso"];
export type StoricoUsi = Risposte["StoricoUsi"];

/** Il corpo di una specializzazione (D112): l'abilità che concede, scelta dal catalogo oppure creata lì. */
export interface Specializza { abilita_id?: number | null; nuova?: AbilitaNuova | null; contesto_dio?: string | null }

export const pgAbilitaApi = {
  /** Lo storico d'uso di un'istanza, dal più recente (solo Master). */
  usi: (istanza: number) => request<StoricoUsi>("GET", `/abilita/istanze/${istanza}/usi`),
  /** Lo stesso per il giocatore, del suo PG: gli usi come li può leggere lui (nessun fattore del backlash, nessun bersaglio). */
  usiPg: (pg: number, istanza: number) => request<Risposte["StoricoUsiGiocatore"]>("GET", `/characters/${pg}/abilita/${istanza}/usi`),
  /** Il Master toglie o rimette l'overcast di un uso dopo il lancio (D30). */
  overcast: (uso: number, overcast: boolean) => request<Risposte["AbilitaUsiModificaEsito"]>("PATCH", `/abilita/usi/${uso}`, { overcast }),
  /** Il Master dice se il backlash di un uso è avvenuto (D391): il registro, non applica né toglie lo status. */
  backlashAvvenuto: (uso: number, avvenuto: boolean) => request<Risposte["AbilitaUsiModificaEsito"]>("PATCH", `/abilita/usi/${uso}`, { backlash_avvenuto: avvenuto }),
  di: (tipo: TipoPortatore, id: number) => request<Conosciute>("GET", `/abilita/portatori/${tipo}/${id}`),
  /** Dà un'abilità del catalogo. Se nel catalogo deriva da una skill che il personaggio conosce, apre il ramo. */
  dai: (tipo: TipoPortatore, id: number, body: { abilita_id: number; grado?: number; pct?: number }) =>
    request<Conosciute>("POST", `/abilita/portatori/${tipo}/${id}`, body),
  imposta: (istanza: number, body: { grado?: number; pct?: number; cicli_chiusi?: number }) =>
    request<Conosciute>("PATCH", `/abilita/istanze/${istanza}`, body),
  /** D81: l'istanza personale di un'abilità concessa, quella su cui il Master alza il progresso. Se non c'è ancora
   *  nasce adesso allo 0%, come al primo uso. `id` nella risposta è l'istanza personale. */
  personale: (istanza: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/personale`),
  /** D89: dà un avanzamento in punti percentuali. Il server applica il cambio (prestito, blocco, rami); indicando il
   *  livello concesso avanza l'istanza personale, che nasce se manca. */
  avanza: (istanza: number, punti: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/avanza`, { punti }),
  /** Torna ai fondamentali (D62): nasce una nuova istanza della stessa abilità, al grado I. Il Master, per PG e PNG. */
  riapprendi: (istanza: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/riapprendi`),
  /** Lo stesso dalla scheda del PG: il suo giocatore (o il Master). Ritorna la scheda aggiornata. */
  riapprendiPg: (pg: number, istanza: number) =>
    request<Risposte["CharactersAbilitaRiapprendiNuovoEsito"]>("POST", `/characters/${pg}/abilita/${istanza}/riapprendi`),
  rimuovi: (istanza: number, rami = false) => request<Conosciute>("DELETE", `/abilita/istanze/${istanza}${rami ? "?rami=true" : ""}`),
  variante: (istanza: number, body: { mech: Aggiunta; contesto_dio?: string | null }) =>
    request<Conosciute>("POST", `/abilita/istanze/${istanza}/varianti`, body),
  /** D112: chiude il ciclo con una specializzazione che concede un'abilità. `abilita_id` = un'abilità del catalogo,
   *  passiva o attiva; oppure `nuova` = «crea e concedi»: l'abilità nasce nel catalogo e viene concessa, in una sola
   *  richiesta. Mai tutti e due. */
  specializza: (istanza: number, body: Specializza) =>
    request<Conosciute>("POST", `/abilita/istanze/${istanza}/specializzazioni`, body),
  /** Solo le varianti si riscrivono: l'abilità che una specializzazione concede si modifica nel catalogo. */
  modificaParticolarita: (id: number, body: { mech?: Aggiunta; contesto_dio?: string | null }) =>
    request<Conosciute>("PATCH", `/abilita/particolarita/${id}`, body),
  rimuoviParticolarita: (id: number) => request<Conosciute>("DELETE", `/abilita/particolarita/${id}`),
};

/** Gli insight (D88) e i numeri delle regole (D88, D89). */
export const insightApi = {
  /** Il Master: gli insight applicati, dal più recente. */
  elenco: () => request<Risposte["InsightEsito"]>("GET", "/insight"),
  /** Il Master cambia quanto vale: punti maturati al grado ricevuto (100 = ciò che il programma dà). */
  modifica: (id: number, punti: number) => request<Risposte["InsightModificaEsito"]>("PATCH", `/insight/${id}`, { punti }),
  annulla: (id: number) => request<Risposte["InsightModificaEsito"]>("POST", `/insight/${id}/annulla`),
  /** Al posto dell'insight il personaggio riapprende l'abilità da zero (D62): il giocatore per il suo PG, o il Master. */
  riapprendi: (pg: number, id: number) => request<Risposte["CharactersInsightRiapprendiNuovoEsito"]>("POST", `/characters/${pg}/insight/${id}/riapprendi`),
  /** D103: al posto della salita il personaggio tiene separate le due istanze: la sua torna com'era, e quella
   *  consegnata nasce al grado consegnato, 0%. Il giocatore per il suo PG, o il Master. */
  separa: (pg: number, id: number) => request<Risposte["CharactersInsightRiapprendiNuovoEsito"]>("POST", `/characters/${pg}/insight/${id}/separa`),
  regole: () => request<Risposte["RegoleEsito"]>("GET", "/regole"),
  /** D419: ritorna solo la regola cambiata; il cambio lascia la sua traccia. */
  imposta: (chiave: string, valore: number) => request<Risposte["RegoleScrittoEsito"]>("PUT", `/regole/${chiave}`, { valore }),
  /** D419: i cambi di regola, dal più recente (con `sessione`: solo quelli di quella sessione). */
  storia: (sessione?: number) =>
    request<Risposte["RegoleStoriaEsito"]>("GET", `/regole/storia${sessione != null ? `?sessione=${sessione}` : ""}`),
};
