import { test } from "node:test";
import assert from "node:assert/strict";
import type { Porzione, VoceCalendario } from "../src/api/calendario.ts";
import { entitaDelleVoci, generiDi, segno, testoFinestra, testoGenere, testoMisura } from "../src/lib/porzioni.ts";

const data = (testo: string) => ({ secondi: 0, testo, date: [] });
const base: Porzione = { id: 1, nome: "x", modo: "fissa", da_ora: 0, a_ora: 10, prima_s: null, dopo_s: null, generi: [],
  entita: [], pg: null, da: 0, a: 10, data_da: data("1 Primo"), data_a: data("3 Primo"), sessione: null, sessione_ultima: false };

test("passo 6: i testi del riepilogo", () => {
  assert.equal(segno(3), "+3");
  assert.equal(segno(-2), "−2");
  assert.equal(segno(0), "0");
  assert.equal(testoMisura({ misura: "reputazione", verso: { tipo: "regno", id: 1, nome: "Valeria" } }), "Reputazione verso Valeria");
  assert.equal(testoMisura({ misura: "possedimenti", verso: { tipo: "possedimento", id: 2, nome: "La Rocca" } }), "Possedimenti: La Rocca");
  assert.equal(testoGenere("reputazione", { voci: 2, cominciate: 2, finite: 0 }), "Reputazione 2");
  assert.equal(testoGenere("missione", { voci: 1, cominciate: 0, finite: 1 }), "Missione 1 (◂1)");
  assert.equal(testoGenere("missione", { voci: 2, cominciate: 0, finite: 0 }), "Missione 2 (in corso)");
  assert.equal(testoGenere("relazione", { voci: 3, cominciate: 1, finite: 1 }), "Relazione 3 (▸1 ◂1)");
  assert.deepEqual(generiDi({ entita: null, generi: { storia: { voci: 1, cominciate: 1, finite: 0 }, missione: { voci: 2, cominciate: 2, finite: 0 } }, misure: [] })
    .map(([g]) => g), ["missione", "storia"]);
});

test("passo 6: la finestra a parole e le entità delle voci", () => {
  assert.equal(testoFinestra(base), "dal 1 Primo al 3 Primo");
  assert.equal(testoFinestra({ ...base, modo: "relativa", prima_s: 10 * 86400, dopo_s: 86400 }),
    "gli ultimi 10 giorni e i prossimi 1 giorno (adesso: 1 Primo → 3 Primo)");
  // D389: una sessione del tavolo, o l'ultima; senza ora d'inizio non ha una finestra
  const s = { ...base, modo: "sessione" as const, da_ora: null, a_ora: null, sessione: 15 };
  assert.equal(testoFinestra(s), "la sessione 15: dal 1 Primo al 3 Primo");
  assert.equal(testoFinestra({ ...s, sessione: 16, sessione_ultima: true }), "l'ultima sessione (ora la 16): dal 1 Primo al 3 Primo");
  assert.equal(testoFinestra({ ...s, sessione: 13, da: null, a: null, data_da: null, data_a: null }), "la sessione 13, senza ora d'inizio");
  const v = (entita: VoceCalendario["entita"]) => ({ entita } as VoceCalendario);
  assert.deepEqual(entitaDelleVoci([v([{ tipo: "pg", id: 1, nome: "Kelvin" }]), v([{ tipo: "regno", id: 2, nome: "Abysso" }, { tipo: "pg", id: 1, nome: "Kelvin" }])])
    .map((e) => e.nome), ["Abysso", "Kelvin"]);
});
