import { test } from "node:test";
import assert from "node:assert/strict";
import type { Contributo, Modificatore, Spiegazione, VocabolarioMod } from "../src/api/modificatori.ts";
import type { AbilitaConosciuta, Particolarita } from "../src/api/pgAbilita.ts";
import {
  AVVISO_LIMITE, avvisoLimite, bozzaDa, bozzaVuota, conBersaglio, contributiCambiati, eModificato, erroreBozze, numero, parametriDi, righeDa,
  righeSpiegazione, rigaTetto, testoBozza, testoContributo, testoModificatori, type BozzaModificatore,
} from "../src/lib/modificatori.ts";
import { rigaParticolarita, testoParticolarita, testoPotenza } from "../src/lib/pgAbilita.ts";

const VOC: VocabolarioMod = {
  tipi: [{ v: "imposta", nome: "imposta" }, { v: "somma", nome: "somma" }, { v: "aumenta", nome: "aumenta di una percentuale" }],
  bersagli: [{ v: "statistica", nome: "Statistica" }, { v: "derivata", nome: "Valore derivato" }, { v: "risorsa_max", nome: "Massimo di una risorsa" },
             { v: "potenza", nome: "Potenza dei miracoli" }, { v: "usi_ricarica", nome: "Usi per ricarica di un'abilità" },
             { v: "costo", nome: "Costo dell'azione" }, { v: "intensita_status", nome: "Intensità di uno status applicato" }],
  derivate: [{ chiave: "carico", nome: "Carico massimo", parametri: [] },
             { chiave: "bonusFortuna", nome: "Bonus Fortuna sui tiri", parametri: [{ nome: "divisore", predefinito: 100 }] }],
  statistiche: [{ id: 1, codice: "STR", nome: "Forza", archiviata: false }, { id: 9, codice: "LCK", nome: "Fortuna", archiviata: false }],
  risorse: [{ id: 21, codice: "HP", nome: "Punti vita", archiviata: false }],
  miracoli: [{ id: 40, nome: "Cura", archiviata: false }],
  abilita: [{ id: 40, nome: "Cura", tipo: "miracolo", archiviata: false }, { id: 50, nome: "Dardo Arcano", tipo: "incantesimo", archiviata: false }],
};
const riga = (p: Partial<Modificatore>): Modificatore => ({
  id: 1, bersaglio_tipo: "statistica", statistica_id: 1, statistica: "STR", risorsa_id: null, risorsa: null, derivata: null, parametro: null,
  abilita_id: null, abilita: null, tipo: "aumenta", effetto: "in_corso", valore: -10, testo: "STR −10%", ...p,
});
const bozza = (p: Partial<BozzaModificatore> = {}): BozzaModificatore => ({ ...bozzaVuota(VOC), valore: "5", ...p });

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
  assert.deepEqual(righeDa([b]), [{ id: 1, bersaglio_tipo: "statistica", statistica_id: 1, tipo: "aumenta", valore: -10 }]);
  // il valore vuoto è «quello della fonte che concede l'abilità»: resta vuoto andando e tornando
  const favore = bozzaDa(riga({ id: 2, bersaglio_tipo: "potenza", statistica_id: null, statistica: null, valore: null }));
  assert.equal(favore.istanza, true);
  assert.deepEqual(righeDa([favore]), [{ id: 2, bersaglio_tipo: "potenza", abilita_id: null, tipo: "aumenta", valore: null }]);
  // un parametro della formula: «imposta divisore = 50»
  const re = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: "50" });
  assert.deepEqual(righeDa([re]), [{ bersaglio_tipo: "derivata", derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: 50 }]);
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
  assert.equal(erroreBozze([bozza()]), "");
  assert.match(erroreBozze([bozza({ valore: "" })]), /scrivi il valore/);
  assert.equal(erroreBozze([bozza({ valore: "", istanza: true })]), "");
  assert.match(erroreBozze([bozza({ valore: "tanto" })]), /è un numero/);
  assert.match(erroreBozze([bozza({ statistica_id: null })]), /scegli la statistica/);
  assert.match(erroreBozze([bozza(), bozza({ valore: "9" })]), /uguale a un altro/);
  assert.equal(erroreBozze([bozza(), bozza({ tipo: "somma" })]), "");
  assert.match(erroreBozze([bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: "0" })]),
               /divisore non può essere 0/);
});

