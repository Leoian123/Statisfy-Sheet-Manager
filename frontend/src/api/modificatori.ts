// Modificatori (passo 8; D17, D25, D27, D112): ciò che un'abilità passiva cambia a una statistica, a un valore
// derivato (o a un parametro della sua formula), al massimo di una risorsa, alla potenza di un miracolo, agli usi
// disponibili per ricarica di un'abilità (D86), al costo dell'azione o all'intensità di uno status applicato (D112).
// Le righe stanno solo sulle abilità passive del catalogo: titoli, status e specializzazioni le concedono.
// Il bersaglio è sempre un id del catalogo; le derivate e i loro parametri sono un elenco chiuso che arriva dal server.
// Il calcolo (imposta → somma → aumenta) lo fa solo il server: qui le righe si scrivono e la spiegazione si mostra.
import { request } from "./client";

export type TipoMod = "imposta" | "somma" | "aumenta";
export type BersaglioMod = "statistica" | "derivata" | "risorsa_max" | "potenza" | "usi_ricarica" | "costo" | "intensita_status";

/** Una riga salvata, con i nomi letti dal catalogo. `valore` vuoto = l'intensità della fonte che concede l'abilità
 *  (lo status applicato, o il valore scritto nella concessione). */
export interface Modificatore {
  id: number; bersaglio_tipo: BersaglioMod;
  statistica_id: number | null; statistica: string | null;
  risorsa_id: number | null; risorsa: string | null;
  derivata: string | null; parametro: string | null;
  abilita_id: number | null; abilita: string | null;
  /** solo per il bersaglio `intensita_status` (D112): lo status di cui cambia l'intensità quando viene applicato */
  status_id?: number | null; status?: string | null;
  tipo: TipoMod; fonte: "passiva" | "attiva"; valore: number | null;
  /** la riga da leggere: «STR −10%» */
  testo: string;
  /** solo fra gli ereditati di uno status: da quale genitore viene */
  da_id?: number;
}
/** Una riga come si manda al server: con `id` corregge quella riga, senza ne crea una. */
export interface RigaMod {
  id?: number | null; bersaglio_tipo: BersaglioMod;
  statistica_id?: number | null; risorsa_id?: number | null; derivata?: string | null; parametro?: string | null;
  abilita_id?: number | null; status_id?: number | null; tipo: TipoMod; valore: number | null;
}
export interface VoceVocabolario { id: number; codice: string; nome: string; archiviata: boolean }
export interface DerivataVocabolario { chiave: string; nome: string; parametri: { nome: string; predefinito: number }[] }
/** Da dove un editor sceglie: i vocabolari chiusi e le voci del catalogo. */
export interface VocabolarioMod {
  tipi: { v: TipoMod; nome: string }[];
  bersagli: { v: BersaglioMod; nome: string }[];
  derivate: DerivataVocabolario[];
  statistiche: VoceVocabolario[];
  risorse: VoceVocabolario[];
  miracoli: { id: number; nome: string; archiviata: boolean }[];
  /** Le abilità che si usano (tutte tranne le passive): fra loro si sceglie di quale cambiano gli usi per ricarica (D86). */
  abilita?: { id: number; nome: string; tipo: string; archiviata: boolean; antenati?: number[] }[];
  /** D112: ciò che un'azione legge per chi agisce (tipi di bersaglio e, fra i valori derivati, le chiavi). È solo
   *  un'informazione: l'editor avvisa quando un'abilità con una condizione d'uso cambia un valore che non è qui. */
  in_azione?: { bersagli: BersaglioMod[]; derivate: string[] };
  /** Gli status fra cui scegliere per il bersaglio `intensita_status`. Se il server non li manda, l'editor li legge
   *  dal catalogo degli status. */
  status?: { id: number; nome: string; archiviata: boolean }[];
}

/** Una voce della spiegazione di un calcolo: chi, che cosa fa, e perché è stato scartato. */
export interface VoceSpiegazione {
  nome: string; tipo: TipoMod; fonte: "passiva" | "attiva"; valore: number; effetto: string;
  origine: string | null; origine_id: number | null; parametro?: string; motivo?: string;
  /** D112: la condizione d'uso dell'abilità che porta la riga («vale usando X o un suo discendente»); vuota = sempre */
  condizione?: { abilita_id: number; nome: string } | null;
  /** la fonte che concede la passiva (D82): il bonus si legge con il nome della passiva, sotto chi lo dà */
  concessa_da?: string; concessa_da_id?: number | null; concessa_da_tipo?: string; vincolata?: boolean;
}
/** `explain` (D17): da dove parte il valore, dove arriva, che cosa lo ha cambiato e che cosa no. */
export interface Spiegazione { base: number; valore: number; applicati: VoceSpiegazione[]; scartati: VoceSpiegazione[] }

/** Gli status per il bersaglio `intensita_status`: se il vocabolario non li porta si leggono dal catalogo degli
 *  status (solo Master, come l'editor). Se non si riesce l'elenco resta vuoto: le righe già scritte si leggono lo
 *  stesso, con il testo del server. */
async function conStatus(voc: VocabolarioMod): Promise<VocabolarioMod> {
  if (voc.status) return voc;
  try {
    const r = await request<{ status: { id: number; nome: string; archiviata: boolean }[] }>("GET", "/status");
    return { ...voc, status: r.status.map((s) => ({ id: s.id, nome: s.nome, archiviata: !!s.archiviata })) };
  } catch {
    return { ...voc, status: [] };
  }
}

let vocabolario: Promise<VocabolarioMod> | null = null;
export const modificatoriApi = {
  /** Letto una volta per pagina: cambia solo quando cambia il catalogo. `fresco` lo rilegge. */
  vocabolario: (fresco = false) => {
    if (!vocabolario || fresco) {
      vocabolario = request<VocabolarioMod>("GET", "/catalogo/modificatori").then(conStatus).catch((e) => { vocabolario = null; throw e; });
    }
    return vocabolario;
  },
};
