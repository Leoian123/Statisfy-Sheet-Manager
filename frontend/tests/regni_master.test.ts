import { test } from "node:test";
import assert from "node:assert/strict";
import { secondiAnno } from "../src/lib/vocabolari.ts";
import {
  erroreQuote, ordinaAvvisiRegni, secondiLunghi, testoDurata, testoEvento, testoModificatore, unitaLunga,
} from "../src/lib/regniMaster.ts";
import type { AvvisoRegno } from "../src/api/regni.ts";

const G = 86400;

test("D300, D315: un mandato di 7 anni sono 7 anni da 360 giorni, e si rilegge come 7 anni", () => {
  assert.equal(secondiAnno(), 360 * G);
  assert.equal(secondiLunghi("7", "a"), 7 * 360 * G);
  assert.deepEqual(unitaLunga(7 * 360 * G), { quanto: "7", unita: "a" });
  assert.deepEqual(unitaLunga(30 * G), { quanto: "30", unita: "g" });
  assert.equal(testoDurata(7 * secondiAnno()), "7 anni");
  assert.equal(testoDurata(secondiAnno()), "1 anno");
  assert.equal(testoDurata(null), "a vita");
  assert.equal(secondiLunghi("", "a"), null);
  assert.equal(secondiLunghi("0", "g"), undefined);
  assert.equal(secondiLunghi("1,5", "g"), 1.5 * G);
});

test("D289, D314: le quote dei popoli e dei culti, una per chi, da 1 a 100, al più 100 in tutto", () => {
  assert.equal(erroreQuote([{ id: 1, quota: "60" }, { id: 2, quota: "40" }], "Popolo"), "");
  assert.equal(erroreQuote([], "Culto"), "");
  assert.match(erroreQuote([{ id: 1, quota: "60" }, { id: 2, quota: "50" }], "Popolo"), /110/);
  assert.match(erroreQuote([{ id: 1, quota: "60" }, { id: 1, quota: "10" }], "Culto"), /Culto 2: compare già/);
  assert.match(erroreQuote([{ id: null, quota: "10" }], "Popolo"), /scegli/);
  assert.match(erroreQuote([{ id: 3, quota: "0" }], "Popolo"), /da 1 a 100/);
  assert.match(erroreQuote([{ id: 3, quota: "2.5" }], "Popolo"), /da 1 a 100/);
});

test("D296, D301: la storia si legge come al tavolo (passaggi di mano, insediamenti, registrazioni)", () => {
  assert.equal(testoEvento({ genere: "passaggio", da: "Valeria", a: "Qadesh", dati: { possedimento: "Tilea" }, nota: "conquista" }),
    "Tilea: Valeria → Qadesh — conquista");
  assert.equal(testoEvento({ genere: "passaggio", da: "Valeria", a: "", dati: { possedimento: "Tilea" }, nota: "" }), "Tilea: Valeria → terra di nessuno");
  assert.equal(testoEvento({ genere: "insediamento", da: "", a: "Aldric", dati: { seggio: "Re" }, nota: "" }), "«Re»: siede Aldric");
  assert.equal(testoEvento({ genere: "insediamento", da: "Aldric", a: "Mira", dati: { seggio: "Re" }, nota: "usurpazione" }),
    "«Re»: siede Mira (prima Aldric) — usurpazione");
  assert.equal(testoEvento({ genere: "insediamento", da: "Aldric", a: "", dati: { seggio: "Re" }, nota: "" }), "«Re» resta vuoto (prima Aldric)");
  assert.equal(testoEvento({ genere: "insediamento", da: "Aldric", a: "Aldric", dati: { seggio: "Re", rinnovo: true }, nota: "" }), "«Re»: mandato rinnovato a Aldric");
  assert.equal(testoEvento({ genere: "registrazione", da: "Barone", a: "Valeria", dati: { testo: "tributo", scatti: 2, dovuto: { totale: 20, misura: "Grano" } }, nota: "" }),
    "Registrato: tributo (2 volte) · Barone deve a Valeria 20 Grano");
});

test("D290: un modificatore della forma di governo si legge con il segno e la percentuale", () => {
  assert.equal(testoModificatore({ misura: "Ricchezza", tipo: "somma", valore: 5 }), "+5 Ricchezza");
  assert.equal(testoModificatore({ misura: "Ordine", tipo: "aumenta", valore: -10 }), "−10% Ordine");
});

test("D301, D302: prima gli avvisi che chiedono una successione, poi gli inneschi, poi le relazioni", () => {
  const a = (tipo: AvvisoRegno["tipo"]): AvvisoRegno => ({ tipo, regno_id: 1, testo: tipo });
  assert.deepEqual(ordinaAvvisiRegni([a("relazione"), a("innesco"), a("seggio_vacante"), a("occupante_morto"), a("mandato_scaduto")]).map((x) => x.tipo),
    ["occupante_morto", "mandato_scaduto", "seggio_vacante", "innesco", "relazione"]);
});
