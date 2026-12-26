// Le opere (D682): il modulo del Master, dalla definizione alla richiesta, e come si legge una promessa.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { DefinizioneOggetto, QualitaDef } from "../src/api/oggetti.ts";
import { bozzaOpera, corpoOpera, promessaVuota, testoPromessa } from "../src/lib/opere.ts";

const q = (id: number, nome: string, moltiplicatore: number, archiviata = false): QualitaDef =>
  ({ id, nome, descrizione: "", ordine: id, punti_minimi: null, moltiplicatore, archiviata });
const promessa = { id: 1, promessa: "Affilata", qualita: { id: 2, nome: "Buona" }, qualita_senza_difetto: { id: 3, nome: "Eccellente" },
  potenza: 12.5, difetto: { id: 40, nome: "Lama scheggiata" } };
const opera = {
  id: 9, nome: "Alba", descrizione: "", danno_base: 89, durabilita_max: null, livello_richiesto: 5, valore: null,
  requisiti: [{ statistica_id: 1, codice: "STR", valore: 35 }],
  opera: { base_id: 4, base: "Spada", qualita: { id: 2, nome: "Buona" }, promesse: [promessa], fatta_da: { tipo: "pg", id: 3, nome: "Kelvin" } },
} as unknown as DefinizioneOggetto;

test("D682: il modulo parte da ciò che l'oggetto è, e rimanda la stessa cosa", () => {
  const corpo = corpoOpera(bozzaOpera(opera));
  assert.deepEqual(corpo, {
    nome: "Alba", descrizione: null, danno_base: 89, durabilita_max: null, livello_richiesto: 5, valore: null,
    requisiti: [{ statistica_id: 1, valore: 35 }],
    // D665: si scrive la qualità di prima del difetto
    promesse: [{ promessa: "Affilata", qualita_id: 3, potenza: 12.5, difetto_id: 40 }],
    fatta_da: { tipo: "pg", id: 3 },
  });
});

test("D682: ciò che manca si dice a parole", () => {
  const b = bozzaOpera(opera);
  assert.match(String(corpoOpera({ ...b, nome: " " })), /nome/);
  assert.match(String(corpoOpera({ ...b, danno: "-3" })), /Danno/);
  assert.match(String(corpoOpera({ ...b, promesse: [promessaVuota([q(1, "Base", 1)])] })), /promette/);
  assert.match(String(corpoOpera({ ...b, promesse: [...b.promesse, { ...b.promesse[0], promessa: "Robusta" }] })), /due promesse/);
  assert.match(String(corpoOpera({ ...b, requisiti: [...b.requisiti, b.requisiti[0]] })), /due volte/);
});

test("D647: una promessa nuova parte dalla qualità che non cambia la potenza", () => {
  assert.equal(promessaVuota([q(1, "Scadente", 0.8), q(2, "Vecchia base", 1, true), q(3, "Base", 1)]).qualita, "3");
  assert.equal(promessaVuota([]).qualita, "");
});

test("D665: una promessa col difetto dice la qualità di adesso e quella di prima", () => {
  assert.equal(testoPromessa(promessa), "Affilata: Buona, con «Lama scheggiata» (senza sarebbe Eccellente)");
  assert.equal(testoPromessa({ ...promessa, difetto: null, qualita: promessa.qualita_senza_difetto }), "Affilata: Eccellente");
});
