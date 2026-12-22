// D610, D632: leggere le voci del guadagno e scriverle dal catalogo.
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FattoGuadagno, VoceGuadagnoDef } from "../src/api/economia.ts";
import { corpoVoce, fattiDi, moduloVoce, testoCose, testoFuori, testoPeriodo, testoValoreVoce } from "../src/lib/guadagno.ts";
import { secondiGiorno } from "../src/lib/vocabolari.ts";

const voce = (p: Partial<VoceGuadagnoDef>): VoceGuadagnoDef => ({ id: 1, nome: "Guadagno", descrizione: "", formula: null, formula_testo: "",
  pesi: null, periodo_s: null, abbozzo: false, archiviata: false, ...p });

test("una voce senza formula non è definita, non zero; il periodo vuoto è da sempre", () => {
  assert.equal(testoValoreVoce(null), "non definita");
  assert.equal(testoValoreVoce(0), "0");
  assert.equal(testoValoreVoce(-3.5), "−3,50");
  assert.equal(testoPeriodo(null), "da sempre");
  assert.equal(testoPeriodo(30 * secondiGiorno()), "ultimi 30 giorni");
});

test("il modulo e il corpo tornano gli stessi pesi e lo stesso periodo", () => {
  const v = voce({ pesi: { incassato: 1, costo_venduto: -1, speso: 0.5 }, formula: {}, periodo_s: 30 * secondiGiorno() });
  assert.deepEqual(corpoVoce(moduloVoce(v), false), { nome: "Guadagno", descrizione: null, periodo_s: v.periodo_s, pesi: v.pesi });
  assert.equal("pesi" in (corpoVoce(moduloVoce(voce({ formula: {} })), true) as object), false);  // la formula composta non si tocca
  assert.deepEqual(corpoVoce(moduloVoce(voce({})), false), { nome: "Guadagno", descrizione: null, periodo_s: null, pesi: null });
});

test("ciò che non va si dice", () => {
  const m = moduloVoce(voce({}));
  assert.equal(typeof corpoVoce({ ...m, nome: " " }, false), "string");
  assert.equal(typeof corpoVoce({ ...m, pesi: { speso: "molto" } }, false), "string");
  assert.equal(typeof corpoVoce({ ...m, quanto: "-2" }, false), "string");
});

test("gli scambi di una voce, le cose mosse e le copie che non contano", () => {
  const f = (voci: number[]): FattoGuadagno => ({ scambio_id: 1, ora_gioco: 0, causa_nome: "", controparte: null, grandezze: [], voci, fuori: 0,
    cose: [{ oggetto_id: 1, nome: "Spada", quantita: 1, ricevuto: true }, { oggetto_id: 2, nome: "Corona", quantita: 12, ricevuto: false }] });
  const d = { fatti: [f([1]), f([2])] };
  assert.equal(fattiDi(d, null).length, 2);
  assert.deepEqual(fattiDi(d, 2), [d.fatti[1]]);
  assert.equal(testoCose(d.fatti[0]), "ricevuto 1 × Spada · dato 12 × Corona");
  assert.equal(testoFuori(0), null);
  assert.match(testoFuori(2) ?? "", /^2 copie/);
});
