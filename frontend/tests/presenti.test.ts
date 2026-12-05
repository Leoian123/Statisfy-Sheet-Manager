import { test } from "node:test";
import assert from "node:assert/strict";
import { posizioni, scartoBreve, testoContatto } from "../src/lib/presenti.ts";

test("lo scarto dalla frontiera a parole brevi", () => {
  assert.equal(scartoBreve(0), "—");
  assert.equal(scartoBreve(30), "—");
  assert.equal(scartoBreve(90061), "+1 g 1 h");
  assert.equal(scartoBreve(2400), "+40 min");
  assert.equal(scartoBreve(-7200), "−2 h");
  assert.equal(scartoBreve(null), "");
});

test("i presenti sullo stesso asse: tutti uguali al centro, altrimenti fra il più indietro e il più avanti", () => {
  assert.equal(posizioni([5, 5, 5])(5), 50);
  const p = posizioni([100, 200, 300]);
  assert.equal(p(100), 0);
  assert.equal(p(200), 50);
  assert.equal(p(300), 100);
});

test("un contatto in una riga", () => {
  assert.equal(testoContatto({ pg: { nome: "Eric" }, altro: { nome: "Kelvin" }, entita: { nome: "Fra' Teodoro" },
    calendario: { presente: "giorno 100", presente_altro: "giorno 101" } }),
  "Eric (giorno 100) su Fra' Teodoro, già vissuto da Kelvin fino a giorno 101");
});

test("D481: il contatto da una lettura dice che ha solo guardato", () => {
  assert.equal(testoContatto({ pg: { nome: "Eric" }, altro: { nome: "Kelvin" }, entita: { nome: "Valeria" }, modo: "lettura",
    calendario: { presente: "giorno 100", presente_altro: "giorno 101" } }),
  "Eric (giorno 100) guarda Valeria, già vissuto da Kelvin fino a giorno 101");
});
