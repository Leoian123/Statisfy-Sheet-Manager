// D589, D590: le personalità di un PNG, come le legge la scheda del Master.
import { test } from "node:test";
import assert from "node:assert/strict";
import { nomiDi, note, rigaPersonalita, senzaCorpo, type Personalita } from "../src/lib/personalita.ts";

const P: Personalita = {
  corpo: { id: 4, nome: "Robin Rassolf" }, in_scena_id: 9,
  tutte: [{ id: 4, nome: "Robin Rassolf" }, { id: 9, nome: "Diapason" }, { id: 12, nome: "Il Palmo" }],
  sanno: [{ pg_id: 1, npc_ids: [4, 9] }],
};

test("ha il corpo una personalità sola; le altre dicono di chi sono", () => {
  assert.equal(senzaCorpo({ id: 4, personalita: P }), false);
  assert.equal(senzaCorpo({ id: 9, personalita: P }), true);
  assert.equal(senzaCorpo({ id: 5, personalita: null }), false);
  assert.equal(rigaPersonalita({ id: 4, personalita: P }), "3 personalità");
  assert.equal(rigaPersonalita({ id: 9, personalita: P }), "personalità di Robin Rassolf");
  assert.equal(rigaPersonalita({ id: 5, personalita: null }), "");
});

test("ciò che un PG sa vale per lui, e solo per le personalità che gli sono state rivelate", () => {
  assert.deepEqual(note(P, 1), [4, 9]);
  assert.deepEqual(note(P, 2), []);
  assert.equal(nomiDi(P, [4, 9]), "Robin Rassolf e Diapason");
  assert.equal(nomiDi(P, [4, 9, 12]), "Robin Rassolf, Diapason e Il Palmo");
});
