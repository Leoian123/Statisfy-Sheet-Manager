// D427: i numeri della scala di una specie, mostrati nel Bestiario (lib/catalogo.ts, `testoScala`).
import { test } from "node:test";
import assert from "node:assert/strict";
import { testoScala } from "../src/lib/catalogo.ts";

test("la scala di una specie scritta per intero non dice nulla in più", () => {
  const t = testoScala({ livello: 3, rarita: "raro", taglia: "Normale", vita: 300, danno: 84, arma: [67, 101], dalla_regola: [] });
  assert.equal(t, "Dalla scala: Vita 300 · Danno 84 (arma 67–101)");
});

test("ciò che la specie non scrive si dice, con il valore che vale", () => {
  const t = testoScala({ livello: 0, rarita: "comune", taglia: "Normale", vita: 40, danno: 10, arma: [8, 12], dalla_regola: ["livello", "rarita", "taglia"] });
  assert.match(t, /non scritti: livello 0, rarità comune, normale$/);
});
