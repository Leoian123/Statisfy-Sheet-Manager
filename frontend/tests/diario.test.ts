import { test } from "node:test";
import assert from "node:assert/strict";
import type { JournalEntry } from "../src/api/journal.ts";
import {
  addTags, filterCandidates, groupBySession, isLong, mergePage, normTag, prefillFromQuery, pruneForChar, samePicks, toRefs, togglePick, type Picked,
} from "../src/lib/diario.ts";

const e = (id: number, session: number, pinned = false) => ({ id, session, pinned } as unknown as JournalEntry);
const p = (kind: Picked["kind"], ref: string): Picked => ({ kind, ref, label: ref, detail: "", rarity: null });

test("tag normalizzati come il server: minuscolo, spazi compressi, 24 caratteri, niente doppioni, max 8", () => {
  assert.equal(normTag("  Boss   FINALE \u0007"), "boss finale");
  assert.equal(normTag("x".repeat(30)).length, 24);
  assert.deepEqual(addTags(["boss"], "Boss, drago ,, Indizi"), ["boss", "drago", "indizi"]);
  assert.equal(addTags([], Array.from({ length: 12 }, (_, i) => `t${i}`).join(",")).length, 8);
});

test("timeline: fissate in cima, poi sessioni dalla più recente", () => {
  const g = groupBySession([e(1, 3, true), e(2, 5), e(3, 3), e(4, 5), e(5, 4)]);
  assert.deepEqual(g.map((x) => x.title), ["Fissate", "Sessione 5", "Sessione 4", "Sessione 3"]);
  assert.deepEqual(g.map((x) => x.items.map((i) => i.id)), [[1], [2, 4], [5], [3]]);
  assert.deepEqual(groupBySession([]), []);
});

test("Mostra altre non duplica le pagine già caricate", () => {
  assert.deepEqual(mergePage([e(1, 1), e(2, 1)], [e(2, 1), e(3, 1)]).map((x) => x.id), [1, 2, 3]);
});

test("testo lungo per caratteri o per righe", () => {
  assert.equal(isLong("breve"), false);
  assert.equal(isLong("a".repeat(400)), true);
  assert.equal(isLong("a\nb\nc\nd\ne\nf\ng"), true);
});

test("ricerca dei candidati senza accenti, su etichetta e dettagli", () => {
  const list = [{ ref: "1", label: "Spada dell'Alba", detail: "Arma" }, { ref: "2", label: "Pozione", detail: "Consumabile · città" }];
  assert.deepEqual(filterCandidates(list, "CITTA").map((x) => x.ref), ["2"]);
  assert.deepEqual(filterCandidates(list, "  ").map((x) => x.ref), ["1", "2"]);
});

test("cambiando PG restano solo tiri e quest", () => {
  const all = [p("roll", "7"), p("item", "17"), p("quest", "Il ponte"), p("skill", "Fendente")];
  assert.equal(pruneForChar(all, 1, 1), all);
  assert.deepEqual(pruneForChar(all, 2, 1).map((x) => x.kind), ["roll", "quest"]);
  assert.deepEqual(pruneForChar(all, null, 1).map((x) => x.kind), ["roll", "quest"]);
});

test("toggle degli allegati con il limite di 12 (stesso nome senza distinzione di maiuscole)", () => {
  let cur: Picked[] = [];
  for (let i = 0; i < 12; i++) cur = togglePick(cur, p("quest", `x${i}`)) ?? cur;
  assert.equal(cur.length, 12);
  assert.equal(togglePick(cur, p("quest", "oltre")), null);
  assert.equal(togglePick(cur, p("quest", "X3"))?.length, 11);
});

test("prefill da URL: solo interi positivi", () => {
  assert.deepEqual(prefillFromQuery(new URLSearchParams("char=4&roll=99")), { charId: 4, rollId: "99", nodo: null });
  assert.deepEqual(prefillFromQuery(new URLSearchParams("char=-1&roll=1e3")), { charId: null, rollId: null, nodo: null });
  assert.deepEqual(prefillFromQuery(new URLSearchParams("char=1&png=per:5&nome=%20il%20%20fabbro")).nodo, { ref: "per:5", nome: "il fabbro" });
  assert.deepEqual(prefillFromQuery(new URLSearchParams("png=png:3")).nodo, { ref: "png:3", nome: "Persona" });
  assert.equal(prefillFromQuery(new URLSearchParams("png=pg:1")).nodo, null);
  assert.equal(prefillFromQuery(new URLSearchParams("png=png:1%20OR%201")).nodo, null);
  assert.deepEqual(prefillFromQuery(new URLSearchParams("roll=0")), { charId: null, rollId: null, nodo: null });
});

test("samePicks confronta tipo e riferimento nell'ordine", () => {
  assert.equal(samePicks([p("roll", "1"), p("quest", "Il Ponte")], [p("roll", "1"), p("quest", "il ponte")]), true);
  assert.equal(samePicks([p("roll", "1")], [p("roll", "2")]), false);
  assert.equal(samePicks([p("roll", "1"), p("item", "4")], [p("item", "4"), p("roll", "1")]), false);
});

test("un oggetto si allega per id dell'istanza: al server va il ref, non il nome (D1, scelta 3047)", () => {
  // il candidato arriva dal server con ref = id della copia che il PG porta; il nome è solo l'etichetta
  const copia: Picked = { kind: "item", ref: "42", label: "Spada dell'Alba", detail: "Arma", rarity: null };
  assert.deepEqual(toRefs([copia]), [{ kind: "item", ref: "42" }]);
  // due copie con lo stesso nome restano due allegati
  const altra: Picked = { ...copia, ref: "43" };
  assert.equal(togglePick([copia], altra)?.length, 2);
});
