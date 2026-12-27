import { test } from "node:test";
import assert from "node:assert/strict";
import { alterna, chiaveEntita, copieDaScegliere, nomeCopia, latoProposto, serveBersaglio, testoFascia, testoStima } from "../src/lib/gesto.ts";

test("D224: il lato proposto segue l'abilità; per «qualsiasi» un PG sta con chi agisce", () => {
  assert.equal(latoProposto("creatura", "nemico"), "nemico");
  assert.equal(latoProposto("pg", "nemico"), "nemico");
  assert.equal(latoProposto("npc", "alleato"), "alleato");
  assert.equal(latoProposto("pg", "qualsiasi"), "alleato");
  assert.equal(latoProposto("voce", "qualsiasi"), "nemico");
  assert.equal(serveBersaglio("se"), false);
  assert.equal(serveBersaglio("alleato"), true);
});

test("D224: più bersagli, ognuno una volta sola", () => {
  let s = alterna([], { tipo: "pg", id: 2 });
  s = alterna(s, { tipo: "creatura", id: 7 });
  s = alterna(s, { tipo: "voce", nome: "Golem" });
  assert.deepEqual(s.map(chiaveEntita), ["pg:2", "creatura:7", "voce"]);
  s = alterna(s, { tipo: "pg", id: 2 });
  assert.deepEqual(s.map(chiaveEntita), ["creatura:7", "voce"]);
});

test("la stima di un bersaglio si legge come intervallo", () => {
  assert.equal(testoStima({ danno: [120, 180] }), "120–180 danno");
  assert.equal(testoStima({ cura: [40, 40], scudo: [0, 10] }), "40 cura, 0–10 scudo");
  assert.equal(testoStima({}), "");
});

test("prova al tavolo: con un limite il bersaglio nuovo prende il posto del più vecchio", () => {
  let s = alterna([], { tipo: "pg", id: 2 }, 1);
  s = alterna(s, { tipo: "pg", id: 3 }, 1);
  assert.deepEqual(s.map(chiaveEntita), ["pg:3"]);
  s = alterna(s, { tipo: "pg", id: 4 }, 2);
  s = alterna(s, { tipo: "pg", id: 5 }, 2);
  assert.deepEqual(s.map(chiaveEntita), ["pg:4", "pg:5"]);
  assert.equal(alterna(s, { tipo: "pg", id: 6 }, null).length, 3);
});

test("D243: il livello plausibile si legge come fascia", () => {
  assert.equal(testoFascia([60, 119]), "Lv 60–119");
  assert.equal(testoFascia([500, null]), "Lv 500+");
});

test("D714: un'abilità su un oggetto non chiede un bersaglio, e l'oggetto che si usa non è fra le scelte", () => {
  assert.equal(serveBersaglio("oggetto"), false);
  assert.deepEqual(copieDaScegliere([{ id: 3 }, { id: 4 }], "ogg:3"), [{ id: 4 }]);
  assert.equal(copieDaScegliere([{ id: 3 }, { id: 4 }], "ist:3").length, 2);
});

test("D715: due copie uguali si distinguono, e di una pila si dice che se ne prende una", () => {
  assert.equal(nomeCopia({ id: 7, nome: "Corona", quantita: 1 }), "Corona · n. 7");
  assert.equal(nomeCopia({ id: 8, nome: "Corona", quantita: 3 }), "Corona ×3 (ne prende una) · n. 8");
});
