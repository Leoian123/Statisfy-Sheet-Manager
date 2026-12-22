import { test } from "node:test";
import assert from "node:assert/strict";
import { aggiungiBottino, bottinoDaVoce, nomeOggetto, opzioniBottino, propostaBottinoIncontro, quantitaBottino, togliBottino } from "../src/lib/bottinoIncontro.ts";

const OGG = [{ id: 3, nome: "Zanna", archiviata: false }, { id: 4, nome: "Pelle", archiviata: false }, { id: 5, nome: "Vecchia", archiviata: true }];

test("D553: il bottino dell'incontro sceglie oggetti del catalogo per id, una riga per oggetto", () => {
  let r = aggiungiBottino([], "3");
  assert.deepEqual(r, [{ oggetto_id: 3, quantita: 1 }]);
  assert.equal(aggiungiBottino(r, "3"), r);  // già nel bottino
  assert.equal(aggiungiBottino(r, "x"), r);
  assert.deepEqual(opzioniBottino(OGG, r).map((o) => o.value), ["4"]);  // non i presi, non gli archiviati
  r = quantitaBottino(r, 3, 5);
  assert.deepEqual(r, [{ oggetto_id: 3, quantita: 5 }]);
  assert.deepEqual(togliBottino(r, 3), []);
  assert.equal(nomeOggetto(OGG, 9), "oggetto 9");
});

test("D553: la voce salvata torna bozza senza i nomi", () => {
  assert.deepEqual(bottinoDaVoce({ note: "testo", items: [{ oggetto_id: 3, nome: "Zanna", quantita: 2 }] }), [{ oggetto_id: 3, quantita: 2 }]);
  assert.deepEqual(bottinoDaVoce({ note: "solo testo" }), []);
  assert.deepEqual(bottinoDaVoce(undefined), []);
});

test("D553: alla vittoria il bottino arriva al primo PG, senza vittoria resta all'incontro", () => {
  const items = [{ oggetto_id: 3 }, { oggetto_id: 4 }];
  assert.deepEqual(propostaBottinoIncontro(items, true, [{ id: 7 }, { id: 8 }]), { 3: 7, 4: 7 });
  assert.deepEqual(propostaBottinoIncontro(items, false, [{ id: 7 }]), { 3: "", 4: "" });
  assert.deepEqual(propostaBottinoIncontro(items, true, []), { 3: "", 4: "" });
});
