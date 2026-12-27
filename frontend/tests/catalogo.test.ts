import { test } from "node:test";
import assert from "node:assert/strict";
import type { ContestoDef, FormulaDef, RisorsaDef, SezStatus, SferaDef, StatusCat } from "../src/api/catalogo.ts";
import {
  applicazioneDa, cerca, dettaglioRisorsa, type BozzaApplicazione, dettaglioSfera, dettaglioStatus, durataParti, durataTesto, flagEreditati, formulaCorpo, formulaModulo,
  formulaTesto, formulaVuota, giudizioDi, possibiliGenitori, problemaFormula, secondiDi, sottoContesto, sottoStatus,
} from "../src/lib/catalogo.ts";

const voce = (id: number, nome: string, alias: string[] = [], archiviata = false) => ({ id, nome, alias, archiviata });

test("la ricerca guarda nome, altri nomi e i testi in più; nasconde le archiviate e ordina per nome", () => {
  const lista = [voce(1, "Vita"), voce(2, "Àbaco", ["Conta"]), voce(3, "Zelo", [], true)];
  assert.deepEqual(cerca(lista, "", false).map((v) => v.nome), ["Àbaco", "Vita"]);
  assert.deepEqual(cerca(lista, "CONTA", false).map((v) => v.id), [2]);
  assert.deepEqual(cerca(lista, "zel", true).map((v) => v.id), [3]);
  assert.deepEqual(cerca(lista, "hp", false, (v) => [v.id === 1 ? "HP" : ""]).map((v) => v.id), [1]);
});

test("le durate si scrivono nell'unità più comoda e tornano secondi interi", () => {
  assert.deepEqual(durataParti(18), { valore: "3", unita: "turni" });
  assert.deepEqual(durataParti(3600), { valore: "1", unita: "ore" });
  assert.deepEqual(durataParti(90), { valore: "15", unita: "turni" });
  assert.deepEqual(durataParti(90, 6, false), { valore: "90", unita: "secondi" });
  assert.deepEqual(durataParti(null), { valore: "", unita: "turni" });
  assert.equal(secondiDi(3, "turni"), 18);
  assert.equal(secondiDi(1.5, "ore"), 5400);
  assert.equal(secondiDi(0.1, "secondi"), null);
  assert.equal(secondiDi(0, "minuti"), null);
  assert.equal(secondiDi(null, "minuti"), null);
  assert.equal(durataTesto(6), "1 turno");
  assert.equal(durataTesto(28800, 6, false), "8 ore");
  assert.equal(durataTesto(null), "finché non viene rimosso");
});

const F: FormulaDef = {
  base: 100, fonte: "Regole", testo: "100 + VIT×15",
  termini: [{ stat_id: 3, risorsa_id: null, ref: "VIT", molt: 15, div: 1 }, { stat_id: null, risorsa_id: 7, ref: "MP", molt: 1, div: 4 }],
};

test("una formula va dal catalogo al modulo e torna richiesta, con i riferimenti per id", () => {
  const m = formulaModulo(F);
  assert.deepEqual(m.termini, [{ ref: "s:3", molt: "15", div: "1" }, { ref: "r:7", molt: "1", div: "4" }]);
  assert.equal(formulaTesto(m, { "s:3": "VIT", "r:7": "MP" }), "100 + VIT×15 + MP max / 4");
  assert.deepEqual(formulaCorpo(m), {
    base: 100, fonte: "Regole",
    termini: [{ statistica_id: 3, moltiplicatore: 15, divisore: 1 }, { risorsa_max_id: 7, moltiplicatore: 1, divisore: 4 }],
  });
  assert.deepEqual(formulaCorpo(formulaVuota("5")), { base: 5, termini: [] });
  assert.equal(formulaTesto(formulaVuota("5"), {}), "5");
  // una regola negativa: la risorsa si disperde
  assert.equal(formulaTesto({ base: "-1", termini: [], fonte: "" }, {}), "−1");
  assert.equal(formulaTesto({ base: "", termini: [{ ref: "s:3", molt: "-0,5", div: "" }], fonte: "" }, { "s:3": "VIT" }), "VIT×-0,5");
});

test("una formula incompleta si vede prima di mandarla", () => {
  assert.equal(problemaFormula(formulaModulo(F)), "");
  assert.match(problemaFormula({ base: "x", termini: [], fonte: "" }), /base/);
  assert.match(problemaFormula({ base: "1", termini: [{ ref: "", molt: "", div: "" }], fonte: "" }), /Scegli/);
  assert.match(problemaFormula({ base: "1", termini: [{ ref: "s:3", molt: "", div: "0" }], fonte: "" }), /zero/);
  assert.match(problemaFormula({ base: "1", termini: [{ ref: "s:3", molt: "due", div: "" }], fonte: "" }), /moltiplicatore/);
});