test("la potenza: un miracolo scelto, o tutti", () => {
  const p = bozza({ bersaglio_tipo: "potenza", statistica_id: null, abilita_id: 40, tipo: "somma", valore: "30" });
  assert.equal(testoBozza(p, VOC), "Potenza di «Cura» +30");
  assert.deepEqual(righeDa([p]), [{ bersaglio_tipo: "potenza", abilita_id: 40, tipo: "somma", valore: 30 }]);
  assert.equal(erroreBozze([p]), "");
  assert.equal(testoBozza(bozza({ bersaglio_tipo: "potenza", statistica_id: null, valore: "", istanza: true }), VOC), "Potenza dei miracoli +valore%");
});

test("D86, D98: gli usi per ricarica li dichiara un'abilità passiva, per un'abilità scelta", () => {
  // scegliendo il bersaglio la riga parte da «somma» e senza abilità: va scelta
  const nuova = conBersaglio(bozza({ valore: "1" }), "usi_ricarica", VOC);
  assert.deepEqual([nuova.tipo, nuova.abilita_id, nuova.statistica_id], ["somma", null, null]);
  assert.match(erroreBozze([nuova]), /scegli l'abilità/);
  const u = { ...nuova, abilita_id: 50 };
  assert.equal(erroreBozze([u]), "");
  assert.equal(testoBozza(u, VOC), "Usi per ricarica di «Dardo Arcano» +1");
  assert.deepEqual(righeDa([u]), [{ bersaglio_tipo: "usi_ricarica", abilita_id: 50, tipo: "somma", valore: 1 }]);
  assert.match(erroreBozze([{ ...u, tipo: "imposta", valore: "0" }]), /almeno 1/);
  // il miracolo scelto per la potenza non resta attaccato alla riga quando diventa «usi per ricarica», e viceversa
  assert.equal(conBersaglio(bozza({ bersaglio_tipo: "potenza", statistica_id: null, abilita_id: 40 }), "usi_ricarica", VOC).abilita_id, null);
  assert.equal(conBersaglio(u, "potenza", VOC).abilita_id, null);
  assert.equal(conBersaglio(u, "usi_ricarica", VOC).tipo, "somma");
  assert.equal(conBersaglio({ ...u, tipo: "imposta" }, "usi_ricarica", VOC).tipo, "imposta");
});

test("D113 §2: la spiegazione di un calcolo: ciò che ha agito e, a parte, ciò che è stato scartato con il motivo", () => {
  const sp: Spiegazione = {
    base: 15, valore: 1500,
    applicati: [{ nome: "All In", tipo: "imposta", effetto_tipo: "in_corso", valore: 1, effetto: "= 1", origine: "status", origine_id: 3, parametro: "divisore" },
                { nome: "Oggetti", tipo: "somma", effetto_tipo: "permanente", valore: 2, effetto: "+2", origine: "scheda", origine_id: null }],
    scartati: [{ nome: "Re dei Giochi", tipo: "imposta", effetto_tipo: "permanente", valore: 50, effetto: "= 50", origine: "abilita", origine_id: 8,
                 parametro: "divisore", motivo: "un effetto in corso prevale su uno permanente: All In" }],
  };
  assert.deepEqual(righeSpiegazione(sp), [
    { testo: "All In: divisore = 1", scartato: false },
    { testo: "Re dei Giochi: divisore = 50 — scartato: un effetto in corso prevale su uno permanente: All In", scartato: true }]);
  assert.equal(eModificato(sp), true);
  assert.equal(eModificato(undefined), false);
  // i soli bonus di oggetti e titoli non sono «un modificatore»: la riga resta quella di sempre
  assert.equal(eModificato({ base: 1, valore: 3, applicati: [sp.applicati[1]], scartati: [] }), false);
  assert.deepEqual(righeSpiegazione(null), []);
});

test("D112: una specializzazione si legge con l'abilità che concede, e la potenza con ciò che l'ha cambiata", () => {
  const p: Particolarita = {
    id: 1, tipo: "specializzazione", mech: {}, mech_testo: "", mech_versione: 1, grado_nascita: 10, ciclo: 1, concessa_da: 1,
    concessa_da_nome: "Il Narratore", contesto_dio: null, ticket_id: null, abilita_id: 70, abilita: "Mano ferma",
  };
  assert.equal(testoModificatori([riga({ testo: "STR +5" }), riga({ id: 2, testo: "SP max +10%" })]), "STR +5 · SP max +10%");
  assert.equal(testoParticolarita(p), "concede «Mano ferma»");
  // il server può descrivere l'abilità accanto all'id
  assert.equal(testoParticolarita({ ...p, abilita: { id: 70, nome: "Mano ferma", tipo: "passiva", testo: "STR +5 · SP max +10%" } }),
               "concede «Mano ferma» (passiva): STR +5 · SP max +10%");
  assert.match(rigaParticolarita(p), /Specializzazione \(grado X, ciclo 1 · concessa da Il Narratore\): concede «Mano ferma»/);
  const a = { potenza: { a: 50, b: 0.1, fede: 1000, valore: 270, modificatori: {
    base: 150, valore: 270, scartati: [],
    applicati: [{ nome: "Mano che guarisce", tipo: "somma", effetto_tipo: "permanente", valore: 30, effetto: "+30", origine: "abilita", origine_id: 1 },
                { nome: "Favore di Solaria", tipo: "aumenta", effetto_tipo: "in_corso", valore: 50, effetto: "+50%", origine: "status", origine_id: 2 }] } } } as AbilitaConosciuta;
  assert.equal(testoPotenza(a), "50 + 0,1 × Fede 1000 = 150 → 270 (Mano che guarisce +30; Favore di Solaria +50%)");
  assert.equal(testoPotenza({ potenza: { a: 50, b: 0.1, fede: 120, valore: 62 } } as AbilitaConosciuta), "50 + 0,1 × Fede 120 = 62");
});

test("D112: un solo comportamento per tutti: nessun bersaglio è rifiutato per chi concede l'abilità", () => {
  // «+20 PF massimi», una statistica, una difesa, gli usi di qualunque abilità: righe valide come le altre
  const pf = bozza({ bersaglio_tipo: "risorsa_max", statistica_id: null, risorsa_id: 21, tipo: "somma", valore: "20" });
  assert.equal(testoBozza(pf, VOC), "HP max +20");
  const blocco = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "blocco", tipo: "somma" });
  const usi = bozza({ bersaglio_tipo: "usi_ricarica", statistica_id: null, abilita_id: 50, tipo: "somma", valore: "1" });
  for (const r of [pf, bozza(), blocco, usi]) assert.equal(erroreBozze([r]), "");
  // una riga nuova parte dalla prima statistica, per ogni abilità
  const nuova = bozzaVuota(VOC);
  assert.deepEqual([nuova.bersaglio_tipo, nuova.statistica_id, nuova.tipo, nuova.status_id], ["statistica", 1, "aumenta", null]);
});

