import { test } from "node:test";
import assert from "node:assert/strict";
import { chiaveRarita, concedeTesto, conNome, propostaTesto, specieDiNome, specieDiProprio, type SpecieProposta } from "../src/lib/bestiario.ts";

const LUPO: SpecieProposta = { id: 7, nome: "Lupo delle nevi", alias: ["Lupo bianco"], livello_base: 3, rarita: "raro", rarita_nome: "Raro" };
const OMBRA: SpecieProposta = { id: 8, nome: "Ombra", alias: [], livello_base: null, rarita: null, rarita_nome: "" };
const ORSO: SpecieProposta = { id: 9, nome: "Orso", alias: [], livello_base: 12, rarita: null, rarita_nome: "" };
const B = [LUPO, OMBRA, ORSO];
const RIGA = { name: "", count: 2, level: 1, rarity: "comune" };

test("la specie si riconosce dal nome o da un altro nome, senza badare a maiuscole e spazi", () => {
  assert.equal(specieDiNome("  lupo  DELLE nevi ", B)?.id, 7);
  assert.equal(specieDiNome("Lupo bianco", B)?.id, 7);
  assert.equal(specieDiNome("Lupo", B), undefined);
  assert.equal(specieDiNome("", B), undefined);
});

test("D68: scelta la specie, livello di base e rarità arrivano già scritti nella riga", () => {
  assert.deepEqual(conNome(RIGA, "Lupo delle nevi", B), { name: "Lupo delle nevi", count: 2, level: 3, rarity: "raro", creatura_id: 7 });
});

test("D68: una specie senza livello o rarità lascia il campo com'era", () => {
  assert.deepEqual(conNome(RIGA, "Ombra", B), { ...RIGA, name: "Ombra", creatura_id: 8 });
  assert.deepEqual(conNome({ ...RIGA, rarity: "epico" }, "Orso", B), { ...RIGA, name: "Orso", level: 12, rarity: "epico", creatura_id: 9 });
});

test("D68: ciò che il Master cambia dopo resta, finché la specie è la stessa", () => {
  const scelta = conNome(RIGA, "Lupo delle nevi", B);
  const sua = { ...scelta, level: 10, rarity: "epico" };
  assert.deepEqual(conNome(sua, "lupo delle nevi", B), { ...sua, name: "lupo delle nevi" });
  assert.deepEqual(conNome(sua, "Lupo bianco", B), { ...sua, name: "Lupo bianco" });
  // un'altra specie propone di nuovo
  assert.deepEqual(conNome(sua, "Orso", B), { ...sua, name: "Orso", level: 12, creatura_id: 9 });
});

test("un nome che non è di nessuna specie è il nome proprio: la specie resta, livello e rarità non si toccano", () => {
  const sua = { ...conNome(RIGA, "Lupo delle nevi", B), level: 10 };
  const fenrir = conNome(sua, "Fenrir", B);
  assert.deepEqual(fenrir, { ...sua, name: "Fenrir", creatura_id: 7 });
  assert.equal(specieDiProprio(fenrir, B)?.id, 7, "accanto al nome proprio si vede la specie");
  assert.equal(specieDiProprio(sua, B), undefined, "il nome è già quello della specie");
  assert.equal(specieDiProprio(conNome(sua, "Lupo bianco", B), B), undefined, "o un suo altro nome");
  // staccata dalla specie, un nome che non è di nessuna resta senza
  assert.deepEqual(conNome({ ...fenrir, creatura_id: null }, "Fenrir il grigio", B), { ...fenrir, name: "Fenrir il grigio", creatura_id: null });
  assert.equal(specieDiProprio({ ...RIGA, name: "Bandito" }, B), undefined);
  assert.deepEqual(conNome(RIGA, "Bandito", B), { ...RIGA, name: "Bandito", creatura_id: null });
});

test("che cosa propone una specie, in breve", () => {
  assert.equal(propostaTesto(LUPO), "Lv 3 · Raro");
  assert.equal(propostaTesto(ORSO), "Lv 12");
  assert.equal(propostaTesto(OMBRA), "");
});

test("la rarità di una bozza di prima diventa la chiave", () => {
  const scala = [{ chiave: "comune", nome: "Comune" }, { chiave: "non_comune", nome: "Non comune" }];
  assert.equal(chiaveRarita("Non Comune", scala), "non_comune");
  assert.equal(chiaveRarita("non_comune", scala), "non_comune");
  assert.equal(chiaveRarita("Boh", scala), "Boh");
});

test("D546: la riga dell'incontro dice che cosa la specie concede ai suoi esemplari", () => {
  const fiamma: SpecieProposta = { ...OMBRA, id: 10, nome: "Fiamma minore", concede: [
    { oggetto_id: 1, nome: "Soffio di cenere", tipo: "abilita" }, { oggetto_id: 2, nome: "Morso", tipo: "abilita" },
    { oggetto_id: 3, nome: "Pelle di brace", tipo: "status" }] };
  assert.equal(concedeTesto(fiamma), "Abilità: Soffio di cenere, Morso · Status: Pelle di brace");
  assert.equal(concedeTesto({ ...OMBRA, concede: [] }), "");
});
