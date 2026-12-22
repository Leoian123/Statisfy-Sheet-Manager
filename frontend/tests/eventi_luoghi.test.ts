// D641: ciò che un evento concede ai luoghi mentre dura. Le bozze dell'editor del Master e il corpo che ne nasce.
import { test } from "node:test";
import assert from "node:assert/strict";
import { bozzeDa, corpoLuoghi, erroreLuoghi, testoVale } from "../src/lib/eventiLuoghi.ts";

const ai = {
  mercato: [
  { id: 1, verso: "cerca" as const, oggetto: null, categoria: { id: 12, nome: "Cibo" }, percentuale: null, vale: 25 },
  { id: 2, verso: "produce" as const, oggetto: { id: 5, nome: "Pane" }, categoria: null, percentuale: 12.5, vale: -12.5 },
  ],
  misure: [{ id: 3, misura: { id: 7, nome: "Prezzi" }, tipo: "somma" as const, valore: -10 }],
};

test("D641: le bozze nascono da ciò che il server manda, e tornano lo stesso corpo", () => {
  const b = bozzeDa(ai);
  assert.deepEqual(b.mercato, [{ verso: "cerca", cosa: "c:12", percentuale: "" }, { verso: "produce", cosa: "o:5", percentuale: "12.5" }]);
  assert.deepEqual(b.misure, [{ misura: 7, tipo: "somma", valore: "-10" }]);
  assert.equal(erroreLuoghi(b.mercato, b.misure), "");
  assert.deepEqual(corpoLuoghi(b.mercato, b.misure), {
    mercato: [{ verso: "cerca", oggetto_id: null, categoria_id: 12, percentuale: null },
      { verso: "produce", oggetto_id: 5, categoria_id: null, percentuale: 12.5 }],
    misure: [{ misura_id: 7, tipo: "somma", valore: -10 }],
  });
  assert.deepEqual(bozzeDa(undefined), { mercato: [], misure: [] });
});

test("D641: la virgola vale come il punto, e una percentuale vuota è la regola", () => {
  assert.equal(corpoLuoghi([{ verso: "cerca", cosa: "c:1", percentuale: "12,5" }], []).mercato![0].percentuale, 12.5);
  assert.equal(corpoLuoghi([{ verso: "cerca", cosa: "c:1", percentuale: " " }], []).mercato![0].percentuale, null);
});

test("D641: dice che cosa manca", () => {
  assert.match(erroreLuoghi([{ verso: "cerca", cosa: "", percentuale: "" }], []), /scegli un oggetto o una categoria/);
  assert.match(erroreLuoghi([{ verso: "cerca", cosa: "c:1", percentuale: "0" }], []), /maggiore di zero/);
  assert.match(erroreLuoghi([{ verso: "cerca", cosa: "c:1", percentuale: "tanto" }], []), /maggiore di zero/);
  const due = [{ verso: "cerca" as const, cosa: "c:1", percentuale: "" }, { verso: "cerca" as const, cosa: "c:1", percentuale: "5" }];
  assert.match(erroreLuoghi(due, []), /Voce 2: è scritta due volte/);
  assert.equal(erroreLuoghi([{ ...due[0] }, { ...due[1], verso: "produce" }], []), "");
  assert.match(erroreLuoghi([], [{ misura: null, tipo: "somma", valore: "1" }]), /scegli la misura/);
  assert.match(erroreLuoghi([], [{ misura: 7, tipo: "somma", valore: "" }]), /di quanto/);
  assert.match(erroreLuoghi([], [{ misura: 7, tipo: "somma", valore: "1" }, { misura: 7, tipo: "somma", valore: "2" }]), /Misura 2/);
  assert.equal(erroreLuoghi([], [{ misura: 7, tipo: "somma", valore: "1" }, { misura: 7, tipo: "aumenta", valore: "2" }]), "");
});

test("D641: scrive di quanto si sposta il prezzo", () => {
  assert.equal(testoVale(25), "+25%");
  assert.equal(testoVale(-12.5), "−12,5%");
});

test("di chi è l'evento nuovo chiesto da un'altra pagina", async () => {
  const { chiDaParametro } = await import("../src/lib/eventiLuoghi.ts");
  assert.equal(chiDaParametro("luogo:3"), "luogo:3");
  assert.equal(chiDaParametro("mondo"), "mondo");
  for (const no of [null, "", "luogo:", "luogo:0", "luogo:3x", "regno:3", "mondo:1"]) assert.equal(chiDaParametro(no), null);
});

test("il prossimo punto di uno status che viene dal guadagno", async () => {
  const { testoPunto } = await import("../src/lib/guadagno.ts");
  const p = { abilita: "Fiuto per gli affari", status: "Fiuto", voce: { nome: "Guadagno" }, valore: 340, forza: 3, prossimo: 400 };
  assert.equal(testoPunto(p), "Fiuto: 3 (Guadagno 340, prossimo punto a 400)");
  assert.equal(testoPunto({ ...p, status: null, valore: 512.5, forza: 5, prossimo: null }), "Fiuto per gli affari: 5 (Guadagno 512,5, al massimo)");
});
