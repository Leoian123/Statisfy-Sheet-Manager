// D509: le missioni dopo il tavolo: l'EXP del finale (il campo e il testo), chi ha dato la missione nella riga (N38),
// la missione offerta da un PNG fra le Offerte e non fra le «Conosciute».
import { test } from "node:test";
import assert from "node:assert/strict";
import type { EntitaM, Finale, Missione, OffertaPng } from "../src/api/missioni.ts";
import { datore, expDa, testoExp, vistaPg } from "../src/lib/missioni.ts";

const KELVIN = 1;
const piero: EntitaM = { tipo: "npc", id: 7, nome: "Piero", presente: true };
const mondo: EntitaM = { tipo: "mondo", id: null, nome: "il Mondo", presente: true };

function missione(id: number, origine: EntitaM = mondo): Missione {
  return { id, titolo: `M${id}`, rarita: "raro", rarita_nome: "Raro", livello_consigliato: null, descrizione: null, origine,
    max_chiusure: null, max_per_titolare: null, pubblica: true, creata_at: "", chiusure: 0, allegati: [], obiettivi: [], finali: [],
    partecipazioni: [] };
}
function offerta(mid: number, stato: OffertaPng["stato"] = "aperta"): OffertaPng {
  return { id: mid * 10, stato, nota: "", creata_at: "", decisa_at: null, ora: null, calendario: null, partecipazione_id: null,
    missione: { id: mid, titolo: `M${mid}`, rarita: "raro", rarita_nome: "Raro", descrizione: null, livello_consigliato: null },
    da: piero, a: { tipo: "pg", id: KELVIN, nome: "Kelvin", presente: true } };
}

test("il campo dell'EXP: vuoto è nessuna, la virgola vale, il resto non è valido", () => {
  assert.equal(expDa(""), null);
  assert.equal(expDa(" 15 "), 15);
  assert.equal(expDa("12,5"), 12.5);
  assert.equal(expDa("0"), 0);
  assert.equal(expDa("-3"), undefined);
  assert.equal(expDa("tanta"), undefined);
});

test("il testo dell'EXP del finale", () => {
  assert.equal(testoExp(15), "+15% EXP a ciascuno");
  assert.equal(testoExp(12.5), "+12,5% EXP a ciascuno");
  assert.equal(testoExp(null), "");
});

test("chi ha dato la missione: il committente, altrimenti l'origine se è una persona", () => {
  const f = (c: EntitaM) => ({ committente: { ...c, vivo: true } }) as Pick<Finale, "committente">;
  assert.equal(datore(missione(1), [f(piero)]), "Piero");
  assert.equal(datore(missione(1, piero), [f({ tipo: "nessuno", id: null, nome: "", presente: true })]), "Piero");
  assert.equal(datore(missione(1), []), "");
});

test("la missione offerta da un PNG non sta fra le Conosciute finché è aperta", () => {
  const ms = [missione(1), missione(2)];
  assert.deepEqual(vistaPg({ missioni: ms, offerte_png: [offerta(1)] }, KELVIN).conosciute.map((m) => m.id), [2]);
  assert.deepEqual(vistaPg({ missioni: ms, offerte_png: [offerta(1, "rifiutata")] }, KELVIN).conosciute.map((m) => m.id), [1, 2]);
  assert.deepEqual(vistaPg({ missioni: ms }, KELVIN).conosciute.map((m) => m.id), [1, 2]);
});
