// Il lavoro dell'artigiano (D643–D670): i moduli e le frasi del banco (lib/lavoro.ts).
import assert from "node:assert/strict";
import { test } from "node:test";
import type { LavoroIntero, PezzoDef, ProgettoDef } from "../src/api/lavoro.ts";
import { bozzaConcludi, bozzaPezzo, bozzaProgetto, campiRicetta, corpoConcludi, corpoPezzo, corpoProgetto, copieMateriali, durataLavoro, mancano, mancanoAncora, nomeStato, potenzaDiPrima, sommaPotenze, tempoRicetta, testoPerche } from "../src/lib/lavoro.ts";

const pezzo = {
  id: 9, nome: "Lama più leggera", descrizione: "", abilita_id: 1, abilita_nome: "Forgia", statistica_id: 2, statistica_nome: "Forza", ausiliarie: [{ id: 3, nome: "Affilatura" }],
  difficolta: null, difetto_id: null, difetto_nome: null, deriva_da_id: null, deriva_da_nome: null, usato: false, archiviato: false,
  effetti: [{ cosa: "requisito", statistica_id: 2, abilita_id: null, valore: 8, nome: "Forza", testo: "Chiede Forza 8" }],
  materiali: [{ oggetto_id: 5, nome: "Acciaio", quantita: 2 }],
} as PezzoDef;

test("un pezzo riaperto e salvato senza toccarlo resta uguale, per id", () => {
  assert.deepEqual(corpoPezzo(bozzaPezzo(pezzo)), {
    nome: "Lama più leggera", descrizione: null, abilita_id: 1, statistica_id: 2, ausiliarie: [3], difficolta: null, difetto_id: null, deriva_da_id: null,
    effetti: [{ cosa: "requisito", statistica_id: 2, abilita_id: null, valore: 8 }], materiali: [{ oggetto_id: 5, quantita: 2 }],
  });
});

test("un pezzo dice che cosa manca", () => {
  const m = bozzaPezzo(pezzo);
  assert.match(corpoPezzo({ ...m, abilita: "" }) as string, /abilità/);
  assert.match(corpoPezzo({ ...m, ausiliarie: ["1"] }) as string, /diverse/);
  assert.match(corpoPezzo({ ...m, effetti: [{ cosa: "requisito", rif: "2", valore: "" }] }) as string, /requisito/);
  assert.match(corpoPezzo({ ...m, materiali: [{ oggetto_id: "5", quantita: "0" }] }) as string, /quantità/);
  assert.equal(typeof corpoPezzo({ ...m, effetti: [{ cosa: "danno", rif: "", valore: "" }] }), "object");
});

test("un progetto senza oggetto di base rielabora una copia sola", () => {
  const p = { id: 1, nome: "Rifilatura", descrizione: "", oggetto_id: null, rarita_id: 4, livello_richiesto: null, quanti: 1, deriva_da_id: null,
    pezzi: [{ id: 9, nome: "x" }], requisiti: [], materiali: [] } as unknown as ProgettoDef;
  const m = bozzaProgetto(p);
  assert.equal(m.rielabora, true);
  const c = corpoProgetto({ ...m, quanti: "5" });
  assert.ok(typeof c === "object" && c.oggetto_id === null && c.quanti === 1);
  assert.match(corpoProgetto({ ...m, rielabora: false }) as string, /oggetto di base/);
  assert.match(corpoProgetto({ ...m, pezzi: ["9", "9"] }) as string, /due volte/);
  assert.equal(bozzaProgetto(null).rielabora, false);
});

