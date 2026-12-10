// D120 (effetto aggiunto), D121 (il dato di un comportamento sta sull'abilità), D122 (la regola di ramo): le funzioni
// pure dell'interfaccia. Le regole vere le controlla il server (backend/tests/test_d120_d122.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import type { StatusCat } from "../src/api/catalogo.ts";
import { corpoNuova, moduloDi, moduloVuoto } from "../src/lib/abilita.ts";
import { possibiliAltriGenitori, possibiliGenitori, testoRamo } from "../src/lib/catalogo.ts";
import { ogniTipo, aggiungiDato, datiDi, erroreDati, erroreSuStatus, simile, togliDato } from "../src/lib/datiComportamento.ts";

test("D121: un comportamento che chiede un dato non si salva senza; la voce abbozzata sì", () => {
  assert.equal(erroreDati([], {}), "");  // solo il nome, nessun comportamento
  assert.equal(erroreDati(["incantatore"], {}), "");  // un comportamento che non chiede nulla
  assert.match(erroreDati(["resistenza"], {}, undefined, { resistenza: "Resistenza" }), /«Resistenza»: scegli uno o più tipi di danno/);
  assert.match(erroreDati(["stat_mod"], { stat_mod: [] }), /statistiche/);
  assert.equal(erroreDati(["resistenza"], { resistenza: [{ tipo_danno: "voce:3" }] }), "");
  assert.match(erroreDati(["provocazione"], {}), /status/);
  assert.match(erroreDati(["resistenza"], { resistenza: [{ tipo_danno: ogniTipo() }, { tipo_danno: "fisico" }] }), /Ogni tipo/);
});

test("D121: «ogni tipo» sostituisce gli altri e un tipo scelto dopo lo sostituisce; niente doppioni", () => {
  let d = aggiungiDato({}, "resistenza", { tipo_danno: "fisico" });
  d = aggiungiDato(d, "resistenza", { tipo_danno: "fisico" });
  assert.deepEqual(d.resistenza, [{ tipo_danno: "fisico" }]);
  d = aggiungiDato(d, "resistenza", { tipo_danno: ogniTipo() });
  assert.deepEqual(d.resistenza, [{ tipo_danno: ogniTipo() }]);
  d = aggiungiDato(d, "resistenza", { tipo_danno: "voce:3" });
  assert.deepEqual(d.resistenza, [{ tipo_danno: "voce:3" }]);
  assert.deepEqual(togliDato(d, "resistenza", { tipo_danno: "voce:3" }).resistenza, []);
});

test("D121: si manda solo il dato dei comportamenti scelti, senza i nomi", () => {
  const dati = { resistenza: [{ tipo_danno: "voce:3", nome: "Veleno" }], stat_mod: [{ derivata: "precisione" }] };
  assert.deepEqual(datiDi(["resistenza"], dati), { resistenza: [{ tipo_danno: "voce:3" }] });
  const m = { ...moduloVuoto("passiva"), nome: "Resistenza al Veleno", dati };
  const corpo = corpoNuova(m, [], ["resistenza"]);
  assert.deepEqual(corpo.dati, { resistenza: [{ tipo_danno: "voce:3" }] });
  assert.deepEqual([corpo.aggiunte, corpo.eccezioni], [[], []]);
  assert.equal(corpoNuova({ ...m, tipo: "attiva" }, [], ["resistenza"]).dati, undefined);  // solo una passiva
});

test("D121: «Crea una simile» parte da un'abilità esistente, con comportamenti, dato ed effetti", () => {
  const base = moduloDi({
    id: 1, nome: "Resistenza al Fuoco", tipo: "passiva", descrizione: "", stato: "definita", archiviata: false, x_ciclo: null,
    alias: [], flags: ["resistenza"], dio_id: null, dio: null, potenza_a: null, potenza_b: null, potenza_c: null, mech: null,
    mech_nomi: null, mech_testo: "", mech_versione: 1, sfere: [], tipi_danno: [], sfera_id: null, sfera: null, sfera_radice_id: null,
    deriva_da_id: null, deriva_da: null, rami: 0, categoria_id: null, categoria: null, livello_lancio: null, efficacia: null,
    dati: { resistenza: [{ tipo_danno: "voce:7", nome: "Ignis" }] }, aggiunte: [{ status_id: 1, aggiunge_status_id: 2, valore: 30 }],
  });
  const nuova = simile(base);
  assert.equal(nuova.nome, "Resistenza al Fuoco (nuova)");
  assert.deepEqual(nuova.dati, base.dati);
  assert.deepEqual(nuova.aggiunte, [{ status_id: 1, aggiunge_status_id: 2, valore: 30 }]);
});

test("D120, D122: righe di effetti aggiunti ed eccezioni", () => {
  assert.equal(erroreSuStatus([], []), "");
  assert.match(erroreSuStatus([{ status_id: 1, aggiunge_status_id: null, valore: null }], []), /scegli i due status/);
  assert.match(erroreSuStatus([{ status_id: 1, aggiunge_status_id: 1, valore: null }], []), /se stesso/);
  assert.equal(erroreSuStatus([{ status_id: 1, aggiunge_status_id: 2, valore: null }], [{ status_id: 3, priorita: 0 }]), "");
  assert.match(erroreSuStatus([], [{ status_id: 3, priorita: 0.5 }]), /intero/);
  assert.match(erroreSuStatus([], [{ status_id: 3, priorita: 0 }, { status_id: 3, priorita: 1 }]), /due eccezioni/);
});

function st(id: number, nome: string, p: Partial<StatusCat> = {}): StatusCat {
  return {
    id, nome, alias: [], archiviata: false, descrizione: null, parent_id: null, polarita: "cattivo", dispellabile: true,
    durata_suggerita_s: null, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, flags: [], genitori_ids: [],
    unibile: false, priorita: 1, eccezione_priorita: null, modificatori: [], modificatori_ereditati: [], concessioni: [],
    concessioni_ereditate: [],
    propri: { durata_suggerita_s: null, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, unibile: null,
              priorita: null, eccezione_priorita: null }, ...p,
  } as StatusCat;
}

test("D122: con più genitori nessun ciclo; il primo genitore non si ripete fra gli altri", () => {
  const ass = st(1, "Assiderato"), sco = st(2, "Scottato");
  const ust = st(3, "Ustione da freddo", { parent_id: 1, genitori_ids: [1, 2] });
  const lista = [ass, sco, ust];
  assert.deepEqual(possibiliGenitori(lista, 2).map((s) => s.nome), ["Assiderato"]);  // l'ustione deriva anche dallo Scottato
  assert.deepEqual(possibiliAltriGenitori(lista, 3, 1).map((s) => s.nome), ["Scottato"]);
});

test("D122: la regola di ramo in chiaro, con ciò che è ereditato", () => {
  const forma = st(1, "Forma", { unibile: false, propri: { ...st(0, "").propri, unibile: false } });
  assert.equal(testoRamo(forma), "Ciò che ne deriva non si unisce · priorità 1 (ereditato)");
  const druido = st(2, "Forma del druido", { parent_id: 1, unibile: false, eccezione_priorita: 0,
                                             propri: { ...st(0, "").propri, eccezione_priorita: 0 } });
  assert.equal(testoRamo(druido), "Ciò che ne deriva non si unisce (ereditato) · priorità 1 (ereditato) · si unisce comunque, priorità 0");
});
