import { test } from "node:test";
import assert from "node:assert/strict";
import type { Concedibili, Concessione, TitoloDef } from "../src/api/titoli.ts";
import { avvisoSenzaLimite, bonusDa, bonusDi, bonusTesti, bozzaConcDa, bozzaConcVuota, dettaglioTitolo, erroreConcessioni, motivoNonDare, oggettoDi, righeConcDa } from "../src/lib/titoli.ts";
import { AIUTO_BONUS, bozzaStatDa, bozzaStatVuota, concedibiliDi, erroreStatistiche, GRUPPI_CONC, gruppoDi, perGruppo, righeStatDa, testiStatistiche } from "../src/lib/statisticheFonte.ts";

const CAT: Concedibili = {
  abilita: [{ id: 93, nome: "Re dei Giochi", tipo: "passiva", x: 10, archiviata: false }, { id: 7, nome: "Spada", tipo: "skill", x: 5, archiviata: false }],
  status: [{ id: 92, nome: "All In", archiviata: false }],
};

test("una concessione salvata torna una bozza e la bozza torna la stessa riga", () => {
  const c: Concessione = { id: 3, fonte_id: 95, oggetto_id: 7, oggetto: "Spada", oggetto_tipo: "abilita", oggetto_sottotipo: "skill",
    archiviato: false, vincolata: false, parametri: { grado: 3 }, modificatori: [], testo: "" };
  const b = bozzaConcDa(c);
  assert.deepEqual([b.oggetto, b.grado, b.vincolata], ["a:7", "3", false]);
  assert.deepEqual(righeConcDa([b]), [{ id: 3, oggetto_id: 7, vincolata: false, parametri: { grado: 3 } }]);
  assert.deepEqual(oggettoDi({ ...bozzaConcVuota(), oggetto: "s:92" }), { tipo: "status", id: 92 });
});

test("le righe nuove vanno senza id e senza parametri vuoti; la durata solo se non è vincolata", () => {
  assert.equal(bozzaConcVuota().vincolata, false);  // D80: il predefinito è «non vincolata»
  const tratto = { ...bozzaConcVuota(), oggetto: "s:92", vincolata: true, stack: "2", durata: "" };
  const dot = { ...bozzaConcVuota(), oggetto: "s:92", valore: "1,5", durata: "60" };
  assert.deepEqual(righeConcDa([{ ...bozzaConcVuota(), oggetto: "a:93", vincolata: true }, tratto]),
                   [{ oggetto_id: 93, vincolata: true, parametri: null }, { oggetto_id: 92, vincolata: true, parametri: { stack: 2 } }]);
  assert.deepEqual(righeConcDa([dot])[0].parametri, { valore: 1.5, durata_s: 60 });
});

test("che cosa manca alle concessioni", () => {
  const v = bozzaConcVuota();
  assert.equal(erroreConcessioni([], CAT), "");
  assert.match(erroreConcessioni([v], CAT), /scegli che cosa concede/);
  assert.match(erroreConcessioni([{ ...v, oggetto: "a:7", grado: "6" }], CAT), /da 1 a 5/);
  assert.equal(erroreConcessioni([{ ...v, oggetto: "a:7", grado: "5" }], CAT), "");
  assert.match(erroreConcessioni([{ ...v, oggetto: "a:7" }, { ...v, oggetto: "a:7" }], CAT), /due volte/);
  assert.match(erroreConcessioni([{ ...v, oggetto: "s:92", vincolata: true, durata: "60" }], CAT), /vincolato non ha durata/);
  assert.equal(erroreConcessioni([{ ...v, oggetto: "s:92", durata: "60" }], CAT), "");
  assert.match(erroreConcessioni([{ ...v, oggetto: "s:92", stack: "0" }], CAT), /stack/);
});

