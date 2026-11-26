import { test } from "node:test";
import assert from "node:assert/strict";
import type { Modificatore, Spiegazione, VocabolarioMod } from "../src/api/modificatori.ts";
import type { AbilitaConosciuta, Particolarita } from "../src/api/pgAbilita.ts";
import {
  bozzaDa, bozzaVuota, conBersaglio, eModificato, erroreBozze, numero, parametriDi, righeDa, righeSpiegazione, testoBozza, testoModificatori,
  type Bozza,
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
  abilita_id: null, abilita: null, tipo: "aumenta", fonte: "attiva", valore: -10, testo: "STR −10%", ...p,
});
const bozza = (p: Partial<Bozza> = {}): Bozza => ({ ...bozzaVuota(VOC), valore: "5", ...p });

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

test("la spiegazione di un calcolo: ciò che ha agito e, a parte, ciò che è stato scartato", () => {
  const sp: Spiegazione = {
    base: 15, valore: 1500,
    applicati: [{ nome: "All In", tipo: "imposta", fonte: "attiva", valore: 1, effetto: "= 1", origine: "status", origine_id: 3, parametro: "divisore" },
                { nome: "Oggetti", tipo: "somma", fonte: "passiva", valore: 2, effetto: "+2", origine: "scheda", origine_id: null }],
    scartati: [{ nome: "Re dei Giochi", tipo: "imposta", fonte: "passiva", valore: 50, effetto: "= 50", origine: "abilita", origine_id: 8,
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

test("D112: una specializzazione si legge con l'abilità che concede, e la potenza con ciò che l'ha cambiata", () => {
  const p: Particolarita = {
    id: 1, tipo: "specializzazione", mech: {}, mech_nomi: {}, mech_testo: "", mech_versione: 1, grado_nascita: 10, ciclo: 1, concessa_da: 1,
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
    applicati: [{ nome: "Mano che guarisce", tipo: "somma", fonte: "passiva", valore: 30, effetto: "+30", origine: "abilita", origine_id: 1 },
                { nome: "Favore di Solaria", tipo: "aumenta", fonte: "attiva", valore: 50, effetto: "+50%", origine: "status", origine_id: 2 }] } } } as AbilitaConosciuta;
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
