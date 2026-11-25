import { test } from "node:test";
import assert from "node:assert/strict";
import { combinabile, gradoDi, nodiDi, nodiPredefiniti, paradigmaDaMostrare, paradigmaTesto, toccaNodo } from "../src/lib/paradigma.ts";

type Alberi = Parameters<typeof toccaNodo>[0];
const nodo = (id: number, nome: string, grado: number, parent_id: number | null = null, x = 10) =>
  ({ id, abilita_id: 100 + id, nome, parent_id, profondita: parent_id ? 1 : 0, grado, x, padroneggiato: grado >= x });

// Spada X con due rami: Iaido X (padroneggiato) e Scherma IV
const spada: Alberi = [{ sfera_id: null, sfera: null, radice_id: 1, predefinito: [1], complessivo: 24,
  nodi: [nodo(1, "Spada", 10), nodo(2, "Spada: Iaido", 10, 1), nodo(3, "Spada: Scherma", 4, 1)] }];
// Un incantesimo di due sfere: Vis studiata (radice III), Aqua mai studiata
const dardo: Alberi = [
  { sfera_id: 7, sfera: "Vis", radice_id: 20, predefinito: [20], complessivo: 3, nodi: [nodo(20, "Vis", 3)] },
  { sfera_id: 8, sfera: "Aqua", radice_id: null, predefinito: [], complessivo: 0, nodi: [] },
];

test("senza scelta valgono i predefiniti: la radice dell'albero", () => {
  assert.deepEqual(nodiPredefiniti(spada), [1]);
  assert.deepEqual(nodiDi(spada[0], []), [1]);
  assert.equal(gradoDi(spada[0], []), 10);
  assert.deepEqual(nodiPredefiniti(dardo), [20]);
  assert.deepEqual(nodiPredefiniti(undefined), []);
});

test("due nodi padroneggiati si combinano e i gradi si sommano", () => {
  assert.equal(combinabile(spada[0], [], spada[0].nodi[1]), true);
  const scelti = toccaNodo(spada, [], 2);
  assert.deepEqual(scelti, [1, 2]);
  assert.equal(gradoDi(spada[0], scelti), 20);
});

test("un nodo non padroneggiato non si combina: prende il posto di quello scelto", () => {
  assert.equal(combinabile(spada[0], [], spada[0].nodi[2]), false);
  const scelti = toccaNodo(spada, [], 3);
  assert.deepEqual(scelti, [3]);
  assert.equal(gradoDi(spada[0], scelti), 4);
  // e da lì un nodo padroneggiato non si aggiunge: quello scelto non lo è
  assert.deepEqual(toccaNodo(spada, scelti, 2), [2]);
});

test("togliere l'ultimo nodo scelto riporta al predefinito", () => {
  assert.deepEqual(toccaNodo(spada, [2], 2), [1]);
  assert.deepEqual(toccaNodo(spada, [1, 2], 1), [2]);
});

test("gli alberi di un incantesimo sono indipendenti; una sfera non studiata vale grado 0", () => {
  assert.equal(gradoDi(dardo[1], [20]), 0);
  assert.deepEqual(toccaNodo(dardo, [20], 20), [20]);
  assert.deepEqual(paradigmaTesto(dardo, []), ["Vis: Vis (grado 3)", "Aqua: non studiata (grado 0)"]);
});

test("quando c'è qualcosa da mostrare", () => {
  assert.equal(paradigmaDaMostrare(dardo), true);
  assert.equal(paradigmaDaMostrare(spada), true);
  // una skill senza rami: non c'è nulla da scegliere
  assert.equal(paradigmaDaMostrare([{ ...spada[0], nodi: [spada[0].nodi[0]] }]), false);
  assert.equal(paradigmaDaMostrare(undefined), false);
  assert.deepEqual(paradigmaTesto(spada, [1, 2]), ["Spada + Spada: Iaido (grado 20)"]);
});
