// Le missioni del giocatore (passo 3: D250, D254, D263, D267, D274, D275): come si divide ciò che il PG conosce, le
// offerte, la proposta, la scadenza più vicina, «Annota nel diario» da una missione.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { EntitaM, Finale, Missione, OffertaMissione, Partecipazione } from "../src/api/missioni.ts";
import {
  committenti, erroreProposta, offerteDi, prossimaScadenza, ruoloDi, testoOfferta, vistaPg,
} from "../src/lib/missioni.ts";
import { missioneDaQuery } from "../src/lib/diario.ts";

const KELVIN = 1, ERIC = 2;
const pg = (id: number, nome = `PG ${id}`): EntitaM => ({ tipo: "pg", id, nome, presente: true });
const gruppo = (id: number, nome = `Gruppo ${id}`): EntitaM => ({ tipo: "gruppo", id, nome, presente: true });
const nessuno: EntitaM & { vivo: boolean } = { tipo: "nessuno", id: null, nome: "", presente: true, vivo: true };

function finale(p: Partial<Finale> = {}): Finale {
  return { id: 1, titolo: "Fine", descrizione: null, ordine: 0, fallimento: false, committente: nessuno, segreto: false, rivelato: false,
    scadenza_s: null, scade_a: null, secondi_rimasti: null, calendario: null, stato: "aperto", scadenza_vista: false, condizioni: [],
    pronto: false, ricompense: [], apre_missione: null, ...p };
}
function part(id: number, p: Partial<Partecipazione> = {}): Partecipazione {
  return { id, missione_id: 1, missione_titolo: "M", titolare: pg(KELVIN), stato: "aperta", aperta_at: "", chiusa_at: null,
    aperta_ora: 0, chiusa_ora: null, secondi_trascorsi: 0, incassano: null, capogruppo: null, successiva: null, obiettivi: [],
    finali: [], finale_raggiunto: null, membri_apertura: [], membri_chiusura: [], ricompense: [], ...p };
}
function missione(id: number, partecipazioni: Partecipazione[]): Missione {
  return { id, titolo: `M${id}`, rarita: "raro", rarita_nome: "Raro", livello_consigliato: null, descrizione: null,
    origine: { tipo: "mondo", id: null, nome: "il Mondo", presente: true }, max_chiusure: null, max_per_titolare: null,
    pubblica: false, creata_at: "", chiusure: 0, allegati: [], obiettivi: [], finali: [], partecipazioni };
}

test("D274: il PG tiene la partecipazione o la giudica da committente", () => {
  assert.equal(ruoloDi(part(1), KELVIN), "titolare");
  assert.equal(ruoloDi(part(1, { titolare: gruppo(4) }), KELVIN), "titolare");  // il server la manda: è nel gruppo
  const giudicata = part(2, { titolare: pg(ERIC), finali: [finale({ committente: { ...pg(KELVIN), vivo: true } })] });
  assert.equal(ruoloDi(giudicata, KELVIN), "committente");
  // committente di un finale della sua stessa partecipazione: la fa lui
  assert.equal(ruoloDi(part(3, { finali: [finale({ committente: { ...pg(KELVIN), vivo: true } })] }), KELVIN), "titolare");
});

test("D250, D263: le missioni del PG divise in corso, da committente, conosciute e storia (dalla più recente)", () => {
  const giudicata = part(5, { titolare: pg(ERIC), finali: [finale({ committente: { ...pg(KELVIN), vivo: true } })] });
  const v = vistaPg({
    missioni: [missione(1, [part(1), part(2, { stato: "chiusa", chiusa_ora: 100 })]), missione(2, [giudicata]), missione(3, [])],
    storico: [part(9, { missione_id: null, missione_titolo: "Eliminata", stato: "chiusa", chiusa_ora: 300 })],
  }, KELVIN);
  assert.deepEqual(v.inCorso.map((r) => r.p.id), [1]);
  assert.deepEqual(v.giudica.map((r) => r.p.id), [5]);
  assert.deepEqual(v.conosciute.map((m) => m.id), [3]);
  assert.deepEqual(v.storia.map((r) => [r.p.id, r.m?.id ?? null]), [[9, null], [2, 1]]);
  assert.deepEqual(vistaPg({ missioni: [] }, KELVIN), { inCorso: [], giudica: [], conosciute: [], storia: [] });
});

