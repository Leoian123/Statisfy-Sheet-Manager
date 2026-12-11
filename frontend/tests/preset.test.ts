// D515, blocco 3 (P-6): l'editor dei preset (lib/preset.ts) e gli strati per id (lib/png.ts).
import { test } from "node:test";
import assert from "node:assert/strict";
import type { CatalogoPng, Strati } from "../src/api/png.ts";
import type { PresetDef, Telaio } from "../src/api/preset.ts";
import { conStrato, idStrato } from "../src/lib/png.ts";
import { corpoDa, erroreModulo, fonteDi, moduloDa, tipoFonte } from "../src/lib/preset.ts";

const telaio: Telaio = {
  rose: ["vuole", "difetto"], elenchi: ["sa", "no_tipici"], testi: ["descrizione", "giornata", "voce", "compito", "note"],
  scale: { corporatura: ["fragile", "normale", "robusta"], addestramento: ["nessuno", "improvvisato", "addestrato", "veterano"],
           profilo: ["bassa", "media", "alta"], ricchezza: ["povero", "modesto", "agiato", "ricco"] },
  statistiche: ["STR", "DEX", "VIT", "INT"], atteggiamenti: ["ostile", "diffidente", "indifferente", "interessato", "ben_disposto"],
  gradi: ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"], campi: [], conta: ["capo", "qualunque"], mestiere: "mestiere",
};

const fabbro: PresetDef = {
  id: 7, nome: "Fabbro", alias: [], descrizione: "lavora il ferro", archiviata: false, stato: "definita", aspetto_id: 3, aspetto: "Ruolo",
  eredita_id: 2, eredita: "Cittadino", base: false, nati: 0,
  dati: {
    corporatura: "robusta", addestramento: { sposta: -1 }, profilo: { STR: "alta", INT: { sposta: 1 } }, ricchezza: ["modesto", "agiato"],
    atteggiamento: { indifferente: 5, ben_disposto: -2 }, giornata: "alla forgia dall'alba", livello: [30, 65],
    mestiere: { nome: "Armi", grado: ["III", "VI"] }, nomi: { stile: "di paese", m: ["Ugo", "Lapo"], f: ["Ida"] },
    gruppi: { "Abilità": null }, canone: ["Bram Ferraguto"], longevita: null,
  },
  fonti: { livello: "PROPOSTA: come il cittadino", "rose.vuole": "FONTE Zona_Alba_Chiara" },
  pezzi: [
    { voce_id: 11, tipo: "spunto", nome: "lavoro", elenco: "vuole", modo: "aggiungi", gruppo: null, peso: null, probabilita: null, grado_min: null, grado_max: null, quantita_min: null, quantita_max: null },
    { voce_id: 12, tipo: "abilita", nome: "Forgia", elenco: "mestiere", modo: "aggiungi", gruppo: null, peso: null, probabilita: null, grado_min: 6, grado_max: 9, quantita_min: null, quantita_max: null },
    { voce_id: 13, tipo: "oggetto", nome: "Martello", elenco: null, modo: "aggiungi", gruppo: "Attrezzi", peso: 2, probabilita: 50, grado_min: null, grado_max: null, quantita_min: 1, quantita_max: 2 },
  ],
  ambiti: [{ voce_id: 20, tipo: "razza", nome: "Nano" }, { regno_id: 4, tipo: "organizzazione", nome: "Valeria" }],
};

test("un preset passa dal modulo e torna uguale al server", () => {
  const m = moduloDa(fabbro, telaio);
  assert.equal(erroreModulo(m), "");
  assert.equal(m.scale.addestramento, "s:-1");
  assert.equal(m.profilo.INT, "s:1");
  assert.deepEqual(m.fasce.livello, { da: "30", a: "65" });
  assert.equal(m.nomi.modo, "scritto");
  assert.equal(m.spunti.length, 1);
  assert.equal(m.pezzi.length, 2);
  assert.deepEqual(m.ambiti, ["v:20", "r:4"]);
  // ciò che non ha un campo resta in «Altro», compreso un null (i documenti tacciono)
  assert.deepEqual(JSON.parse(m.altro), { canone: ["Bram Ferraguto"], longevita: null });
  const c = corpoDa(m);
  assert.deepEqual(c.dati, fabbro.dati);
  assert.deepEqual(c.fonti, fabbro.fonti);
  assert.deepEqual(c.ambiti, [{ voce_id: 20 }, { regno_id: 4 }]);
  assert.deepEqual(c.pezzi?.map((p) => [p.voce_id, p.elenco, p.gruppo, p.grado_min, p.grado_max, p.quantita_max, p.probabilita]),
    [[11, "vuole", null, null, null, null, null], [12, "mestiere", null, 6, 9, null, null], [13, null, "Attrezzi", null, null, 2, 50]]);
});

