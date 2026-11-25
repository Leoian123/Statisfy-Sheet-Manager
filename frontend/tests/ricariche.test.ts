import { test } from "node:test";
import assert from "node:assert/strict";
import { fermaPerRicarica, quantiUsi, testoUsi, usiInRicarica } from "../src/lib/ricariche.ts";

test("D96: un'abilità è ferma solo se la ricarica scorre e gli usi sono finiti", () => {
  const due = { usi_per_ricarica: 2, usi_disponibili: 1 };
  assert.equal(fermaPerRicarica(due, true), false);               // la ricarica scorre, ma resta un uso
  assert.equal(fermaPerRicarica({ ...due, usi_disponibili: 0 }, true), true);
  assert.equal(fermaPerRicarica({ ...due, usi_disponibili: 2 }, false), false);
  // con un solo uso è la regola di sempre; senza il conto del server una ricarica che scorre ferma l'abilità
  assert.equal(fermaPerRicarica({ usi_per_ricarica: 1, usi_disponibili: 0 }, true), true);
  assert.equal(fermaPerRicarica({}, true), true);
  assert.equal(fermaPerRicarica({}, false), false);
});

test("D96: mentre la ricarica scorre si dice quanti usi restano", () => {
  assert.equal(usiInRicarica({ usi_per_ricarica: 3, usi_disponibili: 2 }, true), 2);
  assert.equal(usiInRicarica({ usi_per_ricarica: 3, usi_disponibili: 3 }, false), 0);
  assert.equal(usiInRicarica({}, true), 0);
  assert.equal(quantiUsi(1), "1 uso");
  assert.equal(quantiUsi(2), "2 usi");
  assert.equal(testoUsi({ usi_per_ricarica: 1, usi_disponibili: 0 }, true), "");
  assert.equal(testoUsi({}, false), "");
  assert.match(testoUsi({ usi_per_ricarica: 2, usi_disponibili: 2 }, false), /^Usi per ricarica: 2\. La ricarica parte dal primo uso/);
  assert.equal(testoUsi({ usi_per_ricarica: 2, usi_disponibili: 1 }, true), "Restano 1 uso di 2 mentre la ricarica scorre.");
  assert.match(testoUsi({ usi_per_ricarica: 2, usi_disponibili: 0 }, true), /^Usi finiti \(2 di 2\)/);
});
