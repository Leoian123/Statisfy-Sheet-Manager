// D368: nell'editor delle meccaniche ogni voce (tipo di danno, statistica, sfera, risorsa, abilità citata, specie,
// etichetta) si sceglie per id. Funzioni pure di src/lib/vociMech.ts (docs/migrazione/REGOLE/etichette.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import type { CatalogoVoci, VociMech } from "../src/api/mech.ts";
import {
  aggiungiVoce, chiaveDi, citabili, fuoriCatalogo, nomeNoto, nomeVoce, opzioniVoci, registraVoci, rifVoce, unisci,
} from "../src/lib/vociMech.ts";

const etichette = (): CatalogoVoci => ({
  "voce:40": { nome: "Proiettile", alias: ["Dardo"], gruppo: "Etichette" },
  "voce:19": { nome: "Vis", alias: ["Forza magica"], gruppo: "Sfere" },
  "voce:41": { nome: "Àrma", gruppo: "Etichette", abbozzo: true },
});
const voci = (): VociMech => ({
  tipi_danno: { fisico: { nome: "fisico", gruppo: "Di sistema" }, "voce:19": { nome: "Vis", gruppo: "Sfere" } },
  statistiche: { "voce:3": { nome: "Fede", alias: ["FED"] } },
  stat_combattimento: { precisione: { nome: "Precisione", alias: ["precisione"], gruppo: "Combattimento" } },
  sfere: { "voce:19": { nome: "Vis" } },
  risorse: { "voce:8": { nome: "MP", alias: ["Mana"] } },
  abilita: { attacco: { nome: "Attacco", gruppo: "Motore" }, "voce:70": { nome: "Dardo Arcano", gruppo: "Incantesimo" } },
  specie: { "voce:90": { nome: "Lupo", abbozzo: true } },
  etichette: etichette(),
});

test("D368: la chiave è il riferimento; un nome scritto prima si riconosce per nome o altro nome", () => {
  const cat = etichette();
  assert.equal(chiaveDi(cat, "voce:40"), "voce:40");
  assert.equal(chiaveDi(cat, "proiettile"), "voce:40", "maiuscole a parte");
  assert.equal(chiaveDi(cat, "dardo"), "voce:40", "un altro nome");
  assert.equal(chiaveDi(cat, "arma"), "voce:41", "accenti a parte");
  assert.equal(chiaveDi(cat, "Tuono"), "", "un nome che il catalogo non ha");
  assert.equal(chiaveDi(cat, ""), "");
  assert.equal(fuoriCatalogo(cat, "Tuono"), true);
  assert.equal(fuoriCatalogo(cat, "voce:40"), false);
  assert.equal(fuoriCatalogo(cat, undefined), false, "vuoto non è fuori dal catalogo");
  assert.equal(nomeVoce(cat, "voce:19"), "Vis");
  assert.equal(nomeVoce(cat, "Tuono"), "Tuono", "ciò che non si trova si mostra com'è");
  assert.equal(nomeVoce(null, "voce:19"), "voce:19");
});

test("D368: le opzioni sono per gruppo, nell'ordine in cui arrivano, e un abbozzo lo dice", () => {
  const o = opzioniVoci(etichette());
  assert.deepEqual(o.map((x) => [x.value, x.gruppo]), [["voce:41", "Etichette"], ["voce:40", "Etichette"], ["voce:19", "Sfere"]]);
  assert.match(o[0].dettaglio ?? "", /Abbozzo/);
  assert.deepEqual(o[1].alias, ["Dardo"]);
});

test("D368: le abilità citate comprendono l'attacco base e le etichette con il #", () => {
  const c = citabili(voci());
  assert.equal(c["attacco"].nome, "Attacco");
  assert.equal(c["#voce:40"].nome, "#Proiettile");
  assert.equal(chiaveDi(c, "#proiettile"), "#voce:40", "un'etichetta citata per nome, con il #");
  assert.equal(chiaveDi(c, "Proiettile"), "", "senza # non è un'etichetta citata");
  assert.equal(chiaveDi(c, "dardo arcano"), "voce:70");
});

test("D368: la statistica di «Modifica statistica» viene da tre vocabolari, ognuno con il suo gruppo", () => {
  const v = voci();
  const u = unisci([v.stat_combattimento, "Di combattimento"], [v.statistiche, "Del catalogo"], [v.tipi_danno, "Tipi di danno"]);
  assert.deepEqual(Object.keys(u), ["precisione", "voce:3", "fisico", "voce:19"]);
  assert.equal(u["voce:3"].gruppo, "Del catalogo");
  assert.equal(chiaveDi(u, "FED"), "voce:3", "il codice è un altro nome");
});

test("D368: una voce creata al volo entra nel vocabolario come abbozzo, e il riepilogo ne dice il nome", () => {
  const v = voci();
  aggiungiVoce(v.etichette, rifVoce(55), "Tuono", "Etichette");
  assert.deepEqual(v.etichette["voce:55"], { nome: "Tuono", abbozzo: true, gruppo: "Etichette" });
  registraVoci(v);
  assert.equal(nomeNoto("etichette", "voce:55"), "Tuono");
  assert.equal(nomeNoto("etichette", "#voce:40"), "#Proiettile");
  assert.equal(nomeNoto("specie", "voce:90"), "Lupo");
  assert.equal(nomeNoto("risorse", "voce:999"), "voce:999", "prima che il vocabolario la conosca: il riferimento");
});
