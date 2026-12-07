import { test } from "node:test";
import assert from "node:assert/strict";
import { chiaveRegno, filtraRegni, idApribile, regnoIgnoto, testoRelazione } from "../src/lib/regni.ts";
import type { RegnoPubblico, RelazionePubblica } from "../src/api/regniPubblici.ts";

const IGNOTO = { id: null, nome: "????", nascosto: true, archiviato: false };

const pubblico = (id: number | null, nome: string, extra: Partial<RegnoPubblico> = {}): RegnoPubblico => ({
  id, nome, descrizione: "", opportunita: "", forma_governo: null, culto: null, culti: [], moneta: null, baratto: false,
  moneta_definita: false, popoli: [], seggi: [], relazioni: [], ...extra,
});

test("D489: un regno che il PG non conosce («????», senza id) non si apre", () => {
  assert.equal(regnoIgnoto(IGNOTO), true);
  assert.equal(regnoIgnoto({ id: null }), true);
  assert.equal(regnoIgnoto({ id: 3, nome: "Valeria" } as { id: number }), false);
  assert.equal(regnoIgnoto(null), false);
  assert.equal(idApribile(IGNOTO), null);
  assert.equal(idApribile({ id: 3 }), 3);
  assert.equal(idApribile(undefined), null);
});

test("D489: i posti «????» hanno una chiave per posizione, gli altri per id", () => {
  const elenco = [pubblico(1, "Valeria"), pubblico(null, "????", { nascosto: true }), pubblico(null, "????", { nascosto: true })];
  assert.deepEqual(elenco.map(chiaveRegno), ["r1", "ignoto-1", "ignoto-2"]);
  // la ricerca per nome non trova un posto «????»
  assert.deepEqual(filtraRegni(elenco, "vale").map((r) => r.id), [1]);
});

test("D489: una relazione verso un regno nascosto non conosciuto dice «????»", () => {
  const x: RelazionePubblica = { id: 9, regno: { id: 1, nome: "Valeria", archiviato: false }, altro: IGNOTO,
    tipo: { id: 5, nome: "Inimicizia" }, dall_ora: 0, all_ora: null, in_corso: true };
  assert.equal(testoRelazione(x, 1), "Inimicizia con ????");
  // vista dall'altra parte (il regno nascosto è il primo della relazione)
  const y: RelazionePubblica = { ...x, regno: IGNOTO, altro: { id: 1, nome: "Valeria", archiviato: false } };
  assert.equal(testoRelazione(y, 1), "Inimicizia con ????");
});
