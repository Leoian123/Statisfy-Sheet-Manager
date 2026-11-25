import { test } from "node:test";
import assert from "node:assert/strict";
import type { AbilitaConosciuta } from "../src/api/pgAbilita.ts";
import type { ContestoRichiesta } from "../src/api/richiesteAbilita.ts";
import { testoPotenza } from "../src/lib/pgAbilita.ts";
import { contenutoFinale, eRichiestaAbilita, erroreModulo, moduloDa, numero, testoEsito, testoRisultato } from "../src/lib/richiesteAbilita.ts";

const ctx = (p: Partial<ContestoRichiesta> = {}): ContestoRichiesta => ({ tipo: "variante", righe: [], avviso: "", ...p });
const effetto = { trigger: { evento: "al_lancio" as const }, bersaglio: { lato: "nemico" as const, forma: "singolo" as const },
                  azione: { op: "status_applica" as const, status: "Veleno", turni: 2 } };

test("solo i quattro tipi sulle abilità hanno il loro modulo", () => {
  for (const t of ["evoluzione", "variante", "specializzazione", "miracolo"]) assert.equal(eRichiestaAbilita(t), true);
  assert.equal(eRichiestaAbilita("combinazione_status"), false);
  assert.equal(eRichiestaAbilita(null), false);
});

test("numeri scritti all'italiana", () => {
  assert.equal(numero("0,1"), 0.1);
  assert.equal(numero(" 50 "), 50);
  assert.equal(numero(""), null);
  assert.ok(Number.isNaN(numero("dieci")));
});

test("evoluzione: il contenuto finale indica il ramo per id oppure la skill nuova, mai tutti e due", () => {
  const originale = { istanza_id: 7, abilita_id: 12, nuova: null };
  const m = moduloDa("evoluzione", originale, ctx({ tipo: "evoluzione" }));
  assert.equal(m.via, "ramo");
  assert.equal(erroreModulo("evoluzione", m), "");
  assert.deepEqual(contenutoFinale("evoluzione", originale, { ...m, abilita_id: 15 }), { istanza_id: 7, abilita_id: 15, nuova: null });
  const nuova = { ...m, via: "nuova" as const, nome: " Spada: Iaido ", descrizione: "Estrazione fulminea", categoria_id: 3 };
  assert.deepEqual(contenutoFinale("evoluzione", originale, nuova),
    { istanza_id: 7, abilita_id: null, nuova: { nome: "Spada: Iaido", descrizione: "Estrazione fulminea", categoria_id: 3, mech: null, x_ciclo: null } });
  assert.match(erroreModulo("evoluzione", { ...nuova, nome: "x" }), /nome/);
  assert.match(erroreModulo("evoluzione", { ...m, abilita_id: null }), /ramo/);
});

test("variante e specializzazione: si manda solo ciò che si aggiunge", () => {
  const originale = { istanza_id: 4, mech: null, contesto_dio: null };
  const vuoto = moduloDa("specializzazione", originale, ctx({ tipo: "specializzazione", mech_nomi: null }));
  assert.match(erroreModulo("specializzazione", vuoto), /almeno un effetto/);
  const m = moduloDa("specializzazione", originale, ctx({ tipo: "specializzazione", mech_nomi: { v: 1, effetti: [effetto], etichette: ["Lama"] } }));
  assert.equal(erroreModulo("specializzazione", m), "");
  const finale = contenutoFinale("specializzazione", originale, { ...m, contesto_dio: "  " });
  assert.deepEqual(Object.keys(finale).sort(), ["contesto_dio", "istanza_id", "mech", "modificatori"]);  // passo 8: anche i modificatori
  assert.deepEqual(finale.modificatori, []);
  assert.equal(finale.contesto_dio, null);
  assert.deepEqual(Object.keys(finale.mech as object).sort(), ["effetti", "etichette", "interazioni", "rider", "v"]);  // niente tipo, costi, durata
});

test("miracolo: il dio e il PG per id, la potenza con due numeri o nessuno", () => {
  const originale = { nome: "Cura", descrizione: "Chiude le ferite", dio_id: 9, potenza_a: 50, potenza_b: 0.1, mech: null, x_ciclo: null, pg_id: 2,
                      forgia: { natura: "guarigione", livello: 1, costo: 25, ricarica: 1, voti: ["Non mentire"], contro: "cessa", contro_nota: "" } };
  const m = moduloDa("miracolo", originale, ctx({ tipo: "miracolo" }));
  assert.equal(m.potenza_a, "50");
  assert.equal(m.potenza_b, "0,1");
  assert.equal(erroreModulo("miracolo", m), "");
  const finale = contenutoFinale("miracolo", originale, { ...m, potenza_a: "80", potenza_b: "0,25", dio_id: 11, pg_id: null });
  assert.equal(finale.potenza_a, 80);
  assert.equal(finale.potenza_b, 0.25);
  assert.equal(finale.dio_id, 11);
  assert.equal(finale.pg_id, null);
  assert.deepEqual(finale.forgia, originale.forgia);  // ciò che il wizard ha raccolto resta
  assert.match(erroreModulo("miracolo", { ...m, potenza_b: "" }), /sia a sia b/);
  assert.match(erroreModulo("miracolo", { ...m, dio_id: null }), /dio/);
});

test("testi dell'esito", () => {
  assert.equal(testoEsito("accettata_modificata", "Sara"), "Accettata con modifiche da Sara");
  assert.equal(testoEsito("rifiutata", null), "Rifiutata");
  assert.match(testoRisultato("evoluzione", { definizione_creata: true }), /nato nel catalogo/);
  assert.match(testoRisultato("specializzazione", { ciclo: 2 }), /ciclo 2/);
  assert.match(testoRisultato("miracolo", { abilita_id: 5 }), /nel catalogo\.$/);
});

test("la potenza di un miracolo sulla scheda: a + b × Fede con la Fede del personaggio", () => {
  const a = { potenza: { a: 50, b: 0.1, fede: 120, valore: 62 } } as AbilitaConosciuta;
  assert.equal(testoPotenza(a), "50 + 0,1 × Fede 120 = 62");
  assert.equal(testoPotenza({} as AbilitaConosciuta), "");
});
