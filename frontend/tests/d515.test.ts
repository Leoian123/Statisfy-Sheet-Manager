// D515, blocco 2: le funzioni pure dell'editor delle concessioni di una fonte del mondo e di «Proponi un ramo».
import { test } from "node:test";
import assert from "node:assert/strict";
import type { ContenutoRamo } from "../src/api/fonti.ts";
import type { Concedibili } from "../src/api/titoli.ts";
import { erroreRamo, madriDelRamo } from "../src/lib/fonti.ts";
import { NOMI_STATO } from "../src/lib/titoli.ts";

const cat: Concedibili = {
  abilita: [
    { id: 3, nome: "Spada", tipo: "skill", x: 10, archiviata: false },
    { id: 1, nome: "Forgia", tipo: "skill", x: 10, archiviata: false },
    { id: 2, nome: "Vecchia", tipo: "skill", x: 10, archiviata: true },
    { id: 4, nome: "Pelle dura", tipo: "passiva", x: 10, archiviata: false },
  ],
  status: [],
};

const ramo = (p: Partial<ContenutoRamo> = {}): ContenutoRamo => ({
  nome: "Forgia: Tempra nel gelo", descrizione: "", deriva_da_id: 1, categoria_id: null,
  fonte: { tipo: "possedimento", id: 7 }, concessione: { vincolata: false, grado: null, vale_se: "vive", limite_consegne: null }, ...p,
});

test("un ramo deriva solo da una skill non archiviata, in ordine di nome", () => {
  assert.deepEqual(madriDelRamo(cat).map((m) => m.nome), ["Forgia", "Spada"]);
});

test("il ramo si propone con un nome e un grado intero", () => {
  assert.equal(erroreRamo(ramo()), "");
  assert.match(erroreRamo(ramo({ nome: " x " })), /nome/);
  assert.match(erroreRamo(ramo({ concessione: { vincolata: false, grado: 0, vale_se: null, limite_consegne: null } })), /grado/);
});

test("un luogo vale per chi ci vive o per chi ci si trova", () => {
  assert.equal(NOMI_STATO.vive, "a chi ci vive");
  assert.equal(NOMI_STATO.si_trova, "a chi ci si trova");
});
