// Pacchetto C: la portata (D192) è un comportamento di un'abilità passiva, e il suo dato (D121) è una lista di
// abilità per id. Le funzioni pure dell'editor; le regole vere le controlla il server (backend/tests/test_pacchetto_c.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { datiRichiesti, aggiungiDato, chiaveDato, datiDi, erroreDati } from "../src/lib/datiComportamento.ts";

test("D192: la portata chiede una o più abilità, e senza non si salva", () => {
  assert.equal(datiRichiesti().portata, "abilita");
  assert.match(erroreDati(["portata"], {}, datiRichiesti(), { portata: "Portata" }), /una o più abilità/);
  const dati = aggiungiDato({}, "portata", { abilita_id: 12 });
  assert.equal(erroreDati(["portata"], dati), "");
  assert.deepEqual(aggiungiDato(dati, "portata", { abilita_id: 12 }), dati);  // niente doppioni
  assert.equal(chiaveDato({ abilita_id: 12 }), "a:12");
  assert.notEqual(chiaveDato({ abilita_id: 12 }), chiaveDato({ status_id: 12 }));
  assert.deepEqual(datiDi(["portata"], { portata: [{ abilita_id: 12, nome: "Invoca" }] }), { portata: [{ abilita_id: 12 }] });
});