// ---------------------------------------------------------------- D113: contributo di una statistica, effetti in corso e permanenti

test("D113 §5: il contributo di una statistica è un bersaglio: statistica per id, fattore o divisore", () => {
  const c = conBersaglio(bozza(), "contributo", VOC);
  assert.deepEqual([c.bersaglio_tipo, c.statistica_id, c.parametro, c.derivata], ["contributo", 1, "fattore", ""]);
  const re = { ...c, statistica_id: 9, tipo: "imposta" as const, valore: "2" };
  assert.equal(testoBozza(re, VOC), "Contributo di LCK: fattore = 2");
  assert.deepEqual(righeDa([re]), [{ bersaglio_tipo: "contributo", statistica_id: 9, parametro: "fattore", tipo: "imposta", valore: 2 }]);
  assert.equal(erroreBozze([re]), "");
  // il divisore non può essere 0, come quello di una derivata; senza statistica o senza parametro la riga non è pronta
  assert.match(erroreBozze([{ ...re, parametro: "divisore", valore: "0" }]), /un divisore non può essere 0/);
  assert.match(erroreBozze([{ ...re, statistica_id: null }]), /scegli la statistica/);
  assert.match(erroreBozze([{ ...re, parametro: "" }]), /scegli fattore o divisore/);
  // «−1» rovescia il contributo (la Sfortuna): è un valore valido
  assert.equal(erroreBozze([{ ...re, valore: "-1" }]), "");
  // una riga salvata torna bozza com'era; cambiando bersaglio il parametro del contributo non resta
  assert.equal(bozzaDa(riga({ bersaglio_tipo: "contributo", statistica_id: 9, parametro: "divisore", tipo: "imposta", valore: 1 })).parametro, "divisore");
  assert.deepEqual([conBersaglio(re, "statistica", VOC).parametro, conBersaglio(re, "derivata", VOC).parametro], ["", ""]);
});