const CTX: ContestoDef[] = [
  { ...voce(20, "Combattimento"), descrizione: "", turno_scontro: true, riposo: false, riposo_secondi: null, regole: 3 },
  { ...voce(23, "Riposo"), descrizione: "", turno_scontro: false, riposo: true, riposo_secondi: 28800, regole: 1 },
];
const KI: RisorsaDef = {
  ...voce(7, "KI"), codice: "KI", descrizione: "", colore: "var(--ki)", aspetto: "tacche", di_sistema: false, segue_statistica: true,
  max: F, righe: 1,
  rigenerazioni: [{ contesto_id: 20, ogni_secondi: 6, mostra: true, chiave: "kiCombat", etichetta: "", unita: "", formula: { ...F, testo: "VIT / 30" } }],
};

test("la riga e il dettaglio di una risorsa e di un contesto", () => {
  assert.equal(sottoContesto(CTX[0]), "turno di scontro · 3 regole");
  assert.equal(sottoContesto(CTX[1]), "riposo (8 ore) · 1 regola");
  const d = dettaglioRisorsa(KI, CTX);
  assert.match(d, /Massimo: 100 \+ VIT×15/);
  assert.match(d, /Combattimento: VIT \/ 30 ogni 6 secondi/);
  assert.match(d, /chi ha la statistica/);
  assert.match(d, /tacche/);
  assert.match(dettaglioRisorsa({ ...KI, rigenerazioni: [], segue_statistica: false }, CTX), /Non si rigenera[\s\S]*riceve dal Master/);
});

function sfera(id: number, codice: string, p: Partial<SferaDef> = {}): SferaDef {
  return { ...voce(id, codice), codice, elemento: "", campo: "", pura: false, compat_predefinita: "N", giudizi: {}, nota_compat: "",
           metamagia_nome: "", metamagia_testo: "", note_gradi: "", ...p };
}

test("il giudizio di una sfera su un'altra è quello scritto, altrimenti il predefinito", () => {
  const ignis = sfera(1, "Ignis", { giudizi: { "2": "W", "3": "S" } }), aqua = sfera(2, "Aqua"), terra = sfera(3, "Terra");
  const tempus = sfera(4, "Tempus", { compat_predefinita: "D", pura: true });
  assert.equal(giudizioDi(ignis, 2), "W");
  assert.equal(giudizioDi(ignis, 4), "N");
  assert.equal(giudizioDi(tempus, 1), "D");
  const d = dettaglioSfera(ignis, [ignis, aqua, terra, tempus], { S: "Forte", N: "Neutra", W: "Debole", D: "Pericolosa" });
  assert.match(d, /Con le altre: Neutra/);
  assert.match(d, /Forte con Terra/);
  assert.match(d, /Debole con Aqua/);
  assert.match(dettaglioSfera(tempus, [ignis, tempus], { D: "Pericolosa" }), /Sfera pura[\s\S]*Con le altre: Pericolosa/);
});

function st(id: number, nome: string, p: Partial<StatusCat> = {}): StatusCat {
  return {
    ...voce(id, nome), descrizione: null, parent_id: null, polarita: "cattivo", dispellabile: true, durata_suggerita_s: null,
    genitori_ids: [], unibile: false, priorita: 1, eccezione_priorita: null,
    stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, alla_scadenza: null, mostra: [], flags: [], flags_propri: [],
    propri: { durata_suggerita_s: null, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, alla_scadenza: null, mostra: [],
              unibile: null, priorita: null, eccezione_priorita: null }, ...p,
  };
}
const VELENO = st(1, "Veleno", { flags: ["tick_danno"], flags_propri: ["tick_danno"], tipo_danno: "voce:1", durata_suggerita_s: 18, stack_max: 10 });
const FORTE = st(2, "Veleno forte", { parent_id: 1, flags: ["marchio", "tick_danno"], flags_propri: ["marchio"], tipo_danno: "voce:1", durata_suggerita_s: 18, stack_max: 10 });
const LETALE = st(3, "Veleno letale", { parent_id: 2, flags: ["marchio", "tick_danno"] });
const GELO = st(4, "Gelo", { soglia: 3, diventa_id: 5, stack_max: 3 });
const CONGELATO = st(5, "Congelato", { flags: ["salta_turno"], flags_propri: ["salta_turno"], archiviata: true });
const SCUDO = st(6, "Scudo", { polarita: "buono", flags: ["scudo"], flags_propri: ["scudo"], dispellabile: false });
const CAT: SezStatus = {
  status: [VELENO, FORTE, LETALE, GELO, CONGELATO, SCUDO], combinazioni: [], turno_secondi: 6,
  flags: [{ key: "tick_danno", testo: "Subisce danni a inizio turno", modificatore: true }, { key: "marchio", testo: "Subisce +valore% danni", modificatore: true },
          { key: "scudo", testo: "Assorbe danni", modificatore: true }],
  tipi_danno: [{ rif: "fisico", nome: "fisico", origine: "sistema", archiviata: false }, { rif: "voce:1", nome: "Veleno", origine: "status", archiviata: false }],
  basi: { scudo: 6 }, priorita_regola: 1,
};

