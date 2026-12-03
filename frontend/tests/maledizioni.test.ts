import { test } from "node:test";
import assert from "node:assert/strict";
import type { Maledizione } from "../src/api/types.ts";
import { maledizioniDelCatalogo, primaRiga, tipMaledizione } from "../src/lib/maledizioni.ts";
import { bozzaRicompensa, erroreDurata, ricompensaDa, testoRicompensa } from "../src/lib/missioni.ts";

const mal = (extra: Partial<Maledizione> = {}): Maledizione => ({
  id: 1, status_id: 322, nome: "Braccio degli antichi", polarita: "cattivo", durata_s: null, turni: 0, stack: 1, valore: 0,
  descrizione: "Il braccio destro è posseduto da uno spirito antico.\nBonus: +20% FOR\nMalus: −2 livelli di skill",
  chiave: "", origine_voce_id: null, applicata_at: "", visibile: true, flags: ["maledizione"], effetti: [], concede: [], ...extra,
});

test("D341: si danno solo gli status del ramo (il flag, anche ereditato), non archiviati, per nome", () => {
  const cat = [
    { id: 1, nome: "Veleno", descrizione: null, archiviata: false, flags: ["tick_danno"] },
    { id: 2, nome: "Maledizione", descrizione: null, archiviata: false, flags: ["maledizione", "persiste_alla_morte"] },
    { id: 3, nome: "Braccio degli antichi", descrizione: null, archiviata: false, flags: ["maledizione"] },
    { id: 4, nome: "Vecchia", descrizione: null, archiviata: true, flags: ["maledizione"] },
    { id: 5, nome: "Senza flag", descrizione: null, archiviata: false },
  ];
  assert.deepEqual(maledizioniDelCatalogo(cat).map((s) => s.id), [3, 2]);
});

test("D343: sulla riga la prima riga della descrizione, nel tooltip tutta, con effetti e concessioni", () => {
  const m = mal({ effetti: ["STR +20%"], concede: ["Presa antica (attiva)"] });
  assert.equal(primaRiga(m), "Il braccio destro è posseduto da uno spirito antico.");
  const t = tipMaledizione(m);
  assert.match(t, /Bonus: \+20% FOR/);
  assert.match(t, /Malus: −2 livelli/);
  assert.match(t, /Effetti: STR \+20%/);
  assert.match(t, /Concede: Presa antica/);
  assert.match(t, /non la toglie il riposo né la morte/);
  assert.equal(primaRiga(mal({ descrizione: "" })), "");
});

test("D53: «nascosta» la legge solo il Master", () => {
  assert.doesNotMatch(tipMaledizione(mal({ visibile: false })), /Nascosta/);
  assert.match(tipMaledizione(mal({ visibile: false }), true), /Nascosta al giocatore/);
});

test("D342: una ricompensa che toglie non manda durata né quantità, e la dice «toglie»", () => {
  const b = { ...bozzaRicompensa({ voce_id: 9, quantita: 3, durata_s: 3600 }), toglie: true };
  assert.deepEqual(ricompensaDa(b, true), { testo: "", voce_id: 9, rarita: null, quantita: null, per_ciascuno: true, durata_s: null, toglie: true });
  assert.equal(erroreDurata(b, 0, { nome: "X", durata_necessaria: true }), "");
  assert.equal(bozzaRicompensa({ voce_id: 9, toglie: true }).toglie, true);
  const r = { testo: "", voce: { id: 9, nome: "Braccio degli antichi", tipo: "status" }, rarita_nome: "", quantita: null, per_ciascuno: true, durata_s: null, toglie: true };
  assert.equal(testoRicompensa(r), "toglie Braccio degli antichi · per ciascuno");
  assert.equal("toglie" in ricompensaDa({ ...b, toglie: false }, true), false);
});
