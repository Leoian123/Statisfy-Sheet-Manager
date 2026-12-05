// D356 (e D1, D4): nell'editor delle meccaniche gli status si scelgono per id e il Master li crea al volo come abbozzo.
// Funzioni pure di src/lib/statusMech.ts (docs/migrazione/REGOLE/status.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import { aggiungiAbbozzo, idStatus, ignoto, nomeStatus, opzioniStatus, registraStatus, rifStatus, statusNoti, type CatalogoStatus } from "../src/lib/statusMech.ts";
import { filtraOpzioni, nomeDaCreare } from "../src/lib/scelta.ts";

const cat = (): CatalogoStatus => ({
  "7": { id: 7, nome: "Veleno", polarita: "cattivo", desc: "Danno a turno", alias: ["Tossina"] },
  "9": { id: 9, nome: "Benedetto", polarita: "buono", desc: "" },
});

test("D356: uno status nella meccanica è un riferimento; il nome serve solo a mostrarlo", () => {
  assert.equal(rifStatus(7), "voce:7");
  assert.equal(idStatus("voce:7"), 7);
  assert.equal(idStatus(7), 7);
  assert.equal(idStatus("7"), 7);
  assert.equal(idStatus("Veleno"), null, "un nome non è un riferimento");
  assert.equal(idStatus(""), null);
  assert.equal(nomeStatus(cat(), "voce:7"), "Veleno");
  assert.equal(nomeStatus(cat(), 9), "Benedetto");
  assert.equal(nomeStatus(cat(), "Fuoco sacro"), "Fuoco sacro", "un nome scritto prima resta com'è");
});

test("D356: rinominato lo status, la meccanica lo ritrova (indica l'id, non il nome)", () => {
  const c = cat();
  const campo = rifStatus(7);
  c["7"] = { ...c["7"], nome: "Veleno mortale" };
  assert.equal(nomeStatus(c, campo), "Veleno mortale");
  assert.equal(ignoto(c, campo), false);
});

test("D356: un nome che il catalogo non ha è segnato da sostituire; vuoto no", () => {
  assert.equal(ignoto(cat(), "Fuoco sacro"), true);
  assert.equal(ignoto(cat(), "voce:999"), true);
  assert.equal(ignoto(cat(), ""), false);
  assert.equal(ignoto(cat(), undefined), false);
});

test("D356: il menu cerca per nome e altri nomi; «+ Crea» solo per un nome nuovo", () => {
  const o = opzioniStatus(cat());
  assert.deepEqual(o.map((x) => [x.value, x.gruppo]), [["7", "Negativi"], ["9", "Positivi"]]);
  assert.deepEqual(filtraOpzioni(o, "tossina").map((x) => x.value), ["7"]);
  assert.equal(nomeDaCreare(o, "veleno"), null);
  assert.equal(nomeDaCreare(o, "Tossina"), null, "un altro nome conta come nome");
  assert.equal(nomeDaCreare(o, " Fuoco  sacro "), "Fuoco sacro");
});

test("D356: lo status creato al volo entra fra quelli scelti, abbozzo, e il riepilogo ne dice il nome", () => {
  const c = aggiungiAbbozzo(cat(), 12, "Fuoco sacro", "cattivo");
  assert.deepEqual(c["12"], { id: 12, nome: "Fuoco sacro", polarita: "cattivo", desc: "", abbozzo: true });
  const o = opzioniStatus(c).find((x) => x.value === "12");
  assert.match(o?.dettaglio ?? "", /Abbozzo/);
  registraStatus(c);
  assert.equal(nomeStatus(statusNoti(), "voce:12"), "Fuoco sacro");
});

test("D479: lo status nato al volo è neutro, e i neutri hanno il loro gruppo", () => {
  const c = aggiungiAbbozzo(cat(), 12, "Quiete", "neutro");
  assert.equal(c["12"].polarita, "neutro");
  assert.deepEqual(opzioniStatus(c).map((o) => [o.nome, o.gruppo]),
    [["Veleno", "Negativi"], ["Quiete", "Neutri"], ["Benedetto", "Positivi"]]);
});
