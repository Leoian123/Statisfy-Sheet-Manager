// Oggetti, le risposte alle domande (D172, D174): funzioni pure dell'editor di ciò che un oggetto fa.
import { test } from "node:test";
import assert from "node:assert/strict";
import { comportamentiDi, dettaglioIstanza, gradoUso, GRADO_USO_MAX } from "../src/lib/oggetti.ts";
import { bozzaConcVuota, vincolataDopoScelta } from "../src/lib/titoli.ts";
import type { DefinizioneOggetto, IstanzaOggetto } from "../src/api/types.ts";

test("D172: per un oggetto una concessione nuova parte vincolata; un oggetto concesso mai; le altre fonti come prima", () => {
  assert.equal(bozzaConcVuota(["indossato", "posseduto"], true).vincolata, true);
  assert.equal(bozzaConcVuota().vincolata, false);  // D80: le altre fonti
  const nuova = bozzaConcVuota(["indossato"], true);
  assert.equal(vincolataDopoScelta(nuova, "a:5", true), true);
  assert.equal(vincolataDopoScelta(nuova, "o:7", true), false);  // D170: un oggetto concesso non è mai vincolato
  const oggetto = { ...nuova, oggetto: "o:7", vincolata: false };
  assert.equal(vincolataDopoScelta(oggetto, "s:3", true), true);  // tornando a uno status, la proposta
  const scelta = { ...nuova, oggetto: "a:5", vincolata: false };
  assert.equal(vincolataDopoScelta(scelta, "a:6", true), false);  // il Master ha scelto «non vincolata»: resta
});

test("D174: il grado dell'uso si scrive vuoto (1) o da 1 al massimo, e il dettaglio della copia lo dice", () => {
  assert.equal(gradoUso(""), null);
  assert.equal(gradoUso(" 4 "), 4);
  assert.equal(gradoUso("0"), undefined);
  assert.equal(gradoUso(String(GRADO_USO_MAX + 1)), undefined);
  assert.equal(gradoUso("2,5"), undefined);
  const x: IstanzaOggetto = {
    id: 1, oggetto_id: 9, nome: "Pergamena", descrizione: "", quantita: 2, durabilita: null, durabilita_max: null,
    alternativa: null, indossata: [], impilabile: true, peso: null, valore: null, categorie: [], archiviato: false,
    slot: [], requisiti_mancanti: [], concede: [],
    uso: { abilita_id: 3, nome: "Fiamma", consuma: true, vale_se: "posseduto", grado: 4, usabile: true },
  };
  assert.match(dettaglioIstanza(x), /Uso: Fiamma · grado 4 · consuma 1/);
  assert.match(dettaglioIstanza({ ...x, uso: { ...x.uso!, valore: 175 } }), /Uso: Fiamma · grado 4 · fa 175 · consuma 1/); // D694
  const copia = comportamentiDi({ uso: { ...x.uso!, valore: 175, costo: true } } as unknown as DefinizioneOggetto).uso;
  assert.ok(copia?.valore === 175 && copia.costo === true); // «Duplica» tiene il numero dell'uso
});
