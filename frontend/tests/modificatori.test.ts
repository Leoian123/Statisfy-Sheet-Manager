import { test } from "node:test";
import assert from "node:assert/strict";
import type { Modificatore, Spiegazione, VocabolarioMod } from "../src/api/modificatori.ts";
import type { AbilitaConosciuta, Particolarita } from "../src/api/pgAbilita.ts";
import type { ContestoRichiesta } from "../src/api/richiesteAbilita.ts";
import {
  abilitaAmmesse, bersagliAmmessi, bozzaDa, bozzaVuota, conBersaglio, derivateAmmesse, eModificato, erroreBozze, numero, parametriDi,
  righeDa, righeSpiegazione, sottoIlNodo, testoBozza, testoModificatori, type Bozza, type Limiti,
} from "../src/lib/modificatori.ts";
import { rigaParticolarita, testoParticolarita, testoPotenza, vocabolarioSpecializzazione } from "../src/lib/pgAbilita.ts";
import { contenutoFinale, erroreModulo, limitiSpecializzazione, moduloDa } from "../src/lib/richiesteAbilita.ts";

const VOC: VocabolarioMod = {
  tipi: [{ v: "imposta", nome: "imposta" }, { v: "somma", nome: "somma" }, { v: "aumenta", nome: "aumenta di una percentuale" }],
  bersagli: [{ v: "statistica", nome: "Statistica" }, { v: "derivata", nome: "Valore derivato" }, { v: "risorsa_max", nome: "Massimo di una risorsa" },
             { v: "potenza", nome: "Potenza dei miracoli" }, { v: "usi_ricarica", nome: "Usi per ricarica di un'abilità" }],
  derivate: [{ chiave: "carico", nome: "Carico massimo", parametri: [] },
             { chiave: "bonusFortuna", nome: "Bonus Fortuna sui tiri", parametri: [{ nome: "divisore", predefinito: 100 }] }],
  statistiche: [{ id: 1, codice: "STR", nome: "Forza", archiviata: false }, { id: 9, codice: "LCK", nome: "Fortuna", archiviata: false }],
  risorse: [{ id: 21, codice: "HP", nome: "Punti vita", archiviata: false }],
  miracoli: [{ id: 40, nome: "Cura", archiviata: false }],
  abilita: [{ id: 40, nome: "Cura", tipo: "miracolo", archiviata: false }, { id: 50, nome: "Dardo Arcano", tipo: "incantesimo", archiviata: false }],
};
const STATUS: Limiti = { valoreIstanza: true, potenza: "tutti" };
const riga = (p: Partial<Modificatore>): Modificatore => ({
  id: 1, bersaglio_tipo: "statistica", statistica_id: 1, statistica: "STR", risorsa_id: null, risorsa: null, derivata: null, parametro: null,
  abilita_id: null, abilita: null, tipo: "aumenta", fonte: "attiva", valore: -10, testo: "STR −10%", ...p,
});
const bozza = (p: Partial<Bozza> = {}): Bozza => ({ ...bozzaVuota(VOC), valore: "5", ...p });
/** Una riga che una specializzazione può portare (D105): un valore che un'azione legge per chi agisce. */
const critico = (p: Partial<Bozza> = {}): Bozza => bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "critico", tipo: "somma", ...p });

test("i numeri si scrivono all'italiana, anche con il meno tipografico", () => {
  assert.equal(numero("−10"), -10);
  assert.equal(numero("0,5"), 0.5);
  assert.equal(numero("+20"), 20);
  assert.equal(numero(" "), null);
  assert.ok(Number.isNaN(numero("dieci")));
});

test("una riga salvata torna una bozza e una bozza torna una riga, con un solo bersaglio", () => {
  const b = bozzaDa(riga({}));
  assert.deepEqual([b.id, b.statistica_id, b.valore, b.istanza], [1, 1, "-10", false]);
  assert.deepEqual(righeDa([b], STATUS), [{ id: 1, bersaglio_tipo: "statistica", statistica_id: 1, tipo: "aumenta", valore: -10 }]);
  // il valore vuoto di uno status è «quello di chi applica»: resta vuoto andando e tornando
  const favore = bozzaDa(riga({ id: 2, bersaglio_tipo: "potenza", statistica_id: null, statistica: null, valore: null }));
  assert.equal(favore.istanza, true);
  assert.deepEqual(righeDa([favore], STATUS), [{ id: 2, bersaglio_tipo: "potenza", abilita_id: null, tipo: "aumenta", valore: null }]);
  // un parametro della formula: «imposta divisore = 50»
  const re = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: "50" });
  assert.deepEqual(righeDa([re], STATUS), [{ bersaglio_tipo: "derivata", derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: 50 }]);
  assert.equal(testoBozza(re, VOC), "Bonus Fortuna sui tiri: divisore = 50");
});

