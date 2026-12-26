// Oggetti, pacchetto B: funzioni pure dell'inventario (slot occupati, dove indossare, requisiti da leggere) e delle
// bozze delle concessioni e delle statistiche di una fonte con stati (D164, D170).
import { test } from "node:test";
import assert from "node:assert/strict";
import { alternativaLibera, dettaglioIstanza, quotaRequisitiTesto, requisitiMancantiTesto, slotOccupati, tolteIndossando } from "../src/lib/oggetti.ts";
import { bozzaStatDa, bozzaStatVuota, concedibiliDi, gruppoDi, righeStatDa } from "../src/lib/statisticheFonte.ts";
import { bozzaConcDa, bozzaConcVuota, erroreConcessioni, oggettoDi, righeConcDa } from "../src/lib/titoli.ts";
import type { Concedibili, Concessione } from "../src/api/titoli.ts";
import type { IstanzaOggetto, SlotKey } from "../src/api/types.ts";

const ist = (id: number, nome: string, slot: SlotKey[][], indossata: SlotKey[] = [], extra: Partial<IstanzaOggetto> = {}): IstanzaOggetto => ({
  id, oggetto_id: id + 100, nome, descrizione: "", quantita: 1, durabilita: null, durabilita_max: null,
  alternativa: indossata.length ? 1 : null, indossata, impilabile: false, peso: null, valore: null, categorie: [], archiviato: false,
  slot, requisiti_mancanti: [], concede: [], uso: null, ...extra,
});

test("D163: dove indossare: la prima alternativa con gli slot liberi, e ciò che si toglierebbe", () => {
  const spada = ist(1, "Spada", [["manoPrincipale"], ["manoSecondaria"]], ["manoPrincipale"]);
  const daga = ist(2, "Daga", [["manoPrincipale"], ["manoSecondaria"]]);
  const lancia = ist(3, "Lancia", [["manoPrincipale", "manoSecondaria"]]);
  const tutti = [spada, daga, lancia];
  assert.equal(slotOccupati(tutti).get("manoPrincipale")?.nome, "Spada");
  assert.equal(alternativaLibera(daga, tutti), 2);  // la mano secondaria è libera
  assert.equal(alternativaLibera(lancia, tutti), null);  // nessuna libera
  assert.deepEqual(tolteIndossando(lancia, 1, tutti).map((x) => x.nome), ["Spada"]);  // «due mani» è un'alternativa di due slot
  assert.equal(alternativaLibera(ist(4, "Pozione", []), tutti), null);  // non si indossa
});

test("D649: i requisiti non raggiunti si leggono, e il dettaglio dice ciò che l'oggetto dà e il suo uso", () => {
  const x = ist(5, "Spadone", [["manoPrincipale", "manoSecondaria"]], [], {
    requisiti_mancanti: [{ statistica_id: null, codice: "Livello", richiesto: 5, attuale: 3 }, { statistica_id: 1, codice: "STR", richiesto: 15, attuale: 12.5 }],
    concede: ["FED +30 · mentre è indossato · finché ha la fonte"],
    uso: { abilita_id: 9, nome: "Fendente", consuma: false, vale_se: "indossato", usabile: false },
  });
  assert.equal(requisitiMancantiTesto(x), "Livello 3 / 5 · STR 12,5 / 15");
  assert.equal(requisitiMancantiTesto(ist(6, "Anello", [["anello1"]])), "");
  const d = dettaglioIstanza(x);
  assert.match(d, /Non si può equipaggiare: Livello 3/);
  assert.match(d, /Dà: FED \+30/);
  assert.match(d, /Uso: Fendente · da indossato/);
});

test("D649: chi è esente o ha uno sconto lo legge, con il perché", () => {
  const x = ist(7, "Maglio", [["manoPrincipale"]], [], { requisiti_quota: { valore: 0, perche: ["Senza peso = 0"] } });
  assert.equal(quotaRequisitiTesto(x), "Esente dai requisiti: Senza peso = 0");
  assert.match(dettaglioIstanza(x), /Esente dai requisiti/);
  assert.equal(quotaRequisitiTesto({ ...x, requisiti_quota: { valore: 80, perche: ["Presa salda −20"] } }), "Quota dei requisiti 80%: Presa salda −20");
  assert.equal(quotaRequisitiTesto(ist(8, "Anello", [["anello1"]])), "");
});

const CAT: Concedibili = { abilita: [{ id: 7, nome: "Spada", tipo: "skill", x: 5, archiviata: false }], status: [],
  oggetti: [{ id: 50, nome: "Spada di Ferro", archiviata: false }] };

test("D170: un oggetto concesso, con la quantità, mai vincolato", () => {
  const c: Concessione = { id: 3, fonte_id: 1, oggetto_id: 50, oggetto: "Spada di Ferro", oggetto_tipo: "oggetto", oggetto_sottotipo: null,
    archiviato: false, vincolata: false, parametri: { quantita: 2 }, modificatori: [], testo: "" };
  const b = bozzaConcDa(c);
  assert.deepEqual([b.oggetto, b.quantita], ["o:50", "2"]);
  assert.deepEqual(oggettoDi(b), { tipo: "oggetto", id: 50 });
  assert.deepEqual(righeConcDa([b]), [{ id: 3, oggetto_id: 50, vincolata: false, parametri: { quantita: 2 } }]);
  assert.deepEqual(righeConcDa([{ ...b, quantita: "" }])[0].parametri, null);  // vuota = 1
  assert.match(erroreConcessioni([{ ...b, vincolata: true }], CAT), /non può essere vincolato/);
  assert.match(erroreConcessioni([{ ...b, quantita: "0" }], CAT), /quantità/);
  assert.equal(gruppoDi(b, CAT), "altro");
  assert.deepEqual(concedibiliDi("altro", CAT).oggetti, CAT.oggetti);
  assert.equal(concedibiliDi("passive", CAT).oggetti, undefined);
});

test("D164: una fonte con stati propone «indossato» e porta «quando vale»; le altre fonti restano come prima", () => {
  const stati = ["indossato", "posseduto"] as const;
  assert.equal(bozzaConcVuota([...stati]).vale_se, "indossato");
  assert.equal("vale_se" in bozzaConcVuota(), false);
  const b = { ...bozzaConcVuota([...stati]), oggetto: "a:7", vale_se: "posseduto" as const };
  assert.deepEqual(righeConcDa([b]), [{ oggetto_id: 7, vincolata: false, parametri: null, vale_se: "posseduto" }]);
  const c: Concessione = { id: 4, fonte_id: 1, oggetto_id: 7, oggetto: "Spada", oggetto_tipo: "abilita", oggetto_sottotipo: "skill",
    archiviato: false, vincolata: true, parametri: null, modificatori: [], testo: "", vale_se: "indossato" };
  assert.equal(bozzaConcDa(c).vale_se, "indossato");
  // le statistiche che dà, allo stesso modo
  assert.equal(bozzaStatVuota([...stati]).vale_se, "indossato");
  const s = bozzaStatDa({ id: 1, statistica_id: 9, nome: "Fede", codice: "FED", valore: 30, vincolata: true, testo: "", vale_se: "posseduto" });
  assert.deepEqual(righeStatDa([s]), [{ statistica_id: 9, valore: 30, vincolata: true, vale_se: "posseduto" }]);
  assert.deepEqual(righeStatDa([bozzaStatVuota()].map((x) => ({ ...x, statistica: "1", valore: "2" }))),
                   [{ statistica_id: 1, valore: 2, vincolata: false }]);
});
