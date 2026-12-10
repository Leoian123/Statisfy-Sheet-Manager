import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// B6 della mappa A001: la barra a occhio della vita viene solo dal server (`vita_pct`, dalle fasce del Master, D506);
// il client non ricopia le fasce né i loro nomi.
const sorgente = readFileSync(new URL("../src/api/scontri.ts", import.meta.url), "utf-8");

test("B6: nessuna copia delle fasce della vita nel client", () => {
  assert.doesNotMatch(sorgente, /PCT_A_PAROLE/);
  assert.doesNotMatch(sorgente, /"Gravemente ferito":\s*\d/);
});

test("B6: la barra a occhio è vita_pct del server, senza ripiego sui nomi delle fasce", () => {
  const corpo = sorgente.slice(sorgente.indexOf("export function vitaPct"), sorgente.indexOf("export function vitaTesto"));
  assert.match(corpo, /return c\.vita_pct \?\? 0;/);
  assert.doesNotMatch(corpo, /stato_vita/);
});