test("cambiando il tipo di bersaglio restano i soli riferimenti di quel tipo", () => {
  const b = conBersaglio(bozza({ statistica_id: 9 }), "risorsa_max", VOC);
  assert.deepEqual([b.statistica_id, b.risorsa_id, b.derivata], [null, 21, ""]);
  const d = conBersaglio(b, "derivata", VOC);
  assert.deepEqual([d.risorsa_id, d.derivata, d.parametro], [null, "carico", ""]);
  assert.deepEqual(parametriDi(VOC, "bonusFortuna"), [{ nome: "divisore", predefinito: 100 }]);
  assert.deepEqual(parametriDi(VOC, "carico"), []);
});

test("che cosa manca a una riga, detto in chiaro", () => {
  assert.equal(erroreBozze([bozza()], STATUS), "");
  assert.match(erroreBozze([bozza({ valore: "" })], STATUS), /scrivi il valore/);
  assert.equal(erroreBozze([bozza({ valore: "", istanza: true })], STATUS), "");
  assert.match(erroreBozze([critico({ valore: "", istanza: true })], limitiSpecializzazione(false)), /scrivi il valore/);
  assert.match(erroreBozze([bozza({ valore: "tanto" })], STATUS), /è un numero/);
  assert.match(erroreBozze([bozza({ statistica_id: null })], STATUS), /scegli la statistica/);
  assert.match(erroreBozze([bozza(), bozza({ valore: "9" })], STATUS), /uguale a un altro/);
  assert.equal(erroreBozze([bozza(), bozza({ tipo: "somma" })], STATUS), "");
  assert.match(erroreBozze([bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: "0" })], STATUS),
               /divisore non può essere 0/);
});

test("la potenza: uno status sceglie un miracolo o tutti, una specializzazione solo il suo", () => {
  assert.deepEqual(bersagliAmmessi(VOC, limitiSpecializzazione(false)).map((b) => b.v), ["statistica", "derivata", "risorsa_max", "usi_ricarica"]);
  assert.deepEqual(bersagliAmmessi(VOC, limitiSpecializzazione(true)).map((b) => b.v), ["statistica", "derivata", "risorsa_max", "potenza", "usi_ricarica"]);
  const p = bozza({ bersaglio_tipo: "potenza", statistica_id: null, abilita_id: 40, tipo: "somma", valore: "30" });
  assert.equal(testoBozza(p, VOC), "Potenza di «Cura» +30");
  assert.deepEqual(righeDa([p], STATUS), [{ bersaglio_tipo: "potenza", abilita_id: 40, tipo: "somma", valore: 30 }]);
  // per una specializzazione il miracolo non si manda: è quello della sua istanza, lo mette il server
  assert.deepEqual(righeDa([p], limitiSpecializzazione(true)), [{ bersaglio_tipo: "potenza", tipo: "somma", valore: 30 }]);
  assert.match(erroreBozze([p], limitiSpecializzazione(false)), /solo la specializzazione di un miracolo/);
  assert.equal(testoBozza(bozza({ bersaglio_tipo: "potenza", statistica_id: null, valore: "", istanza: true }), VOC), "Potenza dei miracoli +valore%");
});

