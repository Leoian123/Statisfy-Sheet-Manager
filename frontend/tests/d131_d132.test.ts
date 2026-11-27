// D131: «alla scadenza applica» è un'applicazione di status completa. D132: un effetto aggiunto non porta le
// concessioni. Le funzioni pure dell'interfaccia; le regole vere le controlla il server (backend/tests/test_d131_d132.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { applicazioneDa, bozzaApplicazione, testoApplicazione, type BozzaApplicazione } from "../src/lib/catalogo.ts";
import { AVVISO_AGGIUNTA, avvisiAggiunte } from "../src/lib/datiComportamento.ts";

const bozza = (p: Partial<BozzaApplicazione>): BozzaApplicazione =>
  ({ status_id: 4, tipo: "tempo", durata: "1", unita: "ore", stack: "", valore: "", probabilita: "", ...p });

test("D131: Veleno → Debolezza al 20% per un'ora: la forma completa, i campi vuoti come in ogni applicazione", () => {
  assert.deepEqual(applicazioneDa(bozza({ valore: "20" })).valore,
    { status_id: 4, durata_s: 3600, perenne: false, finche_origine: false, stack: 1, valore: 20, probabilita: 100 });
  assert.deepEqual(applicazioneDa(bozza({ tipo: "perenne", durata: "", stack: "3", probabilita: "50" })).valore,
    { status_id: 4, durata_s: null, perenne: true, finche_origine: false, stack: 3, valore: 0, probabilita: 50 });
  assert.deepEqual(applicazioneDa(bozza({ tipo: "origine" })).valore?.finche_origine, true);
  assert.deepEqual(applicazioneDa(bozza({ tipo: "suggerita" })).valore?.durata_s, null);           // la suggerita
  assert.match(applicazioneDa(bozza({ stack: "0" })).errore ?? "", /stack/);
  assert.match(applicazioneDa(bozza({ stack: "1,5" })).errore ?? "", /stack/);
  assert.match(applicazioneDa(bozza({ probabilita: "0" })).errore ?? "", /probabilità/);
  assert.match(applicazioneDa(bozza({ probabilita: "120" })).errore ?? "", /probabilità/);
  assert.match(applicazioneDa(bozza({ valore: "tanto" })).errore ?? "", /intensità/);
});

test("D131: la bozza torna da ciò che il server manda, e la si legge a parole", () => {
  for (const tipo of ["tempo", "perenne", "origine", "suggerita"] as const) {
    const a = applicazioneDa(bozza({ tipo, valore: "20", stack: "2", probabilita: "75" })).valore!;
    assert.deepEqual(applicazioneDa(bozzaApplicazione(a)).valore, a);
  }
  assert.deepEqual(bozzaApplicazione(null).status_id, null);
  const deb = { ...applicazioneDa(bozza({ valore: "20" })).valore!, nome: "Debolezza" };
  assert.equal(testoApplicazione(deb), "Debolezza per 1 ora, intensità 20");
  assert.equal(testoApplicazione({ ...deb, durata_s: 86400, valore: 0, nome: "Sfortuna" }), "Sfortuna per 1 giorno");
  assert.equal(testoApplicazione({ ...deb, durata_s: null, finche_origine: true, stack: 2, probabilita: 50 }),
    "Debolezza ×2 finché l'origine lo mantiene, intensità 20, 50% di probabilità");
  assert.equal(testoApplicazione({ ...deb, durata_s: null, perenne: true, valore: 0 }), "Debolezza perenne");
});

test("D132: aggiungere come effetto uno status che concede qualcosa dà un avviso, una volta per status", () => {
  const cat = { status: [{ id: 1, nome: "Scudo", archiviata: false }, { id: 2, nome: "Benedizione", archiviata: false, concede: true }] };
  assert.deepEqual(avvisiAggiunte(cat, [{ status_id: 1, aggiunge_status_id: 2, valore: null }, { status_id: 3, aggiunge_status_id: 2, valore: 5 }]),
    [`«Benedizione»: ${AVVISO_AGGIUNTA}.`]);
  assert.deepEqual(avvisiAggiunte(cat, [{ status_id: 2, aggiunge_status_id: 1, valore: null }]), []);
  assert.deepEqual(avvisiAggiunte(cat, [{ status_id: 1, aggiunge_status_id: null, valore: null }]), []);
  assert.equal(AVVISO_AGGIUNTA, "le abilità concesse da questo status non verranno trasmesse");
  assert.deepEqual(avvisiAggiunte({ ...cat, avviso_aggiunta: "dal server" }, [{ status_id: 1, aggiunge_status_id: 2, valore: null }]),
    ["«Benedizione»: dal server."]);
});
