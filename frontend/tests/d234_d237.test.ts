import { test } from "node:test";
import assert from "node:assert/strict";
import { righeTurno } from "../src/lib/riposo.ts";

test("D237: il «Turno successivo» dice per chi i 6 secondi hanno cambiato qualcosa", () => {
  const righe = righeTurno([
    { name: "Lupo grigio A", scaduti: [], pronte: [], scatti: [{ nome: "Veleno", scatti: 1, hp: -1, nascosto: false }] },
    { name: "Kelvin", scaduti: ["Benedizione"], pronte: ["Fendente"], registro: ["Carne viva si attiva."] },
    { name: "Lupo grigio B", scaduti: [], pronte: [] },
  ]);
  assert.deepEqual(righe, [
    "Lupo grigio A: Veleno −1 HP.",
    "Kelvin: Benedizione finito, di nuovo pronte: Fendente.",
    "Kelvin — Carne viva si attiva.",
  ]);
  assert.deepEqual(righeTurno(undefined), []);
});
