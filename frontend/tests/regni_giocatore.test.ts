import { test } from "node:test";
import assert from "node:assert/strict";
import type { PossedimentoPg, RegnoPubblico, RelazionePubblica, VassalloPg } from "../src/api/regniPubblici.ts";
import {
  contaVassalli, dettaglioPossedimento, filtraRegni, idDaQuery, testoChi, testoMoneta, testoPosizione, testoRelazione, vassalliPiatti,
} from "../src/lib/regni.ts";
import { activeSection, sections } from "../src/layout/nav.ts";

const regno = (id: number, nome: string, extra: Partial<RegnoPubblico> = {}): RegnoPubblico => ({
  id, nome, descrizione: "", opportunita: "", forma_governo: null, culto: null, culti: [], moneta: null, baratto: false,
  moneta_definita: false, popoli: [], seggi: [], relazioni: [], ...extra,
});

test("ricerca dei regni senza accenti, anche per governo e culto", () => {
  const list = [regno(1, "Valeria", { forma_governo: { id: 9, nome: "Corte Regia" } }), regno(2, "Qadesh", { culto: { id: 3, nome: "Solària" } })];
  assert.deepEqual(filtraRegni(list, "corte").map((r) => r.id), [1]);
  assert.deepEqual(filtraRegni(list, "SOLARIA").map((r) => r.id), [2]);
  assert.equal(filtraRegni(list, "  ").length, 2);
});

test("la moneta: baratto, la sua, o la moneta di conto (D311, D323)", () => {
  const corona = { id: 5, nome: "Corona" };
  assert.equal(testoMoneta({ moneta: null, baratto: true, moneta_definita: true }), "Baratto");
  assert.equal(testoMoneta({ moneta: corona, baratto: false, moneta_definita: true }), "Corona");
  assert.equal(testoMoneta({ moneta: corona, baratto: false, moneta_definita: false }), "Corona (moneta di conto)");
});

test("chi, posizione e dettaglio di un possedimento per il tooltip", () => {
  assert.equal(testoChi({ tipo: "npc", nome: "Il Conte" }), "Il Conte (PNG)");
  assert.equal(testoChi(null), "—");
  assert.equal(testoPosizione(null), "Senza posizione");
  const p: PossedimentoPg = {
    id: 1, nome: "Rocca", descrizione: "", tipo: { id: 2, nome: "Città" }, contenitore: null, amministratore: { tipo: "npc", nome: "Il Conte" },
    capitale: false, portata: 3, misure: [{ misura_id: 7, nome: "Abitanti", valore: 3000 }],
    posizione: { piano: { id: 4, nome: "Continente occidentale" }, x: 4, y: 7.5, da_ora: 0, a_ora: null },
  };
  assert.equal(testoPosizione(p.posizione), "Continente occidentale · 4, 7,5");
  assert.deepEqual(dettaglioPossedimento(p).split("\n"),
    ["Rocca", "Tipo: Città", "Amministra: Il Conte (PNG)", "Posizione: Continente occidentale · 4, 7,5", "Portata: 3", "Abitanti: 3000"]);
});

test("i vassalli lungo la catena, con il livello", () => {
  const v = (id: number, sotto: VassalloPg[] = []): VassalloPg => ({ vassallaggio_id: id, titolare: { tipo: "pg", id, nome: `PG ${id}` }, possedimenti: 1, vassalli: sotto });
  const albero = [v(1, [v(2, [v(3)])]), v(4)];
  assert.equal(contaVassalli(albero), 4);
  assert.deepEqual(vassalliPiatti(albero).map(([x, l]) => [x.vassallaggio_id, l]), [[1, 0], [2, 1], [3, 2], [4, 0]]);
});

test("una relazione si legge dal regno che si guarda", () => {
  const x: RelazionePubblica = { id: 1, regno: { id: 1, nome: "Valeria", archiviato: false }, altro: { id: 2, nome: "Frostland", archiviato: false },
    tipo: { id: 9, nome: "Inimicizia" }, dall_ora: 0, all_ora: null, in_corso: true };
  assert.equal(testoRelazione(x, 1), "Inimicizia con Frostland");
  assert.equal(testoRelazione(x, 2), "Inimicizia con Valeria");
});

test("?pg= accetta solo interi positivi", () => {
  assert.equal(idDaQuery("3"), 3);
  for (const s of [null, "", "0", "-1", "1e3", "abc", "9".repeat(20)]) assert.equal(idDaQuery(s), null);
});

test("i regni stanno nel Diario del giocatore", () => {
  const list = sections({ role: "player", charId: 1, tickets: 0, battle: false });
  const sec = activeSection(list, "/regni");
  assert.equal(sec?.key, "diario");
  assert.ok(sec?.tabs.some((t) => t.to === "/regni"));
});
