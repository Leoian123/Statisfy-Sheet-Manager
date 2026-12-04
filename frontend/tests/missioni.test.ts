import { test } from "node:test";
import assert from "node:assert/strict";
import {
  bozzaRicompensa, chiave, daChiave, erroreRicompensa, moduloMissioneDa, ricompensaDa, secondiDi, unitaDi,
  durataBreve, fatti, giornoDi, nomeEntita, oraDi, ordinaAvvisi, partyCambiato, ricompenseProposte, secondiOrologio,
  righeReputazioneChiusura, statoVisto, testoConteggio, testoOrologio, testoRicompensa, testoScadenza,
} from "../src/lib/missioni.ts";

test("scelta 4281: la reputazione della chiusura, una riga per PG e bersaglio; quella non cambiata con le note", () => {
  const r = righeReputazioneChiusura([
    { verso: "npc", da: "finale «Fatto»", valore: 2, note: [],
      a: [{ pg: { id: 1, nome: "Kelvin" }, bersaglio: { tipo: "npc", id: 7, nome: "Marta" }, valore: -5, fascia: "Ostile" }] },
    { verso: "committente", da: "obiettivo «Topi»", valore: -15000, a: [], note: ["Il committente non è un PNG: non cambia."] },
  ]);
  assert.deepEqual(r.map((x) => [x.pg, x.bersaglio, x.delta, x.valore, x.fascia, x.cambiata]),
    [["Kelvin", "Marta", "+2", "−5", "Ostile", true], ["", "il committente", "−15.000", "", "", false]]);
  assert.deepEqual(r[1].note, ["Il committente non è un PNG: non cambia."]);
  assert.deepEqual(righeReputazioneChiusura(undefined), []);
});

const G = 86400;

test("D269: l'orologio si legge come giorno dall'apertura dell'MMO e ora del giorno", () => {
  assert.equal(giornoDi(100 * G), 100);
  assert.equal(oraDi(100 * G), "00:00");
  assert.equal(testoOrologio(100 * G + 8 * 3600 + 5 * 60 + 59), "Giorno 100 · 08:05");
  assert.equal(testoOrologio(0), "Giorno 0 · 00:00");
  assert.equal(giornoDi(-5), 0);
});

test("D269: regolare l'orologio da giorno e ora scritti nel modulo", () => {
  assert.equal(secondiOrologio("100", "08:30"), 100 * G + 8 * 3600 + 30 * 60);
  assert.equal(secondiOrologio("101", "8"), 101 * G + 8 * 3600);
  assert.equal(secondiOrologio("0", "0.05"), 300);
  assert.equal(secondiOrologio("", "08:00"), null);
  assert.equal(secondiOrologio("-1", "08:00"), null);
  assert.equal(secondiOrologio("1.5", "08:00"), null);
  assert.equal(secondiOrologio("100", "24:00"), null);
  assert.equal(secondiOrologio("100", "08:60"), null);
  assert.equal(secondiOrologio("100", "mezzogiorno"), null);
});

test("una durata in breve: le due unità più grandi", () => {
  assert.equal(durataBreve(2 * G + 3 * 3600 + 59), "2 g 3 h");
  assert.equal(durataBreve(G), "1 g");
  assert.equal(durataBreve(45 * 60), "45 min");
  assert.equal(durataBreve(3600 + 30), "1 h 30 s");
  assert.equal(durataBreve(0), "0 s");
});

test("D248, D257: lo stato di un finale e la sua scadenza rispetto all'orologio", () => {
  assert.equal(statoVisto({ stato: "aperto", pronto: true }), "pronto");
  assert.equal(statoVisto({ stato: "aperto", pronto: false }), "aperto");
  assert.equal(statoVisto({ stato: "scaduto", pronto: false }), "scaduto");
  assert.equal(statoVisto({ stato: "raggiunto", pronto: false }), "raggiunto");
  assert.equal(testoScadenza({ stato: "aperto", scadenza_s: 2 * G, scade_a: 102 * G, secondi_rimasti: G + 3600 }), "scade fra 1 g 1 h");
  assert.equal(testoScadenza({ stato: "aperto", scadenza_s: 60, scade_a: 100 * G, secondi_rimasti: 0 }), "scade adesso");
  assert.equal(testoScadenza({ stato: "scaduto", scadenza_s: G, scade_a: 101 * G + 3600, secondi_rimasti: 0 }), "scaduto (Giorno 101 · 01:00)");
  assert.equal(testoScadenza({ stato: "aperto", scadenza_s: G, scade_a: null, secondi_rimasti: null }), "1 g dall'apertura");
  assert.equal(testoScadenza({ stato: "aperto", scadenza_s: null, scade_a: null, secondi_rimasti: null }), "");
});

test("D245, D258: il conteggio di un obiettivo e quanti sono spuntati", () => {
  assert.equal(testoConteggio({ conteggio: 2, conteggio_totale: 3 }), "2 di 3");
  assert.equal(testoConteggio({ conteggio: 0, conteggio_totale: null }), "");
  assert.equal(fatti([{ spuntato: true }, { spuntato: false }, { spuntato: false }]), "1 di 3");
  assert.equal(fatti([]), "0 di 0");
});

