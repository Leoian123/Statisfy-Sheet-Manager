import { test } from "node:test";
import assert from "node:assert/strict";
import type { TalentoDef, TalentoPosseduto } from "../src/api/talenti.ts";
import { dettaglioTalento, motivoNonDare, possessoriTesto, raritaAmmesse } from "../src/lib/talenti.ts";

const T: TalentoDef = {
  id: 71, nome: "Segugio", descrizione: "Segue le tracce di creature fino a 24 ore.", rarita: "non_comune", rarita_nome: "Non comune",
  alias: [], stato: "definita", archiviata: false, concessioni: [],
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
  assert.match(motivoNonDare(T, "pg", 6), /già/);
  assert.equal(motivoNonDare(T, "pg", 2), "");
  assert.equal(motivoNonDare({ ...T, possessori: [T.possessori[2]] }, "pg", 1), "");
  assert.match(motivoNonDare({ ...T, archiviata: true }, "pg", 2), /Archiviato/);
});

test("D143: anche un PNG ha talenti, con le stesse regole; il PG con lo stesso id è un altro", () => {
  assert.match(motivoNonDare(T, "png", 1), /già/);
  assert.equal(motivoNonDare(T, "png", 6), "");
  assert.equal(motivoNonDare({ ...T, possessori: [T.possessori[0]] }, "png", 1), "");
  assert.match(motivoNonDare({ ...T, archiviata: true }, "png", 2), /Archiviato/);
});

test("il dettaglio da leggere: un talento è la sua descrizione, più ciò che il Master gli ha dato", () => {
  const d = dettaglioTalento(T);
  assert.match(d, /^Segugio\nRarità: Non comune\nSegue le tracce/);
  assert.match(d, /Lo possiede: Kelvin, Dante \(Raro\)/);
  assert.ok(!/Ai numeri|Concede/.test(d));
  const mio: TalentoPosseduto = { id: 3, talento_id: 71, nome: "Segugio", descrizione: "", rarita: null, rarita_nome: "", archiviato: true,
    acquisito_at: "", concessioni: [{ id: 1, oggetto: "Fiuto", vincolata: true, testo: "Fiuto (passiva) · finché ha la fonte",
                                      modificatori: [{ testo: "DEX +5" }] }] as TalentoPosseduto["concessioni"] };
  assert.equal(dettaglioTalento(mio), "Segugio (archiviato)\nRarità: non definita\nAi numeri: Fiuto: DEX +5\nConcede: Fiuto (passiva) · finché ha la fonte");
});

test("D76: un talento si possiede dalla rarità della definizione in su", () => {
  const scala = [{ chiave: "comune", nome: "Comune", grado: 1 }, { chiave: "raro", nome: "Raro", grado: 3 }, { chiave: "epico", nome: "Epico", grado: 4 }];
  assert.deepEqual(raritaAmmesse(scala, "raro").map((r) => r.chiave), ["raro", "epico"]);
  assert.deepEqual(raritaAmmesse(scala, null).map((r) => r.chiave), ["comune", "raro", "epico"]);
});
