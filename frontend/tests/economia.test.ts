// La sezione Economia (D605, D609, D615, D616, D619–D623): la logica pura di `lib/economia.ts`.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { MovimentoRegistro, Ricchezza, ScambioContrario } from "../src/api/economia.ts";
import type { AnteprimaScambio, RigaPrezzo } from "../src/api/offerte.ts";
import {
  aggiungiRiga, avvisoResto, corpoScambio, daContrario, decidePer, esitoAnteprima, gruppiRighe, importo, parteDaChiave, quantitaValida,
  numeroScritto, ritoccoValido, scelteLato, statoScambio, testoNumero, testoMovimento, testoPressione, testoRicchezza, testoSegue, testoSpostamento, testoValore,
  valoreDiMercato,
} from "../src/lib/economia.ts";

const KELVIN = { tipo: "pg" as const, id: 1, nome: "Kelvin" };
const FABBRO = { tipo: "npc" as const, id: 7, nome: "Fabbro" };

test("D619: il corpo di uno scambio è un'offerta al prezzo, e le monete non le scrive nessuno", () => {
  const c = corpoScambio(KELVIN, FABBRO, [], [{ oggetto_id: 10, nome: "Spada", quantita: 2, max: 3 }]);
  assert.deepEqual(c, { da: { tipo: "pg", id: 1 }, a: { tipo: "npc", id: 7 }, al_prezzo: true,
    voci: [{ lato: "chiedi", oggetto_id: 10, quantita: 2, dal_catalogo: false }] });
  // il luogo e il ritocco del Master, il prezzo visto e la conferma del resto ci sono solo se scritti
  const m = corpoScambio(KELVIN, FABBRO, [{ oggetto_id: 3, nome: "Corona", quantita: 53 }], [{ oggetto_id: 10, nome: "Spada", quantita: 1, dal_catalogo: true }],
    { luogo_id: 4, ritocco: { valore: "15", motivo: " fiera " }, prezzo_visto: 52.25, resto_mancante_accettato: true });
  assert.deepEqual(m.voci.map((v) => [v.lato, v.oggetto_id, v.quantita, v.dal_catalogo]), [["dai", 3, 53, false], ["chiedi", 10, 1, true]]);
  assert.deepEqual([m.luogo_id, m.ritocco, m.prezzo_visto, m.resto_mancante_accettato], [4, { tipo: "aumenta", valore: 15, motivo: "fiera" }, 52.25, true]);
});

test("D605: un ritocco vale solo con una percentuale diversa da zero e il suo motivo", () => {
  assert.equal(ritoccoValido({ valore: "15", motivo: "" }), null);
  assert.equal(ritoccoValido({ valore: "0", motivo: "fiera" }), null);
  assert.equal(ritoccoValido({ valore: "abc", motivo: "fiera" }), null);
  assert.deepEqual(ritoccoValido({ valore: "-7,5", motivo: "carestia" }), { tipo: "aumenta", valore: -7.5, motivo: "carestia" });
  assert.equal(ritoccoValido(undefined), null);
});

test("D622, D500: le scelte di un lato sono ciò che la parte ha; il catalogo solo dove lo scrive il Master", () => {
  const merce = [{ oggetto_id: 10, nome: "Spada", quantita: 2, moneta: false }, { oggetto_id: 3, nome: "Corona", quantita: 200, moneta: true }];
  const catalogo = [{ id: 10, nome: "Spada" }, { id: 11, nome: "Scudo" }];
  assert.deepEqual(scelteLato(merce, catalogo, false, []).map((s) => [s.id, s.max]), [[10, 2], [3, 200]]);
  const conCatalogo = scelteLato(merce, catalogo, true, [{ oggetto_id: 3, nome: "Corona", quantita: 1 }]);
  assert.deepEqual(conCatalogo.map((s) => [s.id, !!s.dal_catalogo]), [[10, false], [11, true]]);  // la corona è già presa
  const righe = aggiungiRiga([], conCatalogo[1]);
  assert.deepEqual(righe, [{ oggetto_id: 11, nome: "Scudo", quantita: 1, max: undefined, dal_catalogo: true }]);
  assert.equal(aggiungiRiga(righe, conCatalogo[1]), righe);
  assert.deepEqual([quantitaValida("5", 2), quantitaValida("0", 2), quantitaValida("x"), quantitaValida("3.9")], [2, 1, 1, 3]);
});

