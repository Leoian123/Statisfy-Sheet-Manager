import { test } from "node:test";
import assert from "node:assert/strict";
import { bozzaTerreno, corpoTerreno, specieNuova, testoSpecie } from "../src/lib/terreni.ts";

const cunicoli = { id: 1, nome: "Cunicoli", descrizione: "", posizione: { piano: { id: 7, nome: "Materiale" }, x: 4.5, y: 7 }, nella_casella: [],
  specie: [{ specie_id: 3, nome: "Goblin minatore", livello_da: 5, livello_a: 7, ogni_s: 3600 }] };

test("D707: un terreno letto e rimandato è lo stesso", () => {
  assert.deepEqual(corpoTerreno(bozzaTerreno(cunicoli)), { nome: "Cunicoli", descrizione: "", posizione: { piano_id: 7, x: 4.5, y: 7 },
    specie: [{ specie_id: 3, livello_da: 5, livello_a: 7, ogni_s: 3600 }] });
});

test("D707: il modulo dice che cosa manca", () => {
  const b = bozzaTerreno(cunicoli);
  assert.match(corpoTerreno(bozzaTerreno()) as string, /nome/);
  assert.match(corpoTerreno({ ...b, x: "" }) as string, /piano con x e y/);
  assert.match(corpoTerreno({ ...b, specie: [specieNuova()] }) as string, /bestiario/);
  assert.match(corpoTerreno({ ...b, specie: [...b.specie, specieNuova(cunicoli.specie[0])] }) as string, /c'è già/);
  assert.match(corpoTerreno({ ...b, specie: [{ ...b.specie[0], a: "2" }] }) as string, /livelli/);
  assert.match(corpoTerreno({ ...b, specie: [{ ...b.specie[0], ogni_s: null }] }) as string, /ogni quanto/);
  const senza = corpoTerreno({ ...b, piano_id: null, x: "", y: "", specie: [{ ...b.specie[0], a: "" }] });
  assert.ok(typeof senza !== "string" && senza.posizione === null && senza.specie[0].livello_a === 5);
});

test("D707: come si legge una specie", () => {
  assert.equal(testoSpecie(cunicoli.specie[0]), "liv. 5–7, una ogni 1 h");
  assert.equal(testoSpecie({ ...cunicoli.specie[0], livello_a: 5 }), "liv. 5, una ogni 1 h");
});