test("D251, D271: il party è cambiato se cambiano i PG, non i PNG", () => {
  const apertura = [{ tipo: "pg" as const, id: 1 }, { tipo: "npc" as const, id: 7 }];
  assert.equal(partyCambiato(apertura, [{ tipo: "pg", id: 1 }]), false);
  assert.equal(partyCambiato(apertura, [{ tipo: "pg", id: 1 }, { tipo: "pg", id: 2 }]), true);
  assert.equal(partyCambiato(apertura, []), true);
  assert.equal(partyCambiato([{ tipo: "assente", id: null }], []), false);
});

test("D252: le ricompense probabili diventano la proposta delle vere, e si dicono in una riga", () => {
  const r = { id: 4, testo: "Uovo di Wyrm", voce: { id: 9, nome: "Uovo", tipo: "oggetto" }, rarita: "raro", rarita_nome: "Raro",
    quantita: 2, per_ciascuno: false, durata_s: null };
  assert.deepEqual(ricompenseProposte([r]), [{ testo: "Uovo di Wyrm", voce_id: 9, rarita: "raro", quantita: 2, per_ciascuno: false, durata_s: null }]);
  assert.equal(testoRicompensa(r), "Uovo: Uovo di Wyrm ×2 · Raro · una sola");
  assert.equal(testoRicompensa({ ...r, voce: null, quantita: null, per_ciascuno: true, rarita_nome: "" }), "Uovo di Wyrm · per ciascuno");
  assert.equal(testoRicompensa({ ...r, testo: "", voce: { id: 3, nome: "Benedizione", tipo: "status" }, quantita: null, durata_s: 3600 }),
    "Benedizione · Raro · una sola · dura 1 h");
});

test("D252, D272: la bozza di una ricompensa, i suoi errori e ciò che si manda", () => {
  const b = bozzaRicompensa({ testo: "Benedizione", voce_id: 3, rarita: "raro", quantita: null, per_ciascuno: false, durata_s: 2 * G });
  assert.deepEqual(b, { testo: "Benedizione", voce_id: 3, rarita: "raro", quantita: "", per_ciascuno: false, durataQ: "2", durataU: "g" });
  assert.deepEqual(ricompensaDa(b, true), { testo: "Benedizione", voce_id: 3, rarita: "raro", quantita: null, per_ciascuno: false, durata_s: 2 * G });
  // una voce che non dura non manda la durata
  assert.equal(ricompensaDa(b, false).durata_s, null);
  assert.equal(erroreRicompensa(b, 0), "");
  assert.match(erroreRicompensa(bozzaRicompensa(), 1), /^Ricompensa 2: scrivi/);
  assert.match(erroreRicompensa({ ...b, quantita: "1,5" }, 0), /quantità/);
  assert.match(erroreRicompensa({ ...b, durataQ: "-3" }, 0), /durata/);
  assert.equal(bozzaRicompensa().per_ciascuno, true);
  assert.deepEqual(unitaDi(5400), { quanto: "90", unita: "min" });
  assert.equal(secondiDi("", "h"), null);
  assert.equal(secondiDi("1,5", "h"), 5400);
  assert.equal(secondiDi("x", "h"), undefined);
  assert.equal(chiave("pg", 3), "pg:3");
  assert.equal(chiave("mondo"), "mondo");
  assert.deepEqual(daChiave("npc:7"), { tipo: "npc", id: 7 });
  assert.deepEqual(daChiave("nessuno"), { tipo: "nessuno", id: null });
});

test("D254: la proposta del giocatore nel modulo del Master", () => {
  assert.deepEqual(moduloMissioneDa({ pg_id: 1, titolo: "Il lupo", descrizione: "Alba Chiara", rarita: "raro", livello_consigliato: 12 }),
    { titolo: "Il lupo", descrizione: "Alba Chiara", rarita: "raro", livello: "12" });
  assert.deepEqual(moduloMissioneDa(null), { titolo: "", descrizione: "", rarita: "", livello: "" });
  assert.deepEqual(moduloMissioneDa({ titolo: "X", rarita: null, livello_consigliato: null }), { titolo: "X", descrizione: "", rarita: "", livello: "" });
});

test("le entità per nome e gli avvisi in ordine (gli evidenti per primi)", () => {
  assert.equal(nomeEntita({ tipo: "mondo", id: null, nome: "il Mondo", presente: true }), "il Mondo");
  assert.equal(nomeEntita({ tipo: "assente", id: null, nome: "Marta", presente: false }), "Marta (non c'è più)");
  assert.equal(nomeEntita(null), "—");
  const a = (tipo: "finale_scaduto" | "nessun_finale_aperto" | "missione_successiva", evidente = false) =>
    ({ tipo, evidente, missione_id: 1, partecipazione_id: 1, finale_id: null, testo: tipo });
  assert.deepEqual(ordinaAvvisi([a("finale_scaduto"), a("missione_successiva"), a("nessun_finale_aperto", true)]).map((x) => x.tipo),
    ["nessun_finale_aperto", "missione_successiva", "finale_scaduto"]);
});