test("la ricetta si cambia da sola, e una qualità nuova non rimanda l'opera di prima", () => {
  const p = { id: 1, nome: "Spada", descrizione: "", oggetto_id: 3, rarita_id: 4, livello_richiesto: null, quanti: 1, deriva_da_id: null,
    pezzi: [{ id: 9, nome: "x" }], requisiti: [], materiali: [], qualita_id: null, opera_id: 70, grado_richiesto: 4, classe_id: null } as unknown as ProgettoDef;
  const leggi = (b: object) => { const c = corpoProgetto({ ...bozzaProgetto(p), ...b }); assert.ok(typeof c === "object"); return campiRicetta(c, p); };
  assert.deepEqual(leggi({}), { qualita_id: null, grado_richiesto: 4, classe_id: null });
  assert.deepEqual(leggi({ opera: "" }), { qualita_id: null, grado_richiesto: 4, classe_id: null, opera_id: null });
  assert.deepEqual(leggi({ qualita: "8", opera: "" }), { qualita_id: 8, grado_richiesto: 4, classe_id: null });
  assert.match(corpoProgetto({ ...bozzaProgetto(p), grado: "0" }) as string, /grado/);
  assert.equal(tempoRicetta(5400), "1 ora e 30 min");
  assert.equal(tempoRicetta(86400 * 2 + 60), "3 giorni");
});

const lavoro = { pagato: 0, proposta: { somma: 130, pezzi: [
  { pezzo_id: 9, nome: "Filo", riuscito: true, rotto: false, qualita_id: 2, potenza: 80, difetto: true, difetto_id: null },
  { pezzo_id: 10, nome: "Manico", riuscito: false, rotto: true, qualita_id: 1, potenza: 40, difetto: true, difetto_id: null }], rarita_id: 4 } } as unknown as LavoroIntero;

test("la conferma: un difetto senza nome si sceglie, una promessa mancata non porta qualità", () => {
  const m = bozzaConcludi(lavoro);
  assert.match(corpoConcludi(m) as string, /quale/);
  const c = corpoConcludi({ ...m, righe: m.righe.map((r) => (r.difetto ? { ...r, difettoId: "77" } : r)) });
  assert.ok(typeof c === "object");
  assert.deepEqual(c.pezzi, [
    { pezzo_id: 9, riuscito: true, rotto: false, qualita_id: 2, potenza: 80, difetto_id: 77 },
    { pezzo_id: 10, riuscito: false, rotto: true, qualita_id: null, potenza: null, difetto_id: null }]);
  assert.ok(!("nome" in c) && !("rarita_id" in c) && !("valore" in c));
  const scala = [{ id: 1, nome: "Vecchia", archiviata: true }, { id: 2, nome: "Scadente", archiviata: false }];
  assert.match(corpoConcludi(m, scala) as string, /Scadente con un difetto si rompe/);
  assert.equal(potenzaDiPrima(lavoro), 50);
  assert.equal(sommaPotenze(m, 50), 130);
});

test("l'avviso dice il rischio, non il difetto", () => {
  assert.match(testoPerche("avviso", { nome: "Filo", punti: -1 }), /può rompersi.*può restarci un difetto/);
  assert.match(testoPerche("uno", { nome: "Filo", punti: 2 }), /2 punti/);
  assert.deepEqual([4634, 7200, 20].map(durataLavoro), ["1 ora e 17 min", "2 ore", "1 min"]);
  assert.equal(nomeStato("in_corso"), "Al banco");
  assert.deepEqual(mancano({ materiali: [{ oggetto_id: 5, nome: "Acciaio", quantita: 2, ha: 1, opere: [] }] }), ["Acciaio 1/2"]);
  const spada = { oggetto_id: 7, nome: "Spada", quantita: 2, ha: 1, opere: [{ istanza_id: 9, oggetto_id: 8, nome: "Lama", qualita: "Buono", quantita: 1, indossata: false, valore: 5 }] };
  assert.deepEqual(mancano({ materiali: [spada] }), []);
  assert.match(mancanoAncora([spada], {}), /^Spada: /);
  assert.equal(mancanoAncora([spada], { 7: { 9: 1 } }), "");
  assert.deepEqual(copieMateriali({ 7: { 9: 1 } }), [{ istanza_id: 9, quantita: 1 }]);
});