test("perché un titolo non si dà, e il dettaglio da leggere", () => {
  const t: TitoloDef = { id: 95, nome: "Re dei Giochi", descrizione: "Il primo a sbloccare la Fortuna", rarita: null, rarita_nome: "",
    unico: true, alias: [], stato: "definita", archiviata: false, possessori: [{ id: 6, nome: "Dante" }],
    concessioni: [{ id: 1, fonte_id: 95, oggetto_id: 93, oggetto: "Re dei Giochi", oggetto_tipo: "abilita",
      oggetto_sottotipo: "passiva", archiviato: false, vincolata: true, parametri: null,
      modificatori: [{ testo: "Bonus Fortuna sui tiri: divisore = 50" }] as TitoloDef["concessioni"][number]["modificatori"],
      testo: "Re dei Giochi (passiva) · finché ha la fonte" }] };
  assert.match(motivoNonDare(t, 1), /unico: lo possiede già Dante/);
  assert.match(motivoNonDare(t, 6), /già/);
  assert.equal(motivoNonDare({ ...t, possessori: [] }, 1), "");
  assert.match(motivoNonDare({ ...t, possessori: [], archiviata: true }, 1), /Archiviato/);
  const d = dettaglioTitolo(t);
  assert.match(d, /Rarità: non definita · unico/);
  assert.match(d, /Concede: Re dei Giochi \(passiva\)/);
  // D82: il bonus di un titolo è la passiva che concede, e si legge con il suo nome
  assert.match(d, /Ai numeri: Re dei Giochi: Bonus Fortuna sui tiri: divisore = 50/);
  assert.deepEqual(bonusDi(t.concessioni).map((m) => m.testo), ["Bonus Fortuna sui tiri: divisore = 50"]);
  assert.deepEqual(bonusTesti([{ ...t.concessioni[0], vincolata: false }]), ["Re dei Giochi: Bonus Fortuna sui tiri: divisore = 50 (resta)"]);
  // il bonus scritto nell'editor: nessuna riga = nessun bonus; il nome vuoto lo propone il server
  assert.deepEqual(bonusDa([], "x", false), []);
  const riga = { bersaglio_tipo: "statistica" as const, statistica_id: 1, tipo: "somma" as const, valore: 5 };
  assert.deepEqual(bonusDa([riga], "  ", true), [{ vincolata: true, modificatori: [riga] }]);
  assert.deepEqual(bonusDa([riga], " Forza del drago ", false), [{ nome: "Forza del drago", vincolata: false, modificatori: [riga] }]);
  assert.match(d, /Lo possiede: Dante/);
});

test("D90: il limite di consegne e l'avviso per lo status che consegna un'abilità senza limite", () => {
  const c: Concessione = { id: 3, fonte_id: 95, oggetto_id: 7, oggetto: "Spada", oggetto_tipo: "abilita", oggetto_sottotipo: "skill",
    archiviato: false, vincolata: false, parametri: null, modificatori: [], testo: "", limite_consegne: 1 };
  const b = bozzaConcDa(c);
  assert.equal(b.limite, "1");
  assert.deepEqual(righeConcDa([b]), [{ id: 3, oggetto_id: 7, vincolata: false, parametri: null, limite_consegne: 1 }]);
  // vuoto vuol dire «senza limite», non zero: il campo non si manda
  assert.deepEqual(righeConcDa([{ ...b, limite: "" }]), [{ id: 3, oggetto_id: 7, vincolata: false, parametri: null }]);
  assert.match(erroreConcessioni([{ ...b, limite: "0" }], CAT), /limite di consegne/);
  assert.equal(erroreConcessioni([b], CAT), "");
  // l'avviso: solo uno status, solo un'abilità consegnata (non vincolata), solo senza limite
  const senza = { ...b, limite: "" };
  assert.match(avvisoSenzaLimite(senza, true), /insight/);
  assert.deepEqual([avvisoSenzaLimite(senza, false), avvisoSenzaLimite(b, true), avvisoSenzaLimite({ ...senza, vincolata: true }, true),
                    avvisoSenzaLimite({ ...senza, oggetto: "s:92" }, true)], ["", "", "", ""]);
});

