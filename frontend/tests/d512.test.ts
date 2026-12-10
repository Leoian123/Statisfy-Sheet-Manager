// D512: il selettore dei PNG dell'archivio nel wizard Incontro della Forgia: la ricerca per nome e altri nomi, la parte
// di ognuno, la voce salvata che torna bozza.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { ForgePng } from "../src/api/forge.ts";
import { PNG_MAX, aggiungiPng, latoPng, nomePng, opzioniPng, pngDaVoce, togliPng } from "../src/lib/pngIncontro.ts";
import { filtraOpzioni } from "../src/lib/scelta.ts";

const ARCHIVIO: ForgePng[] = [
  { id: 3, nome: "Merren (Merrow, il Lupo)", alias: ["Merrow", "il Lupo"], level: 12 },
  { id: 5, nome: "Capitano Orsino", alias: [], level: 95 },
];

test("le opzioni hanno il nome del Master, gli altri nomi per la ricerca e tolgono chi è già scelto", () => {
  const tutte = opzioniPng(ARCHIVIO, []);
  assert.deepEqual(tutte[0], { value: "3", nome: "Merren (Merrow, il Lupo)", alias: ["Merrow", "il Lupo"], dettaglio: "Lv 12" });
  assert.deepEqual(filtraOpzioni(tutte, "lupo").map((o) => o.value), ["3"]);
  assert.deepEqual(filtraOpzioni(tutte, "merrow").map((o) => o.value), ["3"]);
  assert.deepEqual(opzioniPng(ARCHIVIO, [{ id: 3, lato: "nemici" }]).map((o) => o.value), ["5"]);
});

test("aggiungere, cambiare parte e togliere, per id", () => {
  let s = aggiungiPng([], "3");
  assert.deepEqual(s, [{ id: 3, lato: "nemici" }]);
  assert.equal(aggiungiPng(s, "3"), s);
  assert.equal(aggiungiPng(s, ""), s);
  assert.equal(aggiungiPng(s, "x"), s);
  s = aggiungiPng(s, "5");
  s = latoPng(s, 5, "alleati");
  assert.deepEqual(s, [{ id: 3, lato: "nemici" }, { id: 5, lato: "alleati" }]);
  assert.deepEqual(togliPng(s, 3), [{ id: 5, lato: "alleati" }]);
  const pieni = Array.from({ length: PNG_MAX }, (_, i) => ({ id: i + 100, lato: "nemici" as const }));
  assert.equal(aggiungiPng(pieni, "3"), pieni);
});

test("il nome di un PNG che non c'è più lo dice", () => {
  assert.equal(nomePng(ARCHIVIO, 5), "Capitano Orsino");
  assert.equal(nomePng(ARCHIVIO, 9), "PNG 9 (non più nell'archivio)");
});

test("la voce salvata torna bozza con soli {id, lato} validi", () => {
  assert.deepEqual(pngDaVoce(undefined), []);
  assert.deepEqual(pngDaVoce([{ id: 3, lato: "alleati" }, { id: 5 }, { id: "x" }, null]),
    [{ id: 3, lato: "alleati" }, { id: 5, lato: "nemici" }]);
});
