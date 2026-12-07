import { test } from "node:test";
import assert from "node:assert/strict";
import {
  combinazione, erroreAvviso, motivoNonSceglibile, nomeCarta, ordinaPartenza, sceglibile, sceltaValida, type RegnoCarta,
} from "../src/lib/regniPartenza.ts";

const r = (id: number | null, nome: string | null, accesso: RegnoCarta["accesso"], motivo = ""): RegnoCarta => ({ id, nome, accesso, motivo });

test("D489: si sceglie un regno aperto o consigliato, mai uno chiuso o un posto «????»", () => {
  assert.equal(sceglibile(r(1, "Valeria", "aperto")), true);
  assert.equal(sceglibile(r(2, "Valheim", "consigliato")), true);
  assert.equal(sceglibile(r(3, "Frostland", "chiuso", "solo ghiaccio")), false);
  assert.equal(sceglibile(r(null, null, "nascosto")), false);
  assert.equal(sceglibile(r(4, "Abyssos", "nascosto")), false);  // il Master lo vede, ma non si sceglie
});

test("D489: prima i consigliati, poi gli aperti, i chiusi e i «????»; dentro ogni gruppo l'ordine del server", () => {
  const elenco = [r(1, "Abyssos", "chiuso"), r(2, "Boudicca", "aperto"), r(null, null, "nascosto"), r(3, "Mysteria", "consigliato"),
    r(4, "Qadesh", "aperto"), r(5, "Valeria", "consigliato")];
  assert.deepEqual(ordinaPartenza(elenco).map((x) => x.nome), ["Mysteria", "Valeria", "Boudicca", "Qadesh", "Abyssos", null]);
});

test("D489: il nome sulla carta e il perché non si sceglie", () => {
  assert.equal(nomeCarta(r(null, null, "nascosto")), "????");
  assert.equal(nomeCarta(r(4, "Abyssos", "nascosto")), "Abyssos (nascosto)");
  assert.equal(nomeCarta(r(1, "Valeria", "aperto")), "Valeria");
  assert.equal(motivoNonSceglibile(r(1, "Valeria", "consigliato")), null);
  assert.equal(motivoNonSceglibile(r(3, "Frostland", "chiuso", "solo ghiaccio")), "Chiuso: solo ghiaccio");
  assert.equal(motivoNonSceglibile(r(3, "Frostland", "chiuso")), "Chiuso dal Master");
  assert.equal(motivoNonSceglibile(r(null, null, "nascosto")), "Ancora sconosciuto");
});

test("D489: una scelta salvata che il Master ha poi chiuso si perde", () => {
  const regni = [r(1, "Valeria", "aperto"), r(3, "Frostland", "chiuso")];
  assert.equal(sceltaValida(regni, 1), 1);
  assert.equal(sceltaValida(regni, 3), null);
  assert.equal(sceltaValida(regni, 99), null);
  assert.equal(sceltaValida(null, 3), 3);  // i regni non ancora arrivati: si aspetta
  assert.equal(sceltaValida(regni, null), null);
});

test("D490: a che cosa si riferisce un avviso", () => {
  const chierico = { id: 1, nome: "Chierico" }, valheim = { id: 9, nome: "Valheim" };
  assert.equal(combinazione({ classe: chierico, regno: valheim }), "Chierico a Valheim");
  assert.equal(combinazione({ classe: chierico, regno: null }), "Chierico, in ogni regno");
  assert.equal(combinazione({ classe: null, regno: valheim }), "Ogni classe a Valheim");
});

test("D490: il modulo dell'avviso chiede almeno una voce e un testo", () => {
  assert.equal(erroreAvviso({ classe: "", regno: "", testo: "x" }), "Indica almeno una classe o un regno.");
  assert.equal(erroreAvviso({ classe: "1", regno: "", testo: "   " }), "Scrivi il testo dell'avviso.");
  assert.match(erroreAvviso({ classe: "1", regno: "", testo: "x".repeat(1001) }) ?? "", /al massimo 1000/);
  assert.equal(erroreAvviso({ classe: "", regno: "9", testo: "Le chiese sono altrove." }), null);
});
