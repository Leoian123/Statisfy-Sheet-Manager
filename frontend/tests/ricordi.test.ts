// D587, D588: i ricordi in ordine per mostrarli (src/lib/ricordi.ts)
import { test } from "node:test";
import assert from "node:assert/strict";
import type { Ricordo } from "../src/api/ricordi.ts";
import { daDove, daMostrare, diPrima, raggruppa } from "../src/lib/ricordi.ts";

const r = (id: number, altro: Partial<Ricordo> = {}): Ricordo => ({
  id, su: { tipo: "npc", id: 4 }, nome: "Merrow", campo: "vita", campo_nome: "Vita", grado: 2, testo: "Ferito", ora: id,
  vista_fino: id, fonte: "scontro", come: "in uno scontro", scontro: null, da: null, ...altro,
});

test("D587: per cosa e per campo, il più recente davanti e i vecchi dopo", () => {
  const g = raggruppa([r(3, { testo: "Illeso" }), r(2), r(1, { campo: "", campo_nome: "Chi è", testo: "" })]);
  assert.equal(g.length, 1);
  assert.deepEqual(g[0].voci.map((v) => v.campo), ["", "vita"]);
  assert.equal(g[0].voci[1].ultimo.testo, "Illeso");
  assert.deepEqual(g[0].voci[1].prima.map((x) => x.testo), ["Ferito"]);
});

test("D588: il gruppo ha l'ultimo nome, e i ricordi di prima tengono il loro", () => {
  const g = raggruppa([r(2, { nome: "Diapason" }), r(1, { nome: "????" })]);
  assert.equal(g[0].nome, "Diapason");
  assert.equal(g[0].voci[0].prima[0].nome, "????");
});

test("D587: ciò che non c'è più resta, sotto il suo nome", () => {
  assert.deepEqual(raggruppa([r(1, { su: null }), r(2, { su: null, nome: "Orsino" })]).map((x) => x.nome), ["Merrow", "Orsino"]);
});

test("D587: dice da dove viene", () => {
  assert.equal(daDove(r(1, { scontro: "Agguato" })), "in uno scontro (Agguato)");
  assert.equal(daDove(r(1, { come: "saputo da un altro", da: "Orsino" })), "saputo da un altro: Orsino");
});

test("D587: «Chi è» si mostra da solo; il nome di prima sta fra i ricordi vecchi", () => {
  const chi = { campo: "", campo_nome: "Chi è", testo: "" };
  assert.deepEqual(daMostrare(raggruppa([r(1, chi)])[0]).map((v) => v.campo), [""]);
  const g = raggruppa([r(4, { ...chi, nome: "Diapason" }), r(3), r(2, { testo: "Illeso" }), r(1, { ...chi, nome: "????" })])[0];
  assert.deepEqual(daMostrare(g).map((v) => v.campo), ["vita"]);
  assert.deepEqual(diPrima(g).map((x) => x.r.id), [2, 1]);
});
