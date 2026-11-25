import { test } from "node:test";
import assert from "node:assert/strict";
import type { AbilitaDef } from "../src/api/abilita.ts";
import type { AbilitaConosciuta, Particolarita } from "../src/api/pgAbilita.ts";
import {
  aggiungeQualcosa, aggiuntaComeMech, alGradoX, dettaglioConosciuta, discendenti, eConcessa, gradoAbilita, haSpecializzazioni, haVarianti,
  lettureGrado, maturaProgresso, nomeIstanza, progresso, proposte, ramiApribili, rigaParticolarita, romano, soloAggiunta, sottoRiga,
  testoConcesso, testoPotenza,
} from "../src/lib/pgAbilita.ts";

function def(p: Partial<AbilitaDef> & { id: number; nome: string }): AbilitaDef {
  return {
    tipo: "skill", descrizione: "", stato: "definita", archiviata: false, x_ciclo: null, alias: [], dio_id: null, dio: null,
    potenza_a: null, potenza_b: null, mech: null, mech_nomi: null, mech_testo: "", mech_versione: 1, sfere: [], tipi_danno: [], flags: [],
    sfera_id: null, sfera: null, sfera_radice_id: null, deriva_da_id: null, deriva_da: null, rami: 0, categoria_id: null,
    categoria: null, ...p,
  };
}
function sua(p: Partial<AbilitaConosciuta> & { id: number; abilita_id: number; nome: string }): AbilitaConosciuta {
  return {
    parent_id: null, profondita: 0, tipo: "skill", descrizione: "", archiviata: false, categoria_id: null, categoria: null,
    sfere: [], dio: null, sfera: null, deriva_da_id: null, x: 10, grado: 1, pct: 0, cicli_chiusi: 0, usi: 0, acquisita_at: "",
    istanze: 1, istanza_n: 1, grado_abilita: p.grado ?? 1, a_x: false, ciclo_chiuso: false, padroneggiata: false, radice_id: p.id,
    complessivo: null, sfere_ids: [], dio_id: null, livello_lancio: null, efficacia: null,
    mech: null, mech_nomi: null, mech_testo: "", mech_base: false, varianti: [], specializzazioni: [], ...p,
  };
}
const part = (p: Partial<Particolarita>): Particolarita => ({
  id: 1, tipo: "variante", mech: {}, mech_nomi: {}, mech_testo: "Applica Veleno.", mech_versione: 1, grado_nascita: 3, ciclo: 1,
  concessa_da: 1, concessa_da_nome: "Il Narratore", contesto_dio: null, ticket_id: null, modificatori: [], ...p,
});

const CATALOGO = [
  def({ id: 1, nome: "Spada" }), def({ id: 2, nome: "Spada: Iaido", deriva_da_id: 1 }), def({ id: 3, nome: "Spada: Scherma", deriva_da_id: 1 }),
  def({ id: 4, nome: "Spada Iaido: Fulmine", deriva_da_id: 2 }), def({ id: 5, nome: "Arco" }),
  def({ id: 6, nome: "Àbaco", archiviata: true }), def({ id: 7, nome: "Dardo Arcano", tipo: "incantesimo" }),
];
const SPADA = sua({ id: 10, abilita_id: 1, nome: "Spada", grado: 10, cicli_chiusi: 1, categoria: "Combattimento" });
const IAIDO = sua({ id: 11, abilita_id: 2, nome: "Spada: Iaido", parent_id: 10, profondita: 1, deriva_da_id: 1, grado: 4, pct: 37.5 });
const FULMINE = sua({ id: 12, abilita_id: 4, nome: "Spada Iaido: Fulmine", parent_id: 11, profondita: 2, deriva_da_id: 2 });
const SUE = [SPADA, IAIDO, FULMINE];

test("i gradi si scrivono in numeri romani, anche oltre il dieci", () => {
  assert.deepEqual([1, 4, 9, 10, 14, 40, 99, 0].map(romano), ["I", "IV", "IX", "X", "XIV", "XL", "XCIX", "—"]);
});

test("la riga dice grado, percentuale e cicli chiusi", () => {
  assert.equal(progresso(IAIDO), "Grado IV · 37,5%");
  assert.equal(progresso(SPADA), "Grado X · 0% · 1 ciclo chiuso");
  assert.equal(progresso({ ...SPADA, cicli_chiusi: 3 }), "Grado X · 0% · 3 cicli chiusi");
  assert.equal(sottoRiga(SPADA), "Combattimento");
  assert.equal(sottoRiga(sua({ id: 1, abilita_id: 7, nome: "Dardo", tipo: "incantesimo", sfere: ["Vis", "Ignis"] })), "Vis + Ignis");
  assert.equal(sottoRiga(sua({ id: 1, abilita_id: 8, nome: "Cura", tipo: "miracolo", dio: "Luxor" })), "Luxor");
  assert.equal(sottoRiga(sua({ id: 1, abilita_id: 9, nome: "Vis", sfera: "Vis" })), "conoscenza di Vis");
});

