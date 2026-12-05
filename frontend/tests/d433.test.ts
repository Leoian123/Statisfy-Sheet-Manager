import { test } from "node:test";
import assert from "node:assert/strict";
import type { CombatAbility, Combatant, ParadigmTree, Waiting } from "../src/api/scontri.ts";
import { gradoScelto, puoFrazionare, titoloAttesa } from "../src/lib/lancio.ts";
import { gradoDi } from "../src/lib/paradigma.ts";

const mago = (frazionamento?: boolean) => ({ id: "pg:1", nome: "Kelvin", frazionamento }) as unknown as Combatant;
const dardo = { id: "ist:9", nome: "Dardo arcano", tipo: "incantesimo" } as unknown as CombatAbility;
const spada = { id: "ist:3", nome: "Fendente", tipo: "skill" } as unknown as CombatAbility;

test("D437: il grado di lancio si sceglie solo con il frazionamento e solo per un incantesimo", () => {
  assert.equal(puoFrazionare(mago(), dardo), false);
  assert.equal(puoFrazionare(mago(true), dardo), true);
  assert.equal(puoFrazionare(mago(true), spada), false);
  assert.equal(gradoScelto(mago(true), dardo, "3"), 3);
  assert.equal(gradoScelto(mago(true), dardo, ""), null);          // vuoto = il grado pieno
  assert.equal(gradoScelto(mago(true), dardo, "0"), null);
  assert.equal(gradoScelto(mago(true), dardo, "2.5"), null);
  assert.equal(gradoScelto(mago(), dardo, "3"), null);              // senza la capacità non si manda
});

test("D433: il lancio lungo in attesa dice che l'effetto arriva alla fine e si può interrompere", () => {
  const lancio: Waiting = { id: "c1", tipo: "canalizzazione", abilita: "ist:9", lancio: true, turni: 1, tempo_lancio: 2 };
  assert.match(titoloAttesa(lancio), /Sta lanciando \(2 turni\).*alla fine.*interrompere/);
  assert.equal(titoloAttesa({ id: "c2", tipo: "canalizzazione", abilita: "x" }), "Canalizzazione: si può interrompere");
  assert.equal(titoloAttesa({ id: "b", tipo: "bomba", abilita: "x" }), "Esplode quando scade");
});

test("D428: il grado dell'albero è quello con cui il nodo agisce, ereditato; i fratelli non si sommano", () => {
  const nodo = (id: number, abilita_id: number, grado: number, grado_agito?: number) =>
    ({ id, abilita_id, nome: `n${id}`, parent_id: null, profondita: 0, grado, x: 10, padroneggiato: grado >= 10, grado_agito });
  const t: ParadigmTree = { sfera_id: null, sfera: null, radice_id: 1, predefinito: [2], complessivo: 0,
    nodi: [nodo(1, 1, 10, 10), nodo(2, 2, 1, 10), nodo(3, 3, 10, 20), nodo(4, 4, 10, 20)] };
  assert.equal(gradoDi(t, [2]), 10);       // Spada X + Iaido I → X
  assert.equal(gradoDi(t, [3]), 20);       // Spada X + Iaido X → XX
  assert.equal(gradoDi(t, [3, 4]), 20);    // due rami a X: non si sommano fra loro
  const vecchio: ParadigmTree = { ...t, nodi: [nodo(1, 1, 10), nodo(5, 5, 10)] };
  assert.equal(gradoDi(vecchio, [1, 5]), 20);  // senza grado_agito: la somma di prima
});
