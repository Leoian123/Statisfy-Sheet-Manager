import { test } from "node:test";
import assert from "node:assert/strict";
import { esitoTesto, rigaCalcolo } from "../src/lib/calcoloTiro.ts";

const base = { natural: 68, mods: [{ kind: "Oggetto", name: "Kit da Scasso", mod: 2, text: "" }], total: 70, soglia: 45,
  rettifiche: [], totale_finale: 70, soglia_finale: 45, esito: { riuscito: true, margine: 25 } } as never;

test("la riga del calcolo con soglia ed esito", () => {
  assert.equal(rigaCalcolo(base), "d100 68 + Kit da Scasso 2 = 70 → soglia 45: riuscito di 25");
});

test("senza soglia decide il Master; un malus si scrive con il meno", () => {
  const r = { ...(base as object), mods: [{ kind: "Derivata", name: "Furtività", mod: -3, text: "" }], total: 65, soglia: null,
    soglia_finale: null, totale_finale: 65, esito: null } as never;
  assert.equal(rigaCalcolo(r), "d100 68 − Furtività 3 = 65 → decide il Master");
});

test("le rettifiche del Master seguono il calcolo di allora", () => {
  const r = { ...(base as object), rettifiche: [{ id: 1, mod: -10, soglia: 70, motivo: "Serratura nanica", at: "" }],
    totale_finale: 60, soglia_finale: 70, esito: { riuscito: false, margine: 10 } } as never;
  assert.equal(rigaCalcolo(r), "d100 68 + Kit da Scasso 2 = 70 − Master 10 = 60 → soglia 70 (era 45): fallito di 10");
  assert.equal(esitoTesto({ riuscito: true, margine: 0 }), "riuscito esatto");
});
