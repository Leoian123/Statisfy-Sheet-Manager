// D456, D457: il danno base e il valore di un oggetto dalla sua rarità, mostrati nell'editor (lib/oggetti.ts,
// `dallaRarita`).
import { test } from "node:test";
import assert from "node:assert/strict";
import { dallaRarita } from "../src/lib/oggetti.ts";

test("un campo che viene dalla rarità dice il valore della rarità", () => {
  const o = { effettivi: { valore: 12.5, arma: [75, 150] }, dalla_regola: ["valore", "arma"] as ("valore" | "arma")[] };
  assert.equal(dallaRarita(o, "arma", "vuoto"), "dalla rarità: 75–150");
  assert.equal(dallaRarita(o, "valore", "vuoto"), "dalla rarità: 12,5");
});

test("scritto, o senza rarità, resta il testo di sempre", () => {
  const scritto = { effettivi: { valore: null, arma: [20, 20] }, dalla_regola: [] as ("valore" | "arma")[] };
  assert.equal(dallaRarita(scritto, "arma", "non definito"), "non definito");
  assert.equal(dallaRarita(null, "valore", "non definito"), "non definito");
  const aperta = { effettivi: { valore: null, arma: [2000, 2000] }, dalla_regola: ["arma"] as ("valore" | "arma")[] };
  assert.equal(dallaRarita(aperta, "arma", "x"), "dalla rarità: 2000");
});
