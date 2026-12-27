import { test } from "node:test";
import assert from "node:assert/strict";
import type { AbilitaDef, CatalogoAbilita } from "../src/api/abilita.ts";
import {
  AVVISO_AL_LANCIO, AVVISO_SENZA_RICARICA, FILTRO_VUOTO, anteprimaPotenzaGradi, avvisoAlLancio, avvisoSenzaRicarica, conteggi, corpo, dettaglio, elencoAlias, filtra, guastoInflusso, moduloDi, moduloVuoto, numero,
  possibiliMadri, potenza, problema, sotto,
} from "../src/lib/abilita.ts";

function ab(p: Partial<AbilitaDef> & { id: number; nome: string }): AbilitaDef {
  return {
    tipo: "skill", descrizione: "", stato: "definita", archiviata: false, x_ciclo: null, alias: [], dio_id: null, dio: null,
    potenza_a: null, potenza_b: null, mech: null, mech_testo: "", mech_versione: 1, sfere: [], tipi_danno: [], flags: [],
    sfera_id: null, sfera: null, sfera_radice_id: null, deriva_da_id: null, deriva_da: null, rami: 0, categoria_id: null,
    categoria: null, ...p,
  };
}

const SPADA = ab({ id: 1, nome: "Spada", categoria_id: 10, categoria: "Combattimento", rami: 1 });
const IAIDO = ab({ id: 2, nome: "Spada: Iaido", deriva_da_id: 1, deriva_da: "Spada", categoria_id: 10, categoria: "Combattimento" });
const SPATIUM = ab({ id: 3, nome: "Spatium", sfera_id: 30, sfera: "Spatium", sfera_radice_id: 30, alias: ["Gravità"] });
const DARDO = ab({ id: 4, nome: "Dardo Arcano", tipo: "incantesimo", sfere: [{ id: 31, codice: "Vis", grado_richiesto: null }], tipi_danno: ["Vis"] });
const CURA = ab({ id: 5, nome: "Cura", tipo: "miracolo", dio_id: 7, dio: "Luxor", potenza_a: 50, potenza_b: 0.1, tipi_danno: ["Luce"] });
const VECCHIA = ab({ id: 6, nome: "Àbaco", archiviata: true });
const TUTTE = [SPADA, IAIDO, SPATIUM, DARDO, CURA, VECCHIA];
const CAT: CatalogoAbilita = { abilita: TUTTE, categorie: [], tipi: [], sfere: [], dei: [], x_predefinito: 10 };

test("il filtro cerca nel nome e negli alias, senza badare ad accenti e maiuscole, e nasconde le archiviate", () => {
  assert.deepEqual(filtra(TUTTE, FILTRO_VUOTO).map((a) => a.nome), ["Cura", "Dardo Arcano", "Spada", "Spada: Iaido", "Spatium"]);
  assert.deepEqual(filtra(TUTTE, { ...FILTRO_VUOTO, testo: "GRAVITA" }).map((a) => a.nome), ["Spatium"]);
  assert.deepEqual(filtra(TUTTE, { ...FILTRO_VUOTO, tipo: "incantesimo" }).map((a) => a.nome), ["Dardo Arcano"]);
  assert.deepEqual(filtra(TUTTE, { ...FILTRO_VUOTO, categoria: 10 }).map((a) => a.nome), ["Spada", "Spada: Iaido"]);
  assert.deepEqual(filtra(TUTTE, { ...FILTRO_VUOTO, categoria: "senza" }).map((a) => a.nome), ["Spatium"]);
  assert.deepEqual(filtra(TUTTE, { ...FILTRO_VUOTO, archiviate: true, testo: "abaco" }).map((a) => a.nome), ["Àbaco"]);
  assert.deepEqual(conteggi(TUTTE), { incantesimo: 1, miracolo: 1, skill: 3, passiva: 0, attiva: 0 });
});

test("la riga compatta dice ciò che distingue l'abilità, il dettaglio tutto il resto", () => {
  assert.equal(sotto(DARDO), "Vis");
  assert.equal(sotto(CURA), "Luxor");
  assert.equal(sotto(SPATIUM), "conoscenza di Spatium");
  assert.equal(sotto(IAIDO), "ramo di Spada · Combattimento");
  assert.equal(sotto(ab({ id: 9, nome: "Cucina" })), "senza categoria");
  const d = dettaglio(CURA);
  assert.match(d, /^Cura — Miracolo\n/);
  assert.match(d, /Dio: Luxor/);
  assert.match(d, /Fede 1000 → 150/);
  assert.match(d, /Tipi di danno: Luce/);
  assert.match(d, /Grado X: 10/);
  assert.match(d, /Meccanica non ancora definita/);
  assert.match(dettaglio(SPADA), /1 ramo deriva da questa/);
  assert.match(dettaglio(SPATIUM), /Altri nomi: Gravità/);
});

