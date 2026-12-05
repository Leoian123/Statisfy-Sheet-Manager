// Richieste di decisione sulle abilità (/api/richieste-abilita; passo 7d): evoluzione, variante, specializzazione,
// miracolo. Qui si propone e si legge il contesto; l'esito passa da `ticketsApi.decide` (POST /tickets/{id}/decisione).
// Tutto si indica per id: l'istanza del personaggio, l'abilità del catalogo, il dio, il PG. Dentro una meccanica si
// mandano i nomi come li scrive l'editor: il server li trasforma in riferimenti prima di salvare.
import { request } from "./client";
import type { AbilitaNuova } from "./abilita";
import type { Mech } from "./mech";
import type { Aggiunta } from "./pgAbilita";
import type { Ticket } from "./tickets";

export type TipoRichiestaAbilita = "evoluzione" | "variante" | "specializzazione" | "miracolo" | "incantesimo";
export const TIPI_RICHIESTA_ABILITA: TipoRichiestaAbilita[] = ["evoluzione", "variante", "specializzazione", "miracolo", "incantesimo"];

export interface Ramo { id: number; nome: string; descrizione: string }
/** Che cosa chi chiede può proporre per un'abilità di un personaggio, e perché no. */
export interface OpzioniRichieste {
  istanza_id: number; nome: string; tipo: string;
  evoluzione: { puo: boolean; motivo: string; in_attesa: number | null; rami: Ramo[] };
  variante: { puo: boolean; motivo: string };
  /** D448: il giocatore propone a parole la sua specializzazione; `proposta` = ciò che ha già scritto nella richiesta */
  specializzazione: { puo: boolean; motivo: string; in_attesa: number | null; proposta?: string };
}

export interface NuovaSkill { nome: string; descrizione?: string; categoria_id?: number | null; mech?: Mech | null; x_ciclo?: number | null }
export interface ContenutoEvoluzione { istanza_id: number; abilita_id?: number | null; nuova?: NuovaSkill | null }
/** D113: la variante è una fonte e concede un'abilità del catalogo. Una sola fra `abilita_id` (un'abilità del
 *  catalogo), `nuova` (da creare) e `mech` (ciò che aggiunge alla base: nasce l'abilità passiva `nome`, che vale usando
 *  l'abilità della variante). */
export interface ContenutoVariante {
  istanza_id: number; mech?: Aggiunta | null; nome?: string | null; abilita_id?: number | null; nuova?: AbilitaNuova | null;
  contesto_dio?: string | null;
}
/** D112: la specializzazione concede un'abilità. `abilita_id` = un'abilità passiva o attiva del catalogo; oppure
 *  `nuova` = i dati dell'abilità da creare (come `POST /abilita`). Tutti e due vuoti = ancora da definire (la
 *  richiesta nata da sola quando l'abilità arriva al grado X). */
export interface ContenutoSpecializzazione {
  istanza_id: number; abilita_id?: number | null; nuova?: AbilitaNuova | null; contesto_dio?: string | null;
  /** D448: la specializzazione descritta a parole dal giocatore */
  proposta?: string | null;
}
export interface ForgiaMiracolo { natura: string; livello: number; costo: number; ricarica: number; voti: string[]; contro: string; contro_nota: string }
export interface ContenutoMiracolo {
  nome: string; descrizione?: string; dio_id: number; potenza_a?: number | null; potenza_b?: number | null;
  /** D67: quanto il grado moltiplica la potenza; vuoto = 1 */
  potenza_c?: number | null;
  mech?: Mech | null; x_ciclo?: number | null; pg_id?: number | null; forgia?: ForgiaMiracolo | null;
}

/** D6, D13: la proposta di un incantesimo, nel canale unico delle richieste. Le sfere e il PG per id. */
export interface ContenutoIncantesimo {
  nome: string; descrizione?: string; sfere: { sfera_id: number; ruolo?: string; traverso?: boolean }[];
  livello_lancio?: number | null; efficacia?: number | null; mech?: Mech | null; x_ciclo?: number | null; pg_id?: number | null;
  forgia?: Record<string, unknown> | null;
  /** D447: la copia del grimorio dove l'incantesimo occuperà uno slot (l'origine «grimorio») */
  oggetto_istanza_id?: number | null; uso_id?: number | null;
}

/** Ciò che serve per decidere senza guardare altro: i nomi accanto agli id del contenuto. */
export interface ContestoRichiesta {
  tipo: TipoRichiestaAbilita;
  righe: [string, string][];
  /** "" oppure perché oggi la richiesta non si potrebbe eseguire */
  avviso: string;
  /** la meccanica del contenuto con i nomi, da mostrare e da rimandare modificata */
  mech_nomi?: Mech | Aggiunta | null;
  mech_testo?: string;
  /** il testo della meccanica è già fra le righe: non va ripetuto (lo dice il server, non l'etichetta di una riga) */
  mech_nelle_righe?: boolean;
  base_testo?: string;
  /** l'abilità è un miracolo: c'è la nota sul rapporto con il dio */
  miracolo?: boolean;
  /** solo per una specializzazione (D112): l'abilità proposta, con il suo testo (dal catalogo, o quella nuova); e
   *  l'abilità del ciclo che si chiude, per id: creando lì un'abilità nuova, «Vale usando» parte da lei */
  abilita_proposta?: { id?: number | null; nome: string; tipo?: string; testo?: string } | null;
  nodo_abilita_id?: number | null;
  rami?: Ramo[];
  categorie?: { id: number; nome: string }[];
  categoria_madre_id?: number | null;
  dei?: { id: number; nome: string; dominio: string }[];
  personaggi?: { id: number; nome: string }[];
  /** D405: un incantesimo con un nome che il catalogo ha già. «variante» (sfere o effetti diversi): accettando nasce
   *  una variante collegata, l'originale non cambia; «stessa»: vale la definizione che c'è (D1). */
  confronto?: { esito: "variante" | "stessa"; originale: LatoConfronto & { id: number }; proposta: LatoConfronto } | null;
  /** D447: un incantesimo dal grimorio; le sfere del catalogo fra cui il Master sceglie */
  grimorio?: boolean; sfere?: { id: number; nome: string }[];
}
export interface LatoConfronto { nome: string; sfere: string[]; livello_lancio: number | null; mech_testo: string }

type Con<T> = T & { motivazione?: string };

export const richiesteAbilitaApi = {
  opzioni: (istanza: number) => request<OpzioniRichieste>("GET", `/richieste-abilita/opzioni/${istanza}`),
  contesto: (ticket: number) => request<ContestoRichiesta>("GET", `/richieste-abilita/${ticket}/contesto`),
  evoluzione: (body: Con<ContenutoEvoluzione>) => request<Ticket>("POST", "/richieste-abilita/evoluzione", body),
  variante: (body: Con<ContenutoVariante>) => request<Ticket>("POST", "/richieste-abilita/variante", body),
  specializzazione: (body: Con<ContenutoSpecializzazione>) => request<Ticket>("POST", "/richieste-abilita/specializzazione", body),
  miracolo: (body: Con<ContenutoMiracolo>) => request<Ticket>("POST", "/richieste-abilita/miracolo", body),
};