test("D616, D620: decide il Master per tutti, il giocatore per i suoi PG", () => {
  const pg = [{ id: 1, owner_id: 2 }, { id: 2, owner_id: 3 }];
  assert.equal(decidePer({ id: 9, role: "master" }, FABBRO, pg), true);
  assert.equal(decidePer({ id: 2, role: "player" }, KELVIN, pg), true);
  assert.equal(decidePer({ id: 2, role: "player" }, { tipo: "pg", id: 2 }, pg), false);
  assert.equal(decidePer({ id: 2, role: "player" }, FABBRO, pg), false);
  assert.equal(decidePer(null, KELVIN, pg), false);
  assert.deepEqual(parteDaChiave("npc:7"), { tipo: "npc", id: 7 });
  assert.equal(parteDaChiave("creatura:7"), null);
});

const riga = (passo: RigaPrezzo["passo"], passo_nome: string, testo: string, totale: number | null = null): RigaPrezzo =>
  ({ passo, passo_nome, oggetto_id: null, testo, effetto: "", totale });

test("D605: le righe del prezzo si leggono per passo, con il nome che manda il server", () => {
  const g = gruppiRighe([riga("valore", "Valore di mercato", "Base", 50), riga("valore", "Valore di mercato", "Prezzi", 47.5),
    riga("scarto", "Scarto", "Margine"), riga("pagamento", "Pagamento", "Conguaglio", 52.25)]);
  assert.deepEqual(g.map((x) => [x.nome, x.righe.length]), [["Valore di mercato", 2], ["Scarto", 1], ["Pagamento", 1]]);
  assert.deepEqual(gruppiRighe([]), []);
});

function anteprima(p: Partial<AnteprimaScambio>): AnteprimaScambio {
  return { agisce: KELVIN, controparte: FABBRO, luogo: null, luogo_scritto: false,
    scarto: { valore: 10, margine: 20, margine_di_base: true, bravura: 10, minimo: 5, al_minimo: false }, voci: [], righe: [], prezzo: null,
    paga: null, incassa: null, pagamento: null, impedisce: [], senza_prezzo: false, prezzo_visto: null, cambiato: false, si_puo: true, ...p };
}

test("D615, D616: l'esito dell'anteprima e il resto che manca, con chi lo conferma", () => {
  assert.equal(esitoAnteprima(anteprima({})), "");
  assert.equal(esitoAnteprima(anteprima({ prezzo: 0 })), "Alla pari: nessuno paga.");
  const pagamento = { dovuto: 52.25, unita: 0.05, monete: [{ oggetto_id: 3, nome: "Corona", quantita: 53 }], proposta: true,
    resto: [{ oggetto_id: 4, nome: "Scellino", quantita: 10 }], resto_dovuto: 0.75, resto_mancante: 0.25, serve_conferma: true };
  const an = anteprima({ prezzo: 52.2501, paga: KELVIN, incassa: FABBRO, pagamento });
  assert.equal(esitoAnteprima(an), "Kelvin paga 52,25 a Fabbro");
  assert.deepEqual(avvisoResto(an, true), { testo: "Fabbro non ha le monete per tutto il resto: 0,25 resterebbero a Fabbro.", puoConfermare: true });
  const altrui = avvisoResto(an, false);
  assert.equal(altrui?.puoConfermare, false);
  assert.match(altrui?.testo ?? "", /Lo conferma chi decide per Kelvin\.$/);
  assert.equal(avvisoResto(anteprima({ prezzo: 52, paga: KELVIN, incassa: FABBRO, pagamento: { ...pagamento, resto_mancante: 0, serve_conferma: false } }), true), null);
});

test("D6: un importo vuoto non è zero", () => {
  assert.deepEqual([importo(null), importo(0), importo(45), importo(52.25), importo(493.7)], ["—", "0", "45", "52,25", "493,70"]);
  assert.equal(testoValore(null, 2), "senza valore");
  assert.equal(testoValore(50, 0), "vale 50");
  assert.equal(testoValore(50, 1), "vale 50 (1 copia non ha un valore)");
});