test("il modulo dice il primo problema", () => {
  const m = moduloDa(fabbro, telaio);
  assert.match(erroreModulo({ ...m, nome: " " }), /nome/);
  assert.match(erroreModulo({ ...m, altro: "{x" }), /JSON/);
  assert.match(erroreModulo({ ...m, fasce: { ...m.fasce, anni: { da: "40", a: "" } } }), /minimo e massimo/);
  assert.match(erroreModulo({ ...m, fasce: { ...m.fasce, livello: { da: "70", a: "65" } } }), /non supera/);
  assert.match(erroreModulo({ ...m, pezzi: [{ ...m.pezzi[0], grado_min: "9", grado_max: "3" }] }), /grado minimo/);
  assert.match(erroreModulo({ ...m, pezzi: [{ ...m.pezzi[1], probabilita: "120" }] }), /probabilità/);
});

test("uno spunto nuovo viaggia per nome, gli altri per id", () => {
  const m = moduloDa(null, telaio);
  const c = corpoDa({ ...m, nome: "Mugnaio", spunti: [{ voce_id: null, nome: " la farina buona ", elenco: "vuole", modo: "solo" }] });
  assert.deepEqual(c.pezzi?.[0], { nome: "la farina buona", elenco: "vuole", modo: "solo", gruppo: null, peso: null, probabilita: null,
                                   grado_min: null, grado_max: null, quantita_min: null, quantita_max: null });
  assert.deepEqual(c.dati, {});
});

test("FONTE e PROPOSTA si leggono per percorso, anche da quello che lo contiene", () => {
  const f = [{ percorso: "livello", testo: "PROPOSTA: x" }, { percorso: "rose.vuole", testo: "FONTE Taratura §2" }];
  assert.equal(fonteDi(f, "livello.0"), "PROPOSTA: x");
  assert.equal(tipoFonte(fonteDi(f, "rose.vuole")), "fonte");
  assert.equal(fonteDi(f, "corporatura"), "");
});

const cat: CatalogoPng = {
  ruoli: [{ id: 7, chiave: "fabbro", nome: "Fabbro" }, { id: 2, chiave: "cittadino", nome: "Cittadino" }],
  eta: [{ id: 30, chiave: "adulto", nome: "Adulto" }], razze: [{ id: 20, chiave: "nano", nome: "Nano" }],
  regni: [{ id: 4, chiave: "valeria", nome: "Valeria" }, { id: 5, chiave: "mysteria", nome: "Mysteria" }],
  insediamenti: [{ id: 40, chiave: "villaggio", nome: "Villaggio" }, { id: 41, chiave: "citta", nome: "Città" }],
  zone: [{ id: 50, chiave: "alba-chiara", nome: "Alba Chiara", regno: "valeria", insediamento: "villaggio" }],
  modello_numeri: "creatura",
};
const bozza: Strati = { ruolo: "cittadino", eta: "adulto", razza: "umano", zona: "alba-chiara", regno: "", insediamento: "", ritocchi: [] };

test("gli strati si scelgono per id, con la chiave accanto", () => {
  assert.equal(idStrato(cat.ruoli, null, "fabbro"), 7);
  assert.equal(idStrato(cat.ruoli, 99, "fabbro"), 7);
  const b = conStrato(bozza, cat, "ruolo", 7);
  assert.equal(b.ruolo_id, 7);
  assert.equal(b.ruolo, "fabbro");
  // nessuna zona: tornano regno e tipo di luogo, per id
  const s = conStrato(b, cat, "zona", null);
  assert.deepEqual([s.zona, s.zona_id, s.regno, s.regno_id, s.insediamento, s.insediamento_id], ["", null, "valeria", 4, "villaggio", 40]);
  // scegliere il regno toglie la zona; scegliere la zona toglie regno e tipo
  const r = conStrato({ ...s, zona: "alba-chiara", zona_id: 50 }, cat, "regno", 5);
  assert.deepEqual([r.regno, r.zona, r.zona_id], ["mysteria", "", null]);
  const z = conStrato(r, cat, "zona", 50);
  assert.deepEqual([z.zona, z.zona_id, z.regno, z.regno_id], ["alba-chiara", 50, "", null]);
});
