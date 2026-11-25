import { test } from "node:test";
import assert from "node:assert/strict";
import { attachables, clampMod, filterGroups, fromRoll } from "../src/lib/attach.ts";

type Char = Parameters<typeof attachables>[0];

const dante = {
  derived: [{ key: "bonusFortuna", value: 13.33 }],
  totals: { LCK: 1333 },
  // le abilità del catalogo che conosce: un ramo sta sotto la sua skill
  abilita: [
    { id: 11, nome: "Lettura delle carte", tipo: "skill", grado: 4, profondita: 0, categoria: "Sociale", descrizione: "Vede i bari", mech_testo: "" },
    { id: 12, nome: "Lettura delle carte: Bluff", tipo: "skill", grado: 2, profondita: 1, categoria: "Sociale", descrizione: "", mech_testo: "Ritira un dado" },
  ],
  // le skill scritte sulla scheda prima del catalogo non si allegano più
  skills: [{ name: "Vecchia skill", lvl: 9, type: "Passiva" }],
  active_skills: [{ name: "Rilancio", lvl: 2, cost: "20 MP", effect: "Ritira un dado" }],
  // i titoli scritti sulla scheda prima del catalogo non si allegano più (passo 9): solo quelli del catalogo, per id
  titles: [{ name: "Titolo di prima", rarity: "Raro", bonus: { DEX: 10 } }],
  titoli: [{ id: 1, titolo_id: 40, nome: "Baro", descrizione: "", rarita: "raro", rarita_nome: "Raro", unico: false, archiviato: false,
             acquisito_at: "", concessioni: [], modificatori: [{ testo: "DEX +10" }, { testo: "LCK −5" }] }],
  talents: [{ name: "Re dei Giochi", rarity: "Epico", origin: "Evolutivo", effect: "Fortuna +25" }],
} as unknown as Char;

test("valori suggeriti: +2 per Grado, titoli 0, Re dei Giochi = bonus Fortuna", () => {
  const g = attachables(dante);
  assert.deepEqual(g.map((x) => x.label), ["Abilità", "Titoli", "Talenti"]);
  assert.equal(g[0].items[0].mod, 8);
  assert.equal(g[0].items[1].mod, 4);
  // un'abilità è un nodo: porta l'id dell'istanza, ed è quello che va al server
  assert.deepEqual(g[0].items.map((i) => [i.kind, i.istanza_id, i.key]), [["Abilità", 11, "ab:11"], ["Abilità", 12, "ab:12"]]);
  assert.match(g[0].items[1].sub, /^↳ /);
  assert.ok(!g.flatMap((x) => x.items).some((i) => i.name === "Vecchia skill" || i.name === "Rilancio"));
  assert.equal(g[1].items[0].mod, 0);
  assert.equal(g[1].items[0].text, "DEX +10, LCK −5");
  assert.deepEqual([g[1].items[0].kind, g[1].items[0].titolo_id, g[1].items[0].key], ["Titolo", 40, "ti:40"]);
  assert.ok(!g.flatMap((x) => x.items).some((i) => i.name === "Titolo di prima"));
  const re = g[2].items[0];
  assert.equal(re.mod, 13);
  assert.match(re.text, /LCK 1333\/100/);
});

test("senza Re dei Giochi il bonus Fortuna è una voce a parte; senza bonusFortuna niente voce", () => {
  const c = { ...dante, talents: [] } as unknown as Char;
  const g = attachables(c);
  assert.equal(g.at(-1)!.label, "Statistiche");
  assert.equal(g.at(-1)!.items[0].kind, "Fortuna");
  const none = attachables({ ...dante, talents: [], derived: [] } as unknown as Char);
  assert.ok(!none.some((x) => x.label === "Statistiche"));
});

test("PG vuoto: nessun gruppo", () => {
  assert.deepEqual(attachables({ derived: [], abilita: [], titoli: [], talents: [] } as unknown as Char), []);
});

test("clampMod", () => {
  assert.equal(clampMod(5.9), 5);
  assert.equal(clampMod(-5.9), -5);
  assert.equal(clampMod(5000), 999);
  assert.equal(clampMod(-5000), -999);
  assert.equal(clampMod(Number.NaN), 0);
  assert.equal(clampMod(Number("abc")), 0);
});

test("filterGroups cerca in nome, sottotitolo ed effetto e toglie i gruppi vuoti", () => {
  const g = attachables(dante);
  assert.equal(filterGroups(g, "  "), g);
  assert.deepEqual(filterGroups(g, "RITIRA").map((x) => x.label), ["Abilità"]);
  assert.deepEqual(filterGroups(g, "raro").flatMap((x) => x.items.map((i) => i.name)), ["Baro"]);
  assert.deepEqual(filterGroups(g, "nessuno"), []);
});

test("fromRoll rifà gli allegati con i valori usati e segnala quelli spariti", () => {
  const g = attachables(dante);
  const x = fromRoll({ reason: "Bluff al tavolo", call: "sotto", mods: [
    { kind: "Talento", name: "Re dei Giochi", mod: 20, text: "" },
    // un'abilità si ritrova con l'id dell'istanza: il nome può essere cambiato nel catalogo
    { kind: "Abilità", istanza_id: 11, name: "Un nome di prima", mod: 5000, text: "" },
    { kind: "Titolo", name: "Titolo evoluto e sparito", mod: 3, text: "" },
    // un titolo si ritrova con il suo id: il nome può essere cambiato nel catalogo
    { kind: "Titolo", titolo_id: 40, name: "Baro di prima", mod: 4, text: "" },
    // stesso nome ma è una skill di prima del catalogo: non deve agganciare l'abilità
    { kind: "Skill", name: "Lettura delle carte", mod: 1, text: "" },
    // un'abilità che il PG non conosce più
    { kind: "Abilità", istanza_id: 99, name: "Tolta", mod: 2, text: "" },
  ] }, g);
  assert.equal(x.reason, "Bluff al tavolo");
  assert.equal(x.call, "sotto");
  assert.deepEqual(Object.keys(x.attached).sort(), ["ab:11", "ta:Re dei Giochi", "ti:40"]);
  assert.equal(x.attached["ti:40"].mod, 4);
  assert.equal(x.attached["ta:Re dei Giochi"].mod, 20);
  assert.equal(x.attached["ab:11"].mod, 999);
  assert.deepEqual(x.missing, ["Titolo evoluto e sparito", "Lettura delle carte", "Tolta"]);
});

test("fromRoll di un tiro del Master senza dichiarazione né allegati", () => {
  const x = fromRoll({ reason: "", call: null, mods: [] }, attachables(dante));
  assert.deepEqual(x, { attached: {}, reason: "", call: null, missing: [] });
});
