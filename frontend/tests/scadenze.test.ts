// La vista Scadenze (D612, D624–D627): la logica pura di `lib/scadenze.ts`.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { Scadenza, ScadenzaRegistrata } from "../src/api/economia.ts";
import {
  MODULO_VUOTO, chiaveParteScadenza, contoScadenza, corpoScadenza, esitoRegistrazione, nomeParteScadenza, parteScadenzaDaChiave,
  quantoScadenza, rigaScadenza, testoArretrato,
} from "../src/lib/scadenze.ts";
import { secondiGiorno } from "../src/lib/vocabolari.ts";

const KELVIN = { tipo: "pg" as const, id: 1, nome: "Kelvin", tesoriere: null };
const FUCINA = { tipo: "luogo" as const, id: 4, nome: "Fucina", tesoriere: { tipo: "npc" as const, id: 7, nome: "Siniscalco" } };
const MONDO = { tipo: "mondo" as const, id: null, nome: "Il mondo", tesoriere: null };

function scadenza(p: Partial<Scadenza> = {}): Scadenza {
  return { id: 1, testo: "Tributo", da: KELVIN, a: FUCINA, oggetto: null, moneta: { id: 3, nome: "Corona" }, quantita: 30, residuo: null,
    ogni_s: 7 * secondiGiorno(), prossima_ora: 0, calendario: { secondi: 0, testo: "", date: [] }, ora_gioco: 0, secondi_rimasti: 0, attivo: true,
    stato: "attiva", stato_nome: "Attiva", scattato: 0, dovuto: null, avviso: null, arretrati: [], arretrato: 0, pagato: 0, ...p };
}

test("le parti: un portatore, la cassa di un luogo con il suo tesoriere, il mondo", () => {
  assert.equal(chiaveParteScadenza(KELVIN), "pg:1");
  assert.equal(chiaveParteScadenza(MONDO), "mondo");
  assert.deepEqual(parteScadenzaDaChiave("luogo:4"), { tipo: "luogo", id: 4 });
  assert.equal(parteScadenzaDaChiave("mondo"), null);
  assert.equal(parteScadenzaDaChiave(""), undefined);
  assert.equal(nomeParteScadenza(FUCINA), "la cassa di Fucina (Siniscalco)");
  assert.equal(nomeParteScadenza({ ...FUCINA, tesoriere: null }), "la cassa di Fucina (nessun tesoriere)");
});

test("una scadenza si legge in una riga: chi, a chi, quanto, ogni quanto", () => {
  assert.equal(rigaScadenza(scadenza()), "Kelvin → la cassa di Fucina (Siniscalco) · 30 Corona ogni 7 giorni");
  assert.equal(rigaScadenza(scadenza({ ogni_s: null, da: MONDO, a: KELVIN })), "Il mondo → Kelvin · 30 Corona una volta");
  assert.equal(quantoScadenza(scadenza({ oggetto: { id: 9, nome: "Spada" } }), 2), "2 × Spada");
  assert.equal(contoScadenza(scadenza({ residuo: 40, pagato: 60 })), "restano 40 Corona · pagati 60 Corona");
  assert.equal(contoScadenza(scadenza()), "");
});

test("D624: l'arretrato è la somma delle richieste aperte", () => {
  assert.equal(testoArretrato(scadenza()), "");
  const s = scadenza({ arretrato: 90, arretrati: [{ richiesta_id: 5, importo: 60, motivo: "", at: "" }, { richiesta_id: 6, importo: 30, motivo: "", at: "" }] });
  assert.equal(testoArretrato(s), "Arretrato: 90 Corona (2 richieste aperte)");
});

test("registrando si dice che cosa è passato e che cosa manca", () => {
  const r = (pagato: number, manca: number, p: Partial<Scadenza> = {}): ScadenzaRegistrata => ({ scadenza: scadenza(p), scatti: 3,
    pagamento: { per_volta: 30, scatti: 3, totale: 90, pagato, manca, motivo: manca ? "Kelvin non ha abbastanza." : null, scambio_id: 1, richiesta_id: manca ? 5 : null } });
  assert.deepEqual(esitoRegistrazione(r(90, 0)), ["Pagati 90 Corona: Kelvin → la cassa di Fucina (Siniscalco)."]);
  assert.deepEqual(esitoRegistrazione(r(60, 30)), ["Pagati 60 Corona: Kelvin → la cassa di Fucina (Siniscalco).",
    "Mancano 30 Corona: è una richiesta da decidere.", "Kelvin non ha abbastanza."]);
  assert.equal(esitoRegistrazione(r(0, 90))[0], "Nulla è passato.");
  assert.equal(esitoRegistrazione(r(90, 0, { stato: "finita" })).at(-1), "La scadenza è finita: non resta nulla da pagare.");
});

test("il corpo di una scadenza nuova, o che cosa manca", () => {
  const m = { ...MODULO_VUOTO, testo: " Affitto ", da: "pg:1", a: "npc:7", quanto: "30", ogniQuanto: "7", ogniUnita: "g" };
  assert.deepEqual(corpoScadenza(m), { testo: "Affitto", da: { tipo: "pg", id: 1 }, a: { tipo: "npc", id: 7 }, oggetto_id: null, quantita: 30,
    residuo: null, ogni_s: 7 * secondiGiorno() });
  // un debito: il totale da pagare; la prima rata fra un giorno
  assert.deepEqual(corpoScadenza({ ...m, residuo: "100", traQuanto: "1" }), { testo: "Affitto", da: { tipo: "pg", id: 1 }, a: { tipo: "npc", id: 7 },
    oggetto_id: null, quantita: 30, residuo: 100, ogni_s: 7 * secondiGiorno(), tra_s: secondiGiorno() });
  // il mondo da un lato solo; in oggetti, copie intere; una volta sola dice fra quanto
  assert.equal((corpoScadenza({ ...m, da: "mondo" }) as { da: unknown }).da, null);
  assert.equal(typeof corpoScadenza({ ...m, da: "mondo", a: "mondo" }), "string");
  assert.equal(typeof corpoScadenza({ ...m, a: "pg:1" }), "string");
  assert.equal(typeof corpoScadenza({ ...m, da: "" }), "string");
  assert.equal(typeof corpoScadenza({ ...m, quanto: "0" }), "string");
  assert.equal(typeof corpoScadenza({ ...m, oggetto: "9", quanto: "1,5" }), "string");
  assert.equal(typeof corpoScadenza({ ...m, ogniQuanto: "" }), "string");
  assert.equal((corpoScadenza({ ...m, ogniQuanto: "", traQuanto: "2" }) as { ogni_s: unknown }).ogni_s, null);
});

test("il registro dice di quale scadenza è un pagamento (D627)", async () => {
  const { causaScambio } = await import("../src/lib/economia.ts");
  const riga = { testo: "Affitto della stanza" } as never;
  assert.equal(causaScambio({ causa_nome: "Uno scambio", innesco_id: null, righe: [riga] }), "Uno scambio");
  assert.equal(causaScambio({ causa_nome: "Uno scambio", innesco_id: 4, righe: [riga] }), "Pagamento a scadenza: Affitto della stanza");
  assert.equal(causaScambio({ causa_nome: "Uno scambio", innesco_id: 4, righe: [] }), "Pagamento a scadenza");
});