test("che cosa può avere ogni tipo: varianti solo incantesimi e miracoli, specializzazione solo al grado X", () => {
  const dardo = sua({ id: 1, abilita_id: 7, nome: "Dardo", tipo: "incantesimo" });
  const titolo = sua({ id: 2, abilita_id: 8, nome: "Occhio", tipo: "passiva" });
  assert.deepEqual([SPADA, dardo, titolo].map(haVarianti), [false, true, false]);
  assert.deepEqual([SPADA, dardo, titolo].map(haSpecializzazioni), [true, true, false]);
  assert.equal(alGradoX(SPADA), true);
  assert.equal(alGradoX(IAIDO), false);
  assert.equal(alGradoX({ ...IAIDO, x: 4 }), true);   // il grado X è quello della definizione
});

test("dal catalogo si propone ciò che non conosce; un ramo si può dare solo a chi conosce la skill madre", () => {
  const p = proposte(CATALOGO, [SPADA]);
  assert.deepEqual(p.map((x) => [x.def.nome, x.motivo]), [
    ["Arco", ""], ["Dardo Arcano", ""], ["Spada", "la conosce già"], ["Spada Iaido: Fulmine", "ramo di Spada: Iaido: prima serve quella"],
    ["Spada: Iaido", ""], ["Spada: Scherma", ""],
  ]);
  assert.equal(proposte(CATALOGO, []).find((x) => x.def.id === 2)?.motivo, "ramo di Spada: prima serve quella");
  assert.ok(!proposte(CATALOGO, []).some((x) => x.def.archiviata));
});

test("i rami apribili sotto un nodo sono le skill che derivano dalla sua e che non conosce ancora", () => {
  assert.deepEqual(ramiApribili(CATALOGO, SUE, SPADA).map((d) => d.nome), ["Spada: Scherma"]);
  assert.deepEqual(ramiApribili(CATALOGO, [SPADA], SPADA).map((d) => d.nome), ["Spada: Iaido", "Spada: Scherma"]);
  assert.deepEqual(ramiApribili(CATALOGO, SUE, FULMINE), []);
});

test("prima di togliere una skill si contano tutti i rami sotto di lei", () => {
  assert.deepEqual([10, 11, 12].map((id) => discendenti(SUE, id)), [2, 1, 0]);
});

test("il dettaglio al passaggio elenca meccanica e particolarità", () => {
  const v = part({});
  const s = part({ id: 2, tipo: "specializzazione", grado_nascita: 10, ciclo: 2, mech_testo: "", contesto_dio: "Luxor approva" });
  assert.equal(rigaParticolarita(v), "Variante (grado III, ciclo 1 · concessa da Il Narratore): Applica Veleno.");
  assert.equal(rigaParticolarita(s), "Specializzazione (grado X, ciclo 2 · concessa da Il Narratore): senza effetti leggibili\n   Il dio: Luxor approva");
  const testo = dettaglioConosciuta({ ...SPADA, descrizione: "L'arte della lama", mech: { v: 1, tipo: "skill", effetti: [] },
                                      mech_testo: "Infligge 2d6.", varianti: [], specializzazioni: [s], usi: 3, archiviata: true });
  assert.deepEqual(testo.split("\n").slice(0, 5), [
    "Spada — Skill (archiviata nel catalogo)", "L'arte della lama", "Grado X · 0% · 1 ciclo chiuso · il ciclo si chiude al grado X",
    "Combattimento", "Meccanica: Infligge 2d6.",
  ]);
  assert.ok(testo.includes("Specializzazione (grado X, ciclo 2") && testo.endsWith("Usata 3 volte"));
  assert.ok(dettaglioConosciuta(IAIDO).includes("Meccanica non ancora definita"));
});

test("di ciò che l'editor produce al server va solo ciò che si aggiunge", () => {
  const eff = { trigger: { evento: "passivo" as const }, bersaglio: { lato: "se" as const, forma: "singolo" as const }, azione: { op: "narrativo" as const, testo: "x" } };
  const m = aggiuntaComeMech({ effetti: [eff], etichette: ["Insegue"] });
  assert.deepEqual([m.tipo, m.effetti.length, m.etichette], ["passiva", 1, ["Insegue"]]);
  const scritta = { ...m, costi: [{ risorsa: "MP", valore: 5, per: "lancio" as const }], tiro_colpire: false, timing: "reazione" as const };
  assert.deepEqual(soloAggiunta(scritta), { v: 1, effetti: [eff], interazioni: [], rider: [], etichette: ["Insegue"] });
  assert.equal(aggiungeQualcosa(soloAggiunta(scritta)), true);
  assert.equal(aggiungeQualcosa(soloAggiunta(aggiuntaComeMech(null))), false);
  assert.equal(aggiungeQualcosa(soloAggiunta(null)), false);
});

