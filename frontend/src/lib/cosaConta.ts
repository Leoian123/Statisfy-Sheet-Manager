import type { Derived, IstanzaOggetto } from "../api/types";

/** Che cosa conta di ciò che il PG indossa (partita di prova del 5 dicembre, proposta di Steve; risposta dell'autore
 *  del 7 dicembre: dietro un pulsante). Per ogni oggetto indossato, i valori della scheda che cambia: le righe dei
 *  modificatori delle derivate concesse da quell'oggetto (`concessa_da_id` = la voce dell'oggetto, D82, D455).
 *  Un oggetto indossato senza righe non entra in nessun valore: è ciò che il giocatore vuole vedere subito. */
export interface RigaConta { oggetto: string; dove: string[]; valori: string[]; /** ha un uso (un'arma: il suo colpo) */ usa: boolean }

export function cosaConta(oggetti: IstanzaOggetto[], derivate: Derived[]): RigaConta[] {
  return oggetti.filter((o) => o.indossata.length > 0).map((o) => ({
    oggetto: o.nome,
    dove: o.indossata,
    usa: !!o.uso,
    valori: derivate.flatMap((d) => (d.modificatori?.applicati ?? [])
      .filter((v) => v.concessa_da_tipo === "oggetto" && v.concessa_da_id === o.oggetto_id)
      .map((v) => `${d.label}: ${v.parametro ? `${v.parametro} ` : ""}${v.effetto}`.replace(/\s+/g, " ").trim())),
  }));
}
