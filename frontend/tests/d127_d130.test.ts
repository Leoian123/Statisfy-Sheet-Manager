// D127, D128: nessun danno senza tipo. Le funzioni pure dell'interfaccia; le regole vere le controlla il server
// (backend/tests/test_d127_d130.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { datiRichiesti, unSolo, aggiungiDato, erroreDati } from "../src/lib/datiComportamento.ts";

test("D127, D128: danno a turno e danno riflesso di una passiva chiedono un tipo di danno, uno solo", () => {
  assert.deepEqual(unSolo(), ["tick_danno", "riflesso"]);
  for (const f of unSolo()) {
    assert.equal(datiRichiesti()[f], "tipo_danno");
    assert.match(erroreDati([f], {}), /scegli il tipo del danno/);
    assert.match(erroreDati([f], { [f]: [{ tipo_danno: "fisico" }, { tipo_danno: "voce:3" }] }), /un tipo solo/);
    assert.equal(erroreDati([f], { [f]: [{ tipo_danno: "puro" }] }), "");  // «puro» si sceglie apposta
    // il tipo scelto dopo sostituisce quello di prima
    const d = aggiungiDato(aggiungiDato({}, f, { tipo_danno: "fisico" }), f, { tipo_danno: "voce:3" });
    assert.deepEqual(d[f], [{ tipo_danno: "voce:3" }]);
  }
});
