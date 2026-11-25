// Richieste di decisione sulle abilità (/api/richieste-abilita; passo 7d): evoluzione, variante, specializzazione,
// miracolo. Qui si propone e si legge il contesto; l'esito passa da `ticketsApi.decide` (POST /tickets/{id}/decisione).
// Tutto si indica per id: l'istanza del personaggio, l'abilità del catalogo, il dio, il PG. Dentro una meccanica si
// mandano i nomi come li scrive l'editor: il server li trasforma in riferimenti prima di salvare.
import { request } from "./client";
import type { Mech } from "./mech";
import type { Aggiunta } from "./pgAbilita";
import type { RigaMod } from "./modificatori";
import type { Ticket } from "./tickets";

export type TipoRichiestaAbilita = "evoluzione" | "variante" | "specializzazione" | "miracolo";
export const TIPI_RICHIESTA_ABILITA: TipoRichiestaAbilita[] = ["evoluzione", "variante", "specializzazione", "miracolo"];

export interface Ramo { id: number; nome: string; descrizione: string }
/** Che cosa chi chiede può proporre per un'abilità di un personaggio, e perché no. */
export interface OpzioniRichieste {
  istanza_id: number; nome: string; tipo: string;
  evoluzione: { puo: boolean; motivo: string; in_attesa: number | null; rami: Ramo[] };
  variante: { puo: boolean; motivo: string };
  specializzazione: { puo: boolean; motivo: string; in_attesa: number | null };
}

export interface NuovaSkill { nome: string; descrizione?: string; categoria_id?: number | null; mech?: Mech | null; x_ciclo?: number | null }
export interface ContenutoEvoluzione { istanza_id: number; abilita_id?: number | null; nuova?: NuovaSkill | null }
export interface ContenutoVariante { istanza_id: number; mech: Aggiunta; contesto_dio?: string | null }
export interface ContenutoSpecializzazione { istanza_id: number; mech?: Aggiunta | null; contesto_dio?: string | null; modificatori?: RigaMod[] | null }
export interface ForgiaMiracolo { natura: string; livello: number; costo: number; ricarica: number; voti: string[]; contro: string; contro_nota: string }
export interface ContenutoMiracolo {
  nome: string; descrizione?: string; dio_id: number; potenza_a?: number | null; potenza_b?: number | null;
  /** D67: quanto il grado moltiplica la potenza; vuoto = 1 */
  potenza_c?: number | null;
  mech?: Mech | null; x_ciclo?: number | null; pg_id?: number | null; forgia?: ForgiaMiracolo | null;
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
  /** solo per una specializzazione: i modificatori del contenuto (D33) */
  modificatori?: RigaMod[];
  rami?: Ramo[];
  categorie?: { id: number; nome: string }[];
  categoria_madre_id?: number | null;
  dei?: { id: number; nome: string; dominio: string }[];
  personaggi?: { id: number; nome: string }[];
}

type Con<T> = T & { motivazione?: string };

export const richiesteAbilitaApi = {
  opzioni: (istanza: number) => request<OpzioniRichieste>("GET", `/richieste-abilita/opzioni/${istanza}`),
  contesto: (ticket: number) => request<ContestoRichiesta>("GET", `/richieste-abilita/${ticket}/contesto`),
  evoluzione: (body: Con<ContenutoEvoluzione>) => request<Ticket>("POST", "/richieste-abilita/evoluzione", body),
  variante: (body: Con<ContenutoVariante>) => request<Ticket>("POST", "/richieste-abilita/variante", body),
  specializzazione: (body: Con<ContenutoSpecializzazione>) => request<Ticket>("POST", "/richieste-abilita/specializzazione", body),
  miracolo: (body: Con<ContenutoMiracolo>) => request<Ticket>("POST", "/richieste-abilita/miracolo", body),
};
