import { test } from "node:test";
import assert from "node:assert/strict";
import { alterna, chiaveEntita, latoProposto, serveBersaglio, testoStima } from "../src/lib/gesto.ts";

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
