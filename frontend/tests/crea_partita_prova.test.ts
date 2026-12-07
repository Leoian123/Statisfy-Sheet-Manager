import { test } from "node:test";
import assert from "node:assert/strict";
import { ricevi } from "../src/lib/classi.ts";

// Partita di prova del 5 dicembre: ciò che la classe concede, nella lingua di chi crea il PG.
test("ricevi: toglie «× 1» e «una volta, e resta», il caso normale", () => {
  assert.equal(ricevi("Mazza Benedetta (oggetto) × 1 · una volta, e resta", "Chierico"), "Mazza Benedetta (oggetto)");
  assert.equal(ricevi("Cura Minore (miracolo) al grado 1 · una volta, e resta", "Chierico"), "Cura Minore (miracolo) al grado 1");
});

test("ricevi: «finché ha la fonte» diventa «finché sei <classe>»", () => {
  assert.equal(ricevi("Incantatore (passiva) · finché ha la fonte", "Mago"), "Incantatore (passiva) · finché sei Mago");
});

test("ricevi: le quantità maggiori di uno restano", () => {
  assert.equal(ricevi("Pozione (oggetto) × 3 · una volta, e resta", "Ladro"), "Pozione (oggetto) × 3");
});
