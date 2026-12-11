// Modificatori (passo 8; D17, D25, D27, D112): ciò che un'abilità passiva cambia a una statistica, a un valore
// derivato (o a un parametro della sua formula), al massimo di una risorsa, alla potenza di un miracolo, agli usi
// disponibili per ricarica di un'abilità (D86), al costo dell'azione o all'intensità di uno status applicato (D112),
// al contributo di una statistica in ogni formula che la legge (D113 §5).
// Una riga portata da uno status è un effetto in corso; portata da un'abilità passiva, un effetto permanente (D113 §2).
// Il bersaglio è sempre un id del catalogo; le derivate e i loro parametri sono un elenco chiuso che arriva dal server.
// Il calcolo (imposta → somma → aumenta) lo fa solo il server: qui le righe si scrivono e la spiegazione si mostra.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type TipoMod = Risposte["TipoMod"];
export type BersaglioMod = Risposte["BersaglioMod"];
export type EffettoMod = Risposte["EffettoMod"];
export type ParametroContributo = Risposte["ParametroContributo"];
export type Modificatore = Risposte["Modificatore"];
/** Una riga come si manda al server: con `id` corregge quella riga, senza ne crea una. */
export interface RigaMod {
  id?: number | null; bersaglio_tipo: BersaglioMod;
  statistica_id?: number | null; risorsa_id?: number | null; derivata?: string | null; parametro?: string | null;
  abilita_id?: number | null; status_id?: number | null; tipo: TipoMod; valore: number | null;
  fattore_intensita?: number | null; contro_etichetta_id?: number | null;
}
export type VoceVocabolario = Risposte["VoceVocabolario"];
export type DerivataVocabolario = Risposte["DerivataVocabolario"];
export type VocabolarioMod = Risposte["VocabolarioMod"];
export type VoceSpiegazione = Risposte["VoceSpiegazione"];
export type Spiegazione = Risposte["Spiegazione"];
export type EsitoContributo = Risposte["EsitoContributo"];
export type Contributo = Risposte["Contributo"];

/** Gli status per il bersaglio `intensita_status`: se il vocabolario non li porta si leggono dal catalogo degli
 *  status (solo Master, come l'editor). Se non si riesce l'elenco resta vuoto: le righe già scritte si leggono lo
 *  stesso, con il testo del server. */
async function conStatus(voc: VocabolarioMod): Promise<VocabolarioMod> {
  if (voc.status) return voc;
  try {
    const r = await request<Risposte["SezStatus"]>("GET", "/status");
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
