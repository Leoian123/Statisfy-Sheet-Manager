import { test } from "node:test";
import assert from "node:assert/strict";
import { bozzaRoutine, cambiati, corpoQuando, corpoRoutine, passoNuovo, quantiGiri, rende, righeEsito, sale, stopNuovo, testoCompagni, testoFonti, testoQuando, type CorpoRoutine } from "../src/lib/routine.ts";

const CACCIA = { prede: [], bottino: [], scontro: null };
const ORA = 3600, GIORNO = 86400;
const studio: CorpoRoutine = { nome: "Studio", contesto_id: 4, stop: [{ risorsa_id: 2, sotto_pct: 40 }],
  passi: [{ abilita_id: 7, terreno_id: null, specie_id: null, oggetto_id: 9, copia_id: 12 as number | null, progetto_id: null as number | null, possedimento_id: null as number | null, durata_s: ORA, pet: [] as number[] }], pet_giu: null, pet_sotto_pct: null, compagni: [] as number[] };

test("una routine letta e rimandata senza cambi è la stessa", () => {
  assert.deepEqual(corpoRoutine(bozzaRoutine(studio)), studio);
  assert.deepEqual(cambiati(studio, corpoRoutine(bozzaRoutine(studio)) as CorpoRoutine), {});
});

test("il modulo dice che cosa manca", () => {
  const b = bozzaRoutine(studio);
  assert.match(corpoRoutine(bozzaRoutine()) as string, /nome/);
  assert.match(corpoRoutine({ ...b, contesto_id: null }) as string, /che cosa fa/);
  assert.match(corpoRoutine({ ...b, passi: [passoNuovo({ abilita_id: 7 })] }) as string, /Passo 1: scrivi quanto dura/);
  assert.match(corpoRoutine({ ...b, passi: [{ ...passoNuovo(), durata_s: undefined }] }) as string, /non è scritta bene/);
  for (const sotto_pct of [0, 100, 12.5]) assert.match(corpoRoutine({ ...b, stop: [stopNuovo({ risorsa_id: 2, sotto_pct })] }) as string, /da 1 a 99/);
  assert.match(corpoRoutine({ ...b, stop: [...b.stop, stopNuovo({ risorsa_id: 2, sotto_pct: 10 })] }) as string, /una sola per risorsa/);
});

test("un passo con una preda si conserva anche senza durata", () => {
  const caccia = { ...studio, passi: [{ abilita_id: null, terreno_id: 8, specie_id: 3, oggetto_id: null, copia_id: null, progetto_id: null, possedimento_id: null, durata_s: null, pet: [5, 4] }], pet_giu: 1, pet_sotto_pct: 20, compagni: [6, 8] };
  assert.deepEqual(corpoRoutine(bozzaRoutine(caccia)), caccia);
  assert.match(quantiGiri(caccia.passi, ORA), /non nasce più/);
  assert.equal(quantiGiri([{ ...caccia.passi[0], cerca_s: 600 }], ORA), "6 giri da 10 min.");
  assert.match(corpoRoutine({ ...bozzaRoutine(studio), passi: [passoNuovo({ terreno_id: 0, specie_id: 0 })] }) as string, /che cosa caccia/);
});

test("D390: il nome è libero, il resto rimette in approvazione", () => {
  const nome = cambiati(studio, { ...studio, nome: "Studio all'alba" });
  assert.deepEqual(nome, { nome: "Studio all'alba" });
  assert.equal(rende(nome), false);
  assert.equal(rende(cambiati(studio, { ...studio, stop: [] })), true);
  assert.equal(rende(cambiati(studio, { ...studio, contesto_id: 5 })), true);
});

test("quanti giri stanno in un blocco", () => {
  assert.equal(quantiGiri(studio.passi, 2.5 * ORA), "2 giri da 1 h.");
  assert.equal(quantiGiri(studio.passi, ORA), "1 giro da 1 h.");
  assert.match(quantiGiri(studio.passi, 600), /non ci sta intero/);
});