test("D86, D98: gli usi per ricarica li dichiara una passiva, uno status o una specializzazione, per un'abilità scelta", () => {
  const PASSIVA: Limiti = { valoreIstanza: false, potenza: "tutti" };
  assert.ok(bersagliAmmessi(VOC, STATUS).some((b) => b.v === "usi_ricarica") && bersagliAmmessi(VOC, PASSIVA).some((b) => b.v === "usi_ricarica"));
  // anche una specializzazione (D98): è una passiva come le altre, se il Master la definisce così
  for (const miracolo of [true, false]) assert.ok(bersagliAmmessi(VOC, limitiSpecializzazione(miracolo)).some((b) => b.v === "usi_ricarica"));
  // scegliendo il bersaglio la riga parte da «somma» e senza abilità: va scelta
  const nuova = conBersaglio(bozza({ valore: "1" }), "usi_ricarica", VOC);
  assert.deepEqual([nuova.tipo, nuova.abilita_id, nuova.statistica_id], ["somma", null, null]);
  assert.match(erroreBozze([nuova], PASSIVA), /scegli l'abilità/);
  const u = { ...nuova, abilita_id: 50 };
  assert.equal(erroreBozze([u], PASSIVA), "");
  assert.equal(testoBozza(u, VOC), "Usi per ricarica di «Dardo Arcano» +1");
  assert.deepEqual(righeDa([u], PASSIVA), [{ bersaglio_tipo: "usi_ricarica", abilita_id: 50, tipo: "somma", valore: 1 }]);
  assert.match(erroreBozze([{ ...u, tipo: "imposta", valore: "0" }], PASSIVA), /almeno 1/);
  // la specializzazione manda l'abilità scelta (per la potenza no: è il miracolo della sua istanza)
  assert.equal(erroreBozze([u], limitiSpecializzazione(false)), "");
  assert.deepEqual(righeDa([u], limitiSpecializzazione(false)), [{ bersaglio_tipo: "usi_ricarica", abilita_id: 50, tipo: "somma", valore: 1 }]);
  assert.match(erroreBozze([nuova], limitiSpecializzazione(false)), /scegli l'abilità/);
  // il miracolo scelto per la potenza non resta attaccato alla riga quando diventa «usi per ricarica», e viceversa
  assert.equal(conBersaglio(bozza({ bersaglio_tipo: "potenza", statistica_id: null, abilita_id: 40 }), "usi_ricarica", VOC).abilita_id, null);
  assert.equal(conBersaglio(u, "potenza", VOC).abilita_id, null);
  assert.equal(conBersaglio(u, "usi_ricarica", VOC).tipo, "somma");
  assert.equal(conBersaglio({ ...u, tipo: "imposta" }, "usi_ricarica", VOC).tipo, "imposta");
});

test("la spiegazione di un calcolo: ciò che ha agito e, a parte, ciò che è stato scartato", () => {
  const sp: Spiegazione = {
    base: 15, valore: 1500,
    applicati: [{ nome: "All In", tipo: "imposta", fonte: "attiva", valore: 1, effetto: "= 1", origine: "status", origine_id: 3, parametro: "divisore" },
                { nome: "Oggetti", tipo: "somma", fonte: "passiva", valore: 2, effetto: "+2", origine: "scheda", origine_id: null }],
    scartati: [{ nome: "Re dei Giochi", tipo: "imposta", fonte: "passiva", valore: 50, effetto: "= 50", origine: "specializzazione", origine_id: 8,
                 parametro: "divisore", motivo: "un effetto attivo prevale su uno passivo: All In" }],
  };
  assert.deepEqual(righeSpiegazione(sp), [
    { testo: "All In: divisore = 1", scartato: false },
    { testo: "Re dei Giochi: divisore = 50 — scartato: un effetto attivo prevale su uno passivo: All In", scartato: true }]);
  assert.equal(eModificato(sp), true);
  assert.equal(eModificato(undefined), false);
  // i soli bonus di oggetti e titoli non sono «un modificatore»: la riga resta quella di sempre
  assert.equal(eModificato({ base: 1, valore: 3, applicati: [sp.applicati[1]], scartati: [] }), false);
  assert.deepEqual(righeSpiegazione(null), []);
});

test("una specializzazione si legge con i suoi modificatori, e la potenza con ciò che l'ha cambiata", () => {
  const p: Particolarita = {
    id: 1, tipo: "specializzazione", mech: {}, mech_nomi: {}, mech_testo: "", mech_versione: 1, grado_nascita: 10, ciclo: 1, concessa_da: 1,
    concessa_da_nome: "Il Narratore", contesto_dio: null, ticket_id: null,
    modificatori: [riga({ testo: "STR +5", tipo: "somma", valore: 5, fonte: "passiva" }), riga({ id: 2, testo: "SP max +10%" })],
  };
  assert.equal(testoModificatori(p.modificatori), "STR +5 · SP max +10%");
  assert.equal(testoParticolarita(p), "STR +5 · SP max +10%");
  assert.equal(testoParticolarita({ ...p, mech_testo: "Applica Veleno." }), "Applica Veleno. · STR +5 · SP max +10%");
  assert.match(rigaParticolarita(p), /Specializzazione \(grado X, ciclo 1 · concessa da Il Narratore\): STR \+5 · SP max \+10%/);
  const a = { potenza: { a: 50, b: 0.1, fede: 1000, valore: 270, modificatori: {
    base: 150, valore: 270, scartati: [],
    applicati: [{ nome: "Cura: specializzazione del ciclo 1", tipo: "somma", fonte: "passiva", valore: 30, effetto: "+30", origine: "specializzazione", origine_id: 1 },
                { nome: "Favore di Solaria", tipo: "aumenta", fonte: "attiva", valore: 50, effetto: "+50%", origine: "status", origine_id: 2 }] } } } as AbilitaConosciuta;
  assert.equal(testoPotenza(a), "50 + 0,1 × Fede 1000 = 150 → 270 (Cura: specializzazione del ciclo 1 +30; Favore di Solaria +50%)");
  assert.equal(testoPotenza({ potenza: { a: 50, b: 0.1, fede: 120, valore: 62 } } as AbilitaConosciuta), "50 + 0,1 × Fede 120 = 62");
});

test("richiesta di specializzazione: basta un modificatore, e senza effetti non si manda una meccanica vuota", () => {
  const ctx: ContestoRichiesta = { tipo: "specializzazione", righe: [], avviso: "", mech_nomi: null,
                                   modificatori: [{ bersaglio_tipo: "derivata", derivata: "critico", tipo: "somma", valore: 10 }] };
  const originale = { istanza_id: 4, mech: null, contesto_dio: null };
  const m = moduloDa("specializzazione", originale, ctx);
  assert.equal(m.modificatori.length, 1);
  assert.equal(erroreModulo("specializzazione", m), "");
  assert.deepEqual(contenutoFinale("specializzazione", originale, m), {
    istanza_id: 4, mech: null, contesto_dio: null, modificatori: [{ bersaglio_tipo: "derivata", derivata: "critico", parametro: null, tipo: "somma", valore: 10 }] });
  assert.match(erroreModulo("specializzazione", { ...m, modificatori: [] }), /almeno un effetto o un modificatore/);
  assert.match(erroreModulo("specializzazione", { ...m, modificatori: [critico({ valore: "" })] }), /scrivi il valore/);
  // D105: una richiesta di specializzazione non porta un bonus a una statistica
  assert.match(erroreModulo("specializzazione", { ...m, modificatori: [bozza()] }), /passiva generale/);
  // una variante non ha modificatori
  assert.deepEqual(moduloDa("variante", originale, { ...ctx, tipo: "variante" }).modificatori, []);
});

test("D105: una specializzazione cambia solo ciò che un'azione legge per chi agisce; il resto è una passiva generale", () => {
  // il server dice che cosa è ammesso: i tipi di bersaglio e, fra i valori derivati, quelli che un'azione legge
  const voc: VocabolarioMod = {
    ...VOC,
    derivate: [...VOC.derivate, { chiave: "critico", nome: "Prob. critico", parametri: [{ nome: "tetto", predefinito: 75 }] },
               { chiave: "blocco", nome: "Prob. blocco", parametri: [] }],
    abilita: [{ id: 60, nome: "Spada", tipo: "skill", archiviata: false, antenati: [] },
              { id: 61, nome: "Spada: Iaido", tipo: "skill", archiviata: false, antenati: [60] },
              { id: 62, nome: "Spada: Scherma", tipo: "skill", archiviata: false, antenati: [60] },
              { id: 50, nome: "Dardo Arcano", tipo: "incantesimo", archiviata: false, antenati: [] }],
    specializzazione: { bersagli: ["derivata", "potenza", "usi_ricarica"], derivate: ["precisione", "critico", "moltFis", "moltMag"] },
  };
  const spec = limitiSpecializzazione(false, 61), miracolo = limitiSpecializzazione(true, 40);
  assert.deepEqual(spec.specializzazione, { nodo: 61 });
  assert.deepEqual(bersagliAmmessi(voc, spec).map((b) => b.v), ["derivata", "usi_ricarica"]);
  assert.deepEqual(bersagliAmmessi(voc, miracolo).map((b) => b.v), ["derivata", "potenza", "usi_ricarica"]);
  assert.deepEqual(derivateAmmesse(voc, spec).map((d) => d.chiave), ["critico"]);
  assert.equal(derivateAmmesse(voc, STATUS).length, voc.derivate.length);            // uno status e una passiva generale: tutto
  assert.deepEqual(bersagliAmmessi(voc, STATUS).map((b) => b.v), voc.bersagli.map((b) => b.v));
  // una riga nuova parte da un valore ammesso, non da una statistica
  const nuova = bozzaVuota(voc, spec);
  assert.deepEqual([nuova.bersaglio_tipo, nuova.derivata, nuova.statistica_id, nuova.tipo], ["derivata", "critico", null, "somma"]);
  assert.equal(conBersaglio({ ...nuova, bersaglio_tipo: "usi_ricarica", derivata: "" }, "derivata", voc, spec).derivata, "critico");
  // «+20 PF massimi», una statistica, una difesa: rifiutati, con l'alternativa
  const pf = bozza({ bersaglio_tipo: "risorsa_max", statistica_id: null, risorsa_id: 21, tipo: "somma", valore: "20" });
  assert.equal(testoBozza(pf, voc), "HP max +20");
  for (const vietata of [pf, bozza(), critico({ derivata: "blocco" })]) {
    assert.match(erroreBozze([vietata], spec, voc), /non porta bonus a statistiche, massimi di risorsa o difese.*passiva generale/);
    assert.equal(erroreBozze([vietata], STATUS, voc), "");                             // una passiva generale li porta
  }
  assert.equal(erroreBozze([critico()], spec, voc), "");
  // gli usi per ricarica: solo del suo nodo o di un suo ramo
  assert.deepEqual(abilitaAmmesse(voc, spec).map((a) => a.id), [61]);
  assert.deepEqual(abilitaAmmesse(voc, limitiSpecializzazione(false, 60)).map((a) => a.id), [60, 61, 62]);
  assert.equal(abilitaAmmesse(voc, STATUS).length, 4);
  const usi = (abilita_id: number) => critico({ bersaglio_tipo: "usi_ricarica", derivata: "", abilita_id });
  assert.equal(erroreBozze([usi(61)], spec, voc), "");
  for (const fuori of [62, 60, 50]) assert.match(erroreBozze([usi(fuori)], spec, voc), /solo del suo nodo o di un suo ramo/);
  assert.ok(sottoIlNodo(voc, limitiSpecializzazione(false), 50) && sottoIlNodo(VOC, spec, 50));   // senza nodo o antenati decide il server
  // la meccanica di una specializzazione non propone l'evento «sempre»
  const eventi = { al_lancio: "Al lancio", quando_colpito: "Quando viene colpito", passivo: "Sempre (passivo)" };
  assert.deepEqual(Object.keys(vocabolarioSpecializzazione({ events: eventi, altro: 1 }).events), ["al_lancio", "quando_colpito"]);
  // una riga di prima che non è più ammessa, e un effetto «sempre», si leggono come tali sulla scheda
  const p: Particolarita = {
    id: 1, tipo: "specializzazione", mech: {}, mech_nomi: {}, mech_testo: "Sempre, +5% precisione su di sé.", mech_versione: 1, grado_nascita: 10,
    ciclo: 1, concessa_da: 1, concessa_da_nome: null, contesto_dio: null, ticket_id: null, fuori_dalle_azioni: 1,
    modificatori: [riga({ testo: "STR +5", tipo: "somma", valore: 5, fonte: "passiva", non_ammesso: "una specializzazione non porta bonus" })],
  };
  assert.equal(testoParticolarita(p), "Sempre, +5% precisione su di sé. (gli effetti «sempre» non valgono: sono di una passiva generale) · "
    + "STR +5 (non vale: STR +5 va in una passiva generale)");
});
