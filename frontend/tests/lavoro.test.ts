// Il lavoro dell'artigiano (D643–D670): i moduli e le frasi del banco (lib/lavoro.ts).
import assert from "node:assert/strict";
import { test } from "node:test";
import type { LavoroIntero, PezzoDef, ProgettoDef, ScelteProposta, StimaLavoro } from "../src/api/lavoro.ts";
import { aggiungiDono, saperiDaDare } from "../src/lib/offerteDoni.ts";
import { testoPaghe, bozzaConcludi, bozzaPezzo, bozzaProgetto, bozzaProposta, bozzaRicetta, campiRicetta, corpoConcludi, corpoPezzo, corpoProgetto, corpoProposta, corpoRicetta, corpoStima, dettaglioStima, forzaScritta, testoMaestria, testoStima, nuoveUsate, promessaDa, promessaNuova, voceNuova, propostaDa, testoAccettata, copieMateriali, durataLavoro, mancano, mancanoAncora, nomeStato, potenzaDiPrima, primaGliAperti, sommaPotenze, tempoRicetta, testoPerche, testoTornano, mancaVersione, vociVersione } from "../src/lib/lavoro.ts";
import { activeSection, sections } from "../src/layout/nav.ts";

const pezzo = {
  id: 9, nome: "Lama più leggera", descrizione: "", abilita_id: 1, abilita_nome: "Forgia", statistica_id: 2, statistica_nome: "Forza", ausiliarie: [{ id: 3, nome: "Affilatura" }],
  difficolta: null, difetto_id: null, difetto_nome: null, deriva_da_id: null, deriva_da_nome: null, usato: false, archiviato: false,
  effetti: [{ cosa: "requisito", statistica_id: 2, abilita_id: null, status_id: null, valore: 8, nome: "Forza", testo: "Chiede Forza 8" }],
  materiali: [{ oggetto_id: 5, nome: "Acciaio", quantita: 2 }],
} as PezzoDef;

test("un pezzo riaperto e salvato senza toccarlo resta uguale, per id", () => {
  assert.deepEqual(corpoPezzo(bozzaPezzo(pezzo)), {
    nome: "Lama più leggera", descrizione: null, abilita_id: 1, statistica_id: 2, ausiliarie: [3], difficolta: null, difetto_id: null, deriva_da_id: null,
    effetti: [{ cosa: "requisito", statistica_id: 2, abilita_id: null, status_id: null, valore: 8 }], materiali: [{ oggetto_id: 5, quantita: 2 }],
  });
});

test("un pezzo dice che cosa manca", () => {
  const m = bozzaPezzo(pezzo);
  assert.match(corpoPezzo({ ...m, abilita: "" }) as string, /abilità/);
  assert.match(corpoPezzo({ ...m, ausiliarie: ["1"] }) as string, /diverse/);
  assert.match(corpoPezzo({ ...m, effetti: [{ cosa: "requisito", rif: "2", valore: "" }] }) as string, /requisito/);
  for (const valore of ["", "100"]) assert.match(corpoPezzo({ ...m, effetti: [{ cosa: "alleggerisce", rif: "2", valore }] }) as string, /su cento/); // D700
  const meno = corpoPezzo({ ...m, effetti: [{ cosa: "alleggerisce", rif: "2", valore: "20" }] });
  assert.deepEqual(typeof meno === "object" && meno.effetti, [{ cosa: "alleggerisce", statistica_id: 2, abilita_id: null, status_id: null, valore: 20 }]);
  assert.match(corpoPezzo({ ...m, materiali: [{ oggetto_id: "5", quantita: "0" }] }) as string, /quantità/);
  assert.equal(typeof corpoPezzo({ ...m, effetti: [{ cosa: "danno", rif: "", valore: "" }] }), "object");
  const uso = corpoPezzo({ ...m, effetti: [{ cosa: "uso", rif: "", valore: "" }] }); // D694: quanto fa quando lo si usa, senza indicare altro
  assert.deepEqual(typeof uso === "object" && uso.effetti, [{ cosa: "uso", statistica_id: null, abilita_id: null, status_id: null, valore: null }]);
  // D716: chi toglie dice quale status, e non ha un numero
  assert.match(corpoPezzo({ ...m, effetti: [{ cosa: "toglie", rif: "", valore: "" }] }) as string, /ogni riga/);
  const via = corpoPezzo({ ...m, effetti: [{ cosa: "toglie", rif: "7", valore: "3" }] });
  assert.deepEqual(typeof via === "object" && via.effetti, [{ cosa: "toglie", statistica_id: null, abilita_id: null, status_id: 7, valore: null }]);
});

