import { test } from "node:test";
import assert from "node:assert/strict";
import { chiaveUso, combinabile, gradoDi, nodiDi, nodiPredefiniti, nomeDiUso, nomeNodo, paradigmaDaMostrare, paradigmaTesto, toccaNodo } from "../src/lib/paradigma.ts";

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

test("D62: due istanze della stessa abilità non sono una combinazione, e il loro grado si conta una volta", () => {
  // Spada con due istanze (X e V): all'uso vale X, su qualunque delle due. Il server manda già quel grado su entrambe.
  const ist = (id: number, n: number, gradoIstanza: number) =>
    ({ id, abilita_id: 100, nome: "Spada", parent_id: null, profondita: 0, grado: 10, grado_istanza: gradoIstanza, istanze: 2,
       istanza_n: n, x: 10, padroneggiato: true });
  const due: Alberi = [{ sfera_id: null, sfera: null, radice_id: 1, predefinito: [2], complessivo: 10, nodi: [ist(1, 1, 10), ist(2, 2, 5)] }];
  assert.equal(gradoDi(due[0], []), 10);
  assert.equal(gradoDi(due[0], [1, 2]), 10);
  assert.equal(combinabile(due[0], [2], due[0].nodi[0]), true);
  assert.deepEqual(due[0].nodi.map(nomeNodo), ["Spada (1ª)", "Spada (2ª)"]);
  assert.deepEqual(paradigmaTesto(due, [1, 2]), ["Spada (grado 10)"]);
  assert.equal(nomeNodo(spada[0].nodi[0]), "Spada");
});

test("D86: ricarica e usi si leggono con la chiave dell'abilità, la stessa per tutte le sue istanze", () => {
  const abilita = [
    { id: "ist:1", uso: "voce:40", nome: "Dardo Arcano (1ª istanza)", tipo: "incantesimo" },
    { id: "ist:2", uso: "voce:40", nome: "Dardo Arcano (2ª istanza)", tipo: "incantesimo" },
    { id: "spec:9", uso: "spec:9", nome: "Dardo Arcano (1ª istanza): specializzazione del ciclo 1", tipo: "passiva" },
    { id: "ist:5", uso: "voce:41", nome: "Spada (personale)", tipo: "skill" },
    { id: "Attacco", nome: "Attacco", tipo: "attacco" },
  ];
  assert.deepEqual(abilita.map(chiaveUso), ["voce:40", "voce:40", "spec:9", "voce:41", "Attacco"]);
  const cooldown: Record<string, number> = { "voce:40": 2 };
  assert.deepEqual(abilita.slice(0, 2).map((a) => cooldown[chiaveUso(a)]), [2, 2]);  // in ricarica tutte e due
  assert.equal(nomeDiUso(abilita, "voce:40"), "Dardo Arcano");
  assert.equal(nomeDiUso(abilita, "voce:41"), "Spada");
  assert.equal(nomeDiUso(abilita, "Attacco"), "Attacco");
  assert.equal(nomeDiUso(abilita, "voce:99"), "voce:99");  // un'abilità che il combattente non ha più
});
