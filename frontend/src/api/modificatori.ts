// Modificatori (passo 8; D17, D25, D27, D112): ciò che un'abilità passiva cambia a una statistica, a un valore
// derivato (o a un parametro della sua formula), al massimo di una risorsa, alla potenza di un miracolo, agli usi
// disponibili per ricarica di un'abilità (D86), al costo dell'azione o all'intensità di uno status applicato (D112),
// al contributo di una statistica in ogni formula che la legge (D113 §5).
// Una riga portata da uno status è un effetto in corso; portata da un'abilità passiva, un effetto permanente (D113 §2).
// Il bersaglio è sempre un id del catalogo; le derivate e i loro parametri sono un elenco chiuso che arriva dal server.
// Il calcolo (imposta → somma → aumenta) lo fa solo il server: qui le righe si scrivono e la spiegazione si mostra.
import { request } from "./client";

/** D395: `tetto` si applica per ultimo, il valore non lo supera. */
export type TipoMod = "imposta" | "somma" | "aumenta" | "tetto";
export type BersaglioMod = "statistica" | "derivata" | "risorsa_max" | "potenza" | "usi_ricarica" | "costo" | "intensita_status" | "contributo" | "rischio_backlash" | "rigenerazione";
/** D113 §2: lo decide chi porta la riga. Uno status è un effetto in corso, un'abilità passiva un effetto permanente. */
export type EffettoMod = "permanente" | "in_corso";
/** D113 §5: i due parametri del contributo di una statistica. */
export type ParametroContributo = "fattore" | "divisore";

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
  tipo: TipoMod; valore: number | null;
  /** D395: solo senza valore, l'intensità vale × questo fattore (vuoto = 1; −1 = la toglie) */
  fattore_intensita?: number | null;
  /** D477: la riga vale solo contro un bersaglio che porta questa etichetta («+10% contro i non-morti») */
  contro_etichetta_id?: number | null; contro?: string | null;
  /** D113 §2: in corso se la riga la porta uno status, permanente se la porta un'abilità passiva */
  effetto?: EffettoMod;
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
  fattore_intensita?: number | null; contro_etichetta_id?: number | null;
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
  /** D477: le etichette contro cui una riga può valere */
  etichette?: { id: number; nome: string; archiviata: boolean }[];
  /** D113 §5: i parametri del contributo di una statistica (fattore: di base 1; divisore: quello della formula) */
  contributo?: { parametri: { nome: ParametroContributo; predefinito: number | null }[] };
}

/** Una voce della spiegazione di un calcolo: chi, che cosa fa, e perché è stato scartato. */
export interface VoceSpiegazione {
  /** `effetto` è il testo («= 50»); `effetto_tipo` se è un effetto in corso o permanente (D113 §2) */
  nome: string; tipo: TipoMod; effetto_tipo?: EffettoMod; valore: number; effetto: string;
  origine: string | null; origine_id: number | null; parametro?: string; motivo?: string;
  /** D112: la condizione d'uso dell'abilità che porta la riga («vale usando X o un suo discendente»); vuota = sempre */
  condizione?: { abilita_id: number; nome: string } | null;
  /** la fonte che concede la passiva (D82): il bonus si legge con il nome della passiva, sotto chi lo dà */
  concessa_da?: string; concessa_da_id?: number | null; concessa_da_tipo?: string; vincolata?: boolean;
}
/** `explain` (D17): da dove parte il valore, dove arriva, che cosa lo ha cambiato e che cosa no. */
export interface Spiegazione { base: number; valore: number; applicati: VoceSpiegazione[]; scartati: VoceSpiegazione[] }

/** L'esito di un parametro del contributo: senza nomi (li porta la spiegazione della derivata, filtrata per chi legge). */
export interface EsitoContributo {
  base: number; valore: number;
  applicati: { effetto: string; effetto_tipo: EffettoMod; motivo?: string }[];
  scartati: { effetto: string; effetto_tipo: EffettoMod; motivo?: string }[];
}
/** D113 §5: un termine di una formula. Contributo = valore × molt × fattore / divisore. */
export interface Contributo {
  statistica_id: number | null; codice: string | null; valore: number; molt: number;
  divisore_formula: number; fattore: number; divisore: number; contributo: number;
  esiti: { fattore: EsitoContributo; divisore: EsitoContributo };
}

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
