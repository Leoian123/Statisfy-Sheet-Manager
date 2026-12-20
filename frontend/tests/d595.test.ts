// D595, D596: i luoghi che un personaggio conosce e i gradi come li sceglie il Master.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { LuogoNoto, LuogoVoce } from "../src/api/luoghi.ts";
import { campiDi, gradiDi, nomeCampo } from "../src/lib/visione.ts";
import { daDoveLuogo, filtraLuoghi, vociLuogo } from "../src/lib/luoghi.ts";

const voce = (x: Partial<LuogoVoce>): LuogoVoce =>
  ({ campo: "", campo_nome: "Il luogo", testo: "", ora: 0, adesso: false, saputo: null, come: "visto", da: null, ...x });
const PORTO: LuogoNoto = { id: 7, nome: "Porto Grigio", voci: [voce({}), voce({ campo: "governo", testo: "Lo tiene Eric." })] };

test("di un luogo si mostra ciò che se ne sa; il solo nome, se non c'è altro", () => {
  assert.deepEqual(vociLuogo(PORTO).map((v) => v.campo), ["governo"]);
  assert.equal(vociLuogo({ ...PORTO, voci: [voce({})] }).length, 1);
});

test("di ogni cosa si legge se la vede adesso, l'ha vista o gliel'hanno detta, mai che è superata", () => {
  assert.equal(daDoveLuogo(voce({ adesso: true })), "lo vede adesso");
  assert.match(daDoveLuogo(voce({})), / · visto$/);
  assert.match(daDoveLuogo(voce({ saputo: 5, come: "saputo da un altro", da: "Orsino" })), /^notizia del .* · saputo da un altro: Orsino$/);
});

test("si cerca per nome e per ciò che si sa", () => {
  assert.equal(filtraLuoghi([PORTO], "eric").length, 1);
  assert.equal(filtraLuoghi([PORTO], "grigio").length, 1);
  assert.equal(filtraLuoghi([PORTO], "drago").length, 0);
});

test("un luogo ha le sue parti, ognuna con i suoi gradi; un portatore i suoi campi", () => {
  assert.deepEqual(campiDi("luogo").map((c) => c.v), ["", "dove", "governo", "numeri"]);
  assert.equal(nomeCampo("luogo", "governo"), "Chi lo tiene");
  assert.equal(gradiDi("luogo", "numeri")[2].nome, "All'incirca");
  assert.ok(campiDi("pg").some((c) => c.v === "vita") && !campiDi("pg").some((c) => c.v === "governo"));
  assert.deepEqual(campiDi("segreto"), []);
});

test("di ciò che si sa o no, in mezzo c'è sapere che esiste", () => {
  for (const t of ["segreto", "missione", "relazione", "alias"] as const) {
    assert.deepEqual(gradiDi(t, "").map((x) => x.g), [0, 1, 3]);
  }
});