test("D113 §5: i termini di una formula si leggono con il loro contributo, e solo quelli cambiati si ripetono", () => {
  const esiti = { fattore: { base: 1, valore: 1, applicati: [], scartati: [] }, divisore: { base: 20, valore: 20, applicati: [], scartati: [] } };
  const dex: Contributo = { statistica_id: 2, codice: "DEX", valore: 139, molt: 1, divisore_formula: 20, fattore: 1, divisore: 20, contributo: 6.95, esiti };
  const lck: Contributo = { statistica_id: 9, codice: "LCK", valore: 1510, molt: 1, divisore_formula: 20, fattore: 2, divisore: 20, contributo: 151, esiti };
  assert.equal(testoContributo(lck), "LCK 1510 ×2 / 20 = 151");
  assert.equal(testoContributo({ ...lck, fattore: -1, divisore: 1, contributo: -1510 }), "LCK 1510 ×−1 = −1510");
  assert.deepEqual(contributiCambiati([dex, lck]), ["LCK 1510 ×2 / 20 = 151"]);
  assert.deepEqual(contributiCambiati(undefined), []);
});

test("D116: il tetto di critico e blocco lo cambia chiunque; l'editor avvisa, non blocca", () => {
  const tetto = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "critico", parametro: "tetto", tipo: "imposta", valore: "100" });
  assert.equal(avvisoLimite([bozza(), tetto]), "questa abilità supera un limite del gioco");
  assert.equal(avvisoLimite([tetto], "status"), "questo status supera un limite del gioco");
  assert.equal(avvisoLimite([tetto], "status"), AVVISO_LIMITE.status);
  // il valore finale del critico non è un limite: nessun avviso
  assert.equal(avvisoLimite([{ ...tetto, parametro: "" }, bozza()]), null);
  // è un avviso: la riga si salva lo stesso
  assert.equal(erroreBozze([tetto]), "");
  const f = (n: number) => `${n}%`;
  // chi lo cambia: l'abilità, e la fonte che la concede, qualunque sia; uno status; un effetto nascosto
  assert.equal(rigaTetto({ predefinito: 75, valore: 100, tagliato: false, prima: 90,
                           cambiato_da: [{ nome: "Duellante", passiva: "Occhio fino" }, { nome: null, passiva: "Furia" },
                                         { nome: null, passiva: null, nascosto: true }] }, f),
               "Tetto: 100% (di norma 75%; lo cambia Occhio fino (da Duellante), Furia, un effetto nascosto)");
  assert.equal(rigaTetto({ predefinito: 75, valore: 75, tagliato: true, prima: 90, cambiato_da: [] }, f),
               "Tetto: 75% · il valore sarebbe 90%: ciò che eccede si perde");
});

test("D476, D477: la rigenerazione chiede la risorsa, e una riga può valere contro un'etichetta", () => {
  const voc: VocabolarioMod = { ...VOC, etichette: [{ id: 295, nome: "Non-morto", archiviata: false }] };
  const regen = conBersaglio(bozza(), "rigenerazione", voc);
  assert.equal(regen.risorsa_id, 21);
  assert.equal(regen.tipo, "somma");  // un numero di punti, non una percentuale
  assert.equal(testoBozza({ ...regen, valore: "3" }, voc), "Regen HP +3");
  assert.equal(erroreBozze([{ ...regen, risorsa_id: null }]), "Modificatore 1: scegli la risorsa.");
  assert.deepEqual(righeDa([{ ...regen, valore: "3" }])[0], { bersaglio_tipo: "rigenerazione", risorsa_id: 21, tipo: "somma", valore: 3 });
  const contro = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "carico", tipo: "aumenta", valore: "10", contro_etichetta_id: 295 });
  assert.equal(testoBozza(contro, voc), "Carico massimo +10% contro «Non-morto»");
  assert.match(testoBozza({ ...contro, derivata: "requisiti", tipo: "imposta", valore: "0" }, voc), / = 0 per gli oggetti «Non-morto»$/);  // D649
  assert.equal(righeDa([contro])[0].contro_etichetta_id, 295);
  assert.equal(bozzaDa(riga({ contro_etichetta_id: 295 })).contro_etichetta_id, 295);
  // la stessa riga, contro chiunque e contro i non-morti, non è un doppione
  assert.equal(erroreBozze([contro, { ...contro, contro_etichetta_id: null }]), "");
});