test("uno status non può derivare da se stesso né da un suo derivato; gli archiviati non si propongono", () => {
  assert.deepEqual(possibiliGenitori(CAT.status, 1).map((s) => s.nome), ["Gelo", "Scudo"]);
  assert.deepEqual(possibiliGenitori(CAT.status, 2).map((s) => s.nome), ["Gelo", "Scudo", "Veleno"]);
  assert.deepEqual(possibiliGenitori(CAT.status, null).map((s) => s.nome), ["Gelo", "Scudo", "Veleno", "Veleno forte", "Veleno letale"]);
  assert.ok(possibiliGenitori(CAT.status, 4, 5).some((s) => s.nome === "Congelato"));  // il genitore di adesso resta scelto
});

test("i flag ereditati sono quelli del genitore, antenati compresi", () => {
  assert.deepEqual(flagEreditati(CAT.status, null), []);
  assert.deepEqual(flagEreditati(CAT.status, 1), ["tick_danno"]);
  assert.deepEqual(flagEreditati(CAT.status, 2), ["marchio", "tick_danno"]);
});

test("la riga e il dettaglio di uno status", () => {
  assert.equal(sottoStatus(VELENO, CAT), "3 turni · max 10");
  assert.equal(sottoStatus(FORTE, CAT), "deriva da Veleno · 3 turni · max 10");
  assert.equal(sottoStatus(GELO, CAT), "perenne · max 3 · a 3 → Congelato");
  assert.match(dettaglioStatus(VELENO, CAT), /È un tipo di danno/);
  const d = dettaglioStatus(FORTE, CAT);
  assert.match(d, /Tipo di danno: Veleno/);
  assert.match(d, /• Subisce danni a inizio turno \(ereditato\)/);
  assert.match(d, /• Subisce \+valore% danni$/m);
  const s = dettaglioStatus(SCUDO, CAT);
  assert.match(s, /positivo/);
  assert.match(s, /Non si può dissolvere/);
  assert.match(s, /il motore usa per: scudo/);
});

test("D113 §6, D131: «alla scadenza applica» si scrive con lo status per id e la durata nella sua unità, e si legge nel dettaglio", () => {
  const b = (p: Partial<BozzaApplicazione>): BozzaApplicazione =>
    ({ status_id: 7, tipo: "tempo", durata: "", unita: "turni", stack: "", valore: "", probabilita: "", ...p });
  const vuota = { perenne: false, finche_origine: false, stack: 1, valore: 0, probabilita: 100 };
  assert.deepEqual(applicazioneDa(b({ status_id: null })), { valore: null, errore: null });       // niente (o il genitore)
  assert.deepEqual(applicazioneDa(b({ durata: "1", unita: "giorni" })), { valore: { status_id: 7, durata_s: 86400, ...vuota }, errore: null });
  assert.deepEqual(applicazioneDa(b({ durata: "10" }), 6).valore, { status_id: 7, durata_s: 60, ...vuota });
  assert.match(applicazioneDa(b({ unita: "ore" })).errore ?? "", /per quanto tempo/);             // a tempo, senza durata
  assert.match(applicazioneDa(b({ durata: "0", unita: "secondi" })).errore ?? "", /maggiore di zero/);
  const allIn = st(8, "All In", { polarita: "buono", alla_scadenza: { status_id: 9, nome: "Sfortuna", durata_s: 86400, ...vuota } });
  assert.match(dettaglioStatus(allIn, CAT), /Alla scadenza applica: Sfortuna per 1 giorno/);
  assert.doesNotMatch(dettaglioStatus(VELENO, CAT), /Alla scadenza/);
});