test("D718: chi smonta non dice altro, e se va male si perdono i materiali, non ciò che si impara", () => {
  const via = corpoPezzo({ ...bozzaPezzo(pezzo), effetti: [{ cosa: "smonta", rif: "", valore: "" }] });
  assert.deepEqual(typeof via === "object" && via.effetti, [{ cosa: "smonta", statistica_id: null, abilita_id: null, status_id: null, valore: null }]);
  assert.equal(testoTornano([{ nome: "Ferro", quantita: 4 }]), "Tornano 4 Ferro");
  assert.match(testoTornano([]), /nessun/);
  assert.match(testoPerche("rotto", { nome: "Rivetti", punti: 0 }, true, true), /materiali/);
  assert.equal(testoPerche("rotto", { nome: "Rivetti", punti: 0 }, true), "L'oggetto si è rotto.");
});

test("D718: di una ricetta si legge che cosa si può spostare, e la stessa voce non sta nei due versi", () => {
  const voci = [{ voce: "tempo", nome: "Tempo", passi: 0, migliora: "−25%", non_migliora: null, peggiora: "+33%", non_peggiora: null },
    { voce: "requisiti", nome: "Requisiti", passi: 0, migliora: null, non_migliora: "non chiede niente", peggiora: null, non_peggiora: "non chiede niente" }] as Parameters<typeof vociVersione>[0];
  assert.deepEqual(vociVersione(voci, "migliora", ""), [{ voce: "tempo", ferma: false, testo: "Tempo: −25%" }, { voce: "requisiti", ferma: true, testo: "Requisiti: non chiede niente" }]);
  assert.equal(vociVersione(voci, "peggiora", "tempo")[0].ferma, true);
  assert.match(mancaVersione("", ""), /migliorare/);
  assert.match(mancaVersione("tempo", ""), /peggiorare/);
  assert.equal(mancaVersione("tempo", "materiali"), "");
});

