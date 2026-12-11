import { test } from "node:test";
import assert from "node:assert/strict";
import { filtraOpzioni, nomeDaCreare, opzioneEsatta, passo, type Opzione } from "../src/lib/scelta.ts";
import { leggiRighe } from "../src/lib/righe.ts";
import { chiaveBozza, leggiBozza, puoiLasciare, scriviBozza, segnaModifiche, togliBozza, uguali, VITA_MS, type Deposito } from "../src/lib/bozze.ts";

const O: Opzione[] = [
  { value: "a:1", nome: "Colpo rapido", gruppo: "Abilità" },
  { value: "a:2", nome: "Scatto", gruppo: "Abilità", alias: ["Rapidità"] },
  { value: "s:3", nome: "Rapido", gruppo: "Status" },
  { value: "o:4", nome: "Spada", gruppo: "Oggetti" },
];

test("senza testo la scelta mostra tutto, nell'ordine dato", () => {
  assert.deepEqual(filtraOpzioni(O, "").map((o) => o.value), ["a:1", "a:2", "s:3", "o:4"]);
  assert.equal(filtraOpzioni(O, "", 2).length, 2);
});

test("con il testo: per gruppo, poi il nome uguale, poi chi comincia così, poi il resto; guarda gli altri nomi", () => {
  assert.deepEqual(filtraOpzioni(O, "rapid").map((o) => o.value), ["a:2", "a:1", "s:3"]);
  assert.deepEqual(filtraOpzioni(O, "RÀPIDO").map((o) => o.value), ["a:1", "s:3"]);
  assert.deepEqual(filtraOpzioni(O, "zzz"), []);
});

test("«+ Crea» si propone solo per un nome nuovo, nel gruppo indicato", () => {
  assert.equal(nomeDaCreare(O, "  Spada  "), null);
  assert.equal(nomeDaCreare(O, "spàda"), null);
  assert.equal(nomeDaCreare(O, "rapidità"), null, "un altro nome conta come nome");
  assert.equal(nomeDaCreare(O, "Ascia  bipenne"), "Ascia bipenne");
  assert.equal(nomeDaCreare(O, "Rapido", "Oggetti"), "Rapido", "lo status «Rapido» non impedisce un oggetto con lo stesso nome");
  assert.equal(nomeDaCreare(O, ""), null);
  assert.equal(nomeDaCreare(O, "x".repeat(121)), null);
  assert.equal(opzioneEsatta(O, "scatto")?.value, "a:2");
});

test("le frecce girano fra le righe", () => {
  assert.equal(passo(-1, 3, 1), 0);
  assert.equal(passo(-1, 3, -1), 2);
  assert.equal(passo(2, 3, 1), 0);
  assert.equal(passo(0, 3, -1), 2);
  assert.equal(passo(0, 0, 1), -1);
});

test("uno per riga: righe vuote e puntini via, ×N è il numero, i doppioni una volta", () => {
  const { righe, errori } = leggiRighe("- Trova la mappa\n\n  2) Raccogli indizi ×3\n• Parla con il fabbro x 2\ntrova LA mappa\nScorta la carovana\r\n");
  assert.deepEqual(errori, []);
  assert.deepEqual(righe, [
    { testo: "Trova la mappa", quanti: null },
    { testo: "Raccogli indizi", quanti: 3 },
    { testo: "Parla con il fabbro", quanti: 2 },
    { testo: "Scorta la carovana", quanti: null },
  ]);
});

test("uno per riga: numeri sbagliati e righe troppo lunghe sono errori con il numero di riga", () => {
  const { righe, errori } = leggiRighe("Ok\nZero ×0\n" + "y".repeat(11), 10);
  assert.deepEqual(righe.map((r) => r.testo), ["Ok"]);
  assert.equal(errori.length, 2);
  assert.match(errori[0], /^Riga 2:/);
  assert.match(errori[1], /^Riga 3:/);
  assert.deepEqual(leggiRighe("Raccogli 3 indizi").righe, [{ testo: "Raccogli 3 indizi", quanti: null }]);
  // finali e seggi: nessun numero in fondo alla riga
  assert.deepEqual(leggiRighe("La torre x 3", 300, false).righe, [{ testo: "La torre x 3", quanti: null }]);
});

function memoria(): Deposito & { m: Map<string, string> } {
  const m = new Map<string, string>();
  return { m, getItem: (k) => m.get(k) ?? null, setItem: (k, v) => { m.set(k, v); }, removeItem: (k) => { m.delete(k); } };
}

test("una bozza si scrive, si rilegge e si toglie; scaduta o rotta non si propone", () => {
  const d = memoria();
  const k = chiaveBozza("titoli", 7);
  assert.equal(k, "statisfy:bozza:titoli:7");
  assert.equal(scriviBozza(d, k, { nome: "Eroe" }, new Date("2026-12-01T10:00:00Z")), true);
  assert.deepEqual(leggiBozza(d, k, Date.parse("2026-12-02T10:00:00Z"))?.dati, { nome: "Eroe" });
  assert.equal(leggiBozza(d, k, Date.parse("2026-12-01T10:00:00Z") + VITA_MS + 1), null);
  assert.equal(d.m.has(k), false, "la bozza scaduta si toglie");
  d.setItem(k, "{rotta");
  assert.equal(leggiBozza(d, k), null);
  togliBozza(d, k);
  assert.equal(leggiBozza(d, k), null);
});

test("senza localStorage, o se rifiuta, l'editor va avanti senza bozza", () => {
  const rotto: Deposito = { getItem: () => { throw new Error("no"); }, setItem: () => { throw new Error("pieno"); }, removeItem: () => { throw new Error("no"); } };
  assert.equal(scriviBozza(rotto, "k", 1), false);
  assert.equal(leggiBozza(rotto, "k"), null);
  togliBozza(rotto, "k");
  assert.equal(scriviBozza(null, "k", 1), false);
  assert.equal(leggiBozza(null, "k"), null);
  assert.equal(uguali({ a: [1, 2] }, { a: [1, 2] }), true);
  assert.equal(uguali({ a: 1 }, { a: 2 }), false);
});

test("cambiare voce con modifiche non salvate chiede conferma", async () => {
  assert.equal(await puoiLasciare(() => false), true, "nessuna modifica: si va");
  segnaModifiche("titoli:7", true);
  assert.equal(await puoiLasciare(() => false), false);
  assert.equal(await puoiLasciare(() => true), true);
  assert.equal(await puoiLasciare(() => false), true, "dopo la conferma non si chiede di nuovo");
  segnaModifiche("a", true);
  segnaModifiche("a", false);
  assert.equal(await puoiLasciare(() => false), true);
});