test("i committenti dei finali che vede, senza doppioni né «nessuno»", () => {
  const marta = { tipo: "npc" as const, id: 1, nome: "Marta", presente: true, vivo: true };
  assert.equal(committenti([finale({ committente: marta }), finale({ committente: marta }), finale(),
    finale({ committente: { tipo: "mondo", id: null, nome: "il Mondo", presente: true, vivo: true } })]), "Marta, il Mondo");
  assert.equal(committenti([finale()]), "");
});

test("D267, D274: le offerte da decidere e quelle da ritirare; si dicono in una riga", () => {
  const o = (id: number, da: EntitaM, a: EntitaM, stato: OffertaMissione["stato"] = "aperta", con_progresso = false): OffertaMissione => ({
    id, stato, creata_at: "", decisa_at: null, partecipazione_id: 1, nata_id: null, con_progresso,
    missione: { id: 1, titolo: "Qadesh", rarita: "raro", rarita_nome: "Raro", descrizione: null }, da, a });
  const offerte = [o(1, pg(ERIC, "Eric"), pg(KELVIN, "Kelvin")), o(2, pg(KELVIN, "Kelvin"), pg(ERIC, "Eric"), "aperta", true),
    o(3, pg(ERIC, "Eric"), gruppo(4, "I Lupi")), o(4, pg(ERIC, "Eric"), pg(KELVIN, "Kelvin"), "rifiutata")];
  const d = offerteDi(offerte, KELVIN);
  assert.deepEqual(d.arrivo.map((x) => x.id), [1, 3]);
  assert.deepEqual(d.fatte.map((x) => x.id), [2]);
  assert.equal(testoOfferta(offerte[0], true), "Eric offre «Qadesh» da capo");
  assert.equal(testoOfferta(offerte[2], true), "Eric offre «Qadesh» al gruppo I Lupi da capo");
  assert.equal(testoOfferta(offerte[1], false), "«Qadesh» offerta a Eric con il suo progresso");
  assert.equal(testoOfferta({ ...offerte[2], missione: null }, false), "una missione che non c'è più offerta al gruppo I Lupi da capo");
});

test("D254, D275: la proposta chiede il PG, il titolo e la rarità; il livello è facoltativo", () => {
  const ok = { pg: "1", titolo: "Il gatto", rarita: "comune", livello: "" };
  assert.equal(erroreProposta(ok), "");
  assert.match(erroreProposta({ ...ok, pg: "" }), /personaggi/);
  assert.match(erroreProposta({ ...ok, titolo: "  " }), /titolo/);
  assert.match(erroreProposta({ ...ok, rarita: "" }), /rarità/);
  assert.match(erroreProposta({ ...ok, livello: "1.5" }), /livello/);
  assert.equal(erroreProposta({ ...ok, livello: "12" }), "");
});

test("D248, D261: la scadenza più vicina fra i finali aperti", () => {
  assert.equal(prossimaScadenza([finale({ secondi_rimasti: 500 }), finale({ secondi_rimasti: 90 }),
    finale({ stato: "scaduto", secondi_rimasti: 0 }), finale()]), 90);
  assert.equal(prossimaScadenza([finale(), finale({ stato: "raggiunto", secondi_rimasti: 10 })]), null);
});

test("D255: «Annota nel diario» da una missione, solo un id intero positivo", () => {
  assert.deepEqual(missioneDaQuery(new URLSearchParams("char=1&missione=7&titolo=%20Il%20%20Wyrm")), { ref: "7", titolo: "Il Wyrm" });
  assert.deepEqual(missioneDaQuery(new URLSearchParams("missione=12")), { ref: "12", titolo: "Missione 12" });
  assert.equal(missioneDaQuery(new URLSearchParams("missione=0")), null);
  assert.equal(missioneDaQuery(new URLSearchParams("missione=Il%20Wyrm")), null);
  assert.equal(missioneDaQuery(new URLSearchParams("char=1")), null);
});
