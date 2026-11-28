import { test } from "node:test";
import assert from "node:assert/strict";
import { alternativeDa, antenati, genitoriPossibili, percorso, requisitiTesto, slotTesto } from "../src/lib/oggetti.ts";
import type { CategoriaOggetto, DefinizioneOggetto } from "../src/api/oggetti.ts";

const cat = (id: number, nome: string, genitori: number[] = []): CategoriaOggetto =>
  ({ id, nome, descrizione: "", alias: [], genitori, figli: 0, oggetti: 0, archiviata: false });
// Equipaggiamento → Armi → {Armi magiche}; Reliquie; «Armi leggendarie» sotto Armi e Reliquie (D160)
const C = [cat(1, "Equipaggiamento"), cat(2, "Armi", [1]), cat(3, "Armi magiche", [2]), cat(4, "Reliquie"), cat(5, "Armi leggendarie", [2, 4])];

test("una categoria con più genitori ha come antenati tutte le vie, contate una volta (D160)", () => {
  assert.deepEqual([...antenati(5, C)].sort(), [1, 2, 4]);
  assert.deepEqual([...antenati(1, C)], []);
});

test("fra i genitori possibili non ci sono la categoria stessa né le sue discendenti (niente cicli)", () => {
  assert.deepEqual(genitoriPossibili(2, C).map((c) => c.id), [1, 4]);
  assert.equal(genitoriPossibili(null, C).length, C.length);
});

test("il percorso segue il primo genitore fino alla radice", () => {
  assert.equal(percorso(3, C), "Equipaggiamento › Armi › Armi magiche");
  assert.equal(percorso(4, C), "Reliquie");
});

test("gli slot sono alternative di insiemi: due mani è un'alternativa di due slot, l'anello due alternative", () => {
  const defs = [{ key: "manoPrincipale" as const, label: "Mano principale", side: "bottom" as const },
    { key: "manoSecondaria" as const, label: "Mano secondaria", side: "bottom" as const }];
  assert.equal(slotTesto([["manoPrincipale", "manoSecondaria"]], defs), "Mano principale + Mano secondaria");
  assert.equal(slotTesto([["anello1"], ["anello2"]]), "anello1 oppure anello2");
  assert.deepEqual(alternativeDa([["testa"], [], ["collo"]]), [["testa"], ["collo"]]);
});

test("i requisiti si leggono per codice, col livello prima", () => {
  const o = { livello_richiesto: 70, requisiti: [{ statistica_id: 2, codice: "DEX", valore: 300 }] } as DefinizioneOggetto;
  assert.equal(requisitiTesto(o), "Livello 70 · DEX 300");
  assert.equal(requisitiTesto({ livello_richiesto: null, requisiti: [] } as unknown as DefinizioneOggetto), "");
});
