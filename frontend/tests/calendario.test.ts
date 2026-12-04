import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  data, impostaCalendari, righeDate, secondi, testoData, type Calendario, type DataCalendario,
} from "../src/lib/calendario.ts";

// D380: la lettura dello schermo è gemella di app/calendari.py; i casi sono gli stessi del server
// (backend/tests/test_calendari.py li legge da qui).
const casi = JSON.parse(readFileSync(new URL("./calendario.casi.json", import.meta.url), "utf-8")) as {
  calendari: Calendario[];
  date: { calendario: number; ora: number; atteso: DataCalendario }[];
  inverse: { calendario: number; anno: number; mese: number; giorno: number; ora: number; minuto: number;
    atteso: number | null }[];
};
const per = (id: number) => casi.calendari.find((c) => c.id === id)!;

test("D380: ogni data dei casi comuni si legge come la legge il server", () => {
  assert.ok(casi.date.length > 40);
  for (const c of casi.date) assert.deepEqual(data(per(c.calendario), c.ora), c.atteso, `${c.calendario} @ ${c.ora}`);
});

test("D380: ogni data scritta torna l'ora dell'orologio che dà il server, e le date impossibili nessuna", () => {
  for (const c of casi.inverse) {
    assert.equal(secondi(per(c.calendario), c.anno, c.mese, c.giorno, c.ora, c.minuto), c.atteso,
      JSON.stringify(c));
  }
});

test("D380: il testo usa il calendario principale; senza calendari si legge come prima", () => {
  impostaCalendari([]);
  assert.equal(testoData(100 * 86400 + 8 * 3600 + 5 * 60), "Giorno 100 · 08:05");
  impostaCalendari(casi.calendari.slice(0, 2));
  assert.equal(testoData(100 * 86400 + 8 * 3600 + 5 * 60), "11 Quarto mese 1844 · 08:05");
  assert.deepEqual(righeDate(100 * 86400), [
    "Calendario di Aethermoor: 11 Quarto mese 1844 · 00:00 (Era dei Regni)",
    "Calendario del mondo reale: venerdì 3 febbraio 2045 · 08:00",
  ]);
  impostaCalendari([]);
});
