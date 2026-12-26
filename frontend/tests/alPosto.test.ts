// D683: la scelta di un'opera al posto della sua base, `lib/alPosto.ts`.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { OperaAlPosto, VoceOfferta } from "../src/api/offerte.ts";
import { cambiaScelta, conQualita, copieScelte, esitoScelta, testoAlPosto } from "../src/lib/alPosto.ts";

const LAMA: OperaAlPosto = { istanza_id: 7, oggetto_id: 90, nome: "Lama", qualita: "Eccelso", quantita: 1, indossata: false, valore: 300 };
const PILA: OperaAlPosto = { ...LAMA, istanza_id: 8, oggetto_id: 91, nome: "Punta", qualita: null, quantita: 5 };

test("D683: si sceglie fino a quante ne servono, e si può togliere", () => {
  let s = cambiaScelta({}, LAMA, 3);
  assert.deepEqual(s, { 7: 1 });
  s = cambiaScelta(s, PILA, 3);
  assert.deepEqual(s, { 7: 1, 8: 2 });  // della pila quante ne mancano
  assert.deepEqual(cambiaScelta({ 8: 3 }, LAMA, 3), { 8: 3 });  // già piena
  assert.deepEqual(cambiaScelta(s, LAMA, 3), { 8: 2 });
});

test("D683: senza una scelta parte la copia comune; se non bastano lo dice", () => {
  assert.equal(esitoScelta(1, 2, {}).manca, false);
  assert.deepEqual(esitoScelta(2, 0, { 7: 1 }), { testo: "Ne servono 2: con le scelte ne manca 1.", manca: true });
  assert.equal(esitoScelta(2, 1, { 7: 1 }).testo, "Parti con 1 a scelta e 1 comune.");
  assert.equal(esitoScelta(1, 0, { 7: 1 }).testo, "Parte solo ciò che hai scelto.");
});

test("D683: si mandano solo le opere che ci sono ancora, per id della voce", () => {
  const voci = [{ id: 1, lato: "chiedi", oggetto_id: 10, quantita: 2, opere: [LAMA] }, { id: 2, lato: "dai", oggetto_id: 11, quantita: 1 }] as VoceOfferta[];
  assert.deepEqual(copieScelte(voci, { 1: { 7: 1, 99: 1 } }), [{ voce_id: 1, istanza_id: 7, quantita: 1 }]);
  assert.deepEqual(copieScelte(voci, {}), []);
});

test("D683: il nome di un'opera porta la sua qualità, anche fra ciò che è passato", () => {
  assert.equal(conQualita(LAMA), "Lama (Eccelso)");
  assert.equal(conQualita(PILA), "Punta");
  assert.equal(testoAlPosto([{ oggetto_id: 90, nome: "Lama", qualita: "Eccelso", quantita: 1 }]), "al suo posto: 1 × Lama (Eccelso)");
  assert.equal(testoAlPosto([]), "");
});