test("quando si fa: che cosa si manda e che cosa non va", () => {
  const base = { ora: 10 * GIORNO, durata: ORA, ripete: true, ogni: GIORNO };
  assert.deepEqual(corpoQuando(base, 0, "data"), { prossima_ora: 10 * GIORNO, ogni_s: GIORNO, durata_s: ORA });
  assert.deepEqual(corpoQuando({ ...base, ripete: false }, 0, "data"), { prossima_ora: 10 * GIORNO, ogni_s: null, durata_s: ORA });
  assert.equal(corpoQuando({ ...base, ora: null }, 0, "data"), "data");
  assert.match(corpoQuando({ ...base, durata: 2 * GIORNO }, 0, "data") as string, /durare più/);
  assert.match(corpoQuando({ ...base, ripete: false }, 11 * GIORNO, "data") as string, /già passato/);
  assert.equal(typeof corpoQuando(base, 11 * GIORNO, "data"), "object"); // una ricorrente può essere cominciata prima
});

test("di una ricorrente si dice la prossima volta dal presente del PG", () => {
  const q = { prossima_ora: 7 * ORA, ogni_s: GIORNO, durata_s: ORA };
  assert.match(testoQuando(q, 0), /Ogni 1 g per 1 h, la prossima Giorno 0 · 07:00/);
  assert.match(testoQuando(q, 2 * GIORNO + 8 * ORA), /Giorno 3 · 07:00/);
  assert.match(testoQuando({ ...q, ogni_s: null }, GIORNO), /\(passata\)/);
  assert.equal(testoQuando(null, 0), "Non è in programma");
});

test("D695: l'esito si legge una riga per cosa, con le risorse arrotondate e lo stop", () => {
  const e = {
    id: 1, giri: 1, vissuto_s: 3600, contesto: { id: 1, nome: "Studio" }, usi: [{ abilita_id: 2, nome: "Vis", volte: 3 }],
    risorse: [{ risorsa_id: 3, nome: "MP", spesa: 12.54, prima: 40, dopo: 30.25 }, { risorsa_id: 4, nome: "HP", spesa: 0, prima: 5, dopo: 8 }],
    stop: { risorsa_id: 3, nome: "MP", sotto_pct: 40 }, caduta: null, ...CACCIA,
  };
  const r = righeEsito(e);
  assert.match(r[0], /^Studio: 1 giro intero, .* di passi\.$/);
  assert.deepEqual(r.slice(1), ["«Vis»: 3 volte.", "MP: spesi 12,5, da 40 a 30,3.", "HP: da 5 a 8.", "Si è fermata: MP sotto il 40%."]);
  assert.equal(righeEsito({ ...e, usi: [], risorse: [], stop: null, vissuto_s: 0, giri: 0 })[0], "Studio: 0 giri interi.");
});

test("D699: il manuale finito e con che cosa ha studiato", () => {
  const stop = { nome: "Manuale", risorsa_id: null, sotto_pct: null, oggetto_id: 9, grado: 3 };
  const e = { id: 1, giri: 0, vissuto_s: 0, contesto: { id: 4, nome: "Studio" }, usi: [], risorse: [], stop, caduta: null, ...CACCIA };
  assert.equal(righeEsito(e)[1], "Si è fermata: «Manuale» è finito, insegna fino al grado III.");
  assert.equal(testoFonti([{ nome: "Manuale", grado_max: 3 }, { nome: "Quaderno", grado_max: null }]),
    "con «Manuale», che insegna fino al grado III; con «Quaderno»");
  assert.equal(testoFonti(undefined), "");
});

test("D703: chi cade, e perché", () => {
  const e = { id: 1, giri: 0, vissuto_s: 72, contesto: { id: 4, nome: "Studio" }, usi: [], risorse: [], stop: null, ...CACCIA };
  const caduta = { status_id: 5, status: "Morso", oggetto_id: 9, oggetto: "Manuale", contro: null };
  assert.equal(righeEsito({ ...e, caduta })[1], "Resta a terra mentre studiava «Manuale»: «Morso».");
  assert.equal(righeEsito({ ...e, caduta: { status_id: null, status: null, oggetto_id: null, oggetto: null, contro: null } })[1], "Resta a terra.");
});