test("D609, D623: il registro dice chi ha dato a chi, e che cos'è una riga rispetto all'annullamento", () => {
  const m = { id: 1, oggetto_id: 10, nome: "Spada", quantita: 3, da: null, a: KELVIN, valore: 50, causa: "master", causa_nome: "Il Master, a mano",
    scambio_id: null, ora_gioco: null, at: "2026-12-22T10:00:00+00:00" } as MovimentoRegistro;
  assert.equal(testoMovimento(m), "3 × Spada: il mondo → Kelvin");
  assert.equal(testoMovimento({ ...m, da: FABBRO, a: null }), "3 × Spada: Fabbro → il mondo");
  assert.equal(statoScambio({ annulla_scambio_id: null, annullato_da: null }), null);
  assert.equal(statoScambio({ annulla_scambio_id: null, annullato_da: 9 }), "annullato");
  assert.equal(statoScambio({ annulla_scambio_id: 4, annullato_da: null }), "annullamento");
});

test("D609: lo scambio contrario entra nel compositore con le parti e i lati di oggi", () => {
  const c: ScambioContrario = { da: KELVIN, a: FABBRO, luogo_id: 4, voci: [{ lato: "dai", oggetto_id: 10, nome: "Spada", quantita: 1 }] };
  assert.deepEqual(daContrario(c), { da: "pg:1", a: "npc:7", luogo_id: 4, dai: [{ oggetto_id: 10, nome: "Spada", quantita: 1 }], ricevi: [] });
});

test("D610: la ricchezza dice quante copie non hanno un valore", () => {
  const r: Ricchezza = { totale: 245.5, valute: 200, senza_valore: 3, valute_senza_valore: 0, moneta: { id: 3, nome: "Corona" } };
  assert.deepEqual(testoRicchezza(r), { testo: "Ricchezza: 245,50 in Corona", dettaglio: "in monete 200 · 3 copie non hanno un valore e non contano" });
  assert.deepEqual(testoRicchezza({ ...r, totale: null, valute: null, senza_valore: 1 }), { testo: "Ricchezza: non definita", dettaglio: "1 copia non ha un valore e non conta" });
  assert.deepEqual(testoRicchezza({ ...r, totale: 0, valute: 0, senza_valore: 0 }), { testo: "Ricchezza: 0 in Corona", dettaglio: "in monete 0" });
});

test("D607: lo spostamento del prezzo e la pressione si leggono col loro verso", () => {
  assert.equal(testoSpostamento(12.5), "+12,5%");
  assert.equal(testoSpostamento(-3), "−3%");
  assert.equal(testoSpostamento(0.001), "0%");
  assert.equal(testoPressione(7), "7 in acquisti");
  assert.equal(testoPressione(-2.5), "2,5 in vendite");
  assert.equal(testoPressione(0), "in pari");
  assert.equal(testoNumero(0.125), "0,125");
  assert.equal(testoNumero(28), "28");
});

test("D608: il luogo che segue un mercato più grande dice chi, quanto dista e di quanto può scostarsi", () => {
  const s = { luogo: { nome: "Lumengarde" }, ore: 16, ritorno: 16, sopra: 4, sotto: 4 };
  assert.equal(testoSegue(s), "segue Lumengarde (16 ore): ±4%");
  assert.equal(testoSegue({ ...s, ritorno: 20, sotto: 5 }), "segue Lumengarde (16 ore, 20 al ritorno): fra −5% e +4%");
});

test("D607: un peso o un giro vuoto si toglie, e scritto deve essere più di zero", () => {
  assert.deepEqual(valoreDiMercato("  "), { ok: true, valore: null });
  assert.deepEqual(valoreDiMercato("0,4"), { ok: true, valore: 0.4 });
  assert.deepEqual(valoreDiMercato("0"), { ok: false });
  assert.deepEqual(valoreDiMercato("-1"), { ok: false });
  assert.deepEqual(valoreDiMercato("abc"), { ok: false });
  assert.equal(numeroScritto("-12,5"), -12.5);
  assert.equal(numeroScritto(""), null);
});