test("la potenza di un miracolo è a + b × Fede: senza Fede vale a, nessun tetto", () => {
  assert.equal(potenza(50, 0.1, 0), 50);
  assert.equal(potenza(50, 0.1, 1000), 150);
  assert.equal(potenza(50, 0.1, 100000), 10050);
  assert.equal(potenza(null, 2, 10), 20);
});

test("il modulo manda al server solo i campi che hanno senso per il tipo", () => {
  const m = moduloDi(CURA);
  assert.equal(m.potenza_b, "0,1");
  assert.deepEqual(corpo(m), { nome: "Cura", descrizione: null, mech: null, x_ciclo: null, alias: [], efficacia: null, rarita_id: null, dio_id: 7, potenza_a: 50, potenza_b: 0.1, potenza_c: 1 });  // c vuoto con la potenza definita: ciò che l'editor propone (D67)
  assert.equal(corpo({ ...m, potenza_c: "0" }).potenza_c, 0);
  assert.equal(corpo({ ...m, potenza_a: "", potenza_b: "" }).potenza_c, null);
  assert.match(problema({ ...m, potenza_c: "-1" }), /da 0 in su/);
  assert.equal("livello_lancio" in corpo(m), false);  // il livello di lancio è solo degli incantesimi
  assert.deepEqual(corpo(moduloDi(DARDO)).sfere, [31]);
  assert.equal(corpo({ ...moduloDi(DARDO), livello_lancio: "5", efficacia: "3" }).livello_lancio, 5);
  assert.equal(corpo({ ...moduloDi(DARDO), livello_lancio: "5", efficacia: "3" }).efficacia, 3);
  assert.match(problema({ ...moduloDi(DARDO), livello_lancio: "11" }), /livello di lancio/);
  assert.equal("dio_id" in corpo(moduloDi(DARDO)), false);
  const ramo = corpo(moduloDi(IAIDO));
  assert.equal(ramo.deriva_da_id, 1);
  assert.equal(ramo.categoria_id, 10);
  // la conoscenza di una sfera non è un ramo
  assert.equal(corpo({ ...moduloDi(IAIDO), sfera_id: 30 }).deriva_da_id, null);
  assert.deepEqual(elencoAlias(" Gravità,  , Peso, Gravità "), ["Gravità", "Peso"]);
  assert.equal(numero("0,25"), 0.25);
  assert.equal(numero("  "), null);
});

test("il modulo segnala ciò che manca prima di chiedere al server", () => {
  assert.equal(problema(moduloVuoto()), "Dai un nome all'abilità.");
  assert.equal(problema({ ...moduloVuoto("miracolo"), nome: "Cura" }), "Scegli il dio che concede il miracolo.");
  assert.match(problema({ ...moduloDi(CURA), potenza_b: "tanto" }), /Potenza per punto di Fede/);
  assert.match(problema({ ...moduloDi(SPADA), x_ciclo: "0" }), /grado X/);
  assert.equal(problema(moduloDi(CURA)), "");
});

test("una skill non può derivare da se stessa né da un suo ramo", () => {
  assert.deepEqual(possibiliMadri(CAT, 1).map((a) => a.nome), ["Spatium"]);
  assert.deepEqual(possibiliMadri(CAT, 2).map((a) => a.nome), ["Spada", "Spatium"]);
  assert.deepEqual(possibiliMadri(CAT, null).map((a) => a.nome), ["Spada", "Spada: Iaido", "Spatium"]);
});

