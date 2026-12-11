// Le missioni, le risposte del 02/12 (D276–D284): il report al committente (D279), chi decide l'offerta al gruppo (D278),
// la durata da scrivere per una ricompensa «finché l'origine lo mantiene» (D284), il titolo unico fra PG e PNG (D282).
import { test } from "node:test";
import assert from "node:assert/strict";
import type { EntitaM, Finale, OffertaMissione } from "../src/api/missioni.ts";
import type { TitoloDef } from "../src/api/titoli.ts";
import { bozzaRicompensa, committentiPg, decideIo, erroreDurata } from "../src/lib/missioni.ts";
import { motivoNonDare } from "../src/lib/titoli.ts";

const pg = (id: number, nome = `PG ${id}`): EntitaM & { vivo: boolean } => ({ tipo: "pg", id, nome, presente: true, vivo: true });
const npc: EntitaM & { vivo: boolean } = { tipo: "npc", id: 1, nome: "Marta", presente: true, vivo: true };

test("D279: a chi il PG può mandare un report: i PG committenti dei finali che vede, lui escluso, senza doppioni", () => {
  const f = (committente: Finale["committente"]) => ({ committente });
  assert.deepEqual(committentiPg([f(pg(2, "Eric")), f(npc), f(pg(2, "Eric")), f(pg(1, "Kelvin")), f(pg(3, "Corax"))], 1),
    [{ id: 2, nome: "Eric" }, { id: 3, nome: "Corax" }]);
  assert.deepEqual(committentiPg([f(npc)], 1), []);
});

test("D278: l'offerta a un gruppo con il capogruppo la decide solo lui; senza capogruppo chi la riceve", () => {
  const o = (decide: EntitaM | null): Pick<OffertaMissione, "decide"> => ({ decide });
  assert.equal(decideIo(o(null), 3), true);
  assert.equal(decideIo(o(pg(2)), 2), true);
  assert.equal(decideIo(o(pg(2)), 3), false);
});

test("D284: una voce che vuole la durata scritta, senza durata, ferma il modulo; con la durata o un'altra voce no", () => {
  const b = bozzaRicompensa({ voce_id: 9 });
  const benedizione = { nome: "Benedizione", durata_necessaria: true };
  assert.match(erroreDurata(b, 0, benedizione), /Ricompensa 1: «Benedizione».*finché l'origine lo mantiene.*indica per quanto dura/);
  assert.equal(erroreDurata({ ...b, durataQ: "2", durataU: "h" }, 0, benedizione), "");
  assert.equal(erroreDurata(b, 0, { nome: "Marchio", durata_necessaria: false }), "");
  assert.equal(erroreDurata(b, 0, null), "");
});

test("D282: un titolo si dà a un PNG anche se un PG con lo stesso id lo ha; un titolo unico resta unico fra PG e PNG", () => {
  const t = (possessori: TitoloDef["possessori"], unico = false) =>
    ({ id: 1, nome: "T", archiviata: false, unico, possessori } as unknown as TitoloDef);
  assert.equal(motivoNonDare(t([{ tipo: "pg", id: 4, nome: "Deniel" }]), 4, "png"), "");
  assert.match(motivoNonDare(t([{ tipo: "png", id: 4, nome: "Marta" }]), 4, "png"), /già/);
  assert.match(motivoNonDare(t([{ tipo: "png", id: 4, nome: "Marta" }], true), 1), /unico: lo possiede già Marta/);
  assert.match(motivoNonDare(t([{ id: 1, nome: "Kelvin" }]), 1), /già/);  // senza tipo: un PG, come prima
});
