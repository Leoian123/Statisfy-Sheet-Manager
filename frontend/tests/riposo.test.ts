import { test } from "node:test";
import assert from "node:assert/strict";
import { durataRiposo, righeInneschi, righeRiposo, secondiRiposo, testoDurata } from "../src/lib/riposo.ts";
import { origineStatus } from "../src/lib/status.ts";

test("la durata proposta dal catalogo riempie il modulo nell'unità più grande che la dice intera", () => {
  assert.deepEqual(durataRiposo(8 * 3600), { quanto: "8", unita: "h" });
  assert.deepEqual(durataRiposo(2 * 86400), { quanto: "2", unita: "g" });
  assert.deepEqual(durataRiposo(5400), { quanto: "90", unita: "min" });
  assert.deepEqual(durataRiposo(30), { quanto: "1", unita: "min" });
  assert.equal(secondiRiposo("8", "h"), 28800);
  assert.equal(secondiRiposo("30", "min"), 1800);
  assert.equal(secondiRiposo("", "h"), null);
  assert.equal(secondiRiposo("-2", "h"), null);
  assert.equal(secondiRiposo("abc", "h"), null);
  assert.equal(secondiRiposo("8", "secoli"), null);
  assert.equal(testoDurata(3600), "1 ora");
  assert.equal(testoDurata(28800), "8 ore");
  assert.equal(testoDurata(86400), "1 giorno");
  assert.equal(testoDurata(1800), "30 minuti");
});

test("il messaggio del riposo dice chi non è tornato al massimo, cosa è terminato e cosa è stato tolto", () => {
  const pieno = { name: "Eric", resources: { hp: 1000, mp: 500.2 }, maxes: { hp: 1000, mp: 500.2 }, scaduti: [], tolti: [] };
  assert.deepEqual(righeRiposo(28800, [pieno]), ["Riposo di 8 ore: Eric.", "Tutte le risorse sono al massimo."]);
  const kelvin = { name: "Kelvin", resources: { hp: 361.25, mp: 800 }, maxes: { hp: 2890, mp: 800 }, scaduti: ["Veleno"], tolti: ["Fatica"], a_terra: true };
  assert.deepEqual(righeRiposo(3600, [kelvin, pieno]), [
    "Riposo di 1 ora: Kelvin, Eric.",
    "Non al massimo: Kelvin (HP 361).",
    "Status terminati: Kelvin (Veleno).",
    "Tolti dal riposo: Kelvin (Fatica).",
    "HP a zero: Kelvin.",
  ]);
  assert.deepEqual(righeRiposo(3600, []), ["Riposo di 1 ora: nessuno."]);
});

test("il messaggio del riposo riporta ciò che hanno fatto gli inneschi delle passive (D214)", () => {
  const kelvin = { name: "Kelvin", resources: { hp: 100 }, maxes: { hp: 100 }, scaduti: [], tolti: [],
    registro: ["Carne viva di Kelvin si attiva.", "Kelvin recupera 3 HP. HP 100."] };
  assert.deepEqual(righeRiposo(3600, [kelvin]), [
    "Riposo di 1 ora: Kelvin.",
    "Tutte le risorse sono al massimo.",
    "Kelvin — Carne viva di Kelvin si attiva.",
    "Kelvin — Kelvin recupera 3 HP. HP 100.",
  ]);
  assert.deepEqual(righeInneschi("Eric", undefined), []);
});

test("l'origine di uno status si legge nel tooltip: chi ha usato quale abilità, il Master, il programma", () => {
  assert.equal(origineStatus({ veicolo: "abilita", origine_abilita: "Dardo velenoso", usata_da: "Kelvin" }), "Da «Dardo velenoso», usata da Kelvin");
  assert.equal(origineStatus({ veicolo: "abilita", origine_abilita: "Morso", usata_da: null }), "Da «Morso»");
  assert.equal(origineStatus({ veicolo: "mano" }), "Dato dal Master");
  assert.match(origineStatus({ veicolo: "sistema" }), /^Applicato dal programma/);
  assert.equal(origineStatus({ veicolo: null }), "");
  assert.equal(origineStatus({}), "");
});
