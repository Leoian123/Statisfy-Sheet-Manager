import { test } from "node:test";
import assert from "node:assert/strict";
import type { TalentoDef, TalentoPosseduto } from "../src/api/talenti.ts";
import { dettaglioTalento, motivoNonDare, possessoriTesto } from "../src/lib/talenti.ts";

const T: TalentoDef = {
  id: 71, nome: "Segugio", descrizione: "Segue le tracce di creature fino a 24 ore.", rarita: "non_comune", rarita_nome: "Non comune",
  alias: [], stato: "definita", archiviata: false, modificatori: [], concessioni: [],
  possessori: [
    { tipo: "pg", id: 1, nome: "Kelvin", rarita: "non_comune", rarita_nome: "Non comune" },
    { tipo: "pg", id: 6, nome: "Dante", rarita: "raro", rarita_nome: "Raro" },
    { tipo: "png", id: 1, nome: "Oste", rarita: null, rarita_nome: "" },
  ],
};

test("chi lo possiede: la rarità si legge solo se è diversa da quella della definizione", () => {
  assert.equal(possessoriTesto(T), "Kelvin, Dante (Raro), Oste (PNG) (rarità non definita)");
});

test("perché un talento non si dà: archiviato, o lo ha già quel PG (non un PNG con lo stesso id)", () => {
  assert.match(motivoNonDare(T, 6), /già/);
  assert.equal(motivoNonDare(T, 2), "");
  assert.equal(motivoNonDare({ ...T, possessori: [T.possessori[2]] }, 1), "");
  assert.match(motivoNonDare({ ...T, archiviata: true }, 2), /Archiviato/);
});

test("il dettaglio da leggere: un talento è la sua descrizione, più ciò che il Master gli ha dato", () => {
  const d = dettaglioTalento(T);
  assert.match(d, /^Segugio\nRarità: Non comune\nSegue le tracce/);
  assert.match(d, /Lo possiede: Kelvin, Dante \(Raro\)/);
  assert.ok(!/Ai numeri|Concede/.test(d));
  const mio: TalentoPosseduto = { id: 3, talento_id: 71, nome: "Segugio", descrizione: "", rarita: null, rarita_nome: "", archiviato: true,
    acquisito_at: "", modificatori: [{ testo: "DEX +5" }] as TalentoPosseduto["modificatori"], concessioni: [] };
  assert.equal(dettaglioTalento(mio), "Segugio (archiviato)\nRarità: non definita\nAi numeri: DEX +5");
});