test("D67: il grado moltiplica la potenza, (1 + c × (grado − 1)) × (a + b × Fede)", () => {
  assert.equal(potenza(50, 0.1, 0, 1, 1), 50);          // grado I e Fede 0 → a
  assert.equal(potenza(50, 0.1, 1000, 1, 10), 1500);    // grado X, Fede 1.000, a = 50, b = 0,1, c = 1
  assert.equal(potenza(50, 0.1, 1000, 0, 10), 150);     // c = 0: il grado non conta
  assert.equal(potenza(50, 0.1, 1000, null, 10), 1500); // c vuoto: 1, ciò che l'editor propone
  assert.deepEqual(anteprimaPotenzaGradi(null, null, 1), []);
  assert.deepEqual(anteprimaPotenzaGradi(50, 0.1, 1), [
    "Grado 1: Fede 0 → 50 · Fede 100 → 60 · Fede 500 → 100 · Fede 1000 → 150",
    "Grado 5: Fede 0 → 250 · Fede 100 → 300 · Fede 500 → 500 · Fede 1000 → 750",
    "Grado 10: Fede 0 → 500 · Fede 100 → 600 · Fede 500 → 1000 · Fede 1000 → 1500",
  ]);
  assert.match(dettaglio(CURA), /Grado 10: Fede 0 → 500/);
});

// D115: un effetto «al lancio» su una passiva senza condizione d'uso si aggiunge a ogni azione: l'editor lo dice
test("D115: l'avviso «al lancio» compare solo senza condizione d'uso e con un effetto al lancio", () => {
  const effetto = (evento?: "al_lancio" | "quando_colpito" | "passivo") => ({
    ...(evento ? { trigger: { evento } } : {}), bersaglio: { lato: "nemico" as const, forma: "singolo" as const }, azione: { op: "danno" as const },
  }) as never;
  const mech = (...effetti: never[]) => ({ v: 1 as const, tipo: "passiva" as const, effetti });
  assert.equal(avvisoAlLancio(mech(effetto("al_lancio")), null), AVVISO_AL_LANCIO);
  assert.equal(AVVISO_AL_LANCIO, "Questo effetto si aggiungerà a ogni azione del personaggio.");
  assert.equal(avvisoAlLancio(mech(effetto()), ""), AVVISO_AL_LANCIO);                         // senza innesco scritto è «al lancio»
  assert.equal(avvisoAlLancio(mech(effetto("al_lancio")), "Dardo"), "");                       // con una condizione d'uso: no
  assert.equal(avvisoAlLancio(mech(effetto("quando_colpito"), effetto("passivo")), null), ""); // nessun effetto al lancio
  assert.equal(avvisoAlLancio(null, null), "");
});

// D119, piano di D113 §13.1: uno scudo o un salvavita di una passiva si ricaricano come dice la sua meccanica
test("§13.1: l'avviso sullo scudo e sul salvavita senza ricarica", () => {
  const senza = { v: 1 as const, tipo: "passiva" as const, effetti: [] };
  const con = { ...senza, cooldown: { valore: 3, unita: "turni" as const } };
  assert.equal(avvisoSenzaRicarica(senza, ["scudo"]), AVVISO_SENZA_RICARICA);
  assert.equal(avvisoSenzaRicarica(null, ["salvavita"]), AVVISO_SENZA_RICARICA);
  assert.equal(avvisoSenzaRicarica(con, ["scudo", "salvavita"]), "");                          // con una ricarica: no
  assert.equal(avvisoSenzaRicarica(senza, ["invulnerabile"]), "");                              // non si consuma
  assert.equal(avvisoSenzaRicarica(senza, []), "");
});

test("un influsso: tutto vuoto è il dono di sempre, e ciò che non torna lo dice prima di salvare (D723)", () => {
  const m = { ...moduloVuoto("passiva"), nome: "Luna di forgia", dona_id: 7 };
  assert.deepEqual([guastoInflusso(m), corpo(m).dono_possibilita, corpo(m).dono_volte], ["", null, null]);
  const pieno = { ...m, vale_usando_id: 3, dono_possibilita: "0,1", dono_volte: "2", dono_statistica_id: 5, dono_minimo: "300" };
  const c = corpo(pieno);
  assert.deepEqual([guastoInflusso(pieno), c.dono_possibilita, c.dono_volte, c.dono_statistica_id, c.dono_minimo], ["", 0.1, 2, 5, 300]);
  assert.equal(corpo({ ...pieno, dona_id: null }).dono_possibilita, null);
  for (const p of [{ dono_possibilita: "0" }, { dono_possibilita: "101" }, { dono_volte: "1,5" }, { vale_usando_id: null }, { dono_minimo: "" }, { dono_statistica_id: null }])
    assert.notEqual(guastoInflusso({ ...pieno, ...p }), "", JSON.stringify(p));
});
