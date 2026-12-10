// D4, D41: l'immunità a uno status è un comportamento di un'abilità passiva, e il suo dato (D121) è una lista di
// status per id. Le funzioni pure dell'editor; le regole vere le controlla il server (backend/tests/test_d4_d41_d131.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { datiRichiesti, aggiungiDato, chiaveDato, datiDi, erroreDati, togliDato } from "../src/lib/datiComportamento.ts";

test("D4, D41: l'immunità chiede uno o più status, e senza non si salva", () => {
  assert.equal(datiRichiesti().immunita, "status");
  assert.match(erroreDati(["immunita"], {}, datiRichiesti(), { immunita: "Immune agli status indicati" }), /uno o più status/);
  const dati = aggiungiDato(aggiungiDato({}, "immunita", { status_id: 4 }), "immunita", { status_id: 9 });
  assert.equal(erroreDati(["immunita"], dati), "");
  assert.deepEqual(dati.immunita, [{ status_id: 4 }, { status_id: 9 }]);
  assert.deepEqual(aggiungiDato(dati, "immunita", { status_id: 4 }), dati);                 // niente doppioni
  assert.deepEqual(togliDato(dati, "immunita", { status_id: 4 }).immunita, [{ status_id: 9 }]);
  assert.equal(chiaveDato({ status_id: 4 }), "st:4");
  // il nome che arriva dal server non si rimanda; un comportamento tolto perde il suo dato
  assert.deepEqual(datiDi(["immunita"], { immunita: [{ status_id: 4, nome: "Veleno" }] }), { immunita: [{ status_id: 4 }] });
  assert.deepEqual(datiDi([], { immunita: [{ status_id: 4 }] }), {});
});
