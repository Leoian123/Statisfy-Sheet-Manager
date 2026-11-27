// D113, pacchetto A (docs/migrazione/archivio/PIANO_D113.md §4.5): lo status agisce in proprio. Nell'editor i comportamenti
// sono caselle fra i flag dello status, i numeri sono le sue righe (con quelle ereditate in sola lettura), e ciò che
// concede si scrive con l'editor delle concessioni, con le regole di ogni fonte.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { SezStatus, StatusCat } from "../src/api/catalogo.ts";
import type { Concedibili } from "../src/api/titoli.ts";
import { comportamentiStatus, dettaglioStatus, flagPropri, numeriStatus } from "../src/lib/catalogo.ts";
import { bozzaDa, righeDa } from "../src/lib/modificatori.ts";
import { bozzaConcVuota, righeConcDa } from "../src/lib/titoli.ts";

const FLAGS = [{ key: "salta_turno", testo: "Salta il turno", modificatore: true },
               { key: "tick_danno", testo: "Subisce danni a inizio turno", modificatore: true },
               { key: "rimosso_dal_riposo", testo: "Il riposo lo toglie", modificatore: false }];
const RIGA = { id: 1, bersaglio_tipo: "statistica" as const, statistica_id: 1, statistica: "STR", risorsa_id: null, risorsa: null,
               derivata: null, parametro: null, abilita_id: null, abilita: null, tipo: "aumenta" as const, fonte: "attiva" as const,
               valore: -10, testo: "STR −10%" };

function st(id: number, nome: string, p: Partial<StatusCat> = {}): StatusCat {
  return {
    id, nome, alias: [], archiviata: false, descrizione: null, parent_id: null, polarita: "cattivo", dispellabile: true, categoria: null,
    durata_suggerita_s: null, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, flags: [],
    propri: { categoria: null, durata_suggerita_s: null, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null },
    modificatori: [], modificatori_ereditati: [], concessioni: [], concessioni_ereditate: [], ...p,
  };
}

const DEB = st(1, "Debolezza post-mortem", { flags: ["rimosso_dal_riposo"], modificatori: [RIGA] });
const PROFONDA = st(2, "Debolezza profonda", { parent_id: 1, flags: ["rimosso_dal_riposo", "salta_turno"],
                                              modificatori_ereditati: [{ ...RIGA, da_id: 1 }] });
const CAT = { status: [DEB, PROFONDA], combinazioni: [], turno_secondi: 6, flags: FLAGS, categorie: [], tipi_danno: [], basi: {}, forma: null,
              concedibili: { abilita: [], status: [] } } as SezStatus;

test("i comportamenti di uno status sono fra i suoi flag, propri ed ereditati", () => {
  assert.deepEqual(comportamentiStatus(PROFONDA, CAT), ["Salta il turno"]);
  assert.deepEqual(comportamentiStatus(DEB, CAT), []);
  // i flag propri: quelli che il genitore non ha (il server non manda più `flags_propri`)
  assert.deepEqual(flagPropri(CAT.status, PROFONDA), ["salta_turno"]);
  assert.deepEqual(flagPropri(CAT.status, DEB), ["rimosso_dal_riposo"]);
});

test("i numeri di uno status: le sue righe e quelle ereditate; l'editor le scrive e le rimanda tutte", () => {
  assert.deepEqual(numeriStatus(PROFONDA).map((m) => m.testo), ["STR −10%"]);
  assert.deepEqual(numeriStatus({}), []);
  // una riga dello status, letta e rimandata: stesso id, stesso bersaglio; una riga senza valore vale l'intensità dell'istanza
  assert.deepEqual(righeDa(DEB.modificatori.map(bozzaDa)), [{ id: 1, bersaglio_tipo: "statistica", statistica_id: 1, tipo: "aumenta", valore: -10 }]);
  assert.equal(righeDa([bozzaDa({ ...RIGA, valore: null })])[0].valore, null);
});

test("il dettaglio dello status dice che cosa fa da sé e che cosa concede", () => {
  const s = { ...PROFONDA, concessioni: [{ id: 9, fonte_id: 2, oggetto_id: 81, oggetto: "Smite", oggetto_tipo: "abilita", oggetto_sottotipo: "attiva",
                                          archiviato: false, vincolata: true, parametri: null, modificatori: [], testo: "Smite (vincolata)" }] } as unknown as StatusCat;
  const d = dettaglioStatus(s, CAT);
  assert.match(d, /^Ai numeri: STR −10%$/m);
  assert.match(d, /^• Salta il turno$/m);
  assert.match(d, /^• Il riposo lo toglie \(ereditato\)$/m);
  assert.match(d, /^Concede: Smite$/m);
});

test("una passiva concessa da uno status ha l'intensità come da ogni altra fonte", () => {
  const cat: Concedibili = { abilita: [{ id: 71, nome: "Aura sacra", tipo: "passiva", x: 10, archiviata: false }], status: [] };
  assert.ok(cat.abilita.length === 1);
  const b = { ...bozzaConcVuota(), oggetto: "a:71", vincolata: true, valore: "20" };
  assert.deepEqual(righeConcDa([b]), [{ oggetto_id: 71, vincolata: true, parametri: { valore: 20 } }]);
  // vuota: si prende l'intensità della fonte, se ne ha una (l'istanza di uno status)
  assert.deepEqual(righeConcDa([{ ...b, valore: "" }]), [{ oggetto_id: 71, vincolata: true, parametri: null }]);
});
