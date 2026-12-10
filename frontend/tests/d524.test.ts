// D524: i vocabolari del motore arrivano dal server (qui dalla copia di tests/vocabolari.json, impostata da
// tests/vocabolari.setup.ts). Le funzioni che li leggono danno ciò che davano le copie di prima.
import { test } from "node:test";
import assert from "node:assert/strict";
import { durataCirca } from "../src/lib/format.ts";
import { durataParti, secondiDi } from "../src/lib/catalogo.ts";
import { nomeTipo } from "../src/lib/importExport.ts";
import { impostaVocabolari, nomeTipoAbilita, romano, secondiUnita, voc } from "../src/lib/vocabolari.ts";

test("D524: i numeri romani dal server, e oltre il X la stessa scrittura", () => {
  assert.equal(romano(0), "—");
  assert.equal(romano(4), "IV");
  assert.equal(romano(10), "X");
  assert.equal(romano(14), "XIV");
});

test("D524: le unità del tempo dal server (un anno = 360 giorni, D315) e il turno dalla regola", () => {
  assert.equal(secondiUnita("anni"), 360 * secondiUnita("giorni"));
  assert.equal(durataCirca(2 * secondiUnita("giorni")), "2 giorni");
  assert.equal(durataCirca(10), `${Math.ceil(10 / voc().turno_secondi)} turni`);
  const v = voc();
  try {
    impostaVocabolari({ ...v, turno_secondi: 10 });  // il Master ha cambiato `turno_secondi`
    assert.equal(secondiDi(3, "turni"), 30);
    assert.deepEqual(durataParti(20), { valore: "2", unita: "turni" });
  } finally {
    impostaVocabolari(v);
  }
});

test("D524: i nomi dei tipi di voce e di abilità sono quelli del server", () => {
  assert.equal(nomeTipo("regno"), "Organizzazione");
  assert.equal(nomeTipo("calendario"), "Calendario");
  assert.equal(nomeTipoAbilita("passiva"), "Passiva");
  assert.equal(nomeTipoAbilita("incantesimo", true), "Incantesimi");
});
