// Pacchetto B (flussi): ogni voce del catalogo con lo stesso modulo (D6), la variante come fonte (D113), l'incantesimo
// nel canale unico delle richieste (D6, D13), la carica sull'istanza (D166).
import { test } from "node:test";
import assert from "node:assert/strict";
import type { ContenutoVoce } from "../src/api/classi.ts";
import { contenutoVoceFinale, haMadre, nomeTipo, testoRisultatoVoce } from "../src/lib/classi.ts";
import { caricheUso } from "../src/lib/oggetti.ts";
import { contenutoFinale, eRichiestaAbilita, erroreModulo, moduloDa, testoRisultato } from "../src/lib/richiesteAbilita.ts";

test("D6: il modulo di una voce del catalogo segue i pezzi del tipo, mai il suo nome", () => {
  const m = { via: "nuova" as const, voceId: null, nome: " Ammazza  draghi ", descrizione: "", parentId: 4 };
  const titolo: ContenutoVoce = { tipo: "titolo", nome: "X", pg_id: 1 };
  assert.deepEqual(contenutoVoceFinale(titolo, m, { madre: false, livello: false }), { tipo: "titolo", pg_id: 1, nome: "Ammazza draghi", descrizione: "" });
  // uno status ha una madre: la tiene; una statistica porta il suo codice
  assert.equal(contenutoVoceFinale({ tipo: "status", nome: "X" }, m, { madre: true, livello: false }).parent_id, 4);
  assert.equal(contenutoVoceFinale({ tipo: "statistica", nome: "X", codice: "COR", pg_id: 1 }, m, { madre: false, livello: false }).codice, "COR");
  assert.equal(nomeTipo({ tipo: "titolo", nome_tipo: "Titolo" }), "Titolo");
  assert.equal(haMadre({ tipo: "status", pezzi: { si_da: true, madre: true, codice: false, livello: false } }), true);
  assert.equal(haMadre({ tipo: "titolo", pezzi: null }), false);
  assert.equal(testoRisultatoVoce({ tipo: "titolo", nome_tipo: "Titolo", nome: "Ammazzadraghi", creata: true, pg: "Kelvin" }),
               "Nasce nel catalogo la voce «Ammazzadraghi» (titolo): Kelvin la riceve.");
});

test("D113: la variante manda il nome dell'abilità che concede", () => {
  const m = moduloDa("variante", { istanza_id: 7, mech: { effetti: [] }, nome: "Dardo che insegue" }, null);
  assert.equal(m.nome, "Dardo che insegue");
  const fine = contenutoFinale("variante", { istanza_id: 7 }, { ...m, mech: { v: 1, tipo: "passiva", effetti: [{ azione: { op: "narrativo", testo: "x" } }] } as never });
  assert.equal(fine.nome, "Dardo che insegue");
  assert.match(testoRisultato("variante", { abilita_id: 3, definizione_creata: true }), /abilità del catalogo, nata adesso/);
});

test("D6, D13: l'incantesimo è una richiesta sulle abilità, con nome, effetto, meccanica e chi lo impara", () => {
  assert.equal(eRichiestaAbilita("incantesimo"), true);
  const m = moduloDa("incantesimo", { nome: "Dardo", descrizione: "Un proiettile", sfere: [{ sfera_id: 2 }], pg_id: 1 }, null);
  assert.equal(erroreModulo("incantesimo", { ...m, nome: "D" }), "Dai un nome all'incantesimo (almeno 2 caratteri).");
  const fine = contenutoFinale("incantesimo", { nome: "Dardo", sfere: [{ sfera_id: 2 }], pg_id: 1 }, { ...m, nome: " Dardo Minore ", pg_id: null });
  assert.deepEqual([fine.nome, fine.pg_id, fine.sfere], ["Dardo Minore", null, [{ sfera_id: 2 }]]);
  assert.equal(testoRisultato("incantesimo", { definizione_creata: false, istanza_id: 4 }),
               "Vale l'incantesimo che il catalogo aveva già e il personaggio lo conosce dal grado I.");
});

test("D166: cariche e ricarica dal modulo dell'uso", () => {
  assert.deepEqual(caricheUso("", ""), { cariche: null, ricarica_s: null });
  assert.deepEqual(caricheUso("5", ""), { cariche: 5, ricarica_s: null });
  assert.deepEqual(caricheUso("5", "1,5"), { cariche: 5, ricarica_s: 5400 });
  assert.match(caricheUso("", "2") as string, /solo con le cariche/);
  assert.match(caricheUso("0", "") as string, /intero da 1/);
});
