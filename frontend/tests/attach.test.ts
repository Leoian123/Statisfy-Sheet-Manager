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
             acquisito_at: "",
             // il bonus di un titolo è la passiva che concede (D82): si legge dalle sue righe
             concessioni: [{ id: 1, oggetto: "Baro", vincolata: false, modificatori: [{ testo: "DEX +10" }, { testo: "LCK −5" }] }] }],
  // i talenti scritti sulla scheda prima del catalogo non si allegano più (passo 10): solo quelli del catalogo, per id.
  // Questo si chiama come il titolo «Re dei Giochi»: il nome non deve contare nulla
  talents: [{ name: "Re dei Giochi", rarity: "Epico", origin: "Evolutivo", effect: "Fortuna +25" }],
  talenti: [{ id: 3, talento_id: 71, nome: "Re dei Giochi", descrizione: "Vince spesso.", rarita: "epico", rarita_nome: "Epico",
              archiviato: false, acquisito_at: "", concessioni: [] }],
} as unknown as Char;

test("valori suggeriti: +2 per Grado, titoli e talenti 0, il Bonus Fortuna è una voce a parte", () => {
  const g = attachables(dante);
  assert.deepEqual(g.map((x) => x.label), ["Abilità", "Titoli", "Talenti", "Statistiche"]);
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
  // un talento si allega con il suo id e vale 0, comunque si chiami: nessun nome è riconosciuto
  const re = g[2].items[0];
  assert.deepEqual([re.kind, re.talento_id, re.key, re.mod, re.text], ["Talento", 71, "ta:71", 0, "Vince spesso."]);
  assert.equal(g[2].items.length, 1);
  const f = g[3].items[0];
  assert.deepEqual([f.kind, f.mod, f.sub], ["Fortuna", 13, "ora +13,33"]);
});

test("il Bonus Fortuna c'è per chi ha quel valore sulla scheda, con o senza talenti", () => {
  const g = attachables({ ...dante, talenti: [] } as unknown as Char);
  assert.deepEqual(g.map((x) => x.label), ["Abilità", "Titoli", "Statistiche"]);
  assert.equal(g.at(-1)!.items[0].kind, "Fortuna");
  const none = attachables({ ...dante, derived: [] } as unknown as Char);
  assert.ok(!none.some((x) => x.label === "Statistiche"));
});

test("PG vuoto: nessun gruppo", () => {
  assert.deepEqual(attachables({ derived: [], abilita: [], titoli: [], talenti: [], talents: [] } as unknown as Char), []);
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
    // un talento si ritrova con il suo id: il nome può essere cambiato nel catalogo
    { kind: "Talento", talento_id: 71, name: "Un nome di prima", mod: 20, text: "" },
    // un talento allegato per nome prima del catalogo non aggancia quello del catalogo che si chiama uguale
    { kind: "Talento", name: "Re dei Giochi", mod: 7, text: "" },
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
  assert.deepEqual(Object.keys(x.attached).sort(), ["ab:11", "ta:71", "ti:40"]);
  assert.equal(x.attached["ti:40"].mod, 4);
  assert.equal(x.attached["ta:71"].mod, 20);
  assert.equal(x.attached["ab:11"].mod, 999);
  assert.deepEqual(x.missing, ["Re dei Giochi", "Titolo evoluto e sparito", "Lettura delle carte", "Tolta"]);
});

test("fromRoll di un tiro del Master senza dichiarazione né allegati", () => {
  const x = fromRoll({ reason: "", call: null, mods: [] }, attachables(dante));
  assert.deepEqual(x, { attached: {}, reason: "", call: null, missing: [] });
});
