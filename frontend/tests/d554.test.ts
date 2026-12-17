import { test } from "node:test";
import assert from "node:assert/strict";
import { aggiungiDono, doniTesto, opzioniDoni, togliDono, type VoceDono } from "../src/lib/offerteDoni.ts";
import { cambioRazzaTesto } from "../src/lib/razzaStoria.ts";

const V: VoceDono[] = [
  { id: 1, nome: "Elfo", tipo: "razza", tipo_nome: "Razza", si_da: true, quantita: false },
  { id: 2, nome: "Corona", tipo: "oggetto", tipo_nome: "Oggetto", si_da: true, quantita: true },
  { id: 3, nome: "Legame", tipo: "status", tipo_nome: "Status", si_da: true, quantita: false, durata_necessaria: true },
  { id: 4, nome: "Foresta", tipo: "ambiente", tipo_nome: "Ambiente", si_da: false, quantita: false },
];

test("D554: si offrono le voci che si danno, non gli oggetti né chi vuole una durata scritta", () => {
  assert.deepEqual(opzioniDoni(V, []).map((o) => [o.value, o.gruppo]), [["1", "Razza"]]);
  const d = aggiungiDono([], V, "1");
  assert.deepEqual(d, [{ voce_id: 1, nome: "Elfo", tipo_nome: "Razza" }]);
  assert.equal(aggiungiDono(d, V, "1"), d);
  assert.deepEqual(opzioniDoni(V, d), []);
  assert.deepEqual(togliDono(d, 1), []);
  assert.equal(doniTesto([{ nome: "Elfo", tipo_nome: "Razza" }]), "Elfo (razza)");
});

test("D554: la storia della razza si legge con i nomi di allora", () => {
  assert.equal(cambioRazzaTesto({ prima: "Umano", dopo: "Elfo", sessione: 3 }), "Umano → Elfo · sessione 3");
  assert.equal(cambioRazzaTesto({ prima: "Elfo", dopo: "", sessione: null }), "Elfo → nessuna");
});
