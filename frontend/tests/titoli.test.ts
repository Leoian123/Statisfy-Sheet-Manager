import { test } from "node:test";
import assert from "node:assert/strict";
import type { Concedibili, Concessione, TitoloDef } from "../src/api/titoli.ts";
import { bozzaConcDa, bozzaConcVuota, dettaglioTitolo, erroreConcessioni, motivoNonDare, oggettoDi, righeConcDa } from "../src/lib/titoli.ts";

const CAT: Concedibili = {
  modi: [{ v: "tratto", nome: "finché lo possiede" }, { v: "dotazione", nome: "una volta, quando lo riceve" }],
  abilita: [{ id: 93, nome: "Re dei Giochi", tipo: "passiva", x: 10, archiviata: false }, { id: 7, nome: "Spada", tipo: "skill", x: 5, archiviata: false }],
  status: [{ id: 92, nome: "All In", archiviata: false }],
};

test("una concessione salvata torna una bozza e la bozza torna la stessa riga", () => {
  const c: Concessione = { id: 3, fonte_id: 95, oggetto_id: 7, oggetto: "Spada", oggetto_tipo: "abilita", oggetto_sottotipo: "skill",
    archiviato: false, modo: "dotazione", parametri: { grado: 3 }, testo: "" };
  const b = bozzaConcDa(c);
  assert.deepEqual([b.oggetto, b.grado, b.modo], ["a:7", "3", "dotazione"]);
  assert.deepEqual(righeConcDa([b]), [{ id: 3, oggetto_id: 7, modo: "dotazione", parametri: { grado: 3 } }]);
  assert.deepEqual(oggettoDi({ ...bozzaConcVuota(), oggetto: "s:92" }), { tipo: "status", id: 92 });
});

test("le righe nuove vanno senza id e senza parametri vuoti; la durata solo per una dotazione", () => {
  const tratto = { ...bozzaConcVuota(), oggetto: "s:92", stack: "2", durata: "" };
  const dot = { ...bozzaConcVuota(), oggetto: "s:92", modo: "dotazione" as const, valore: "1,5", durata: "60" };
  assert.deepEqual(righeConcDa([{ ...bozzaConcVuota(), oggetto: "a:93" }, tratto]),
                   [{ oggetto_id: 93, modo: "tratto", parametri: null }, { oggetto_id: 92, modo: "tratto", parametri: { stack: 2 } }]);
  assert.deepEqual(righeConcDa([dot])[0].parametri, { valore: 1.5, durata_s: 60 });
});

test("che cosa manca alle concessioni", () => {
  const v = bozzaConcVuota();
  assert.equal(erroreConcessioni([], CAT), "");
  assert.match(erroreConcessioni([v], CAT), /scegli che cosa concede/);
  assert.match(erroreConcessioni([{ ...v, oggetto: "a:7", grado: "6" }], CAT), /da 1 a 5/);
  assert.equal(erroreConcessioni([{ ...v, oggetto: "a:7", grado: "5" }], CAT), "");
  assert.match(erroreConcessioni([{ ...v, oggetto: "a:7" }, { ...v, oggetto: "a:7" }], CAT), /due volte/);
  assert.match(erroreConcessioni([{ ...v, oggetto: "s:92", durata: "60" }], CAT), /tratto non ha durata/);
  assert.match(erroreConcessioni([{ ...v, oggetto: "s:92", stack: "0" }], CAT), /stack/);
});

test("perché un titolo non si dà, e il dettaglio da leggere", () => {
  const t: TitoloDef = { id: 95, nome: "Re dei Giochi", descrizione: "Il primo a sbloccare la Fortuna", rarita: null, rarita_nome: "",
    unico: true, alias: [], stato: "definita", archiviata: false, possessori: [{ id: 6, nome: "Dante" }],
    modificatori: [], concessioni: [{ id: 1, fonte_id: 95, oggetto_id: 93, oggetto: "Re dei Giochi", oggetto_tipo: "abilita",
      oggetto_sottotipo: "passiva", archiviato: false, modo: "tratto", parametri: null, testo: "Re dei Giochi (passiva) · finché lo possiede" }] };
  assert.match(motivoNonDare(t, 1), /unico: lo possiede già Dante/);
  assert.match(motivoNonDare(t, 6), /già/);
  assert.equal(motivoNonDare({ ...t, possessori: [] }, 1), "");
  assert.match(motivoNonDare({ ...t, possessori: [], archiviata: true }, 1), /Archiviato/);
  const d = dettaglioTitolo(t);
  assert.match(d, /Rarità: non definita · unico/);
  assert.match(d, /Concede: Re dei Giochi \(passiva\)/);
  assert.match(d, /Lo possiede: Dante/);
});
