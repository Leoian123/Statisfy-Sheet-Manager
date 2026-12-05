import { test } from "node:test";
import assert from "node:assert/strict";
import { sogliaFuoriOrdine } from "../src/lib/fasce.ts";

test("D449: le soglie delle fasce salgono lungo la scala; l'ultima non ha soglia", () => {
  const f = (minore: number, moderato: number) => [
    { chiave: "minore", soglia: minore }, { chiave: "moderato", soglia: moderato }, { chiave: "catastrofico", soglia: null },
  ];
  assert.equal(sogliaFuoriOrdine(f(8, 15)), null);
  assert.equal(sogliaFuoriOrdine(f(8, 8)), null);
  assert.match(sogliaFuoriOrdine(f(16, 15)) ?? "", /moderato non può stare sotto la fascia minore/);
});