test("D62: il grado di un'abilità con più istanze è la somma di quelle a X, altrimenti la più alta", () => {
  const ist = (...gradi: number[]) => gradi.map((grado) => ({ grado, x: 10 }));
  assert.equal(gradoAbilita(ist(4, 3)), 4);        // Spada IV, Spada III → IV
  assert.equal(gradoAbilita(ist(10, 5)), 10);      // Spada X, (Iaido II), Spada V → X: i rami non entrano
  assert.equal(gradoAbilita(ist(10, 10)), 20);     // Spada X, (Iaido V), Spada X → 20
  assert.equal(gradoAbilita([{ grado: 5, x: 5 }, { grado: 5, x: 5 }, { grado: 2, x: 5 }]), 10);  // X è quello della definizione
  assert.equal(gradoAbilita([]), 0);
});

test("D62: più istanze della stessa abilità si distinguono, e la riga dice quanto valgono insieme", () => {
  const prima = sua({ id: 1, abilita_id: 1, nome: "Spada", grado: 10, cicli_chiusi: 1, istanze: 2, istanza_n: 1, grado_abilita: 10,
                      a_x: true, ciclo_chiuso: true, padroneggiata: true, complessivo: 10 });
  const seconda = sua({ id: 2, abilita_id: 1, nome: "Spada", grado: 5, istanze: 2, istanza_n: 2, grado_abilita: 10, padroneggiata: true, complessivo: 10 });
  assert.deepEqual([prima, seconda, SPADA].map(nomeIstanza), ["Spada (1ª)", "Spada (2ª)", "Spada"]);
  assert.match(lettureGrado(seconda), /2 istanze di questa abilità: all'uso vale grado 10/);
  assert.match(lettureGrado(prima), /ciclo chiuso: resta a questo grado/);
  assert.ok(dettaglioConosciuta(seconda).startsWith("Spada (2ª) — Skill"));
});

test("D81: il livello concesso e il progresso personale si leggono separati", () => {
  const fonte = { concessione_id: 7, fonte_id: 3, fonte: "Maestro d'armi", fonte_tipo: "titolo", vincolata: true };
  const concessa = sua({ id: 1, abilita_id: 1, nome: "Spada", grado: 4, grado_abilita: 4, concessione_id: 7, concessa_da: fonte,
                         livello_concesso: 4, personale: null });
  assert.equal(eConcessa(concessa), true);
  assert.equal(testoConcesso(concessa), "Livello concesso IV · nessun progresso personale: nasce al primo uso");
  // dopo il primo uso: l'istanza personale allo 0%, che se ne va con la concessione finché è senza progresso
  const usata = { ...concessa, personale: { id: 2, grado: 1, pct: 0, usi: 1, provvisoria: true, istanze: 1 } };
  assert.equal(testoConcesso(usata), "Livello concesso IV · progresso personale: grado I · 0% · 1 uso (senza progresso: se ne va con la concessione)");
  const cresciuta = { ...concessa, personale: { id: 2, grado: 2, pct: 37.5, usi: 3, provvisoria: true, istanze: 1 } };
  assert.equal(testoConcesso(cresciuta), "Livello concesso IV · progresso personale: grado II · 37,5% · 3 usi");
  // l'istanza del personaggio accanto al livello concesso si chiama «personale», e dice a che grado si usa
  const personale = sua({ id: 2, abilita_id: 1, nome: "Spada", grado: 2, pct: 37.5, grado_abilita: 4, provvisoria: true,
                          livello_concesso: 4, concessa_id: 1 });
  assert.deepEqual([concessa, personale].map(nomeIstanza), ["Spada", "Spada (personale)"]);
  assert.equal(nomeIstanza({ ...personale, istanze: 2, istanza_n: 2 }), "Spada (personale, 2ª)");
  assert.equal(testoConcesso(personale), "");
  assert.match(lettureGrado(personale), /una fonte la concede al grado IV: finché la concessione vale si usa al grado IV/);
  assert.match(lettureGrado(personale), /nata al primo uso/);
  // un'attiva o una passiva concessa non ha un progresso personale
  const attiva = sua({ id: 3, abilita_id: 9, nome: "All In", tipo: "attiva", concessione_id: 8, concessa_da: fonte });
  assert.deepEqual([maturaProgresso(attiva), maturaProgresso(concessa), testoConcesso(attiva)], [false, true, ""]);
});

test("D67: la potenza di chi conosce il miracolo dice anche il grado", () => {
  const cura = (grado: number, c: number, valore: number) =>
    sua({ id: 1, abilita_id: 8, nome: "Cura", tipo: "miracolo", potenza: { a: 50, b: 0.1, c, fede: 1000, grado, valore } });
  assert.equal(testoPotenza(cura(1, 1, 150)), "50 + 0,1 × Fede 1000 = 150");
  assert.equal(testoPotenza(cura(10, 1, 1500)), "(50 + 0,1 × Fede 1000) × 10 (grado X) = 1500");
  assert.equal(testoPotenza(cura(10, 0, 150)), "50 + 0,1 × Fede 1000 = 150");   // c = 0: il grado non conta
  assert.equal(testoPotenza(sua({ id: 1, abilita_id: 8, nome: "Cura", tipo: "miracolo" })), "");
});
