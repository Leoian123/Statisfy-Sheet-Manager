import { test } from "node:test";
import assert from "node:assert/strict";
import type { Devozione } from "../src/api/devozione.ts";
import type { Concessione } from "../src/api/titoli.ts";
import { cosaDa, motivoNonDevoto } from "../src/lib/devozione.ts";

const conc = (testo: string): Concessione => ({
  id: 1, fonte_id: 7, oggetto_id: 9, oggetto: "Cura", oggetto_tipo: "abilita", oggetto_sottotipo: "miracolo", archiviato: false,
  vincolata: true, parametri: null, modificatori: [], testo,
});
const luxor: Devozione = {
  id: 1, dio_id: 7, nome: "Luxor", epiteto: "Il Padre Luminoso", dominio: "Luce", archiviato: false, acquisito_at: "",
  statistiche: [{ id: 1, statistica_id: 3, nome: "Saggezza", codice: "WIS", valore: 6, vincolata: true, testo: "" }],
  concessioni: [conc("Cura (miracolo) al grado 2 · finché ha la fonte")],
};

test("D137: un dio si sceglie se non è archiviato e se il portatore non gli è già devoto", () => {
  assert.equal(motivoNonDevoto({ id: 8, nome: "Solaria", archiviata: false }, [luxor]), "");
  assert.equal(motivoNonDevoto({ id: 7, nome: "Luxor", archiviata: false }, [luxor]), "È già suo devoto.");
  assert.match(motivoNonDevoto({ id: 9, nome: "Vecchio", archiviata: true }, undefined), /Archiviato/);
});

test("D137: ciò che il dio dà si legge come per ogni fonte: le statistiche, poi le concessioni", () => {
  assert.deepEqual(cosaDa(luxor), ["WIS +6", "Cura (miracolo) al grado 2 · finché ha la fonte"]);
});