test("un progetto senza oggetto di base rielabora una copia sola", () => {
  const p = { id: 1, nome: "Rifilatura", descrizione: "", oggetto_id: null, livello_richiesto: null, quanti: 1, deriva_da_id: null,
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
  const p = { id: 1, nome: "Spada", descrizione: "", oggetto_id: 3, livello_richiesto: null, quanti: 1, deriva_da_id: null,
    pezzi: [{ id: 9, nome: "x" }], requisiti: [], materiali: [], qualita_id: null, opera_id: 70, grado_richiesto: 4, classe_id: null } as unknown as ProgettoDef;
  const leggi = (b: object) => { const c = corpoProgetto({ ...bozzaProgetto(p), ...b }); assert.ok(typeof c === "object"); return campiRicetta(c, p); };
  assert.deepEqual(leggi({}), { qualita_id: null, grado_richiesto: 4, classe_id: null });
  assert.deepEqual(leggi({ opera: "" }), { qualita_id: null, grado_richiesto: 4, classe_id: null, opera_id: null });
  assert.deepEqual(leggi({ qualita: "8", opera: "" }), { qualita_id: 8, grado_richiesto: 4, classe_id: null });
  assert.match(corpoProgetto({ ...bozzaProgetto(p), grado: "0" }) as string, /grado/);
  assert.equal(tempoRicetta(5400), "1 ora e 30 min");
  assert.equal(tempoRicetta(86400 * 2 + 60), "3 giorni");
});

const lavoro = { proposta: { somma: 130, pezzi: [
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

test("il giocatore lascia vuoto ciò che non sa, il Master no (D645)", () => {
  const m = { ...bozzaProposta(null), nome: " Spada da duello ", promesse: [{ ...promessaNuova(), nome: "Lama più leggera" }, promessaDa("9")] };
  const c = corpoProposta(m, 1);
  assert.ok(typeof c === "object");
  assert.deepEqual([c.nome, c.oggetto_id, c.rielabora, c.grado_richiesto, c.quanti], ["Spada da duello", null, false, null, 1]);
  assert.deepEqual(c.pezzi, [{ nome: "Lama più leggera", descrizione: "", abilita_id: null, statistica_id: null, ausiliarie: [], difficolta: null, difetto_id: null,
    deriva_da_id: null, effetti: [], materiali: [] }, { pezzo_id: 9 }]);
  assert.match(corpoProposta(m, 1, true) as string, /oggetto di base/);
  assert.match(corpoProposta({ ...m, oggetto: "3" }, 1, true) as string, /«Lama più leggera»: Scegli l'abilità/);
  assert.match(corpoProposta({ ...m, promesse: [] }, 1) as string, /una promessa/);
  assert.match(corpoProposta({ ...m, promesse: [promessaNuova()] }, 1) as string, /promette/);
  assert.match(corpoProposta({ ...m, promesse: [promessaDa("9"), promessaDa("9")] }, 1) as string, /due volte/);
  // il Master la riapre: ciò che non tocca resta uguale, per id
  assert.deepEqual(corpoProposta(bozzaProposta(c), 1), c);
});

test("si parte da un progetto noto: pezzi e base suoi, nome del giocatore", () => {
  const noto = { id: 40, nome: "Spada", oggetto_id: 3, livello_richiesto: 5, quanti: 1, pezzi: [{ id: 9, nome: "Filo" }],
    requisiti: [{ statistica_id: 2, valore: 8 }], materiali: [{ oggetto_id: 5, quantita: 2 }] } as unknown as ScelteProposta["progetti"][number];
  const c = corpoProposta(propostaDa(noto, { ...bozzaProposta(null), nome: "Spada mia" }), 1);
  assert.ok(typeof c === "object");
  assert.deepEqual([c.nome, c.deriva_da_id, c.oggetto_id, c.livello_richiesto], ["Spada mia", 40, 3, 5]);
  assert.deepEqual([c.pezzi, c.requisiti, c.materiali], [[{ pezzo_id: 9 }], [{ statistica_id: 2, valore: 8 }], [{ oggetto_id: 5, quantita: 2 }]]);
});

test("la ricetta: il Master ne cambia i requisiti; si insegnano solo le ricette (D644, D691)", () => {
  const c = { pg_id: 1, progetto_id: 40, grado_richiesto: 4, classe_id: null, qualita_id: null, opera_id: 70 };
  assert.deepEqual(corpoRicetta(bozzaRicetta(c), c), c);
  assert.deepEqual(corpoRicetta({ ...bozzaRicetta(c), grado: "", classe: "6" }, c), { ...c, grado_richiesto: null, classe_id: 6 });
  assert.match(corpoRicetta({ ...bozzaRicetta(c), grado: "x" }, c) as string, /grado/);
  assert.match(testoAccettata("ricetta", { nome: "Spada", pg: "Eric" }), /^Eric sa la ricetta «Spada»/);
  const s = saperiDaDare({ progetti: [{ id: 1, nome: "Spada", come: "ricetta" }, { id: 2, nome: "Elmo", come: "preset" }], materiali: [{ id: 3, nome: "Ferro" }] });
  assert.deepEqual(s.map((x) => [x.id, x.tipo_nome]), [[1, "Ricetta"], [3, "Che cosa porta"]]);  // D724: anche ciò che si legge di un materiale
  assert.deepEqual(aggiungiDono([], s, "1")[0].sapere, undefined);
  assert.equal(aggiungiDono([], s, "3")[0].sapere, true);
});

test("nell'elenco dei lavori viene prima ciò che aspetta qualcuno", () => {
  const xx = ([["concluso", 5], ["in_corso", 4], ["annullato", 3], ["da_confermare", 2], ["in_corso", 1]] as [LavoroIntero["stato"], number][]).map(([stato, id]) => ({ stato, id }));
  assert.deepEqual(primaGliAperti(xx).map((x) => x.id), [2, 4, 1, 5, 3]);
  assert.equal(xx[0].id, 5);  // l'elenco di partenza non cambia
});

test("i lavori da confermare si contano nel menu del Master, non in quello del giocatore (D664)", () => {
  const conta = (role: "master" | "player") => {
    const sec = activeSection(sections({ role, charId: 1, tickets: 0, battle: false, lavori: 2 }), "/master/lavori");
    return [sec?.badge, sec?.tabs.find((t) => t.to === "/master/lavori")?.badge];
  };
  assert.deepEqual(conta("master"), [2, 2]);
  assert.ok(sections({ role: "player", charId: 1, tickets: 0, battle: false, lavori: 2 }).every((s) => !s.tabs.some((t) => t.badge)));
});

test("ciò che il catalogo non ha si nomina nella proposta (D692)", () => {
  const ing = voceNuova([], "skill", " Ingegneria "), molla = voceNuova([ing], "oggetto", "Molla");
  assert.deepEqual([ing.id, ing.nome, molla.id], ["-1", "Ingegneria", "-2"]);
  assert.equal(voceNuova([ing, molla], "skill", "ingegneria"), ing);  // la stessa parola non ne fa due
  const m = { ...bozzaProposta(null), nome: "Trappola", materiali: [{ oggetto_id: molla.id, quantita: "2" }],
    nuove: [ing, molla, voceNuova([ing, molla], "passiva", "Mai usata")], promesse: [{ ...promessaNuova(), nome: "Scatta", abilita: ing.id }] };
  assert.deepEqual(nuoveUsate(m).map((v) => v.nome), ["Ingegneria", "Molla"]);
  const c = corpoProposta(m, 1);
  assert.ok(typeof c === "object");
  assert.deepEqual(c.nuove, [{ id: -1, tipo: "skill", nome: "Ingegneria", descrizione: "", somiglia: [] }, { id: -2, tipo: "oggetto", nome: "Molla", descrizione: "", somiglia: [] }]);
  assert.deepEqual(corpoProposta(bozzaProposta(c), 1), c);
  // il Master sceglie un mestiere che c'è già: quello nuovo non serve più
  assert.deepEqual(nuoveUsate({ ...m, promesse: [{ ...m.promesse[0], abilita: "7" }] }).map((v) => v.nome), ["Molla"]);
  const con = (somiglia: typeof ing.somiglia) => corpoProposta({ ...m, nuove: [{ ...ing, somiglia }, molla] }, 1);
  assert.match(con([{ abilita_id: "", legame: "gemelle" }]) as string, /a quale mestiere/);
  assert.match(con([{ abilita_id: "3", legame: "gemelle" }, { abilita_id: "3", legame: "diverse" }]) as string, /due volte/);
  assert.match(testoAccettata("lavoro", { nome: "Trappola", pg: "Eric", nate: [{ nome: "Ingegneria" }] }), /è nata «Ingegneria»/);
});

test("l'ambizione si legge: una riga, il dettaglio, e quanta forza dare (D708)", () => {
  const p = { pezzo_id: 1, nome: "Lama", manca: false, forza: 60, massima: 600, rende: 72, tetto: 60, si_abbassa: true, difficolta: 72, riesce: 80 };
  const s = { rarita_id: 2, rarita: "Non comune", forza: 60, riesce: 80, promesse: [p], si_cambia: true, incognite: [],
    materiali: [{ oggetto_id: 5, nome: "Ferro", quantita: 2, righe: ["Danno +1"] }] } as unknown as StimaLavoro;
  assert.equal(testoStima(s), "Non comune · riesce 80 volte su 100");
  assert.equal(testoStima({ ...s, promesse: [p, p] }), "Non comune · riescono tutte 80 volte su 100");
  assert.equal(testoStima({ ...s, rarita: null, riesce: null }), "nessuna rarità");
  assert.equal(testoStima({ ...s, semplice: true }), "riesce 80 volte su 100"); // D716: chi raccoglie o aggiusta
  assert.equal(dettaglioStima(s), "Lama: 80 su 100, forza 72\nFerro × 2 porta Danno +1");
  assert.deepEqual(["", " ", "600", "900", "60,5", "0", "x"].map((v) => forzaScritta(v, 600)), [null, null, null, null, 60.5, undefined, undefined]);
  // D712: chi è maestro di una promessa la rende più forte, e il tooltip lo dice con il numero del Master
  assert.match(testoMaestria({ maestria: 10 }), /^Maestria X · tempo e fatica divisi per 10 · rende il 45% in più$/);
  assert.equal(testoMaestria({ maestria: 1 }), "Maestria I");
  // mentre si compone i nomi possono mancare; il resto no
  const m = { ...bozzaProposta(null), promesse: [promessaNuova(), promessaDa("9")] };
  const c = corpoStima(m, 1);
  assert.ok(typeof c === "object" && c.pezzi.length === 2);
  assert.match(corpoStima({ ...m, promesse: [] }, 1) as string, /una promessa/);
});

test("D720: le paghe si leggono una per persona", () => {
  const marta = { tipo: "png" as const, id: 4, nome: "Marta" };
  assert.equal(testoPaghe([{ scambio_id: 1, a: marta, quanto: 20 }, { scambio_id: 2, a: null, quanto: 5 }, { scambio_id: 3, a: marta, quanto: 10 }]), "Marta 30, fuori dal gioco 5");
});