test("D706: le prede, il bottino, lo scontro che passa al tavolo", () => {
  const e = { id: 1, giri: 1, vissuto_s: 0, contesto: { id: 4, nome: "Caccia" }, usi: [], risorse: [], stop: null, caduta: null };
  const preda = { specie_id: 3, nome: "Goblin", livello: 5, rarita: null, exp_pct: 0 };
  assert.deepEqual(righeEsito({ ...e, scontro: { id: 9, nome: "Kelvin contro Goblin", finito: false }, bottino: [{ oggetto_id: 2, nome: "Cobalto", quantita: 4 }],
    prede: [{ ...preda, finale: "vinta", quante: 11, exp_pct: 2.449 }, { ...preda, finale: "vinta", quante: 1 }, { ...preda, rarita: "Raro", finale: "al_tavolo", quante: 1 }] }).slice(1),
  ["Goblin di livello 5: 11 vinte, +2,45% EXP.", "Goblin di livello 5: 1 vinta, niente EXP: è troppo debole per lui.",
    "Goblin (Raro) di livello 5: 1 al tavolo.", "Bottino: 4 × Cobalto.", "«Kelvin contro Goblin»: si gioca al tavolo."]);
  const caduta = { status_id: null, status: null, oggetto_id: null, oggetto: null, contro: "Goblin di livello 5" };
  assert.equal(righeEsito({ ...e, ...CACCIA, caduta })[1], "Resta a terra contro Goblin di livello 5.");
});

test("D711: pet e compagni valgono solo a caccia", () => {
  const caccia = { ...studio, passi: [{ abilita_id: null, terreno_id: 8, specie_id: 3, oggetto_id: null, copia_id: null, progetto_id: null, possedimento_id: null, durata_s: null, pet: [5] }], compagni: [6] };
  const b = { ...bozzaRoutine(caccia), petGiu: "2" };
  assert.equal((corpoRoutine(b) as CorpoRoutine).pet_giu, 2);
  assert.match(corpoRoutine({ ...b, petGiu: "zero" }) as string, /da 1 a 20/);
  assert.match(corpoRoutine({ ...b, petPct: "100" }) as string, /da 1 a 99/);
  const senzaPet = corpoRoutine({ ...b, passi: [{ ...b.passi[0], pet: [] }] }) as CorpoRoutine;
  assert.deepEqual([senzaPet.pet_giu, senzaPet.compagni], [null, [6]]);
  assert.deepEqual((corpoRoutine({ ...b, passi: bozzaRoutine(studio).passi }) as CorpoRoutine).compagni, []);
  assert.equal(rende(cambiati(studio, { ...studio, compagni: [6] })), true);
  assert.deepEqual([sale([1, 2, 3], 2), sale([1, 2], 0)], [[1, 3, 2], [1, 2]]);
  assert.equal(testoCompagni([{ nome: "Bruna", risposta: "accettato" }, { nome: "Eric", risposta: "invitato" }]), "A caccia con Bruna, Eric (deve ancora rispondere).");
});

test("un passo che raccoglie vuole la ricetta, il luogo e quanto dura (D716)", () => {
  const b = (p: object) => corpoRoutine({ ...bozzaRoutine(studio), passi: [passoNuovo(p)] });
  assert.match(b({ progetto_id: 0, durata_s: ORA }) as string, /che cosa raccoglie/);
  assert.match(b({ progetto_id: 4, durata_s: ORA }) as string, /dove raccoglie/);
  assert.match(b({ progetto_id: 4, possedimento_id: 2 }) as string, /quanto dura/);
  const c = b({ progetto_id: 4, possedimento_id: 2, durata_s: ORA });
  assert.ok(typeof c === "object" && c.passi[0].progetto_id === 4 && c.passi[0].possedimento_id === 2);
});
