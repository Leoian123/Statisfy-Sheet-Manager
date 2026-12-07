import { test } from "node:test";
import assert from "node:assert/strict";
import type { Derived, IstanzaOggetto } from "../src/api/types.ts";
import { cosaConta } from "../src/lib/cosaConta.ts";

const ogg = (oggetto_id: number, nome: string, indossata: string[]) => ({ id: oggetto_id, oggetto_id, nome, indossata }) as unknown as IstanzaOggetto;
const der = (label: string, applicati: object[]) => ({ key: label, label, modificatori: { base: 0, valore: 0, applicati, scartati: [] } }) as unknown as Derived;

test("cosaConta: un oggetto indossato con il suo bonus, uno che non entra in nessun valore, la borsa esclusa", () => {
  const r = cosaConta(
    [ogg(240, "Vesti Sacre", ["torso"]), ogg(241, "Simbolo Sacro", ["manoSecondaria"]), ogg(300, "Razione", [])],
    [der("Difesa magica", [{ nome: "Vesti Sacre", effetto: "+5", concessa_da_tipo: "oggetto", concessa_da_id: 240 }]),
     der("Difesa", [{ nome: "Benedizione", effetto: "+2", concessa_da_tipo: "status", concessa_da_id: 240 }])]);
  assert.deepEqual(r.map((x) => [x.oggetto, x.valori]), [["Vesti Sacre", ["Difesa magica: +5"]], ["Simbolo Sacro", []]]);
});