test("D113 §3: le statistiche che una fonte dà, dalla bozza alla riga e ritorno", () => {
  const cat = [{ id: 1, codice: "STR", nome: "Forza", archiviata: false }, { id: 9, codice: "LCK", nome: "Fortuna", archiviata: false }];
  const salvata = { id: 4, statistica_id: 9, nome: "Fortuna", codice: "LCK", valore: 10.5, vincolata: true, testo: "" };
  const b = bozzaStatDa(salvata);
  assert.deepEqual(b, { statistica: "9", valore: "10,5", vincolata: true });
  assert.deepEqual(righeStatDa([b, { statistica: "1", valore: "−2", vincolata: false }]),
                   [{ statistica_id: 9, valore: 10.5, vincolata: true }, { statistica_id: 1, valore: -2, vincolata: false }]);
  assert.equal(bozzaStatVuota().vincolata, false);  // D80: il predefinito è «non vincolata»
  assert.equal(erroreStatistiche([b], cat), "");
  assert.match(erroreStatistiche([bozzaStatVuota()], cat), /scegli quale statistica/);
  assert.match(erroreStatistiche([{ ...b, valore: "0" }], cat), /non può essere 0/);
  assert.match(erroreStatistiche([{ ...b, valore: "tanto" }], cat), /è un numero/);
  assert.match(erroreStatistiche([b, { ...b, valore: "3" }], cat), /due volte/);
  assert.deepEqual(testiStatistiche([salvata, { ...salvata, codice: "STR", valore: -2, vincolata: false }]), ["LCK +10,5", "STR −2 (resta)"]);
  assert.match(AIUTO_BONUS, /Statistiche che dà/);
});

test("D113 §3: ciò che una fonte concede si mostra in tre gruppi: passive, attive, il resto", () => {
  const cat: Concedibili = { ...CAT, abilita: [...CAT.abilita, { id: 94, nome: "All In", tipo: "attiva", x: 10, archiviata: false }] };
  const v = bozzaConcVuota();
  const righe = [{ ...v, oggetto: "s:92" }, { ...v, oggetto: "a:94" }, { ...v, oggetto: "a:93" }, { ...v, oggetto: "a:7" }, v];
  const g = perGruppo(righe, cat);
  assert.deepEqual(g.passive.map((b) => b.oggetto), ["a:93"]);
  assert.deepEqual(g.attive.map((b) => b.oggetto), ["a:94"]);
  assert.deepEqual(g.altro.map((b) => b.oggetto), ["s:92", "a:7", ""]);
  assert.equal(gruppoDi(v, cat), null);
  assert.deepEqual(concedibiliDi("passive", cat), { abilita: [cat.abilita[0]], status: [] });
  assert.deepEqual(concedibiliDi("attive", cat).abilita.map((a) => a.id), [94]);
  assert.deepEqual(concedibiliDi("altro", cat), { abilita: [cat.abilita[1]], status: cat.status });
  assert.deepEqual(GRUPPI_CONC.map((x) => x.titolo), ["Abilità passive concesse", "Abilità attive concesse", "Altro che concede"]);
});

test("D703: la condizione sul grado si legge, si controlla e si rimanda", () => {
  const c: Concessione = { id: 3, fonte_id: 95, oggetto_id: 92, oggetto: "Morso", oggetto_tipo: "status", oggetto_sottotipo: null,
    archiviato: false, vincolata: true, parametri: { valore: 9 }, modificatori: [], testo: "", vale_se: "studiato",
    se_abilita_id: 7, se_abilita: "Anima", se_grado_da: null, se_grado_sotto: 5 };
  const riga = { id: 3, oggetto_id: 92, vincolata: true, parametri: { valore: 9 }, vale_se: "studiato", se_abilita_id: 7, se_grado_sotto: 5 };
  assert.deepEqual(righeConcDa([bozzaConcDa(c)]), [riga]);
  assert.deepEqual(righeConcDa([bozzaConcDa({ ...c, se_grado_da: 2 })]), [{ ...riga, se_grado_da: 2 }]);
  const b = bozzaConcDa(c);
  assert.equal(erroreConcessioni([b], CAT), "");
  assert.match(erroreConcessioni([{ ...b, se: { ...b.se!, abilita: "" } }], CAT), /scegli l'abilità/);
  assert.match(erroreConcessioni([{ ...b, se: { ...b.se!, grado: "" } }], CAT), /grado della condizione/);
  assert.deepEqual(righeConcDa([{ ...b, se: { abilita: "a:7", verso: "da", grado: "3" } }])[0].se_grado_da, 3);
});
